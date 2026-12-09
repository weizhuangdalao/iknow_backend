"""应用配置：所有环境相关的可变值都集中在这里，代码里不出现字面量。

读取优先级（pydantic-settings）：环境变量 > .env 文件 > 字段默认值。
类比前端：.env / import.meta.env，但后端在「进程启动时」读取并做类型校验。
"""

from __future__ import annotations

from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    PROJECT_NAME: str = "iknow"
    ENVIRONMENT: Literal["dev", "test", "prod"] = "dev"

    # DATABASE_URL 优先级最高：给了完整 URL 就直接用，否则用下面分项拼接。
    DATABASE_URL: str | None = None
    DB_DRIVER: Literal["aiomysql"] = "aiomysql"
    DB_HOST: str = "127.0.0.1"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str = ""
    DB_NAME: str = "demo"
    # 生产默认关闭 SQL 日志：echo 会打印每条 SQL 及其参数，既慢又可能泄露数据。
    DB_ECHO: bool = False
    DB_POOL_SIZE: int = Field(default=10, ge=1)
    DB_MAX_OVERFLOW: int = Field(default=10, ge=0)
    DB_POOL_RECYCLE: int = 1800
    
    #redis
    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_USER: str = "default"
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0
    @property
    def redis_url(self) -> str:
        return f"redis://{self.REDIS_USER}:{self.REDIS_PASSWORD}@{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"
    
    #upload
    # 上传图片的地址
    UPLOAD_DIR: str = "http://127.0.0.1:8000"
    
    #jwt
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = ""
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_MINUTES: int = 1440

    @property
    def database_url(self) -> str:
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"mysql+{self.DB_DRIVER}://{self.DB_USER}:{self.DB_PASSWORD}"
            f"@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}?charset=utf8mb4"
        )


settings = Settings()
