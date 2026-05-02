"""
Вторая миграция: добавление поля description к таблице products.

Revision ID: 002_add_description
Revises: 001_create_products
Create Date: 2025-01-02

Проблема NOT NULL при добавлении колонки к таблице с данными:
  Если в таблице уже есть строки, то новая NOT NULL колонка без server_default
  вызовет ошибку, потому что БД не знает, что подставить в уже существующие строки.

Решение:
  1. Добавляем колонку с временным server_default ('No description').
  2. Это позволяет применить миграцию даже когда в таблице есть данные.
  В реальном проекте после этого нужно было бы заполнить реальные данные
  и потом убрать server_default (третья миграция).
"""

from alembic import op
import sqlalchemy as sa

revision = "002_add_description"
down_revision = "001_create_products"   # ссылка на предыдущую миграцию — формирует цепочку
branch_labels = None
depends_on = None


def upgrade() -> None:
    """
    Добавляем колонку description (TEXT, NOT NULL) к таблице products.

    server_default='No description' — значение по умолчанию на уровне БД,
    необходимо чтобы существующие строки получили значение (иначе NOT NULL
    нарушится для уже существующих записей).
    """
    op.add_column(
        "products",
        sa.Column(
            "description",
            sa.Text,
            nullable=False,
            server_default="No description",   # временный дефолт для существующих строк
        ),
    )


def downgrade() -> None:
    """
    Откатываем: удаляем колонку description.
    После отката таблица вернётся к состоянию после первой миграции.
    """
    op.drop_column("products", "description")
