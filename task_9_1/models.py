from sqlalchemy import Column, Integer, String, Float, Text
from database import Base


class Product(Base):
    """
    Модель товара для демонстрации работы с Alembic.

    Поля:
    - id:          первичный ключ, автоинкремент
    - title:       название товара (строка, обязательное)
    - price:       цена (вещественное число, обязательное)
    - count:       количество на складе (целое, обязательное)
    - description: описание товара (будет добавлено второй миграцией, NOT NULL)
    """

    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    price = Column(Float, nullable=False)
    count = Column(Integer, nullable=False, default=0)
    # description добавляется второй миграцией — здесь оставляем для финального состояния
    description = Column(Text, nullable=False, default="No description")
