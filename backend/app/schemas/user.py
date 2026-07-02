"""
用户相关 Pydantic Schema

定义用户信息的输入/输出结构，确保 API 响应中不会泄露 hashed_password 等敏感字段。
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class UserBase(BaseModel):
    """用户基础字段（公共部分）"""
    email: EmailStr = Field(description="邮箱地址")
    full_name: str = Field(max_length=50, description="用户姓名")


class UserCreate(UserBase):
    """创建用户时的请求体"""
    password: str = Field(min_length=6, max_length=128, description="明文密码（≥6位）")
    enterprise_id: int = Field(description="所属企业ID")


class UserResponse(UserBase):
    """用户信息响应体（不包含密码）"""
    id: int = Field(description="用户ID")
    is_active: bool = Field(description="是否激活")
    enterprise_id: int = Field(description="所属企业ID")
    enterprise_name: str | None = Field(default=None, description="所属企业名称")
    enterprise_type: str | None = Field(default=None, description="企业类型")
    created_at: datetime = Field(description="创建时间")

    model_config = {"from_attributes": True}


class UserBrief(BaseModel):
    """用户简要信息（嵌套在列表等场景中使用）"""
    id: int
    email: str
    full_name: str
    enterprise_type: str | None = None

    model_config = {"from_attributes": True}
