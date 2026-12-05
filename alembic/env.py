"""Alembic 异步迁移环境。

核心机制：autogenerate 会对比「Base.metadata 里的模型」和「数据库现状」，
而模型只有在被 import 之后才会注册进 metadata。
所以每新增一个模型文件，都要在这里（或集中注册处）import 一次，
否则 Alembic 会以为「没有这张表 / 该删这张表」。
"""

from __future__ import annotations

import asyncio
from logging.config import fileConfig

from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

from alembic import context
from app.core.config import settings
from app.db.base import Base
from app.features.users.models import User  # noqa: F401  仅用于注册 metadata
from app.features.role.models import Role  # noqa: F401  仅用于注册 metadata
from app.features.permissions.models import Permission  # noqa: F401  仅用于注册 metadata
from app.features.blog.models import Blogs  # noqa: F401  仅用于注册 metadata
from app.features.tags.models import Tags  # noqa: F401  仅用于注册 metadata



config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# alembic.ini 里不放明文连接串（它会进版本库），统一从 .env / 环境变量读。
# ConfigParser 把 % 当插值符，URL 中 %xx 形式的转义要写成 %%。
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """离线模式：不连库，只把迁移脚本渲染成 SQL（用于 DBA 审阅）。"""
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    """把异步连接「降级」成同步连接交给 Alembic。

    Alembic 的迁移 API 是同步的；run_sync 会在线程池里跑这段同步代码，
    但共用同一个底层 DBAPI 连接和事务，所以 rollback 语义仍然一致。
    """
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,  # 列类型变化也要 diff 出来
        compare_server_default=True,  # server_default 变化也要 diff 出来
    )
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    connectable = async_engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,  # 迁移是一次性任务，不需要连接池
    )
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


def run_migrations_online() -> None:
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
