from cherryquant.utils.contract_utils import parse_contract, is_main_contract, is_continuous_contract


def test_parse_contract_shfe_standard():
    info = parse_contract("rb2501.SHFE")
    assert info["product"] == "rb"
    assert info["year"] == 2025
    assert info["month"] == 1
    assert info["exchange"] == "SHFE"
    assert info["name"] == "螺纹钢"
    assert info["contract_month"] == "2501"


def test_parse_contract_czce_three_digit():
    info = parse_contract("AP501.CZCE")
    assert info["product"] == "AP"
    assert info["year"] == 2025
    assert info["month"] == 1
    assert info["exchange"] == "CZCE"
    assert info["name"] == "苹果"
    assert info["contract_month"] == "501"


def test_parse_contract_special_main_and_continuous():
    main = parse_contract("rb888.SHFE")
    cont = parse_contract("rb000.SHFE")

    assert main["year"] == 0 and main["month"] == 0
    assert cont["year"] == 0 and cont["month"] == 0

    assert is_main_contract("rb888.SHFE") is True
    assert is_continuous_contract("rb000.SHFE") is True
    assert is_main_contract("rb2501.SHFE") is False
    assert is_continuous_contract("rb2501.SHFE") is False
