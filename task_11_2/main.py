"""
main.py — приложение для заданий 11.1 и 11.2.

Три эндпоинта:
  POST /users         — создать пользователя (201)
  GET  /users/{id}    — получить пользователя (200 / 404)
  DELETE /users/{id}  — удалить пользователя (204 / 404)

Хранилище — in-memory словарь (db).
Используется потокобезопасный счётчик ID.
"""

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel
from itertools import count
from threading import Lock

app = FastAPI(title="Task 11 — Unit Tests", version="1.0.0")

# ─── Хранилище и счётчик ──────────────────────────────────────────────────────
db: dict[int, dict] = {}
_id_seq = count(start=1)
_id_lock = Lock()


def next_user_id() -> int:
    """Потокобезопасно возвращает следующий ID."""
    with _id_lock:
        return next(_id_seq)


# ─── Схемы ───────────────────────────────────────────────────────────────────

class UserIn(BaseModel):
    username: str
    age: int


class UserOut(BaseModel):
    id: int
    username: str
    age: int


# ─── Эндпоинты ────────────────────────────────────────────────────────────────

@app.post("/users", response_model=UserOut, status_code=201)
def create_user(user: UserIn):
    """Создаёт нового пользователя, возвращает его данные с ID."""
    user_id = next_user_id()
    db[user_id] = user.model_dump()
    return {"id": user_id, **db[user_id]}


@app.get("/users/{user_id}", response_model=UserOut)
def get_user(user_id: int):
    """Возвращает пользователя по ID или 404."""
    if user_id not in db:
        raise HTTPException(status_code=404, detail="User not found")
    return {"id": user_id, **db[user_id]}


@app.delete("/users/{user_id}", status_code=204)
def delete_user(user_id: int):
    """Удаляет пользователя. 204 при успехе, 404 если не найден."""
    if db.pop(user_id, None) is None:
        raise HTTPException(status_code=404, detail="User not found")
    return Response(status_code=204)
