"""
核心安全工具

封装密码哈希和 JWT Token 的生成/解析逻辑。
所有认证相关的安全操作统一在此模块处理。
"""

from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import settings


# ==================== 密码哈希 ====================
# bcrypt 是业界标准的密码哈希算法，自动加盐，抗彩虹表攻击
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    """
    将明文密码转换为哈希密码

    Args:
        password: 用户输入的明文密码

    Returns:
        bcrypt 哈希后的密码字符串
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证明文密码是否与哈希密码匹配

    Args:
        plain_password:  用户输入的明文密码
        hashed_password: 数据库中存储的哈希密码

    Returns:
        匹配返回 True，否则返回 False
    """
    return pwd_context.verify(plain_password, hashed_password)


# ==================== JWT Token ====================
def create_access_token(
    subject: int,
    extra_claims: dict | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """
    生成 JWT Access Token

    Args:
        subject:        Token 主体（通常为用户ID）
        extra_claims:   额外的 payload 字段（如 enterprise_id、enterprise_type）
        expires_delta:  自定义过期时间，为 None 时使用配置文件中的默认值

    Returns:
        编码后的 JWT 字符串
    """
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.jwt_expire_minutes))

    # 构建 payload
    payload: dict = {
        "sub": str(subject),                # 标准字段：主体（用户ID）
        "iat": now,                          # 标准字段：签发时间
        "exp": expire,                       # 标准字段：过期时间
    }

    # 合并额外声明（如 enterprise_id, enterprise_type）
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """
    解析并验证 JWT Token

    Args:
        token: JWT 字符串

    Returns:
        解析后的 payload 字典（包含 sub、exp 等字段）

    Raises:
        JWTError: Token 无效、已过期或签名不匹配时抛出
    """
    return jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
    )
