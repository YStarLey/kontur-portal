#!/bin/sh
# Точка входа контейнера учебного портала «Контур».
set -e

DB=/app/runtime/portal.sqlite3

# Первый запуск без готовой базы: server.py спрашивает пароль интерактивно,
# а в контейнере это невозможно. Если задана переменная PORTAL_INIT_PASSWORD,
# создаём базу с тремя учебными входами (client-a, client-b, operator).
if [ ! -f "$DB" ]; then
    if [ -z "$PORTAL_INIT_PASSWORD" ]; then
        echo "База ещё не создана. Задайте PORTAL_INIT_PASSWORD (учебный пароль от 10 символов) при первом запуске." >&2
        exit 1
    fi
    python - <<'PY'
import os
import sys

from server import initialize

try:
    initialize("/app/runtime/portal.sqlite3", os.environ["PORTAL_INIT_PASSWORD"])
except ValueError as error:
    sys.exit(f"PORTAL_INIT_PASSWORD: {error}")
PY
fi

# server.py слушает только 127.0.0.1, поэтому socat принимает внешние
# соединения на 0.0.0.0:8777 и перенаправляет их на 127.0.0.1:8776.
socat TCP-LISTEN:8777,bind=0.0.0.0,fork,reuseaddr TCP:127.0.0.1:8776 &

exec python server.py --port 8776
