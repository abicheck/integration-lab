#!/usr/bin/env bash
# Capture a profile's baselines from the pull request's base commit with the
# scanner installed now. Needed when the request moves the scanner pin:
# snapshots from two scanner versions are not comparable.
#
# usage: recapture_profile_baseline.sh PROFILE_ID BASE_SHA OUT_DIR
#
# Built in this checkout, not in a second one, so that both sides record the
# same source paths. The build and capture scripts are the current ones.
set -euo pipefail
profile=$1 base=$2 out=$3
if [ -n "$(git status --porcelain)" ]; then
  echo "::error::the checkout has uncommitted changes; refusing to switch commits" >&2
  exit 1
fi
head=$(git rev-parse HEAD)
mkdir -p "$out"
restore() {
  rm -rf "abicheck-build-$profile"
  git clean -fdqX buildsystems   # no object of the base commit may be reused
  git checkout --quiet --force "$head"
}
trap restore EXIT
git checkout --quiet --detach "$base"
git checkout --quiet "$head" -- ci scripts
python3 ci/run_profile.py --profile-id "$profile"
for target in math strings; do
  python3 ci/check_profile.py dump --profile-id "$profile" --target "$target" \
    --staged-dir "abicheck-build-$profile" --out "$out/$target.abicheck.json"
done
