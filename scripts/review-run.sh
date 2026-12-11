#!/bin/sh
# Run a foreground review with its own disposable output directory.
set -eu
if [ "$#" -eq 0 ]; then
  echo 'Usage: pnpm review:run <command> [args...]' >&2
  exit 2
fi
ATLAS_REVIEW_DIR=$(mktemp -d "${TMPDIR:-/tmp}/atlas-review.XXXXXXXX")
export ATLAS_REVIEW_DIR
# Keep the cleanup target independent of anything the child exports.
trap 'rm -rf -- "$ATLAS_REVIEW_DIR"' EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM
"$@"
