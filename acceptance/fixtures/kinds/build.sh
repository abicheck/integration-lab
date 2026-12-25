#!/usr/bin/env bash
# build.sh NAME [compiler option...]: libv1.so and libv2.so from NAME/v1 and NAME/v2.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)/$1; shift
for v in v1 v2; do
  if [[ -e $here/$v/impl.cc ]]; then cc=g++-14 source=impl.cc; else cc=gcc-14 source=impl.c; fi
  "$cc" "$@" -g -shared -fPIC "$here/$v/$source" -o "lib$v.so"
done
