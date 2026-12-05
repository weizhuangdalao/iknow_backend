from __future__ import annotations   
from app.db.base import Base, TimestampMixin
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

class Tags(Base, TimestampMixin):
    __tablename__ = "tags"
    __table_args__ = {"mysql_charset": "utf8mb4", "comment": "标签表"}
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True, comment="标签ID")
    title: Mapped[str] = mapped_column(String(64), unique=True, comment="标签标题")
    sub_title: Mapped[str] = mapped_column(String(64), unique=True, comment="标签子标题")
    description: Mapped[str] = mapped_column(String(255), comment="标签描述")
