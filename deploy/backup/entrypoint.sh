#!/bin/sh
# Penjadwal backup: crond (busybox) menjalankan backup.sh sesuai BACKUP_SCHEDULE (zona UTC).
# Perintah lain diteruskan apa adanya, mis.:  docker compose run --rm backup backup.sh
set -eu

if [ "$#" -gt 0 ]; then
  exec "$@"
fi

schedule="${BACKUP_SCHEDULE:-30 19 * * *}"
# crond tidak mewarisi environment container: simpan variabel yang dibutuhkan backup.sh.
: > /etc/backup.env
for name in $(env | cut -d= -f1 | grep -E '^(PG|S3_|BACKUP_|RCLONE_)'); do
  eval "value=\${$name}"
  # kutip tunggal; kutip tunggal di dalam nilai di-escape sebagai '\''
  printf "export %s='%s'\n" "$name" "$(printf '%s' "$value" | sed "s/'/'\\\\''/g")" >> /etc/backup.env
done
chmod 600 /etc/backup.env
echo "$schedule . /etc/backup.env && /usr/local/bin/backup.sh >> /proc/1/fd/1 2>&1" > /etc/crontabs/root
echo "backup terjadwal: '$schedule' (UTC), simpan ${BACKUP_RETENTION_DAYS:-14} hari"
exec crond -f -l 8
