#!/usr/bin/env bash
# install.sh DEST RELEASE: build liblab.so and its header for one release (1-3).
# lib_old is deprecated in 2 and gone in 3; lib_flicker is missing from 2 only.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$1/include" "$1/lib"
gcc-14 -E -P -x c -DRELEASE="$2" "$here/lib.h.in" > "$1/include/lab.h"
gcc-14 -g -shared -fPIC -DRELEASE="$2" -Wl,-soname,liblab.so.1 -o "$1/lib/liblab.so.1" "$here/lib.c"
