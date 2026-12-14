#!/bin/sh
# Daily MySQL backup. Credentials come from /opt/jiazu/backup.env (chmod 600), not from git.
set -eu
: "${MYSQL_USER:?MYSQL_USER required}"
: "${MYSQL_PASSWORD:?MYSQL_PASSWORD required}"
: "${MYSQL_DATABASE:=jiazu}"
: "${BACKUP_DIR:=/opt/jiazu/backups}"
mkdir -p "$BACKUP_DIR"
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
OUT="$BACKUP_DIR/jiazu-$STAMP.sql.gz"
MYSQL_PWD="$MYSQL_PASSWORD" mysqldump --single-transaction --quick --routines --triggers --no-tablespaces \
  -u"$MYSQL_USER" -h127.0.0.1 "$MYSQL_DATABASE" | gzip -9 > "$OUT"
find "$BACKUP_DIR" -name 'jiazu-*.sql.gz' -type f -mtime +7 -delete
echo "backup ok: $OUT"
