#!/bin/sh
# Persiapan sekali di server: membuat deploy/.env dari .env.example dengan kredensial acak, serta
# secrets/s3.json (kredensial SeaweedFS) dan secrets/rclone.conf. Aman dijalankan ulang: nilai yang sudah
# ada tidak diubah.
set -eu
cd "$(dirname "$0")/.."

umask 077
mkdir -p secrets backups

rand() { head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n'; }

if [ ! -f .env ]; then
  cp .env.example .env
  echo "dibuat: .env"
fi
# Ganti setiap __GENERATED__ dengan nilai acak tersendiri.
while grep -q '__GENERATED__' .env; do
  sed -i "0,/__GENERATED__/s//$(rand)/" .env
done

# shellcheck disable=SC1091
. ./.env

cat > secrets/s3.json <<EOF
{
  "identities": [
    {
      "name": "app",
      "credentials": [{ "accessKey": "${S3_ACCESS_KEY}", "secretKey": "${S3_SECRET_KEY}" }],
      "actions": ["Admin", "Read", "Write", "List", "Tagging"]
    }
  ]
}
EOF
[ -f secrets/rclone.conf ] || : > secrets/rclone.conf
chmod 600 .env secrets/s3.json secrets/rclone.conf

echo "Selesai. Periksa dan lengkapi deploy/.env (DOMAIN, ACME_EMAIL, SMTP_*), lalu jalankan ./scripts/deploy.sh"
