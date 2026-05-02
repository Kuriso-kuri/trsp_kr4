"""
main.py — FastAPI-приложение для задания 9.1.

Демонстрирует работу с базой данных через SQLAlchemy.
Управление схемой БД производится через Alembic (см. alembic/).
"""

from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from database import get_db
from models import Product

app = FastAPI(title="Task 9.1 — Alembic Migrations", version="1.0.0")


# ─── Pydantic-схемы для API ───────────────────────────────────────────────────

class ProductCreate(BaseModel):
    title: str
    price: float
    count: int
    description: str


class ProductOut(BaseModel):
    id: int
    title: str
    price: float
    count: int
    description: str

    model_config = {"from_attributes": True}


# ─── Эндпоинты ────────────────────────────────────────────────────────────────

@app.get("/products", response_model=list[ProductOut], summary="Список товаров")
def list_products(db: Session = Depends(get_db)):
    """Возвращает все записи из таблицы products."""
    return db.query(Product).all()


@app.post("/products", response_model=ProductOut, status_code=201, summary="Создать товар")
def create_product(data: ProductCreate, db: Session = Depends(get_db)):
    """
    Создаёт новый товар.

    После первой миграции поле description ещё не существует,
    после второй — оно обязательно (NOT NULL).
    """
    product = Product(**data.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@app.get("/products/{product_id}", response_model=ProductOut, summary="Получить товар")
def get_product(product_id: int, db: Session = Depends(get_db)):
    """Возвращает товар по ID или 404, если не найден."""
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
