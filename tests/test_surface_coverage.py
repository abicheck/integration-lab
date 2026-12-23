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
    assert all(len(reason) > 20 for reason in sc.load_gaps().values())
