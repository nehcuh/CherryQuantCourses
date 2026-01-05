"""CherryQuant 配置加载优先级演示（与当前代码一致）

规则：
- 用户级 `~/.config/cherryquant/config.toml` > 项目级 `config/config.toml` > 默认值
- 不做隐式覆盖（仅按文件优先级生效）

说明：这是一个独立脚本，用于帮助学生理解“为什么我改了配置但没生效”。
"""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile

# Allow running this script from the course repo root.
project_root = Path(__file__).resolve().parent / "项目代码" / "CherryQuant"
sys.path.insert(0, str(project_root / "src"))

from cherryquant.config import get_settings, get_settings_source, reload_settings  # noqa: E402
from cherryquant.config.path_resolver import ConfigPathResolver  # noqa: E402


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)
        user_dir = base / "user_config"
        project_dir = base / "project_config"

        # Patch resolver (process-local)
        ConfigPathResolver.USER_CONFIG_DIR = user_dir
        ConfigPathResolver.PROJECT_CONFIG_DIR = project_dir

        reload_settings()
        s0 = get_settings()
        print("defaults:", get_settings_source(), "app.name=", s0.app.name)

        _write(
            project_dir / "config.toml",
            """
[app]
name = "ProjectCfg"

[mongo]
uri = "mongodb://localhost:27017/cherryquant"
db = "cq"
""".strip()
            + "\n",
        )
        reload_settings()
        s1 = get_settings()
        print("project:", get_settings_source(), "app.name=", s1.app.name)

        _write(
            user_dir / "config.toml",
            """
[app]
name = "UserCfg"

[mongo]
uri = "mongodb://localhost:27017/cherryquant"
db = "userdb"
""".strip()
            + "\n",
        )
        reload_settings()
        s2 = get_settings()
        print("user:", get_settings_source(), "app.name=", s2.app.name)


if __name__ == "__main__":
    main()
