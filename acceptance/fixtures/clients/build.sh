#!/usr/bin/env bash
# build.sh DEST [drop-reset|add-mean|without-util]: install a two-library C++ SDK.
set -euo pipefail
dest=$1 change=${2:-}
mkdir -p "$dest/lib" "$dest/include"
reset_decl="void reset(Totals& totals);" reset_def="void reset(Totals& totals) { totals = {}; }"
mean_decl="double mean(const Totals& totals);" mean_def="double mean(const Totals& totals) { return totals.sum / totals.count; }"
if [[ $change = drop-reset ]]; then reset_decl="" reset_def=""; fi
if [[ $change != add-mean ]]; then mean_decl="" mean_def=""; fi
cat > "$dest/include/calc.hpp" <<EOF
#pragma once
namespace lab {
struct Totals { int count; double sum; };
Totals add(Totals a, double value);
$reset_decl
$mean_decl
}
EOF
echo 'namespace lab { int util_version(); }' > "$dest/include/util.hpp"
build() { g++-14 -g -std=c++17 -shared -fPIC -I "$dest/include" -Wl,-soname,"lib$1.so.1" -o "$dest/lib/lib$1.so.1" -x c++ -; }
build calc <<EOF
#include "calc.hpp"
namespace lab {
Totals add(Totals a, double value) { return {a.count + 1, a.sum + value}; }
$reset_def
$mean_def
}
EOF
if [[ $change != without-util ]]; then build util <<< 'namespace lab { int util_version() { return 1; } }'; fi
