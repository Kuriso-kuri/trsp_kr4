"""
tests/test_sync.py — Задание 11.1: Синхронные модульные тесты через TestClient.

Используем:
  pytest              — фреймворк тестирования
  fastapi.TestClient  — синхронный HTTP-клиент поверх нашего приложения

Каждая тестовая функция независима:
  - фикстура `client` создаёт новый клиент и очищает БД перед каждым тестом
  - это гарантирует изоляцию: тесты не влияют друг на друга
"""

import pytest
from fastapi.testclient import TestClient

# Импортируем приложение и БД (нужна для очистки состояния)
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from main import app, db


# ═══════════════════════════════════════════════════════════════════════════════
# ФИКСТУРЫ
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(autouse=True)
def clear_db():
    """
    Фикстура с autouse=True — запускается перед КАЖДЫМ тестом автоматически.

    Очищает in-memory словарь db, чтобы каждый тест начинал с чистого листа.
    yield разделяет код «до» и «после» теста:
      - до yield: подготовка
      - после yield: очистка (даже если тест упал с ошибкой)
    """
    db.clear()   # очистка перед тестом
    yield
    db.clear()   # очистка после теста (на случай если следующий тест не использует фикстуру)


@pytest.fixture
def client():
    """
    Создаёт TestClient для нашего FastAPI-приложения.
    TestClient оборачивает приложение и позволяет делать HTTP-запросы
    без запуска реального сервера.
    """
    return TestClient(app)


@pytest.fixture
def created_user(client):
    """
    Вспомогательная фикстура: создаёт одного пользователя и возвращает его данные.
    Используется в тестах, которым нужен существующий пользователь.
    """
    response = client.post("/users", json={"username": "Alice", "age": 30})
    assert response.status_code == 201
    return response.json()


# ═══════════════════════════════════════════════════════════════════════════════
# ТЕСТЫ: POST /users
# ═══════════════════════════════════════════════════════════════════════════════

class TestCreateUser:
    """Тесты для эндпоинта создания пользователя."""

    def test_create_user_returns_201(self, client):
        """
        Базовый сценарий: корректные данные → статус 201.
        Проверяем что сервер вернул статус Created.
        """
        response = client.post("/users", json={"username": "Bob", "age": 25})
        assert response.status_code == 201

    def test_create_user_response_structure(self, client):
        """
        Проверяем структуру ответа: должны быть поля id, username, age.
        assert isinstance(...) — проверяем типы данных.
        """
        response = client.post("/users", json={"username": "Carol", "age": 22})
        body = response.json()

        assert "id" in body, "Ответ должен содержать поле 'id'"
        assert "username" in body, "Ответ должен содержать поле 'username'"
        assert "age" in body, "Ответ должен содержать поле 'age'"
        assert isinstance(body["id"], int), "id должен быть целым числом"
        assert body["username"] == "Carol"
        assert body["age"] == 22

    def test_create_multiple_users_get_different_ids(self, client):
        """
        Два разных пользователя должны получить разные ID.
        Проверяем что счётчик работает правильно.
        """
        r1 = client.post("/users", json={"username": "Dave", "age": 28})
        r2 = client.post("/users", json={"username": "Eve", "age": 31})

        assert r1.json()["id"] != r2.json()["id"], "ID пользователей должны быть разными"

    def test_create_user_missing_field_returns_422(self, client):
        """
        Если не передать обязательное поле — FastAPI должен вернуть 422.
        Это стандартное поведение Pydantic-валидации.
        """
        response = client.post("/users", json={"username": "NoAge"})  # нет поля age
        assert response.status_code == 422


# ═══════════════════════════════════════════════════════════════════════════════
# ТЕСТЫ: GET /users/{id}
# ═══════════════════════════════════════════════════════════════════════════════

class TestGetUser:
    """Тесты для эндпоинта получения пользователя."""

    def test_get_existing_user_returns_200(self, client, created_user):
        """
        Получаем только что созданного пользователя — должны получить 200.
        created_user — фикстура, которая создала пользователя и вернула его данные.
        """
        user_id = created_user["id"]
        response = client.get(f"/users/{user_id}")

        assert response.status_code == 200

    def test_get_user_returns_correct_data(self, client, created_user):
        """Данные в ответе должны совпадать с теми, что были при создании."""
        user_id = created_user["id"]
        response = client.get(f"/users/{user_id}")
        body = response.json()

        assert body["id"] == created_user["id"]
        assert body["username"] == created_user["username"]
        assert body["age"] == created_user["age"]

    def test_get_nonexistent_user_returns_404(self, client):
        """
        Запрос несуществующего пользователя → 404 Not Found.
        ID=99999 — заведомо несуществующий.
        """
        response = client.get("/users/99999")
        assert response.status_code == 404

    def test_get_nonexistent_user_error_message(self, client):
        """
        Помимо кода статуса проверяем тело ответа с описанием ошибки.
        FastAPI при HTTPException возвращает {"detail": "..."}.
        """
        response = client.get("/users/99999")
        body = response.json()

        assert "detail" in body
        assert "not found" in body["detail"].lower()


# ═══════════════════════════════════════════════════════════════════════════════
# ТЕСТЫ: DELETE /users/{id}
# ═══════════════════════════════════════════════════════════════════════════════

class TestDeleteUser:
    """Тесты для эндпоинта удаления пользователя."""

    def test_delete_existing_user_returns_204(self, client, created_user):
        """
        Удаление существующего пользователя → 204 No Content.
        204 означает «успех, нет тела ответа».
        """
        user_id = created_user["id"]
        response = client.delete(f"/users/{user_id}")
        assert response.status_code == 204

    def test_deleted_user_not_found_afterward(self, client, created_user):
        """
        После удаления попытка получить пользователя должна вернуть 404.
        Проверяем что удаление реально произошло.
        """
        user_id = created_user["id"]
        client.delete(f"/users/{user_id}")

        response = client.get(f"/users/{user_id}")
        assert response.status_code == 404

    def test_delete_nonexistent_user_returns_404(self, client):
        """
        Попытка удалить несуществующего пользователя → 404.
        Идемпотентность DELETE: повторный вызов тоже должен сообщить об ошибке.
        """
        response = client.delete("/users/99999")
        assert response.status_code == 404

    def test_delete_same_user_twice_returns_404_second_time(self, client, created_user):
        """
        Второе удаление того же пользователя → 404 (его уже нет).
        """
        user_id = created_user["id"]
        client.delete(f"/users/{user_id}")              # первое удаление → 204
        second = client.delete(f"/users/{user_id}")     # второе → 404
        assert second.status_code == 404
