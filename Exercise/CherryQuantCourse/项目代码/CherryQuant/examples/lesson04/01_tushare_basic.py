from __future__ import annotations

import json

import requests

from cherryquant.config import get_settings


def main() -> None:
    settings = get_settings()
    token_obj = settings.data_source.tushare.token
    if token_obj is None:
        raise SystemExit(
            "Missing Tushare token: set data_source.tushare.token in ~/.config/cherryquant/config.toml"
        )

    payload = {
        "api_name": "fut_daily",
        "token": token_obj.get_secret_value(),
        "params": {"ts_code": "IF2601.CFX", "start_date": "20250101", "end_date": "20250110"},
        "fields": "ts_code,trade_date,open,high,low,close,vol,amount,oi",
    }

    resp = requests.post("https://api.tushare.pro", json=payload, timeout=15).json()
    view = {
        "code": resp.get("code"),
        "msg": resp.get("msg"),
        "fields": (resp.get("data") or {}).get("fields"),
        "items_head": ((resp.get("data") or {}).get("items") or [])[:2],
    }
    print(json.dumps(view, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

