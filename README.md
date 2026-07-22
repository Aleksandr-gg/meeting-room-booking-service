# Meeting Room Booking API

Веб-сервис для автоматизации бронирования переговорных комнат в коворкинге.

Сотрудники могут просматривать доступность комнат на выбранную дату, создавать бронирования и отменять собственные брони. Администраторы дополнительно могут управлять комнатами и временными слотами, просматривать всех пользователей и отменять любые бронирования.

## Возможности

### Сотрудник

- регистрация и авторизация;
- получение JWT access-токена;
- просмотр активных переговорных комнат;
- просмотр временных слотов комнат;
- просмотр доступности всех комнат на выбранную дату;
- создание бронирования;
- просмотр собственных бронирований;
- отмена только собственных бронирований.

### Администратор

Администратор обладает всеми возможностями сотрудника, а также может:

- просматривать список пользователей;
- просматривать все бронирования;
- отменять любые бронирования;
- создавать и изменять переговорные комнаты;
- деактивировать переговорные комнаты;
- создавать и изменять временные слоты;
- деактивировать временные слоты.

## Технологии

- Python 3.11+
- FastAPI
- SQLAlchemy 2
- Alembic
- Pydantic 2
- JWT
- Argon2
- Poetry
- pytest
- HTTPX
- SQLite для локальной разработки и тестов
- PostgreSQL для запуска через Docker Compose
- Docker
- Docker Compose

## Архитектура проекта

```text
meeting_room_service/
├── app/
│   ├── api/
│   │   ├── dependencies.py
│   │   ├── router.py
│   │   └── v1/
│   │       ├── auth.py
│   │       ├── availability.py
│   │       ├── bookings.py
│   │       ├── health.py
│   │       ├── rooms.py
│   │       ├── time_slots.py
│   │       └── users.py
│   ├── core/
│   │   ├── config.py
│   │   └── security.py
│   ├── db/
│   │   ├── base.py
│   │   └── session.py
│   ├── models/
│   │   ├── booking.py
│   │   ├── room.py
│   │   ├── time_slot.py
│   │   └── user.py
│   ├── schemas/
│   │   ├── availability.py
│   │   ├── booking.py
│   │   ├── room.py
│   │   ├── time_slot.py
│   │   ├── token.py
│   │   └── user.py
│   ├── scripts/
│   │   └── create_admin.py
│   ├── services/
│   │   ├── auth.py
│   │   ├── booking.py
│   │   ├── room.py
│   │   ├── time_slot.py
│   │   └── user.py
│   └── main.py
├── migrations/
├── tests/
├── .dockerignore
├── .env.example
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── poetry.lock
├── pyproject.toml
└── README.md
```

## Переменные окружения

Создайте локальный файл `.env` на основе примера:

```bash
cp .env.example .env
```

Сгенерируйте безопасный JWT-ключ:

```bash
JWT_SECRET_KEY=$(python -c "import secrets; print(secrets.token_hex(32))")
sed -i "s|^JWT_SECRET_KEY=.*|JWT_SECRET_KEY=$JWT_SECRET_KEY|" .env
```

Пример настроек:

```dotenv
APP_NAME=Meeting Room Booking API
APP_DESCRIPTION=Сервис бронирования переговорных комнат
APP_VERSION=0.1.0
DEBUG=false
API_V1_PREFIX=/api/v1

DATABASE_URL=sqlite+aiosqlite:///./meeting_room.db

JWT_SECRET_KEY=development-only-example-secret-do-not-use-in-production-0123456789
JWT_ALGORITHM=HS256
JWT_ACCESS_TOKEN_EXPIRE_MINUTES=30

POSTGRES_DB=meeting_room
POSTGRES_USER=meeting_user
POSTGRES_PASSWORD=meeting_password_local_dev
```

Файл `.env` не должен попадать в Git.

## Локальный запуск через Poetry

### Установка зависимостей

```bash
poetry install
```

### Применение миграций

```bash
poetry run alembic upgrade head
```

### Создание администратора

```bash
poetry run python -m app.scripts.create_admin \
  --username admin \
  --password "strong_admin_password_123"
```

### Запуск приложения

```bash
poetry run uvicorn app.main:app --reload
```

Приложение будет доступно по адресу:

```text
http://127.0.0.1:8000
```

Документация Swagger:

```text
http://127.0.0.1:8000/docs
```

Альтернативная документация ReDoc:

```text
http://127.0.0.1:8000/redoc
```

## Запуск через Docker

### Сборка образа

```bash
docker build -t meeting-room-service .
```

### Запуск контейнера

```bash
docker run \
  --name meeting-room-service \
  --env-file .env \
  -p 8000:8000 \
  meeting-room-service
```

При запуске контейнера автоматически выполняются миграции Alembic, после чего запускается Uvicorn.

### Создание администратора внутри контейнера

В отдельном терминале:

```bash
docker exec meeting-room-service \
  python -m app.scripts.create_admin \
  --username admin \
  --password "strong_admin_password_123"
```

### Остановка контейнера

```bash
docker stop meeting-room-service
```

### Повторный запуск

```bash
docker start meeting-room-service
```

При использовании одиночного контейнера данные SQLite хранятся внутри контейнера и будут удалены после удаления контейнера.

Для постоянного хранения данных рекомендуется запуск через Docker Compose с PostgreSQL.

## Запуск через Docker Compose

Docker Compose поднимает:

- FastAPI-приложение;
- PostgreSQL;
- постоянный Docker volume для данных PostgreSQL.

### Запуск

```bash
docker compose up --build -d
```

### Проверка состояния

```bash
docker compose ps
```

Ожидается, что сервисы `api` и `db` будут иметь статус `Up`, а PostgreSQL — статус `healthy`.

### Просмотр логов

```bash
docker compose logs -f api
```

### Создание администратора

```bash
docker compose exec api \
  python -m app.scripts.create_admin \
  --username admin \
  --password "strong_admin_password_123"
```

### Остановка

```bash
docker compose down
```

Данные PostgreSQL при этом сохраняются в Docker volume.

Для удаления контейнеров вместе с базой данных:

```bash
docker compose down -v
```

## Проверка PostgreSQL

Просмотр таблиц:

```bash
docker compose exec db sh -c \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "\dt"'
```

Просмотр пользователей:

```bash
docker compose exec db sh -c \
  'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "SELECT id, username, role, is_active FROM users ORDER BY id;"'
```

## Основные HTTP-маршруты

### Авторизация и пользователи

| Метод | Маршрут | Доступ | Назначение |
|---|---|---|---|
| `POST` | `/api/v1/users` | Публичный | Регистрация сотрудника |
| `POST` | `/api/v1/auth/token` | Публичный | Получение JWT-токена |
| `GET` | `/api/v1/users/me` | Пользователь | Данные текущего пользователя |
| `GET` | `/api/v1/users` | Администратор | Список пользователей |

### Переговорные комнаты

| Метод | Маршрут | Доступ | Назначение |
|---|---|---|---|
| `GET` | `/api/v1/rooms` | Пользователь | Список комнат |
| `GET` | `/api/v1/rooms/{room_id}` | Пользователь | Получение комнаты |
| `POST` | `/api/v1/rooms` | Администратор | Создание комнаты |
| `PATCH` | `/api/v1/rooms/{room_id}` | Администратор | Изменение комнаты |
| `DELETE` | `/api/v1/rooms/{room_id}` | Администратор | Деактивация комнаты |

### Временные слоты

| Метод | Маршрут | Доступ | Назначение |
|---|---|---|---|
| `GET` | `/api/v1/rooms/{room_id}/slots` | Пользователь | Список слотов |
| `GET` | `/api/v1/rooms/{room_id}/slots/{slot_id}` | Пользователь | Получение слота |
| `POST` | `/api/v1/rooms/{room_id}/slots` | Администратор | Создание слота |
| `PATCH` | `/api/v1/rooms/{room_id}/slots/{slot_id}` | Администратор | Изменение слота |
| `DELETE` | `/api/v1/rooms/{room_id}/slots/{slot_id}` | Администратор | Деактивация слота |

### Бронирования

| Метод | Маршрут | Доступ | Назначение |
|---|---|---|---|
| `POST` | `/api/v1/bookings` | Пользователь | Создание бронирования |
| `GET` | `/api/v1/bookings/me` | Пользователь | Собственные бронирования |
| `GET` | `/api/v1/bookings` | Администратор | Все бронирования |
| `DELETE` | `/api/v1/bookings/{booking_id}` | Владелец или администратор | Отмена бронирования |

### Доступность

| Метод | Маршрут | Доступ | Назначение |
|---|---|---|---|
| `GET` | `/api/v1/availability?date=2026-12-25` | Пользователь | Доступность комнат на дату |

## Пример работы API

Примеры рассчитаны на Git Bash и запущенное приложение по адресу `http://127.0.0.1:8000`.

### 1. Получение токена администратора

```bash
ADMIN_TOKEN=$(
  curl -s -X POST "http://127.0.0.1:8000/api/v1/auth/token" \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "username=admin&password=strong_admin_password_123" \
  | python -c "import json, sys; print(json.load(sys.stdin)['access_token'])"
)
```

Проверка:

```bash
echo "$ADMIN_TOKEN"
```

### 2. Создание комнаты

```bash
curl -i -X POST "http://127.0.0.1:8000/api/v1/rooms" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Орион",
    "description": "Переговорная на 8 человек с проектором"
  }'
```

### 3. Создание временного слота

```bash
curl -i -X POST "http://127.0.0.1:8000/api/v1/rooms/1/slots" \
  -H "Authorization: Bearer $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "start_time": "09:00",
    "end_time": "11:00"
  }'
```

### 4. Регистрация сотрудника

```bash
curl -i -X POST "http://127.0.0.1:8000/api/v1/users" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "alexander",
    "password": "strong_password_123"
  }'
```

### 5. Получение токена сотрудника

```bash
EMPLOYEE_TOKEN=$(
  curl -s -X POST "http://127.0.0.1:8000/api/v1/auth/token" \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "username=alexander&password=strong_password_123" \
  | python -c "import json, sys; print(json.load(sys.stdin)['access_token'])"
)
```

### 6. Проверка доступности

```bash
curl -i \
  "http://127.0.0.1:8000/api/v1/availability?date=2026-12-25" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN"
```

### 7. Создание бронирования

```bash
curl -i -X POST "http://127.0.0.1:8000/api/v1/bookings" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "time_slot_id": 1,
    "booking_date": "2026-12-25"
  }'
```

### 8. Просмотр собственных бронирований

```bash
curl -i "http://127.0.0.1:8000/api/v1/bookings/me" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN"
```

### 9. Отмена бронирования

```bash
curl -i -X DELETE \
  "http://127.0.0.1:8000/api/v1/bookings/1" \
  -H "Authorization: Bearer $EMPLOYEE_TOKEN"
```

## Правила бронирования

- нельзя забронировать слот на прошедшую дату;
- нельзя забронировать несуществующий слот;
- нельзя забронировать деактивированный слот;
- нельзя забронировать слот неактивной комнаты;
- один слот нельзя забронировать дважды на одну дату;
- сотрудник может отменить только собственную бронь;
- администратор может отменить любую бронь;
- пересекающиеся активные временные слоты одной комнаты запрещены;
- соседние интервалы допустимы, например `09:00–11:00` и `11:00–13:00`.

## Тесты

Запуск всех тестов:

```bash
poetry run pytest -v
```

Запуск отдельной группы:

```bash
poetry run pytest tests/test_bookings.py -v
```

Тесты используют отдельную SQLite-базу в памяти и не изменяют рабочую базу данных.

В проекте присутствуют:

- unit-тесты хеширования паролей и JWT;
- интеграционные тесты FastAPI endpoints;
- тесты разграничения доступа;
- тесты управления комнатами и слотами;
- тесты бронирований и доступности;
- тест обязательных REST-маршрутов.

## Форматирование кода

Сортировка импортов:

```bash
poetry run isort app tests migrations
```

Форматирование Python-кода:

```bash
poetry run black app tests migrations
```

Проверка без изменения файлов:

```bash
poetry run isort --check-only app tests migrations
poetry run black --check app tests migrations
```

## Миграции

Создание новой миграции:

```bash
poetry run alembic revision --autogenerate -m "migration description"
```

Применение всех миграций:

```bash
poetry run alembic upgrade head
```

Просмотр текущей ревизии:

```bash
poetry run alembic current
```

Откат последней миграции:

```bash
poetry run alembic downgrade -1
```

## Статусы HTTP

Сервис использует стандартные HTTP-коды:

- `200 OK` — успешное получение или изменение;
- `201 Created` — ресурс создан;
- `204 No Content` — ресурс успешно удалён или деактивирован;
- `401 Unauthorized` — отсутствует или недействителен JWT;
- `403 Forbidden` — недостаточно прав;
- `404 Not Found` — ресурс не найден;
- `409 Conflict` — конфликт бронирования или уникальности;
- `422 Unprocessable Content` — ошибка валидации данных.