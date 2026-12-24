"""The showcase must show real reports, and refuse to show stale ones."""
from __future__ import annotations

import json

import pytest

pytest.importorskip("markdown_it")

import build_showcase as showcase  # noqa: E402
from run_acceptance import load_groups  # noqa: E402


def _cases():
    return {c["id"]: (g["group"], c) for g in load_groups() for c in g["cases"]}


def test_every_story_names_a_real_case_and_a_file_it_writes():
    cases = _cases()
    doc = showcase.load_stories(showcase.STORIES, cases)
    for section in doc["sections"]:
        for story in section["stories"]:
            steps = json.dumps(cases[story["case"]][1]["steps"])
            files = [p["file"] for p in story.get("panels", [])] + list(story.get("depth_matrix", {}).values())
            assert [f for f in files if f not in steps] == [], story["case"]
            for path in story.get("diff", []):
                assert (showcase.REPO / path).exists()


def test_a_known_gap_is_never_shown_as_a_story():
    cases = _cases()
    doc = showcase.load_stories(showcase.STORIES, cases)
    assert [s["case"] for x in doc["sections"] for s in x["stories"] if cases[s["case"]][1].get("gap")] == []


def test_unknown_case_is_refused(tmp_path):
    path = tmp_path / "stories.yaml"
    path.write_text("sections: [{id: s, title: t, nav: n, text: x, stories: [{case: gone}]}]\ngithub: []\n")
    with pytest.raises(showcase.ShowcaseError, match="gone"):
        showcase.load_stories(path, _cases())


def test_commands_keep_exit_codes_and_drop_machine_paths():
    log = (
        "$ gcc-14 a.c -o a.so\n[exit 0]\n\n--- stderr\n\n\n"
        f"$ abicheck compare /tmp/acceptance-ab_12/a.so b.so -H {showcase.REPO}/x.h\n[exit 4]\nBREAKING\n--- stderr\n"
    )
    assert showcase.commands(log) == [("abicheck compare a.so b.so -H x.h", 4)]


def test_annotation_parts_are_decoded():
    raw = "::error file=/tmp/showcase-x1/main/include/m.h,line=10,title=ABI Break%3A func_removed::gone: f"
    assert showcase.annotation(raw) == {
        "level": "error", "title": "ABI Break: func_removed", "file": "main/include/m.h",
        "line": "10", "message": "gone: f"}
    assert showcase.annotation("::notice title=T::text")["file"] == ""
    with pytest.raises(showcase.ShowcaseError):
        showcase.annotation("plain text")


def test_missing_report_fails(tmp_path):
    with pytest.raises(showcase.ShowcaseError, match="did not write"):
        showcase.render_panel("text", tmp_path / "r.txt")


def test_reports_are_escaped(tmp_path):
    report = tmp_path / "r.txt"
    report.write_text('<script>alert("x")</script>')
    assert "<script>" not in showcase.render_panel("text", report)
    assert "<script>" not in showcase.render_panel("html", report)
    assert "<script>" not in showcase.render_diff("+<script>")


def test_depth_matrix_marks_what_a_level_does_not_see(tmp_path):
    def report(name, *kinds):
        path = tmp_path / name
        path.write_text(json.dumps({"changes": [
            {"kind": k, "symbol": "s", "severity": "risk", "description": k} for k in kinds]}))
        return path

    table = showcase.depth_matrix({"binary": report("b", "shallow"), "source": report("s", "shallow", "deep")})
    deep = table.split("<code>deep</code>")[1]
    assert deep.index("not seen") < deep.index('class="risk"')
    assert table.count("not seen") == 1


def test_diff_of_equal_sources_is_refused(tmp_path):
    (tmp_path / "a.h").write_text("int f();\n")
    with pytest.raises(showcase.ShowcaseError, match="do not differ"):
        showcase.source_diff(tmp_path / "a.h", tmp_path / "a.h")
