#!/bin/sh
# Pulihkan backup:  docker compose run --rm backup restore.sh <folder-timestamp> [--yes]
#
# MENIMPA database dan isi bucket dengan isi backup. Hentikan api, worker, dan web terlebih dahulu:
#   docker compose stop web api worker
# Database dipulihkan dengan pg_restore --clean (objek yang ada dihapus lalu dibuat ulang); bucket disamakan
# dengan salinan di backup (objek yang tidak ada di backup dihapus).
set -eu

name="${1:-}"
src="/backups/$name"
if [ -z "$name" ] || [ ! -f "$src/db.dump" ] || [ ! -f "$src/MANIFEST" ]; then
  echo "Pemakaian: restore.sh <folder> [--yes]" >&2
  echo "Backup tersedia:" >&2
  ls -1 /backups | grep '^20' >&2 || echo "  (belum ada)" >&2
  exit 2
fi

expected="$(grep '^db_dump_sha256=' "$src/MANIFEST" | cut -d= -f2)"
actual="$(sha256sum "$src/db.dump" | cut -d' ' -f1)"
if [ "$expected" != "$actual" ]; then
  echo "db.dump rusak: sha256 tidak cocok dengan MANIFEST" >&2
  exit 1
fi

if [ "${2:-}" != "--yes" ]; then
  echo "Akan MENIMPA database '$PGDATABASE' dan bucket '$S3_BUCKET' dengan backup $name."
  printf "Ketik 'pulihkan' untuk melanjutkan: "
  read -r answer
  [ "$answer" = "pulihkan" ] || { echo "Dibatalkan."; exit 1; }
fi

export RCLONE_CONFIG_DST_TYPE=s3
export RCLONE_CONFIG_DST_PROVIDER=SeaweedFS
export RCLONE_CONFIG_DST_ENDPOINT="$S3_ENDPOINT_URL"
export RCLONE_CONFIG_DST_ACCESS_KEY_ID="$S3_ACCESS_KEY"
export RCLONE_CONFIG_DST_SECRET_ACCESS_KEY="$S3_SECRET_KEY"
export RCLONE_CONFIG_DST_FORCE_PATH_STYLE=true

echo "[restore] database $PGDATABASE"
pg_restore --clean --if-exists --no-owner --no-privileges --single-transaction --exit-on-error \
  --dbname="$PGDATABASE" "$src/db.dump"

echo "[restore] bucket $S3_BUCKET"
rclone mkdir "dst:$S3_BUCKET"
rclone sync "$src/storage" "dst:$S3_BUCKET" --transfers 4 --checkers 8

echo "[restore] selesai dari $name. Jalankan kembali: docker compose up -d"
