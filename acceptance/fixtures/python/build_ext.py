"""usage: build_ext.py OUT.so [compiler flag...]   (needs numpy for -DUSE_NUMPY)"""
import subprocess
import sys
import sysconfig
from pathlib import Path

out, *flags = sys.argv[1:]
includes = ["-I" + sysconfig.get_paths()["include"]]
if "-DUSE_NUMPY" in flags:
    import numpy

    includes.append("-I" + numpy.get_include())
Path(out).parent.mkdir(parents=True, exist_ok=True)
source = Path(__file__).with_name("ext.c")
subprocess.run(["gcc-14", "-g", "-shared", "-fPIC", *includes, *flags, str(source), "-o", out], check=True)
