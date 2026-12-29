# CI Quality Gates

Deterministic quality enforcement for **backend** and **frontend**, grouped by project. These workflows implement the CI subset described in [QA Checkpoints §7](./qa-checkpoints.md#7-cicd-quality-gates).

The full `/qa-agent` skill remains **on-demand** for acceptance-criteria validation, deep security review, and architecture judgment.

## Workflows

| Workflow | File | Runs on |
|----------|------|---------|
| CI Gate | [`ci-gate.yml`](../../.github/workflows/ci-gate.yml) | Every pull request. Calls the two workflows below for the sides the change touches, then reports one check, `ci-gate` |
| Backend | [`backend-quality-gates.yml`](../../.github/workflows/backend-quality-gates.yml) | Called by CI Gate; on its own after a push to `main` |
| Frontend | [`frontend-quality-gates.yml`](../../.github/workflows/frontend-quality-gates.yml) | Called by CI Gate; on its own after a push to `main` |

Each gate runs **once** per pull request (AE-0719). Before, both quality workflows ran on the pull request and CI Gate ran every gate again. On a pull request the checks carry the caller's name in front, for example `backend-gate / backend / Lint & Format`.

### Long runs are split

| Run | Parts | How the parts become one result |
|-----|-------|-------------------------------|
| Backend tests | 4 | [`test_shard.py`](../../scripts/ci/test_shard.py) gives each file to one part, balanced by the seconds in `test_seconds.json`. In a job, [`test_workers.py`](../../scripts/ci/test_workers.py) runs one pytest per CPU, each with its own database. `backend / Test & Coverage` joins the coverage and fails when any part failed |
| Backend mutation | 5 | Each part tests the mutants whose number ends in its digits. `backend / Mutation (blocking ≥75%)` adds the results up with [`mutation_score.py`](../../scripts/ci/mutation_score.py) and fails when a mutant has no result |
| Frontend tests | 2 | `vitest --shard` |

Mutation does not wait for the tests. Before it tests a mutant, mutmut runs the whole suite twice. Four `backend / Mutation set-up` jobs do that once for all parts, with [`mutation_run.py`](../../scripts/ci/mutation_run.py) (AE-0772). Each part fails when a test is missing from their result. A new test file needs no registration: the parts are worked out from the files on disk.

### Short gates share a job

`frontend / Checks` and `backend / Checks` run every short gate as a step of its own, under the name its job had before (AE-0772). Each step runs even when another failed. GitHub runs a limited number of jobs at a time for an account, so a job per gate kept the long runs waiting.

`frontend/node_modules` is cached per lockfile by the action [`frontend-deps`](../../.github/actions/frontend-deps/action.yml); `npm ci` runs only when the lockfile changed.

## Backend jobs

| Job name | Purpose |
|----------|---------|
| `backend / Checks` | integrity, Ruff format + lint, comment policy, OpenAPI freshness, strict diff (`PLR0913`, `C901`, `PLR0912` on changed lines), import-linter + architecture ratchet, interrogate ≥80%, vulture, bandit + pip-audit, and the short repository checks: inline prompts, Gherkin references, Redis factory, loopback health checks and others |
| `backend / Type Check` | mypy |
| `backend / Test & Coverage` | pytest + diff-cover ≥75% vs `main` |
| `backend / Migrations (fresh DB)` | alembic upgrade, drift and downgrade on an empty database |
| `backend / Duplication` | jscpd (`backend/.jscpd.json`) |
| `backend / Mutation (blocking ≥75%)` | mutmut |

## Frontend jobs

| Job name | Purpose |
|----------|---------|
| `frontend / Lint` | ESLint errors repo-wide (`npm run lint` → `--quiet`) |
| `frontend / Checks` | integrity, `tsc --noEmit`, strict ESLint on the PR diff, Prettier, OpenAPI/Zod drift, jscpd, dead exports, component types, Gherkin references, removed v1 code, `npm audit`; advisory: test duplication and dead files |
| `frontend / Build` | `next build` |
| `frontend / Test` | vitest |
| `frontend / E2E auth baseline` | Playwright without a backend |
| `frontend / Mutation (advisory)` | Stryker (non-blocking) |

## Diff-scoped scripts

| Script | Used by |
|--------|---------|
| [`scripts/ci/changed-backend-files.sh`](../../scripts/ci/changed-backend-files.sh) | Backend strict ruff |
| [`scripts/ci/ruff-strict-changed.sh`](../../scripts/ci/ruff-strict-changed.sh) | `Strict Diff` step of `backend / Checks` |
| [`scripts/ci/changed-frontend-files.sh`](../../scripts/ci/changed-frontend-files.sh) | Frontend changed lint |
| [`scripts/ci/eslint-changed.mjs`](../../scripts/ci/eslint-changed.mjs) | `Lint (changed)` step of `frontend / Checks` |
| [`scripts/ci/post-pr-quality-comment.sh`](../../scripts/ci/post-pr-quality-comment.sh) | PR summary on gate failure |

## PR feedback

1. **reviewdog** — inline file/line comments on PRs when lint fails (Ruff, ESLint).
2. **`post-pr-quality-comment.sh`** — summary comment linking to QA checkpoints when a blocking job fails.
3. **Mutation** — the backend score blocks the merge below 75%; the frontend job posts a summary and does not block.

## Local commands

```bash
# Backend
cd backend && uv run ruff check src/ && uv run mypy rag_backend/ --explicit-package-bases
bash scripts/ci/ruff-strict-changed.sh

# Frontend
cd frontend && npm run lint && npm run lint:changed && npm run typecheck
```

## Pre-commit

[`.pre-commit-config.yaml`](../../.pre-commit-config.yaml) runs:

- Backend: ruff, gitleaks, import-linter, vulture
- Frontend: ESLint (errors only), TypeScript (on `frontend/src/**` changes)

## ESLint rollout policy

| Scope | Policy |
|-------|--------|
| Repo-wide | Errors only (`eslint --quiet`) — unused vars, hooks, explicit `any`, etc. |
| Changed files | ESLint errors only (`lint:changed` → `--quiet`) |
| `page.tsx` global | Warnings for `max-lines` / `max-lines-per-function` (legacy pages) |
| `page.tsx` in PR diff | Enforced as errors via `lint:changed` |

## Branch protection (GitHub Settings)

`main` requires one check: `ci-gate`. It fails when a blocking job of a called workflow, or the job that detects the changed sides, failed or was cancelled. A side that the change does not touch is skipped and counts as passed. Frontend mutation, dead files and test duplication are advisory.

## Optional faster runner

The backend test and mutation parts run on the label in the repository variable `CI_FAST_RUNNER` (AE-0772). The variable is **not set**, so they run on GitHub's machines like every other job. Delete the variable to go back.

- **A wrong label, or a service that is down:** GitHub leaves the job `queued` ("Waiting for a runner to pick up this job") for up to 24 hours, then cancels it. `timeout-minutes` does not count that time. `ci-gate` stays pending, so nothing is merged by mistake. A test or mutation part that is queued for more than 10 minutes while other jobs start is the sign: delete the variable, cancel the run and push again.
- **Pull requests from forks** use GitHub's machines. A fork can change the workflow in its own pull request, so this is no protection against abuse: keep the approval of outside contributors on, and read `.github/` before approving a run.
- **Check names** do not change.

## What CI catches vs manual QA

| PR #4-style issue | Enforced by |
|-------------------|-------------|
| Too many function args | Backend strict diff (`PLR0913`) |
| High complexity | Backend strict diff (`C901`), ESLint changed |
| Constants in `page.tsx` | ESLint changed (`max-lines`, import rules) |
| Unused variables | ESLint repo-wide |
| Missing hook deps | ESLint repo-wide (`exhaustive-deps`) |
| Magic strings | Convention + review; no automated rule yet |
| Acceptance criteria vs plan | `/qa-agent` (manual) |
