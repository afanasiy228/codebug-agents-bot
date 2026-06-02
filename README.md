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
2. Бот проверяет `TELEGRAM_ALLOWED_CHAT_ID`.
3. Router выбирает агента или цепочку агентов.
4. Memory загружает релевантные markdown-файлы из `codebug-memory`.
5. History добавляет последние сообщения в контекст.
6. Codex runner запускает Codex CLI с собранным промптом.
7. Бот отправляет ответ в Telegram.

## Переменные окружения

См. `.env.example`.

Ключевые параметры:

- `TELEGRAM_BOT_TOKEN` - токен будущего Telegram-бота.
- `TELEGRAM_ALLOWED_CHAT_ID` - разрешенный чат для управления ботом.
- `MEMORY_REPO_URL` - URL репозитория памяти.
- `MEMORY_LOCAL_PATH` - локальный путь для памяти.
- `CODEX_COMMAND` - команда запуска Codex CLI.
- `CODEX_TIMEOUT_SECONDS` - таймаут будущего запуска Codex.
- `MAX_CHAIN_DEPTH` - максимальная глубина делегирования между агентами.
- `HISTORY_LIMIT` - лимит сообщений истории.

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
