"""build_output.py DIR PROFILE LIB...: a small abicheck-build/ directory with real libraries."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

root, profile, libs = Path(sys.argv[1]), sys.argv[2], sys.argv[3:]
targets, digests = [], {}
(root / "artifacts").mkdir(parents=True)
for lib in libs:
    headers = root / "headers" / lib
    headers.mkdir(parents=True)
    (headers / f"{lib}.h").write_text(f"int {lib}_api(void);\n")
    binary = f"artifacts/{lib}.so.1"
    subprocess.run(["gcc-14", "-g", "-shared", "-fPIC", "-x", "c", "-", "-o", root / binary],
                   input=f"int {lib}_api(void) {{ return 1; }}\n", text=True, check=True)
    targets.append({"id": lib, "binary": binary, "public_header_roots": [f"headers/{lib}"], "bundle": "sdk"})
    digests[binary] = "sha256:" + hashlib.sha256((root / binary).read_bytes()).hexdigest()
(root / "build-output.json").write_text(json.dumps({
    "schema": "abicheck.build-output/v1", "project": "lab/sdk", "targets": targets, "digests": digests,
    "profile": {"id": profile, "os": "linux", "arch": "x86_64", "build_system": {"name": "make"}},
}, indent=2))
