#!/usr/bin/env bash
# sysroot.sh DEST VARIANT [LIBDIR]: a root holding app -> libmid -> libleaf, with no RPATH.
# VARIANT: base | added (leaf gains a function) | dropped (leaf loses leaf_b, used by mid)
#          | unused (leaf loses leaf_c, used by nobody) | missing (no libleaf at all)
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$1; variant=$2; dir=$root/${3:-usr/lib}
mkdir -p "$dir" "$root/usr/bin"
gcc-14 -g -shared -fPIC -nostdlib -Wl,-soname,libleaf.so.1 -D"$variant" -o "$dir/libleaf.so.1" "$here/leaf.c"
gcc-14 -g -shared -fPIC -nostdlib -Wl,-soname,libmid.so.1 -o "$dir/libmid.so.1" "$here/mid.c" \
  -Wl,--no-as-needed "$dir/libleaf.so.1" -Wl,--unresolved-symbols=ignore-all
gcc-14 -g -nostdlib -o "$root/usr/bin/app" "$here/app.c" -Wl,--no-as-needed "$dir/libmid.so.1" \
  -Wl,--unresolved-symbols=ignore-all
if [ "$variant" = missing ]; then rm "$dir/libleaf.so.1"; fi
