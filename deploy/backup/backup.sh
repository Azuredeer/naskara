#!/bin/sh
# Backup lengkap ke /backups/<UTC timestamp>/:
#   db.dump        pg_dump format custom (dipulihkan dengan pg_restore)
#   storage/       salinan seluruh objek bucket (PDF, gambar, aset institusi, PDF pedoman)
#   MANIFEST       ukuran, jumlah objek, sha256 db.dump
# Backup yang lebih tua dari BACKUP_RETENTION_DAYS dihapus. Bila BACKUP_REMOTE diisi (remote rclone),
# folder backup juga disalin ke sana (salinan di luar VPS).
set -eu

ts="$(date -u +%Y%m%dT%H%M%SZ)"
root="/backups"
work="$root/.in-progress-$ts"
dest="$root/$ts"
retention="${BACKUP_RETENTION_DAYS:-14}"

export RCLONE_CONFIG_SRC_TYPE=s3
export RCLONE_CONFIG_SRC_PROVIDER=SeaweedFS
export RCLONE_CONFIG_SRC_ENDPOINT="$S3_ENDPOINT_URL"
export RCLONE_CONFIG_SRC_ACCESS_KEY_ID="$S3_ACCESS_KEY"
export RCLONE_CONFIG_SRC_SECRET_ACCESS_KEY="$S3_SECRET_KEY"
export RCLONE_CONFIG_SRC_FORCE_PATH_STYLE=true

log() { echo "[backup $ts] $*"; }
trap 'rm -rf "$work"; log "GAGAL"' EXIT

mkdir -p "$work/storage"
log "pg_dump $PGDATABASE"
pg_dump --format=custom --no-owner --no-privileges --file="$work/db.dump"

log "salin bucket $S3_BUCKET"
rclone copy "src:$S3_BUCKET" "$work/storage" --fast-list --transfers 4 --checkers 8

objects="$(find "$work/storage" -type f | wc -l | tr -d ' ')"
{
  echo "created_utc=$ts"
  echo "database=$PGDATABASE"
  echo "db_dump_sha256=$(sha256sum "$work/db.dump" | cut -d' ' -f1)"
  echo "db_dump_bytes=$(wc -c < "$work/db.dump" | tr -d ' ')"
  echo "storage_bucket=$S3_BUCKET"
  echo "storage_objects=$objects"
  echo "storage_kib=$(du -sk "$work/storage" | cut -f1)"
} > "$work/MANIFEST"

mv "$work" "$dest"   # atomik: folder bernama timestamp selalu lengkap
trap - EXIT
log "selesai: $dest ($objects objek)"

if [ -n "${BACKUP_REMOTE:-}" ]; then
  log "salin ke remote $BACKUP_REMOTE"
  rclone copy "$dest" "$BACKUP_REMOTE/$ts" --transfers 4 || log "PERINGATAN: salinan remote gagal"
fi

# Retensi: hapus folder backup lengkap yang lebih tua dari N hari (sisa .in-progress juga dibersihkan).
find "$root" -mindepth 1 -maxdepth 1 -type d -name '20*' -mtime "+$((retention - 1))" -print -exec rm -rf {} +
find "$root" -mindepth 1 -maxdepth 1 -type d -name '.in-progress-*' -mmin +720 -exec rm -rf {} +
