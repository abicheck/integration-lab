# Functional acceptance suite

Runs the abicheck commands a user would run, on libraries it builds itself,
and checks the exit code and the report.

```bash
python3 ci/run_acceptance.py                       # everything for this platform
python3 ci/run_acceptance.py --group reports       # one group
python3 ci/run_acceptance.py --only json-report-names-the-break
python3 ci/check_surface_coverage.py --abicheck-src ../abicheck --write
```

- `cases/<group>.yaml` holds the cases, `fixtures/<group>/` their sources. The
  format is documented at the top of `ci/run_acceptance.py`.
- Each case keeps its commands and output in
  `acceptance-results/<group>/<id>/steps.log`.
- `surface-gaps.yaml` lists every part of abicheck the lab does not exercise,
  with the reason. `ci/check_surface_coverage.py` fails when that list and
  reality differ in either direction, so a pin bump that adds an option also
  asks for a case. The result is `docs/surface-coverage.md`.
- `kind-gaps.yaml` does the same for finding kinds. A kind counts as shown when
  a case or scenario requires a finding of that kind; one that must be absent,
  or belongs to a case with a `gap:`, does not count.

## Rules for a case

- State the correct answer, then run it. If abicheck answers wrongly, keep the
  correct expectation and add `gap: <what is wrong>`; do not record the wrong
  answer as expected.
- Assert the finding, not only the exit code.
- An option needs an observable effect: show the result with it, and without it
  where that is what makes the difference visible.
- Build with `-g` or pass both sides' headers. Without type evidence the
  verdict is `UNCONFIRMED` (exit 1), which has its own case.
- A case whose id starts with `release-` compares directories or packages; its
  formats count for the release report.
