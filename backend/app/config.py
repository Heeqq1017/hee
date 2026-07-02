"""
配置管理模块

使用 pydantic-settings 统一管理应用配置，支持通过环境变量或 .env 文件加载。
所有敏感信息（数据库密码、API Key）均通过环境变量注入，不硬编码在代码中。
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    """应用全局配置"""

    # ==================== 应用基础配置 ====================
    app_name: str = Field(default="B2B智能采购协同平台", description="应用名称")
    app_version: str = Field(default="0.1.0", description="应用版本号")
    debug: bool = Field(default=False, description="调试模式开关，生产环境必须关闭")

    # ==================== 数据库配置（MySQL 异步） ====================
    # 异步驱动使用 aiomysql，连接串格式：mysql+aiomysql://user:pass@host:port/db
    db_host: str = Field(default="localhost", description="数据库主机地址")
    db_port: int = Field(default=3306, description="数据库端口")
    db_user: str = Field(default="root", description="数据库用户名")
    db_password: str = Field(default="", description="数据库密码")
    db_name: str = Field(default="b2b_ai_procurement", description="数据库名称")

    @property
    def async_database_url(self) -> str:
        """构建 MySQL 异步连接串（aiomysql 驱动）"""
        return (
            f"mysql+aiomysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            f"?charset=utf8mb4"
        )

    @property
    def sync_database_url(self) -> str:
        """构建 MySQL 同步连接串（用于 Alembic 迁移等场景）"""
        return (
            f"mysql+pymysql://{self.db_user}:{self.db_password}"
            f"@{self.db_host}:{self.db_port}/{self.db_name}"
            f"?charset=utf8mb4"
        )

    # ==================== AI 大模型配置（OpenAI 兼容接口） ====================
    ai_api_key: str = Field(default="", description="OpenAI 兼容接口的 API Key")
    ai_base_url: str = Field(
        default="https://api.openai.com/v1",
        description="OpenAI 兼容接口的基础地址（可替换为国内中转或自部署地址）",
    )
    ai_model: str = Field(default="gpt-4o", description="默认使用的模型名称")
    ai_max_tokens: int = Field(default=4096, description="单次请求最大 Token 数")
    ai_temperature: float = Field(default=0.7, description="生成温度，越低越确定")
    ai_timeout: int = Field(default=60, description="AI 接口请求超时时间（秒）")

    # ==================== JWT 鉴权配置 ====================
    jwt_secret_key: str = Field(
        default="change-me-in-production",
        description="JWT 签名密钥，生产环境必须替换为随机强密码",
    )
    jwt_algorithm: str = Field(default="HS256", description="JWT 签名算法")
    jwt_expire_minutes: int = Field(default=60 * 24, description="Token 有效期（分钟），默认24小时")

    # ==================== CORS 跨域配置 ====================
    cors_origins: list[str] = Field(
        default=["http://localhost:5173", "http://localhost:3000"],
        description="允许跨域的前端地址列表",
    )

    # ==================== pydantic-settings 配置 ====================
    model_config = SettingsConfigDict(
        env_file=".env",           # 从项目根目录的 .env 文件加载
        env_file_encoding="utf-8",
        case_sensitive=False,      # 环境变量不区分大小写
        extra="ignore",            # 忽略 .env 中未定义的额外字段
    )


# 全局单例：整个应用共享同一份配置实例
settings = Settings()
