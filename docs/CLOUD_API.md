# Подключение к API облачных серверов REG.RU (Рег.облако)

Инструкция для вашего случая: облачный сервер уже приобретён, API-ключ
(токен) создан в панели управления Рег.облака. Всё проверяется скриптом
`scripts/cloud_check.py` из корня проекта.

Документация разработчика: https://developers.cloudvps.reg.ru

## 1. Что это за API

API Рег.облака управляет вашими облачными серверами: список серверов,
включение/выключение, перезагрузка, переустановка, снимки, тарифы.
Базовый адрес: `https://api.cloudvps.reg.ru/v1`.

**Важно:** это API управления сервером, а не деплой приложений. Сам портал
«Контур» размещается на сервере через SSH + Docker (шаги в конце).

## 2. Где взять токен (ваш API-ключ)

1. Войдите в панель управления Рег.облака: https://cloud.reg.ru/panel/settings
2. Слева откройте **Настройки → Настройки окружения**.
3. Блок **«API и Terraform»** → поле **«Токен для API и Terraform»**:
   нажмите кнопку копирования рядом с полем (или иконку обновления, чтобы
   выпустить новый токен).

**Не путайте с другими ключами Рег.облака:**

| Ключ | Где создаётся | Для чего |
|---|---|---|
| Токен для API и Terraform | Настройки → Настройки окружения | управление виртуальными серверами (`api.cloudvps.reg.ru`) — **нужен нам** |
| API-ключ ИИ-платформы (`sk-...`) | ИИ-платформа → ИИ-модели → API-ключи | вызов LLM-моделей (`ai.reg.cloud/v1`) |

Ключ ИИ-платформы к серверам не подойдёт: API ответит 401.

Токен открывает доступ ко всем операциям на услуге. Держите его в секрете;
при компрометации смените его там же (иконка обновления).

## 3. Формат запросов

- Авторизация: HTTP-заголовок `Authorization: Bearer <ваш токен>`.
- Без токена или с неверным API отвечает `401` с текстом
  «Токен авторизации отсутствует либо невалиден» — это нормальная проверка.
- Публичные эндпоинты (без токена): тарифы `/v1/sizes`, образы `/v1/images`.

Пример на curl (токен из окружения, не печатайте его):

```bash
curl -s -H "Authorization: Bearer $CLOUD_TOKEN" https://api.cloudvps.reg.ru/v1/reglets
```

## 4. Проверка токена скриптом проекта

1. Скопируйте шаблон и заполните:

```bash
cp .env.example .env
# в .env укажите CLOUD_TOKEN=<ваш токен>
```

Файл `.env` уже в `.gitignore` — в репозиторий не попадёт. Никогда не
вставляйте токен в чаты, скрипты и логи.

2. Проверьте доступ (список ваших серверов):

```bash
python scripts/cloud_check.py servers
```

Успех: список серверов с id, именем, статусом и IP. Если API вернул 401 —
токен неверный или просрочен; сверьте его в панели «Настройки».

3. Полезные команды:

```bash
python scripts/cloud_check.py tariffs          # тарифы (публично, без токена)
python scripts/cloud_check.py action <id> start    # включить сервер
python scripts/cloud_check.py action <id> stop     # выключить сервер
python scripts/cloud_check.py action <id> reboot   # перезагрузить сервер
```

Доступные действия: `start`, `stop`, `reboot`, `rebuild`, `restore`,
`clone`, `snapshot`, `resize`, `password_reset`, `generate_vnc_link`,
`enable_backups`, `disable_backups`.

## 5. Основные эндпоинты

| Эндпоинт | Метод | Назначение |
|---|---|---|
| `/v1/reglets` | GET | список ваших серверов |
| `/v1/reglets/{id}` | GET | один сервер |
| `/v1/reglets/{id}/actions` | POST | действие: `{"type":"start"}` и т.п. |
| `/v1/sizes` | GET | тарифы (публично) |
| `/v1/images` | GET | образы (публично) |
| `/v1/snapshots` | GET | снимки |
| `/v1/account/keys` | GET/POST | SSH-ключи |

Подробные форматы запросов и ответов — в Swagger:
https://developers.cloudvps.reg.ru (ссылки «API v1» и «API v2» в начале страницы).

## 6. Если что-то не работает

- `401` — токен неверный/просрочен: сверьте в панели «Настройки» услуги.
- `403`/отказ — проверьте, что токен скопирован целиком, без пробелов.
- Задачи (включение, перезагрузка) выполняются асинхронно: статус задачи
  возвращается в ответе, статус можно посмотреть в очереди заданий
  (https://developers.cloudvps.reg.ru/getting-started/taskqueue.html).
- Официальная поддержка: чат в панели управления или support@reg.ru.

## 7. Размещение портала «Контур» на сервере

1. Активируйте сервер в панели (кнопка включения/«Пуск»), запомните его IP.
2. Подключитесь по SSH (логин и пароль/ключ — в панели услуги):
   `ssh root@<IP сервера>`.
3. Установите Docker и Docker Compose (для Ubuntu/Debian):

```bash
apt-get update && apt-get install -y ca-certificates curl gnupg
install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
> /etc/apt/sources.list.d/docker.list
apt-get update && apt-get install -y docker-ce docker-ce-cli containerd.io \
  docker-buildx-plugin docker-compose-plugin
```

4. Склонируйте проект и запустите:

```bash
git clone https://github.com/YStarLey/kontur-portal.git
cd kontur-portal
PORTAL_PORT=80 PORTAL_INIT_PASSWORD=ваш-учебный-пароль docker compose up -d --build
```

5. Откройте `http://<IP сервера>/` — портал доступен по HTTP на 80 порту.
   Для HTTPS и домена добавьте reverse-proxy (например, Caddy или Nginx)
   и выпустите сертификат Let's Encrypt.
6. Данные портала лежат в папке `runtime/` на сервере — делайте бэкапы.
