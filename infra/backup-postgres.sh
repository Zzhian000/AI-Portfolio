#!/bin/sh
set -eu

: "${POSTGRES_HOST:?}"
: "${POSTGRES_DB:?}"
: "${POSTGRES_USER:?}"
: "${PGPASSWORD:?}"

mkdir -p /backups
interval="${BACKUP_INTERVAL_SECONDS:-86400}"
retention_days="${BACKUP_RETENTION_DAYS:-14}"
backup_once="${BACKUP_ONCE:-false}"

while true; do
  timestamp="$(date +%Y%m%d-%H%M%S)"
  target="/backups/career-${timestamp}.dump"
  temp="${target}.tmp"

  if pg_dump \
    --host="$POSTGRES_HOST" \
    --username="$POSTGRES_USER" \
    --dbname="$POSTGRES_DB" \
    --format=custom \
    --file="$temp"; then
    mv "$temp" "$target"
    date +%s > /backups/.last_success_epoch.tmp
    mv /backups/.last_success_epoch.tmp /backups/.last_success_epoch
    find /backups -type f -name 'career-*.dump' -mtime "+${retention_days}" -delete
    echo "backup_completed file=$(basename "$target")"
  else
    rm -f "$temp"
    echo "backup_failed timestamp=${timestamp}" >&2
  fi

  if [ "$backup_once" = "true" ]; then
    exit 0
  fi
  sleep "$interval"
done
