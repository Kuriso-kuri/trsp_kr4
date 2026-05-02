"""
Первая миграция: создание таблицы products.

Revision ID: 001_create_products
Revises: (нет предыдущей миграции)
Create Date: 2025-01-01

Что делает:
  upgrade() — создаёт таблицу products с полями id, title, price, count
  downgrade() — удаляет таблицу products (откат миграции)
"""

from alembic import op
import sqlalchemy as sa

# Идентификатор этой миграции (произвольная строка, обычно генерируется автоматически)
revision = "001_create_products"
# Идентификатор предыдущей миграции (None = это самая первая миграция)
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Применяем миграцию: создаём таблицу products.

    op.create_table() создаёт таблицу с указанными колонками.
    Параметры sa.Column аналогичны SQLAlchemy-моделям.
    """
    op.create_table(
        "products",                                          # имя таблицы в БД
        sa.Column("id", sa.Integer, primary_key=True),      # первичный ключ, автоинкремент
        sa.Column("title", sa.String(200), nullable=False), # название товара, NOT NULL
        sa.Column("price", sa.Float, nullable=False),       # цена, NOT NULL
        sa.Column("count", sa.Integer, nullable=False, server_default="0"),  # кол-во
    )


def downgrade() -> None:
    """
    Откатываем миграцию: удаляем таблицу products.
    Вызывается командой: alembic downgrade -1
    """
    op.drop_table("products")
