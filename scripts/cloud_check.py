#!/usr/bin/env python3
"""Проверка доступа к API облачных серверов REG.RU (Рег.облако).

Только стандартная библиотека Python. Токен берётся из окружения (CLOUD_TOKEN)
или из файла .env в корне проекта. Токен никогда не печатается.

Использование:
    python scripts/cloud_check.py servers            # список ваших серверов
    python scripts/cloud_check.py tariffs            # тарифы (публично, без токена)
    python scripts/cloud_check.py action <id> <действие>   # start/stop/reboot/...

Подробности: docs/CLOUD_API.md
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API_URL = "https://api.cloudvps.reg.ru/v1"
TIMEOUT = 20

ACTIONS = ("start", "stop", "reboot", "rebuild", "restore", "clone", "snapshot",
           "resize", "password_reset", "generate_vnc_link", "enable_backups",
           "disable_backups")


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


def request(path, token=None, method="GET", body=None):
    url = f"{API_URL}/{path.lstrip('/')}"
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode("utf-8") if body is not None else None
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        raw = error.read().decode("utf-8", "replace")
        try:
            return json.loads(raw)
        except ValueError:
            sys.exit(f"API вернул HTTP {error.code} без JSON: {raw[:300]}")
    except urllib.error.URLError as error:
        sys.exit(f"Сеть недоступна: {error.reason}")


def show_servers(payload):
    servers = payload.get("reglets") or payload.get("servers") or payload
    if isinstance(servers, dict) and "code" in servers:
        hint = ""
        if servers.get("code") == 401:
            hint = ("\nПодсказка: возьмите токен в панели услуги «Облачные серверы» "
                    "(вкладка «Настройки»), а не из «Настроек окружения». "
                    "Токен обычно состоит из 32 символов.")
        sys.exit(f"ОШИБКА {servers.get('code')}: {servers.get('message', servers)}{hint}")
    if not servers:
        print("Серверов нет (список пуст).")
        return
    for item in servers:
        print(f"id={item.get('id')}  имя={item.get('name') or item.get('hostname') or '—'}  "
              f"статус={item.get('status') or item.get('state') or '—'}  "
              f"IP={item.get('ip') or item.get('ip_address') or '—'}")


def main():
    load_dotenv()
    args = sys.argv[1:]
    command = args[0] if args else "servers"

    if command == "tariffs":
        data = request("sizes")
        sizes = data.get("sizes", [])
        print(f"Тарифов: {len(sizes)}")
        for item in sizes[:10]:
            print(f"  {item.get('name')}: {item.get('vcpus')} vCPU, {item.get('memory')} МБ, "
                  f"{item.get('disk')} ГБ, {item.get('price_month')} ₽/мес")
        return

    token = os.environ.get("CLOUD_TOKEN", "")
    if not token:
        sys.exit("Задайте CLOUD_TOKEN в окружении или в файле .env (см. .env.example).")
    # Диагностика ключа без показа самого ключа: длина и префикс помогают
    # понять, тот ли это ключ (токен услуги «Облачные серверы» обычно 32 символа).
    print(f"Ключ: {len(token)} симв., начинается с «{token[:3]}…»")

    if command == "servers":
        show_servers(request("reglets", token))
        return

    if command == "action":
        if len(args) < 3:
            sys.exit("Укажите: action <id сервера> <действие> (start/stop/reboot/...)")
        server_id, action = args[1], args[2]
        if action not in ACTIONS:
            sys.exit(f"Неизвестное действие '{action}'. Доступно: {', '.join(ACTIONS)}")
        data = request(f"reglets/{server_id}/actions", token, method="POST",
                       body={"type": action})
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return

    sys.exit(f"Неизвестная команда '{command}'. Доступно: servers, tariffs, action <id> <действие>")


if __name__ == "__main__":
    main()
