#!/usr/bin/env bash
# Container başlangıcı: DB migration'larını uygula, sonra ana komutu çalıştır.
set -euo pipefail

echo "[entrypoint] Alembic migration'ları uygulanıyor (alembic upgrade head)..."
# Postgres henüz hazır değilse birkaç kez dene (compose healthcheck olsa da güvence).
attempts=0
until alembic upgrade head; do
  attempts=$((attempts + 1))
  if [ "$attempts" -ge 10 ]; then
    echo "[entrypoint] Migration 10 denemede başarısız oldu, çıkılıyor." >&2
    exit 1
  fi
  echo "[entrypoint] DB hazır değil, 3 sn sonra tekrar denenecek ($attempts/10)..."
  sleep 3
done

echo "[entrypoint] Migration tamam. Uygulama başlatılıyor: $*"
exec "$@"
