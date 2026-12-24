"""Compile one consumer against a release's headers under C++14 and C++17.

usage: make_matrix.py INCLUDE_DIR VERSION OUT.json [STD...]
"""
import sys
from pathlib import Path

import yaml
from abicheck.probe_harness import load_probe_spec, run_probe_matrix
from abicheck.workflows.findings import write_matrix_snapshot

include, version, out, *stds = sys.argv[1:]
spec = {
    "name": "traits",
    "release_root": include,
    "configurations": [
        {"id": f"cxx{std}", "compiler": "g++-14", "flags": [f"-std=c++{std}", "-pedantic-errors", "-g"], "include_dirs": [include]}
        for std in stds
    ],
    "probes": [{"name": "width", "headers": ["traits.hpp"], "body": "int use() { return width(1) + traits_id(2); }"}],
}
path = Path(out).with_suffix(".yaml")
path.write_text(yaml.safe_dump(spec), encoding="utf-8")
write_matrix_snapshot(run_probe_matrix(load_probe_spec(path), library_name="traits", version=version), out)
