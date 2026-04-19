#!/bin/sh
set -eu

# Always migrate to head before starting the server. Safe to re-run.
alembic upgrade head

exec "$@"
