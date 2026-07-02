"""
企业模型（Enterprise）

B2B 系统中的核心组织实体，每个企业有明确的类型（采购商/供应商/平台方）。
一个企业下可以拥有多个用户（采购员、管理员等）。
"""

import enum
from typing import List

from sqlalchemy import String, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, SoftDeleteMixin


# ==================== 企业类型枚举 ====================
class EnterpriseType(str, enum.Enum):
    """
    企业类型枚举

    B2B 系统中的三种核心角色：
    - BUYER:    采购商 — 发布采购需求、下单购买
    - SUPPLIER: 供应商 — 提供商品、响应采购需求
    - PLATFORM: 平台方 — 系统运营与管理
    """
    BUYER = "buyer"
    SUPPLIER = "supplier"
    PLATFORM = "platform"


# ==================== 企业模型 ====================
class Enterprise(TimestampMixin, SoftDeleteMixin, Base):
    """
    企业表

    Attributes:
        id:                  主键（自增）
        name:                企业名称（唯一）
        credit_code:         统一社会信用代码（唯一，18位）
        enterprise_type:     企业类型（枚举，数据库存储为 VARCHAR）
        contact_phone:       联系电话（可选）
        address:             企业地址（可选）
        description:         企业简介（可选）
    """

    __tablename__ = "enterprises"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="企业ID",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        comment="企业名称",
    )
    credit_code: Mapped[str] = mapped_column(
        String(18),
        unique=True,
        nullable=False,
        comment="统一社会信用代码（18位）",
    )
    enterprise_type: Mapped[EnterpriseType] = mapped_column(
        SAEnum(EnterpriseType, values_callable=lambda e: [x.value for x in e]),
        nullable=False,
        comment="企业类型: buyer=采购商, supplier=供应商, platform=平台方",
    )
    contact_phone: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        comment="联系电话",
    )
    address: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="企业地址",
    )
    description: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        comment="企业简介",
    )

    # ==================== 关系 ====================
    # 企业 → 用户（一对多）
    users: Mapped[List["User"]] = relationship(
        "User",
        back_populates="enterprise",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Enterprise(id={self.id}, name={self.name}, type={self.enterprise_type.value})>"
