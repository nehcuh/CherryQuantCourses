from __future__ import annotations

import pytest

from cherryquant.utils.symbol_utils import to_tushare_ts_code


def test_to_tushare_ts_code_passthrough():
    assert to_tushare_ts_code("IF2601.CFX") == "IF2601.CFX"
    assert to_tushare_ts_code("rb2505.SHF") == "rb2505.SHF"


def test_to_tushare_ts_code_from_internal_exchange():
    assert to_tushare_ts_code("IF2601.CFFEX") == "IF2601.CFX"
    assert to_tushare_ts_code("rb2505.SHFE") == "rb2505.SHF"


def test_to_tushare_ts_code_infer_exchange():
    # IF is a CFFEX product in futures_config.toml
    assert to_tushare_ts_code("IF2601") == "IF2601.CFX"


def test_to_tushare_ts_code_unknown_symbol():
    with pytest.raises(ValueError):
        to_tushare_ts_code("UNKNOWN9999")

