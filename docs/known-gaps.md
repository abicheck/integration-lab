# Known gaps

What the lab does not prove yet. [roadmap.md](roadmap.md) says what closes
these gaps and in what order. The parts of abicheck that no case runs are
listed in [surface-coverage.md](surface-coverage.md).

## Limits of the checks

- **Advisory checks of the Bazel build are red on some compatible changes.**
  On demonstration PR #1 (a new method) Bazel cells of `project-shadow.yml`
  end as unconfirmed: they compare at binary depth, and the Bazel library has
  no debug information to confirm types with. On PR #8 (a new inline function)
  the Bazel leg of `integration-shadow.yml` says `NOT_COMPARABLE`, because the
  header changed and that leg does not run the real scanner (next items). The
  gate, `abi-scan.yml`, is green on both.
- **The advisory integration gate is not a branch-protection gate.** It can
  fail for real reasons and still not block a merge, by design, until it
  earns that trust.
- **The per-profile checker runs the real ABICheck scanner for CMake and
  Make, not yet for Bazel's own leg of this advisory workflow.**
  `ci/check_profile.py` (via `ci/real_scan.py`) runs an actual
  `abicheck dump --depth source` / `abicheck compare` for the
  `cmake`/`make` profiles, using each profile's own `compile_commands.json`
  as `--build-info`, filtered to the target's own translation unit. For
  the `bazel` profile's leg of *this same advisory workflow*, it still
  diffs ELF dynamic symbols, symbol kinds and ABI-relevant data sizes,
  SONAME/loader filenames, and public-header content digests — a real
  signal, but one that **cannot** classify a struct/class layout change, a
  default-argument change, an inline/template body change, or any other
  source-level API change invisible at the binary symbol-table level.
  Bazel doesn't need the real-scanner leg here because it already has its
  own real, required gate in the separate `abi-scan.yml`.
- **Cross-build-system equivalence checking exists but is advisory only.**
  `ci/compare_build_outputs.py` (the `cross_build_equivalence` job)
  compares each pair of profiles' own staged output directly — exported
  symbols, SONAME, dynamic dependencies, public headers — and classifies
  every difference as a real public-contract mismatch or expected
  build-system bookkeeping. It is real (run against this repo's own three
  profiles, it found and this repo then fixed a genuine SONAME mismatch —
  see
  [integration-profiles.md](integration-profiles.md#cross-build-system-equivalence));
  a separate, still-open `abicheck_cross_check` finding (a real
  `abicheck compare` between Bazel's and CMake/Make's own built
  `libmath.so` reports `COMPATIBLE_WITH_RISK`, a DWARF/source-level
  difference the SONAME/symbol-table diff can't see on its own) remains.
  Like every other advisory job, none of this can block a merge.
- **Not every profile has a production release baseline.** Semantic
  scenario parity across build systems is now asserted rather than
  assumed: `scenario_parity` runs the suite under Bazel, CMake and Make
  and fails unless the same mutation yields the same normalized findings
  and verdict everywhere it ran (`scripts/check_scenario_parity.py`).
  Provenance — paths, timings, the producing build system's own
  bookkeeping — is excluded from that comparison by construction.
  `generated_header_removed_function`'s header comes from
  `fixtures/generated_header/gen_header.py` rather than a checked-in file
  -- the generic CMake/Make recipes now run the same generator (keyed off
  a `header_functions.txt` data file, cross-checked against the Bazel
  genrule's own function list by `tests/test_generated_header_parity.py`)
  before compiling, so all three build systems cover it. A scenario with
  no build-matrix entry at all still fails closed as "no build mapping
  declared" rather than being skipped quietly.
- **Make source evidence is fail-closed.** Bear and the generated
  `compile_commands.json` are mandatory for the Make contract profile; a
  missing tool, failed capture, or a compile database whose entries are not
  well-typed fails the profile before comparison rather than degrading to a
  binary-only green result.
- **The producer-compiler axis is exercised by scenario, not yet by
  profile.** `depth-scenarios.yml`'s `producer-compiler` job builds one
  fixture under gcc-14 and clang-18 and asserts each producer's own
  findings: the GCC side must name the exact symbol pair the width change
  produces, the Clang side must name nothing. It does **not** hand ABICheck
  a profile id, so it does not prove the native project path routes a
  per-profile cell's findings to the right profile — that is the
  `producer-attribution-through-project-path` expected gap. The
  `linux-x86_64-clang18-cxx17-cmake-ninja` profile is declared but is
  `contract: false` and not yet scheduled by `ci/event-policy.yaml`: a
  profile earns scheduling once `profile-baseline.yml` has published
  `abi/profiles/<id>/` for it, and until then adding it to an event set
  would make the fan-in gate red for a missing baseline rather than a real
  finding.
- **Wheel comparison covers everything except post-repair.**
  `depth-scenarios.yml`'s `python-wheel` job builds both wheels and runs
  `abicheck compare old.whl new.whl`, asserting extension and `.pyi`
  discovery inside the package, the Python API findings, bundled native
  library discovery, package-level added/removed extensions, and wheel
  tags/CPython ABI metadata. The separate `python-extension` job compares a
  standalone `_core` extension against adjacent stubs — a fast unit-level
  acceptance case, not wheel integration, and described as such.
  Post-repair behaviour, where auditwheel/delocate/delvewheel rewrites
  RPATHs and vendors libraries, is still
  [roadmap item 10](roadmap.md#declared-follow-ups).

## Declared gaps

Generated by `scripts/gen_capability_gaps.py --write` from `capabilities.yaml`
and `scenarios/manifest.yaml`. CI fails when it is out of date.

<!-- capability-matrix:gaps:start -->
_No `gap`/`planned` entries are currently declared in `capabilities.yaml`._

Expected gaps from `scenarios/manifest.yaml` -- scenarios that run and are expected to fall short, with the upstream issue and the phase they fall short in, rather than being reported as covered:

- **plugin-pack-reuse-scope-contract** (`expected_gap`): falls short at `plugin-pack-reuse` -- `baseline_is_castxml_extracted_but_the_l4_plugin_path_parses_with_clang` (upstream: `integration-lab#pack-reuse-scope-contract`)
- **replay-report-assurance-block** (`expected_gap`): falls short at `plugin-pack-reuse` -- `replay_report_carries_no_analysis_assurance` (upstream: `abicheck#scan-report-analysis-assurance`)
- **plugin-pack-producer-identity** (`expected_gap`): falls short at `plugin-pack-reuse` -- `pack_manifest_records_no_producer_identity` (upstream: `integration-lab#pack-producer-identity`)
- **producer-attribution-through-project-path** (`expected_gap`): falls short at `check-project` -- `clang_profile_not_a_contract_profile` (upstream: `abicheck#per-profile-cell-attribution`)
- **same-binary-clang-client-only-break** (`expected_gap`): falls short at `check-project` -- `consumer_compile_not_applied` (upstream: `abicheck#consumer-compile-execution`)
- **per-check-runtime-environment** (`expected_gap`): falls short at `project-plan` -- `environment_selector_not_supported` (upstream: `abicheck#per-cell-environment`)
- **pybind-cross-module-internals** (`expected_gap`): falls short at `compare` -- `binding_internals_identity_not_collected` (upstream: `abicheck#binding-abi-provider`)
- **target-specific-source-evidence-routing** (`expected_gap`): falls short at `check-project` -- `target_evidence_path_not_projected` (upstream: `abicheck#run-plan-build-output-projection`)
<!-- capability-matrix:gaps:end -->
