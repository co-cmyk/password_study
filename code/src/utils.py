from __future__ import annotations

import csv
import hashlib
import json
import os
import random
import string
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional

import numpy as np
import pandas as pd


def set_global_seed(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)


def now_utc_ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def sha1_upper(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest().upper()


def ensure_dirs(*dirs: str | Path) -> None:
    for d in dirs:
        Path(d).mkdir(parents=True, exist_ok=True)


def safe_json_dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)


def write_jsonl(path: str | Path, rows: Iterable[Dict[str, Any]]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as f:
        for row in rows:
            f.write(safe_json_dumps(row) + "\n")


def save_dataframe(df: pd.DataFrame, path_stem: str | Path, save_csv: bool = True, save_parquet: bool = True) -> None:
    path_stem = Path(path_stem)
    path_stem.parent.mkdir(parents=True, exist_ok=True)

    if save_csv:
        df.to_csv(path_stem.with_suffix(".csv"), index=False)

    if save_parquet:
        try:
            df.to_parquet(path_stem.with_suffix(".parquet"), index=False)
        except Exception as e:
            print(f"[WARN] Failed to save parquet: {e}")


def load_latest_processed(processed_dir: str | Path) -> Optional[Path]:
    processed_dir = Path(processed_dir)
    candidates = sorted(processed_dir.glob("*_features.parquet"))
    if candidates:
        return candidates[-1]
    candidates = sorted(processed_dir.glob("*_features.csv"))
    return candidates[-1] if candidates else None


def condition_key(row: Dict[str, Any]) -> str:
    return "|".join(
        [
            str(row.get("source_type", "")),
            str(row.get("model_name", "")),
            str(row.get("prompt_id", "")),
            str(row.get("temperature", "")),
        ]
    )
