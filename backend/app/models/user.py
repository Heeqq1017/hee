"""
用户模型（User）

系统中的账户实体，每个用户隶属于一个企业。
通过 enterprise_id 外键关联企业表，通过 enterprise 关系获取企业类型以判断角色权限。
"""

from typing import Optional

from sqlalchemy import String, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, SoftDeleteMixin


class User(TimestampMixin, SoftDeleteMixin, Base):
    """
    用户表

    Attributes:
        id:             主键（自增）
        email:          邮箱（唯一，用作登录账号）
        hashed_password: 哈希后的密码（不存储明文）
        full_name:      用户姓名
        is_active:      是否激活（管理员可停用账号）
        enterprise_id:  所属企业ID（外键 → enterprises.id）
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        autoincrement=True,
        comment="用户ID",
    )
    email: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
        comment="邮箱（登录账号）",
    )
    hashed_password: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        comment="哈希密码",
    )
    full_name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="用户姓名",
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        comment="是否激活",
    )

    # ==================== 外键 ====================
    enterprise_id: Mapped[int] = mapped_column(
        ForeignKey("enterprises.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
        comment="所属企业ID",
    )

    # ==================== 关系 ====================
    # 用户 → 企业（多对一）
    enterprise: Mapped["Enterprise"] = relationship(
        "Enterprise",
        back_populates="users",
        lazy="selectin",
    )

    # ==================== 便捷属性 ====================
    @property
    def enterprise_type(self) -> Optional[str]:
        """获取用户所属企业的类型（便捷访问）"""
        if self.enterprise:
            return self.enterprise.enterprise_type.value
        return None

    def __repr__(self) -> str:
        return f"<User(id={self.id}, email={self.email}, enterprise_id={self.enterprise_id})>"
