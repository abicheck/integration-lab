"""The acceptance runner must not turn a missing or wrong answer into a pass."""
import json
import sys

import pytest

import run_acceptance as ra

PY = sys.executable


def case(steps, **extra):
    return {"id": "c", "title": "t", "steps": steps, **extra}


def report(tmp_path, document):
    path = tmp_path / "r.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


@pytest.mark.parametrize("want, ok", [
    ("BREAKING", True), ("COMPATIBLE", False),
    ({"in": ["BREAKING"]}, True), ({"ne": "BREAKING"}, False),
    ({"contains": "BREAK"}, True), ({"matches": "^API"}, False), ({"exists": False}, False),
])
def test_json_expectations(tmp_path, want, ok):
    assert (ra.check_file(report(tmp_path, {"verdict": "BREAKING"}), {"json": {"verdict": want}}) == []) is ok


@pytest.mark.parametrize("want", ["x", None, {"min": 0}, {"ne": "x"}, {"contains": "x"}])
def test_a_missing_key_satisfies_no_expectation(tmp_path, want):
    assert ra.check_file(report(tmp_path, {}), {"json": {"a.0.b": want}})


def test_findings_are_subset_matches(tmp_path):
    path = report(tmp_path, {"changes": [{"kind": "func_removed", "symbol": "f", "extra": 1}]})
    assert ra.check_file(path, {"findings": [{"kind": "func_removed", "symbol": "f"}]}) == []
    assert ra.check_file(path, {"findings": [{"kind": "func_removed", "symbol": "g"}]})
    assert ra.check_file(path, {"findings_absent": [{"kind": "func_removed"}]})


def test_findings_absent_needs_a_changes_list(tmp_path):
    assert ra.check_file(report(tmp_path, {"error": "x"}), {"findings_absent": [{"kind": "k"}]})


def test_a_report_the_command_did_not_write_fails(tmp_path):
    result = ra.run_case("g", case([
        {"write": {"r.json": '{"verdict": "BREAKING"}'}},
        {"run": [PY, "-c", ""], "files": {"{work}/r.json": {"json": {"verdict": "BREAKING"}}}},
    ]), tmp_path)
    assert result["status"] == "fail"
    assert "not produced" in result["errors"][0]


@pytest.mark.parametrize("code, gap, status", [
    (0, None, "pass"), (4, None, "fail"), (4, "upstream bug", "gap"), (0, "upstream bug", "stale-gap"),
])
def test_statuses(tmp_path, code, gap, status):
    extra = {"gap": gap} if gap else {}
    run = case([{"run": [PY, "-c", f"raise SystemExit({code})"], "output": {"absent": ["x"]}}], **extra)
    assert ra.run_case("g", run, tmp_path)["status"] == status


def test_a_missing_tool_fails_instead_of_skipping(tmp_path):
    run = case([{"run": [PY, "-c", ""], "exit": 0}], requires=["no-such-tool-xyz"])
    assert ra.run_case("g", run, tmp_path)["status"] == "fail"


@pytest.mark.parametrize("bad", [
    case([{"run": ["true"]}]),
    case([{"run": ["true"], "exits": 1}]),
    case([{"run": ["true"], "write": {"a": "b"}, "exit": 1}]),
    case([{"run": ["true"], "files": {"a": {"jsn": {}}}}]),
    case([{"run": ["true"], "exit": 1}], require=["gcc"]),
])
def test_malformed_cases_are_refused(bad):
    with pytest.raises(ra.CaseError):
        ra._validate_case(bad, "f.yaml")


def test_an_empty_selection_is_not_a_pass():
    with pytest.raises(ra.CaseError):
        ra.select([{"group": "g", "cases": [case([])]}], [], [], "windows")


def test_the_committed_cases_load():
    assert ra.load_groups()


def test_a_case_runs_outside_the_checkout_and_its_files_are_kept():
    # A configuration file above the output directory must not reach the case.
    output = ra.REPO / "acceptance-results" / "test-isolation"
    script = "import pathlib; pathlib.Path('cwd').write_text(str(pathlib.Path.cwd()))"
    try:
        assert ra.run_case("g", case([{"run": [PY, "-c", script], "exit": 0}]), output)["status"] == "pass"
        assert ra.REPO not in ra.Path((output / "g" / "c" / "cwd").read_text()).parents
        assert (output / "g" / "c" / "steps.log").is_file()
    finally:
        ra.shutil.rmtree(output, ignore_errors=True)


@pytest.mark.parametrize("step", [
    {"stdout": {"contains": [{"std:": None}]}}, {"files": {"r": {"absent": [1]}}},
])
def test_an_unquoted_needle_is_rejected(step):
    with pytest.raises(ra.CaseError, match="quote"):
        ra._validate_case(case([{"run": [PY], **step}]), "g")


def test_a_gap_case_that_breaks_before_its_expectation_is_not_the_gap(tmp_path):
    steps = [
        {"run": [PY, "-c", "raise SystemExit(1)"]},
        {"run": [PY, "-c", ""], "output": {"contains": ["x"]}},
    ]
    assert ra.run_case("g", case(steps, gap="upstream bug"), tmp_path)["status"] == "fail"


def test_a_gap_case_without_its_tool_is_not_the_gap(tmp_path):
    run = case([{"run": [PY, "-c", ""], "exit": 1}], requires=["no-such-tool-xyz"], gap="upstream bug")
    assert ra.run_case("g", run, tmp_path)["status"] == "fail"


@pytest.mark.parametrize("step", [
    {"run": ["no-such-tool-xyz"], "exit": 1},
    {"run": [PY, "-c", "import time; time.sleep(30)"], "exit": 1, "timeout": 0.2},
], ids=["does not start", "times out"])
def test_a_gap_case_whose_command_does_not_finish_is_not_the_gap(tmp_path, step):
    assert ra.run_case("g", case([step], gap="upstream bug"), tmp_path)["status"] == "fail"
