"""
tests/test_async.py — Задание 11.2: Асинхронные тесты с pytest-asyncio, httpx и Faker.

Ключевые компоненты:
  pytest-asyncio  — позволяет писать `async def test_...` функции
  httpx.AsyncClient + ASGITransport — HTTP-клиент напрямую в приложение (без запуска сервера)
  Faker           — генерация реалистичных тестовых данных

Почему AsyncClient вместо TestClient?
  TestClient работает синхронно. AsyncClient нужен когда само приложение
  использует async-эндпоинты или зависимости. Это лучшая практика для FastAPI.
"""

import pytest
import pytest_asyncio
import httpx
from faker import Faker

import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from main import app, db


# ═══════════════════════════════════════════════════════════════════════════════
# НАСТРОЙКА pytest-asyncio
# ═══════════════════════════════════════════════════════════════════════════════

# Говорим pytest-asyncio использовать asyncio event loop для всего модуля.
# Без этого каждый async тест потребует отдельной аннотации.
pytestmark = pytest.mark.asyncio


# ═══════════════════════════════════════════════════════════════════════════════
# ФИКСТУРЫ
# ═══════════════════════════════════════════════════════════════════════════════

@pytest.fixture(autouse=True)
def clear_db():
    """
    Очищает in-memory хранилище перед каждым тестом.
    autouse=True — применяется автоматически без явного указания в тесте.
    """
    db.clear()
    yield
    db.clear()


@pytest.fixture
def fake():
    """
    Фикстура Faker с русской локалью.
    Faker генерирует реалистичные данные: имена, email, телефоны и т.д.
    """
    return Faker("ru_RU")


@pytest_asyncio.fixture
async def async_client():
    """
    Асинхронный HTTP-клиент для тестов.

    ASGITransport — «транспорт», который направляет запросы httpx
    прямо в ASGI-приложение FastAPI, минуя реальную сеть и Uvicorn.

    Это быстрее и надёжнее чем поднимать настоящий сервер.
    """
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest_asyncio.fixture
async def created_user(async_client, fake):
    """
    Создаёт пользователя через API и возвращает его данные.
    Используется в тестах которым нужен существующий пользователь.
    Faker генерирует имя и возраст — данные выглядят реалистично.
    """
    payload = {
        "username": fake.first_name(),  # например "Александр"
        "age": fake.random_int(min=18, max=80),
    }
    response = await async_client.post("/users", json=payload)
    assert response.status_code == 201
    return response.json()


# ═══════════════════════════════════════════════════════════════════════════════
# ТЕСТЫ: POST /users
# ═══════════════════════════════════════════════════════════════════════════════

class TestAsyncCreateUser:
    """Асинхронные тесты создания пользователя с данными от Faker."""

    async def test_create_user_201(self, async_client, fake):
        """
        Создаём пользователя с данными от Faker.
        fake.first_name() вернёт русское имя, random_int — возраст.
        """
        payload = {"username": fake.first_name(), "age": fake.random_int(min=18, max=80)}
        response = await async_client.post("/users", json=payload)

        assert response.status_code == 201

    async def test_create_user_response_fields(self, async_client, fake):
        """
        Проверяем структуру ответа при создании.
        Все три поля (id, username, age) должны присутствовать и совпадать с входными данными.
        """
        name = fake.first_name()
        age = fake.random_int(min=18, max=80)
        response = await async_client.post("/users", json={"username": name, "age": age})
        body = response.json()

        assert body["username"] == name
        assert body["age"] == age
        assert isinstance(body["id"], int)

    async def test_create_user_boundary_age_18(self, async_client):
        """
        Граничный случай: возраст = 18 (минимально допустимый в реальном приложении).
        Проверяем что сервер принимает граничные значения.
        """
        response = await async_client.post("/users", json={"username": "Граничный", "age": 18})
        assert response.status_code == 201

    async def test_create_user_missing_username_422(self, async_client, fake):
        """Отсутствует обязательное поле username → 422."""
        response = await async_client.post("/users", json={"age": fake.random_int(min=18, max=80)})
        assert response.status_code == 422

    async def test_create_user_missing_age_422(self, async_client, fake):
        """Отсутствует обязательное поле age → 422."""
        response = await async_client.post("/users", json={"username": fake.first_name()})
        assert response.status_code == 422

    async def test_create_multiple_users_unique_ids(self, async_client, fake):
        """
        Создаём 5 пользователей — все должны получить уникальные ID.
        Проверяем корректность работы счётчика при нескольких запросах.
        """
        ids = []
        for _ in range(5):
            r = await async_client.post(
                "/users",
                json={"username": fake.first_name(), "age": fake.random_int(min=18, max=80)},
            )
            assert r.status_code == 201
            ids.append(r.json()["id"])

        # Все ID уникальны: множество из списка должно иметь ту же длину
        assert len(set(ids)) == len(ids), "Все ID должны быть уникальными"


# ═══════════════════════════════════════════════════════════════════════════════
# ТЕСТЫ: GET /users/{id}
# ═══════════════════════════════════════════════════════════════════════════════

class TestAsyncGetUser:
    """Асинхронные тесты получения пользователя."""

    async def test_get_existing_user_200(self, async_client, created_user):
        """
        Получаем созданного пользователя — 200 OK.
        created_user — фикстура, которая создала пользователя с данными Faker.
        """
        user_id = created_user["id"]
        response = await async_client.get(f"/users/{user_id}")

        assert response.status_code == 200

    async def test_get_user_data_matches(self, async_client, created_user):
        """
        Данные полученного пользователя должны совпадать с данными при создании.
        """
        user_id = created_user["id"]
        response = await async_client.get(f"/users/{user_id}")
        body = response.json()

        assert body["id"] == created_user["id"]
        assert body["username"] == created_user["username"]
        assert body["age"] == created_user["age"]

    async def test_get_nonexistent_user_404(self, async_client):
        """Несуществующий пользователь → 404."""
        response = await async_client.get("/users/999999")
        assert response.status_code == 404

    async def test_get_nonexistent_user_detail_in_response(self, async_client):
        """Тело ответа 404 должно содержать поле detail с описанием ошибки."""
        response = await async_client.get("/users/999999")
        body = response.json()

        assert "detail" in body


# ═══════════════════════════════════════════════════════════════════════════════
# ТЕСТЫ: DELETE /users/{id}
# ═══════════════════════════════════════════════════════════════════════════════

class TestAsyncDeleteUser:
    """Асинхронные тесты удаления пользователя."""

    async def test_delete_existing_user_204(self, async_client, created_user):
        """
        Удаление существующего пользователя → 204 No Content.
        204 — стандартный статус для успешного DELETE без тела ответа.
        """
        user_id = created_user["id"]
        response = await async_client.delete(f"/users/{user_id}")
        assert response.status_code == 204

    async def test_delete_makes_user_unavailable(self, async_client, created_user):
        """
        После DELETE пользователь недоступен через GET.
        Это важный интеграционный сценарий — проверяем side effect операции.
        """
        user_id = created_user["id"]
        await async_client.delete(f"/users/{user_id}")  # удаляем

        response = await async_client.get(f"/users/{user_id}")  # пробуем получить
        assert response.status_code == 404

    async def test_delete_nonexistent_user_404(self, async_client):
        """Удаление несуществующего пользователя → 404."""
        response = await async_client.delete("/users/999999")
        assert response.status_code == 404

    async def test_double_delete_second_is_404(self, async_client, created_user):
        """
        Двойное удаление:
          1-й DELETE → 204 (успех)
          2-й DELETE → 404 (пользователя уже нет)
        """
        user_id = created_user["id"]

        first = await async_client.delete(f"/users/{user_id}")
        assert first.status_code == 204

        second = await async_client.delete(f"/users/{user_id}")
        assert second.status_code == 404

    async def test_delete_one_user_does_not_affect_others(self, async_client, fake):
        """
        Удаление одного пользователя не затрагивает других.
        Создаём двух, удаляем первого, второй должен остаться доступным.
        """
        r1 = await async_client.post("/users", json={"username": fake.first_name(), "age": 25})
        r2 = await async_client.post("/users", json={"username": fake.first_name(), "age": 30})
        id1, id2 = r1.json()["id"], r2.json()["id"]

        await async_client.delete(f"/users/{id1}")  # удаляем первого

        response = await async_client.get(f"/users/{id2}")
        assert response.status_code == 200, "Второй пользователь должен остаться доступным"
