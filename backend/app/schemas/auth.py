"""
认证相关 Pydantic Schema

定义登录请求、Token 响应、注册请求等认证流程的数据结构。
"""

from pydantic import BaseModel, EmailStr, Field

from app.models.enterprise import EnterpriseType


# ==================== 登录 ====================
class LoginRequest(BaseModel):
    """登录请求体"""
    email: EmailStr = Field(description="用户邮箱")
    password: str = Field(description="明文密码")


class TokenResponse(BaseModel):
    """登录成功后的 Token 响应"""
    access_token: str = Field(description="JWT Access Token")
    token_type: str = Field(default="bearer", description="Token 类型，固定为 bearer")
    user_id: int = Field(description="当前用户ID")
    user_name: str = Field(description="当前用户姓名")
    enterprise_id: int = Field(description="所属企业ID")
    enterprise_type: str = Field(description="企业类型（buyer/supplier/platform）")


# ==================== 注册 ====================
class RegisterRequest(BaseModel):
    """注册请求体（同时创建企业和首个用户）"""
    enterprise_name: str = Field(max_length=100, description="企业名称")
    credit_code: str = Field(min_length=18, max_length=18, description="统一社会信用代码（18位）")
    enterprise_type: EnterpriseType = Field(description="企业类型")
    user_email: EmailStr = Field(description="管理员邮箱")
    user_password: str = Field(min_length=6, max_length=128, description="管理员密码（≥6位）")
    user_name: str = Field(max_length=50, description="管理员姓名")


class RegisterResponse(BaseModel):
    """注册成功响应"""
    message: str = Field(description="提示信息")
    enterprise_id: int = Field(description="创建的企业ID")
    user_id: int = Field(description="创建的用户ID")
