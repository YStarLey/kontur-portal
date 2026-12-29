#!/usr/bin/env python3
"""Проверка доступа к REG.API (REG.RU). Только стандартная библиотека Python.

Использование:
    python scripts/regru_check.py                     # проверка связи (nop)
    python scripts/regru_check.py call <категория>/<функция> [--поле значение ...]

Данные доступа берутся из окружения (REGRU_USERNAME, REGRU_API_PASSWORD)
или из файла .env в корне проекта. Пароль никогда не печатается.
Подробности: docs/REG_RU_API.md
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API_URL = "https://api.reg.ru/api/regru2"
TIMEOUT = 20


def load_dotenv():
    """Читает .env из корня проекта; существующие переменные окружения не перезаписывает."""
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.is_file():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def call(function, data=None):
    username = os.environ.get("REGRU_USERNAME", "")
    password = os.environ.get("REGRU_API_PASSWORD", "")
    if not username or not password:
        sys.exit("Задайте REGRU_USERNAME и REGRU_API_PASSWORD в окружении или в файле .env "
                 "(см. .env.example и docs/REG_RU_API.md).")
    form = {"username": username, "password": password, "output_format": "json"}
    if data:
        form.update(data)
    request = urllib.request.Request(
        f"{API_URL}/{function}",
        data=urllib.parse.urlencode(form).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        try:
            return json.loads(body)
        except ValueError:
            sys.exit(f"REG.API вернул HTTP {error.code} без JSON: {body[:300]}")
    except urllib.error.URLError as error:
        sys.exit(f"Сеть недоступна или IP не в белом списке REG.RU: {error.reason}")


def report(payload):
    """Печатает результат; пароль в вывод не попадает."""
    if payload.get("result") == "success":
        answer = payload.get("answer", {})
        if isinstance(answer, dict) and "login" in answer:
            print(f"Доступ подтвержден: логин={answer['login']}, user_id={answer.get('user_id')}")
        else:
            print("Доступ подтвержден (result=success).")
        return 0
    detail = payload.get("error_message") or payload.get("error_text") or payload
    print(f"ОШИБКА: {payload.get('error_code', 'без кода')}: {detail}", file=sys.stderr)
    return 1


def main():
    load_dotenv()
    args = sys.argv[1:]
    if args and args[0] == "call":
        if len(args) < 2:
            sys.exit("Укажите функцию: call <категория>/<функция> [--поле значение ...]")
        function = args[1]
        data = {}
        rest = args[2:]
        for i in range(0, len(rest) - 1, 2):
            data[rest[i].lstrip("-")] = rest[i + 1]
        sys.exit(report(call(function, data)))
    sys.exit(report(call("nop")))


if __name__ == "__main__":
    main()
