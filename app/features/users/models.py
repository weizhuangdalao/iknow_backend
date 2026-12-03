"""ORM 模型：描述「数据库里长什么样」。

注意它和 schemas.py 的区别：
- models.py  = 数据库表结构（内部实现，永不做响应体）
- schemas.py = API 契约（对外输入 / 输出，决定前端拿到什么字段）
"""

from __future__ import annotations

from sqlalchemy import Boolean, Integer, String, text, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"
    __table_args__ = {"mysql_charset": "utf8mb4", "comment": "知识库用户"}

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # unique=True 会生成 uq_users_email（命名约定已在 Base 里固定），MySQL 用唯一索引实现。
    email: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
    user_name: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    password: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    nick_name: Mapped[str | None] = mapped_column(String(32), nullable=True)
    bio: Mapped[str | None] = mapped_column(String(512), nullable=True, default=None, comment="用户简介")
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("1")
    )

class UserRole(Base, TimestampMixin):
    __tablename__ = "user_roles"
    __table_args__ = (
        Index("ix_user_roles_role_id", "role_id"),
        {"mysql_charset": "utf8mb4", "comment": "用户角色关联"},
    )
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True, comment="用户ID")
    role_id: Mapped[int] = mapped_column(
        ForeignKey("roles.id", ondelete="RESTRICT"), primary_key=True, comment="角色ID")
    assigned_by: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, comment="分配人ID")