"""纯单元测试：不碰数据库，专门覆盖契约与边界计算。"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.errors import ConflictError, NotFoundError, problem_response
from app.features.users.models import User
from app.features.users.schemas import (
    Page,
    PageParams,
    UserCreate,
    UserRead,
    UserUpdate,
)


def test_database_url_composed_from_parts() -> None:
    cfg = Settings(
        DATABASE_URL=None,
        DB_USER="u",
        DB_PASSWORD="p",
        DB_HOST="db.host",
        DB_PORT=3307,
        DB_NAME="iknow",
    )
    assert cfg.database_url == "mysql+aiomysql://u:p@db.host:3307/iknow?charset=utf8mb4"


def test_explicit_database_url_wins() -> None:
    cfg = Settings(DATABASE_URL="mysql+aiomysql://override")
    assert cfg.database_url == "mysql+aiomysql://override"


def test_page_pages_math() -> None:
    assert Page[int](items=[], total=0, page=1, page_size=20).pages == 0
    assert Page[int](items=[1], total=21, page=1, page_size=20).pages == 2
    assert Page[int](items=[1], total=40, page=1, page_size=20).pages == 2


def test_page_params_offset() -> None:
    assert PageParams(page=1, page_size=20).offset == 0
    assert PageParams(page=3, page_size=10).offset == 20


def test_create_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        UserCreate.model_validate(
            {"email": "a@example.com", "display_name": "x", "unexpected": 1}
        )


def test_update_distinguishes_unset_from_null() -> None:
    only_name = UserUpdate(display_name="新名字")
    assert only_name.model_dump(exclude_unset=True) == {"display_name": "新名字"}
    assert UserUpdate(bio=None).model_dump(exclude_unset=True) == {"bio": None}
    with pytest.raises(ValidationError):
        UserUpdate(email=None)


def test_user_read_from_orm_attributes() -> None:
    now = datetime.now(UTC)
    orm_user = User(
        id=7,
        email="a@example.com",
        display_name="张三",
        bio=None,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    dto = UserRead.model_validate(orm_user)
    assert dto.id == 7
    assert dto.email == "a@example.com"
    dumped: dict[str, Any] = dto.model_dump()
    assert "password" not in dumped


def test_problem_response_shape() -> None:
    response = problem_response(409, "Resource conflict", "dup", errors=[{"loc": ["email"]}])
    assert response.status_code == 409
    assert response.media_type == "application/problem+json"
    body = json.loads(bytes(response.body))
    assert body["status"] == 409
    assert body["errors"] == [{"loc": ["email"]}]


def test_domain_error_status_codes() -> None:
    assert NotFoundError("x").status_code == 404
    assert ConflictError("x").status_code == 409
