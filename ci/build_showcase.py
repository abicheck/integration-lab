#!/usr/bin/env python3
"""Build the showcase: one HTML page of abicheck's real output.

    python3 ci/build_showcase.py --output showcase-site

Nothing on the page is written by hand except the headings. The build runs the
acceptance cases named in `showcase/stories.yaml` and embeds the reports they
write. It also applies every demonstration patch (`demos/manifest.yaml`),
builds libmath with Make and shows the annotations and the pull request comment
that change produces. It fails when a case fails, a report is missing or a
demonstration no longer gives its declared result.

Needs `abicheck`, the cases' tools and `markdown-it-py`.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import difflib
import html
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import yaml
from markdown_it import MarkdownIt

from run_acceptance import REPO, load_groups, run_case

sys.path.insert(0, str(REPO / "scripts"))
import check_demo_oracle  # noqa: E402

STORIES = REPO / "showcase" / "stories.yaml"
TEMPLATE = REPO / "showcase" / "page.html"
REPO_URL = "https://github.com/abicheck/integration-lab"
LIBMATH = "buildsystems/make/build/libmath.so"
PANEL_KINDS = {"comment", "html", "markdown", "text"}
STEP = re.compile(r"^\$ (.*?)\n\[exit (-?\d+)\]$", re.MULTILINE | re.DOTALL)
#: A case runs in a private temporary directory; readers need the file names.
WORK_DIR = re.compile(r"(?:/[\w.-]+)*/(?:acceptance|showcase)-[^/\s\"']+/")
ANNOTATION = re.compile(r"::(\w+) ?(.*?)::(.*)", re.DOTALL)


class ShowcaseError(RuntimeError):
    """The page would show something that is missing or wrong."""


def esc(value: object) -> str:
    return html.escape(str(value))


def clean(text: str) -> str:
    """Drop this machine's directories from *text*."""
    return WORK_DIR.sub("", text).replace(f"{REPO}/", "")


def load_stories(path: Path, cases: dict[str, Any]) -> dict[str, Any]:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    for section in doc["sections"]:
        for story in section["stories"]:
            if story["case"] not in cases:
                raise ShowcaseError(f"{section['id']}: no acceptance case {story['case']!r}")
            for panel in story.get("panels", []):
                if panel["as"] not in PANEL_KINDS:
                    raise ShowcaseError(f"{story['case']}: unknown panel kind {panel['as']!r}")
    for entry in doc["github"]:
        if not (REPO / entry["where"]).is_file():
            raise ShowcaseError(f"github: {entry['where']} does not exist")
    return doc


def commands(log: str) -> list[tuple[str, int]]:
    """The abicheck commands in a case's steps.log, with their exit codes."""
    return [(clean(c), int(code)) for c, code in STEP.findall(log) if c.startswith("abicheck ")]


def pr_comment(report: Path) -> str:
    """The body the Action would post for *report*, from abicheck's renderer."""
    result = subprocess.run(
        [sys.executable, "-m", "abicheck.cli_pr_comment", str(report), "--on", "always"],
        capture_output=True, text=True, check=False,
    )
    if result.returncode or not result.stdout.strip():
        raise ShowcaseError(f"{report.name}: no pull request comment: {result.stderr.strip()[-400:]}")
    return clean(result.stdout)


def annotation(raw: str) -> dict[str, str]:
    """A GitHub workflow command as its parts."""
    match = ANNOTATION.fullmatch(raw)
    if not match:
        raise ShowcaseError(f"not a workflow command: {raw[:120]!r}")
    level, properties, message = match.groups()
    fields = dict(p.split("=", 1) for p in properties.split(",") if "=" in p)
    return {
        "level": level,
        "title": unquote(fields.get("title", "")),
        "file": clean(unquote(fields.get("file", ""))),
        "line": fields.get("line", ""),
        "message": clean(unquote(message)),
    }


def source_diff(old: Path, new: Path) -> str:
    def files(root: Path) -> dict[str, list[str]]:
        paths = [root] if root.is_file() else sorted(p for p in root.rglob("*") if p.is_file())
        return {
            "" if p == root else str(p.relative_to(root)): p.read_text(encoding="utf-8").splitlines()
            for p in paths
        }

    before, after = files(old), files(new)
    lines: list[str] = []
    for name in sorted(before.keys() | after.keys()):
        lines += difflib.unified_diff(
            before.get(name, []), after.get(name, []), name or old.name, name or new.name, lineterm="", n=2)
    if not lines:
        raise ShowcaseError(f"{old} and {new} do not differ")
    return "\n".join(lines)


# --- demonstrations ---------------------------------------------------------

def _sh(argv: list[str], cwd: Path, ok: tuple[int, ...] = (0,)) -> None:
    result = subprocess.run(argv, cwd=cwd, capture_output=True, text=True, check=False)
    if result.returncode not in ok:
        raise ShowcaseError(f"{' '.join(argv)}: exit {result.returncode}\n{(result.stderr or result.stdout)[-800:]}")


def _sources(root: Path, patch: str | None) -> None:
    """Copy this checkout's sources to root and optionally patch them.

    On a demonstration branch the checkout already carries one of the patches,
    so that patch is taken out first: every demonstration starts from the same
    sources.
    """
    tracked = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, capture_output=True, text=True, check=True).stdout
    for source in filter(None, tracked.split("\0")):
        if not source.startswith(("abi/", "acceptance/", "docs/")) and (REPO / source).is_file():
            (root / source).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(REPO / source, root / source)
    _sh(["git", "init", "-q"], root)  # else git apply would look for an outer repository
    for carried in sorted((REPO / "demos/patches").glob("*.patch")):
        undo = ["git", "apply", "--reverse", str(carried)]
        if subprocess.run([*undo, "--check"], cwd=root, capture_output=True, check=False).returncode == 0:
            _sh(undo, root)
    if patch:
        _sh(["git", "apply", str(REPO / patch)], root)


def _tree(work: Path, name: str, patch: str | None) -> Path:
    root = work / name
    _sources(root, patch)
    _sh(["make", "-s", "-C", "buildsystems/make", "build/libmath.so"], root)
    return root


def run_demo(demo: dict[str, Any], base: Path, work: Path) -> dict[str, Any]:
    root = _tree(work, demo["id"], demo["patch"])
    report = work / f"{demo['id']}.json"
    _sh(["abicheck", "compare", str(base / LIBMATH), str(root / LIBMATH),
         "-H", f"old={base / 'include'}", "-H", f"new={root / 'include'}",
         "--label", "old=before", "--label", "new=after", "-o", f"json={report}"], root, ok=(0, 2, 4))
    document = json.loads(report.read_text(encoding="utf-8"))
    errors = check_demo_oracle.evaluate(demo, document)
    if errors:
        raise ShowcaseError(f"demonstration {demo['id']}: " + "; ".join(errors))
    # Paths differ per side only by the build directory.
    notes = [annotation(a["annotation"]) for a in document["annotations"]]
    for note in notes:
        note["file"] = re.sub(rf"^(?:{re.escape(base.name)}|{re.escape(root.name)})/", "", note["file"])
    comment = pr_comment(report).replace(f"{base.name}/include/", "include/").replace(f"{root.name}/include/", "include/")
    return {**demo, "verdict": document["verdict"], "exit": document["exit"]["code"],
            "annotations": notes, "comment": comment,
            "diff": (REPO / demo["patch"]).read_text(encoding="utf-8")}


# --- rendering --------------------------------------------------------------

def render_markdown(text: str) -> str:
    return f'<div class="md">{MarkdownIt("commonmark", {"html": True}).enable("table").render(text)}</div>'


def render_diff(text: str) -> str:
    rows = []
    for line in text.splitlines():
        if line.startswith(("diff ", "index ")):
            continue
        kind = {"+": "add", "-": "del", "@": "hunk"}.get(line[:1], "")
        if line.startswith(("+++", "---")):
            kind = "hunk"
        rows.append(f'<span class="{kind}">{esc(line) or " "}</span>')
    return f'<pre class="diff">{"".join(rows)}</pre>'


def render_panel(kind: str, path: Path) -> str:
    if not path.is_file():
        raise ShowcaseError(f"{path.name}: the case did not write it")
    if kind == "comment":
        return render_markdown(pr_comment(path))
    text = clean(path.read_text(encoding="utf-8"))
    if kind == "html":
        return f'<iframe sandbox loading="lazy" title="HTML report" srcdoc="{esc(text)}"></iframe>'
    if kind == "markdown":
        return render_markdown(text)
    return f"<pre>{esc(text)}</pre>"


def render_tabs(panels: list[tuple[str, str]]) -> str:
    if not panels:
        return ""
    buttons = "".join(
        f'<button type="button" role="tab" aria-selected="{str(i == 0).lower()}">{esc(label)}</button>'
        for i, (label, _) in enumerate(panels))
    bodies = "".join(
        f'<div role="tabpanel"{"" if i == 0 else " hidden"}>{body}</div>' for i, (_, body) in enumerate(panels))
    return f'<div class="tabs"><div role="tablist">{buttons}</div>{bodies}</div>'


def render_commands(ran: list[tuple[str, int]]) -> str:
    rows = "".join(f'<li><code>{esc(c)}</code><b class="exit x{code}">exit {code}</b></li>' for c, code in ran)
    return f'<ul class="commands">{rows}</ul>'


def depth_matrix(reports: dict[str, Path]) -> str:
    found: dict[tuple[str, str], dict[str, str]] = {}
    text: dict[tuple[str, str], str] = {}
    for rung, path in reports.items():
        for change in json.loads(path.read_text(encoding="utf-8"))["changes"]:
            key = (change["kind"], change["symbol"])
            found.setdefault(key, {})[rung] = change["severity"]
            text.setdefault(key, clean(change["description"]))
    head = "".join(f"<th>{esc(r)}</th>" for r in reports)
    rows = "".join(
        f"<tr><td><code>{esc(key[0])}</code><br>{esc(text[key])}</td>"
        + "".join(f'<td class="{by.get(r, "none")}">{esc(by.get(r, "not seen"))}</td>' for r in reports) + "</tr>"
        for key, by in found.items())
    return f'<div class="scroll"><table class="matrix"><tr><th>Finding</th>{head}</tr>{rows}</table></div>'


def render_story(story: dict[str, Any], case: dict[str, Any], work: Path) -> str:
    ran = commands((work / "steps.log").read_text(encoding="utf-8"))
    if not ran:
        raise ShowcaseError(f"{case['id']}: ran no abicheck command")
    parts = [f'<article id="{esc(case["id"])}"><h3>{esc(case["title"])}</h3>']
    if "diff" in story:
        old, new = (REPO / p for p in story["diff"])
        parts.append(f"<details><summary>Source change</summary>{render_diff(source_diff(old, new))}</details>")
    if "depth_matrix" in story:
        parts.append(depth_matrix({rung: work / name for rung, name in story["depth_matrix"].items()}))
    parts.append(render_commands(ran))
    parts.append(render_tabs([(p["label"], render_panel(p["as"], work / p["file"])) for p in story.get("panels", [])]))
    return "".join(parts) + "</article>"


def render_demo(demo: dict[str, Any]) -> str:
    notes = "".join(
        f'<li class="{esc(n["level"])}"><b>{esc(n["title"])}</b> {esc(n["message"])}'
        + (f' <code>{esc(n["file"])}{":" + esc(n["line"]) if n["line"] else ""}</code>' if n["file"] else "") + "</li>"
        for n in demo["annotations"])
    pulls = f"{REPO_URL}/pulls?q=is%3Apr+head%3A{esc(demo['branch'])}"
    return (
        f'<article id="demo-{esc(demo["id"])}"><h3>{esc(demo["claim"].replace(" -- ", " — "))}</h3>'
        f'<p><b class="exit x{demo["exit"]}">{esc(demo["verdict"])}</b> <a href="{pulls}">Pull request</a></p>'
        + render_tabs([
            ("PR comment", render_markdown(demo["comment"])),
            ("Annotations", f'<ul class="notes">{notes}</ul>' if notes else "<p>None: nothing changed for users.</p>"),
            ("Change", render_diff(demo["diff"])),
        ]) + "</article>")


def render_page(doc: dict[str, Any], stories: dict[str, str], demos: list[dict[str, Any]], version: str) -> str:
    sections = [(
        "pull-requests", "Pull requests", "What a pull request shows",
        "Five small changes to one library, from harmless to breaking, each applied to the sources this page was built from. Each tab is what a reviewer gets.",
        "".join(render_demo(d) for d in demos))]
    sections += [
        (s["id"], s["nav"], s["title"], s["text"], "".join(stories[x["case"]] for x in s["stories"])) for s in doc["sections"]]
    rows = "".join(
        f'<tr><td>{esc(e["what"])}</td><td><a href="{REPO_URL}/actions/workflows/{Path(e["where"]).name}">'
        f'{esc(Path(e["where"]).name)}</a></td></tr>' for e in doc["github"])
    sections.append((
        "github", "GitHub", "Running in GitHub", "Features that need GitHub itself. Each link opens the runs of the workflow that uses it.",
        f'<div class="scroll"><table><tr><th>Feature</th><th>Workflow</th></tr>{rows}</table></div>'))
    page = TEMPLATE.read_text(encoding="utf-8")
    values = {
        "{{version}}": esc(version),
        "{{nav}}": "".join(f'<a href="#{i}">{esc(t)}</a>' for i, t, *_ in sections),
        "{{sections}}": "".join(
            f'<section id="{i}"><h2>{esc(t)}</h2><p>{esc(text)}</p>{body}</section>' for i, _, t, text, body in sections),
    }
    # One pass: a report may itself contain a placeholder-like string.
    return re.sub("|".join(map(re.escape, values)), lambda m: values[m.group()], page)


def build(output: Path, jobs: int) -> Path:
    cases = {c["id"]: (g["group"], c) for g in load_groups() for c in g["cases"]}
    doc = load_stories(STORIES, cases)
    wanted = [s for section in doc["sections"] for s in section["stories"]]
    demos = yaml.safe_load((REPO / "demos" / "manifest.yaml").read_text(encoding="utf-8"))["demonstrations"]
    version = subprocess.run(["abicheck", "--version"], capture_output=True, text=True, check=True).stdout.strip()
    with tempfile.TemporaryDirectory(prefix="showcase-") as tmp, concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        work = Path(tmp).resolve()
        base = _tree(work, "before", None)
        demo_runs = pool.map(lambda d: run_demo(d, base, work), demos)
        results = list(pool.map(lambda s: run_case(*cases[s["case"]], work / "cases"), wanted))
        bad = [f"{r['id']}: {'; '.join(r['errors']) or r['status']}" for r in results if r["status"] != "pass"]
        if bad:
            raise ShowcaseError("acceptance cases did not pass:\n" + "\n".join(bad))
        stories = {}
        for story in wanted:
            group, case = cases[story["case"]]
            stories[case["id"]] = render_story(story, case, work / "cases" / group / case["id"])
        page = render_page(doc, stories, list(demo_runs), version)
    output.mkdir(parents=True, exist_ok=True)
    target = output / "index.html"
    target.write_text(page, encoding="utf-8")
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--output", type=Path, default=REPO / "showcase-site")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    try:
        target = build(args.output, args.jobs)
    except ShowcaseError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"wrote {target} ({target.stat().st_size // 1024} KiB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
