#!/usr/bin/env bash
# =============================================================================
# gates.sh — single source of truth for every quality gate.
#
# The CI Gate aggregator (.github/workflows/ci-gate.yml, AE-0203) calls those
# workflows for changed scopes and is the single required check on main.
# Both CI (.github/workflows/*-quality-gates.yml) and the /qa-agent skill invoke
# THIS script. A gate is defined exactly once here, so the local QA verdict and
# the PR verdict cannot drift (the AE QA-guardian fix). Adding a gate to CI means
# adding it here; there is no second definition to keep in sync.
#
# Usage:
#   scripts/ci/gates.sh backend                 # run all backend gates
#   scripts/ci/gates.sh frontend                # run all frontend gates
#   scripts/ci/gates.sh all                     # backend + frontend
#   scripts/ci/gates.sh backend:mutation        # run a single gate by name
#   scripts/ci/gates.sh backend --changed-only  # fast local subset (no DB, no slow)
#   scripts/ci/gates.sh backend --except=mutation  # every gate but one, which
#                                               # another CI job runs (AE-0698)
#   scripts/ci/gates.sh backend --list          # print the gates, run nothing
#
# Per-gate exit status (also reflected in the JSON summary line):
#   0   PASS      — gate ran and succeeded
#   1   FAIL      — gate ran and failed
#   77  SKIPPED   — gate could NOT run here (missing service / not applicable).
#                   SKIPPED is INCONCLUSIVE — it is NEVER PASS. The QA agent must
#                   downgrade its verdict for any material skipped gate.
#
# Group invocation exits 1 if ANY gate FAILED. SKIPPED alone does not fail the
# group exit, but every skip is recorded in the GATES_JSON summary so callers
# can treat it as inconclusive.
#
# Env:
#   GATES_REQUIRE_ALL=1   Treat SKIPPED as FAIL (set by CI — services must exist).
#   GATES_BASE_REF=ref    Diff base for changed-file gates (default: origin/main).
#   DATABASE_URL=...      Presence enables the Postgres-dependent gates locally.
# =============================================================================
set -uo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
SCRIPT_DIR="$REPO_ROOT/scripts/ci"
BASE_REF="${GATES_BASE_REF:-origin/main}"

readonly EXIT_PASS=0
readonly EXIT_FAIL=1
readonly EXIT_SKIP=77

# AE-0239 preflight (require_tool): SKIP, don't FAIL, when a frontend gate's
# jscpd/knip binary is absent locally. Default the probe dir to the npm-local bin;
# a test can override FRONTEND_BIN_DIR to simulate a missing tool.
FRONTEND_BIN_DIR="${FRONTEND_BIN_DIR:-$REPO_ROOT/frontend/node_modules/.bin}"
# shellcheck source=scripts/lib/require_tool.sh
source "$REPO_ROOT/scripts/lib/require_tool.sh"
# AE-0448: mutation runs in CI only — outside GitHub Actions the mutation gates
# SKIP (77) before starting mutmut/Stryker. CI still runs them (GATES_REQUIRE_ALL=1
# turns a SKIP there into a FAIL, so the guard cannot hide a missing run).
# shellcheck source=scripts/lib/mutation_ci_only.sh
source "$REPO_ROOT/scripts/lib/mutation_ci_only.sh"
# fetch_base_main: fetch origin/main without making a full local clone shallow.
# shellcheck source=scripts/lib/diff_base.sh
source "$REPO_ROOT/scripts/lib/diff_base.sh"

# Gates skipped by --changed-only: need a service (DB) or are slow / whole-repo.
CHANGED_ONLY_SKIP=" test diff-cover migrations schema-drift mutation build "

# -----------------------------------------------------------------------------
# Result accumulation
# -----------------------------------------------------------------------------
RESULT_NAMES=()
RESULT_STATUS=()

record() { RESULT_NAMES+=("$1"); RESULT_STATUS+=("$2"); }

postgres_available() {
  # A DATABASE_URL (CI service or local override) is the contract for DB gates.
  [[ -n "${DATABASE_URL:-}" ]]
}

# Run one gate function, capture status, normalise SKIPPED under GATES_REQUIRE_ALL.
run_gate() {
  local name="$1" fn="$2"
  echo "::group::gate ${name}" 2>/dev/null || echo "----- gate ${name} -----"
  ( "$fn" )
  local code=$?
  echo "::endgroup::" 2>/dev/null || true

  local status
  case "$code" in
    "$EXIT_PASS") status="PASS" ;;
    "$EXIT_SKIP")
      if [[ "${GATES_REQUIRE_ALL:-0}" == "1" ]]; then
        status="FAIL"
        echo "ERROR: gate '${name}' was SKIPPED but GATES_REQUIRE_ALL=1 (CI requires every gate to run)." >&2
      else
        status="SKIP"
      fi
      ;;
    *) status="FAIL" ;;
  esac
  echo ">>> ${name}: ${status}"
  record "$name" "$status"
}

# =============================================================================
# Backend gates — each command is byte-faithful to backend-quality-gates.yml
# =============================================================================
gate_backend_format()   { cd "$REPO_ROOT/backend" && uv run ruff format --check src/; }
gate_backend_lint()     { cd "$REPO_ROOT/backend" && uv run ruff check src/; }

gate_backend_lint_diff() {
  cd "$REPO_ROOT"
  fetch_base_main || {
    echo "origin/main unavailable — skipping ruff diff check."; return "$EXIT_SKIP"; }
  mapfile -t CHANGED < <(git diff --name-only "${BASE_REF}"...HEAD -- 'backend/**/*.py' 2>/dev/null | sed 's|^backend/||')
  ((${#CHANGED[@]} == 0)) && { echo "No changed Python files."; return "$EXIT_PASS"; }
  cd "$REPO_ROOT/backend" && uv run ruff check --diff "${CHANGED[@]}"
}

gate_backend_blanket_ignore() {
  cd "$REPO_ROOT/backend"
  if grep -q 'src/rag_backend/\*\*' pyproject.toml; then
    echo "ERROR: Blanket ignore 'src/rag_backend/**' found in pyproject.toml" >&2
    echo "Per-file-ignores must target specific files, not whole directories." >&2
    return "$EXIT_FAIL"
  fi
  echo "OK: no blanket ignore."
}

gate_backend_strict_diff() { bash "$SCRIPT_DIR/ruff-strict-changed.sh"; }
gate_backend_type()        { cd "$REPO_ROOT/backend/src" && uv run mypy rag_backend/ --explicit-package-bases; }
gate_backend_imports()     { cd "$REPO_ROOT/backend" && uv run lint-imports; }
gate_backend_arch_ratchet() { cd "$REPO_ROOT" && python3 scripts/metrics/import_baseline.py --check; }
gate_backend_docstrings()  { cd "$REPO_ROOT/backend" && uv run interrogate src/ --verbose; }
gate_backend_dead_code()   { cd "$REPO_ROOT/backend" && uv run vulture src/ vulture_whitelist.py --min-confidence 80; }
# Anti-hardcoded-prompt checker (AE-0244): prompts must live in the registry
# (.md/.yaml), not inline in agents/ or application/services/. stdlib-only AST scan.
gate_backend_inline_prompts() { cd "$REPO_ROOT" && python3 scripts/check_inline_prompts.py; }
# AE-0446: every NEW Gherkin scenario needs a test that names it ("Scenario: <title>");
# the pre-existing backlog is grandfathered in scripts/gherkin_refs_baseline.json (shrink-only).
gate_backend_gherkin_refs()  { cd "$REPO_ROOT" && python3 scripts/check_gherkin_refs.py --scope backend; }
gate_frontend_gherkin_refs() { cd "$REPO_ROOT" && python3 scripts/check_gherkin_refs.py --scope frontend; }
# Comment policy (Pedro's rule): backend .py keeps only docstrings, tool directives
# and Gherkin "Scenario:" references; no ticket ids or TODO markers. Frontend runs
# the same policy via `npm run lint:comments` inside `npm run lint`.
gate_backend_comments() { cd "$REPO_ROOT" && python3 scripts/ci/check_comments.py; }
# Blog-v1 dead-code regression guard (AE-0428): the removed v1 carousel-blog
# surface (blog_image_map, v1 blog schemas/hooks/components, cleanup_blog_markdown)
# must not reappear in backend/src or frontend/src. stdlib-only token scan. Runs in
# both scopes because it spans both trees.
gate_blog_v1_dead_code() { cd "$REPO_ROOT" && python3 scripts/check_blog_v1_dead_code.py; }
# Redis factory enforcement (AE-0302): backend Redis clients must be built by
# the sanctioned authenticated factory — no direct redis imports elsewhere.
gate_backend_redis_factory() { cd "$REPO_ROOT" && python3 scripts/check_redis_factory.py; }
# Autopilot prod env parity (AE-0359): deploy.yml and docker-compose.prod.yml
# must name the same autopilot variables, with AUTOPILOT_ENABLED defaulting false.
# AE-0393: the image bridge settings ride the same gate (deploy/compose/.env.example/Settings).
gate_backend_autopilot_env() { cd "$REPO_ROOT" && python3 scripts/ci/check_autopilot_env_parity.py && python3 scripts/ci/check_image_bridge_env_parity.py; }
# Healthcheck loopback (AE-0390): no compose healthcheck or Dockerfile
# HEALTHCHECK may probe localhost (busybox wget resolves it to [::1]).
gate_backend_healthcheck_loopback() { cd "$REPO_ROOT" && python3 scripts/ci/check_healthcheck_loopback.py; }
# OpenAPI artifact freshness: docs/architecture/openapi.json must equal the live
# FastAPI schema (the frontend schema-drift and contract tests read the artifact).
gate_backend_openapi_fresh() { cd "$REPO_ROOT/backend" && uv run python scripts/export_openapi.py --check; }
# Bandit is ADVISORY in CI (report artifact, `|| true`). Mirror that here so the
# QA verdict matches CI — the security subagent does the deep analysis.
gate_backend_bandit()      { cd "$REPO_ROOT/backend" && { uv run bandit -r src/ || echo "ADVISORY: bandit findings above (non-blocking, mirrors CI)."; }; }
# Advisories with no fixed release on 2026-12-22 (AE-0667, owner-approved). Only
# these ids are excepted; delete an id once its package ships a fix.
#   orjson 3.11.8: PYSEC-2026-4403, PYSEC-2026-4405, PYSEC-2026-4406
#   pillow 13.0.0: CVE-2026-137940
PIP_AUDIT_UNFIXED=(PYSEC-2026-4403 PYSEC-2026-4405 PYSEC-2026-4406 CVE-2026-137940)
gate_backend_pip_audit() {
  cd "$REPO_ROOT/backend"
  uv run pip-audit --desc "${PIP_AUDIT_UNFIXED[@]/#/--ignore-vuln=}"
}

gate_backend_integrity()  { bash "$SCRIPT_DIR/check-integrity.sh" backend; }

# Source-scoped copy-paste detection for the Python backend. Config and threshold
# live in backend/.jscpd.json (threshold may only ratchet DOWN; raising it is
# flagged by check-integrity.sh). Tests and the ADR-0009 facade files
# (modules/*/__init__.py, modules/*/public.py) are excluded by that config.
# jscpd is the frontend devDependency, so the binary comes from frontend/node_modules.
gate_backend_duplication() {
  require_tool jscpd || return $?
  cd "$REPO_ROOT/backend" && "$FRONTEND_BIN_DIR/jscpd" src --config .jscpd.json
}

# CI splits the suite over parallel jobs. BACKEND_TEST_PART=2/4 runs one part
# (scripts/ci/test_shard.py) and leaves its coverage in backend/coverage-part-2;
# BACKEND_COVERAGE_PARTS=dir runs no test and joins those files into the same
# coverage.xml and report that an unsplit run writes. Neither set: the whole suite.
# The sysmon core (Python 3.12+, else coverage falls back) needs half the CPU and
# keeps track of lines across the database driver's greenlet switches; the default
# tracer misses those lines and reports line numbers that do not exist.
gate_backend_test() {
  local -x COVERAGE_CORE="${COVERAGE_CORE:-sysmon}"
  cd "$REPO_ROOT/backend" || return "$EXIT_FAIL"
  if [[ -n "${BACKEND_COVERAGE_PARTS:-}" ]]; then
    uv run coverage combine --keep "$BACKEND_COVERAGE_PARTS"/coverage-part-* \
      && uv run coverage xml && uv run coverage report
    return $?
  fi
  postgres_available || { echo "DATABASE_URL not set — Postgres-dependent gate cannot run locally."; return "$EXIT_SKIP"; }
  if [[ -n "${BACKEND_TEST_PART:-}" ]]; then
    local listed files
    listed="$(python3 "$SCRIPT_DIR/test_shard.py" "$BACKEND_TEST_PART")" || return "$EXIT_FAIL"
    mapfile -t files <<< "$listed"
    COVERAGE_FILE="coverage-part-${BACKEND_TEST_PART%%/*}" \
      uv run pytest --durations=15 --cov=rag_backend --cov-report= "${files[@]}"
    return $?
  fi
  uv run pytest --cov=rag_backend --cov-report=xml --cov-report=term
}

gate_backend_diff_cover() {
  postgres_available || { echo "DATABASE_URL not set — diff-cover needs coverage.xml from the test gate."; return "$EXIT_SKIP"; }
  cd "$REPO_ROOT"
  fetch_base_main || { echo "origin/main unavailable."; return "$EXIT_SKIP"; }
  [[ -f "$REPO_ROOT/backend/coverage.xml" ]] || { echo "coverage.xml absent — run the 'test' gate first."; return "$EXIT_SKIP"; }
  # diff-cover compares `${BASE_REF}...HEAD` (merge-base). On a branch based on an
  # OLDER main, a shallow (CI) clone may not contain the merge-base,
  # which makes diff-cover crash on its internal `git diff` rather than report. Try
  # to deepen so the merge-base is present; if it still cannot be computed (truly
  # disjoint history), SKIP (inconclusive) instead of crashing. (See AE-0157.)
  if ! git merge-base "${BASE_REF}" HEAD >/dev/null 2>&1; then
    git fetch origin main --deepen=200 2>/dev/null || true
    git fetch --unshallow 2>/dev/null || true
  fi
  if ! git merge-base "${BASE_REF}" HEAD >/dev/null 2>&1; then
    echo "No merge-base with ${BASE_REF} (diverged/old base) — diff-cover inconclusive."
    return "$EXIT_SKIP"
  fi
  cd "$REPO_ROOT/backend" && uv run diff-cover coverage.xml --compare-branch="${BASE_REF}" --fail-under=75
}

gate_backend_migrations() {
  postgres_available || { echo "DATABASE_URL not set — migration gate cannot run locally."; return "$EXIT_SKIP"; }
  cd "$REPO_ROOT/backend"
  uv run alembic upgrade head || return "$EXIT_FAIL"
  local before new
  before=$(ls alembic/versions/*.py 2>/dev/null | sort)
  uv run alembic revision --autogenerate -m _driftcheck >/dev/null || return "$EXIT_FAIL"
  new=$(comm -13 <(printf '%s\n' "$before") <(ls alembic/versions/*.py | sort))
  if [[ -z "$new" ]]; then echo "ERROR: drift check could not generate a revision" >&2; return "$EXIT_FAIL"; fi
  if grep -Eq '^\s*op\.' "$new"; then
    echo "ERROR: Schema drift — models differ from the alembic baseline (AE-0086)." >&2
    grep -E '^\s*op\.' "$new" || true
    rm -f "$new"; return "$EXIT_FAIL"
  fi
  rm -f "$new"
  uv run alembic downgrade base
}

# Schema-vs-models drift (AE-0207). Upgrades a live DB to head, then fails if any
# mapped ORM column is absent from the connected schema (information_schema). This
# is the exact-class detector for the prod failures (a model column with no
# migration / not applied) that `create_all`-bootstrapped prod silently 500s on.
# Postgres-dependent: SKIPs locally without DATABASE_URL (CI sets the service).
gate_backend_schema_drift() {
  postgres_available || { echo "DATABASE_URL not set — schema-drift gate needs a live DB."; return "$EXIT_SKIP"; }
  cd "$REPO_ROOT/backend"
  uv run alembic upgrade head || return "$EXIT_FAIL"
  uv run python -m rag_backend.infrastructure.database.check_drift_cli
}

gate_backend_mutation() { mutation_ci_only || return $?; bash "$SCRIPT_DIR/mutation-score-gate.sh" 75; }

# =============================================================================
# Frontend gates — byte-faithful to frontend-quality-gates.yml
# =============================================================================
gate_frontend_lint()            { cd "$REPO_ROOT/frontend" && npm run lint; }
gate_frontend_lint_changed()    { cd "$REPO_ROOT/frontend" && npm run lint:changed; }
# Component-type-location ratchet (AE-0144). Also runs inside `npm run lint`;
# registered standalone so CI and /qa-agent can invoke it directly and report it
# as its own gate (mirrors how boundaries/url/circular live under lint).
gate_frontend_component_types() { cd "$REPO_ROOT/frontend" && npm run lint:component-types; }
gate_frontend_typecheck()       { cd "$REPO_ROOT/frontend" && npm run typecheck; }
# Production build (AE-0167). Catches build-only breakage that tsc/lint/test miss
# — e.g. a client-only hook in an RSC-reachable file without "use client" (AE-0155),
# which only `next build` flags. Slow; skipped by --changed-only.
gate_frontend_build()           { cd "$REPO_ROOT/frontend" && npm run build; }
# Source-scoped copy-paste detection (AE-0149). Also runs inside `npm run lint`;
# registered standalone so CI and /qa-agent can invoke it directly. Threshold
# lives in frontend/.jscpd.json and may only ratchet DOWN (raising it is flagged
# by check-integrity.sh). Test/spec/story files are excluded by design — egregious
# test duplication is advisory only (AE-0151, gate_frontend_duplication_tests).
gate_frontend_duplication()     { require_tool jscpd || return $?; cd "$REPO_ROOT/frontend" && npm run lint:dup; }
# Dead-export ratchet (AE-0152): knip-based, identity-keyed baseline. Blocks
# NET-NEW unused exports in PR-changed files (day one); pre-existing/unchanged-file
# findings are advisory until the full-tree flip. Baseline is down-only (raising
# its count is flagged by check-integrity.sh). Needs git history for the diff.
gate_frontend_dead_code()       { require_tool knip || return $?; cd "$REPO_ROOT/frontend" && DEAD_CODE_FULL_TREE_BLOCKING=1 npm run lint:dead-code; }
# Advisory in CI (continue-on-error); reports test-file duplication, never blocks.
gate_frontend_duplication_tests() { require_tool jscpd || return $?; cd "$REPO_ROOT/frontend" && { npm run lint:dup:tests || echo "ADVISORY: jscpd test-duplication findings above (non-blocking, mirrors CI)."; }; }
# Advisory dead-FILE report (AE-0178): knip file scope surfaces unused files
# (the class the blocking export-scoped dead-code gate, AE-0152, does NOT cover).
# Too noisy to block (barrel-reachable / framework files); ALWAYS non-blocking —
# `|| echo ADVISORY` swallows knip's non-zero exit so the gate can only PASS.
# Mirrors the duplication-tests / mutation advisory idiom above.
gate_frontend_dead_files() { require_tool knip || return $?; cd "$REPO_ROOT/frontend" && { npm run lint:dead-files || echo "ADVISORY: knip dead-file findings above (non-blocking, advisory report only)."; }; }
gate_frontend_legacy_guard()    { cd "$REPO_ROOT/frontend" && npm run check:legacy; }
gate_frontend_legacy_inventory() { cd "$REPO_ROOT/frontend" && npm run check:legacy-inventory; }
# FRONTEND_TEST_PART=1/2 runs one part of the suite (CI splits it over two jobs).
gate_frontend_test()            { cd "$REPO_ROOT/frontend" && npm run test -- --run ${FRONTEND_TEST_PART:+--shard="$FRONTEND_TEST_PART"}; }
gate_frontend_security()        { cd "$REPO_ROOT/frontend" && npm audit --audit-level=high; }
gate_frontend_format()          { cd "$REPO_ROOT/frontend" && npx prettier --check "src/**/*.{ts,tsx,json,css,md}"; }
gate_frontend_integrity()       { bash "$SCRIPT_DIR/check-integrity.sh" frontend; }
# Advisory in CI (continue-on-error); reported but never blocks. CI only (AE-0448).
gate_frontend_mutation()        { mutation_ci_only || return $?; cd "$REPO_ROOT/frontend" && { npm run test:mutate || echo "ADVISORY: Stryker findings above (non-blocking, mirrors CI)."; }; }
# OpenAPI<->Zod schema-drift (AE-0141). BLOCKING (AE-0157): drift reconciled to
# 0; the npm script runs with --strict so any new drift exits non-zero.
gate_frontend_schema_drift()    { cd "$REPO_ROOT/frontend" && npm run check:schema-drift; }

# =============================================================================
# Gate registries (ordered). Name -> function.
# =============================================================================
BACKEND_GATES=(
  format:gate_backend_format
  lint:gate_backend_lint
  lint-diff:gate_backend_lint_diff
  blanket-ignore:gate_backend_blanket_ignore
  strict-diff:gate_backend_strict_diff
  type:gate_backend_type
  imports:gate_backend_imports
  arch-ratchet:gate_backend_arch_ratchet
  docstrings:gate_backend_docstrings
  dead-code:gate_backend_dead_code
  inline-prompts:gate_backend_inline_prompts
  gherkin-refs:gate_backend_gherkin_refs
  comments:gate_backend_comments
  blog-v1-dead-code:gate_blog_v1_dead_code
  redis-factory:gate_backend_redis_factory
  autopilot-env:gate_backend_autopilot_env
  healthcheck-loopback:gate_backend_healthcheck_loopback
  openapi-fresh:gate_backend_openapi_fresh
  bandit:gate_backend_bandit
  pip-audit:gate_backend_pip_audit
  integrity:gate_backend_integrity
  duplication:gate_backend_duplication
  test:gate_backend_test
  diff-cover:gate_backend_diff_cover
  migrations:gate_backend_migrations
  schema-drift:gate_backend_schema_drift
  mutation:gate_backend_mutation
)

FRONTEND_GATES=(
  lint:gate_frontend_lint
  lint-changed:gate_frontend_lint_changed
  component-types:gate_frontend_component_types
  duplication:gate_frontend_duplication
  dead-code:gate_frontend_dead_code
  blog-v1-dead-code:gate_blog_v1_dead_code
  typecheck:gate_frontend_typecheck
  build:gate_frontend_build
  legacy-guard:gate_frontend_legacy_guard
  gherkin-refs:gate_frontend_gherkin_refs
  legacy-inventory:gate_frontend_legacy_inventory
  format:gate_frontend_format
  security:gate_frontend_security
  integrity:gate_frontend_integrity
  test:gate_frontend_test
  schema-drift:gate_frontend_schema_drift
  duplication-tests:gate_frontend_duplication_tests
  dead-files:gate_frontend_dead_files
  mutation:gate_frontend_mutation
)

lookup_fn() {
  local scope="$1" gate="$2" entry
  local -n registry="$([[ "$scope" == backend ]] && echo BACKEND_GATES || echo FRONTEND_GATES)"
  for entry in "${registry[@]}"; do
    [[ "${entry%%:*}" == "$gate" ]] && { echo "${entry#*:}"; return 0; }
  done
  return 1
}

# Print the gates a scope would run, one per line, without running them.
list_scope() {
  local scope="$1" entry
  local -n registry="$([[ "$scope" == backend ]] && echo BACKEND_GATES || echo FRONTEND_GATES)"
  for entry in "${registry[@]}"; do
    [[ "${entry%%:*}" == "$EXCEPT_GATE" ]] || echo "${scope}:${entry%%:*}"
  done
}

run_scope() {
  local scope="$1" changed_only="$2" entry name fn
  local -n registry="$([[ "$scope" == backend ]] && echo BACKEND_GATES || echo FRONTEND_GATES)"
  for entry in "${registry[@]}"; do
    name="${entry%%:*}"; fn="${entry#*:}"
    if [[ "$changed_only" == "1" && "$CHANGED_ONLY_SKIP" == *" $name "* ]]; then
      echo ">>> ${scope}:${name}: SKIP (--changed-only)"; record "${scope}:${name}" "SKIP"; continue
    fi
    if [[ "$name" == "$EXCEPT_GATE" ]]; then
      echo ">>> ${scope}:${name}: SKIP (--except)"; record "${scope}:${name}" "SKIP"; continue
    fi
    run_gate "${scope}:${name}" "$fn"
  done
}

print_summary() {
  local i n_pass=0 n_fail=0 n_skip=0 json="" sep=""
  echo
  echo "================= GATE SUMMARY ================="
  for i in "${!RESULT_NAMES[@]}"; do
    printf '  %-28s %s\n' "${RESULT_NAMES[$i]}" "${RESULT_STATUS[$i]}"
    case "${RESULT_STATUS[$i]}" in
      PASS) ((n_pass++)) ;; FAIL) ((n_fail++)) ;; SKIP) ((n_skip++)) ;;
    esac
    json="${json}${sep}{\"gate\":\"${RESULT_NAMES[$i]}\",\"status\":\"${RESULT_STATUS[$i]}\"}"; sep=","
  done
  echo "-----------------------------------------------"
  echo "  PASS=${n_pass}  FAIL=${n_fail}  SKIP=${n_skip}"
  echo "==============================================="
  # Machine-readable line for the QA agent to parse.
  echo "GATES_JSON: {\"pass\":${n_pass},\"fail\":${n_fail},\"skip\":${n_skip},\"results\":[${json}]}"
  return "$n_fail"
}

# -----------------------------------------------------------------------------
# Argument parsing
# -----------------------------------------------------------------------------
TARGET="${1:-}"
CHANGED_ONLY=0
LIST_ONLY=0
EXCEPT_GATE=""
for arg in "${@:2}"; do
  [[ "$arg" == "--changed-only" ]] && CHANGED_ONLY=1
  [[ "$arg" == "--list" ]] && LIST_ONLY=1
  [[ "$arg" == --except=* ]] && EXCEPT_GATE="${arg#--except=}"
done

[[ -z "$TARGET" ]] && { echo "Usage: gates.sh <backend|frontend|all|scope:gate> [--changed-only] [--except=<gate>] [--list]" >&2; exit 2; }

if [[ -n "$EXCEPT_GATE" ]]; then
  [[ "$TARGET" == backend || "$TARGET" == frontend ]] || { echo "--except needs the backend or frontend scope" >&2; exit 2; }
  lookup_fn "$TARGET" "$EXCEPT_GATE" >/dev/null || { echo "Unknown gate: ${TARGET}:${EXCEPT_GATE}" >&2; exit 2; }
fi

if [[ "$LIST_ONLY" == 1 ]]; then
  [[ "$TARGET" == backend || "$TARGET" == frontend ]] || { echo "--list needs the backend or frontend scope" >&2; exit 2; }
  list_scope "$TARGET"; exit 0
fi

case "$TARGET" in
  all)
    run_scope backend "$CHANGED_ONLY"
    run_scope frontend "$CHANGED_ONLY"
    ;;
  backend|frontend)
    run_scope "$TARGET" "$CHANGED_ONLY"
    ;;
  *:*)
    scope="${TARGET%%:*}"; gate="${TARGET#*:}"
    [[ "$scope" == backend || "$scope" == frontend ]] || { echo "Unknown scope: $scope" >&2; exit 2; }
    fn="$(lookup_fn "$scope" "$gate")" || { echo "Unknown gate: $TARGET" >&2; exit 2; }
    run_gate "$TARGET" "$fn"
    ;;
  *)
    echo "Unknown target: $TARGET" >&2; exit 2 ;;
esac

print_summary
exit $?
