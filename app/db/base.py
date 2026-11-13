from datetime import datetime

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

# 必须在建表前定好：否则 Alembic 无法稳定识别匿名约束，会反复生成 drop/create
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)

class TimestampMixin:
    """为模型添加 created_at / updated_at 时间戳，由数据库自动管理。"""
    # MySQL 5.7 没有「带时区的 DATETIME」，写 timezone=True 会被静默降级。
    # 显式写成无时区类型，并约定：应用层一律用 UTC 写入、按 UTC 解释。
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        server_default=func.now(),
        nullable=False,
    )
    # onupdate 是 SQLAlchemy 在 UPDATE 语句里补 SET updated_at=now()，
    # 属于 ORM 行为而不是数据库 DDL，所以迁移脚本里不会出现这一项。
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=False),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

