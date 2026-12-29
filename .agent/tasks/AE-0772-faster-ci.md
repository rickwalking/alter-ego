# AE-0772 — Make the checks of a pull request at least twice as fast

Status: Dev Complete
Tier: T2
Priority: High
Type: Tooling
Area: CI
Owner: Unassigned
Branch: ci/ae-0772-optional-fast-runner
Created: 2026-12-28
Updated: 2026-12-28

## Goal

A pull request gets its answer in half the time or less, with the same tests, the same gates and the same thresholds.

## Problem

- A pull request that touches both sides waits 24.5 minutes (median).
- The backend mutation parts set the length: each of the five ran the same 5,819 tests twice, one after the other, before it tested its first mutant.
- Every short frontend gate was a job of its own and installed all packages again.

## Scope

- Four pull requests, one idea each: mutation set-up, test workers, fewer installs, optional faster runner.
- A comparison of faster machines (Blacksmith, Depot, Namespace).

## Non-Goals

- Changing `deploy.yml`, application code or slow tests.
- Signing up at a service, installing an app or changing a repository setting.

## No behaviour change

CI and tooling only: no public or user-visible behaviour changes, so there is no `.feature` file. Seeded failures are in
the unit tests named below. Affected gates: `backend:test`, `backend:mutation`, `backend:diff-cover` and all short gates
(same commands, other jobs).

## Acceptance Criteria

- [x] WHEN a pull request touches both sides THEN its checks SHALL take at most half of 24.5 minutes on free machines.
- [x] WHEN a test fails, a worker dies or a test did not run THEN the pull request SHALL turn red.
- [x] WHEN a mutation set-up or part is missing or crashed THEN the mutation gate SHALL fail.
- [x] The mutation score SHALL be computed over all mutants of all parts, with the 75 % threshold.
- [x] `ci-gate` SHALL stay the name of the required check.
- [x] WHEN `CI_FAST_RUNNER` is unset THEN every job SHALL run on GitHub's standard machine.

## Baseline

27 successful CI Gate runs with both sides, 2026-12-27 and 2026-12-28, medians:

| | minutes | note |
|---|---|---|
| wait, start to end | 24.5 | max 32.5 |
| machine time per run | 175.8 | 44 jobs |
| mutation parts (5) | 18.0 / 18.3 / 17.0 / 19.7 / 18.1 | 92.1 together; about 11 of each are the two whole-suite passes |
| backend tests (4) | 10.7 / 10.0 / 9.9 / 9.7 | 42.1 together |
| 24 short jobs | 22.5 together | about one minute of each frontend job is `npm ci` |
| frontend mutation | 6.0 | advisory |
| queue per job | 0.1 to 1.9 | max 10.9; the account runs 20 jobs at a time |

Pushes to main: backend 23.4 min and 138.3 machine minutes, frontend 6.6 and 34.1.

30 days to 2026-12-28: 1,165 runs, 375 h of waiting, 666 machine hours. Paid: $0, standard machines are free for public
repositories. The same minutes in a private repository: 46,096 x $0.006 = $276.58.

## Result

All four pull requests together (run 52398214247, attempts 2 to 4, idle queue, all gates green):

| | before (median) | run 1 | run 2 | run 3 |
|---|---|---|---|---|
| wait, minutes | 24.5 | 8.9 | 17.2 | 8.7 |
| machine minutes | 175.8 | 81.3 | 87.6 | 76.5 |
| jobs | 44 | 28 | 28 | 28 |

Median 24.5 -> 8.9 minutes: 64 % less, 2.75x as fast. In run 2 one `git fetch` of the checkout hung at GitHub for 8
minutes. The baseline contains some waiting for machines and these runs do not.

| pull request | what falls | before | after |
|---|---|---|---|
| #491 mutation set-up | machine minutes of the mutation parts | 92.1 | 28.9 |
| #492 test workers | machine minutes of the backend tests | 42.1 | 22.7 |
| #493 fewer installs | machine minutes of all other jobs | 34.9 | 17.9 |
| #496 optional runner | nothing while the variable is unset | | |

Over 30 days, with the run counts of the last 30 days (202 finished runs with backend, 200 with frontend) and today's shape
as the start: about 335 machine hours and 51 hours of waiting less. Paid: $0 before and after. In a private repository the
335 hours would cost about $120.

4x would be 6.1 minutes. In the way: the frontend mutation job (5.4 to 6.3 minutes, one job), the tests (about 7.5) and the
mutation chain (about 8). More parts would pass the limit of 20 jobs at a time (28 now), so two pull requests at once would
wait for each other.

## Faster machines

Figures come from the services' own pages on 2026-12-28 unless marked. Speed factors are not our measurements.

| | Blacksmith | Depot | Namespace |
|---|---|---|---|
| Personal account | no: "limited to GitHub organizations" | no: runners "only support repositories owned by GitHub organizations" | yes: "a personal account or an organization" |
| Price, 4 CPUs per minute | $0.008, 1,500 such minutes free a month | $0.012, after $20 a month with 2,000 two-CPU minutes | about $0.006, no monthly fee on the Developer plan |
| Speed against GitHub, one CPU | about 1.6x (independent benchmark, runs-on.com); own claim 2x | not found | about 1.8x (same benchmark) |
| Rights of its GitHub app | read and write on actions, code, workflows, pull requests, checks | not checked in detail | includes **administration: read and write**, which covers branch protection |
| Forks and public repositories | nothing found in its documentation | nothing found | nothing found |

Cost a month for the backend tests and mutation only, 202 finished runs in 30 days, at the speeds above (Depot assumed at 1.6x):

| | machine minutes on GitHub | Blacksmith | Depot | Namespace |
|---|---|---|---|---|
| without the free splits | 27,100 | about $123 | about $211 | about $90 |
| with the free splits | 10,500 | about $40 | about $87 | about $35 |

**What it would bring.** After the splits a pull request takes about 9 minutes. Faster machines for tests and mutation would
take the two backend chains from about 8 to about 5 minutes. The frontend mutation job (6.3 minutes) would then be the
longest, so the whole would end at about 7. This is an estimate.

**Forks.** A pull request from a fork runs the fork's own copy of the workflow. A condition in the file cannot stop it from
asking for a paid machine; only the approval of outside contributors can. GitHub advises against self-hosted runners for
public repositories; these services use a new virtual machine per job, which removes the main reason but not the cost risk.

**Moving to an organization** (needed for Blacksmith and Depot). GitHub keeps issues, pull requests, secrets, webhooks and
deploy keys, and redirects the old links, except GitHub Pages. Its page does not mention branch protection: check it after
the move. The limit of 20 jobs at a time stays on a free organization.

**Recommendation: no, not now.** The free splits bring most of the speed for $0. Blacksmith and Depot are impossible on a
personal account. If 9 minutes is still too long, Namespace works without moving the repository, but its app asks for rights
on the settings. Owner's steps in that case:

1. Read the rights the app asks for and decide whether they are acceptable.
2. Create the Namespace account and install the app for this repository only.
3. Set a spending limit there, if the service offers one.
4. In the repository settings, require approval for all outside contributors.
5. Set the repository variable `CI_FAST_RUNNER` to the label, for example `nscloud-ubuntu-24.04-amd64-4x8`.
6. Compare three runs. To go back, delete the variable.

## Decision Log

- 2026-12-28: the whole-suite passes moved to four shared set-up jobs; running them in parallel inside each part gave only about 2x.
- 2026-12-28: every pytest process runs on its own CPU with its own database instead of adding pytest-xdist (no new packages).
- 2026-12-28: the short gates share a job but stay separate steps, so one failure does not hide the next.
- 2026-12-28: no change to `deploy.yml`: about 4 minutes, and a mistake there touches the live site.
- 2026-12-28: T3 Code was read for ideas only (shards, shared set-up action, read-only checks side by side in one job); no code was copied.

## Found, not fixed

- A mutant's forked test process can fail because of a leaked event loop instead of an assertion, and then counts as killed. This was so before.
- Slow tests: `test_added_texts_ae0762.py` 111 s, `test_identity_conversation_safety_net.py` 61 s, `test_slop_gate_export.py` 41 s,
  `test_etiqueta_export.py` 38 s, `test_full_picture_slides_ae0738.py` 37 s.

## Files Touched

- `scripts/ci/`: `mutation_run.py`, `mutation-score-gate.sh`, `mutation-survivor-diffs.sh`, `test_workers.py`, `test_times.py`, `test_seconds.json`, `test_shard.py`, `gates.sh`
- `.github/workflows/` (ci-gate, backend and frontend quality gates), `.github/actions/frontend-deps/action.yml`
- `backend/tests/conftest.py`, `backend/tests/unit/scripts_ci/`, `backend/tests/unit/test_no_implicit_event_loop.py`
- `docs/guides/ci-quality-gates.md`, `docs/guides/qa-checkpoints.md`

## Test Evidence

See `.agent/reports/AE-0772.dev-summary.md`.
