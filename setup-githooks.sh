#!/bin/sh
# Run once per clone: register hooks and mark pre-commit as executable.
set -e
cd "$(dirname "$0")"
chmod +x githooks/pre-commit 2>/dev/null || true
git config core.hooksPath githooks
echo "Set core.hooksPath to githooks (this repo)."
