"""
seed.py — наполнение базы данных тестовыми записями.

Запускать ПОСЛЕ применения первой миграции:
  alembic upgrade 001_create_products
  python seed.py   ← добавит 2 записи без поля description

Или после второй миграции:
  alembic upgrade head
  python seed.py   ← добавит 2 записи с полем description
"""

from database import SessionLocal
from models import Product


def seed():
    db = SessionLocal()
    try:
        # Проверяем, не заполнена ли уже БД
        if db.query(Product).count() > 0:
            print("База данных уже содержит записи, пропускаем заполнение.")
            return

        products = [
            Product(
                title="Mechanical Keyboard",
                price=4999.99,
                count=15,
                description="Механическая клавиатура с переключателями Cherry MX Red",
            ),
            Product(
                title="USB-C Hub",
                price=1299.50,
                count=42,
                description="7-в-1 USB-C хаб: HDMI 4K, USB 3.0 x3, SD карта, PD 100W",
            ),
        ]

        db.add_all(products)
        db.commit()
        print(f"Добавлено {len(products)} записей:")
        for p in products:
            db.refresh(p)
            print(f"  [{p.id}] {p.title} — {p.price} руб. ({p.count} шт.)")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
