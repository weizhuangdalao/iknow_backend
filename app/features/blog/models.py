from __future__ import annotations   
import uuid
from app.db.base import Base, TimestampMixin
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, text
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.mysql import MEDIUMTEXT
from datetime import datetime, timedelta

class Blogs(Base, TimestampMixin):
    __tablename__ = "blogs"
    __table_args__ = {"mysql_charset": "utf8mb4", "comment": "博客表"}
    
    blog_id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4, comment="博客ID")
    title: Mapped[str] = mapped_column(String(255), comment="博客标题")
    summary: Mapped[str | None] = mapped_column(String(255), default=None, nullable=True, comment="博客摘要")
    content: Mapped[MEDIUMTEXT] = mapped_column(MEDIUMTEXT, comment="博客内容")
    type: Mapped[int | None] = mapped_column(Integer, default=None, nullable=True, comment="博客类型")
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, server_default=text("0"), comment="是否发布")
    published_at: Mapped[datetime | None] = mapped_column(DateTime, default=None, nullable=True, comment="发布时间")
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True,  comment="作者ID")



class BlogTags(Base, TimestampMixin):
    __tablename__ = "blog_tags"
    __table_args__ = {"mysql_charset": "utf8mb4", "comment": "博客标签表"}
    
    blog_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("blogs.blog_id"), primary_key=True, nullable=False, comment="博客ID")
    tag_id: Mapped[int] = mapped_column(Integer, ForeignKey("tags.id"), primary_key=True, nullable=False, comment="标签ID")