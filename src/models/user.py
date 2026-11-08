from sqlalchemy import Column, Integer, String, DateTime, func, ForeignKey
from sqlalchemy.orm import DeclarativeBase, mapped_column, Mapped
from typing import Optional
from datetime import datetime


class Base(DeclarativeBase):
    pass

class User(Base):
    __tablename__ = "users"

    # __table_args__ = ()

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="用户ID")
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, comment="用户名")
    password: Mapped[str] = mapped_column(String(100), nullable=False, comment="密码")
    email: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, unique=True, comment="邮箱")
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, unique=True, comment="手机号")

    create_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now(), comment="创建时间")
    update_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now(), onupdate=func.now(), comment="更新时间")

class UserToken(Base):
    __tablename__ = "user_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True, comment="用户令牌ID")
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey(User.id), nullable=False, comment="用户ID")
    token: Mapped[str] = mapped_column(String(255), nullable=False, comment="用户令牌")
    expires_at: Mapped[datetime] = mapped_column(nullable=False, comment="过期时间")
    create_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now(), comment="创建时间")

    def __repr__(self):
        return f"<UserToken(id={self.id}, user_id={self.user_id}, token={self.token}, expires_at={self.expires_at})>"

