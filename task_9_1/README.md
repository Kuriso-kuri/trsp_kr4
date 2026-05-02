# Задание 9.1 — Alembic Migrations

## Установка и запуск

```bash
pip install -r requirements.txt

# 1. Применить первую миграцию (создаёт таблицу products)
alembic upgrade 001_create_products

# 2. Заполнить 2 записями
python seed.py

# 3. Применить вторую миграцию (добавляет поле description)
alembic upgrade head

# 4. Запустить приложение
uvicorn main:app --reload
```

## Проверка

- Swagger UI: http://localhost:8000/docs
- `GET /products` — список товаров
- `POST /products` — создать товар
- `GET /products/{id}` — получить по ID

## Состояние миграций

```bash
alembic current          # текущая версия БД
alembic history          # цепочка миграций
alembic downgrade -1     # откат на одну миграцию назад
```
