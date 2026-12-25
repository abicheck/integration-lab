#!/usr/bin/env python3
"""Run the functional acceptance suite: real abicheck commands, real artifacts.

Every `acceptance/cases/<group>.yaml` declares cases; a case is a list of
steps run in a private work directory. Nothing is mocked: a step is either a
real command or a file written for one.

    group: outputs
    description: ...
    cases:
      - id: every-report-format
        title: One comparison exported in every format
        usecases: [UC-REP-json]          # abicheck use-case registry ids
        requires: [gcc-14, castxml]      # tools; a missing one FAILS the case
        steps:
          - write: {cfg.yml: "scope:\\n  public: true\\n"}
          - run: [abicheck, compare, "{work}/a.so", "{work}/b.so", -o, "json={work}/r.json"]
            exit: 4                      # default 0; a list means any of
            env: {NAME: value}
            cwd: "{work}/sub"            # default {work}
            stdout: {contains: [..], absent: [..]}     # also stderr / output (both)
            files:
              "{work}/r.json":
                json: {verdict: BREAKING, "changes.0.kind": func_removed}
                findings: [{kind: func_removed, symbol: foo}]   # subset match
                findings_absent: [{kind: func_added}]
              "{work}/r.md": {contains: ["BREAKING"]}
              "{work}/none": {exists: false}

Substitutions: {fx} the group's fixture directory, {work} the case's work
directory, {repo} this repository. JSON values are compared for equality, or
use one operator mapping: {contains: x}, {min: n}, {len: n}, {exists: bool},
{in: [..]}, {matches: regex}, {ne: x}.

`gap:` marks a case whose correct expectation upstream does not meet yet. The
steps still state the CORRECT answer; the case must then FAIL, and passing is
reported as a stale gap. The step that fails must state an expectation: a gap
case that breaks in a plain preparation step, or whose command does not start
or times out, has not reached the defect and counts as a failure.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

import yaml

REPO = Path(__file__).resolve().parent.parent
CASES_DIR = REPO / "acceptance" / "cases"
FIXTURES_DIR = REPO / "acceptance" / "fixtures"
EXPECTATIONS = {"exit", "stdout", "stderr", "output", "files"}
STEP_KEYS = {"run", "write", "exit", "env", "cwd", "stdout", "stderr", "output", "files", "timeout"}
CASE_KEYS = {"id", "title", "usecases", "requires", "steps", "gap", "platforms", "note"}
FILE_KEYS = {"json", "findings", "findings_absent", "contains", "absent", "exists"}
OPERATORS = {"contains", "min", "len", "exists", "in", "matches", "ne"}
_MISSING = object()


class CaseError(RuntimeError):
    """A case is malformed, or a step did not meet its expectation."""


def load_groups(directory: Path = CASES_DIR) -> list[dict[str, Any]]:
    groups, seen = [], set()
    for path in sorted(directory.glob("*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        if doc.get("group") != path.stem:
            raise CaseError(f"{path.name}: group must be {path.stem!r}")
        for case in doc["cases"]:
            _validate_case(case, path.name)
            if case["id"] in seen:
                raise CaseError(f"{path.name}: duplicate case id {case['id']!r}")
            seen.add(case["id"])
        groups.append(doc)
    return groups


def _validate_case(case: dict[str, Any], where: str) -> None:
    label = f"{where}:{case.get('id')}"
    unknown = set(case) - CASE_KEYS
    if unknown or not {"id", "title", "steps"} <= set(case):
        raise CaseError(f"{label}: bad keys {sorted(unknown)} or missing id/title/steps")
    asserted = False
    for step in case["steps"]:
        if set(step) - STEP_KEYS:
            raise CaseError(f"{label}: unknown step keys {sorted(set(step) - STEP_KEYS)}")
        if ("run" in step) == ("write" in step):
            raise CaseError(f"{label}: a step is exactly one of run/write")
        for spec in (step.get("files") or {}).values():
            if set(spec) - FILE_KEYS:
                raise CaseError(f"{label}: unknown file keys {sorted(set(spec) - FILE_KEYS)}")
        texts = [step.get(k) or {} for k in ("stdout", "stderr", "output")]
        for spec in [*texts, *(step.get("files") or {}).values()]:
            for key in ("contains", "absent"):
                bad = [t for t in spec.get(key) or [] if not isinstance(t, str)]
                if bad:  # YAML reads an unquoted `std::` as a mapping
                    raise CaseError(f"{label}: quote {bad[0]!r} in {key!r}")
        asserted |= any(step.get(k) for k in ("stdout", "stderr", "output", "files", "exit"))
    if not asserted:
        raise CaseError(f"{label}: asserts nothing")


def _subst(value: Any, names: dict[str, str]) -> Any:
    if isinstance(value, str):
        for key, replacement in names.items():
            value = value.replace("{" + key + "}", replacement)
        return value
    if isinstance(value, list):
        return [_subst(v, names) for v in value]
    if isinstance(value, dict):
        return {_subst(k, names): _subst(v, names) for k, v in value.items()}
    return value


def lookup(document: Any, dotted: str) -> Any:
    current = document
    for part in dotted.split("."):
        if isinstance(current, list) and part.lstrip("-").isdigit():
            index = int(part)
            if not -len(current) <= index < len(current):
                return _MISSING
            current = current[index]
        elif isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return _MISSING
    return current


def matches(actual: Any, want: Any) -> bool:
    if isinstance(want, dict) and len(want) == 1 and next(iter(want)) in OPERATORS:
        op, arg = next(iter(want.items()))
        if op == "exists":
            return (actual is not _MISSING) == arg
        if actual is _MISSING:
            return False
        if op == "contains":
            return arg in actual
        if op == "min":
            return actual >= arg
        if op == "len":
            return len(actual) == arg
        if op == "in":
            return actual in arg
        if op == "ne":
            return actual != arg
        return re.search(arg, str(actual)) is not None
    return actual is not _MISSING and actual == want


def _check_text(text: str, spec: dict[str, Any], label: str) -> list[str]:
    errors = [f"{label}: missing {needle!r}" for needle in spec.get("contains", []) if needle not in text]
    errors += [f"{label}: unexpected {needle!r}" for needle in spec.get("absent", []) if needle in text]
    return errors


def check_file(path: Path, spec: dict[str, Any]) -> list[str]:
    if spec.get("exists") is False:
        return [f"{path.name}: must not exist"] if path.exists() else []
    if not path.exists():
        return [f"{path.name}: not produced"]
    if path.is_dir():
        return []
    errors: list[str] = []
    if "contains" in spec or "absent" in spec:
        errors += _check_text(path.read_text(encoding="utf-8", errors="replace"), spec, path.name)
    if not {"json", "findings", "findings_absent"} & set(spec):
        return errors
    try:
        document = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as exc:
        return [*errors, f"{path.name}: not JSON ({exc})"]
    for dotted, want in (spec.get("json") or {}).items():
        actual = lookup(document, dotted)
        if not matches(actual, want):
            shown = "<missing>" if actual is _MISSING else json.dumps(actual)[:300]
            errors.append(f"{path.name}: {dotted} = {shown}, expected {want!r}")
    changes = document.get("changes") if isinstance(document, dict) else None
    if {"findings", "findings_absent"} & set(spec) and not isinstance(changes, list):
        return [*errors, f"{path.name}: has no changes list"]

    def hit(want: dict[str, Any]) -> bool:
        return any(all(matches(c.get(k, _MISSING), v) for k, v in want.items()) for c in changes)

    found = sorted({(c.get("kind"), c.get("symbol")) for c in changes or []}, key=str)
    errors += [f"{path.name}: no finding {w}; have {found}" for w in spec.get("findings", []) if not hit(w)]
    errors += [f"{path.name}: unwanted finding {w}" for w in spec.get("findings_absent", []) if hit(w)]
    return errors


def run_step(step: dict[str, Any], work: Path, log: Any) -> list[str]:
    if "write" in step:
        for name, text in step["write"].items():
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        return []
    argv = [str(a) for a in step["run"]]
    # A report left by an earlier step must not satisfy this one.
    for name, spec in (step.get("files") or {}).items():
        if Path(name).is_file() and spec.get("exists") is not False:
            Path(name).unlink()
    env = {
        **os.environ,
        "XDG_CACHE_HOME": str(work / ".cache"),
        # Assertions read plain text: no wrapping, no colour.
        "COLUMNS": "200",
        "NO_COLOR": "1",
        **{k: str(v) for k, v in (step.get("env") or {}).items()},
    }
    result = subprocess.run(
        argv, cwd=step.get("cwd", work), env=env, capture_output=True, text=True,
        errors="replace", timeout=step.get("timeout", 180), check=False,
    )
    log.write(f"$ {' '.join(argv)}\n[exit {result.returncode}]\n{result.stdout}\n--- stderr\n{result.stderr}\n\n")
    wanted = step.get("exit", 0)
    allowed = wanted if isinstance(wanted, list) else [wanted]
    errors = []
    if result.returncode not in allowed:
        tail = (result.stderr or result.stdout).strip()[-600:]
        errors.append(f"exit {result.returncode}, expected {wanted}: {' '.join(argv)[:300]}\n      {tail}")
    streams = {"stdout": result.stdout, "stderr": result.stderr, "output": result.stdout + result.stderr}
    for name, text in streams.items():
        if step.get(name):
            errors += _check_text(text, step[name], name)
    for name, spec in (step.get("files") or {}).items():
        errors += check_file(Path(name), spec)
    return errors


def run_case(group: str, case: dict[str, Any], output: Path) -> dict[str, Any]:
    started = time.monotonic()
    # Outside the checkout: abicheck looks for `.abicheck.yml` in the parent
    # directories, and this lab's own one would change the answers.
    work = Path(tempfile.mkdtemp(prefix="acceptance-")).resolve()
    errors = [f"required tool {t!r} is not on PATH" for t in case.get("requires", []) if not shutil.which(t)]
    reached = False  # did a step run to its end and miss its expectation?
    if not errors:
        names = {"fx": str(FIXTURES_DIR / group), "work": str(work), "repo": str(REPO)}
        with (work / "steps.log").open("w", encoding="utf-8") as log:
            for number, step in enumerate(case["steps"], 1):
                ran = True
                try:
                    found = run_step(_subst(step, names), work, log)
                except (OSError, subprocess.TimeoutExpired) as exc:
                    found, ran = [str(exc)], False
                if found:
                    errors = [f"step {number}: {e}" for e in found]
                    reached = ran and bool(EXPECTATIONS & set(step))
                    break
    kept = output / group / case["id"]
    shutil.rmtree(kept, ignore_errors=True)
    kept.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(work, kept)
    gap = case.get("gap")
    if gap:
        status = "stale-gap" if not errors else "gap" if reached else "fail"
    else:
        status = "fail" if errors else "pass"
    return {
        "group": group, "id": case["id"], "title": case["title"], "status": status,
        "usecases": case.get("usecases", []), "gap": gap, "errors": errors,
        "seconds": round(time.monotonic() - started, 2),
    }


def select(groups: list[dict[str, Any]], only_groups: list[str], only: list[str], platform: str) -> list[tuple[str, dict[str, Any]]]:
    picked = [
        (g["group"], c) for g in groups for c in g["cases"]
        if (not only_groups or g["group"] in only_groups) and (not only or c["id"] in only)
        and platform in c.get("platforms", ["linux"])
    ]
    if not picked:
        raise CaseError("no case matches the selection; an empty run is not a pass")
    return picked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--group", action="append", default=[])
    parser.add_argument("--only", action="append", default=[])
    parser.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    parser.add_argument("--output", type=Path, default=REPO / "acceptance-results")
    parser.add_argument("--platform", default={"darwin": "macos", "win32": "windows"}.get(sys.platform, "linux"))
    args = parser.parse_args()
    try:
        picked = select(load_groups(), args.group, args.only, args.platform)
    except CaseError as exc:
        print(f"ERROR: {exc}")
        return 1
    output = args.output.resolve()
    with concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(lambda item: run_case(item[0], item[1], output), picked))
    for r in results:
        print(f"{r['status'].upper():9} {r['group']}/{r['id']} ({r['seconds']}s) {r['title']}")
        if r["status"] in ("fail", "stale-gap"):
            for error in r["errors"] or [f"declared gap no longer reproduces: {r['gap']}"]:
                print(f"    {error}")
    bad = [r for r in results if r["status"] in ("fail", "stale-gap")]
    output.mkdir(parents=True, exist_ok=True)
    (output / "summary.json").write_text(json.dumps({"results": results}, indent=2) + "\n", encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write("| Case | Result | Shows |\n|---|---|---|\n")
            for r in results:
                handle.write(f"| `{r['group']}/{r['id']}` | {r['status']} | {r['title']} |\n")
    print(f"{len(results) - len(bad)}/{len(results)} as declared, {sum(r['status'] == 'gap' for r in results)} known gap(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
