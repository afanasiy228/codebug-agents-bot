# CodeBug Agents Bot

Каркас будущей системы Telegram AI-агентов для проекта CodeBug.

На этом этапе проект содержит архитектуру, документацию, точки расширения и минимальный FastAPI health-сервер для первого запуска на Render. Telegram-бот, Codex CLI, Obsidian/project memory и бизнес-логика агентов пока намеренно не реализованы.

## Назначение

Сейчас приложение поднимает минимальный HTTP-сервер с health endpoints. В будущем бот будет принимать сообщения в Telegram, выбирать подходящего AI-агента, подмешивать память проекта из отдельного репозитория `codebug-memory`, запускать Codex CLI и возвращать результат пользователю.

## Архитектура

- `src/main.py` - FastAPI app и health/status endpoints.
- `src/bot.py` - будущая инициализация Telegram-клиента и обработчиков.
- `src/config.py` - загрузка настроек из переменных окружения.
- `src/router.py` - маршрутизация сообщений к агентам.
- `src/agents.py` - реестр ролей агентов CodeBug.
- `src/memory.py` - граница работы с репозиторием памяти.
- `src/history.py` - хранение и ограничение истории диалогов.
- `src/chains.py` - будущая оркестрация цепочек агентов.
- `src/codex_runner.py` - граница запуска Codex CLI.
- `src/utils.py` - общие утилиты.
- `data/` - локальные данные рантайма, не предназначенные для хранения секретов.

## Будущий поток обработки

1. Telegram отправляет update в приложение.
2. Бот проверяет `TELEGRAM_ALLOWED_USER_IDS`.
3. Router выбирает агента или цепочку агентов.
4. Memory загружает релевантные markdown-файлы из `codebug-memory`.
5. History добавляет последние сообщения в контекст.
6. Codex runner запускает Codex CLI с собранным промптом.
7. Бот отправляет ответ в Telegram.

## Переменные окружения

См. `.env.example`.

Ключевые параметры для текущего запуска:

- `TELEGRAM_BOT_TOKEN` - токен будущего Telegram-бота.
- `TELEGRAM_ALLOWED_USER_IDS` - whitelist Telegram user id. Если не задан, бот работает в dev-режиме, отвечает всем пользователям и пишет warning в лог.
- `MEMORY_REPO_URL` - URL репозитория памяти.
- `MEMORY_LOCAL_PATH` - локальный путь для памяти.

## Локальный запуск

Установить зависимости:

```bash
pip install -r requirements.txt
```

Запустить сервер:

```bash
python3 -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

После запуска сервис будет доступен на `http://localhost:8000`.

Запустить минимального Telegram-бота:

```bash
TELEGRAM_BOT_TOKEN=YOUR_TOKEN python3 -m src.bot
```

Поддерживаемые команды:

- `/ping` - отвечает `pong`.
- `/status` - отвечает `Bot online`.
- `/help` - показывает список команд.
- `/myid` - показывает Telegram user id отправителя.
- `/chatid` - показывает id текущего чата.
- `/memory` - показывает состояние репозитория памяти.

Агентские сообщения обрабатываются только если текст начинается с имени агента:

- `Алиса, что делать дальше?`
- `Лиза оцени дизайн`
- `Олег придумай пост`
- `Феликс стоит ли делать рейтинг?`
- `Макс насколько сложно это реализовать?`

Если сообщение не начинается с имени агента, бот молчит.

## Whitelist Пользователей

Бот может работать в любых группах, но отвечает только пользователям из `TELEGRAM_ALLOWED_USER_IDS`.

Формат:

```text
TELEGRAM_ALLOWED_USER_IDS=123456789,987654321
```

Чтобы узнать свой user id, временно оставьте `TELEGRAM_ALLOWED_USER_IDS` пустым и отправьте боту:

```text
/myid
```

Ответ:

```text
User ID: 123456789
```

После этого добавьте один или несколько id через запятую. Команда `/chatid` показывает id текущего чата и полезна для диагностики групп, но доступ теперь ограничивается именно пользователями, а не чатами.

## Подключение codebug-memory

Бот читает markdown-память из отдельного git-репозитория. При обращении к `/memory` или к агенту он:

1. Берет `MEMORY_REPO_URL` из env.
2. Берет `MEMORY_LOCAL_PATH` из env, по умолчанию `./memory`.
3. Если папки памяти нет, клонирует репозиторий.
4. Если папка уже есть и это git-репозиторий, делает `git pull --ff-only`.
5. Читает нужные markdown-файлы для выбранного агента.

На Render нужно задать:

```text
TELEGRAM_BOT_TOKEN=
TELEGRAM_ALLOWED_USER_IDS=123456789,987654321
MEMORY_REPO_URL=
MEMORY_LOCAL_PATH=./memory
```

Проверить память в Telegram:

```text
/memory
```

Проверить агентскую маршрутизацию:

```text
Алиса, что делать дальше?
```

Пока LLM не подключена, агент возвращает тестовый ответ роли с количеством загруженных файлов и кратким контекстом из памяти.

## Деплой на Render

`render.yaml` описывает минимальный web service.

Build command:

```bash
pip install -r requirements.txt
```

Start command:

```bash
uvicorn src.main:app --host 0.0.0.0 --port $PORT
```

Render сам передает переменную `PORT`, поэтому в коде не нужно задавать порт вручную.

## Проверка /health

Локально:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/status
```

Ожидаемые ответы:

```json
{"status":"ok"}
```

```json
{"service":"codebug-agents-bot","status":"ok","version":"0.1.0"}
```

После деплоя на Render проверка будет выглядеть так:

```bash
curl https://YOUR_RENDER_SERVICE_URL/health
```

## Подключение pinger

Чтобы бесплатный Render-сервис не засыпал, можно подключить внешний pinger и дергать endpoint:

```text
https://YOUR_RENDER_SERVICE_URL/health
```

Рекомендуемый интервал: 5-10 минут. Для pinger не нужны Telegram-токены, Codex CLI или доступ к репозиторию памяти.

## Следующие этапы

- Подключить Telegram runtime.
- Реализовать синхронизацию `codebug-memory`.
- Описать промпты и правила каждого агента.
- Добавить запуск Codex CLI через `codex_runner.py`.
- Расширить Render-конфигурацию после появления полноценного runtime.
