from app.db.base import Base, TimestampMixin
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, String, Boolean, text, DateTime, Enum as SAEnum

from enum import Enum

class PermissionType(Enum):
    MODULE = "module"
    PAGE = "page"
    API = "api"

class Permission(Base, TimestampMixin):
    __tablename__ = "permissions"
    __table_args__ = {"mysql_charset": "utf8mb4", "comment": "知识库权限"}
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    parent_id: Mapped[int | None] = mapped_column(Integer, nullable=True, default=None, comment="父权限ID, 为空表示模块权限")
    name: Mapped[str] = mapped_column(String(32), nullable=False, comment="权限名称")
    type: Mapped[PermissionType] = mapped_column(
            # Enum(PermissionType, values_callable=lambda x: [e.value for e in x]),
            SAEnum(PermissionType),
            default=PermissionType.MODULE,
            nullable=False,
            comment="权限类型"
        )
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, comment="权限编码")
    description: Mapped[str | None] = mapped_column(String(255), nullable=True, default=None, comment="权限描述")
