#!/usr/bin/env bash
# pack.sh TREE PACKAGE: pack an installed release as .tar.gz, .deb, .whl or
# conda .tar.bz2, chosen by PACKAGE's suffix.
set -euo pipefail
tree=$(realpath "$1") package=$(realpath -m "$2")
mkdir -p "$(dirname "$package")"
stage=$(mktemp -d); trap 'rm -rf "$stage"' EXIT
case $package in
  *.tar.gz) tar -C "$tree" -czf "$package" . ;;
  *.deb)
    mkdir -p "$stage/DEBIAN" "$stage/usr"
    cp -r "$tree"/. "$stage/usr"
    printf '%s\n' 'Package: labsdk' 'Version: 1.0' 'Architecture: amd64' \
      'Maintainer: Lab <lab@example.com>' 'Description: lab SDK' > "$stage/DEBIAN/control"
    dpkg-deb --root-owner-group -b "$stage" "$package" ;;
  *.whl)
    info=labsdk-1.0.dist-info
    mkdir -p "$stage/labsdk" "$stage/$info"
    cp -r "$tree/lib" "$stage/labsdk"
    printf '%s\n' 'Metadata-Version: 2.1' 'Name: labsdk' 'Version: 1.0' > "$stage/$info/METADATA"
    printf '%s\n' 'Wheel-Version: 1.0' 'Root-Is-Purelib: false' 'Tag: py3-none-linux_x86_64' > "$stage/$info/WHEEL"
    (cd "$stage" && python3 -m zipfile -c "$package" labsdk "$info") ;;
  *.tar.bz2)
    mkdir -p "$stage/info"
    cp -r "$tree"/. "$stage"
    echo '{"name": "labsdk", "version": "1.0", "build": "0", "subdir": "linux-64"}' > "$stage/info/index.json"
    tar -C "$stage" -cjf "$package" . ;;
  *) echo "unknown package type: $package" >&2; exit 2 ;;
esac
