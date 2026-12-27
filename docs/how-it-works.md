# How the lab works

The mechanics behind the [README](../README.md), for people who change the
lab. Each part has a document of its own; this one shows how they fit.

## The checks on a pull request

| Workflow | What it does | Details |
|---|---|---|
| `abi-scan.yml` | The gate. Compares the pull request with its base commit at source depth, on the Bazel build. The only check meant to block a merge | [canonical-bazel-gate.md](canonical-bazel-gate.md) |
| `integration-shadow.yml` | Advisory. Builds the same sources with Bazel, CMake and Make and compares each with its own baseline, then with each other | [integration-profiles.md](integration-profiles.md) |
| `project-shadow.yml` | Advisory. The same checks declared in `.abicheck.yml` and run by abicheck's own `check-project.yml` | [below](#the-native-project-path) |
| `scenarios.yml`, `depth-scenarios.yml` | Small old/new pairs with a known answer | [scenarios-and-capabilities.md](scenarios-and-capabilities.md) |
| `acceptance.yml` | Real commands on real binaries, on Linux, Windows and macOS | [acceptance/](../acceptance/README.md) |
| `action-surface.yml`, `pr-delta.yml` | The GitHub Actions themselves, and a comment that shows only the pull request's own change | [surface-coverage.md](surface-coverage.md) |
| `showcase.yml` | Builds a page of abicheck's real output | [showcase.md](showcase.md) |

The first three rows are the build-system paths, drawn below. Only the first is meant to be
branch-required; the promotion criteria for the third are in
[roadmap.md](roadmap.md#promoting-the-native-project-aggregate).

```text
                         ┌──────────────────────────────┐
                         │  pull_request / push:main     │
                         └───────────────┬──────────────┘
                                         │
        ┌────────────────────────┬───────┴────────┬────────────────────────┐
        │ REQUIRED, LOAD-BEARING │    ADVISORY    │  ADVISORY (native,     │
        │                        │                │  promotion candidate)  │
        ▼                        ▼                ▼
 .github/workflows/     .github/workflows/   .github/workflows/
    abi-scan.yml       integration-shadow.yml  project-shadow.yml
 ┌──────────────────┐  ┌─────────────────────┐ ┌───────────────────────────┐
 │ real abicheck     │  │ ci/select_profiles  │ │ .abicheck.yml (topology)   │
 │ compare,d:source  │  │ (profiles.yaml +    │ │   │                        │
 │ base-SHA baseline │  │  event-policy)      │ │ baseline-ref               │
 │ coverage contract │  │   bazel cmake make  │ │   ci/baseline_resolution   │
 │ ── ONE verdict ── │  │   ci/run_profile.py │ │   │  (receipt: which       │
 └──────────────────┘  │   → abicheck-build- │ │   │   commit, which key)   │
                        │      <id>/ (staged) │ │ build (3 profiles)         │
                        │   → check_profile   │ │   → abicheck-build-<id>/   │
                        │   → coverage        │ │ restore-baseline           │
                        │   → profile receipt │ │   cache hit, ABI-equivalent│
                        │   integration_gate  │ │   ancestor, or rebuild     │
                        └─────────────────────┘ │   from the source commit   │
                                                 │ project (upstream          │
   scenarios.yml / scenarios-canary.yml          │   check-project.yml)       │
   depth-scenarios.yml                           │   plan → check cells →     │
   (scenario oracle, capability matrix,          │   reports → aggregate      │
    suppressions, consumer/aggregate checks)     │ plan-oracle                │
                                                 │   run-plan semantics +     │
                                                 │   negative aggregate proof │
                                                 └───────────────────────────┘
```

## The scanner version

Every ABICheck reference in every workflow resolves to the one reviewed pin in
[`ci/abicheck-version.yaml`](../ci/abicheck-version.yaml). GitHub cannot
interpolate a `uses:` ref from a file, so reusable-workflow references are
written out literally — `tests/test_abicheck_pin.py` fails if any of them
drifts from the reviewed value.

## The project under test

A small public C++ project, built unchanged (not copied) by all three build
systems. `.abicheck.yml` is the authoritative topology; this is what it
declares:

| Target | Kind | Sources | Role |
|---|---|---|---|
| `core` | library | `core_include/`, `internal/` | The native provider both libraries consume through an internal C ABI. A cross-DSO provider signature change is therefore a real break in its consumers, not just in itself. |
| `math` | library | `include/`, `src/` | The primary public library. |
| `strings` | library | `strings_lib/` | A second, independent public library. |
| `consumer-app` | app-consumer | `consumer/` | A real executable linking `math` and calling only a subset of its API, so consumer-scoped analysis has something narrower than the full export table to scope to. |
| `math-plugin-contract` | plugin-contract | `plugins/contracts/math-plugin.syms` | The symbol contract a plugin host must keep, checked independently of `math`'s own surface. |
| `sdk` | bundle | `core` + `math` + `strings` | The three-member release bundle, checked as one unit as well as per member. |

Each of those is checked on all three contract profiles, giving the 18
required/deferred cells the native run plan generates.

Alongside the C++ targets: `bindings/python/` is a real
scikit-build-core/pybind11 extension (`abicheck_lab_py`) with committed
`.pyi` stubs, and `//:math_shared` is a `cc_shared_library`-shaped variant
of `math` kept so that target shape is exercised too.

## The native project path

`.abicheck.yml` now declares the
customer-facing target/profile/check topology, and every profile producer
writes the upstream `abicheck.build-output/v1` format to
`abicheck-build-<profile>/build-output.json`. The former lab-specific receipt
is retained temporarily as `lab-build-output.json` only for the legacy parity
jobs. `.github/workflows/project-shadow.yml` validates the project and build
manifests with the upstream CLI, restores the exact PR-base `accepted-main`
baseline-set for every profile, then invokes upstream `check-project.yml` with
required/deferred target, consumer, plugin-contract, and bundle cells. The
established Bazel gate remains branch-required while the native aggregate earns
that repository-setting promotion.

The native topology now includes a real `core` provider consumed through an
internal C ABI by both `math` and `strings`, the three-member SDK bundle, the
executable consumer, and a math plugin symbol contract. The shadow asserts the
`DT_NEEDED` provider edges and runs the staged executable for all three GCC
build-system profiles. Product limitations that cannot yet be wired
truthfully—target-specific source-evidence routing, separate client compilers,
per-check runtime environments, and pybind cross-module internals—are recorded
as machine-readable `expected_gaps` in the scenario manifest instead of being
reported as covered.

`.github/workflows/project-baseline.yml` publishes generation-scoped
`accepted-main` baseline-sets to Actions cache on every main push, and every
pull-request project check resolves its baseline through
`ci/baseline_resolution.py`, which writes a **baseline-resolution receipt**
(uploaded as `baseline-resolution-<profile>`) naming every identity involved:

```json
{
  "requested_pr_base": "...",
  "selected_source_commit": "...",
  "cache_primary_key": "...",
  "cache_matched_key": "...",
  "manifest_project_ref": "...",
  "manifest_generation": 1,
  "reason_selected": "abi-equivalent-ancestor"
}
```

Three things can make the requested base and the baseline's own commit differ,
and the receipt distinguishes them rather than collapsing all three into one
`FileNotFoundError` on `baseline-set/manifest.json`:

- `exact-base` — the base commit's own published baseline was restored.
- `abi-equivalent-ancestor` — the base is separated from the restored
  baseline's commit only by commits touching nothing the ABI depends on.
  A bot-authored `chore: refresh ABICheck baseline` commit is the case that
  matters: it is pushed with automation credentials, so it starts no workflow
  run and can never own a baseline, and it rewrites only committed legacy
  `abi/` snapshots. The walk uses `git diff --no-renames` and stops at the
  first commit that changes anything else.
- `rebuilt-from-source-commit` — no usable baseline-set was in the cache, so
  one was rebuilt from the resolved source commit using *that commit's own*
  build recipe. Actions caches expire after seven idle days and are evicted
  under the repository's 10 GB budget, so a missing entry is routine; the
  accepted-main baseline is defined by its source commit, and the cache is
  transport. A rebuild is never receipted as a cache hit.

A prefix (`restore-keys`) match is a transport fallback only: the manifest's
`profile`, `project_ref`, and `baseline_generation` must still match exactly,
and an older unrelated cache is rejected as `wrong-project-ref` with both refs
printed. The staged result is uploaded under `check-project.yml`'s baseline
artifact convention. The run plan contains 18
required/deferred cells: three libraries, the consumer, the plugin contract,
and the SDK bundle across all three profiles; a negative aggregate oracle
proves that any missing required report fails coverage.

The one-time introduction PR has no baseline to resolve at all, because its
base commit predates the publisher workflow and so carries no `.abicheck.yml`
or profile build recipe to rebuild from either. The shadow detects that one
state from the base tree and runs build/manifest validation only. Every later
PR takes the resolution path above, which fails closed with a receipt when it
cannot produce an identity-matched baseline. Neither path ever manufactures a
PR baseline from the candidate under test: a rebuild always uses the resolved
accepted-main source commit's own tree, never this PR's.

## Evidence and deployment scenarios

The scenario oracle also contains two evidence/deployment demonstrations that
run as real binaries rather than mocked report fixtures. The
`l2-silent-l4-split-definition` scenario proves an unchanged header and export
table become `API_BREAK/odr_type_variant` at source depth, where two source
files of the library define a public struct differently. The
`runtime-floor-raised` scenario uses a locally versioned `LABRT_1.0`/`2.0`
provider and proves the same candidate is risk without a deployment matrix,
breaking on the 1.0 tier, and floor-compatible on the 2.0 tier. The Clang
plugin lane now explicitly requests source depth and rejects any produced
report whose effective depth or assurance does not prove L4 consumption.
The Python lane builds a real scikit-build-core/pybind11 wheel and then proves
that byte-identical `_core` extension modules still produce an `API_BREAK`
when the adjacent `.pyi` renames a keyword and removes its default. This keeps
native extension ABI evidence distinct from the Python API contract while the
pybind cross-module internals identity remains an explicit expected gap.

## Running the build-system checks locally

```bash
# Canonical Bazel build + real ABICheck source-depth comparison against the
# committed baseline (needs bazel and network access to install abicheck).
# `abicheck scan` no longer exists upstream (ADR-068); this is its
# replacement, the same shape the required gate runs:
bazel build //:math
pip install "abicheck @ git+https://github.com/abicheck/abicheck.git@$(sed -n 's/^sha: //p' ci/abicheck-version.yaml)"
abicheck compare abi/math.abicheck.json bazel-bin/libmath.so \
  --header new=include --sources new=. --depth source -o json=abicheck-report.json

# One multi-build-system profile: build, stage, and validate build-output.json
# only (ci/run_profile.py stops there — it does NOT run check_profile.py's
# ABI signal, the coverage contract, or emit a receipt; those are separate
# workflow steps, run manually below or via integration-shadow.yml):
python3 ci/run_profile.py --profile-id linux-x86_64-gcc14-cxx17-bazel
python3 ci/run_profile.py --profile-id linux-x86_64-gcc14-cxx17-cmake-ninja
python3 ci/run_profile.py --profile-id linux-x86_64-gcc14-cxx17-make-bear

# To also run the per-profile ABI signal against a committed baseline
# (bazel: the lab-only ELF signal, needs only nm/readelf; cmake/make: the
# REAL abicheck scanner via ci/real_scan.py, needs the same pinned
# abicheck + CastXML install as above -- see .github/workflows/
# integration-shadow.yml's "Install real abicheck scanner + pinned
# CastXML" step for the exact commands):
python3 ci/check_profile.py check --profile-id linux-x86_64-gcc14-cxx17-bazel \
  --target math --staged-dir abicheck-build-linux-x86_64-gcc14-cxx17-bazel \
  --baseline abi/profiles/linux-x86_64-gcc14-cxx17-bazel/math.abicheck.json \
  --out report-math.json

# Scenario oracle (needs bazel + abicheck on PATH):
python3 scripts/run_scenario.py
```

`ci/profiles.yaml` has the exact build command of each profile and the
compiler versions it needs (`apt-get install -y gcc-14 g++-14`).
