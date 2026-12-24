"""usage: debian_symbols.py OLD.so NEW.so OUT_DIR   (the documented Python API, no CLI exists)"""
import sys
from pathlib import Path

from abicheck.debian_symbols import (
    diff_symbols_files,
    format_diff_report,
    format_validation_report,
    generate_from_binary,
    load_symbols_file,
    validate_from_binary,
)

old_so, new_so, out = (Path(a) for a in sys.argv[1:])
for name, so, version in (("old", old_so, "1.0"), ("new", new_so, "1.1")):
    (out / f"{name}.symbols").write_text(generate_from_binary(so, version=version).format(), encoding="utf-8")
print("same release passed:", validate_from_binary(old_so, out / "old.symbols").passed)
upgraded = validate_from_binary(new_so, out / "old.symbols")
print("upgrade passed:", upgraded.passed)
print(format_validation_report(upgraded))
old, new = (load_symbols_file(out / f"{n}.symbols") for n in ("old", "new"))
print(format_diff_report(diff_symbols_files(old, new), "old.symbols", "new.symbols"))
