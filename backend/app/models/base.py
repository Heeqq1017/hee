"""
SQLAlchemy 声明基类与公共 Mixin

提供：
1. Base — 所有 ORM 模型的声明基类
2. TimestampMixin — 自动维护 created_at / updated_at 时间戳
3. SoftDeleteMixin — 软删除支持（is_deleted 标记 + deleted_at 时间）

所有业务模型都应继承 Base，并按需混入 Mixin。
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """
    SQLAlchemy 2.0 声明基类

    所有 ORM 模型必须继承此类。Alembic 迁移时也以此类为基准检测模型变更。
    """
    pass


class TimestampMixin:
    """
    时间戳 Mixin

    自动在 INSERT 时填充 created_at，在 UPDATE 时自动更新 updated_at。
    使用数据库服务端时间（func.now()），避免应用服务器时区不一致问题。
    """

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        comment="创建时间",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        comment="更新时间",
    )


class SoftDeleteMixin:
    """
    软删除 Mixin

    通过 is_deleted 标记实现逻辑删除，数据不会物理删除。
    查询时需注意手动过滤 is_deleted=False，或在服务层封装通用查询方法。
    """

    is_deleted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        comment="是否已删除（软删除标记）",
    )
    deleted_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
        default=None,
        comment="删除时间",
    )
