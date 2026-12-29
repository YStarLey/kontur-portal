# Учебный портал «Контур»: Python 3.10+, только стандартная библиотека.
FROM python:3.12-slim

# nginx принимает внешние соединения и проксирует их на loopback-адрес server.py,
# подставляя заголовки Host и Origin, которые ожидает server.py.
RUN apt-get update \
    && apt-get install -y --no-install-recommends nginx \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Без буферизации stdout сообщения server.py видны в docker compose logs.
ENV PYTHONUNBUFFERED=1

COPY server.py check_access.py docker-entrypoint.sh ./
COPY web/ ./web/
COPY docker/nginx.conf /etc/nginx/nginx.conf

# 80 — порт, который видит браузер (его пробрасывает Docker).
# 8080 — порт server.py внутри контейнера (только 127.0.0.1).
EXPOSE 80

ENTRYPOINT ["sh", "/app/docker-entrypoint.sh"]
