#!/usr/bin/env python3
"""CherryQuant 配置系统使用示例（简化版）

本示例展示了“单一 TOML + 明确优先级”的配置系统：
- get_settings(): 读取并缓存全局配置
- get_settings_source(): 查看生效配置文件路径（用户级/项目级/默认）
- reload_settings(): 清缓存并重新加载

注意：此版本仅按配置文件生效，便于教学与排障。
"""

from __future__ import annotations

import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root / "src"))

from cherryquant.config import (  # noqa: E402
    CherryQuantSettings,
    get_settings,
    get_settings_source,
    reload_settings,
)


def main() -> None:
    settings = get_settings()
    source = get_settings_source()

    print("=" * 60)
    print("CherryQuant 配置系统使用示例（简化版）")
    print("=" * 60)
    print(f"配置来源: {source if source else '<defaults>'}")

    print("\n[app]")
    print(f"name={settings.app.name} version={settings.app.version} env={settings.app.environment} log={settings.app.log_level}")

    print("\n[ai]")
    print(f"provider={settings.ai.provider} model={settings.ai.model} api_key_set={settings.ai.api_key is not None}")

    print("\n[mongo]")
    print(f"uri={settings.mongo.uri} db={settings.mongo.db}")

    print("\n[data_source]")
    print(f"tushare_token_set={settings.data_source.tushare.token is not None}")

    # 重载演示
    reload_settings()

    # 以代码方式构造配置（适用于测试/示例），仍然会触发 Pydantic 校验
    demo = CherryQuantSettings.model_validate(
        {
            "app": {"name": "Demo", "version": "0.0.0", "environment": "development", "log_level": "DEBUG"},
            "mongo": {"uri": "mongodb://localhost:27017/cherryquant", "db": "cherryquant"},
        }
    )
    print("\n[programmatic]")
    print(f"demo.app.name={demo.app.name}")


if __name__ == "__main__":
    main()
