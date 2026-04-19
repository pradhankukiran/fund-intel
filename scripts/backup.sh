#!/bin/sh
# Dump the Postgres database via docker compose and rotate daily snapshots.
#
# Usage (from host cron):
#   0 2 * * * cd /opt/fund-intel && ./scripts/backup.sh
#
# Keeps the last 14 dumps under ./backups/.

set -eu

ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
BACKUP_DIR="${ROOT}/backups"
RETAIN_DAYS=14

mkdir -p "${BACKUP_DIR}"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
DEST="${BACKUP_DIR}/fund_intel_${TS}.sql.gz"

cd "${ROOT}"
docker compose -f docker-compose.prod.yml exec -T db \
    pg_dump -U fund_intel fund_intel \
    | gzip -9 > "${DEST}"

echo "wrote ${DEST}"

# Rotate: drop dumps older than RETAIN_DAYS days
find "${BACKUP_DIR}" -maxdepth 1 -name 'fund_intel_*.sql.gz' -type f -mtime "+${RETAIN_DAYS}" -delete
