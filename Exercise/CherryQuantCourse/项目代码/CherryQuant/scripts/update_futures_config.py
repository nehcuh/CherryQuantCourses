#!/usr/bin/env python3
"""
期货数据字典更新脚本 (增强版)

该脚本从akshare获取期货交易手续费、保证金信息和交易时间数据，
并将这些信息整合到符合config/futures_config.toml格式的配置文件中。

功能:
1. 从akshare获取期货手续费和保证金数据
2. 从akshare文档实时解析期货交易时间信息
3. 将交易时间映射到预定义的模板
4. 在配置文件中记录杠杆率、手续费、合约乘数等详细信息
5. 更新futures_config.toml文件
6. 生成更新报告
"""

import os
from datetime import datetime
from typing import TypedDict

import akshare as ak
import pandas as pd
import requests
import toml

# 定义项目根目录
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_DIR = os.path.join(PROJECT_ROOT, "config")
CONFIG_FILE = os.path.join(CONFIG_DIR, "futures_config.toml")

# akshare文档URL
AKSHARE_FUTURES_DOC_URL = (
    "https://akshare.akfamily.xyz/_sources/data/futures/futures.md.txt"
)


# TypedDict definitions
class TradingSession(TypedDict, total=False):
    name: str
    start: str
    end: str
    crosses_midnight: bool


class TradingHoursTemplate(TypedDict):
    description: str
    sessions: list[TradingSession]


class ProductInfo(TypedDict):
    name: str
    trading_hours: str


class ProductDetail(TypedDict, total=False):
    multiplier: int
    min_tick: float
    long_margin_rate: float
    short_margin_rate: float
    long_margin_per_lot: float
    short_margin_per_lot: float
    open_fee_rate: float
    open_fee_per_lot: float
    close_fee_rate: float
    close_fee_per_lot: float
    close_today_fee_rate: float
    close_today_fee_per_lot: float
    last_settlement_price: float
    last_close_price: float
    latest_price: float
    volume: int
    open_interest: int
    update_time: str


class ExchangeInfo(TypedDict):
    name: str
    tushare_suffix: str
    product_case: str
    year_format: str
    products: dict[str, ProductInfo]
    detailed_products: dict[str, ProductDetail]


class FuturesConfig(TypedDict):
    trading_hours: dict[str, TradingHoursTemplate]
    exchanges: dict[str, ExchangeInfo]


def get_fees_data() -> pd.DataFrame:
    """
    从akshare获取期货手续费和保证金信息

    返回:
        pd.DataFrame: 包含期货手续费和保证金信息的DataFrame
    """
    print("正在获取期货手续费和保证金信息...")
    try:
        fees_df = ak.futures_fees_info()
        print(f"成功获取 {len(fees_df)} 条期货手续费和保证金记录")
        return fees_df
    except Exception as e:
        print(f"获取期货手续费和保证金信息失败: {e}")
        return pd.DataFrame()


def fetch_akshare_documentation() -> str:
    """
    获取akshare期货文档内容

    返回:
        str: 文档内容
    """
    print("正在获取akshare期货文档...")
    try:
        response = requests.get(AKSHARE_FUTURES_DOC_URL)
        response.raise_for_status()
        return response.text
    except Exception as e:
        print(f"获取akshare文档失败: {e}")
        return ""


def parse_trading_hours_from_doc() -> dict[str, dict[str, str]]:
    """
    从akshare文档中解析期货交易时间信息

    返回:
        dict[str, dict[str, str]]: 包含期货交易时间信息的字典
        格式: {交易所代码: {品种代码: 交易时间模板}}
    """
    doc_content = fetch_akshare_documentation()
    if not doc_content:
        print("无法获取akshare文档，使用默认交易时间配置")
        return get_default_trading_hours()

    # 提取期货交易时间表格部分
    trading_hours_start = doc_content.find("#### 期货交易时间")
    trading_hours_end = doc_content.find("#### 金融期货", trading_hours_start)

    if trading_hours_start == -1 or trading_hours_end == -1:
        print("未找到期货交易时间表格，使用默认配置")
        return get_default_trading_hours()

    trading_hours_text = doc_content[trading_hours_start:trading_hours_end]

    # 解析表格数据
    trading_hours = {}

    # 按行分割并处理表格
    lines = trading_hours_text.split("\n")

    # 找到表格开始行（表头后的第一个数据行）
    table_start = -1
    for i, line in enumerate(lines):
        if "| 交易所" in line and "| 交易所代码" in line:
            table_start = i + 2  # 跳过表头和分隔符
            break

    if table_start == -1:
        print("无法识别表格格式，使用默认配置")
        return get_default_trading_hours()

    # 解析数据行
    for i in range(table_start, len(lines)):
        line = lines[i].strip()
        if not line or not line.startswith("|") or line.startswith("|--"):
            continue

        # 分割表格列
        parts = [p.strip() for p in line.split("|") if p.strip()]
        if len(parts) < 7:
            continue

        exchange_code = parts[1].strip()
        _product_name = parts[2].strip()
        product_code = parts[3].strip()
        day_session = parts[5].strip()
        night_session = parts[6].strip()

        # 跳过空值
        if not exchange_code or not product_code:
            continue

        # 确定交易时间模板
        trading_hour_template = determine_trading_hours_template(
            day_session, night_session, exchange_code
        )

        # 添加到结果
        if exchange_code not in trading_hours:
            trading_hours[exchange_code] = {}

        trading_hours[exchange_code][product_code] = trading_hour_template

    print(
        f"从文档解析到 {sum(len(v) for v in trading_hours.values())} 个期货品种的交易时间"
    )
    return trading_hours


def determine_trading_hours_template(
    day_session: str, night_session: str, exchange_code: str
) -> str:
    """
    根据交易时间确定使用的模板

    参数:
        day_session: 日盘时间
        night_session: 夜盘时间
        exchange_code: 交易所代码

    返回:
        str: 交易时间模板名称
    """
    # 特殊处理中金所股指期货
    if (
        exchange_code == "CFFEX"
        and "09:30-11:30" in day_session
        and "13:00-15:00" in day_session
    ):
        return "cffex_stock_index"

    # 无夜盘
    if not night_session or night_session.strip() == "-":
        return "day_only"

    # 夜盘结束时间判断
    if "23:00" in night_session:
        return "day_and_night_23"
    elif "01:00" in night_session:
        return "day_and_night_01"
    elif "02:30" in night_session:
        return "day_and_night_0230"

    # 默认情况
    return "day_only"


def get_default_trading_hours() -> dict[str, dict[str, str]]:
    """
    获取默认交易时间配置（如果无法从文档解析）

    返回:
        dict[str, dict[str, str]]: 默认交易时间配置
    """
    # 默认配置作为后备方案
    return {
        "SHFE": {
            "rb": "day_and_night_23",  # 螺纹钢
            "hc": "day_and_night_23",  # 热轧卷板
            "bu": "day_and_night_23",  # 石油沥青
            "ru": "day_and_night_23",  # 天然橡胶
            "br": "day_and_night_23",  # 合成橡胶
            "fu": "day_and_night_23",  # 燃料油
            "sp": "day_and_night_23",  # 纸浆
            "cu": "day_and_night_01",  # 铜
            "al": "day_and_night_01",  # 铝
            "ao": "day_and_night_01",  # 氧化铝
            "pb": "day_and_night_01",  # 铅
            "zn": "day_and_night_01",  # 锌
            "sn": "day_and_night_01",  # 锡
            "ni": "day_and_night_01",  # 镍
            "ss": "day_and_night_01",  # 不锈钢
            "au": "day_and_night_0230",  # 黄金
            "ag": "day_and_night_0230",  # 白银
            "wr": "day_only",  # 线材
        },
        "CZCE": {
            "RM": "day_and_night_23",  # 菜粕
            "OI": "day_and_night_23",  # 菜籽油
            "CF": "day_and_night_23",  # 一号棉花
            "TA": "day_and_night_23",  # 精对苯二甲酸
            "PX": "day_and_night_23",  # 对二甲苯
            "SR": "day_and_night_23",  # 白砂糖
            "MA": "day_and_night_23",  # 甲醇
            "FG": "day_and_night_23",  # 玻璃
            "ZC": "day_and_night_23",  # 动力煤
            "CY": "day_and_night_23",  # 棉纱
            "SA": "day_and_night_23",  # 纯碱
            "SH": "day_and_night_23",  # 烧碱
            "PF": "day_and_night_23",  # 短纤
            "PR": "day_and_night_23",  # 瓶片
            "JR": "day_only",  # 粳稻
            "RS": "day_only",  # 菜籽
            "PM": "day_only",  # 普通小麦
            "WH": "day_only",  # 强麦
            "RI": "day_only",  # 早籼稻
            "LR": "day_only",  # 晚籼稻
            "SF": "day_only",  # 硅铁
            "SM": "day_only",  # 锰硅
            "AP": "day_only",  # 苹果
            "CJ": "day_only",  # 红枣
            "UR": "day_only",  # 尿素
            "PK": "day_only",  # 花生
        },
        "DCE": {
            "a": "day_and_night_23",  # 黄大豆1号
            "b": "day_and_night_23",  # 黄大豆2号
            "c": "day_and_night_23",  # 黄玉米
            "cs": "day_and_night_23",  # 玉米淀粉
            "m": "day_and_night_23",  # 豆粕
            "y": "day_and_night_23",  # 豆油
            "p": "day_and_night_23",  # 棕榈油
            "i": "day_and_night_23",  # 铁矿石
            "j": "day_and_night_23",  # 焦炭
            "jm": "day_and_night_23",  # 焦煤
            "l": "day_and_night_23",  # 聚乙烯
            "v": "day_and_night_23",  # 聚氯乙烯
            "pp": "day_and_night_23",  # 聚丙烯
            "eg": "day_and_night_23",  # 乙二醇
            "rr": "day_and_night_23",  # 粳米
            "eb": "day_and_night_23",  # 苯乙烯
            "pg": "day_and_night_23",  # 液化石油气
            "jd": "day_only",  # 鸡蛋
            "fb": "day_only",  # 纤维板
            "bb": "day_only",  # 胶合板
            "lh": "day_only",  # 生猪
            "lg": "day_only",  # 原木
        },
        "CFFEX": {
            "IF": "cffex_stock_index",  # 沪深300指数
            "IH": "cffex_stock_index",  # 上证50指数
            "IC": "cffex_stock_index",  # 中证500指数
            "IM": "cffex_stock_index",  # 中证1000指数
            "TS": "day_only",  # 2年期国债
            "TF": "day_only",  # 5年期国债
            "T": "day_only",  # 10年期国债
            "TL": "day_only",  # 30年期国债
        },
        "INE": {
            "nr": "day_and_night_23",  # 20号胶
            "lu": "day_and_night_23",  # 低硫燃料油
            "bc": "day_and_night_01",  # 国际铜
            "sc": "day_and_night_0230",  # 原油
            "ec": "day_only",  # 集运指数(欧线)
        },
        "GFEX": {
            "si": "day_only",  # 工业硅
            "lc": "day_only",  # 碳酸锂
            "ps": "day_only",  # 多晶硅
        },
    }


def load_existing_config() -> FuturesConfig:
    """
    加载现有的配置文件

    返回:
        FuturesConfig: 配置文件内容
    """
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            config = toml.load(f)  # type: ignore
        print(f"已加载现有配置文件: {CONFIG_FILE}")
        return config
    else:
        print(f"配置文件不存在，将创建新文件: {CONFIG_FILE}")
        # 创建基础配置结构
        config: FuturesConfig = {
            "trading_hours": {
                "day_only": {
                    "description": "仅日盘交易，无夜盘",
                    "sessions": [
                        {"name": "morning", "start": "09:00", "end": "11:30"},
                        {"name": "afternoon", "start": "13:30", "end": "15:00"},
                    ],
                },
                "cffex_stock_index": {
                    "description": "中金所股指期货专用时间",
                    "sessions": [
                        {"name": "morning", "start": "09:30", "end": "11:30"},
                        {"name": "afternoon", "start": "13:00", "end": "15:00"},
                    ],
                },
                "day_and_night_23": {
                    "description": "夜盘交易至23:00",
                    "sessions": [
                        {"name": "morning", "start": "09:00", "end": "11:30"},
                        {"name": "afternoon", "start": "13:30", "end": "15:00"},
                        {"name": "night", "start": "21:00", "end": "23:00"},
                    ],
                },
                "day_and_night_01": {
                    "description": "夜盘交易至次日01:00",
                    "sessions": [
                        {"name": "morning", "start": "09:00", "end": "11:30"},
                        {"name": "afternoon", "start": "13:30", "end": "15:00"},
                        {
                            "name": "night",
                            "start": "21:00",
                            "end": "01:00",
                            "crosses_midnight": True,
                        },
                    ],
                },
                "day_and_night_0230": {
                    "description": "夜盘交易至次日02:30",
                    "sessions": [
                        {"name": "morning", "start": "09:00", "end": "11:30"},
                        {"name": "afternoon", "start": "13:30", "end": "15:00"},
                        {
                            "name": "night",
                            "start": "21:00",
                            "end": "02:30",
                            "crosses_midnight": True,
                        },
                    ],
                },
            },
            "exchanges": {},
        }
        return config


def process_fees_data(
    fees_df: pd.DataFrame, trading_hours: dict[str, dict[str, str]]
) -> dict[str, ExchangeInfo]:
    """
    处理手续费数据，提取每个品种的详细信息

    参数:
        fees_df: 包含手续费信息的DataFrame
        trading_hours: 交易时间信息

    返回:
        dict[str, ExchangeInfo]: 处理后的交易所和品种信息
    """
    # 交易所代码映射
    exchange_mapping = {
        "CZCE": {
            "name": "郑州商品交易所",
            "tushare_suffix": ".ZCE",
            "product_case": "upper",
            "year_format": "3_digit",
        },
        "SHFE": {
            "name": "上海期货交易所",
            "tushare_suffix": ".SHF",
            "product_case": "lower",
            "year_format": "4_digit",
        },
        "DCE": {
            "name": "大连商品交易所",
            "tushare_suffix": ".DCE",
            "product_case": "lower",
            "year_format": "4_digit",
        },
        "CFFEX": {
            "name": "中国金融期货交易所",
            "tushare_suffix": ".CFX",
            "product_case": "upper",
            "year_format": "4_digit",
        },
        "INE": {
            "name": "上海国际能源交易中心",
            "tushare_suffix": ".INE",
            "product_case": "lower",
            "year_format": "4_digit",
        },
        "GFEX": {
            "name": "广州期货交易所",
            "tushare_suffix": ".GFE",
            "product_case": "lower",
            "year_format": "4_digit",
        },
    }

    # 初始化交易所配置
    exchanges = {}

    # 按交易所分组处理数据
    for exchange_code in fees_df["交易所"].unique():
        if exchange_code not in exchange_mapping:
            continue

        # 获取该交易所的基础信息
        exchange_info = exchange_mapping[exchange_code]

        # 创建交易所配置
        exchanges[exchange_code] = {
            "name": exchange_info["name"],
            "tushare_suffix": exchange_info["tushare_suffix"],
            "product_case": exchange_info["product_case"],
            "year_format": exchange_info["year_format"],
            "products": {},
        }

        # 获取该交易所的所有品种
        exchange_fees = fees_df[fees_df["交易所"].values == exchange_code]  # type: ignore

        # 处理每个品种
        for _, row in exchange_fees.iterrows():
            product_code = (
                str(row.iloc[row.index.get_loc("品种代码")])
                if not pd.isna(row.iloc[row.index.get_loc("品种代码")])
                else ""
            )
            _product_name = (
                str(row.iloc[row.index.get_loc("品种名称")])
                if not pd.isna(row.iloc[row.index.get_loc("品种名称")])
                else ""
            )

            # 跳过空值
            if not product_code or not _product_name:
                continue

            # 获取交易时间模板
            trading_hour_template = "day_only"  # 默认值
            if (
                exchange_code in trading_hours
                and product_code in trading_hours[exchange_code]
            ):
                trading_hour_template = trading_hours[exchange_code][product_code]

            # 提取基本信息
            product_details = {
                "name": _product_name,
                "trading_hours": trading_hour_template,
            }

            # 创建详细配置部分
            detailed_config: ProductDetail = {}

            # 只添加非空字段
            if not pd.isna(row.iloc[row.index.get_loc("合约乘数")]):
                detailed_config["multiplier"] = int(
                    row.iloc[row.index.get_loc("合约乘数")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("最小跳动")]):
                detailed_config["min_tick"] = float(
                    row.iloc[row.index.get_loc("最小跳动")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("做多保证金率")]):
                detailed_config["long_margin_rate"] = float(
                    row.iloc[row.index.get_loc("做多保证金率")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("做空保证金率")]):
                detailed_config["short_margin_rate"] = float(
                    row.iloc[row.index.get_loc("做空保证金率")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("做多保证金/手")]):
                detailed_config["long_margin_per_lot"] = float(
                    row.iloc[row.index.get_loc("做多保证金/手")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("做空保证金/手")]):
                detailed_config["short_margin_per_lot"] = float(
                    row.iloc[row.index.get_loc("做空保证金/手")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("开仓费率")]):
                detailed_config["open_fee_rate"] = float(
                    row.iloc[row.index.get_loc("开仓费率")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("开仓费用/手")]):
                detailed_config["open_fee_per_lot"] = float(
                    row.iloc[row.index.get_loc("开仓费用/手")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("平仓费率")]):
                detailed_config["close_fee_rate"] = float(
                    row.iloc[row.index.get_loc("平仓费率")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("平仓费用/手")]):
                detailed_config["close_fee_per_lot"] = float(
                    row.iloc[row.index.get_loc("平仓费用/手")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("平今费率")]):
                detailed_config["close_today_fee_rate"] = float(
                    row.iloc[row.index.get_loc("平今费率")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("平今费用/手")]):
                detailed_config["close_today_fee_per_lot"] = float(
                    row.iloc[row.index.get_loc("平今费用/手")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("上日结算价")]):
                detailed_config["last_settlement_price"] = float(
                    row.iloc[row.index.get_loc("上日结算价")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("上日收盘价")]):
                detailed_config["last_close_price"] = float(
                    row.iloc[row.index.get_loc("上日收盘价")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("最新价")]):
                detailed_config["latest_price"] = float(
                    row.iloc[row.index.get_loc("最新价")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("成交量")]):
                detailed_config["volume"] = int(row.iloc[row.index.get_loc("成交量")])
            if not pd.isna(row.iloc[row.index.get_loc("持仓量")]):
                detailed_config["open_interest"] = int(
                    row.iloc[row.index.get_loc("持仓量")]
                )
            if not pd.isna(row.iloc[row.index.get_loc("更新时间")]):
                detailed_config["update_time"] = str(
                    row.iloc[row.index.get_loc("更新时间")]
                )

            # 添加品种基本信息
            exchanges[exchange_code]["products"][product_code] = product_details

            # 创建详细配置存储结构
            if "detailed_products" not in exchanges[exchange_code]:
                exchanges[exchange_code]["detailed_products"] = {}

            # 添加详细信息
            exchanges[exchange_code]["detailed_products"][product_code] = (
                detailed_config
            )

    print("已处理手续费数据，提取了详细信息")
    return exchanges


def update_config(
    config: FuturesConfig, exchanges: dict[str, ExchangeInfo]
) -> FuturesConfig:
    """
    更新配置文件

    参数:
        config: 现有配置
        exchanges: 新的交易所信息

    返回:
        FuturesConfig: 更新后的配置
    """
    # 保留现有的交易时间配置
    if "trading_hours" not in config:
        config["trading_hours"] = {}

    # 更新交易所配置
    if "exchanges" not in config:
        config["exchanges"] = {}

    # 合并交易所配置
    for exchange_code, exchange_info in exchanges.items():
        config["exchanges"][exchange_code] = exchange_info

    print("已更新配置文件")
    return config


def save_config(config: FuturesConfig, output_file: str | None = None) -> None:
    """
    保存配置文件

    参数:
        config: 配置内容
        output_file: 输出文件路径，如果为None则使用默认路径
    """
    if output_file is None:
        output_file = CONFIG_FILE

    # 备份原始文件
    if os.path.exists(output_file):
        backup_file = f"{output_file}.bak"
        os.replace(output_file, backup_file)
        print(f"已备份原配置文件至: {backup_file}")

    # 保存新配置
    with open(output_file, "w", encoding="utf-8") as f:
        toml.dump(config, f)

    print(f"已保存配置文件至: {output_file}")


def generate_update_report(
    old_config: FuturesConfig, new_config: FuturesConfig, output_file: str | None = None
) -> None:
    """
    生成更新报告

    参数:
        old_config: 更新前的配置
        new_config: 更新后的配置
        output_file: 报告输出文件路径，如果为None则使用默认路径
    """
    if output_file is None:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_file = os.path.join(CONFIG_DIR, f"update_report_{timestamp}.txt")

    with open(output_file, "w", encoding="utf-8") as f:
        f.write("期货配置更新报告\n")
        f.write("=" * 50 + "\n")
        f.write(f"更新时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

        # 统计交易所和品种数量
        if "exchanges" in new_config:
            f.write("交易所和品种统计:\n")
            for exchange_code, exchange_info in new_config["exchanges"].items():
                exchange_name = exchange_info.get("name", "")
                product_count = len(exchange_info.get("products", {}))
                f.write(
                    f"  {exchange_code} ({exchange_name}): {product_count} 个品种\n"
                )

            f.write("\n")

        # 详细品种信息
        if "exchanges" in new_config:
            f.write("品种详细信息:\n")
            for exchange_code, exchange_info in new_config["exchanges"].items():
                f.write(f"\n{exchange_code} ({exchange_info.get('name', '')}):\n")
                products = exchange_info.get("products", {})
                detailed_products = exchange_info.get("detailed_products", {})
                for product_code, product_info in products.items():
                    product_name = product_info.get("name", "")
                    trading_hours = product_info.get("trading_hours", "")

                    # 获取详细信息
                    multiplier = ""
                    long_margin_rate = ""
                    if product_code in detailed_products:
                        details = detailed_products[product_code]
                        multiplier = details.get("multiplier", "")
                        long_margin_rate = details.get("long_margin_rate", "")

                    f.write(
                        f"  {product_code}: {product_name} (交易时间: {trading_hours}, 合约乘数: {multiplier}, 做多保证金率: {long_margin_rate})\n"
                    )

    print(f"已生成更新报告: {output_file}")


def main() -> None:
    """主函数"""
    print("开始更新期货配置文件...")

    # 1. 加载现有配置
    config = load_existing_config()

    # 2. 获取手续费数据
    fees_df = get_fees_data()
    if fees_df.empty:
        print("无法获取手续费数据，终止更新")
        return

    # 3. 从文档解析交易时间
    trading_hours = parse_trading_hours_from_doc()

    # 4. 处理手续费数据，提取详细信息
    exchanges = process_fees_data(fees_df, trading_hours)

    # 5. 更新配置
    updated_config = update_config(config, exchanges)

    # 6. 保存配置
    save_config(updated_config)

    # 7. 生成更新报告
    generate_update_report(config, updated_config)

    print("期货配置文件更新完成!")


if __name__ == "__main__":
    main()
