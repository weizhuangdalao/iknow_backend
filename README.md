# 我的知识库网站后台

基于 FastAPI + MySQL(aiomysql) + SQLAlchemy 2 async 的知识库后台，使用 uv 管理环境。

## 快速开始

```bash
uv sync                        # 安装依赖（含 dev 工具组）
cp .env.example .env           # 按实际环境填写连接信息，.env 不进版本库
uv run alembic upgrade head    # 建表：第一次拉项目 / 每次拉到新迁移后执行
uv run fastapi dev             # 启动，文档地址 http://127.0.0.1:8000/docs
```

> Windows 上 `uv` 若不在 PATH，可用 `~/.local/bin/uv.exe`；也可以直接用 `.venv/Scripts/` 下的 `ruff.exe`、`mypy.exe`、`python.exe -m pytest`。

## 目录结构

```
app/
  main.py                 ASGI 入口：lifespan、错误契约、/healthz、/readyz
  core/config.py          配置（环境变量 / .env / 默认值）
  core/errors.py          problem+json 统一错误契约 + 全局异常处理器
  db/base.py              DeclarativeBase、命名约定、时间戳 Mixin
  db/session.py           全局 Engine、SessionFactory、请求级 get_session
  api/v1/api.py           路由聚合
  features/users/
    models.py             ORM 表结构（内部实现）
    schemas.py            Pydantic 契约、分页参数、分页信封
    service.py            业务规则 + 领域异常 + 显式 commit
    router.py             HTTP 契约：状态码、response_model、依赖注入
alembic/                  数据库迁移（env.py 异步，versions/ 版本脚本）
tests/                    conftest.py 事务回滚 + 三层测试
```

## 接口清单

| 方法 | 路径 | 状态码 | 说明 |
|---|---|---|---|
| GET | `/healthz` | 200 | 存活探针，不查库 |
| GET | `/readyz` | 200 / 503 | 就绪探针，真的查一次库 |
| POST | `/api/v1/users` | 201 / 409 / 422 | 创建用户 |
| GET | `/api/v1/users` | 200 / 422 | 分页列表，`?page=1&page_size=20` |
| GET | `/api/v1/users/{id}` | 200 / 404 / 422 | 详情 |
| PATCH | `/api/v1/users/{id}` | 200 / 404 / 409 / 422 | 局部更新 |
| DELETE | `/api/v1/users/{id}` | 204 / 404 | 删除 |

所有错误响应统一为 `application/problem+json`：`type` / `title` / `status` / `detail` / `errors`。

## 验收三件套

```bash
uv run ruff check app alembic tests     # 静态检查（类 ESLint）
uv run mypy app tests alembic           # 严格类型检查（类 tsc --strict）
uv run pytest                           # 33 用例 + 覆盖率门禁 >= 80%
```

## 改数据库表时的标准流程

1. 改 `app/features/users/models.py`（或其它模型文件）。
2. 新增模型后，确认 `alembic/env.py` 里 import 过它——autogenerate 靠 `Base.metadata`，没 import 就检测不到。
3. `uv run alembic revision --autogenerate -m "描述"`。
4. **人工审阅** `alembic/versions/` 下生成的脚本，再 `uv run alembic upgrade head`。
5. 跑一遍验收三件套。

## 测试是怎么做到「用真库又不脏库」的

- `ASGITransport`：请求直接打进 ASGI app，不开端口、不走 TCP。
- `dependency_overrides`：把 `get_session` 换成测试事务里的 Session。
- `join_transaction_mode="create_savepoint"`：业务代码的 `commit()` 只释放 savepoint，用例结束整体 `rollback()`。
- 测试会话共用一个事件循环（`pyproject.toml` 的 `asyncio_default_*_loop_scope = "session"`），因为全局连接池与事件循环绑定，每个用例换 loop 会导致连接失效。

## 关键约定

- 时间字段是无时区的 `DATETIME`，应用层统一按 UTC 解释（MySQL 5.7 没有带时区类型）。
- `service` 显式 `commit()`；`get_session` 只负责借出、归还、异常回滚。
- PATCH 一律用 `model_dump(exclude_unset=True)`，区分「没传」和「显式传 null」。
- 列表接口必须先定分页契约，且 `order_by` 要有稳定排序。
- 鉴权尚未实现。将来加 JWT/RBAC 时，权限要作为 `Depends` 挂在路由组上——`include_router` 不会继承父级依赖。
