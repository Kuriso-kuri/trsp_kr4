# Задания 11.1 и 11.2 — Unit Tests (sync + async)

## Установка

```bash
pip install -r requirements.txt
```

## Запуск приложения

```bash
uvicorn main:app --reload
# Swagger: http://localhost:8000/docs
```

## Запуск тестов

```bash
# Все тесты (синхронные + асинхронные)
pytest tests/ -v

# Только синхронные (11.1)
pytest tests/test_sync.py -v

# Только асинхронные (11.2)
pytest tests/test_async.py -v
```

## Структура тестов

| Файл | Тип | Описание |
|------|-----|----------|
| `tests/test_sync.py` | Синхронные (TestClient) | Задание 11.1 |
| `tests/test_async.py` | Асинхронные (httpx + Faker) | Задание 11.2 |

## Эндпоинты

- `POST /users` — создать пользователя (201)
- `GET /users/{id}` — получить пользователя (200 / 404)
- `DELETE /users/{id}` — удалить пользователя (204 / 404)
