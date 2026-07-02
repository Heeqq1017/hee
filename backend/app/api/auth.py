"""
认证路由模块

提供用户登录、注册和身份查询接口。
所有路由前缀为 /api/auth。
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import hash_password, verify_password, create_access_token
from app.models.enterprise import Enterprise
from app.models.user import User
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    RegisterRequest,
    RegisterResponse,
)
from app.schemas.user import UserResponse
from app.api.deps import get_current_active_user

router = APIRouter()


# ==================== 登录 ====================
@router.post("/login", response_model=TokenResponse, summary="用户登录")
async def login(
    request: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    用户登录接口

    验证邮箱和密码，成功后返回 JWT Access Token 及用户基本信息。
    Token 通过 Authorization: Bearer <token> 方式携带在后续请求头中。
    """

    # --- 查询用户（通过邮箱） ---
    result = await db.execute(select(User).where(User.email == request.email))
    user = result.scalar_one_or_none()

    # --- 校验凭据 ---
    if user is None or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="邮箱或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该账号已被停用，请联系管理员",
        )

    # --- 生成 Token ---
    # 将企业类型等关键信息嵌入 Token，减少后续请求的数据库查询
    token = create_access_token(
        subject=user.id,
        extra_claims={
            "enterprise_id": user.enterprise_id,
            "enterprise_type": user.enterprise_type,
        },
    )

    return TokenResponse(
        access_token=token,
        user_id=user.id,
        user_name=user.full_name,
        enterprise_id=user.enterprise_id,
        enterprise_type=user.enterprise_type or "",
    )


# ==================== 注册 ====================
@router.post(
    "/register",
    response_model=RegisterResponse,
    summary="企业注册",
    description="同时创建企业和首个管理员用户（开发/演示用，生产环境应增加审核流程）",
)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    企业注册接口

    一步完成：创建企业 → 创建该企业下的首个管理员用户。
    适用于开发调试和演示环境；生产环境中通常需要平台管理员审核。
    """

    # --- 检查企业名称是否已存在 ---
    existing = await db.execute(
        select(Enterprise).where(Enterprise.name == request.enterprise_name)
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"企业名称「{request.enterprise_name}」已被注册",
        )

    # --- 检查邮箱是否已存在 ---
    existing_email = await db.execute(
        select(User).where(User.email == request.user_email)
    )
    if existing_email.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"邮箱「{request.user_email}」已被注册",
        )

    # --- 创建企业 ---
    enterprise = Enterprise(
        name=request.enterprise_name,
        credit_code=request.credit_code,
        enterprise_type=request.enterprise_type,
    )
    db.add(enterprise)
    await db.flush()  # flush 以获取自增 ID，但不提交事务

    # --- 创建管理员用户 ---
    admin_user = User(
        email=request.user_email,
        hashed_password=hash_password(request.user_password),
        full_name=request.user_name,
        enterprise_id=enterprise.id,
        is_active=True,
    )
    db.add(admin_user)
    # 无需手动 commit，get_db 依赖会在请求结束时自动 commit

    return RegisterResponse(
        message="注册成功",
        enterprise_id=enterprise.id,
        user_id=admin_user.id,
    )


# ==================== 获取当前用户信息 ====================
@router.get("/me", response_model=UserResponse, summary="获取当前用户信息")
async def get_me(
    current_user: User = Depends(get_current_active_user),
):
    """
    获取当前已登录用户的详细信息

    需要在请求头中携带有效的 JWT Token：
    Authorization: Bearer <token>
    """
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        is_active=current_user.is_active,
        enterprise_id=current_user.enterprise_id,
        enterprise_name=current_user.enterprise.name if current_user.enterprise else None,
        enterprise_type=current_user.enterprise_type,
        created_at=current_user.created_at,
    )
