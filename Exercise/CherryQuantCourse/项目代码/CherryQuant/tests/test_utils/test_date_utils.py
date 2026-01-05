import datetime

import pytest

from cherryquant.utils.date_utils import (
    date_to_int,
    int_to_date_str,
    date_to_str,
)


def test_date_to_int_accepts_multiple_formats():
    assert date_to_int("2024-01-26") == 20240126
    assert date_to_int("2024/01/26") == 20240126
    assert date_to_int(datetime.date(2024, 1, 26)) == 20240126
    assert date_to_int(datetime.datetime(2024, 1, 26, 12, 0, 0)) == 20240126
    assert date_to_int(20240126) == 20240126


def test_date_to_int_invalid_raises():
    with pytest.raises(ValueError):
        _ = date_to_int("20240230")  # invalid date


def test_int_to_date_str_and_back():
    assert int_to_date_str(20240126) == "2024-01-26"
    assert date_to_str(20240126, "%Y/%m/%d") == "2024/01/26"
    assert date_to_str(datetime.datetime(2024, 1, 26, 15, 0, 0)) == "2024-01-26"
