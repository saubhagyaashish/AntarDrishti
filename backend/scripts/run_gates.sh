#!/usr/bin/env bash
# Local merge-gate script (PROJECT.md §6.6): runs the same checks a CI
# workflow would once a remote repository exists — migrations apply
# cleanly, then the full test suite (including Phase 1's reference-chart
# hard gate and Phase 3's concurrency/idempotency hard gates) is green.
# Trivial to lift into a GitHub Actions job later; not one today because
# no git repository exists yet for this project (see Phase 6 plan notes).
#
# Requires the real dev stack up (Postgres/Redis/MinIO — `docker compose
# up -d` from this directory) since the suite runs against live infra,
# not mocks, per this project's "verify live, don't assume" discipline.

set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

PYTHON="${PYTHON:-.venv/Scripts/python.exe}"
if [ ! -x "$PYTHON" ]; then
    PYTHON=".venv/bin/python"
fi

echo "==> Applying migrations (alembic upgrade head)"
"$PYTHON" -m alembic upgrade head

echo "==> Running full test suite (pytest)"
"$PYTHON" -m pytest

echo "==> All gates passed"
