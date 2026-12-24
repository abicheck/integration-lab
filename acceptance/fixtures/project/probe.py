"""probe.py SPEC VERSION OUT: compile a probe matrix with the documented Python API."""
import sys

from abicheck.probe_harness import load_probe_spec, run_probe_matrix
from abicheck.workflows.findings import write_matrix_snapshot

spec, version, out = sys.argv[1:]
matrix = run_probe_matrix(load_probe_spec(spec), library_name="lab", version=version)
write_matrix_snapshot(matrix, out)
