"""usage: make_wheel.py DIR NAME-VERSION-TAG.whl [--requires REQ] ARCNAME=FILE..."""
import sys
import zipfile
from pathlib import Path

directory, filename, *rest = sys.argv[1:]
name, version, tag = filename.removesuffix(".whl").split("-", 2)
requires = ""
if rest[0] == "--requires":
    requires, rest = f"Requires-Dist: {rest[1]}\n", rest[2:]
info = f"{name}-{version}.dist-info"
members = {
    f"{info}/METADATA": f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n{requires}".encode(),
    f"{info}/WHEEL": f"Wheel-Version: 1.0\nGenerator: lab\nRoot-Is-Purelib: false\nTag: {tag}\n".encode(),
}
for item in rest:
    arcname, _, source = item.partition("=")
    members[arcname] = Path(source).read_bytes()
members[f"{info}/RECORD"] = "".join(f"{m},,\n" for m in [*members, f"{info}/RECORD"]).encode()
Path(directory).mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(Path(directory) / filename, "w", zipfile.ZIP_DEFLATED) as wheel:
    for arcname, data in members.items():
        wheel.writestr(arcname, data)
