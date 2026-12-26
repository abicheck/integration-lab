#!/usr/bin/env python3
"""Compare abicheck's public surface with what this lab actually executes.

The surface is read from the pinned abicheck itself: every CLI option and
report format from its click tree, every `.abicheck.yml` key from
`BuildConfig`, every finding kind from `ChangeKind`, every root Action input,
composite Action, reusable workflow and registered use case from its source
tree (`--abicheck-src`).

Coverage is derived, never claimed: an option counts when an acceptance case
or workflow passes it, a config key when a config the lab really uses sets
it, an input when a workflow `with:` supplies it, a finding kind when an
expectation that must hold names it. Only use cases are named by
hand, on the acceptance case or `capabilities.yaml` entry that shows them.

Whatever is left must be in `acceptance/surface-gaps.yaml`, or for a finding
kind in `acceptance/kind-gaps.yaml`, with a reason.
The check fails on an undeclared gap (upstream grew, or coverage was lost), a
stale gap (now covered) and an unknown id (upstream removed it).
"""
from __future__ import annotations

import argparse
import re
import shlex
import sys
from pathlib import Path
from typing import Any, Iterable

import yaml

from run_acceptance import _MISSING, OPERATORS, REPO, load_groups, matches

GAPS_PATH = REPO / "acceptance" / "surface-gaps.yaml"
KIND_GAPS_PATH = REPO / "acceptance" / "kind-gaps.yaml"
DOC_PATH = REPO / "docs" / "surface-coverage.md"
WORKFLOWS = REPO / ".github" / "workflows"
#: Flags every command has; naming them per command would be noise.
UNIVERSAL = {"--help", "--help-all", "--verbose"}


# --- the surface -----------------------------------------------------------

def cli_tree() -> dict[str, dict[str, str]]:
    """{command path: {any spelling: canonical option}} from the installed CLI."""
    import click
    from abicheck.cli import main

    tree: dict[str, dict[str, str]] = {}

    def walk(command: Any, path: list[str]) -> None:
        if isinstance(command, click.Group):
            for name, sub in command.commands.items():
                if not sub.hidden:
                    walk(sub, [*path, name])
            return
        spellings: dict[str, str] = {}
        for param in command.params:
            if isinstance(param, click.Option) and not param.hidden:
                canonical = max(param.opts, key=len)
                spellings.update({s: canonical for s in param.opts})
                spellings.update({s: s for s in param.secondary_opts})
        tree[" ".join(path)] = spellings

    walk(main, [])
    return tree


def config_keys() -> set[str]:
    from abicheck.buildsource.build_config import BuildConfig

    keys = {f"{b}.{k}" for b, subs in BuildConfig._KNOWN_BLOCK_KEYS.items() for k in subs}
    return keys | (set(BuildConfig._KNOWN_TOP_KEYS) - set(BuildConfig._KNOWN_BLOCK_KEYS))


def finding_kinds() -> set[str]:
    from abicheck.checker_policy import ChangeKind

    return {kind.value for kind in ChangeKind}


def surface(src: Path, tree: dict[str, dict[str, str]]) -> dict[str, str]:
    """{surface id: human label}."""
    ids: dict[str, str] = {}
    for command, spellings in tree.items():
        ids[f"cli:{command}"] = f"`abicheck {command}`"
        for option in sorted(set(spellings.values()) - UNIVERSAL):
            ids[f"cli:{command}:{option}"] = f"`abicheck {command} {option}`"
    for line in (src / "action" / "cli-surface.txt").read_text(encoding="utf-8").splitlines():
        found = re.fullmatch(r"CHOICE (compare|deps-tree|deps-compare|release-compare) -o (\S+)", line)
        if found:
            ids[f"format:{found[1]}:{found[2]}"] = f"{found[1]} report as `{found[2]}`"
    for key in config_keys():
        ids[f"config:{key}"] = f"`.abicheck.yml` `{key}`"
    for kind in finding_kinds():
        ids[f"kind:{kind}"] = f"`{kind}`"
    action = yaml.safe_load((src / "action.yml").read_text(encoding="utf-8"))
    for name, spec in action["inputs"].items():
        # A retired input is still declared, only to fail with its replacement.
        if not str(spec.get("description", "")).startswith("RETIRED"):
            ids[f"action-input:{name}"] = f"Action input `{name}`"
    for path in (src / "actions").glob("*/action.yml"):
        ids[f"action:{path.parent.name}"] = f"`actions/{path.parent.name}`"
    for path in (src / ".github" / "workflows").glob("*.yml"):
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        triggers = doc.get("on", doc.get(True)) or {}
        if isinstance(triggers, dict) and "workflow_call" in triggers:
            ids[f"workflow:{path.name}"] = f"reusable workflow `{path.name}`"
    registry = yaml.safe_load((src / "docs/contribute/usecase-registry.yaml").read_text(encoding="utf-8"))
    for case in registry["use_cases"]:
        if case["status"] in ("complete", "partial", "modeled"):
            ids[f"usecase:{case['id']}"] = case["name"]
    return ids


# --- what the lab executes -------------------------------------------------

def _config_leaves(document: Any, known: set[str]) -> set[str]:
    if not isinstance(document, dict):
        return set()
    out = set()
    for top, value in document.items():
        if top in known:
            out.add(f"config:{top}")
        if isinstance(value, dict):
            out |= {f"config:{top}.{sub}" for sub in value if f"{top}.{sub}" in known}
    return out


def _holds_without_a_finding(want: Any) -> bool:
    """Whether a field that says "none" (absent, zero or empty) satisfies *want*."""
    for nothing in (_MISSING, 0, [], {}):
        # `ne: 0` is about numbers: that a list is not 0 shows nothing.
        if isinstance(want, dict) and "ne" in want and type(nothing) is not type(want["ne"]):
            continue
        try:
            if matches(nothing, want):
                return True
        except TypeError:  # `len` of a number, `min` of a list
            continue
    return False


def _the_only(found: set[str]) -> set[str]:
    """One of several kinds is required; no single one of them is."""
    return found if len(found) == 1 else set()


def _named_kinds(value: Any, kinds: set[str]) -> set[str]:
    """Finding kinds an expectation cannot do without; a negated one names none."""
    if isinstance(value, str):
        return set(re.findall(r"[a-z0-9_]+", value)) & kinds
    if isinstance(value, list):
        return set().union(*(_named_kinds(v, kinds) for v in value))
    if not isinstance(value, dict):
        return set()
    if len(value) == 1 and next(iter(value)) in OPERATORS:
        op, arg = next(iter(value.items()))
        if op == "matches":
            fitting = {kind for kind in kinds if re.search(arg, kind)}
            # A longer text than a kind: the pattern spells out what it must hold.
            return _the_only(fitting) if fitting or "|" in arg else _named_kinds(arg, kinds)
        if op == "in":
            named = [_named_kinds(choice, kinds) for choice in arg]
            return _the_only(set().union(*named)) if all(named) else set()
        return _named_kinds(arg, kinds) if op == "contains" else set()
    out = set()
    for key, item in value.items():
        if str(key).rpartition(".")[2] == "symbol":
            continue  # a library may well export a function named func_removed
        # `change_counts.func_removed: 1` names a kind; the same with 0 says it is absent.
        if not _holds_without_a_finding(item):
            out |= _named_kinds(str(key), kinds)
        out |= _named_kinds(item, kinds)
    return out


def step_kinds(step: dict[str, Any], kinds: set[str]) -> set[str]:
    out = set()
    for stream in ("stdout", "stderr", "output"):
        out |= _named_kinds((step.get(stream) or {}).get("contains", []), kinds)
    for spec in (step.get("files") or {}).values():
        for key in ("json", "findings", "contains"):
            out |= _named_kinds(spec.get(key), kinds)
    return out


#: Keys of the scenario and demonstration manifests whose findings must be reported.
REQUIRED_FINDINGS = {"findings", "required_findings", "bundle_accounting_findings", "bundle_finding"}


def manifest_kinds(node: Any, kinds: set[str], label: str) -> dict[str, set[str]]:
    """{`kind:` id: {manifest entry}} for every finding a manifest requires."""
    out: dict[str, set[str]] = {}
    if isinstance(node, list):
        children = [(None, item) for item in node]
    elif isinstance(node, dict):
        label = f"{label.partition(':')[0]}:{node['id']}" if "id" in node else label
        children = list(node.items())
    else:
        return out
    for key, item in children:
        if key in REQUIRED_FINDINGS:
            for finding in item if isinstance(item, list) else [item]:
                if finding["kind"] in kinds:
                    out.setdefault(f"kind:{finding['kind']}", set()).add(label)
        elif key != "expected_gaps":
            for surface_id, places in manifest_kinds(item, kinds, label).items():
                out.setdefault(surface_id, set()).update(places)
    return out


def argv_coverage(argv: list[str], tree: dict[str, dict[str, str]], known: set[str]) -> set[str]:
    """Surface ids one abicheck invocation exercises."""
    if "abicheck" not in [Path(a).name for a in argv[:1]]:
        return set()
    command = next((n for n in (2, 1) if " ".join(argv[1:1 + n]) in tree), 0)
    if not command:
        return set()
    name = " ".join(argv[1:1 + command])
    covered = {f"cli:{name}"}
    rest = argv[1 + command:]
    for index, token in enumerate(rest):
        flag, _, inline = token.partition("=") if token.startswith("--") else (token, "", "")
        option = tree[name].get(flag)
        if option is None:
            continue
        covered.add(f"cli:{name}:{option}")
        value = inline or (rest[index + 1] if index + 1 < len(rest) else "")
        if option == "--set":
            covered.add(f"config:{value.partition('=')[0]}")
        if option == "--output":
            fmt = value.partition("=")[0]
            covered.add(f"format:{name.replace(' ', '-')}:{fmt}")
    return covered


def acceptance_coverage(tree: dict[str, dict[str, str]], known: set[str], kinds: set[str]) -> dict[str, set[str]]:
    """{surface id: {case labels}}; a declared gap proves nothing and is skipped."""
    out: dict[str, set[str]] = {}
    for group in load_groups():
        for case in group["cases"]:
            if case.get("gap"):
                continue
            ids = {f"usecase:{u}" for u in case.get("usecases", [])}
            texts: dict[str, Any] = {}
            for step in case["steps"]:
                for name, text in (step.get("write") or {}).items():
                    if name.endswith((".yml", ".yaml")):
                        texts[name] = _config_leaves(yaml.safe_load(text), known)
                argv = [str(a) for a in step.get("run") or []]
                step_ids = argv_coverage(argv, tree, known)
                ids |= step_ids | {f"kind:{k}" for k in step_kinds(step, kinds)}
                # A directory/package operand makes `compare` a release compare.
                if "cli:compare" in step_ids and case["id"].startswith("release-"):
                    ids |= {i.replace("format:compare:", "format:release-compare:") for i in step_ids}
                if argv[:1] == ["abicheck"]:
                    # A written config counts once a command names it, or finds
                    # it by discovery in the working directory.
                    for name, leaves in texts.items():
                        if any(name in a for a in argv) or Path(name).name == ".abicheck.yml":
                            ids |= leaves
                    for argument in argv:
                        fixture = Path(argument.replace("{fx}", str(REPO / "acceptance/fixtures" / group["group"])))
                        if fixture.suffix in (".yml", ".yaml") and fixture.is_file():
                            ids |= _config_leaves(yaml.safe_load(fixture.read_text(encoding="utf-8")), known)
            for surface_id in ids:
                out.setdefault(surface_id, set()).add(f"{group['group']}/{case['id']}")
    return out


def _run_lines(script: str) -> Iterable[list[str]]:
    for line in script.replace("\\\n", " ").splitlines():
        if "abicheck " not in line:
            continue
        try:
            tokens = shlex.split(line, comments=True)
        except ValueError:
            tokens = line.split()
        for index, token in enumerate(tokens):
            if token == "abicheck":
                yield tokens[index:]
                break


def workflow_coverage(tree: dict[str, dict[str, str]], known: set[str]) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for path in sorted(WORKFLOWS.glob("*.yml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        for job_id, job in doc.get("jobs", {}).items():
            uses = [(job.get("uses", ""), job.get("with") or {})]
            uses += [(s.get("uses", ""), s.get("with") or {}) for s in job.get("steps", [])]
            ids: set[str] = set()
            for target, supplied in uses:
                ref = target.partition("@")[0]
                ref = re.sub(r"^\./(?:abicheck-src|_abicheck|\.abicheck-src)(?=/|$)", "abicheck/abicheck", ref)
                if ref == "abicheck/abicheck":
                    ids |= {f"action-input:{name}" for name in supplied}
                    for line in str(supplied.get("set", "")).splitlines():
                        ids.add(f"config:{line.strip().partition('=')[0]}")
                elif ref.startswith("abicheck/abicheck/actions/"):
                    ids.add(f"action:{ref.rsplit('/', 1)[1]}")
                elif ref.startswith("abicheck/abicheck/.github/workflows/"):
                    ids.add(f"workflow:{ref.rsplit('/', 1)[1]}")
            for step in job.get("steps", []):
                for argv in _run_lines(step.get("run", "")):
                    ids |= argv_coverage(argv, tree, known)
            for surface_id in ids:
                out.setdefault(surface_id, set()).add(f"{path.name}:{job_id}")
    config = REPO / ".abicheck.yml"
    for surface_id in _config_leaves(yaml.safe_load(config.read_text(encoding="utf-8")), known):
        out.setdefault(surface_id, set()).add("project-shadow.yml (.abicheck.yml)")
    capabilities = yaml.safe_load((REPO / "capabilities.yaml").read_text(encoding="utf-8"))
    for entry in capabilities["capabilities"] if isinstance(capabilities, dict) else capabilities:
        if entry["status"] == "covered":
            for usecase in entry.get("usecases", []):
                out.setdefault(f"usecase:{usecase}", set()).add(f"{entry['workflow']}:{entry['job']}")
    return out


# --- the verdict -----------------------------------------------------------

def load_gaps(path: Path = GAPS_PATH) -> dict[str, str]:
    """`gaps: [{reason, ids: [...]}]`."""
    out: dict[str, str] = {}
    for entry in (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("gaps", []):
        for surface_id in entry["ids"]:
            if surface_id in out:
                raise SystemExit(f"{path.name}: {surface_id} is declared twice")
            out[surface_id] = " ".join(entry["reason"].split())
    return out


def evaluate(ids: Iterable[str], covered: set[str], gaps: dict[str, str]) -> list[str]:
    ids = set(ids)
    errors = [f"UNDECLARED: {i} is exercised nowhere and is not in surface-gaps.yaml"
              for i in sorted(ids - covered - set(gaps))]
    errors += [f"STALE_GAP: {i} is exercised now; drop it from surface-gaps.yaml"
               for i in sorted(set(gaps) & covered & ids)]
    errors += [f"UNKNOWN: {i} is not on abicheck's surface at the pin" for i in sorted(set(gaps) - ids)]
    return errors


SECTIONS = {
    "usecase": "Use cases", "kind": "Finding kinds", "cli": "CLI", "format": "Report formats", "config": "`.abicheck.yml` keys",
    "action-input": "Action inputs", "action": "Composite Actions", "workflow": "Reusable workflows",
}


def render(ids: dict[str, str], evidence: dict[str, set[str]], gaps: dict[str, str]) -> str:
    lines = ["<!-- GENERATED by `python3 ci/check_surface_coverage.py --write`. -->", "",
             "# What of abicheck this lab exercises", "",
             "Derived from the pinned abicheck and from what the acceptance cases and",
             "workflows execute; gaps and their reasons come from",
             "`acceptance/surface-gaps.yaml` and `acceptance/kind-gaps.yaml`.", "", "| Surface | Exercised | Total |", "|---|---|---|"]
    by_section = {s: sorted(i for i in ids if i.split(":", 1)[0] == s) for s in SECTIONS}
    for section, title in SECTIONS.items():
        members = by_section[section]
        lines.append(f"| {title} | {sum(i in evidence for i in members)} | {len(members)} |")
    for section, title in SECTIONS.items():
        lines += ["", f"## {title}", "", "| What | Where |", "|---|---|"]
        # abicheck has hundreds of kinds: list the missing ones by reason.
        by_reason: dict[str, list[str]] = {}
        for i in by_section[section]:
            if section == "kind" and i not in evidence:
                by_reason.setdefault(gaps.get(i, "undeclared"), []).append(ids[i])
                continue
            places = sorted(evidence.get(i, ()))
            shown = ", ".join(f"`{p}`" for p in places[:3]) + (f" and {len(places) - 3} more" if len(places) > 3 else "")
            lines.append(f"| {ids[i]} | {shown or 'gap: ' + gaps.get(i, 'undeclared')} |".replace("\n", " "))
        for reason, members in by_reason.items():
            lines += ["", f"Not shown ({len(members)}): {reason}", "", ", ".join(members)]
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--abicheck-src", type=Path, required=True, help="abicheck checkout at the reviewed pin")
    parser.add_argument("--write", action="store_true", help=f"regenerate {DOC_PATH.relative_to(REPO)}")
    args = parser.parse_args()
    tree, known, kinds = cli_tree(), config_keys(), finding_kinds()
    ids = surface(args.abicheck_src, tree)
    evidence = acceptance_coverage(tree, known, kinds)
    found = [workflow_coverage(tree, known)]
    for name in ("scenarios", "demos"):
        manifest = yaml.safe_load((REPO / name / "manifest.yaml").read_text(encoding="utf-8"))
        found.append(manifest_kinds(manifest, kinds, name))
    for places_by_id in found:
        for surface_id, places in places_by_id.items():
            evidence.setdefault(surface_id, set()).update(places)
    gaps = {**load_gaps(), **load_gaps(KIND_GAPS_PATH)}
    errors = evaluate(ids, set(evidence), gaps)
    page = render(ids, evidence, gaps)
    if args.write:
        DOC_PATH.write_text(page, encoding="utf-8")
    elif not DOC_PATH.is_file() or DOC_PATH.read_text(encoding="utf-8") != page:
        errors.append(f"STALE_DOC: rerun with --write to refresh {DOC_PATH.relative_to(REPO)}")
    for error in errors:
        print(error)
    print(f"{len(set(ids) & set(evidence))}/{len(ids)} surface items exercised, {len(gaps)} declared gaps")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
