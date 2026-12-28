#!/bin/sh
# Точка входа контейнера учебного портала «Контур».
set -e

DB=/app/runtime/portal.sqlite3
# Внешний порт хоста. server.py должен слушать тот же номер, что видит браузер:
# он сверяет заголовок Host с портом запуска.
PORT="${PORTAL_PORT:-8776}"
# Внутренний порт socat: он принимает соединения извне контейнера.
SOCAT_PORT=8777

if [ "$PORT" = "$SOCAT_PORT" ]; then
    echo "PORTAL_PORT=$PORT конфликтует со служебным портом socat. Выберите другой порт." >&2
    exit 1
fi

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
# соединения на 0.0.0.0:$SOCAT_PORT и перенаправляет их на 127.0.0.1:$PORT.
socat TCP-LISTEN:$SOCAT_PORT,bind=0.0.0.0,fork,reuseaddr TCP:127.0.0.1:$PORT &

exec python server.py --port "$PORT"
