# Showcase

The lab checks almost all of abicheck, but a green check shows nothing. The
showcase is the part a person looks at. It has two halves.

| Half | Shows | Where |
|---|---|---|
| Page | Comments, annotations, nine report formats, four scan levels, policies, releases, consumers, audits, DLLs | `showcase` artifact of `showcase.yml`, and GitHub Pages once enabled |
| Demonstration pull requests | The same features inside GitHub: sticky comment, merge gate, job summary, annotations, delta comment | Branches in [`demos/manifest.yaml`](../demos/manifest.yaml) |

## The page

The build needs the pinned abicheck, GCC 14, Clang, MinGW and `dpkg-deb`.
The install steps of [`showcase.yml`](../.github/workflows/showcase.yml) set
all of it up on Ubuntu 24.04.

```bash
python3 ci/build_showcase.py --output showcase-site
```

[`showcase/stories.yaml`](../showcase/stories.yaml) lists acceptance cases and
which of their reports to show. The build runs the cases and embeds what they
write, so the page cannot show output abicheck no longer produces. It also
applies each demonstration patch, compares the result and checks it against
the manifest. A stale expectation therefore fails an ordinary pull request.

The artifact of a pull request is built from that pull request's code and runs
scripts when opened. Treat one from an unknown contributor like any other file
they send.

To add a story, add an acceptance case first, then name it in `stories.yaml`.

## Needs a maintainer

1. **Publish the page.** Set *Settings → Pages → Source* to "GitHub Actions",
   add the repository variable `SHOWCASE_PAGES` with the value `true`, then run
   `showcase.yml` on `main`.
2. **Refresh the demonstration pull requests** when the `demo_branch_drift` job
   reports drift. Last done on 24 December 2026. This force-pushes five
   `test/*` branches:

   ```bash
   python3 scripts/gen_demo_prs.py --write
   python3 scripts/gen_demo_prs.py --push
   ```

   This does not change the pull request descriptions; update them as
   [operations.md](operations.md#long-lived-intentional-test-prs) describes.
   The expectations are read from `main`, so merge changes to the manifest
   first, then update your checkout to `main` before you run these commands:
   the descriptions are generated from the working tree.

## Next

| Step | Adds |
|---|---|
| Demonstration: accepted break | A pull request that breaks the ABI and passes, with the acknowledgment shown in the comment |
| Demonstration: change visible only at source depth | An inline body change that the binary and header levels miss |
| Demonstration: several libraries | One comment for a release in which one library breaks another |
| Demonstration from a fork | The comment posted by `abi-report-pr.yml` with a read-only token |
| SARIF upload | Findings in the Security tab. It creates alerts in this repository, so it needs a maintainer's decision |
| A published release | Release baselines and their attestation, the largest group in [`surface-gaps.yaml`](../acceptance/surface-gaps.yaml) |
