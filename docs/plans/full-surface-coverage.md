# Covering abicheck's whole surface

Goal: every feature the pinned abicheck offers is supported by this lab,
checked in CI and shown on a readable example, or is listed as a gap with a
reason. Current numbers: [surface-coverage.md](../surface-coverage.md).

## What was missing (December 2026)

| Finding | Consequence |
|---|---|
| The pin was about 400 commits behind upstream main | New options, report formats and Actions were never run |
| The canary and performance workflows had been red since November | Upstream regressions went unseen |
| Coverage was a hand-written list of CI jobs (`capabilities.yaml`) | Nothing noticed an option or Action that no job used |
| Most CLI options, config keys and composite Actions were never executed | abicheck's claims about them were untested here |
| Windows and macOS were not run at all | PE and Mach-O support was untested here |
| A pin change compared two scanner versions' snapshots | The gate refused every such pull request (exit 16) |
| `profile-baseline.yml` pushed without retrying | It failed whenever `baseline.yml` pushed first |

## Plan

| Phase | Result | Where |
|---|---|---|
| 0. Repair | Current pin, green canary, corrected scenario oracles | `ci/abicheck-version.yaml`, `scenarios/` |
| 1. Ledger | The surface is read from abicheck, coverage from what runs, gaps are declared | `ci/check_surface_coverage.py`, `acceptance/surface-gaps.yaml`, `acceptance/kind-gaps.yaml` |
| 2. Cases | Real commands on real binaries, on three systems | `acceptance/`, `acceptance.yml` |
| 3. Actions | Root Action inputs, composite Actions, reusable workflows | `action-surface.yml` |
| 4. Pull requests | Comments that show only the PR's own change | `abi-main.yml`, `pr-delta.yml` |
| 5. Pin changes | The base commit is captured again by the new scanner | `capture-baselines.yml`, `abi-scan.yml` |

`capabilities.yaml` still describes the older validation jobs by evidence
depth, frontend and toolchain. The ledger answers the other question: which
parts of abicheck are used at all.

## Keeping it complete

A pin change that adds an option, format, key, input, Action, use case or
finding kind fails
`acceptance.yml`'s `surface-coverage` job until someone adds a case or a
reasoned gap. A gap that starts to work fails it too.

## Needs a maintainer

- A published release. Release baselines, their attestation and
  `publish-baseline.yml` cannot run without one.
- Branch protection. GitHub reports `main` as unprotected, so no check
  can block a merge, including the `abi-scan.yml` gate.
