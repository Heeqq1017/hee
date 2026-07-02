"""
询价请求模型（RfqRequest）

RFQ = Request For Quotation（询价单），是 B2B 采购的核心业务实体。
本模块定义询价请求的数据结构，支持 AI 解析后的结构化数据存储。
"""

import enum
from datetime import datetime

from sqlalchemy import Text, JSON, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, SoftDeleteMixin


# ==================== 询价单状态枚举 ====================
class RfqStatus(str, enum.Enum):
    """
    询价单生命周期状态

    - DRAFT:     草稿 — AI 刚解析完成，用户可继续编辑
    - PUBLISHED: 已发布 — 正式对外发布，等待供应商报价
    - CLOSED:    已关闭 — 采购完成或手动关闭
    """
    DRAFT = "draft"
    PUBLISHED = "published"
    CLOSED = "closed"


# ==================== 询价请求模型 ====================
class RfqRequest(TimestampMixin, SoftDeleteMixin, Base):
    """
    询价请求表

    记录从非结构化文本到结构化采购需求的完整转换过程。

    Attributes:
        id:              主键（自增）
        buyer_id:        采购商用户ID（外键 → users.id）
        raw_content:     用户输入的原始非结构化文本
        structured_data: AI 解析后的结构化 JSON 数据
        status:          询价单状态（枚举）
    """

    __tablename__ = "rfq_requests"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="询价单ID",
    )

    # --- 外键：关联采购商用户 ---
    buyer_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="采购商用户ID",
    )

    # --- 原始文本 ---
    raw_content: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="用户输入的原始需求文本",
    )

    # --- AI 解析结果 ---
    # JSON 类型自动序列化为 MySQL JSON 列，支持直接存储 Python dict/list
    structured_data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        default=None,
        comment="AI解析后的结构化数据（JSON）",
    )

    # --- 状态 ---
    status: Mapped[RfqStatus] = mapped_column(
        SAEnum(RfqStatus, values_callable=lambda e: [x.value for x in e]),
        nullable=False,
        default=RfqStatus.DRAFT,
        comment="询价单状态: draft=草稿, published=已发布, closed=已关闭",
    )

    # ==================== 关系 ====================
    # 询价单 → 采购商用户（多对一）
    buyer: Mapped["User"] = relationship(
        "User",
        backref="rfq_requests",
        lazy="selectin",
    )

    # ==================== 便捷属性 ====================
    @property
    def product_name(self) -> str | None:
        """从结构化数据中快速获取品名"""
        if self.structured_data:
            return self.structured_data.get("product_name")
        return None

    @property
    def quantity(self) -> int | None:
        """从结构化数据中快速获取数量"""
        if self.structured_data:
            return self.structured_data.get("quantity")
        return None

    def __repr__(self) -> str:
        return (
            f"<RfqRequest(id={self.id}, buyer_id={self.buyer_id}, "
            f"status={self.status.value}, product={self.product_name})>"
        )
