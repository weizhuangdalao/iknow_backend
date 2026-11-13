"""运维探针与生命周期测试。"""

from __future__ import annotations

import pytest
from httpx import AsyncClient

from app.main import app, lifespan

PROBLEM = "application/problem+json"


async def test_healthz(client: AsyncClient) -> None:
    resp = await client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


async def test_readyz(client: AsyncClient) -> None:
    # 这条会真的连一次数据库，验证整条异步链路可用。
    resp = await client.get("/readyz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ready"}


async def test_readyz_returns_503_problem_when_db_down(
    client: AsyncClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    async def fail() -> None:
        raise RuntimeError("db down")

    monkeypatch.setattr("app.main.check_database", fail)
    resp = await client.get("/readyz")
    assert resp.status_code == 503
    assert resp.headers["content-type"].startswith(PROBLEM)
    assert resp.json()["status"] == 503


async def test_lifespan_disposes_engine(monkeypatch: pytest.MonkeyPatch) -> None:
    disposed = False

    async def fake_dispose() -> None:
        nonlocal disposed
        disposed = True

    monkeypatch.setattr("app.main.dispose_engine", fake_dispose)
    async with lifespan(app):
        pass
    assert disposed is True
