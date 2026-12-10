#!/usr/bin/env bash
# Daily PostgreSQL (PostGIS + TimescaleDB) backup to attached Oracle Block Volume (/mnt/swiluva-backups)
set -euo pipefail
BACKUP_DIR="/mnt/swiluva-backups/pg"
mkdir -p "${BACKUP_DIR}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
cd /opt/swiluva
docker compose exec -T db pg_dump -U "${POSTGRES_USER:-swiluva}" "${POSTGRES_DB:-swiluva}" | gzip > "${BACKUP_DIR}/swiluva_${STAMP}.sql.gz"
# Retain 14 days of daily backups
find "${BACKUP_DIR}" -name "swiluva_*.sql.gz" -mtime +14 -delete
echo "Backup saved: ${BACKUP_DIR}/swiluva_${STAMP}.sql.gz"
