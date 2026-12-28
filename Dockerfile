# Учебный портал «Контур»: Python 3.10+, только стандартная библиотека.
FROM python:3.12-slim

# socat нужен, потому что server.py слушает только 127.0.0.1 внутри контейнера:
# он принимает соединения на 0.0.0.0:8777 и перенаправляет их на loopback сервера.
RUN apt-get update \
    && apt-get install -y --no-install-recommends socat \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Без буферизации stdout сообщения server.py видны в docker compose logs.
ENV PYTHONUNBUFFERED=1

COPY server.py check_access.py docker-entrypoint.sh ./
COPY web/ ./web/

# 8777 — внешний порт контейнера (его пробрасывает Docker);
# 8776 — порт server.py внутри контейнера. Разные, чтобы не конфликтовать:
# server.py слушает только 127.0.0.1, поэтому socat принимает соединения
# на 0.0.0.0:8777 и переносит их на 127.0.0.1:8776.
# Порт в URL (8776) совпадает с портом server.py — проверка заголовка Host проходит.
EXPOSE 8777

ENTRYPOINT ["sh", "/app/docker-entrypoint.sh"]
