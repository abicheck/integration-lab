# What should move from `abicheck-bazel-lab` into `abicheck`

**Lab revision reviewed:** `napetrov/abicheck-bazel-lab@d15f999c036711ac0f1f6d4399632ffabbff8eb9`  
**Lab migration target:** `abicheck/abicheck@6dadbe82141e64c7fe3d12b363e2ee2c78b4264b` (`main`, 2026-08-14)

The lab is now more than an example repository. It contains working reference implementations for Bazel target discovery, source-fact collection, coverage assurance, producer conformance, trusted baselines, multi-target aggregation, consumer-scoped checking, scenario oracles, compiler matrices, and performance measurement.

The intended product boundary is:

- the lab declares small targets, profiles, fixtures, and expected outcomes;
- `abicheck` owns collection, normalization, comparability, evaluation, reporting, and CI gating;
- normal users must not copy several hundred lines of workflow and lab-specific Python to get the reliable behavior demonstrated here.

## Already available in the migrated `abicheck/main`

These lab workarounds are now upstream and should be consumed rather than extended locally:

1. Native sticky PR comments for single-artifact `scan --against` reports.
2. Supplemental Bazel `cquery` during zero-config `--sources` collection.
3. Backend-independent `canonical_finding_id` and `finding_id:` suppression selectors.
4. `NEW_TARGET` / `allow-new-target` baseline lifecycle handling.
5. Prebuilt Clang-plugin artifact inputs with SHA-256 verification and safer Intel LLVM handling.

The migration therefore enables native `scan` comments, removes the custom poster, replaces the old scanner pins, and removes the duplicate PR canary. The remaining items below are the capabilities still demonstrated only—or more completely—in the lab.

---

# P0: correctness, security, and fail-closed behavior

## P0.1 Cross-producer constructor/destructor identity reconciliation

### Lab evidence

An unchanged constructor may be represented by CastXML as a synthetic key such as:

```text
__abicheck_ctor__Calculator()
```

while direct Clang uses a different declaration identity. A CastXML baseline compared with a Clang candidate has produced a Clang-only `func_removed` and a false `BREAKING` verdict.

`canonical_finding_id` is too late to solve this: it identifies an already-created finding, while the false finding is created during old/new declaration matching.

### Required upstream behavior

Add an ambiguity-safe constructor/destructor reconciliation tier after exact-key and real-mangled-name matching:

- qualified owner type;
- constructor versus destructor kind;
- canonical parameter types;
- copy/move/converting-constructor distinction;
- CV/ref/variadic/template identity where applicable;
- exactly-one-candidate rule;
- explicit match provenance;
- both sides marked consumed, preventing removal-plus-addition duplication.

Do not use broad display-name matching to merge distinct real mangled symbols.

### Acceptance criteria

An unchanged default constructor produces no removal in CastXML, direct-Clang, replay, or plugin profiles. A genuinely removed overload still reports a break. Ambiguous overload sets remain unmatched rather than guessed.

---

## P0.2 Explicit Bazel root-target scoping

### Lab evidence

The lab must run target-scoped queries itself:

```text
bazel cquery --output=jsonproto 'deps(//:math)'
bazel aquery ... 'deps(//:math)'
```

Using `deps(//...)` pulled unrelated fixture TUs into the `//:math` evidence pack. Changed-scope replay then selected irrelevant units and reduced source/export coverage.

Latest main now runs both `cquery` and `aquery`, but still has no requested-root-target input and still queries the whole workspace.

### Required upstream surface

Normalize these interfaces into one typed request:

```yaml
build_system: bazel
build_targets:
  - //:math
```

Support it in:

- `dump` and `scan`;
- the root GitHub Action;
- `collect-facts`;
- `check-target` / `check-project`;
- `.abicheck.yml` and run-plan cells;
- Python/service API.

Report requested roots separately from their transitive closure:

```json
{
  "root_targets_requested": ["//:math"],
  "root_targets_resolved": ["//:math"],
  "transitive_target_count": 31,
  "compile_unit_count": 1,
  "link_unit_count": 1
}
```

Unknown roots must fail clearly instead of silently falling back to `//...`. Root identity must participate in profile/comparability fingerprints.

### Acceptance criteria

Changing an independent fixture target does not alter selected TUs, graph nodes, export coverage, or the `//:math` snapshot.

### Lab code removable afterward

- manual `cquery` / `aquery` workflow steps;
- `scripts/build_bazel_evidence_pack.py` for normal scans;
- lab-side Bazel evidence-summary parsing.

---

## P0.3 Apply L3 build context to L2 public-header parsing

**Root cause traced to a specific, already-acknowledged gap upstream
(2026-08-15 follow-up audit).** Confirmed against `abicheck/abicheck`
directly, not by re-running the reported symptom alone: the L3→L2 fold
this section asks for *already exists and already works* — it is
`abicheck/service_input_resolution.py`'s `_seeded_compile_context()`
(P0.3, wired via `derive_l2_compile_context`/`resolve_header_compile_context`
in `abicheck/buildsource/l2_seed.py` and `header_compile_context.py`), and
`resolve_side_snapshot()` (the function that calls it) is used by *both*
`service_compare_pipeline.py`'s `resolve_compare_request` (the path
`compare`'s implicit-dump side takes) **and** `service_dump_pipeline.py`'s
`run_dump_request`. The gap is narrower and more specific than "the fold
doesn't exist": **the native `abicheck dump` CLI command never calls
`run_dump_request`/builds a `DumpRequest` at all.** `abicheck/cli.py`'s
`dump_cmd` (the ELF path) calls `cli_dump_helpers.perform_elf_dump()`
directly — a separate, older code path that builds its `CompileContext`
only from explicit `--ast-frontend`/`--compiler*`/`--sysroot`/`--nostdinc`
flags and never calls `resolve_side_snapshot`/`_seeded_compile_context`/
`derive_l2_compile_context` at all (confirmed by reading
`cli_dump_helpers.py` directly: no reference to any of those three
functions anywhere in the file). This is exactly what this lab's own
audit observed: a fresh `dump --sources ... --build-info ... --depth
source` snapshot's `parsed_with_build_context: false`/
`language_standard: ""` even with real L3 evidence supplied and embedded
into the snapshot — the evidence is collected and stored, but never
routed to the L2 header-AST invocation, because that invocation runs
through a code path the L3→L2 fold was never wired into. `compare`'s own
*implicit* dump of a live binary operand does not have this gap (it goes
through `resolve_compare_request` → `resolve_side_snapshot`), which is
why the lab's own report showed a real discrepancy between `dump`-produced
baselines and `scan`'s live-binary comparison path specifically.

Upstream's own `abicheck/AGENTS.md` already names this precise migration
as deferred, independently of this lab's audit — see its "Known gaps"
entry: *"the native `dump` CLI does not build a `DumpRequest` yet — see
G33's Phase 5 note for what that migration needs first"*. This lab's
audit is the first concrete end-to-end reproduction of the consequence
(a stale/context-free `dump` baseline that a context-aware `scan` then
reports `NOT_COMPARABLE` against for a project with otherwise-complete
evidence), which is worth keeping attached to that entry rather than
treated as a newly-discovered, independent gap. Not attempted as a fix in
this lab audit pass: migrating `dump_cmd`/`perform_elf_dump` (currently
at 1914 of `cli_dump_helpers.py`'s 2000-line hard cap — real headroom is
tight) to route through `run_dump_request` is a genuine architecture
change on the upstream side, not something this lab repository can fix
from its own workflow files.

### Lab evidence

A run can have complete L3 evidence—compiler, standard, macros, include order and compile units—while the public header is still parsed independently. The report then says build context exists but also emits header-parse-context drift.

This can describe the wrong API, not merely lower confidence. Macro-conditioned declarations and include-order-dependent configuration are common examples.

### Required upstream behavior

Resolve and persist a structured header parse context:

```json
{
  "source": "build_evidence",
  "root_target": "//:math",
  "compiler": {"family": "clang", "version": "18.1.3"},
  "language_standard": "c++17",
  "target_triple": "x86_64-unknown-linux-gnu",
  "defines": [],
  "undefines": [],
  "include_paths": [],
  "forced_includes": [],
  "abi_flags": [],
  "fingerprint": "sha256:..."
}
```

Resolution rules:

1. restrict compile units to requested root targets;
2. identify units that include each public header;
3. canonicalize compile contexts;
4. parse once when contexts are equivalent;
5. build a multi-context manifest or return `NOT_COMPARABLE` when materially different contexts exist;
6. never select an arbitrary first TU;
7. compare context fingerprints before interpreting header differences.

### Acceptance criteria

Supplying complete target evidence removes generic context drift because the context was actually applied. Changes in `-D`, `-U`, include order, `-std`, sysroot, compiler, standard library, or target triple produce explicit profile/build-context outcomes instead of phantom API changes.

---

## P0.4 First-class analysis assurance contract

### Lab evidence

The lab added `scripts/check_coverage_contract.py` because `depth: source` historically meant “attempt source collection,” not “prove source analysis was complete.” A run could return `COMPATIBLE` with zero resolved targets or no relevant parsed TUs.

The external checker is useful but reconstructs some semantics from counters and prose, and can still overclaim completeness when header context drift, reduced graph confidence, or fact-set incompatibility remains.

### Required report model

Compatibility verdict, assurance status, and gate decision must be separate:

```json
{
  "compatibility_verdict": "COMPATIBLE",
  "analysis_assurance": {
    "status": "complete",
    "requested_depth": "source",
    "effective_depth": "source",
    "root_targets": {
      "expected": ["//:math"],
      "resolved": ["//:math"]
    },
    "translation_units": {
      "selected": 1,
      "parsed": 1,
      "failed": 0,
      "skipped": 0
    },
    "exports": {
      "total": 6,
      "source_linked": 3,
      "classified_internal": 3,
      "unaccounted": 0
    },
    "header_context": {"status": "applied"},
    "fact_set": {"status": "comparable"},
    "source_graph": {"status": "complete", "degraded_passes": []}
  },
  "gate": {"decision": "pass"}
}
```

Assurance states should include:

```text
complete
partial
failed
not_comparable
not_requested
```

A CI policy must be able to require `complete` independently of whether the compatibility verdict is green.

### Required Action/service outputs

At minimum:

```text
compatibility-verdict
analysis-status
policy-gate-decision
coverage-status
root-targets-resolved
compile-units-parsed
unaccounted-exports
report-path
report-digest
```

### Acceptance criteria

No external script or regex over human-readable detail is needed to enforce requested analysis depth. A green compatibility result with partial analysis is visibly and machine-readably distinct from a complete green result.

### Lab code removable afterward

- `scripts/check_coverage_contract.py` as an independent semantic gate;
- custom coverage parsing in comment/report helpers.

---

## P0.5 Safe runtime verification boundary

**Status: resolved upstream, option 1.** `--verify-runtime` and the
`abicheck.runtime_probe` module it depended on are removed outright from
`abicheck/main` (it had already been reduced to a documented,
always-no-op safety stub -- `attempted=False` unconditionally -- before
removal); the `verify-runtime` inputs on the composite Action,
`actions/check-target`, and the `check-single`/`check-project` reusable
workflows are gone with it. This lab no longer passes `verify-runtime` to
any Action invocation; `consumer_scoped` (`abi-scan.yml`) relies on
static `--used-by` alone, per "Consumer/app-scoped validation" in
`README.md`. The section below is kept as the historical record of the
lab evidence and the two options this doc originally posed.

### Lab evidence

Executing a historical consumer with analyzed shared libraries through `LD_LIBRARY_PATH` loads constructors and other load-time code from artifacts under analysis. That is unsafe in ordinary PR CI and currently requires disabling `verify-runtime`.

### Required upstream design

Choose one clear contract:

1. keep runtime verification disabled/deprecated in the normal process; or
2. provide an isolated runner with an explicit trust boundary.

A real isolated mode requires, at minimum:

- disposable container or VM;
- no repository/cloud credentials;
- no writable host workspace;
- network disabled by default;
- read-only input mounts;
- CPU/memory/time/process limits;
- syscall/filesystem restrictions;
- explicit opt-in and clear report provenance;
- unsupported-platform behavior reported as `not_available`, never silently skipped.

Static `--used-by` analysis remains the safe default.

### Acceptance criteria

A normal `abicheck` invocation cannot execute analyzed code accidentally. Enabling runtime verification either selects a documented sandbox backend or fails before execution.

---

## P0.6 Fail-closed expected-check aggregation

**Status: resolved upstream (`abicheck aggregate --manifest`/`--run-plan`),
now wired up on the lab side too.** Upstream's per-CLI-cleanup changelog
(`--expect`/`--optional`/`--report-prefix` removed) replaced the inline
flag list with `--manifest PATH` (`{"targets": [{"id", "required"}]}`) or
`--run-plan PATH` (projected from `abicheck project plan`) as the one way
to declare an expected-target set, with `--discovered-only` remaining the
explicit opt-out for "no declared set, just report what showed up" — the
`completed`/`missing_required`/`missing_advisory`/... classification this
section originally asked for is `ExpectedTargets`'s own coverage axis
(`abicheck/aggregate.py`). `abi-scan.yml`'s `aggregate` job now builds a
`--manifest` declaring `math` `required: true` whenever `scan` judged the
PR ABI-relevant, instead of always running `--discovered-only`. `strings`
is deliberately left undeclared rather than given `required: false`: an
earlier revision of this fix did mark it `required: false` and a review
round caught that the coverage axis (`required`) and the gate axis are
independent in `abicheck aggregate` — a declared-but-not-required
target's own report still folds into the overall exit code once
discovered, which would have let a genuinely BREAKING `strings_lib`
compare fail this job despite `scan_strings`'s own best-effort posture.
`--on-unexpected-target warn` on the undeclared report is what actually
achieves "surfaced, never gating" — see README.md's "Multi-library
aggregate gate" section for the up-to-date description. The rest of this
section is kept as the historical record of the lab evidence that
motivated the ask.

### Lab evidence

The lab aggregate job discovers whatever report artifacts happen to exist. A required target/profile that produces no report can therefore disappear from aggregation while the aggregate remains green.

### Required upstream behavior

Aggregation must consume a declared run plan, not only discovered files:

```yaml
checks:
  - id: math-l4-replay
    target: math
    profile: l4-replay
    required: true
  - id: math-l4-plugin
    target: math
    profile: l4-plugin
    required: false
```

For every expected cell, aggregate must classify:

```text
completed
new_target
not_applicable
missing_required
missing_advisory
failed_to_analyze
not_comparable
```

Required missing reports fail closed. Advisory missing reports remain visible. The aggregate report must include expected, completed, skipped, missing, and failed counts.

### Acceptance criteria

Deleting or failing a required per-target report makes the aggregate gate fail even when all discovered reports are green.

---

## P0.7 Profile-specific baselines and comparability

### Lab evidence

The lab runs several materially different profiles but stores one baseline per library. That mixes product changes with compiler, language standard, AST frontend, source-fact producer, fact-set version, and build flags.

### Required upstream model

A baseline identity is:

```text
product state × platform × compile profile × evidence profile × contract profile
```

A profile fingerprint must include at least:

- compiler family/version/executable identity;
- target triple and data model;
- C/C++ standard;
- standard library;
- defines/undefines;
- ordered include paths and forced includes;
- ABI-affecting flags;
- AST frontend;
- source-fact producer and fact-set version;
- requested root targets;
- public-header/contract roots;
- requested/effective depth.

Comparisons across incompatible profiles should return `NOT_COMPARABLE`, not convert scanner/profile drift into compatibility findings.

Recommended storage shape:

```text
baselines/
  math/
    gcc17-cxx17-castxml-l2/
    clang18-cxx17-clang-l2/
    clang18-cxx17-replay-l4/
    clang18-cxx17-plugin-l4/
```

Cross-profile analysis belongs to producer conformance, not product compatibility.

### Acceptance criteria

Every compatibility comparison uses the same profile on both sides. Profile mismatches are explicit and cannot silently pass or produce ordinary ABI break findings.

---

# P1: productization of proven lab integrations

## P1.1 Bazel declared-output rules/aspect

The lab’s `tools/abicheck/facts.bzl` solves a real Bazel correctness issue: plugin facts written as an undeclared compile side effect disappear on cache hits and are invisible to sandbox/remote execution.

Upstream a supported Bazel integration—either under `contrib/bazel` or as `rules_abicheck`—with:

- a facts aspect over C/C++ targets;
- declared tree-artifact output per TU;
- output groups and a merged facts pack;
- target/dependency propagation;
- generated-header support;
- exact compile variables from `cc_common`;
- correct handling of public roots carried as `-isystem`;
- compiler/plugin identity in the action key;
- local/remote cache and sandbox tests;
- no undeclared filesystem writes.

Normal user flow should become approximately:

```text
bazel build //tools/abicheck:math_facts
abicheck scan --build-info bazel-bin/tools/abicheck/math_facts ...
```

Lab code removable: `tools/abicheck/facts.bzl`, its wrapper BUILD targets, and custom plugin-facts collection workflow steps.

---

## P1.2 First-class producer conformance command

The lab has two useful comparisons that are not ordinary ABI comparisons:

- CastXML versus direct Clang;
- replay versus compiler plugin.

Add a command such as:

```text
abicheck conformance compare left.json right.json -o conformance.json
```

Match by `canonical_finding_id` and structured evidence identity, not raw prose. Classify:

```text
semantic_agreement
textual_spelling_difference
coverage_asymmetry
producer_only_finding
fact_set_mismatch
probable_producer_bug
not_comparable
```

Conformance must never masquerade as the library’s compatibility verdict. It is a producer-quality result with its own status and CI policy.

Lab code removable: `scripts/render_conformance_report.py` and duplicated matching rules.

---

## P1.3 Per-check profile axes in `.abicheck.yml` and run plans

The reusable project workflow must represent each target/profile cell without hand-written jobs. Per-check fields need to include:

- target and build targets;
- compile profile/toolchain binding;
- requested depth;
- AST frontend;
- source-fact producer;
- contract mode;
- policy/suppressions;
- required versus advisory;
- baseline channel/profile/generation;
- gate mode (`local`, `deferred`, `advisory`).

The lab should ultimately express its matrix declaratively and invoke one reusable `check-project` workflow.

---

## P1.4 Canonical baseline serialization

The lab’s schema-unaware baseline normalization once removed a required field. Upstream a canonical serializer instead of requiring JSON surgery:

```text
abicheck dump --canonical \
  --provenance-output run-provenance.json \
  -o baseline.abicheck.json
```

Semantic baseline should retain ABI/API facts, profile and contract fingerprints, producer/fact-set identity, normalized source locations, assurance summary, schema version, and semantic digest.

Move timestamps, runner IDs, temporary paths, elapsed time, cache metrics, execroot paths, and host-specific details to a provenance sidecar.

Acceptance criterion: two equivalent extractions produce the same semantic digest without external normalization.

---

## P1.5 Trusted baseline retrieval from the exact PR base

The lab correctly reads a committed baseline with:

```text
git show <pull_request.base.sha>:<baseline-path>
```

so a PR cannot edit both the ABI and its own baseline and pass against the modified file.

Upstream reusable workflows should provide this as a normal baseline source, including:

- exact base SHA/ref in the report;
- file/artifact digest verification;
- explicit failure when the trusted baseline cannot be resolved;
- fork-safe/read-only behavior;
- compatibility with accepted-main and release-contract channels.

---

## P1.6 Target-aware changed-path relevance

The lab avoids workflow-level `paths:` filters because a required workflow that never triggers remains pending. It always starts, computes relevance inside the job, uses `git diff --no-renames`, and narrows build-file relevance through Bazel’s actual load graph.

Upstream reusable workflows should own this behavior and return a structured skip result while still completing the required check.

Required cases:

- relevant file renamed to an irrelevant path;
- generated/public header changes;
- BUILD/.bzl files inside and outside the target’s load graph;
- target addition/removal;
- source/config changes that affect one target but not another.

---

## P1.7 Historical consumer-scoped compatibility recipe

The lab correctly builds the already-deployed consumer and old library from the PR base SHA. Rebuilding the consumer from PR head can hide a real break by linking it against the new mangled symbol.

Add a reusable Action/workflow recipe for:

```text
old consumer + old library from trusted base
candidate library from PR head
static --used-by analysis
optional isolated runtime verification
```

The report should state whether the consumer is historical or a bootstrap fallback. A HEAD-built fallback must never be presented as equivalent evidence.

---

## P1.8 Stable Action and service outputs

The lab currently reads reports and step outcomes in custom scripts. Expose stable outputs for orchestration:

```text
compatibility-verdict
analysis-status
gate-decision
baseline-outcome
not-comparable-reason
report-path
report-digest
profile-fingerprint
scope-fingerprint
root-targets-resolved
suppressed-count
```

All front ends—CLI, Action, reusable workflows, Python API and service API—must normalize into one evaluation request and emit equivalent semantics.

---

# P2: validation, maintenance, and observability

## P2.1 Manifest-driven end-to-end scenario oracle

Upstream a compact scenario runner based on the lab’s manifest. An oracle should assert more than the top-level verdict:

- required/forbidden finding kinds;
- canonical finding IDs or stable symbol identities;
- suppressed identities and remaining gating identities;
- assurance status;
- root targets and TU counts;
- profile/comparability outcome;
- unexpected findings;
- report/schema validity.

Add source-level scenarios for macro changes, inline/template body changes, private implementation changes, generated headers, unrelated Bazel targets, parse failures, graph degradation, fact-set mismatch, missing required reports, new targets, and stale suppressions.

The scenario suite belongs in `abicheck` tests/examples; the lab remains an external canary.

---

## P2.2 Scheduled fresh-main and stale-suppression canary

The lab’s scheduled scenario canary tests the pinned consumer integration against current `abicheck/main`. Productize the general pattern:

- re-run saved oracles against a candidate scanner;
- identify verdict drift separately from infrastructure failure;
- audit suppression rules that matched zero findings;
- classify desired detector improvement versus probable regression;
- produce a scanner-upgrade report before pins/baseline generations move.

---

## P2.3 Performance and cache benchmarks

The lab measures cold/warm Bazel and `abicheck` behavior. Upstream benchmarks should record:

- exact scanner/toolchain SHA;
- repeated median and p95;
- variance;
- wall time and peak RSS;
- Bazel query/build time;
- L2 extraction time;
- L4 replay/plugin time;
- compare/report time;
- pack/snapshot size;
- selected/parsed TUs;
- cache hit ratio;
- replay versus plugin.

Use explicit regression thresholds and retain machine-readable history.

---

## P2.4 Compiler, standard, frontend, and producer matrix

Turn the lab matrix into a reusable profile matrix rather than independent hand-written jobs. Each report must carry the resolved profile and compare only against its matching baseline.

Minimum axes demonstrated by the lab:

- GCC versus Clang;
- C++17 versus C++20;
- CastXML versus direct Clang;
- replay versus plugin;
- Intel LLVM/ICX experiments where supported.

The matrix should distinguish compatibility failures from expected profile divergence and producer-conformance failures.

---

## P2.5 Repository and baseline-chain integrity

The lab also demonstrates that the checker is only as trustworthy as its CI chain. Provide guidance/tests for:

- protected default branch;
- CODEOWNERS/rulesets for baselines, policies, suppressions and workflows;
- minimal token permissions;
- immutable exact Action pins;
- baseline digest/attestation;
- trusted-base retrieval;
- no PR-controlled baseline self-approval;
- no untrusted artifact execution;
- report provenance and scanner SHA.

---

# Lab-to-product deletion map

Once the corresponding upstream work lands and is validated, the following lab components should shrink or disappear:

| Lab component | Upstream replacement |
|---|---|
| Manual Bazel `cquery` / `aquery` steps | Typed root-target-scoped Bazel collection |
| `scripts/build_bazel_evidence_pack.py` | Built-in Bazel adapter/pack creation |
| `scripts/check_coverage_contract.py` | `analysis_assurance` plus assurance gate |
| `tools/abicheck/facts.bzl` | Supported `rules_abicheck`/contrib Bazel aspect |
| `scripts/render_conformance_report.py` | `abicheck conformance compare` |
| ~~`scripts/render_scan_comment.py`~~ (deleted 2026-09-29) | Native compare-mode PR comment (the gate now runs `mode: compare`) |
| Custom sticky-comment GitHub Script | Native Action comment support |
| Baseline JSON normalization script | Canonical serializer + provenance sidecar |
| Discovered-only aggregate wiring | Run-plan-aware fail-closed aggregate |
| Hand-written target/profile jobs | Declarative `.abicheck.yml` + `check-project` |
| Historical-consumer worktree shell | Reusable consumer-scoped workflow |
| Custom performance summary logic | Upstream benchmark schema/renderer |

The lab should retain only small fixtures, profile declarations, expected outcomes, and external canary workflows.

---

# Recommended implementation order

## Wave 1: correctness and security

1. Cross-producer constructor/destructor matching.
2. Explicit Bazel root-target scoping.
3. Apply L3 build context to L2 parsing.
4. Structured assurance contract and gate.
5. Safe runtime-verification boundary.
6. Expected-check fail-closed aggregation.
7. Profile-specific baseline comparability.

## Wave 2: product integration

8. Per-check profile axes in configuration/run plans.
9. Supported Bazel declared-output aspect/rules.
10. Canonical baseline serializer.
11. Trusted-base and historical-consumer reusable workflows.
12. Stable Action/service outputs.
13. First-class producer conformance.

## Wave 3: validation and maintenance

14. Upstream scenario oracle.
15. Scanner-upgrade/stale-suppression canary.
16. Performance regression suite.
17. Reusable compiler/frontend/producer matrix.
18. CI/baseline integrity guidance and checks.

---

# Definition of done

The lab can be considered a thin, representative integration only when all of the following hold:

1. An unchanged library produces semantically equivalent results in CastXML, direct-Clang, replay, and plugin profiles.
2. No false synthetic-constructor removal remains.
3. Requested Bazel roots—not `//...`—determine targets, TUs, graph, and coverage.
4. Complete build evidence is actually applied to public-header parsing.
5. Compatibility verdict, analysis assurance, and policy gate are separate structured results.
6. Missing required per-target/profile reports fail aggregate CI.
7. New targets produce `NEW_TARGET`, not an unreported skip.
8. Analyzed binaries are never executed in ordinary PR CI.
9. Baselines are profile-specific and cross-profile pairs are `NOT_COMPARABLE`.
10. Producer comparisons use a conformance result, not a library compatibility verdict.
11. Baseline serialization is deterministic without external JSON rewriting.
12. A trusted baseline is resolved from immutable base/release state.
13. Historical consumer analysis uses the deployed consumer, not a PR-head rebuild.
14. The normal user workflow reduces to: build, run configured checks, aggregate, publish.
15. The lab no longer owns duplicate implementations of product semantics.

---

# 2026-08-21 follow-up: no first-class build-system/generator identity in `build-output.json`

**Context:** PR1 of a new, separate multi-build-system integration effort
(`ci/profiles.yaml`, `ci/backends/{bazel,cmake,make}.py`,
`buildsystems/{cmake,make}/`, `ci/emit_build_output.py`) adds a second and
third build system -- CMake+Ninja and a handwritten Makefile -- alongside
the existing, still-sole-required Bazel build, each staging a canonical
`abicheck-build-<profile-id>/build-output.json` per profile (see
`ci/schemas/build-output.schema.json` and README.md's "ABICheck
Integration Lab: multi-build-system profiles" section). Neither new build
system is wired to an ABICheck scan yet (that is later-phase scope, not
this PR's) -- this entry documents a gap the *staging* work already
surfaced, independent of when scanning lands.

**Gap:** nothing in abicheck's own report/dump/build-evidence schema has a
first-class field for "which build system, and which generator, produced
this build evidence" (P0.7's own profile-fingerprint list above --
compiler family/version, standard, target triple, etc. -- has no
`build_system`/`generator` entry either, and P0.2's `build_system: bazel`
request shape is scoped to Bazel-target-resolution specifically, not a
general build-system-identity field every evidence-producing profile
would populate). A `BuildEvidence`/`BuildSourcePack`-shaped object
produced from a CMake+Ninja or Make build today has no standard place to
record "this evidence came from CMake, generator Ninja" versus "this
evidence came from a handwritten Makefile" versus Bazel's own
`bazel cquery`/`bazel aquery` shape -- a consumer has to infer it
out-of-band (a profile-id naming convention, a sidecar file) rather than
reading it off the evidence object itself.

**Lab-side workaround, current state:** this PR encodes the missing
identity two ways, neither of which is a report-schema field abicheck
itself understands:

1. **`profile.id`** (`ci/profiles.yaml`, e.g.
   `linux-x86_64-gcc14-cxx17-cmake-ninja`) -- a naming convention, not a
   structured field; a consumer has to parse the id string to recover
   `backend=cmake`/`generator=Ninja`.
2. **`provenance/build-system.json`** (written per staged profile by
   `ci/emit_build_output.py`, from each `BuildBackend.describe()`) -- a
   real structured object (`{"backend": "cmake", "generator": "Ninja",
   "compiler": {...}, "cmake_version": "...", "cxx_version": "..."}` for
   the CMake profile; the equivalent shape for `bazel`/`make`), but it
   lives as a sidecar file next to `build-output.json`, not as a field
   `build-output.json`'s own `schema_version: 1` shape declares --
   `ci/schemas/build-output.schema.json`'s own top-level docstring already
   flags this as provisional for exactly this reason.

**What upstream should provide instead (aligned with P0.7 above, not a new
ask):** extend the profile-fingerprint model P0.7 already specifies with
an explicit `build_system: {name, generator}` field (`name` one of at
least `bazel`/`cmake`/`make`/`msbuild`/..., `generator` populated only
where the build system has one -- e.g. CMake's `Ninja`/`Unix Makefiles`,
null for Bazel/Make, which don't have a separate generator concept), so
`BuildEvidence`/`BuildSourcePack`/a report's own build-context object
carries build-system identity as a first-class, machine-readable field
across every producer, the same way P0.7 already asks for compiler
family/version/standard identity. Once that lands, this lab's own
`profile.id`-encodes-it-in-the-string-plus-sidecar-file workaround
(`provenance/build-system.json`) becomes redundant and should be replaced
by reading the field directly out of whatever evidence object a future
PR's ABICheck-scanning phase actually feeds into `abicheck scan`/`compare`
for the CMake/Make profiles.

---

# 2026-08-21 follow-up: PR2's ABI check is a symbol-table diff, not the real scanner -- because the real scanner is unreachable, not by choice

**2026-08-21 update: resolved for cmake/make, not a general pattern to
follow for bazel's own advisory leg.** A later session's own sandbox DID
have network access (`pip download`/`pip install` against the exact pinned
`abicheck @ git+https://github.com/abicheck/abicheck.git@6fb85361cf4cea67
a2f444bc097cfe24cd2d99c3` URL both succeeded), confirming this entry's own
"a real CI run does have network access and could install the real
scanner" prediction. `ci/real_scan.py` now runs a real `abicheck dump
--depth source`/`compare` invocation for the cmake and make profiles,
verified end-to-end against this repo's own real CMake+Ninja build: a
self-comparison reports `NO_CHANGE`, and a real function removal from
`src/math.cc`/`include/abicheck_lab/math.h` reproducibly reports
`BREAKING` via `abicheck compare` -- not the symbol-table mechanism this
entry originally documented. `ci/check_profile.py`'s nm/readelf mechanism
(the rest of this entry, kept as the historical record of what it is and
is not) remains in place only for the Bazel profile's own leg of this same
advisory workflow -- Bazel already has its own real, required gate in
`abi-scan.yml`, so its leg here never needed the real-scanner path this
update describes. One integration detail worth recording for anyone
repeating this: both CMake's and Make's own `compile_commands.json`
describe the whole project (all of `math`/`strings`/`consumer` in one
database), and handing the unfiltered database to `abicheck dump -H
<target's header dir>` fails closed with a real, correct error -- the
consumer's own TU also includes the target's public header under a
materially different compile context (`-fPIE` vs the library's own
`-fPIC`), so abicheck refuses to guess which context to parse the header
under, exactly analogous to this doc's own P0.2 entry for Bazel's
`deps(//...)` scope. `ci/real_scan.py`'s `filter_compile_db_for_target`
pre-filters the database to the target's own translation unit before it
reaches `abicheck dump`, the same way Bazel's own target-scoped
`cquery`/`aquery` already does for that profile.

**Context:** PR2 of the multi-build-system integration effort wires an
actual ABI comparison into all three `ci/profiles.yaml` profiles
(`ci/check_profile.py`, per-profile receipts via
`ci/emit_profile_receipt.py`, a profile-aware coverage contract via
`ci/check_profile_coverage.py`, and an advisory `integration_gate` job in
`.github/workflows/integration-shadow.yml`), still entirely non-gating
(`.github/workflows/abi-scan.yml`'s own required Bazel gate is untouched).

**Gap:** the real `abicheck` scanner this lab otherwise depends on
everywhere else (`abi-scan.yml`'s `pip install abicheck @ git+https://
github.com/abicheck/abicheck.git@...`) requires network access to install,
and this PR's own development/validation sandbox has none (verified, not
assumed: `pip download` against that exact git+https URL times out with no
response, and `python3 -c "import abicheck"` fails -- nothing under
`tools/abicheck/` is a vendored copy of the scanner itself, only Bazel glue
that *feeds* the external CLI a source-fact pack). A real CI run of this
repo's own GitHub Actions runners does have network access and could
install the real scanner, but PR2's own local validation could not depend
on that, and the task that produced it was explicit: do not fake or stub
the real scanner's behavior.

**What PR2 does instead, honestly:** `ci/check_profile.py` diffs each
staged shared library's **dynamic symbol table** (`nm -D`/`readelf`,
present on every runner already, no install needed) between a committed,
per-profile baseline and the freshly built candidate, plus a content-hash
diff of the target's staged public headers. This is a real, source-of-truth
ABI compatibility signal -- not a mock -- verified end-to-end against real
compiled output for all three profiles (Bazel, CMake+Ninja, Make), on both
the happy path (identical source -> `NO_CHANGE` against every profile's own
baseline) and a real regression (a function removed from `src/math.cc`/
`include/abicheck_lab/math.h` -> `BREAKING`, symbol correctly named in the
report). It compares exported symbols added/removed, a data symbol's ELF
type/size (a code symbol's compiled size is deliberately ignored -- it
legitimately changes on every ordinary recompile and isn't ABI-relevant on
its own), and the library's SONAME (or, when no SONAME exists at all --
Bazel's `cc_shared_library` outputs -- its on-disk loader filename
instead); any of those changing is `BREAKING`. It cannot catch anything
invisible at the symbol-table/SONAME level -- a struct/class layout change
with no symbol rename, a default-argument change, an inline-body change, a
template instantiation change. `ci/check_profile.py`'s own module
docstring documents this in full; `public_headers_changed` in every report
is the honest "something in the API surface changed that this mechanism
cannot itself classify" signal, always surfaced, never silently dropped --
when a header changed and nothing else did, the verdict is `NOT_COMPARABLE`
(not `COMPATIBLE`), reported as unclassified rather than as a proven
compatible change.

**What upstream/this lab should do once a real scanner is reachable from
this integration's own CI/dev environment (a later PR, not blocked on
anything upstream -- this is purely an environment gap, not a product
gap):** replace `ci/check_profile.py`'s nm/readelf mechanism with a real
`abicheck compare`/`scan` invocation for the CMake/Make profiles too (the
same P0.2/P0.7 profile-fingerprint and root-target-scoping asks already
listed above apply directly -- CMake's `compile_commands.json` and Make's
`bear`-generated equivalent are both legitimate `--build-info`-shaped
inputs once abicheck accepts a non-Bazel build-evidence source), and retire
the symbol-table-only baselines under `abi/profiles/<id>/` in favor of real
`abicheck dump` snapshots, the same way `abi/math.abicheck.json` already
is for Bazel. `ci/check_profile.py`'s own `dump`/`check` CLI shape (and
`ci/emit_profile_receipt.py`/`ci/render_integration_gate.py`'s receipt/gate
plumbing around it) should stay useful as the integration seam either way --
only the comparison mechanism inside `check_profile.py` needs replacing,
not the profile/receipt/gate architecture built around it.

---

# 2026-08-21 follow-up: no cross-build-system public-contract equivalence primitive upstream

**2026-08-21 update: the SONAME finding this entry describes is fixed on
the lab side -- twice, in two different directions.** First fixed by
aligning CMake/Make to Bazel's existing no-SONAME shape (dropping their
own SONAME entirely). Revisited and fixed the other way instead: a real
shared library should carry a SONAME for correct dynamic-linker identity,
so lacking one everywhere was the wrong convergence point. All three now
set an identical, explicit SONAME equal to each library's own on-disk
filename (`libmath.so`/`libstrings.so`, no version suffix): Bazel's
`//:math`/`strings_lib:strings` via `linkopts = ["-Wl,-soname,lib<target>
.so"]` (the one target this repo otherwise never changes casually, per
`BUILD.bazel`'s own comment -- every existing job's cache key, evidence
pack, and committed baseline are keyed to it, and it's the required
`abi-scan.yml` gate's own target; this linkopts addition changes neither
the target's output filename nor its staged layout, only the SONAME field
itself), CMake (`buildsystems/cmake/CMakeLists.txt`) via its own default
SONAME-equals-OUTPUT_NAME behavior (no `SOVERSION`/`VERSION` set), Make
(`buildsystems/make/Makefile`) via the identical explicit `-Wl,-soname`.
Verified end-to-end against real builds of all three (`readelf -d
lib<target>.so | grep SONAME` on each, plus a live `consumer_app` run for
each backend, confirming the loader still resolves `NEEDED libmath.so`
correctly with no companion symlink needed since the SONAME matches the
on-disk filename): a fresh three-way build reports the CMake<->Make pair
fully `EQUIVALENT` (no findings at all), and the SONAME
`public_contract_mismatch` no longer appears in either Bazel pair either.
This does not change the ask below (this lab's own
`ci/compare_build_outputs.py` is still bespoke tooling, not a first-class
abicheck primitive) -- it only means one of this section's own real
findings no longer reproduces. A separate, still-open finding from the
same tooling remains: a real `abicheck compare` between Bazel's and
CMake/Make's own built `libmath.so` reports `COMPATIBLE_WITH_RISK`, a
DWARF/source-level difference the SONAME/symbol-table diff can't see on
its own -- a different investigation, not addressed by this fix.

**Context:** PR3 of the multi-build-system integration effort adds
`ci/compare_build_outputs.py` -- a pairwise (Bazel↔CMake, Bazel↔Make,
CMake↔Make) comparison of two profiles' own staged build output for the
same commit, answering a question neither PR2's per-profile baseline check
nor abicheck itself can: does Bazel's build of a library mean the same
public ABI as CMake's or Make's build of the identical source. Still
entirely non-gating (`cross_build_equivalence` in
`.github/workflows/integration-shadow.yml`; `abi-scan.yml`'s own required
gate is untouched).

**Gap:** abicheck has no built-in notion of "compare two build systems'
own outputs of the same commit" at all -- `abicheck compare` (and every
other command) takes two *candidate* artifacts (old/new, a version bump,
a release), never two *build systems'* independent productions of the
*same* version. This is design doc section 29's own expected gap #8
("Cross build public-contract equivalence reporting"), now confirmed with
a real implementation and a real finding, not just anticipated: run for
real against this repo's own three profiles (gcc-14, Bazel 7.4.1,
CMake+Ninja, Make+Bear -- all locally provisioned this session, unlike the
PR2 entry above, this session's own sandbox DID have outbound network
access, confirmed by successfully installing the real `abicheck` package
from its git+https source), the comparison surfaced a genuine
`public_contract_mismatch`: Bazel's `//:math` (the `cc_binary(linkshared
= True)` demo target shape) sets **no SONAME**, CMake's build sets
`libmath.so.1`, and Make's build sets `libmath.so` -- three real, different
answers for the identical source, exactly the class of finding this
comparison exists to catch, and exactly the class of finding no existing
abicheck command could have surfaced (each side's own `abicheck dump`/
`compare` against its own baseline reports `NO_CHANGE`; SONAME is only
visible by directly comparing the two sides' own artifacts against each
other, which nothing in abicheck's own command surface does).

**Lab-side workaround, current state:** `ci/compare_build_outputs.py` is
entirely bespoke lab tooling -- it reuses `ci/check_profile.py`'s own
`nm -D`/`readelf` extraction functions (dynamic symbol table, SONAME,
public-header digest) directly rather than through any abicheck API, adds
its own `NEEDED`-dependency extraction, and layers a five-way
classification taxonomy (`public_contract_mismatch`/
`toolchain_configuration_mismatch`/`expected_build_system_metadata_
difference`/`evidence_only_difference`/`unclassified_difference`) on top
so a real ABI divergence doesn't get lost among build-system bookkeeping
that's expected to differ (target ids, generator, evidence-producer
paths). When the real `abicheck` CLI is reachable, it also opportunistically
runs one real `abicheck compare` directly between the two profiles' own
built libraries (old="profile A", new="profile B") as a deeper,
best-effort signal beyond the symbol-table diff -- but this is a
one-off subprocess call this script owns and interprets itself, not a
first-class abicheck comparison mode.

**What upstream should provide instead:** a first-class `abicheck
compare-builds` (or an existing-command mode) that takes N build-output
directories (or N pairs of `--binary`/`--header` inputs) already known to
represent the SAME logical version/commit and reports build-system-to-
build-system equivalence directly, with its own classification of
"expected build metadata difference" versus "real public-contract
divergence" -- built on the same DWARF/header-AST evidence `compare`
already collects, rather than a lab-side nm/readelf reimplementation that
can only ever see what's visible at the ELF symbol-table level (this
lab's own `abicheck_cross_check` best-effort step is exactly the stopgap
such a command would replace). Once available, `ci/compare_build_outputs.py`
should become a thin driver over that command (resolving which staged
profiles to compare, classifying/rendering the result for this repo's own
`cross_build_equivalence` job), not a parallel comparison engine.

---

# 2026-08-21 P0: `abicheck scan --against` reports NOT_COMPARABLE against every `abicheck dump` baseline, deterministically, for reasons unrelated to the library

**Severity: P0.** This is not a lab-only workaround entry -- it is the
required, load-bearing `abi-scan.yml` `scan` job itself, failing on every
single PR against `main`, confirmed on four independent CI runs (including
a bare re-run with zero code changes) and reproduced cleanly, offline, in
this session's own sandbox, isolated all the way down to a single root
cause inside `abicheck` itself.

**Symptom (real CI, `abicheck/integration-lab` PR #23, and every PR before
it since the `6fb8536` pin landed):**

```
abicheck verdict: NOT_COMPARABLE (exit code 6)
scan --against reported NOT_COMPARABLE: the candidate and baseline were not
extracted under a comparable profile/scope contract.
diff.reason: "old and new snapshots were extracted under different compile
contexts (profile_fingerprint mismatch; differing fields: include_sequence)"
```

**Root cause, isolated by direct reproduction (not inference):**

1. `baseline.yml`'s "Collect source-aware ABI baseline" step calls
   `abicheck/abicheck@6fb8536` with `mode: dump`. `abi-scan.yml`'s "ABICheck
   source scan" step calls the *same pinned Action commit* with `mode: scan`
   (`--against <the dump baseline>`).
2. Verified `scripts/build_bazel_evidence_pack.py`'s own output (the
   `--build-info` evidence pack both modes consume) is **byte-identical**
   across two entirely separate `bazel build //:math` + `cquery`/`aquery`
   invocations from the identical commit (`sha256sum` match on both
   `manifest.json` and `build/build_evidence.json`) -- ruling out Bazel/this
   repo's own evidence extraction as the source of non-determinism.
3. Verified two separate `abicheck dump` invocations against two separately
   *built* (but content-identical) evidence packs produce structurally
   identical `contract.profile_fingerprint`/`include_sequence` values
   (only wall-clock timing fields differ) -- ruling out `dump` mode itself,
   and ruling out pack-to-pack determinism, as the source.
4. **The isolating test:** ran `abicheck scan --against <a dump.json>`
   using the *exact same evidence pack* that `dump.json` was itself
   produced from (same binary, same headers, same sources, same toolchain,
   same pack -- nothing held constant except the mode). Result:
   `NOT_COMPARABLE`, `differing fields: include_sequence`, every time.

**Conclusion:** `abicheck scan`'s own internal computation of the
`include_sequence` profile-fingerprint field for its candidate ("new")
side does not agree with `abicheck dump`'s computation of the identical
field, for byte-identical underlying evidence. Since `comparability.py`'s
profile-fingerprint gate (correctly, by design) refuses to compare two
snapshots whose extraction context doesn't match, and a `dump`-produced
baseline compared via `scan --against` can apparently *never* match on
this specific field, this makes `scan --against <a dump-mode baseline>`
structurally unable to succeed -- not a flake, not environment drift, not
anything about the library's own source or ABI.

**What this means for every repo using this exact pattern** (dump-mode
baselines + scan-mode PR gate, both via `abicheck/abicheck@6fb8536` or
any release sharing this bug): the required gate cannot produce a real
`COMPATIBLE`/`BREAKING`/`NO_CHANGE` verdict at all right now -- every PR
either hits `NOT_COMPARABLE` (if `fail-on-breaking`-style gating treats it
as a failure, as `abi-scan.yml`'s own "Enforce gate" step does) or would
need to treat `NOT_COMPARABLE` as non-blocking (silently defeating the
gate's whole purpose).

**What this lab cannot do:** patch `abicheck` itself -- this bug is inside
the pinned Action commit's own `comparability_fields.py`/`comparability.py`
(the `include_sequence` computation path taken by `mode: scan`'s own
candidate-snapshot construction), not in anything this lab repo owns.
Refreshing `abi/math.abicheck.json` (confirmed: triggered a manual
`baseline.yml` re-run, produced byte-identical content, landed no new
commit) does not and cannot fix this -- the mismatch is structural between
the two *modes*, not about baseline staleness.

**What should happen upstream:** `abicheck scan`'s own new-side extraction
path should compute `include_sequence` (and the rest of
`profile_fields`) through the *same* code path `abicheck dump` uses for
identical inputs -- or, if the two paths are intentionally different
implementations, the profile-fingerprint comparability gate needs a
`scan`-vs-`dump`-mode-aware normalization/waiver so a `dump`-produced
baseline remains usable as a `scan --against` target at all. Right now
neither holds, and the gate cannot pass.

**What this repo should consider in the meantime** (not implemented by
this entry -- a decision for whoever owns `abi-scan.yml`/`baseline.yml`,
since it changes the required gate's own trusted mechanism): either (a)
generate the committed baseline via `mode: scan` against a null/self
comparison instead of `mode: dump`, if the CLI supports producing a
scan-compatible snapshot that way, or (b) pin to an `abicheck` commit
predating whatever change introduced this `scan`-vs-`dump` fingerprint
divergence, until it's fixed upstream, or (c) report this exact
reproduction to `abicheck/abicheck` and pin to the fix once released.

---

# 2026-08-21 confirmation: reproduced fresh against `main` itself, unmodified -- this is not a regression from any open PR

**Confirmed the required gate is broken on `main` right now, not just on a
PR branch.** Re-ran the exact `abi-scan.yml` "ABICheck source scan" step
by hand, outside any PR, against `main`'s own unmodified checkout
(`origin/main` at `cf00f8d`) and its own committed
`abi/math.abicheck.json`:

```text
bazel build //:math
bazel cquery --output=jsonproto 'deps(//:math)' > bazel-cquery.json
bazel aquery --output=jsonproto --include_param_files \
  "mnemonic('^(CppCompile|CCompile|CcCompile|ObjcCompile|ObjcppCompile|CppModuleCompile|CppLink|CppArchive|CcLink)$', deps(//:math))" \
  > bazel-aquery.json
python3 scripts/build_bazel_evidence_pack.py --cquery bazel-cquery.json \
  --aquery bazel-aquery.json --workspace "$(pwd)" --output bazel-evidence-pack \
  --root-target "//:math" --summary-output bazel-evidence-summary.json
python3 -m abicheck scan bazel-bin/libmath.so -H include/abicheck_lab/math.h \
  --sources . --build-info bazel-evidence-pack --public-header-dir include \
  --against abi/math.abicheck.json --depth source --format json -o scan-out.json
```

using the exact pinned commit (`abicheck @ git+https://github.com/abicheck/
abicheck.git@6fb85361cf4cea67a2f444bc097cfe24cd2d99c3`) `abi-scan.yml`
installs. Result:

```json
{"verdict": "NOT_COMPARABLE", "exit_code": 6,
 "diff": {"reason": "old and new snapshots were extracted under different
   compile contexts (profile_fingerprint mismatch; differing fields:
   compiler_version, include_sequence) — the comparison is not comparable."}}
```

Same verdict, same exit code, same class of mismatched field
(`include_sequence`, joined here by `compiler_version` too) as every prior
reproduction in this doc -- on `main`'s own source, `main`'s own committed
baseline, no PR diff involved at all. This directly confirms `abi-scan.yml`'s
own inline comment above the `scan` step ("confirmed by checking PR #16/#17's
own CI, both on the OLDER pin, both already red for the identical reason")
with an independent, fresh, hands-on repro rather than relying on that
comment's own historical claim: **any PR this repo's skip-check judges
ABI-relevant fails the required gate today, regardless of what it changes.**
Recent PRs merged into `main` (#20 through #24) did not surface this in
their own CI because none of them touched Bazel/`//:math` source and were
therefore correctly judged not-relevant by the skip-check, taking the
short-circuit path that never reaches the `scan` step at all -- their own
green `scan` job checks are real, but for a code path that was never
exercised, not evidence this bug is fixed.

This is the same root cause `verify_capability_receipts` and `aggregate`'s
own `math-source-gate`/`aggregate-multi-library` capability-receipt
failures report on any ABI-relevant PR (both are downstream consumers of
this same `scan` step's own failed outcome) -- there is exactly one root
cause behind those two receipt failures, not two independent bugs.

No lab-side workflow change can fix this: it is a bug in the pinned
`abicheck` commit's own `scan`-mode candidate-snapshot construction, not in
anything `abi-scan.yml`, `baseline.yml`, or any script in this repository
controls. The three options this doc already lists above (generate the
baseline via `scan` self-comparison instead of `dump`; pin to a commit
predating the regression; report upstream and wait for a fix) remain the
only real paths forward, and none has been implemented by this entry --
this is a confirmation and repro, not a fix.

---

# 2026-09-07 RESOLVED: legacy pin bumped past the `include_sequence` fix (option (c) above, upstream had already landed it)

Option (c) from the entry above -- "report this exact reproduction to
`abicheck/abicheck` and pin to the fix once released" -- turned out to
already be available: `ci/abicheck-version.yaml`'s own `candidate_sha`
(`b299afdc2277a3c9857c413058177c8f6472fcd0`, recorded 2026-08-25 as "next
candidate for canary certification") postdates the fix and was verified,
by direct local reproduction (not inference), to no longer hit this bug:

```text
same evidence pack, same recipe, only the installed abicheck commit differs

legacy_sha 6fb85361cf4cea67a2f444bc097cfe24cd2d99c3 (the old `sha`/`legacy_sha`
this entry reported against) -> scan --against a same-recipe dump baseline:
  NOT_COMPARABLE, "differing fields: include_sequence"

b299afdc2277a3c9857c413058177c8f6472fcd0 (already-recorded candidate_sha)
  -> same scan --against the same recipe: NO_CHANGE
```

`legacy_sha` in `ci/abicheck-version.yaml` is now `b299afdc2277a3c9857c413058177c8f6472fcd0`,
and every literal `uses:`/pip/installer-URL/git-fetch reference to the old
`6fb8536` pin across `abi-scan.yml`, `baseline.yml`, `profile-baseline.yml`,
`integration-shadow.yml`, `performance.yml`, `scenarios.yml`, `release.yml`,
and `README.md` moved with it (`tests/test_abicheck_pin.py` enforces this
stays consistent). `candidate_sha` was advanced to `abicheck/main`'s current
HEAD at the time of this bump (`f7b4fdcc7dafd73ea483b4522a3f63df3a74653f`)
per this file's own bump flow, so the next candidate stays reviewed here too.

This does not retire this doc's other lab-vs-upstream gaps (P0.1-P0.7,
the profile-fingerprint/build-context asks, etc.) -- only this one
specific, CI-breaking regression. `abi/math.abicheck.json` and the other
committed baselines still need a fresh `baseline.yml` run against the new
pin before `scan --against` compares like for like again (same caveat this
doc's own `public-header-dir` fix noted for the prior pin bump).

---

# 2026-09-29: scan retirement -- lab migrated to `mode: compare`

**Upstream change.** abicheck ADR-068 hard-removed the `scan` CLI command and
the Action's `mode: scan` (upstream `85c319c4`, 2026-09-11; no deprecation
window -- a `mode: scan` step now fails before setup). The same CLI cleanup
removed `compare`'s `--format`, `--lang`, `--ast-frontend`/`--compiler` and
`--require-complete-analysis` flags (now `-o FORMAT=PATH`, and
`.abicheck.yml` `compile:`/`assurance:` config keys, or
`ABICHECK_AST_FRONTEND` for a per-run frontend pin), and `aggregate`'s
`--format`.

**Lab change.** `legacy_sha` moved `b299afdc` -> `5ba6a5c84c07e504d4b1df8cbed0cf59abd5aa71`
(abicheck `main` HEAD on 2026-09-29, i.e. past the removal). Converging onto
`sha` (`42da2d2f`, 2026-08-24) was rejected: it predates the removal, so it
would not put the lab on the supported surface, and `sha` also drives the
native project path's reusable workflows and baseline generation, which is a
separate reviewed bump. Migrated paths:

| Path | Was | Now |
|---|---|---|
| `abi-scan.yml` `scan` job (required gate; job/check name unchanged) | `mode: scan`, `against:`, `public-header-dir: include` | `mode: compare`, `old-library:` (same trusted base-commit file), `new-header: include`; `depth: source`, `since:`, `sources:`, `build-info:`, `budget: 10m`, fail-on-*, one `pr-comment` all unchanged |
| `abi-scan.yml` L4 clang-replay and L4 clang-plugin legs | `mode: scan` | `mode: compare`, same mapping |
| `abi-scan.yml` `aggregate` | `--format json -o P` | `-o json=P` |
| `performance.yml`, `canary.yml` CLI dumps/compares | `--ast-frontend clang`, `--lang c++ --format json` | `ABICHECK_AST_FRONTEND=clang`, `-o json=P` |
| `ci/real_scan.py`, `scripts/run_scenario.py`, `ci/compare_build_outputs.py` | `--format json -o P` (+ `--lang`, `--ast-frontend`) | `-o json=P`, env frontend pin, `lang` default (c++) |
| `ci/run_plugin_pack_reuse.py` | `--ast-frontend clang --require-complete-analysis` | run-local `--config` with `compile.frontend: clang` + `assurance.require_complete: true` |
| `scripts/check_coverage_contract.py` | read scan's `coverage` / `level.depth` / `crosscheck:*` rows | also reads compare's `layer_coverage`, `analysis_assurance.effective_depth` + `depth_satisfied` (fail closed if absent), and `scope` for public-header provenance |
| `scripts/check_recipe_parity.py` | extra-args shadowing only | + header-root parity (baseline `public-header-dir` == gate `new-header`, no extra root) and a hard reject of `mode: scan` anywhere |
| `scripts/render_scan_comment.py` | unused scan-report renderer | deleted |

Validated locally against abicheck `5ba6a5c8` (g++-built `libmath.so`, hand
written `compile_commands.json`, clang frontend -- no Bazel/CastXML in the
sandbox): `compare <dump> libmath.so --header new=include --sources new=.
--build-info new=... --depth source --since <base> --budget 10m -o json=...`
returns `NO_CHANGE`, and the updated coverage contract passes on that report
(effective depth source, 1/1 TUs, 3/3 symbols accounted, provenance via
`scope`) and fails closed on each single-field weakening
(`tests/test_check_coverage_contract_compare.py`).

## Capabilities with no compare-mode equivalent (gaps, not faked)

1. **Per-check `crosscheck:*` coverage rows.** A scan report listed each
   provenance-gated cross-source check (`exported_not_public`,
   `public_not_exported`, `private_header_leak`, `rtti_for_internal_type`)
   with its own `present`/`skipped` status, and the lab's contract required
   at least one `present`. A compare report has no such rows (cross-source
   checks surface only as ordinary findings). The contract now accepts the
   report's `scope` block (public-header scope applied, resolved, not fallen
   back) as the provenance signal. That is weaker evidence than "a
   provenance-gated check actually ran" -- it proves the public/internal
   boundary was established, not that each check executed. **Ask:** emit a
   per-check run status (ran/skipped + reason) in the compare report, e.g.
   under `analysis_assurance` or `layer_coverage`.
2. **The coverage-contract verdict in the PR comment.** The native compare
   comment renders abicheck's own verdict; it cannot show the lab's
   independent `NOT_FULLY_EVALUATED` result. The gate is still fail-closed
   (the `Enforce gate` step fails on either outcome, and the contract result
   is an artifact + error annotation), but a reader of the comment alone can
   see a green-looking verdict on a red run. **Ask:** a supported way to
   attach an external gate result to the native comment, or first-class
   gating on `analysis_assurance` fields richer than `require_complete`
   (P0.4) so the lab contract can be deleted.
3. **`analysis_assurance.status` is not usable as the gate.** On a
   `--since`-scoped replay it reports `partial` purely because source-graph
   passes ran narrowed-scope, so `assurance.require_complete: true` would
   fail every PR. The lab therefore keeps its own contract (depth +
   TU/export accounting + provenance) rather than switching to the native
   assurance axis. **Ask:** make narrowed-by-request graph scope distinct
   from genuinely incomplete evidence in `analysis_assurance.status`.
4. **Cross-version baselines are not like-for-like.** A local repro of a
   `b299afdc` dump compared by `5ba6a5c8` (same binary, same headers, clang
   frontend) reports a spurious `API_BREAK` (`func_became_inline` +
   `public_not_exported` on the implicit `Calculator` constructor, plus
   `header_binary_context_mismatch`); a same-version pair is `NO_CHANGE`.
   The first gate run on this pin compares a new-pin candidate against the
   old-pin `abi/math.abicheck.json` from the PR base, so it may go red for
   that reason alone until `baseline.yml` regenerates the baselines on
   `main`. **Ask:** a snapshot produced by an older abicheck should either
   compare cleanly or be refused as NOT_COMPARABLE with a
   producer-version reason, never produce findings.

5. **A symbol-level suppression does not cover the derived
   `public_surface_shrank` finding** (`abicheck#suppression-derived-surface-findings`).
   New on `5ba6a5c8`: every per-symbol removal/addition is accompanied by a
   whole-surface `public_surface_shrank`/`public_surface_grew <surface>`
   finding. Local repro (g++-built `fixtures/*` pairs, clang frontend, the
   exact `scripts/run_scenario.py` argv, both pins):

   ```text
   remove_function + suppressions/remove_function_accepted.yaml
     b299afdc: NO_CHANGE   changes=[]                                    suppressed=1
     5ba6a5c8: COMPATIBLE  changes=[public_surface_shrank <surface>]     suppressed=1
   suppression_partial + suppressions/legacy_metric_removed.yaml
     b299afdc: BREAKING    [func_removed required_apiEi, func_added required_apiEl]                          suppressed=1
     5ba6a5c8: BREAKING    [func_removed required_apiEi, func_added required_apiEl, public_surface_shrank]   suppressed=1
   add_function (no suppression)
     b299afdc: COMPATIBLE  [func_added new_function]
     5ba6a5c8: COMPATIBLE  [func_added new_function, public_surface_grew <surface>]
   ```

   A fully accepted removal therefore no longer reads NO_CHANGE, and an
   exact-symbol rule leaves an extra gating `<surface>` finding. Declared as
   `expected_gap` on `remove_function_suppressed` / `suppression_partial`
   (scenarios/manifest.yaml), which tolerates only that exact outcome and
   fails again once fixed. **Ask:** a suppression that disposes of every
   per-symbol change a surface-count delta is derived from should dispose of
   (or recompute) the derived finding too. `add_function` read
   `COMPATIBLE_WITH_RISK` in CI (gcc14/Bazel) but `COMPATIBLE` locally; it is
   NOT declared a gap until the runner's new on-mismatch findings print names
   the risk finding.

6. **Linker-reserved symbols reported as `exported_not_public`**
   (`abicheck#linker-reserved-exported-not-public`). When the linker exports
   `__bss_start`/`_edata`/`_end` (Bazel's default link on ubuntu-24.04 does;
   reproduced locally with `g++ -fuse-ld=gold`, while the default bfd `ld`
   2.42 does not), `5ba6a5c8` emits three `exported_not_public` RISK
   findings, so a purely additive `add_function` reads
   `COMPATIBLE_WITH_RISK`. `b299afdc` reports plain `COMPATIBLE` on the same
   gold-linked pair. Root cause in upstream source:
   `buildsource/cross_source_checks.py:_check_exported_not_public` iterates
   the raw export table without the shared
   `elf_symbol_filter.is_abi_relevant_elf_symbol` filter, whose
   `_ELF_LINKER_ARTIFACTS` already lists exactly these names (the sibling
   `unversioned_exported_symbol` check does apply it). Declared per build
   system as `expected_gap` on `add_function` (Bazel only) and folded into
   the Bazel outcomes of the two suppression gaps. Consequence for
   `scenario_parity`: Bazel's finding set now differs from cmake/make by
   exactly these three symbols, so the parity job reports a real (upstream-
   caused) disagreement until this is fixed -- not relaxed in the lab.
   **Ask:** apply `is_abi_relevant_elf_symbol` in `_check_exported_not_public`.

7. **`compare` replays more TUs than `dump` for identical evidence inputs**
   (under investigation; the reason the required gate is red on this pin).
   CI run 36641707907 (lab PR #33, bc61fb8), same runner, same
   `--sources .` and same `//:math` Bazel evidence pack
   (`aquery deps(//:math)` = 1 compile unit, `src/math.cc`):

   ```text
   abicheck dump  libmath.so -H include --sources . --build-info <pack> --depth source
     merged CUs: 1 (src/math.cc, target //:math); source_abi:castxml scope=target, 1/1 TUs parsed, 0 failures
   abicheck compare <base> libmath.so --header new=include --sources new=. --build-info new=<pack>
                    --depth source --since <base-sha>   (the gate)
     new-side replay progress 19/19; L4 row: scope=headers-only, 17/19 TUs parsed, 2 extractor failures
   abicheck compare ... same, no --since (L4 clang-replay leg)
     scope=target, 19/19 TUs parsed
   ```

   The only `//:math` TU parses cleanly under the same extractor in the
   dump, so the two failing TUs are among the 18 the compare path adds
   beyond the target's pack. The lab cannot narrow this through its inputs:
   dump and compare receive the same `sources`/`build-info`. The lab's
   independent contract correctly refuses the run ("only 17/19 selected TUs
   parsed"), and it is not relaxed. The gate's diagnostic step now mirrors
   the gate's exact compare with `-v` and uploads
   `abicheck-l4-selection-diagnostics`, so the next run names the two TUs.
   **Root cause (upstream source, 5ba6a5c8).** CI run 36654011461 (4c2f56d)
   reproduced 17/19 with the pip CLI mirroring the gate. `-v` names no TU,
   and the report carries only counts, so the two TUs are still unnamed. The
   selection difference itself is explained by code:
   `frontends/cli/commands/compare.py:_embed_inline_source_side` computes
   `build_info_raw = not _source_is_pack(build_info)` and passes
   `dump_build_info = build_info if build_info_raw else None` to the nested
   inline dump. A `BuildSourcePack` directory is therefore NOT given to the
   dump that runs L4 replay (it is only merged later, out of band), so that
   dump sees `--sources .` alone and runs abicheck's zero-config Bazel
   inference over the whole workspace (19 compile units). `abicheck dump
   --build-info <pack>` instead seeds `collect_inline_pack(base_build=...)`
   from the pack (1 compile unit). The two failing TUs are therefore among
   the 18 non-`//:math` units the inference adds; the only `//:math` unit
   parses cleanly in the same job. The gate's diagnostic step now also
   measures a lab-side narrowing (raw `deps(//:math)` aquery jsonproto as
   `--build-info`, which compare does thread into the inline dump) before
   anything gating is changed.

   **Ask:** compare's inline collection must select the same compile units
   as `dump` for the same `--sources`/`--build-info` (a supplied build-info
   pack scoped to a target should bound replay), and per-TU failures should
   be named in the report, not only counted.

Not affected: `mode: compare` has native sticky PR comments,
`add-job-summary`, `budget`, `since`, and `depth: source` on the two-sided
shape, so none of those needed a lab workaround.


## 2026-11-01: pin bump to `966cd1f9` (ADR-091 option vocabulary, storage v2)

Both pins (`sha` and `legacy_sha` in `ci/abicheck-version.yaml`) moved to
abicheck `966cd1f9fddf0112f4ced6df665bf1317f1c3880` (main, 2026-11-01);
`generation` moved 1 → 2 so accepted-main caches re-namespace. What the
lab had to change, by upstream cause:

| Upstream change | Lab migration |
|---|---|
| ADR-091 R1: `--version` → `--label` (dump/compare) | `ci/real_scan.py`, `ci/compare_build_outputs.py`, `scripts/run_scenario.py`, `canary.yml` |
| ADR-091 Action renames: `ast-frontend`/`frontend` → `set: compile.frontend=…`, `new-version` → `new-label`, `public-header-dir`/`public-header-dirs` → `header` (retired names fail the step) | `abi-scan.yml`, `baseline.yml`, `canary.yml`; `scripts/check_recipe_parity.py` reads the new input names |
| `--format`/path-only `-o` retired; one `-o FORMAT=PATH` | every `ci/run_*_scenario.py`, `ci/validate_aggregate_fail_closed.py` |
| `dump --ast-frontend` retired | `--set compile.frontend=clang` (`ci/run_depth_scenario.py`) |
| `compare --require-complete-analysis` retired | `--set assurance.require_complete=true` |
| `compare --env-matrix FILE` retired | config `deployment:` block via `--config` (`ci/run_runtime_floor_scenario.py`) |
| `aggregate --run-plan` retired | `aggregate --manifest <run-plan.json>` (shape-detected) |
| `project validate-build DIR` retired | `project validate DIR` (shape-detected) |
| Snapshots are storage v2 (`sections.<name>.payload`) | `snapshot_payload()` in `ci/run_depth_scenario.py`/`ci/real_scan.py`; `scripts/normalize_baseline.py` normalizes each payload |

Behavior changes observed by real local runs and re-pinned:

- `l2-green-l4-macro-break` headers stage: compare assurance is now
  `complete` (public surface resolves from the dumped header), was
  `partial` (scope fallback).
- producer-compiler GCC leg: the `_Z11lab_consumei` → `_Z11lab_consumex`
  overload pair is now one `func_params_changed` (breaking) instead of
  `func_removed` + `func_added`.

**Open upstream defect — snapshot cache ignores `.pyi` stubs.** Two dumps of
byte-identical extension binaries with different sibling `_core.pyi` stubs
share one snapshot-cache entry: the second dump is a cache hit that carries
the *first* side's `python_api` (its `source_path` even names the other
side's stub), so `pybind-keyword-renamed` reports `NO_CHANGE` instead of
`API_BREAK`. The lab runs those scenarios with a fresh `XDG_CACHE_HOME` per
invocation (`run_command(..., isolated_cache=True)`); the fix belongs in
abicheck's dump cache key (`workflows/dump/cache/key.py`).

**Follow-up (2026-11-02): pin moved again to `d58ab551`** (abicheck#1898
merge). At `966cd1f9` the reusable `check-project.yml` itself still ran
`abicheck project plan ... -o run-plan.json` (path-only `-o`, retired by the
same commit's CLI), so `project / Generate run-plan` exited 64 for every
caller. #1898 fixed that line and added
`tests/test_workflow_cli_invocations.py`, which parses every shipped
workflow/action `abicheck` line against the CLI. `d58ab551` is `966cd1f9`
plus that one fix, so `generation` stays 2.

**Follow-up (2026-11-02): pin moved to `99839901`** (abicheck#1893). At
`d58ab551` every bundle cell (`project / sdk@…#accepted-main@binary`) failed
`SCOPE_INCOMPLETE`: `actions/baseline` stores bundle binaries as
`binaries/<member>` (`core`) while `check-project.yml` staged candidates by
basename (`libcore.so`), and `compare DIR DIR` pairs by file name, so no
member paired. #1893 stages each member under its target id. Fact
extraction is unchanged, so `generation` stays 2.

## 2026-11-08: pin bump to `6b3fc3f8` — fork-PR comments (abicheck#1945)

Both pins move `99839901` → `6b3fc3f8`, baseline generation 2 → 3 (the range
carries clang-layout and ADR-062 D19 storage fact changes, so every
accepted-main cache key is re-namespaced `-g3-`).

What the lab now exercises from abicheck#1945:

- `abi-scan.yml`'s gate step sets `pr-comment-via: auto`. A same-repository
  PR still posts the sticky comment directly; a fork's or Dependabot's
  read-only run uploads `abicheck-pr-report` instead of hitting a 403.
- `abi-report-pr.yml` is the trusted `workflow_run` publisher: one call to
  upstream `report-pr.yml` with `expect-workflow: abi-scan.yml` and the
  gate's `fail-on-breaking`/`fail-on-api-break` mirrored for rendering.
  `tests/test_fork_pr_reporting.py` keeps producer and publisher in step.

Not yet proven end to end: `workflow_run` only fires from the default
branch, so the publisher's first real run is the first fork PR after merge.

## 2026-12-23: whole-surface acceptance suite — defects found at `49e8d4a1`

All rows are fixed upstream; see "2026-12-24: pin bump to `ad64261f`" below.
The cases stay as ordinary regression checks.

| Defect | Evidence |
|---|---|
| `actions/report` cannot be loaded: its `source-run-id` and `source-run-attempt` descriptions contain `${{ github.event… }}`, which GitHub evaluates and rejects | `Unrecognized named-value: 'github'` at `actions/report/action.yml` lines 119 and 131. `report-pr.yml` uses the same Action |
| `actions/aggregate` fails with its default `manifest-path`: `run.sh` enters `reports-dir` before it resolves the relative path | `action-surface.yml`, `baseline-lifecycle`, passes an absolute path |
| The snapshot cache ignores the `.pyi` next to a binary, so a changed stub is reported as `NO_CHANGE`, exit 0 | `python/python-stub-change-with-warm-cache` (first seen 2026-11-01) |
| For an extension built with `-g`, a `.pyi` stub does not demote internal native changes | `python/python-stub-scopes-out-native-churn` |
| A trailing `# comment` in a `consumers.required_symbols` `@FILE` becomes part of the symbol name | `consumers/plugin-host-file-trailing-comment` |
| `--used-by` on a file that is not a binary exits 1, not the documented 64 | `consumers/unreadable-consumer-is-a-usage-error` |
| `sysroot: /` walks the whole filesystem, including `/proc`, and does not finish | Seen locally; `action-surface.yml` uses a small sysroot |
| `mode: deps-compare` fails the step even with `fail-on-breaking: false` | `action-surface.yml`, `dependencies` |
| With headers and DWARF, one renamed field is reported twice, as `Config` and `lab::Config` | `reports/one-rename-is-one-finding` |
| The HTML headline counts 24 exported symbols for a library with 14 | `reports/html-counts-real-exports` |
| `suppression.strict` and `require_justification` refusals exit 1; a malformed suppression file exits 64 | `policy/refused-suppressions-exit-64` |
| With `acknowledgments.breaks: accept` the run exits 0 but the finding keeps `gate_contribution: 4` | `policy/accepted-break-contributes-nothing` |
| `--contract all` with headers reports no change for a private struct that grew and that an exported function uses; without headers the same pair exits 4 | `contract/contract-all-reports-a-private-layout-change` |
| Release JUnit and SARIF omit `bundle_*` findings: exit 4, but JUnit says `failures="0"` | `release/release-cross-library-break-reaches-junit-and-sarif` |
| `bundle_provider_changed` disappears once headers are given | `release/release-symbol-moved-to-a-sibling-with-headers` |
| `bundle_intra_dep_signature_unverified` says neither side has DWARF for libraries built with `-g` | `release/release-dwarf-proves-an-unchanged-import` |
| An unmatched library's exports are left out of the old surface, yet coverage is called complete | `release/release-old-surface-counts-an-unmatched-library` |
| A corrupt stored baseline exits 1, not the documented 64 | `release/release-unreadable-stored-baseline` |
| `project history` prints a Python traceback for snapshots that are not comparable | `project/project-history-incomparable-snapshots` |
| `deps --root R --search-path /p` looks in `R/p` but exits 64 unless `/p` also exists on the host | `deps/deps-search-path-inside-a-root` |
| At `--depth source`, a class with a user-declared constructor or destructor that two source files include is reported as `odr_type_variant`, a false source break (exit 2) | `evidence/evidence-same-class-is-not-an-odr-variant` |
| `compare --no-baseline` on a live library ignores `scope.dependencies`; the same audit of a snapshot honours it | `evidence/evidence-audit-honours-dependency-ownership` |
| `sources.exclude`, `sources.public_headers` and `build.system` are validated and have no effect | `evidence/evidence-sources-exclude`, `evidence/evidence-sources-public-headers`, `evidence/evidence-build-system` |
| `project capture-baselines` and the client matrix fail with `No module named abicheck` when it is installed with `pip install --user`: the child interpreter runs with `-I` | `acceptance.yml`, `linux`, installs it system-wide |
| `gcc -gctf` debug information is rejected as "no .ctf section": only the illumos format number is accepted | `evidence/evidence-ctf` |

Documentation that disagrees with the tool, seen while writing the cases:

- `dump-compare-flags.md` says `--define` was removed and recommends
  `--set compile.defines=…`; `--define` works and that `--set` exits 64.
- `limitations.md` says two static archives cannot be compared; they can.
- `config-keys-reference.md` lists `--set python.abi3_floor` and
  `--set scope.private_headers`; `compare` refuses both.
- `security-hardening.md` calls an executable stack a risk; it is reported as
  compatible.

## 2026-12-24: defects seen on the showcase page

Found by looking at rendered output, which the text assertions of the cases do
not do. All reproduce at `49e8d4a1` and on upstream `main` at `97144086`.

All rows are fixed upstream; see "2026-12-25: pin bump to `415e04eb`" below.

| Defect | Evidence |
|---|---|
| The HTML report's "Library Files" table inherits white text from the page header and draws it on a light background, so paths, hashes and sizes cannot be read | Showcase page, *Formats*, HTML tab: `rgb(255,255,255)` on `rgb(255,255,255)` |
| The pull request comment writes the surface review group as a bare `<surface>` tag; GitHub drops it and the line has no name | `reports/comment-names-the-public-surface` |
| A finding from the source graph is annotated with `file=[L5_SOURCE_GRAPH]`, a file that does not exist | `reports/annotations-point-at-real-files` |
| The comment of a run that reached source depth says `Analysis depth: header_aware` and does not list source evidence | `reports/comment-states-the-depth-reached` |
| A release comment counts one removed function three times when one header directory serves three libraries | Showcase page, *Releases*, first story: "Functions removed: 3" for `core_mul` alone |

## 2026-12-24: pin bump to `ad64261f` — the 2026-12-23 defects are fixed

Both pins move `49e8d4a1` → `ad64261f` (abicheck/abicheck#2405), baseline
generation 4 → 5: class fingerprints, CTF and declaration identity change
extracted facts, so accepted-main cache keys are re-namespaced `-g5-`.

All 22 cases that carried a `gap:` for the 2026-12-23 table now pass and lost
the marker. What else changed here:

- `action-surface.yml` runs `actions/report`, which now loads, and
  `actions/aggregate` with its default `manifest-path`.
- `acceptance.yml` installs abicheck for the user, not system-wide.
- The scenario runners no longer give every abicheck call its own cache.
- New upstream surface is exercised: `actions/check-libraries` and
  `build.configure_args`.
- Two expectations follow better output: release SARIF has a fourth run for
  the cross-library findings, and a field rename may name the struct with or
  without its namespace.

Not re-run here: `sysroot: /`, and `mode: deps-compare` with
`fail-on-breaking: false` on a stack that loads but has an ABI break. Both are
fixed in upstream's code and covered by its tests.

Still open are the 2026-12-24 showcase defects. The three with a case keep
their `gap:`, and the unreadable HTML table was seen again at this pin.

## 2026-12-25: pin bump to `415e04eb` — the showcase defects are fixed

Both pins move `ad64261f` → `415e04eb` (abicheck/abicheck#2429), baseline
generation 5 → 6: split and compressed DWARF, DWARF in DLLs and unnamed nested
records change extracted facts, so accepted-main cache keys are re-namespaced
`-g6-`.

All five defects of the 2026-12-24 showcase table are fixed upstream. The three
with a case pass and lost their `gap:`; no declared gap is left. What else
changed here:

- `reports/every-report-format` expects the new finding text. Every finding now
  says what to do about it, and the case checks `recommended_action` and
  `remediation`.
- `platforms/dll-export-and-layout` expected a MinGW DLL's debug information to
  be unreadable. abicheck now reads it and finds the layout break without
  headers. The `UNCONFIRMED` result is checked on stripped DLLs.

## 2026-12-25: defects found while covering the finding kinds

Both reproduce at `415e04eb`. Each has a case with a `gap:` that states the
correct answer.

| Defect | Evidence |
|---|---|
| A function template that the library never instantiates is not compared. When it gains a parameter that cannot be deduced, every call stops compiling and the report says `NO_CHANGE`, with either header frontend | `kinds/kinds-new-mandatory-template-parameter` |
| When the binary exports nothing from the header, the language is guessed for each side alone. Dropping `noexcept` then makes the new header C, and `func_language_linkage_changed` makes the run `BREAKING`. `compile.lang: c++` avoids it | `kinds/kinds-noexcept-is-not-a-language-change` |

Both are fixed upstream, the first in abicheck/abicheck#2435 and the second in
abicheck/abicheck#2441; see the next section.

## 2026-12-26: pin bump to `e0f25bb1` — both finding-kind defects are fixed

Both pins move `415e04eb` → `e0f25bb1` (abicheck/main HEAD), baseline
generation 6 → 7: include maps, macro texts, template parameters, packed
records, nested anonymous members and DWARF vectors change extracted facts, so
accepted-main cache keys are re-namespaced `-g7-`.

The two cases of the table above pass and lost their `gap:`. The 19 finding
kinds this range adds each have a case. What else changed here:

- `kinds/*` follow finer severities. A type that becomes opaque is an API
  break, not an ABI break; a type callers can newly see into is a risk; so is a
  lost trivial copy when no function passes the type by value. A concept proven
  stricter has its own kind, `concept_tightened`, and is an API break.
- `contract/header-ownership-draws-the-public-line`: a header that the `-H`
  header includes now counts as seen by users, unless a directory was declared
  or its path says otherwise (`detail/`). The case checks both.
- `reports/impact-view-and-redundant-findings`: an exported variable of the
  changed type is counted among the affected interfaces.
- A changed inline body is found from the headers alone. That scenario is now
  `inline-body-change-at-every-depth`, and `l2-silent-l4-split-definition`
  shows what still needs the sources: two files that define a public struct
  differently.

One defect was found here. It is older than this range, and is fixed at
`fa0e0182` (see the entry of 2026-12-27).

| Defect | Evidence |
|---|---|
| A header loses `extern "C"` and the library still exports the C name. No new build links, and with the CastXML frontend the report says `NO_CHANGE`. CastXML gives no linkage and abicheck infers it from the export. The Clang frontend answers `BREAKING` | `kinds/kinds-lost-extern-c-in-the-header-only` |

The releases of `acceptance/fixtures/actions` had headers named `v1.h` to
`v4.h`. A removed public header is now an API break, so every pair of them read
as one. They are `v1/widget.h` to `v4/widget.h` now, as a real library has them.
The "compatible with risk" of two source-depth steps in `action-surface.yml` had
the same cause, functions that seemed to move to another header, and is gone.
Whoever keeps releases under versioned file names will see the same finding.

Two smaller observations, without a case: the impact table counts that variable
under the word "functions", and a nested class whose access narrows is reported
twice, as `type_access_changed` and as `field_access_changed`.

## 2026-12-26: pin bump to `21220177` — a private member is not a lost export

Both pins move `e0f25bb1` → `21220177` (abicheck/main HEAD), baseline
generation 7 → 8: canonical slot types and the Clang extractor 0.34 change
extracted facts, so accepted-main cache keys are re-namespaced `-g8-`.

The `source-api-break` demonstration makes `Calculator::multiply` private. The
library still exports it, yet the report also said
`source_decl_binary_symbol_mismatch` and `source_to_binary_mapping_changed`.
abicheck/abicheck#2445 fixes that, and `demos/manifest.yaml` now forbids both
kinds for this demonstration.

`domains/char8-and-abi-tag` expects the mangled name in `abi_tag_changed`: the
finding now names the lost symbol the way `func_removed` does
(abicheck/abicheck#2439).

abicheck does not compare source facts of two extractor versions: it withholds
those findings and reports `source_fact_coverage_incomplete`. Baselines stored
at an earlier pin therefore have to be dumped again before the source-depth
findings return. `baseline.yml` and `profile-baseline.yml` do that after the
merge.

## 2026-12-27: pin bump to `fa0e0182` — a header that loses `extern "C"` is reported

Both pins move `21220177` → `fa0e0182` (abicheck/main HEAD), baseline
generation 8 → 9: functions record the linkage their header declares, so
accepted-main cache keys are re-namespaced `-g9-`.

The defect above is fixed by abicheck/abicheck#2447, and
`kinds/kinds-lost-extern-c-in-the-header-only` is no longer a gap. The answer is
`API_BREAK`, not `BREAKING`: the library still exports the C name, so programs
already built start, and only new builds fail to link. The case also drops the
whole `#ifdef __cplusplus` guard with no language declared, and gains
`extern "C"` back, which is compatible.

A library that changes the exported name as well (`kinds/kinds-lost-extern-c`)
stays `BREAKING`. The range also has abicheck/abicheck#2449: `check-libraries`
takes the base of a pull request from the merge commit, not from the event.
