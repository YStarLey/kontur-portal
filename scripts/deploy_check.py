"""Сквозная проверка развёрнутого портала: вход, заявки, статусы, сообщения."""
import json
import urllib.error
import urllib.request

BASE = "http://194.226.142.67"
PASSWORD = "1234567890"
ORIGIN = BASE


def call(method, path, body=None, cookie=None):
    """Отправляет запрос; возвращает (код, расшифровка, cookie)."""
    url = BASE + path
    data = json.dumps(body, ensure_ascii=False).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    req.add_header("Origin", ORIGIN)
    if cookie:
        req.add_header("Cookie", cookie)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, raw, resp.headers.get("Set-Cookie")
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode("utf-8"), None


def show(label, code, raw):
    print(f"{label}: HTTP {code} {raw[:110]}")
    return code


# --- вход клиента ---
code, raw, cookie = call("POST", "/api/login", {"login": "client-a", "password": PASSWORD})
show("вход client-a", code, raw)
client_cookie = (cookie or "").split(";")[0]

code, raw, _ = call("GET", "/api/me", cookie=client_cookie)
show("/api/me", code, raw)

# --- создание заявки ---
code, raw, _ = call(
    "POST",
    "/api/requests",
    {"title": "Проверка развёртывания", "body": "Сквозной тест на облачном сервере"},
    cookie=client_cookie,
)
show("создание заявки", code, raw)
request_id = json.loads(raw).get("request", {}).get("id") or json.loads(raw).get("id")
print(f"ID заявки: {request_id}")

# --- вход оператора ---
code, raw, cookie = call("POST", "/api/login", {"login": "operator", "password": PASSWORD})
show("вход operator", code, raw)
op_cookie = (cookie or "").split(";")[0]

# --- смена статуса ---
code, raw, _ = call("POST", f"/api/requests/{request_id}/status", {"status": "in_progress"}, cookie=op_cookie)
show("new -> in_progress", code, raw)

# --- сообщение ---
code, raw, _ = call("POST", f"/api/requests/{request_id}/messages", {"text": "Взято в работу"}, cookie=op_cookie)
show("сообщение оператора", code, raw)

# --- завершение ---
code, raw, _ = call("POST", f"/api/requests/{request_id}/status", {"status": "done"}, cookie=op_cookie)
show("in_progress -> done", code, raw)

# --- сообщение после done должно отклоняться ---
code, raw, _ = call("POST", f"/api/requests/{request_id}/messages", {"text": "Проверка после done"}, cookie=op_cookie)
show("сообщение после done (ожидаем 409)", code, raw)

# --- выход ---
code, raw, _ = call("POST", "/api/logout", {}, cookie=op_cookie)
show("выход operator", code, raw)

code, raw, _ = call("GET", "/api/me", cookie=op_cookie)
show("/api/me после выхода (ожидаем 401)", code, raw)
