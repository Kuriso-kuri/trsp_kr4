"""
database.py — настройка подключения к БД.

Используем SQLite (файл products.db) — не требует отдельного сервера,
идеально для учебного проекта. При необходимости DATABASE_URL можно
поменять на строку подключения PostgreSQL, например:
  "postgresql+psycopg2://user:pass@localhost/dbname"
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = "sqlite:///./products.db"

# echo=True → SQLAlchemy будет печатать все SQL-запросы в консоль (удобно для отладки)
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False}, echo=True)

# Фабрика сессий — каждый запрос получает свою изолированную сессию
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Базовый класс для всех моделей SQLAlchemy."""
    pass


def get_db():
    """
    Dependency для FastAPI.
    Гарантирует, что сессия будет закрыта после обработки запроса.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
