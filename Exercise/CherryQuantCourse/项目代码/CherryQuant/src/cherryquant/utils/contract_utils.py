from __future__ import annotations

import re
from typing import Literal
from ..config.futures_models import ContractInfo
from ..config.futures_loader import get_futures_config_manager


# 特殊合约标识符
MAIN_CONTRACT_SUFFIX = "888"  # 主力合约标识
CONTINUOUS_CONTRACT_SUFFIX = "000"  # 连续合约标识
SPECIAL_CONTRACT_SUFFIXES = {MAIN_CONTRACT_SUFFIX, CONTINUOUS_CONTRACT_SUFFIX}


def parse_contract(contract_code: str) -> ContractInfo:
    """
    解析期货合约代码

    支持所有中国期货交易所的合约编码规则：
    - SHFE/DCE/INE/GFEX: 小写字母 + 4位月份 (如 rb2501, sc2501)
    - CZCE: 大写字母 + 3位月份 (如 SR501)
    - CFFEX: 大写字母 + 4位月份 (如 IF2501)
    - 特殊合约: 888(主力), 000(连续) (如 rb888.SHFE, rb000.SHFE)

    Args:
        contract_code: 合约代码，如 'rb2501.SHFE', 'SR501.CZCE', 'rb888.SHFE'

    Returns:
        包含合约信息的字典：
        {
            'product': str,      # 品种代码（如 'rb'）
            'year': int,         # 年份（如 2025，特殊合约为0）
            'month': int,        # 月份（如 1，特殊合约为0）
            'exchange': str,     # 交易所代码（如 'SHFE'）
            'name': str,         # 品种名称（如 '螺纹钢'）
            'full_code': str,    # 完整代码
            'contract_month': str  # 合约月份字符串（如 '2501', '888', '000'）
        }

    Raises:
        ValueError: 合约代码格式错误

    Examples:
        >>> parse_contract('rb2501.SHFE')
        {
            'product': 'rb',
            'year': 2025,
            'month': 1,
            'exchange': 'SHFE',
            'name': '螺纹钢',
            'full_code': 'rb2501.SHFE',
            'contract_month': '2501'
        }

        >>> parse_contract('rb888.SHFE')
        {
            'product': 'rb',
            'year': 0,
            'month': 0,
            'exchange': 'SHFE',
            'name': '螺纹钢',
            'full_code': 'rb888.SHFE',
            'contract_month': '888'
        }

        >>> parse_contract('SR501.CZCE')
        {
            'product': 'SR',
            'year': 2025,
            'month': 1,
            'exchange': 'CZCE',
            'name': '白糖',
            'full_code': 'SR501.CZCE',
            'contract_month': '501'
        }
    """
    config_mgr = get_futures_config_manager()
    config = config_mgr.config
    # 1. 分离合约代码和交易所
    if "." in contract_code:
        contract, exchange = contract_code.split(".")
    else:
        raise ValueError(f"合约代码格式错误：{contract_code}, 应包含交易所代码")

    # 2. 根据交易所不同，使用不同的解析规则
    if exchange == "CZCE":
        # 郑商所格式: 1-2位大写字母 + 3位月份
        match = re.match(r"^([A-Z]{1,2})(\d{3})$", contract)
        if not match:
            raise ValueError(f"郑商所合约格式错误: {contract}")

        product = match.group(1)  # SR
        month_code = match.group(2)  # 501

        # 检查是否为特殊合约（郑商所不使用888/000，但保持一致性检查）
        if month_code in SPECIAL_CONTRACT_SUFFIXES:
            year = 0
            month = 0
        else:
            # 解析年月：501 表示 2025 年 1 月
            year = 2020 + int(month_code[0])  # 5 -> 2025 (从2020年开始计算)
            month = int(month_code[1:])

    else:
        # 其他交易所格式：rb2601 (4位年月) 或 rb888 (3位特殊标识)
        match = re.match(r"^([a-z]+)(\d{3,4})$", contract, re.IGNORECASE)
        if not match:
            raise ValueError(f"合约格式错误：{contract}")

        product = match.group(1)
        month_code = match.group(2)

        # 检查是否为特殊合约（888主力, 000连续）
        if month_code in SPECIAL_CONTRACT_SUFFIXES:
            year = 0
            month = 0
        else:
            # 普通合约：解析年月
            if len(month_code) == 4:
                # 4位格式：2601 表示 2026 年 1 月
                year = 2000 + int(month_code[:2])  # 25 -> 2025
                month = int(month_code[2:])
            else:
                raise ValueError(f"合约格式错误：{contract}, 月份代码应为4位")

    # 3. 获取品种信息
    exchange_info = config.exchanges.get(exchange)
    if exchange_info is None:
        raise ValueError(f"未知交易所：{exchange}")

    # 按交易所配置归一化品种大小写，保证查表稳定
    case_rule = exchange_info.product_case
    normalized_product = product.upper() if case_rule == "upper" else product.lower()

    product_info = exchange_info.products.get(normalized_product)
    name = product_info.name if product_info else "未知品种"
    trading_hours = product_info.trading_hours if product_info else "未知交易时间"

    # 4. 返回解析结果
    return ContractInfo(
        product=normalized_product,
        year=year,
        month=month,
        exchange=exchange,
        name=name,
        full_code=contract_code,
        contract_month=month_code,
        trading_hours=trading_hours,
    )


def is_main_contract(contract_code: str) -> bool:
    """
    判断是否为主力合约

    主力合约用 888 后缀表示 (如 rb888.SHFE)

    Args:
        contract_code: 合约代码

    Returns:
        True 表示主力合约

    Examples:
        >>> is_main_contract('rb888.SHFE')
        True
        >>> is_main_contract('rb2601.SHFE')
        False
        >>> is_main_contract('m888.DCE')
        True
    """
    if "." not in contract_code:
        return False

    contract, _ = contract_code.split(".")
    return contract.endswith(MAIN_CONTRACT_SUFFIX)


def is_continuous_contract(contract_code: str) -> bool:
    """
    判断是否为连续合约

    连续合约用 000 后缀表示 (如 rb000.SHFE)

    Args:
        contract_code: 合约代码

    Returns:
        True 表示连续合约

    Examples:
        >>> is_continuous_contract('rb000.SHFE')
        True
        >>> is_continuous_contract('rb2601.SHFE')
        False
        >>> is_continuous_contract('m000.DCE')
        True
    """
    if "." not in contract_code:
        return False

    contract, _ = contract_code.split(".")
    return contract.endswith(CONTINUOUS_CONTRACT_SUFFIX)
