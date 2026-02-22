# FiFoD — Files For Device

REST-сервис для привязки файлов-изображений к устройствам. Список устройств получается из внешнего Device Farm API; файлы хранятся на сервере; привязки сохраняются в PostgreSQL.

## Быстрый старт

```bash
# 1. Создание env с переменными окружения, которые описаны ниже

# 2. Запустите всё одной командой
docker compose up --build
```

Сервис доступен на `http://localhost:8000`.  
Swagger UI: `http://localhost:8000/docs`

---

## Переменные окружения

| Переменная | Описание | По умолчанию |
|---|---|---|
| `DATABASE_URL` | Async DSN для PostgreSQL | `postgresql+asyncpg://fifod:fifod@db:5432/fifod` |
| `POSTGRES_USER` | Пользователь Postgres | `fifod` |
| `POSTGRES_PASSWORD` | Пароль Postgres | `fifod` |
| `POSTGRES_DB` | Имя базы данных | `fifod` |
| `DEVICE_API_URL` | URL внешнего API устройств | `https://testovoe-fifod.hex.team/api/tferma/v1/device` |
| `DEVICE_API_TOKEN` | Bearer-токен для внешнего API | *(обязательно)* |
| `FILE_DIR` | Директория для файлов внутри контейнера | `/app/files` |
| `JWT_SECRET` | Секрет для подписи JWT — **смените в проде!** | `change-me-in-production-please` |
| `JWT_EXPIRE_MINUTES` | Время жизни токена (мин) | `60` |
| `CACHE_DEVICES_TTL` | TTL кэша устройств (сек) | `30` |
| `CACHE_FILES_TTL` | TTL кэша файлов (сек) | `10` |
| `MAX_CONCURRENT_TASKS` | Макс. одновременных фоновых задач | `3` |

---

## API Reference

### Аутентификация

Все эндпоинты, кроме `/api/auth/register` и `/api/auth/login`, требуют JWT-токен:
```
Authorization: Bearer <token>
```

| Метод | Путь | Описание |
|---|---|---|
| POST | `/api/auth/register` | Создать аккаунт (`username`, `password`) |
| POST | `/api/auth/login` | Получить access-токен |

---

### Устройства

**`GET /api/devices`** *(auth)*  
Свободные устройства из внешнего API (`ready=true`, `using=false`, `present=true`).  
Поля: `serial`, `model`, `version`, `notes`. Кэшируется на `CACHE_DEVICES_TTL` сек.

---

### Файлы

**`GET /api/files`** *(auth)*  
Только **файлы-изображения** (`.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.bmp`, `.tiff`, `.avif`, `.svg`). Кэшируется на `CACHE_FILES_TTL` сек. Кэш сбрасывается автоматически при изменении директории.

**`POST /api/files`** *(auth)* — `multipart/form-data`  
Загрузить файл. Принимается любой тип, в `GET /api/files` отобразятся только изображения.

---

### Привязки

**`POST /api/attachments`** *(auth)*

deviceId - поле брать из serial number устройств
```json
{
  "deviceId": "SN35K8XA123456",
  "fileNames": ["photo.jpg"],
  "comment": "Smoke-тест #12",
  "tags": ["regression", "smoke"]
}
```

Автоматически запускает фоновую задачу обработки изображений.

**`GET /api/attachments`** *(auth)* — Все привязки с полями `comment` и `tags`.

**`GET /api/attachments?tag=smoke&tag=regression`** *(auth)* — Фильтрация по тегам (все указанные теги должны присутствовать).

---

### Задачи обработки

| Метод | Путь | Описание |
|---|---|---|
| GET | `/api/tasks` | Список всех задач |
| GET | `/api/tasks/{task_id}` | Статус и результат задачи |

**Статусы:** `pending` → `in_progress` → `completed` / `failed`

- Одновременно выполняется не более `MAX_CONCURRENT_TASKS` задач (asyncio.Semaphore).
- При перезапуске сервиса все незавершённые задачи (`pending`/`in_progress`) автоматически помечаются как `failed` с причиной: *"Service was restarted before this task could complete."*
- Поле `result` содержит лог шагов обработки (decode → resize → watermark → encode).

---

### WebSocket

**`WS /api/ws/files`** — Push-события при изменениях в файловой директории:
```json
{ "event": "files_updated", "detail": "added" | "deleted" | "modified" }
```

---

## Анализ схемы внешнего API

```json
{ "success": true, "description": "...", "devices": [ ... ] }
```

Ключевые поля устройства:

| Поле | Тип | Описание |
|---|---|---|
| `serial` | string | Серийный номер (уникальный ID) |
| `model` | string | Артикул |
| `version` | string | Версия ОС |
| `notes` | string | Заметки |
| `ready` | bool | Готово к использованию |
| `using` | bool | Занято прямо сейчас |
| `present` | bool | Физически присутствует |

**Свободное устройство:** `ready=true AND using=false AND present=true`

SSL-сертификат внешнего API самоподписанный — `verify=False` в httpx.  
При `success=false` сервис возвращает `503 Service Unavailable`.
