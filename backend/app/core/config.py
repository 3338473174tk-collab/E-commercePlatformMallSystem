"""应用配置模块 - 统一管理环境变量与运行配置。"""
import os
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """应用全局配置，通过环境变量覆盖默认值。"""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # 应用基本信息
    APP_NAME: str = "全栈电商平台"
    APP_ENV: str = "development"
    API_PREFIX: str = "/api"
    DEBUG: bool = True

    # 数据库配置（默认 SQLite，便于无 MySQL 环境直接运行）
    DB_TYPE: str = "sqlite"  # sqlite | mysql
    SQLITE_PATH: str = "./ecommerce.db"
    MYSQL_HOST: str = "127.0.0.1"
    MYSQL_PORT: int = 3306
    MYSQL_DATABASE: str = "ecommerce"
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = "password"

    # Redis 配置
    REDIS_HOST: str = "127.0.0.1"
    REDIS_PORT: int = 6379
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    # Elasticsearch 配置
    ES_HOSTS: str = "http://127.0.0.1:9200"

    # JWT 配置
    JWT_SECRET_KEY: str = "change_me_in_production_please_use_a_long_random_string"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 1440  # 24 小时

    # CORS
    CORS_ORIGINS: str = "*"

    # 分页默认
    DEFAULT_PAGE_SIZE: int = 10
    MAX_PAGE_SIZE: int = 100

    # 超级管理员默认账号（初始化时创建）
    SUPER_ADMIN_USERNAME: str = "admin"
    SUPER_ADMIN_PASSWORD: str = "admin123456"
    SUPER_ADMIN_PHONE: str = "13800000000"

    @property
    def database_url(self) -> str:
        """根据 DB_TYPE 拼装数据库连接 URL。"""
        if self.DB_TYPE.lower() == "mysql":
            return (
                f"mysql+pymysql://{self.MYSQL_USER}:{self.MYSQL_PASSWORD}"
                f"@{self.MYSQL_HOST}:{self.MYSQL_PORT}/{self.MYSQL_DATABASE}"
                "?charset=utf8mb4"
            )
        # 默认 SQLite
        abs_path = os.path.abspath(self.SQLITE_PATH)
        return f"sqlite:///{abs_path}"

    @property
    def cors_origin_list(self) -> list[str]:
        """解析 CORS 允许来源列表。"""
        if self.CORS_ORIGINS == "*":
            return ["*"]
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    """获取单例配置对象。"""
    return Settings()


settings = get_settings()
