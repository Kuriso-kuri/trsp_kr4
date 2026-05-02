"""
main.py — Задание 10.2: Валидация данных запроса и кастомная обработка ошибок валидации.

Демонстрирует:
  1. Модель Pydantic с расширенными ограничениями (conint, constr, EmailStr)
  2. Кастомный обработчик RequestValidationError
  3. Информативные ответы при ошибках валидации

Установка доп. зависимостей:
  pip install "pydantic[email]"
"""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, conint, constr, EmailStr, field_validator
from typing import Optional


app = FastAPI(title="Task 10.2 — Request Validation", version="1.0.0")


# ═══════════════════════════════════════════════════════════════════════════════
# МОДЕЛЬ ПОЛЬЗОВАТЕЛЯ С ВАЛИДАЦИЕЙ
# ═══════════════════════════════════════════════════════════════════════════════

class User(BaseModel):
    """
    Модель пользователя с Pydantic-валидацией.

    Правила:
      username — строка, обязательная
      age      — целое > 18 (conint: constrained int, gt=greater than)
      email    — должен быть валидным email (EmailStr из pydantic[email])
      password — строка от 8 до 16 символов (constr: constrained string)
      phone    — необязательное поле, по умолчанию 'Unknown'
    """
    username: str
    age: conint(gt=18)                              # type: ignore[valid-type]
    email: EmailStr
    password: constr(min_length=8, max_length=16)   # type: ignore[valid-type]
    phone: Optional[str] = "Unknown"

    @field_validator("username")
    @classmethod
    def username_must_not_be_blank(cls, v: str) -> str:
        """Дополнительная проверка: имя не должно быть пустой строкой."""
        if not v.strip():
            raise ValueError("Username не может быть пустым или состоять только из пробелов")
        return v.strip()


# ═══════════════════════════════════════════════════════════════════════════════
# МОДЕЛИ ОТВЕТА
# ═══════════════════════════════════════════════════════════════════════════════

class ValidationErrorItem(BaseModel):
    """Одна ошибка валидации для конкретного поля."""
    field: str      # название поля, например "age"
    message: str    # описание ошибки по-русски
    input: object   # что было передано (для отладки)


class ValidationErrorResponse(BaseModel):
    """Ответ при ошибках валидации — содержит список всех найденных проблем."""
    error_code: str = "VALIDATION_ERROR"
    message: str = "Данные запроса не прошли валидацию"
    errors: list[ValidationErrorItem]


class UserOut(BaseModel):
    """Ответ при успешной регистрации (без пароля!)."""
    id: int
    username: str
    age: int
    email: str
    phone: str


# ═══════════════════════════════════════════════════════════════════════════════
# ОБРАБОТЧИК ОШИБОК ВАЛИДАЦИИ
# ═══════════════════════════════════════════════════════════════════════════════

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    """
    Перехватывает ошибки валидации Pydantic и преобразует их в понятный ответ.

    По умолчанию FastAPI возвращает 422 с сырыми сообщениями от Pydantic,
    которые могут быть непонятны пользователям API. Этот обработчик
    форматирует их в единый, удобочитаемый формат.

    exc.errors() возвращает список словарей с ключами:
      loc — путь к полю, например ['body', 'age']
      msg — техническое сообщение Pydantic
      type — тип ошибки, например 'greater_than'
    """
    print(f"[LOG] Validation error on {request.method} {request.url}: {exc.errors()}")

    errors: list[ValidationErrorItem] = []
    for error in exc.errors():
        # loc — кортеж типа ('body', 'field_name') или ('body', 'nested', 'field')
        # Берём последний элемент как имя поля (пропускаем 'body')
        field_path = " → ".join(str(loc) for loc in error["loc"] if loc != "body")

        errors.append(
            ValidationErrorItem(
                field=field_path,
                message=_translate_error(error),
                input=error.get("input"),
            )
        )

    return JSONResponse(
        status_code=422,
        content=ValidationErrorResponse(errors=errors).model_dump(),
    )


def _translate_error(error: dict) -> str:
    """
    Переводит технические коды ошибок Pydantic в человекочитаемые сообщения.
    В реальном проекте это можно вынести в словарь или i18n-файл.
    """
    error_type = error.get("type", "")
    ctx = error.get("ctx", {})

    translations = {
        "greater_than": lambda: f"Должно быть больше {ctx.get('gt')}",
        "string_too_short": lambda: f"Минимальная длина: {ctx.get('min_length')} символов",
        "string_too_long": lambda: f"Максимальная длина: {ctx.get('max_length')} символов",
        "value_error": lambda: error.get("msg", "Некорректное значение"),
        "missing": lambda: "Обязательное поле отсутствует",
        "string_type": lambda: "Ожидается строка",
        "int_type": lambda: "Ожидается целое число",
        "value_error.email": lambda: "Некорректный формат email",
    }

    translator = translations.get(error_type)
    if translator:
        return translator()

    # Фолбэк: возвращаем сообщение Pydantic как есть
    return error.get("msg", "Ошибка валидации")


# ═══════════════════════════════════════════════════════════════════════════════
# IN-MEMORY ХРАНИЛИЩЕ
# ═══════════════════════════════════════════════════════════════════════════════

users_db: dict[int, dict] = {}
next_id: int = 1


# ═══════════════════════════════════════════════════════════════════════════════
# ЭНДПОИНТЫ
# ═══════════════════════════════════════════════════════════════════════════════

@app.post(
    "/register",
    response_model=UserOut,
    status_code=201,
    summary="Регистрация пользователя",
    responses={422: {"model": ValidationErrorResponse}},
)
def register_user(user: User):
    """
    Принимает JSON с данными пользователя, валидирует через Pydantic.

    Пример корректного запроса:
      POST /register
      {"username": "john", "age": 25, "email": "john@example.com", "password": "secret123"}

    При ошибке валидации вернёт 422 с подробным описанием каждой ошибки.
    """
    global next_id
    user_id = next_id
    next_id += 1

    # Сохраняем всё кроме пароля
    users_db[user_id] = {
        "username": user.username,
        "age": user.age,
        "email": user.email,
        "phone": user.phone,
    }

    return UserOut(id=user_id, **users_db[user_id])


@app.get("/users/{user_id}", response_model=UserOut, summary="Получить пользователя")
def get_user(user_id: int):
    if user_id not in users_db:
        return JSONResponse(status_code=404, content={"error_code": "NOT_FOUND", "message": "Пользователь не найден"})
    return UserOut(id=user_id, **users_db[user_id])
