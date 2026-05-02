"""
main.py — Задание 10.1: Пользовательская обработка ошибок в FastAPI.

Демонстрирует:
  1. Создание кастомных классов исключений
  2. Регистрацию обработчиков через @app.exception_handler
  3. Единообразные Pydantic-модели для тела ответа об ошибке
  4. Эндпоинты, которые намеренно вызывают эти исключения
"""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import Any


app = FastAPI(title="Task 10.1 — Custom Exception Handling", version="1.0.0")


# ═══════════════════════════════════════════════════════════════════════════════
# 1. МОДЕЛИ ОТВЕТА ОБ ОШИБКЕ
# ═══════════════════════════════════════════════════════════════════════════════

class ErrorResponse(BaseModel):
    """
    Единая модель для всех ответов об ошибках.

    Поля:
      error_code  — машиночитаемый код ошибки (строка), например "ITEM_NOT_FOUND"
      message     — человекочитаемое сообщение
      detail      — дополнительные данные (опционально), например имя ресурса
    """
    error_code: str
    message: str
    detail: Any = None


# ═══════════════════════════════════════════════════════════════════════════════
# 2. КАСТОМНЫЕ КЛАССЫ ИСКЛЮЧЕНИЙ
# ═══════════════════════════════════════════════════════════════════════════════

class ItemNotFoundException(Exception):
    """
    Выбрасывается когда запрошенный ресурс не найден.

    Аналог HTTP 404, но с дополнительным контекстом.
    Содержит имя ресурса и его идентификатор.
    """
    def __init__(self, resource: str, resource_id: int):
        self.resource = resource        # например "Product" или "User"
        self.resource_id = resource_id  # идентификатор, который не нашли
        super().__init__(f"{resource} with id={resource_id} not found")


class InsufficientStockException(Exception):
    """
    Выбрасывается когда запрошенное количество превышает остаток на складе.

    HTTP 409 Conflict — бизнес-логика не позволяет выполнить операцию.
    """
    def __init__(self, available: int, requested: int):
        self.available = available   # сколько есть на складе
        self.requested = requested  # сколько хотят купить
        super().__init__(f"Not enough stock: {available} available, {requested} requested")


class InvalidPriceException(Exception):
    """
    Выбрасывается при попытке установить некорректную цену (≤ 0).

    HTTP 422 Unprocessable Entity.
    """
    def __init__(self, price: float):
        self.price = price
        super().__init__(f"Price must be positive, got {price}")


# ═══════════════════════════════════════════════════════════════════════════════
# 3. ОБРАБОТЧИКИ ИСКЛЮЧЕНИЙ
# ═══════════════════════════════════════════════════════════════════════════════

@app.exception_handler(ItemNotFoundException)
async def item_not_found_handler(request: Request, exc: ItemNotFoundException) -> JSONResponse:
    """
    Обрабатывает ItemNotFoundException → HTTP 404.

    request  — объект запроса (можно логировать request.url, request.method и т.д.)
    exc      — экземпляр нашего исключения с атрибутами resource и resource_id
    """
    # В реальном проекте здесь был бы logger.warning(...)
    print(f"[LOG] 404 Not Found: {exc.resource} id={exc.resource_id} | URL: {request.url}")

    return JSONResponse(
        status_code=404,
        content=ErrorResponse(
            error_code="ITEM_NOT_FOUND",
            message=f"{exc.resource} не найден",
            detail={"resource": exc.resource, "id": exc.resource_id},
        ).model_dump(),
    )


@app.exception_handler(InsufficientStockException)
async def insufficient_stock_handler(request: Request, exc: InsufficientStockException) -> JSONResponse:
    """Обрабатывает InsufficientStockException → HTTP 409 Conflict."""
    print(f"[LOG] 409 Conflict: requested={exc.requested}, available={exc.available}")

    return JSONResponse(
        status_code=409,
        content=ErrorResponse(
            error_code="INSUFFICIENT_STOCK",
            message="Недостаточно товара на складе",
            detail={"available": exc.available, "requested": exc.requested},
        ).model_dump(),
    )


@app.exception_handler(InvalidPriceException)
async def invalid_price_handler(request: Request, exc: InvalidPriceException) -> JSONResponse:
    """Обрабатывает InvalidPriceException → HTTP 422."""
    print(f"[LOG] 422 Unprocessable: invalid price={exc.price}")

    return JSONResponse(
        status_code=422,
        content=ErrorResponse(
            error_code="INVALID_PRICE",
            message="Цена товара должна быть положительным числом",
            detail={"provided_price": exc.price},
        ).model_dump(),
    )


# ═══════════════════════════════════════════════════════════════════════════════
# 4. ИМИТАЦИЯ «БАЗЫ ДАННЫХ» И БИЗНЕС-ЛОГИКИ
# ═══════════════════════════════════════════════════════════════════════════════

# In-memory хранилище товаров: {id: {title, price, stock}}
PRODUCTS_DB: dict[int, dict] = {
    1: {"title": "Keyboard",  "price": 4999.99, "stock": 10},
    2: {"title": "Mouse",     "price": 1299.00, "stock": 0},   # нет на складе
    3: {"title": "Headphones","price": 7500.00, "stock": 5},
}


# ═══════════════════════════════════════════════════════════════════════════════
# 5. ЭНДПОИНТЫ
# ═══════════════════════════════════════════════════════════════════════════════

@app.get(
    "/products/{product_id}",
    summary="Получить товар по ID",
    responses={404: {"model": ErrorResponse}},
)
def get_product(product_id: int):
    """
    Возвращает данные товара.
    Выбрасывает ItemNotFoundException если товар не найден.
    """
    if product_id not in PRODUCTS_DB:
        raise ItemNotFoundException(resource="Product", resource_id=product_id)
    return {"id": product_id, **PRODUCTS_DB[product_id]}


@app.post(
    "/products/{product_id}/buy",
    summary="Купить товар",
    responses={
        404: {"model": ErrorResponse, "description": "Товар не найден"},
        409: {"model": ErrorResponse, "description": "Недостаточно на складе"},
    },
)
def buy_product(product_id: int, quantity: int = 1):
    """
    Оформляет покупку товара.
    Может выбросить:
      - ItemNotFoundException (404) — товар не существует
      - InsufficientStockException (409) — не хватает на складе
    """
    if product_id not in PRODUCTS_DB:
        raise ItemNotFoundException(resource="Product", resource_id=product_id)

    product = PRODUCTS_DB[product_id]
    if product["stock"] < quantity:
        raise InsufficientStockException(
            available=product["stock"],
            requested=quantity,
        )

    # Уменьшаем остаток
    product["stock"] -= quantity
    return {"message": f"Куплено {quantity} шт. '{product['title']}'", "remaining_stock": product["stock"]}


@app.patch(
    "/products/{product_id}/price",
    summary="Обновить цену товара",
    responses={
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse, "description": "Некорректная цена"},
    },
)
def update_price(product_id: int, new_price: float):
    """
    Меняет цену товара.
    Выбрасывает InvalidPriceException если цена ≤ 0.
    """
    if product_id not in PRODUCTS_DB:
        raise ItemNotFoundException(resource="Product", resource_id=product_id)

    if new_price <= 0:
        raise InvalidPriceException(price=new_price)

    PRODUCTS_DB[product_id]["price"] = new_price
    return {"message": "Цена обновлена", "new_price": new_price}
