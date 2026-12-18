# AntiSpend — дневник личных трат студентов

**AntiSpend** — веб-приложение для учёта расходов, построения отчётов, постановки финансовых целей и контроля категорийных бюджетов. Проект ориентирован на студентов и включает импорт банковских выписок, персональные напоминания и экспериментальную AI-категоризацию транзакций.

---

## Содержание

- [Возможности](#возможности)
- [Технологический стек](#технологический-стек)
- [Структура репозитория](#структура-репозитория)
- [Требования](#требования)
- [Быстрый старт](#быстрый-старт)
- [Переменные окружения](#переменные-окружения)
- [API](#api)
- [Импорт выписок](#импорт-выписок)
- [Напоминания и уведомления](#напоминания-и-уведомления)
- [AI-категоризация](#ai-категоризация)
- [Тестирование](#тестирование)
- [Развёртывание в prod](#развёртывание-в-prod)
- [Резервное копирование](#резервное-копирование)
- [Troubleshooting](#troubleshooting)
- [Вклад в проект](#вклад-в-проект)
- [Лицензия](#лицензия)

---

## Возможности

- **Журнал расходов** — ручной ввод и импорт операций
- **Отчёты и аналитика** — сводки по категориям, мерчантам и динамике
- **Цели и бюджеты** — лимиты по категориям на месяц
- **Импорт выписок** — PDF и табличные файлы (MinIO + ClamAV + воркеры)
- **Напоминания** — email (SMTP) и push-уведомления (VAPID)
- **AI-категоризация** — опциональная интеграция с Ollama для неизвестных мерчантов
- **Админ-панель** — метрики, воронки, управление пользователями

---

## Технологический стек

| Слой | Технологии |
|------|------------|
| Backend | Python, FastAPI, SQLAlchemy, Alembic, Pydantic |
| Frontend | Next.js (React), TypeScript |
| База данных | PostgreSQL |
| Кэш / очереди | Redis |
| Хранилище файлов | MinIO (S3-совместимое) |
| Антивирус | ClamAV |
| AI (опционально) | Ollama (`qwen2.5-coder:3b`) |
| Тестирование | pytest, Playwright |
| Инфраструктура | Docker Compose |

---

## Структура репозитория

```
.
├── backend/            # FastAPI-приложение, миграции Alembic, тесты
│   ├── app/            # исходный код: модели, роутеры, сервисы
│   ├── alembic/        # миграции схемы БД
│   ├── tests/          # unit- и integration-тесты (pytest)
│   └── Dockerfile
├── web/                # Next.js-фронтенд, e2e-тесты Playwright
│   ├── src/            # компоненты, страницы, API-клиент
│   ├── e2e/            # Playwright-сценарии
│   └── Dockerfile
├── scripts/            # скрипты резервного копирования и cron-напоминаний
├── infra/              # вспомогательная инфраструктура (MinIO и др.)
├── .env.example        # шаблон переменных окружения
├── CONTRIBUTING.md     # правила вклада в проект
├── docker-compose.yml  # оркестрация локального и prod-окружения
└── README.md
```

---

## Требования

- **Docker** с плагином **Compose** (v2)
- Для запуска фронтенд-тестов вне контейнера — **Node.js 20+**
- Свободные порты: `3000` (web), `8000` (api), `5432` (db), `6379` (redis), `9000`/`9001` (MinIO)

---

## Быстрый старт

```bash
# 1. Подготовить окружение
cp .env.example .env

# 2. Поднять сервисы (db, redis, api, web)
docker compose up -d --build --wait db redis api web

# 3. Применить миграции и заполнить БД
docker compose exec -T api alembic upgrade head
docker compose exec -T api python -m scripts.seed
```

### Куда идти после запуска

| Сервис | URL |
|--------|-----|
| Веб-приложение | http://localhost:3000 |
| API | http://localhost:8000 |
| Swagger UI | http://localhost:8000/docs |
| ReDoc | http://localhost:8000/redoc |

### Авторизация в dev-режиме

Кнопка входа принимает токен из ответа API. Для доступа к `/admin` укажи свой email в `ADMIN_EMAILS` **до** создания контейнера API:

```bash
ADMIN_EMAILS=you@example.com docker compose up -d --build api
```

### Остановка и очистка

```bash
# Остановить сервисы, сохранив данные
docker compose down

# Полная очистка, включая тома БД и MinIO
docker compose down -v
```

---

## Переменные окружения

Все параметры задаются в `.env` (шаблон — `.env.example`).

| Группа | Переменные | Назначение |
|--------|------------|------------|
| База данных | `DATABASE_URL`, `POSTGRES_*` | Подключение к PostgreSQL |
| Кэш | `REDIS_URL` | Подключение к Redis |
| API | `API_PORT`, `API_BASE_URL`, `NEXT_PUBLIC_API_BASE_URL` | Порты и адреса API |
| Админ | `ADMIN_EMAILS` | Список email с доступом к `/admin` |
| Хранилище | `MINIO_*` | Доступ к S3-совместимому хранилищу |
| Почта | `SMTP_*` | Отправка email-напоминаний |
| Push | `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY` | Web Push-уведомления |
| AI | `OLLAMA_*` | Опциональная категоризация через Ollama |

> **Никогда не коммить `.env`.** В репозитории хранится только `.env.example` без секретов.

---

## API

Базовый префикс: `/api`. Полная спецификация — в Swagger UI (`http://localhost:8000/docs`) и ReDoc (`http://localhost:8000/redoc`).

### Основные группы маршрутов

| Префикс | Назначение |
|---------|------------|
| `/api/auth` | Регистрация, вход, refresh-токены |
| `/api/transactions` | CRUD по операциям, фильтры по периоду и категории |
| `/api/categories` | Категории и мерчанты |
| `/api/budgets` | Лимиты по категориям на месяц |
| `/api/goals` | Финансовые цели и прогресс |
| `/api/reports` | Сводки: по категориям, мерчантам, динамика |
| `/api/imports` | Загрузка выписок, статус обработки, коммит |
| `/api/notifications` | Настройки напоминаний, push-подписки |
| `/api/admin` | Метрики, воронки, управление пользователями |

### Правила контрактов

- Все ответы — JSON, ошибки — `{"detail": "..."}`.
- Пагинация — `limit` / `offset`, максимум `limit=200`.
- Даты — ISO 8601 (`YYYY-MM-DD` для дат, `YYYY-MM-DDTHH:MM:SSZ` для моментов).
- Идемпотентность импорта — по `import_id`, повторный коммит возвращает `409`.
- Новый маршрут обязан быть описан в Swagger (docstring + `response_model`).

---

## Импорт выписок

Пайплайн: **upload → antivirus → parse → preview → commit**.

1. Файл (PDF или CSV/XLSX) загружается через `/api/imports`.
2. Кладётся в MinIO (bucket `imports`), проверяется ClamAV.
3. Воркер парсит файл, нормализует транзакции, сохраняет черновик.
4. Пользователь получает preview с распознанными операциями и может отредактировать категории.
5. `commit` фиксирует операции в БД; дубликаты отсекаются по хэшу (дата + сумма + мерчант).

Ограничения:

- Максимальный размер файла — задаётся `IMPORT_MAX_SIZE_MB` (по умолчанию 20).
- PDF-парсер поддерживает текстовые выписки; сканы без OCR не принимаются.
- Воркеры запускаются отдельным сервисом в `docker-compose.yml`.

---

## Напоминания и уведомления

- **Email** — через SMTP (`SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`). Шаблоны — в `backend/app/templates/email/`.
- **Push** — Web Push с VAPID-ключами (`VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`). Публичный ключ отдаётся фронтенду через `/api/notifications/vapid-key`.
- **Cron** — скрипты в `scripts/` запускаются по расписанию (crontab в prod, отдельный контейнер в compose).

Генерация VAPID-ключей:

```bash
docker compose run --rm api python -m scripts.generate_vapid
```

---

## AI-категоризация

Опциональная фича. Если задан `OLLAMA_BASE_URL` и модель доступна, неизвестные мерчанты категоризируются через Ollama (`qwen2.5-coder:3b` по умолчанию).

```bash
# Поднять Ollama и загрузить модель
docker compose up -d ollama
docker compose exec ollama ollama pull qwen2.5-coder:3b
```

Если Ollama недоступна — приложение работает в обычном режиме, неизвестные мерчанты попадают в категорию «Прочее».

---

## Тестирование

### Backend (pytest)

```bash
# Поднять тестовую БД
docker compose up -d --wait db-test

# Собрать образ API
docker compose build api

# Запустить все тесты
docker compose run --rm --no-deps -T api pytest
```

Покрытие для парсера импорта:

```bash
docker compose run --rm --no-deps -T -e COVERAGE_FILE=/tmp/antispend.coverage api pytest \
  --cov=app.services.import_parser --cov-report=term-missing \
  tests/test_import_parser.py tests/test_import_commit.py
```

### Frontend (Playwright)

```bash
cd web
npm ci
npm run build
npx playwright install --with-deps chromium
npm run e2e
```

Если используешь установленный Google Chrome:

```bash
PLAYWRIGHT_CHROME=1 npm run e2e
```

Если порт `8000` занят, задай `API_PORT` и обнови `API_BASE_URL` и `NEXT_PUBLIC_API_BASE_URL` в `.env`.

### Что должно быть зелёным перед PR

- `docker compose run --rm --no-deps -T api pytest` — без падений
- `cd web && npm run build` — без ошибок
- `cd web && npm run e2e` — все сценарии проходят

---

## Развёртывание в prod

### Чек-лист перед выкладкой

1. `.env` заполнен реальными секретами (не из `.env.example`).
2. `ADMIN_EMAILS` содержит только доверенные адреса.
3. SMTP и VAPID настроены, тестовое письмо и push доходят.
4. `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build`.
5. Миграции применены: `docker compose exec -T api alembic upgrade head`.
6. Проверены health-check'и: `/healthz` (api), `/` (web).

### Отличия prod-конфигурации

- TLS-терминация на reverse-proxy (nginx/traefik) перед `web` и `api`.
- `NEXT_PUBLIC_API_BASE_URL` указывает на публичный домен API.
- Внешний PostgreSQL и Redis (не контейнеры) — по желанию, через `DATABASE_URL` и `REDIS_URL`.
- MinIO — либо self-hosted, либо внешний S3-совместимый сервис.
- Логи api и web собираются в stdout и забираются сборщиком.

### Обновление

```bash
git pull
docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d --build
docker compose exec -T api alembic upgrade head
```

---

## Резервное копирование

Скрипт `scripts/backup.sh` делает дамп PostgreSQL и синхронизирует bucket `imports` из MinIO.

```bash
# Ручной запуск
docker compose exec -T api bash scripts/backup.sh

# Регулярный запуск — через cron на хосте
0 3 * * * cd /opt/antispend && docker compose exec -T api bash scripts/backup.sh
```

Восстановление:

```bash
# БД
docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" < backup/db.sql

# Файлы
mc mirror backup/imports/ myminio/imports/
```

Хранить бэкапы минимум 7 дней, раз в неделю — выгружать за пределы хоста.

---

## Troubleshooting

| Симптом | Причина | Решение |
|---------|---------|---------|
| Порт занят | Другой процесс слушает `3000`/`8000` | Переопредели `WEB_PORT`/`API_PORT` в `.env`, перезапусти `docker compose up -d` |
| Миграции не применились | Контейнер `api` упал на старте | `docker compose logs api`, проверь `DATABASE_URL` |
| Не логинится админ | `ADMIN_EMAILS` задан после старта `api` | Пересоздай контейнер: `docker compose up -d --build api` |
| MinIO не поднялся | Заняты `9000`/`9001` | Освободи порты или переопредели в `.env` |
| Playwright не находит браузер | Не установлены бинарники | `npx playwright install --with-deps chromium` |
| Импорт падает на ClamAV | ClamAV не успел загрузить базы | Подожди 1–2 минуты после старта, проверь `docker compose logs clamav` |
| Push не доходят | Неверные VAPID-ключи | Перегенерируй: `docker compose run --rm api python -m scripts.generate_vapid` |

---

## Вклад в проект

Перед созданием PR:

1. Создай ветку от `main`: `git checkout -b feat/<краткое-описание>`.
2. Для нового маршрута опиши контракт в Swagger (docstring + `response_model`).
3. Для изменений схемы приложи миграцию Alembic с рабочими `upgrade` и `downgrade`.
4. Запусти `pytest`, сборку фронтенда и Playwright (см. [Тестирование](#тестирование)).
5. В PR укажи команды проверки и результаты.

### Правила

- Используй синтетические данные в фикстурах — никаких реальных выписок и персональных данных.
- Учётные данные храни только в локальном `.env`, не в коде и не в тестах.
- Коммиты — в стиле Conventional Commits (`feat:`, `fix:`, `docs:`, `refactor:`).
- Один PR — одна логическая задача. Крупные изменения дроби.
- Не коммить `.env`, `backup/`, `node_modules/`, `__pycache__/`.
