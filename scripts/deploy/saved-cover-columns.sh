#!/usr/bin/env bash
# Add the saved-cover columns to carousel_creator_assets on prod (AE-0688).
#
# Prod never runs Alembic, and create_all adds no column to an existing table, so
# business_profile_key and hidden_at reach prod here. Covers already stored take the
# company of the carousel they were made for; one without a company is a personal one.
# Safe to run any number of times.
#
#   saved-cover-columns.sh before <compose-file>
#     In a one-off container of the new image, while the app is down. A failure only
#     warns: the stack still comes up, and `after` tries again.
#   saved-cover-columns.sh after <compose-file>
#     In the running backend. Its exit code is the result: without the columns every
#     read of a photo or a cover fails, so the deploy job must fail.
#
# Exit 2 only on a usage error.
set -u

readonly MODULE="rag_backend.scripts.saved_cover_columns"
readonly EXIT_USAGE=2
readonly USAGE="usage: $0 before|after <compose-file>"

if [ "$#" -ne 2 ] || [ -z "$2" ]; then
  echo "$USAGE" >&2
  exit "$EXIT_USAGE"
fi

one_shot() {
  docker compose -f "$COMPOSE_FILE" "$@" python -m "$MODULE" --apply --verify
}

COMPOSE_FILE="$2"
case "$1" in
  before)
    if ! one_shot run --rm --no-deps backend; then
      echo "::warning::saved cover columns failed; bringing the stack up and trying again after"
    fi
    ;;
  after)
    if ! one_shot exec -T backend; then
      echo "::error::saved cover columns failed: run 'python -m $MODULE --apply --verify' on the droplet"
      exit 1
    fi
    ;;
  *)
    echo "$USAGE" >&2
    exit "$EXIT_USAGE"
    ;;
esac
