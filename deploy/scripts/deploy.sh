#!/bin/sh
# Deploy / pembaruan: build image, periksa konfigurasi produksi, backup sebelum migrasi (bila sudah berjalan),
# migrasi database, lalu jalankan semua layanan. Jalankan dari mana saja: ./deploy/scripts/deploy.sh
set -eu
cd "$(dirname "$0")/.."

[ -f .env ] || { echo "deploy/.env belum ada: jalankan ./scripts/init.sh dulu" >&2; exit 1; }
if grep -qE '__GENERATED__|^(DOMAIN|ACME_EMAIL)=.*example\.' .env; then
  echo "deploy/.env masih berisi nilai contoh (DOMAIN/ACME_EMAIL). Lengkapi dulu." >&2
  exit 1
fi

dc() { docker compose -f docker-compose.prod.yml --env-file .env "$@"; }

echo "== build"
dc build

echo "== periksa konfigurasi produksi"
dc run --rm --no-deps api python -m app.cli check-config

echo "== layanan data"
dc up -d db redis s3
if dc ps --status running --services | grep -q '^api$'; then
  echo "== backup sebelum migrasi"
  dc run --rm backup backup.sh
fi

echo "== migrasi database"
dc run --rm api alembic upgrade head
dc run --rm api python -m app.cli security-migrate  # enkripsi data lama & catat ke buku besar (idempoten)

echo "== jalankan"
dc up -d --remove-orphans
dc ps

cat <<EOF

Selesai. Bila ini instalasi pertama:
  docker compose -f docker-compose.prod.yml --env-file .env run --rm api python -m app.cli seed-org
  docker compose -f docker-compose.prod.yml --env-file .env run --rm api python -m app.cli seed-fmipa
  docker compose -f docker-compose.prod.yml --env-file .env run --rm api python -m app.cli seed-assets
  docker compose -f docker-compose.prod.yml --env-file .env run --rm -it api python -m app.cli create-superadmin --email <email> --name "<nama>"
EOF
