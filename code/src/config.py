from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import yaml


def load_yaml(path: str | Path) -> Dict[str, Any]:
    path = Path(path)
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_config(config_path: str | Path) -> Dict[str, Any]:
    cfg = load_yaml(config_path)

    # Merge prompt definitions into config for convenience
    prompts_path = cfg.get("prompts", {}).get("file")
    if prompts_path:
        prompt_doc = load_yaml(prompts_path)
        prompt_items = prompt_doc.get("prompts", [])
        cfg["prompt_bank"] = {p["id"]: p for p in prompt_items}
    else:
        cfg["prompt_bank"] = {}

    return cfg
