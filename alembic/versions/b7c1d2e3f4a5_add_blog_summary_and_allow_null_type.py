"""add blogs.summary and allow null type

博客实体加了 summary 字段、type 允许为空，但对应的表结构没跟上，
导致任何 select(Blogs) 都会报 1054 Unknown column 'blogs.summary'。

Revision ID: b7c1d2e3f4a5
Revises: 8124ad88efb8
Create Date: 2026-12-04 19:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "b7c1d2e3f4a5"
down_revision: Union[str, Sequence[str], None] = "8124ad88efb8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 与 models.Blogs.summary 对齐：可空，与 title 同长度
    op.add_column(
        "blogs",
        sa.Column("summary", sa.String(length=255), nullable=True, comment="博客摘要"),
    )
    # models 里 type 是 int | None，表却是 NOT NULL 且无默认值，
    # 不传 type 的创建请求会直接 1364 Field doesn't have a default value
    op.alter_column(
        "blogs",
        "type",
        existing_type=sa.Integer(),
        nullable=True,
        existing_nullable=False,
        existing_comment="博客类型",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column(
        "blogs",
        "type",
        existing_type=sa.Integer(),
        nullable=False,
        existing_nullable=True,
        existing_comment="博客类型",
    )
    op.drop_column("blogs", "summary")
