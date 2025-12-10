import datetime

import pytest

from cherryquant.utils.exchange_utils import (
    get_exchange_info,
    get_trading_time_info,
    is_trading_time,
)


def test_get_exchange_info_returns_details():
    info = get_exchange_info("SHFE")
    assert info is not None
    assert info["name"] == "上海期货交易所"
    assert "rb" in info["products"]


def test_trading_time_day_session_and_night_session():
    # 日盘：rb 10:00 属于交易时段
    morning = datetime.datetime(2024, 1, 2, 10, 0, 0)
    assert is_trading_time("rb", morning) is True

    # 日盘后：rb 16:00 不在交易时段
    afternoon = datetime.datetime(2024, 1, 2, 16, 0, 0)
    assert is_trading_time("rb", afternoon) is False

    # 夜盘跨午夜：ag 夜盘 21:00-02:30，次日 01:30 依然属于夜盘
    night = datetime.datetime(2024, 1, 3, 1, 30, 0)
    assert is_trading_time("ag", night) is True


def test_is_trading_time_requires_time_portion():
    with pytest.raises(ValueError):
        is_trading_time("rb", "20240102")  # 仅日期字符串
    with pytest.raises(ValueError):
        is_trading_time("rb", 20240102)  # 仅日期整数


def test_get_trading_time_info_template_exists():
    tpl = get_trading_time_info("day_and_night_0230")
    assert tpl["sessions"]  # 非空
    names = {s["name"] for s in tpl["sessions"]}
    assert {"morning", "afternoon", "night"} <= names
