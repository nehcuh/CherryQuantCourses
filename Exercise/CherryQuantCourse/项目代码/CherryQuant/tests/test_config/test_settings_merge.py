from __future__ import annotations

from pathlib import Path

import pytest

from cherryquant.config.models import AIProvider
from cherryquant.config.path_resolver import ConfigPathResolver
from cherryquant.config.settings import ConfigLoadError, get_settings, get_settings_source, reload_settings


def _patch_config_dirs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    user_dir = tmp_path / "user_config"
    project_dir = tmp_path / "project_config"
    monkeypatch.setattr(ConfigPathResolver, "USER_CONFIG_DIR", user_dir)
    monkeypatch.setattr(ConfigPathResolver, "PROJECT_CONFIG_DIR", project_dir)
    return user_dir, project_dir


def test_defaults_when_no_config_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    _patch_config_dirs(tmp_path, monkeypatch)

    reload_settings()
    settings = get_settings()

    assert settings.app.name == "CherryQuant"
    assert settings.ai.provider == AIProvider.OPENAI
    assert get_settings_source() is None


def test_project_config_is_used_when_user_missing(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    user_dir, project_dir = _patch_config_dirs(tmp_path, monkeypatch)

    (project_dir).mkdir(parents=True)
    (project_dir / "config.toml").write_text(
        """
[app]
name = "ProjectCfg"

[ai]
provider = "anthropic"
model = "claude"

[mongo]
uri = "mongodb://localhost:27017/cherryquant"
db = "cq"
        """,
        encoding="utf-8",
    )

    assert not (user_dir / "config.toml").exists()

    reload_settings()
    settings = get_settings()

    assert settings.app.name == "ProjectCfg"
    assert settings.ai.provider == AIProvider.ANTHROPIC
    assert get_settings_source() == project_dir / "config.toml"


def test_user_config_overrides_project_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    user_dir, project_dir = _patch_config_dirs(tmp_path, monkeypatch)

    project_dir.mkdir(parents=True)
    (project_dir / "config.toml").write_text(
        """
[app]
name = "ProjectCfg"

[ai]
provider = "openai"
model = "gpt-4o"

[mongo]
uri = "mongodb://localhost:27017/cherryquant"
db = "cq"
        """,
        encoding="utf-8",
    )

    user_dir.mkdir(parents=True)
    (user_dir / "config.toml").write_text(
        """
[app]
name = "UserCfg"

[ai]
provider = "azure"
model = "gpt-4"

[mongo]
uri = "mongodb://localhost:27017/cherryquant"
db = "userdb"
        """,
        encoding="utf-8",
    )

    reload_settings()
    settings = get_settings()

    assert settings.app.name == "UserCfg"
    assert settings.ai.provider == AIProvider.AZURE
    assert settings.mongo.db == "userdb"
    assert get_settings_source() == user_dir / "config.toml"


def test_invalid_toml_raises_config_load_error(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    user_dir, _ = _patch_config_dirs(tmp_path, monkeypatch)
    user_dir.mkdir(parents=True)
    (user_dir / "config.toml").write_text("not a toml = =", encoding="utf-8")

    with pytest.raises(ConfigLoadError):
        reload_settings()
