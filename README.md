# ABICheck Integration Lab

[ABICheck](https://github.com/abicheck/abicheck) tells you whether a new
version of a C or C++ library breaks the programs that already use it.

This repository is where we try it for real. It holds a small C++ library with
a normal build and normal pull requests, and ABICheck checks its changes.
Come here to:

- **see what ABICheck looks like** in a pull request before you install it;
- **copy a working setup** for GitHub Actions with Bazel, CMake or Make;
- **test ABICheck itself**, if you develop it.

## See it in action

These pull requests stay open on purpose. Each makes one kind of change to the
library. Open one and find the comment titled "abicheck — …". Comments titled
"ABICheck source scan" are from an older version of the lab.

| Pull request | What changed | ABICheck says |
|---|---|---|
| [#1](https://github.com/abicheck/integration-lab/pull/1) | A new method, `subtract` | ✅ Compatible |
| [#8](https://github.com/abicheck/integration-lab/pull/8) | A new inline function in a header | ✅ Compatible |
| [#4](https://github.com/abicheck/integration-lab/pull/4) | Only the code inside a function | ✅ No change |
| [#3](https://github.com/abicheck/integration-lab/pull/3) | `multiply` became private | ❌ Source break: programs already built keep working, but code that calls it no longer compiles |
| [#2](https://github.com/abicheck/integration-lab/pull/2) | `multiply` takes `long` instead of `int` | ❌ Binary break: programs already built stop working |

This is the main part of the comment on #2, shortened:

> ### ❌ abicheck — ABI BREAKING
>
> **2 breaking** · 1 needs review · 2 safe
>
> | Change | Symbol | Detail |
> |---|---|---|
> | `func_removed` | `abicheck_lab::Calculator::multiply(int, int) const` | **Impact:** Already-built consumers that use this function fail to load, or crash at the first call when binding is lazy, because the symbol is gone.<br>**Fix:** Restore the export, for example as a deprecated wrapper or alias, or ship the removal under a new major version and SONAME. |
> | `func_return_changed` | `abicheck_lab::Calculator::multiply(int, int) const` | Return type changed: multiply (int → long int) |

Two checks differ on #2 and #3: `scan` is red because it found the
break, and `demo_oracle` is green because that is the expected result. Other red
checks on these five are advisory. Some of them cannot confirm even a
compatible change on the Bazel build; see [docs/known-gaps.md](docs/known-gaps.md).

For everything else ABICheck can produce (HTML and other report formats, scan
levels, policies, whole releases, Windows DLLs), open the latest
[Showcase run](https://github.com/abicheck/integration-lab/actions/workflows/showcase.yml),
download the `showcase` artifact and open `index.html`.

## Use it in your project

Start with [ABICheck's own documentation](https://github.com/abicheck/abicheck).
These files show a complete setup:

| You want | Look at |
|---|---|
| One declared project, checked by ABICheck's reusable workflow | [`.abicheck.yml`](.abicheck.yml) and [`project-shadow.yml`](.github/workflows/project-shadow.yml) |
| A comment with only what the pull request itself changed | [`pr-delta.yml`](.github/workflows/pr-delta.yml) |
| A comment on pull requests from forks | [`abi-report-pr.yml`](.github/workflows/abi-report-pr.yml) |
| A Bazel build checked down to its sources | [`abi-scan.yml`](.github/workflows/abi-scan.yml) |
| CMake or Make builds | [`buildsystems/`](buildsystems) and [`integration-shadow.yml`](.github/workflows/integration-shadow.yml) |

The workflows here also test ABICheck, so they are longer than yours needs to
be.

## Try it locally

On Linux with Python 3.11+ and `gcc-14`:

```bash
git clone https://github.com/abicheck/integration-lab
cd integration-lab
python3 -m venv .venv && . .venv/bin/activate
pip install pyyaml "abicheck @ git+https://github.com/abicheck/abicheck.git@$(sed -n 's/^sha: //p' ci/abicheck-version.yaml)"
python3 ci/run_acceptance.py --only json-report-names-the-break
```

The last command builds two versions of a tiny library, compares them and
checks that ABICheck names the removed function. The commands it ran and their
output are in `acceptance-results/reports/json-report-names-the-break/`.

[docs/showcase.md](docs/showcase.md) explains how to build the showcase page,
and [docs/how-it-works.md](docs/how-it-works.md#running-the-build-system-checks-locally)
how to run the Bazel, CMake and Make checks.

## What is in the repository

| Folder | Contents |
|---|---|
| [`include/`](include), [`src/`](src), [`strings_lib/`](strings_lib), [`consumer/`](consumer) | The C++ libraries under test and a program that uses one of them |
| [`abi/`](abi) | Baselines: the stored ABI of `main` that pull requests are compared with. CI updates them |
| [`demos/`](demos) | The changes behind the demonstration pull requests |
| [`acceptance/`](acceptance/README.md) | Tests that run ABICheck commands and check the answer |
| [`scenarios/`](scenarios), [`fixtures/`](fixtures) | Old/new library pairs with a known result |
| [`ci/`](ci), [`scripts/`](scripts) | The programs the workflows run |

## Good to know

- `main` has no branch protection yet, so a red check does not stop a merge.
- The lab uses one fixed ABICheck commit, recorded in
  [`ci/abicheck-version.yaml`](ci/abicheck-version.yaml), not the latest
  release.
- What the lab does not test yet is listed in
  [docs/known-gaps.md](docs/known-gaps.md).

## Contributing

| Task | Guide |
|---|---|
| Understand how the checks fit together | [docs/how-it-works.md](docs/how-it-works.md) |
| Add a test of an ABICheck command | [acceptance/README.md](acceptance/README.md) |
| Add an old/new library pair | [How to add a scenario](docs/scenarios-and-capabilities.md#how-to-add-a-scenario) |
| Add a compiler or build system | [Adding a profile](docs/integration-profiles.md#adding-a-profile) |
| Update baselines, the ABICheck version or the demonstrations | [docs/operations.md](docs/operations.md) |
| See which ABICheck features are tested | [docs/surface-coverage.md](docs/surface-coverage.md) |
| Read what comes next | [docs/roadmap.md](docs/roadmap.md) |
| Read which problems the lab found in ABICheck | [UPSTREAM_TO_ABICHECK.md](UPSTREAM_TO_ABICHECK.md) |
