"""
期货配置数据模型

使用 Pydantic BaseModel 替代 TypedDict，提供运行时验证和更好的类型安全。
"""

from pydantic import BaseModel, Field, field_validator


class TradingSession(BaseModel):
    """交易时段"""
    
    name: str = Field(..., description="时段名称，如 '夜盘'、'早盘'")
    start: str = Field(..., description="开始时间，格式 'HH:MM'")
    end: str = Field(..., description="结束时间，格式 'HH:MM'")
    crosses_midnight: bool = Field(default=False, description="是否跨午夜")

    @field_validator("start", "end")
    @classmethod
    def validate_time_format(cls, v: str) -> str:
        """验证时间格式"""
        try:
            parts = v.split(":")
            if len(parts) != 2:
                raise ValueError
            hour, minute = int(parts[0]), int(parts[1])
            if not (0 <= hour < 24 and 0 <= minute < 60):
                raise ValueError
        except (ValueError, AttributeError):
            raise ValueError(f"Invalid time format: {v}. Expected 'HH:MM'")
        return v


class TradingHoursTemplate(BaseModel):
    """交易时间模板"""
    
    description: str = Field(..., description="模板描述")
    sessions: list[TradingSession] = Field(..., description="交易时段列表")

    @field_validator("sessions")
    @classmethod
    def validate_sessions_not_empty(cls, v: list[TradingSession]) -> list[TradingSession]:
        if not v:
            raise ValueError("sessions cannot be empty")
        return v


class ProductInfo(BaseModel):
    """品种基础信息"""
    
    name: str = Field(..., description="品种中文名称")
    trading_hours: str = Field(..., description="交易时间模板 key")


class ProductDetail(BaseModel):
    """品种详细信息"""
    
    multiplier: int | None = Field(default=None, description="合约乘数")
    min_tick: float | None = Field(default=None, description="最小变动价位")
    long_margin_rate: float | None = Field(default=None, description="多头保证金率")
    short_margin_rate: float | None = Field(default=None, description="空头保证金率")
    long_margin_per_lot: float | None = Field(default=None, description="多头每手保证金")
    short_margin_per_lot: float | None = Field(default=None, description="空头每手保证金")
    open_fee_rate: float | None = Field(default=None, description="开仓手续费率")
    open_fee_per_lot: float | None = Field(default=None, description="开仓每手手续费")
    close_fee_rate: float | None = Field(default=None, description="平仓手续费率")
    close_fee_per_lot: float | None = Field(default=None, description="平仓每手手续费")
    close_today_fee_rate: float | None = Field(default=None, description="平今手续费率")
    close_today_fee_per_lot: float | None = Field(default=None, description="平今每手手续费")
    last_settlement_price: float | None = Field(default=None, description="昨结算价")
    last_close_price: float | None = Field(default=None, description="昨收盘价")
    latest_price: float | None = Field(default=None, description="最新价")
    volume: int | None = Field(default=None, description="成交量")
    open_interest: int | None = Field(default=None, description="持仓量")
    update_time: str | None = Field(default=None, description="更新时间")


class ExchangeInfo(BaseModel):
    """交易所信息"""
    
    name: str = Field(..., description="交易所中文名称")
    tushare_suffix: str = Field(..., description="Tushare 数据源后缀")
    product_case: str = Field(..., description="品种代码大小写规则: 'upper' 或 'lower'")
    year_format: str = Field(..., description="年份格式: '2digit' 或 '4digit'")
    products: dict[str, ProductInfo] = Field(default_factory=dict, description="品种基础信息")
    detailed_products: dict[str, ProductDetail] = Field(default_factory=dict, description="品种详细信息")

    @field_validator("product_case")
    @classmethod
    def validate_product_case(cls, v: str) -> str:
        if v not in {"upper", "lower"}:
            raise ValueError("product_case must be 'upper' or 'lower'")
        return v

    @field_validator("year_format")
    @classmethod
    def validate_year_format(cls, v: str) -> str:
        # 支持多种格式：2digit, 3digit, 4digit, 2_digit, 3_digit, 4_digit
        valid_formats = {"2digit", "3digit", "4digit", "2_digit", "3_digit", "4_digit"}
        if v not in valid_formats:
            raise ValueError(f"year_format must be one of {valid_formats}")
        return v


class FuturesConfig(BaseModel):
    """期货配置根模型"""
    
    trading_hours: dict[str, TradingHoursTemplate] = Field(
        default_factory=dict,
        description="交易时间模板字典"
    )
    exchanges: dict[str, ExchangeInfo] = Field(
        default_factory=dict,
        description="交易所信息字典"
    )

    @field_validator("trading_hours")
    @classmethod
    def validate_trading_hours(cls, v: dict[str, TradingHoursTemplate]) -> dict[str, TradingHoursTemplate]:
        if not v:
            raise ValueError("trading_hours cannot be empty")
        return v

    @field_validator("exchanges")
    @classmethod
    def validate_exchanges(cls, v: dict[str, ExchangeInfo]) -> dict[str, ExchangeInfo]:
        if not v:
            raise ValueError("exchanges cannot be empty")
        return v


class ContractInfo(BaseModel):
    """合约解析结果"""
    
    product: str = Field(..., description="品种代码")
    year: int = Field(..., description="年份（特殊合约为0）")
    month: int = Field(..., description="月份（特殊合约为0）")
    exchange: str = Field(..., description="交易所代码")
    name: str = Field(..., description="品种中文名称")
    full_code: str = Field(..., description="完整合约代码")
    contract_month: str = Field(..., description="合约月份字符串")
    trading_hours: str = Field(..., description="交易时间模板 key")
