#!/usr/bin/env bash
# Mutation-score gate (AE-0049).
#
# Runs mutmut, exports the CI/CD stats JSON, computes the mutation score, and
# fails if it drops below the threshold. mutmut 3.x has no built-in
# --fail-under, so we derive the score from `mutmut export-cicd-stats`.
#
# Score = killed / (killed + survived + timeout + suspicious)
# (skipped / no_tests mutants are excluded — they were never executed and so
#  cannot be killed; counting them would understate the score artificially).
#
# Usage: mutation-score-gate.sh [THRESHOLD]
#   THRESHOLD  Minimum acceptable score as a percentage (default: 75).
#
# CI splits the run over parallel jobs (each still generates every mutant):
#   MUTATION_SETUP_PART=2/4  Make mutmut's two whole-suite passes for one share of
#                        the tests, write backend/mutation-setup-2.json, and stop.
#   MUTATION_SETUP=dir   Take those passes from the files in dir. mutation_run.py
#                        fails when a test is missing from them or in them twice.
#   MUTATION_DIGITS=18   Test only the mutants whose number ends in 1 or 8, and
#                        leave the score to the job that has every part.
#   MUTATION_PARTS=dir   Run nothing: score the parts' stats files under dir.
#                        mutation_score.py fails when a mutant has no result.
# Without either, one job tests every mutant and scores the run.
#
# CI only (AE-0448): outside GitHub Actions this exits 77 before starting mutmut
# unless ALLOW_LOCAL_MUTATION=1 (see scripts/lib/mutation_ci_only.sh).
set -euo pipefail

THRESHOLD="${1:-75}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
# shellcheck source=scripts/lib/mutation_ci_only.sh
source "$ROOT/scripts/lib/mutation_ci_only.sh"
mutation_ci_only || exit $?
STATS_FILE="$ROOT/backend/mutants/mutmut-cicd-stats.json"

cd "$ROOT/backend"

# mutation_run.py is mutmut with those passes spread over the CPUs; -P keeps this
# directory off the import path, as with the mutmut command.
MUTMUT=(uv run python -P "$ROOT/scripts/ci/mutation_run.py")

if [[ -n "${MUTATION_SETUP_PART:-}" ]]; then
  exec "${MUTMUT[@]}" setup "$MUTATION_SETUP_PART" "mutation-setup-${MUTATION_SETUP_PART%%/*}.json"
fi

if [[ -n "${MUTATION_PARTS:-}" ]]; then
  mapfile -t STATS < <(find "$MUTATION_PARTS" -name '*.json' | sort)
  ((${#STATS[@]})) || { echo "ERROR: no mutation stats under $MUTATION_PARTS" >&2; exit 1; }
else
  STATS=("$STATS_FILE")
  ONLY=()
  [[ -n "${MUTATION_DIGITS:-}" ]] && ONLY=("*__mutmut_*[${MUTATION_DIGITS}]")
  echo "Running mutation tests (mutmut)… ${ONLY[*]:-every mutant}"
  # mutmut exits non-zero when mutants survive; the score below decides pass/fail.
  "${MUTMUT[@]}" run ${ONLY[@]+"${ONLY[@]}"} || true

  echo "Exporting mutation stats…"
  uv run mutmut export-cicd-stats
  if [ ! -f "$STATS_FILE" ]; then
    echo "ERROR: mutation stats file not found at $STATS_FILE" >&2
    exit 1
  fi
fi

if [[ -n "${MUTATION_DIGITS:-}" && -z "${MUTATION_PARTS:-}" ]]; then
  # When the clean test run fails, no mutant has a result: stop here, so it does
  # not look like a pass until the parts are combined.
  python3 - "$STATS_FILE" <<'PY'
import json
import sys

with open(sys.argv[1]) as fh:
    data = json.load(fh)
total = data.pop("total")
tested = sum(data.values())
print(f"This part tested {tested} of {total} mutants.")
sys.exit(0 if tested else 1)
PY
  exit $?
fi

if python3 "$ROOT/scripts/ci/mutation_score.py" "$THRESHOLD" "${STATS[@]}"; then
  echo "PASS: the mutation score meets the ${THRESHOLD}% threshold."
  exit 0
fi

cat >&2 <<EOF
FAIL: the mutation run is incomplete or its score is below ${THRESHOLD}%.

To fix:
  1. Inspect surviving mutants:   cd backend && uv run mutmut results
  2. Show a specific mutant:       cd backend && uv run mutmut show <id>
  3. Strengthen the test that should have killed it (add/assert behavior).
  4. Re-check on the PR's CI mutation job (mutation runs in CI only — AE-0448).

See docs/decisions/0005-adopt-mutation-testing.md for thresholds.
EOF
exit 1
