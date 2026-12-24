#!/usr/bin/env bash
# build.sh DEST [option...]: install one release of a three-library SDK.
#   -D<macro>       variation of sdk.h/core.c/extra.c (DROP_MUL, ADD_POW, MOVE_MUL)
#   without=<lib>   do not ship that library (core, algo, extra)
#   vendor=<dir>    libalgo takes core_mul from an external libvendor.so.3, built in <dir>
#   core_major=<n>  SONAME major of libcore (default 1)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
dest=$1; shift
defs=() skip="" core_major=1 vendor=""
for option in "$@"; do
  case $option in
    -D*) defs+=("$option") ;;
    without=*) skip+=" ${option#*=} " ;;
    vendor=*) vendor=${option#*=} ;;
    core_major=*) core_major=${option#*=} ;;
    *) echo "unknown option $option" >&2; exit 2 ;;
  esac
done
mkdir -p "$dest/lib" "$dest/include"
header() { gcc-14 -E -P -x c ${defs[@]+"${defs[@]}"} "$here/sdk.h.in"; }
header > "$dest/include/sdk.h"
link() { # name major extra-args
  local name=$1 major=$2; shift 2
  [[ $skip == *" $name "* ]] && return 0
  gcc-14 -g -shared -fPIC ${defs[@]+"${defs[@]}"} -Wl,-soname,"lib$name.so.$major" \
    -o "$dest/lib/lib$name.so.$major" "$here/$name.c" "$@"
}
link core "$core_major"
link extra 1
deps=()
for lib in "$dest"/lib/libcore.so.* "$dest"/lib/libextra.so.*; do [[ -e $lib ]] && deps+=("$lib"); done
if [[ $vendor ]]; then
  mkdir -p "$vendor"
  echo 'int core_mul(int a, int b) { return a * b; }' |
    gcc-14 -shared -fPIC -Wl,-soname,libvendor.so.3 -o "$vendor/libvendor.so.3" -x c -
  deps=("$vendor/libvendor.so.3")
fi
link algo 1 -Wl,--no-as-needed ${deps[@]+"${deps[@]}"}
