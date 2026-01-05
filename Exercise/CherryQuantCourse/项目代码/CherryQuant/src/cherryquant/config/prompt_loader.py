"""
Prompt 管理工具

支持从目录加载专家 Prompt 文本文件，并与内联 prompts 合并。
文件命名规则：
- 根目录或子目录下的 .txt/.md 文件
- 文件名作为专家 name，子目录名可作为 description（可选）

目录优先级（同名后者覆盖前者）：
1) 函数参数 directory（如传入）
2) 显式 prompts_dir（如传入）
3) 用户 ~/.config/cherryquant/prompts
4) 项目 config/prompts
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path
from .models import PromptExpert
from .path_resolver import ConfigPathResolver

PROMPT_EXTENSIONS = {".txt", ".md"}


def _iter_prompt_files(base_dir: Path) -> Iterable[Path]:
    for path in base_dir.rglob("*"):
        if path.is_file() and path.suffix.lower() in PROMPT_EXTENSIONS:
            yield path


def _make_expert_from_file(path: Path, base_dir: Path) -> PromptExpert:
    system_prompt = path.read_text(encoding="utf-8").strip()
    name = path.stem
    relative_parent = path.parent.relative_to(base_dir)
    description = None if str(relative_parent) == "." else str(relative_parent)
    return PromptExpert(name=name, description=description, system_prompt=system_prompt)


def load_prompt_experts(
    inline_prompts: Sequence[PromptExpert] | None = None,
    directory: str | Path | None = None,
    prompts_dir: str | Path | None = None,
) -> list[PromptExpert]:
    """
    加载 Prompt 专家列表：内联配置 + 目录文件
    """
    # 使用 ConfigPathResolver 获取所有候选目录
    unique_dirs: list[Path] = []
    
    # 如果提供了 directory，优先使用
    if directory is not None:
        dir_path = Path(directory)
        if dir_path.exists() and dir_path.is_dir():
            unique_dirs.append(dir_path)
    
    # 如果提供了 prompts_dir，仅使用该目录（不搜索默认位置）
    if prompts_dir is not None:
        dir_path = Path(prompts_dir)
        if dir_path.exists() and dir_path.is_dir():
            unique_dirs.append(dir_path)
    else:
        # 使用默认的 prompts 目录
        resolved_dirs = ConfigPathResolver.resolve_dir("prompts")
        unique_dirs.extend(resolved_dirs)
    
    # 去重
    seen_dirs: set[Path] = set()
    deduped_dirs: list[Path] = []
    for d in unique_dirs:
        if d not in seen_dirs:
            seen_dirs.add(d)
            deduped_dirs.append(d)

    prompts_seq: Sequence[PromptExpert] = inline_prompts or ()
    expert_map: dict[str, PromptExpert] = {p.name: p for p in prompts_seq}

    for base_dir in deduped_dirs:
        for file_path in _iter_prompt_files(base_dir):
            expert = _make_expert_from_file(file_path, base_dir)
            expert_map[expert.name] = expert

    return list(expert_map.values())
