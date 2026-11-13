"""users 接口的端到端契约测试：走完整 HTTP → 依赖 → service → MySQL 链路。"""

from __future__ import annotations

from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.features.users.models import User

BASE = "/api/v1/users"
PROBLEM = "application/problem+json"


async def create_user(client: AsyncClient, email: str, **overrides: Any) -> Any:
    payload: dict[str, Any] = {"email": email, "display_name": "测试用户", **overrides}
    resp = await client.post(BASE, json=payload)
    assert resp.status_code == 201, resp.text
    return resp.json()


async def test_create_returns_201_and_response_contract(client: AsyncClient) -> None:
    resp = await client.post(
        BASE, json={"email": "a1@example.com", "display_name": "张三", "bio": "简介"}
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["id"] > 0
    assert body["email"] == "a1@example.com"
    assert body["is_active"] is True
    assert body["created_at"] and body["updated_at"]
    # response_model 白名单：响应字段必须恰好等于契约，不多也不少。
    assert set(body) == {
        "id",
        "email",
        "display_name",
        "bio",
        "is_active",
        "created_at",
        "updated_at",
    }


async def test_create_duplicate_email_returns_409_problem(client: AsyncClient) -> None:
    payload = {"email": "dup@example.com", "display_name": "甲"}
    await client.post(BASE, json=payload)
    resp = await client.post(BASE, json=payload)
    assert resp.status_code == 409
    assert resp.headers["content-type"].startswith(PROBLEM)
    body = resp.json()
    assert body["status"] == 409
    assert body["title"] == "Resource conflict"
    assert body["type"] and body["detail"]


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "display_name": "x"},
        {"email": "a@example.com"},
        {"email": "a@example.com", "display_name": ""},
        {"email": "a@example.com", "display_name": "x", "typo_field": 1},
    ],
)
async def test_create_invalid_payload_returns_422_problem(
    client: AsyncClient, payload: dict[str, Any]
) -> None:
    resp = await client.post(BASE, json=payload)
    assert resp.status_code == 422
    assert resp.headers["content-type"].startswith(PROBLEM)
    body = resp.json()
    assert body["status"] == 422
    assert body["errors"] and "loc" in body["errors"][0]


async def test_list_users_pagination(client: AsyncClient) -> None:
    for i in range(3):
        await create_user(client, f"page{i}@example.com", display_name=f"用户{i}")

    first = await client.get(BASE, params={"page": 1, "page_size": 2})
    assert first.status_code == 200
    body = first.json()
    assert body["total"] == 3
    assert body["page"] == 1
    assert body["page_size"] == 2
    assert body["pages"] == 2
    assert len(body["items"]) == 2
    ids = [item["id"] for item in body["items"]]
    assert ids == sorted(ids, reverse=True), "必须有稳定排序，否则翻页会漏项或重复"

    second = await client.get(BASE, params={"page": 2, "page_size": 2})
    assert len(second.json()["items"]) == 1


@pytest.mark.parametrize(
    "params",
    [{"page": 0}, {"page_size": 101}, {"page_size": 0}, {"page": "abc"}],
)
async def test_invalid_page_params_returns_422(
    client: AsyncClient, params: dict[str, Any]
) -> None:
    resp = await client.get(BASE, params=params)
    assert resp.status_code == 422
    assert resp.headers["content-type"].startswith(PROBLEM)


async def test_get_user_200_404_and_invalid_path(client: AsyncClient) -> None:
    created = await create_user(client, "get@example.com")
    ok = await client.get(f"{BASE}/{created['id']}")
    assert ok.status_code == 200
    assert ok.json()["email"] == "get@example.com"

    missing = await client.get(f"{BASE}/999999")
    assert missing.status_code == 404
    assert missing.headers["content-type"].startswith(PROBLEM)
    assert missing.json()["status"] == 404

    invalid = await client.get(f"{BASE}/0")
    assert invalid.status_code == 422  # Path(ge=1) 在进路由前就拦掉


async def test_patch_only_updates_provided_fields(client: AsyncClient) -> None:
    created = await create_user(client, "patch@example.com", bio="原文")
    uid = created["id"]

    resp = await client.patch(f"{BASE}/{uid}", json={"display_name": "新名字"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["display_name"] == "新名字"
    assert body["email"] == "patch@example.com", "没传的字段不能被覆盖成默认值"
    assert body["bio"] == "原文"

    cleared = await client.patch(f"{BASE}/{uid}", json={"bio": None})
    assert cleared.status_code == 200
    assert cleared.json()["bio"] is None, "可空字段允许显式置 null"

    rejected = await client.patch(f"{BASE}/{uid}", json={"email": None})
    assert rejected.status_code == 422, "非空字段不允许显式置 null"


async def test_patch_email_conflict_returns_409(client: AsyncClient) -> None:
    first = await create_user(client, "c1@example.com")
    await create_user(client, "c2@example.com")
    resp = await client.patch(f"{BASE}/{first['id']}", json={"email": "c2@example.com"})
    assert resp.status_code == 409


async def test_delete_returns_204_then_404(client: AsyncClient) -> None:
    created = await create_user(client, "del@example.com")
    uid = created["id"]
    resp = await client.delete(f"{BASE}/{uid}")
    assert resp.status_code == 204
    assert resp.content == b""
    assert (await client.get(f"{BASE}/{uid}")).status_code == 404


async def test_every_case_starts_from_clean_table(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    # 上面的用例创建过很多用户；若事务回滚生效，这个用例看到的应该仍是 0 条。
    total = await db_session.scalar(select(func.count()).select_from(User))
    assert total == 0
