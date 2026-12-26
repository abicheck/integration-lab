"""The surface ledger: coverage comes from what runs, gaps are declared."""
import pytest

import check_surface_coverage as sc

TREE = {
    "compare": {"--output": "--output", "-o": "--output", "--header": "--header", "-H": "--header", "--set": "--set"},
    "project validate": {"--config": "--config"},
}


def test_argv_records_command_options_formats_and_config_keys():
    argv = ["abicheck", "compare", "a", "b", "-H", "x.h", "-o", "json=r", "--set", "scope.public=true"]
    assert sc.argv_coverage(argv, TREE, set()) == {
        "cli:compare", "cli:compare:--header", "cli:compare:--output", "format:compare:json",
        "cli:compare:--set", "config:scope.public",
    }


def test_two_word_commands_and_inline_values():
    assert sc.argv_coverage(["abicheck", "project", "validate", "--config=x"], TREE, set()) == {
        "cli:project validate", "cli:project validate:--config",
    }


@pytest.mark.parametrize("argv", [[], ["gcc", "compare"], ["abicheck"], ["abicheck", "nope"]])
def test_other_commands_cover_nothing(argv):
    assert sc.argv_coverage(argv, TREE, set()) == set()


@pytest.mark.parametrize("covered, gaps, expected", [
    ({"a"}, {"b": "why"}, []),
    ({"a"}, {}, ["UNDECLARED"]),
    ({"a", "b"}, {"b": "why"}, ["STALE_GAP"]),
    ({"a", "b"}, {"gone": "why"}, ["UNKNOWN"]),
])
def test_every_kind_of_drift_is_an_error(covered, gaps, expected):
    assert [e.split(":")[0] for e in sc.evaluate(["a", "b"], covered, gaps)] == expected


def test_shell_lines_with_continuations():
    script = "set -e\nX=1 abicheck compare a b \\\n  -H x.h\necho done"
    assert list(sc._run_lines(script)) == [["abicheck", "compare", "a", "b", "-H", "x.h"]]


def test_a_gap_needs_one_reason_only(tmp_path):
    path = tmp_path / "gaps.yaml"
    path.write_text("gaps:\n- {reason: r, ids: [a]}\n- {reason: s, ids: [a]}\n", encoding="utf-8")
    with pytest.raises(SystemExit):
        sc.load_gaps(path)


def test_every_committed_gap_has_a_reason():
    for path in (sc.GAPS_PATH, sc.KIND_GAPS_PATH):
        assert all(len(reason) > 20 for reason in sc.load_gaps(path).values())


KINDS = {"func_removed", "func_added", "var_removed"}


@pytest.mark.parametrize("want, counted", [
    (0, False), ({"in": [0]}, False), ({"in": [0, 1]}, False), ({"min": 0}, False), ({"len": 0}, False),
    ({"exists": False}, False), ({"ne": 1}, False), ([], False), ({"matches": "^[0-9]$"}, False),
    (1, True), ({"in": [1, 2]}, True), ({"min": 1}, True), ({"len": 2}, True), ({"ne": 0}, True), ({"matches": "^[1-9]"}, True),
])
def test_a_count_shows_its_kind_only_when_it_cannot_be_zero(want, counted):
    step = {"files": {"r": {"json": {"change_counts.func_removed": want}}}}
    assert sc.step_kinds(step, KINDS) == ({"func_removed"} if counted else set())


@pytest.mark.parametrize("step, expected", [
    ({"files": {"r": {"findings": [{"kind": "func_removed", "symbol": "f"}]}}}, {"func_removed"}),
    ({"files": {"r": {"json": {"bundle_findings.0.kind": "func_added"}}}}, {"func_added"}),
    ({"files": {"r": {"json": {"counts": {"func_removed": 1, "func_added": 0}}}}}, {"func_removed"}),
    ({"files": {"r": {"json": {"counts.func_removed": {"exists": False}, "a": {"ne": "func_added"}}}}}, set()),
    ({"files": {"r": {"contains": ["**func_removed**: gone"]}}}, {"func_removed"}),
    ({"stdout": {"contains": ["[func_added]"]}}, {"func_added"}),
    ({"files": {"r": {"findings_absent": [{"kind": "func_removed"}], "absent": ["func_added"]}}}, set()),
    ({"stdout": {"absent": ["func_added"]}}, set()),
    ({"write": {"p.yml": "func_removed: ignore"}}, set()),
    ({"files": {"r": {"contains": ["my_func_removed_note"]}}}, set()),
    # A pattern or a list that more than one kind satisfies requires none of them.
    ({"files": {"r": {"findings": [{"kind": {"matches": "^func_"}}]}}}, set()),
    ({"files": {"r": {"findings": [{"kind": {"matches": "^var_"}}]}}}, {"var_removed"}),
    ({"files": {"r": {"findings": [{"kind": {"in": ["func_removed", "func_added"]}}]}}}, set()),
    ({"files": {"r": {"findings": [{"kind": {"in": ["func_removed", "other"]}}]}}}, set()),
    ({"files": {"r": {"findings": [{"kind": {"in": ["func_removed"]}}]}}}, {"func_removed"}),
    ({"files": {"r": {"findings": [{"kind": "func_added", "symbol": {"matches": "^func_remov.d$"}}]}}}, {"func_added"}),
    ({"files": {"r": {"json": {"changes.0.symbol": "func_removed"}}}}, set()),
    ({"files": {"r": {"json": {"text": {"matches": "func_removed.*_Z1fv.*func_added"}}}}}, {"func_removed", "func_added"}),
    ({"files": {"r": {"json": {"text": {"matches": "_Z1fv (func_removed|func_added)"}}}}}, set()),
    ({"files": {"r": {"json": {"kinds": {"contains": "func_added"}}}}}, {"func_added"}),
])
def test_a_kind_counts_only_when_its_presence_is_required(step, expected):
    assert sc.step_kinds(step, KINDS) == expected


def test_manifest_findings_count_unless_forbidden_or_a_declared_gap():
    manifest = {
        "expected_gaps": [{"id": "g", "findings": [{"kind": "var_removed"}]}],
        "scenarios": [{"id": "s", "expect": {
            "findings": [{"kind": "func_removed"}],
            "forbidden_findings": [{"kind": "func_added"}],
        }}],
    }
    assert sc.manifest_kinds(manifest, KINDS, "scenarios") == {"kind:func_removed": {"scenarios:s"}}


def test_missing_kinds_are_listed_by_reason():
    ids = {"kind:func_removed": "`func_removed`", "kind:func_added": "`func_added`"}
    page = sc.render(ids, {"kind:func_removed": {"a/b"}}, {"kind:func_added": "no case yet"})
    assert "| `func_removed` | `a/b` |" in page
    assert "Not shown (1): no case yet\n\n`func_added`" in page
