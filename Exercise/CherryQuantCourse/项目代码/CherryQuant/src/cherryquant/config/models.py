"""CherryQuant 配置数据模型

所有配置采用 Pydantic v2 BaseModel，提供类型安全和运行时验证。

设计目标：
- 一个 CherryQuantSettings 聚合所有模块化配置（app/ai/ctp/mongo/data_source/prompts）。
- 配置来源由 settings.py 负责（TOML 文件优先级：用户目录 > 项目目录 > 默认值）。
- 模型层只负责 schema 与校验，不做 I/O。

约定：
- 可选字符串字段允许为空字符串，加载时会被规范化为 None。
- SecretStr 字段允许空字符串，加载时会被规范化为 None。
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


def _none_if_blank_str(v: object) -> str | None:
    if v is None:
        return None
    raw = str(v).strip()
    return raw if raw else None


def _none_if_blank_secret(v: object) -> SecretStr | None:
    if v is None:
        return None
    if isinstance(v, SecretStr):
        raw = v.get_secret_value()
    else:
        raw = str(v)
    raw = raw.strip()
    return SecretStr(raw) if raw else None

class Environment(StrEnum):
    DEVELOPMENT = "development"
    TESTING = "testing"
    STAGING = "staging"
    PRODUCTION = "production"

class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

class AIProvider(StrEnum):
    OPENAI = "openai"
    AZURE = "azure"
    ANTHROPIC = "anthropic"
    DEEPSEEK = "deepseek"
    QWEN = "qwen"
    CHATGLM = "chatglm"
    LOCAL = "local"

# 约束类型（更严格、更易读）
# Environment = Literal["development", "testing", "staging", "production"]
# LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
# AIProvider = Literal["openai", "azure", "anthropic", "local"]


class AppConfig(BaseModel):
    """应用基础配置"""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(default="CherryQuant", description="应用名称")
    version: str = Field(default="0.1.0", description="版本号")
    environment: Environment = Field(default=Environment.DEVELOPMENT, description="运行环境")
    log_level: LogLevel = Field(default=LogLevel.INFO, description="日志级别")

    @field_validator("name", "version", "environment", "log_level")
    @classmethod
    def _required_non_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Field cannot be empty")
        return v


class AIConfig(BaseModel):
    """AI 服务配置"""

    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: AIProvider = Field(default=AIProvider.OPENAI, description="AI 提供商")
    model: str = Field(default="gpt-4o", description="模型名称")
    api_key: SecretStr | None = Field(default=None, description="API 密钥")
    base_url: str | None = Field(default=None, description="可选自定义 API Base URL")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="采样温度")
    max_output_tokens: int | None = Field(default=None, gt=0, description="输出 token 上限")

    @field_validator("provider", "model")
    @classmethod
    def _required_non_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Field cannot be empty")
        return v

    @field_validator("api_key", mode="before")
    @classmethod
    def _normalize_api_key(cls, v: object) -> SecretStr | None:
        return _none_if_blank_secret(v)

    @field_validator("base_url", mode="before")
    @classmethod
    def _normalize_base_url(cls, v: object) -> str | None:
        normalized = _none_if_blank_str(v)
        if normalized is None:
            return None
        if not (normalized.startswith("http://") or normalized.startswith("https://")):
            raise ValueError("base_url must start with http:// or https://")
        return normalized


class CTPConfig(BaseModel):
    """CTP 交易配置（可选）"""

    model_config = ConfigDict(extra="forbid", frozen=True)

    broker_id: str = Field(..., description="期货公司代码")
    investor_id: str = Field(..., description="资金账号")
    password: SecretStr = Field(..., description="交易密码")
    app_id: str | None = Field(default=None, description="App ID")
    auth_code: str | None = Field(default=None, description="授权码")
    trade_front: str | None = Field(default=None, description="交易前置地址")
    market_front: str | None = Field(default=None, description="行情前置地址")

    @field_validator("broker_id", "investor_id")
    @classmethod
    def _required_non_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Field cannot be empty")
        return v

    @field_validator("password")
    @classmethod
    def _password_not_empty(cls, v: SecretStr) -> SecretStr:
        if not v.get_secret_value().strip():
            raise ValueError("password cannot be empty")
        return v

    @field_validator("app_id", "auth_code", "trade_front", "market_front", mode="before")
    @classmethod
    def _normalize_optional_str(cls, v: object) -> str | None:
        return _none_if_blank_str(v)


class MongoConfig(BaseModel):
    """MongoDB 配置"""

    model_config = ConfigDict(extra="forbid", frozen=True)

    uri: str = Field(default="mongodb://localhost:27017/cherryquant", description="MongoDB 连接串")
    db: str = Field(default="cherryquant", description="默认数据库名")

    @field_validator("uri")
    @classmethod
    def _uri_must_be_mongodb(cls, v: str) -> str:
        v = v.strip()
        if not (v.startswith("mongodb://") or v.startswith("mongodb+srv://")):
            raise ValueError("Mongo uri must start with mongodb:// or mongodb+srv://")
        return v

    @field_validator("db")
    @classmethod
    def _db_not_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("db must not be empty")
        return v


class TushareConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    token: SecretStr | None = Field(default=None, description="Tushare token")

    @field_validator("token", mode="before")
    @classmethod
    def _normalize_token(cls, v: object) -> SecretStr | None:
        return _none_if_blank_secret(v)


class GoldminerConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    app_id: str | None = Field(default=None, description="Goldminer app_id")
    app_secret: SecretStr | None = Field(default=None, description="Goldminer app_secret")

    @field_validator("app_id", mode="before")
    @classmethod
    def _normalize_app_id(cls, v: object) -> str | None:
        return _none_if_blank_str(v)

    @field_validator("app_secret", mode="before")
    @classmethod
    def _normalize_app_secret(cls, v: object) -> SecretStr | None:
        return _none_if_blank_secret(v)


class DataSourceConfig(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    tushare: TushareConfig = Field(default_factory=TushareConfig)
    goldminer: GoldminerConfig = Field(default_factory=GoldminerConfig)


class PromptExpert(BaseModel):
    """AI 专家/角色配置，用于 Prompt 管理。"""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: str = Field(..., description="专家名称/角色 ID")
    description: str | None = Field(default=None, description="用途说明")
    system_prompt: str = Field(..., description="系统级提示词")
    temperature: float | None = Field(default=None, ge=0.0, le=2.0, description="可选覆盖全局温度")
    model: str | None = Field(default=None, description="可选模型覆盖")
    max_output_tokens: int | None = Field(default=None, gt=0, description="可选输出 token 上限覆盖")

    @field_validator("name", "system_prompt")
    @classmethod
    def _required_non_empty(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Field cannot be empty")
        return v


class CherryQuantSettings(BaseModel):
    """全局配置：聚合所有子配置"""

    model_config = ConfigDict(extra="forbid", frozen=True)

    app: AppConfig = Field(default_factory=AppConfig)
    ai: AIConfig = Field(default_factory=AIConfig)
    ctp: CTPConfig | None = Field(default=None)
    mongo: MongoConfig = Field(default_factory=MongoConfig)
    data_source: DataSourceConfig = Field(default_factory=DataSourceConfig)
    prompts: list[PromptExpert] = Field(default_factory=list)
    prompts_dir: Path | None = Field(default=None)
