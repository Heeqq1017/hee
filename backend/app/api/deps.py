"""
API 公共依赖注入

提供路由层共用的依赖函数：
- get_current_active_user: 从 JWT Token 中解析出当前登录用户，供所有需要鉴权的接口使用
"""

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.user import User

# OAuth2 密码模式：从 Authorization: Bearer <token> 中提取 Token
# tokenUrl 指向登录接口，供 Swagger UI 的 Authorize 按钮使用
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


async def get_current_active_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    获取当前已登录且激活的用户（核心鉴权依赖）

    工作流程：
    1. 从 Authorization Header 中提取 Bearer Token
    2. 解码 JWT，获取用户ID（sub 字段）
    3. 查询数据库获取用户对象
    4. 校验用户是否存在且已激活

    使用方式：
        @router.get("/protected")
        async def protected(current_user: User = Depends(get_current_active_user)):
            return {"user": current_user.full_name}

    Raises:
        401: Token 缺失、无效或已过期
        403: 用户已被停用
    """

    # --- 第一步：解析 Token ---
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="无效的认证凭据",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_access_token(token)
        user_id_str: str | None = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
        user_id = int(user_id_str)
    except (JWTError, ValueError):
        raise credentials_exception

    # --- 第二步：查询用户 ---
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()

    if user is None:
        raise credentials_exception

    # --- 第三步：校验激活状态 ---
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="该账号已被停用，请联系管理员",
        )

    return user
