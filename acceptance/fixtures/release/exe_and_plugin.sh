#!/usr/bin/env bash
# exe_and_plugin.sh OLD NEW: an unchanged libcore plus an executable and a
# plugin without a .so name, each losing one export in NEW.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
for side in "$@"; do
  mkdir -p "$side/lib" "$side/bin" "$side/libexec"
  gcc-14 -g -shared -fPIC -Wl,-soname,libcore.so.1 -o "$side/lib/libcore.so.1" "$here/core.c"
  tool='int tool_keep(void) { return 1; } int main(void) { return 0; }'
  plug='int plug_keep(void) { return 1; }'
  if [[ $side == "$1" ]]; then
    tool+=' int tool_gone(void) { return 2; }'
    plug+=' int plug_gone(void) { return 2; }'
  fi
  gcc-14 -g -rdynamic -o "$side/bin/tool" -x c - <<< "$tool"
  gcc-14 -g -shared -fPIC -o "$side/libexec/render" -x c - <<< "$plug"
done
