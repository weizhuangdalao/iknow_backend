
from sqlalchemy import Integer, String, Boolean, text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class Role(Base, TimestampMixin):
    __tablename__ = "roles"
    __table_args__ = {"mysql_charset": "utf8mb4", "comment": "知识库角色"}
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    is_system: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, server_default=text("0"), comment="是否系统角色"
    )
    name: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, comment="角色名称")
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, comment="角色编码")
    description: Mapped[str | None] = mapped_column(String(255), nullable=True, default=None, comment="角色描述")
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True, server_default=text("1"), comment="是否激活"
    )


class RolePermission(Base, TimestampMixin):
    __tablename__ = "role_permissions"
    __table_args__ = {"mysql_charset": "utf8mb4", "comment": "知识库角色权限关联"}
    
    role_id: Mapped[int] = mapped_column(Integer, ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True, nullable=False, comment="角色ID")
    permission_id: Mapped[int] = mapped_column(Integer, ForeignKey("permissions.id", ondelete="RESTRICT"), primary_key=True, nullable=False, comment="权限ID")
    assigned_by: Mapped[int] = mapped_column(Integer, ForeignKey("users.id", ondelete="SET NULL" ), nullable=True, comment="分配人ID")