"""
Symbol / code normalization utilities.

This module focuses on mapping internal symbols to external provider codes.
For Lesson04 we primarily support mapping futures symbols to Tushare `ts_code`.
"""

from __future__ import annotations

import re

from cherryquant.config.futures_loader import get_futures_config_manager

_KNOWN_TUSHARE_SUFFIXES = {".SHF", ".ZCE", ".DCE", ".CFX", ".INE", ".GFE"}


def to_tushare_ts_code(symbol: str) -> str:
    """
    Convert a futures symbol into a Tushare `ts_code`.

    Supported inputs:
    - Already a ts_code: "IF2601.CFX" / "rb2505.SHF" -> returned as-is
    - Internal contract with exchange: "IF2601.CFFEX" / "rb2505.SHFE" -> mapped via futures_config.toml
    - Contract without exchange: "IF2601" / "rb2505" -> exchange inferred from futures_config.toml

    Notes:
    - For unknown symbols, raises ValueError.
    - This is a best-effort helper; in production you may want explicit exchange.
    """
    raw = symbol.strip()
    if not raw:
        raise ValueError("symbol must not be empty")

    # If already looks like ts_code, return directly.
    if "." in raw:
        left, right = raw.split(".", 1)
        suffix = "." + right.upper()
        if suffix in _KNOWN_TUSHARE_SUFFIXES:
            return f"{left}{suffix}"

    config_mgr = get_futures_config_manager()
    cfg = config_mgr.config

    # If has internal exchange code, map it to tushare suffix.
    if "." in raw:
        contract, exchange = raw.split(".", 1)
        exchange_code = exchange.upper()
        exchange_info = cfg.exchanges.get(exchange_code)
        if exchange_info is None:
            raise ValueError(f"Unknown exchange '{exchange_code}' in symbol '{symbol}'")

        # Normalize product case for stable downstream usage.
        m = re.match(r"^([A-Za-z]+)(.*)$", contract)
        if not m:
            raise ValueError(f"Invalid contract code '{contract}' in symbol '{symbol}'")
        product, rest = m.group(1), m.group(2)
        normalized_product = product.upper() if exchange_info.product_case == "upper" else product.lower()
        normalized_contract = f"{normalized_product}{rest}"
        return f"{normalized_contract}{exchange_info.tushare_suffix}"

    # Infer exchange from product prefix.
    m = re.match(r"^([A-Za-z]+)", raw)
    if not m:
        raise ValueError(f"Invalid symbol '{symbol}'")
    product = m.group(1)
    rest = raw[len(product) :]

    found = config_mgr.find_product_info(product)
    if found is None:
        raise ValueError(f"Cannot infer exchange for symbol '{symbol}' (unknown product '{product}')")

    exchange_code, exchange_info = found
    normalized_product = product.upper() if exchange_info.product_case == "upper" else product.lower()
    normalized_contract = f"{normalized_product}{rest}"
    return f"{normalized_contract}{exchange_info.tushare_suffix}"

