from __future__ import annotations

"""
配置读取与参数转换。

负责读取 mechanism_config.json、忽略说明字段，以及写出默认配置。
"""

import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any

from analysis_models import AnalysisConfig


SCRIPT_DIR = Path(__file__).resolve().parent


def update_dataclass(instance: Any, data: dict[str, Any]) -> None:
    """把 JSON 中读出的字典递归写入 dataclass 配置对象。"""
    for key, value in data.items():
        if not hasattr(instance, key):
            continue
        current = getattr(instance, key)
        if is_dataclass(current) and isinstance(value, dict):
            update_dataclass(current, value)
        else:
            setattr(instance, key, value)


def load_config(path: Path | None) -> AnalysisConfig:
    """读取配置文件；如果文件不存在，则使用程序内置默认参数。"""
    cfg = AnalysisConfig()
    if path is None:
        path = SCRIPT_DIR / "mechanism_config.json"
    if path.exists():
        with path.open("r", encoding="utf-8") as file:
            update_dataclass(cfg, json.load(file))
    return cfg


def write_default_config(path: Path) -> None:
    """写出一份默认配置模板，方便重新生成 mechanism_config.json。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(asdict(AnalysisConfig()), file, ensure_ascii=False, indent=2)
