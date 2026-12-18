from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd

from .evaluate_patterns import pattern_features
from .evaluate_policy import char_class_features, policy_features
from .evaluate_strength import zxcvbn_features
from .utils import sha1_upper


def build_feature_df(
    rows: List[Dict[str, Any]],
    min_length: int,
    recommended_length: int,
    use_zxcvbn: bool = True,
) -> pd.DataFrame:
    records: List[Dict[str, Any]] = []

    for idx, row in enumerate(rows):
        pw = row["password_plain"]
        rec: Dict[str, Any] = {
            "sample_id": idx + 1,
            "source_type": row.get("source_type"),
            "model_name": row.get("model_name"),
            "prompt_id": row.get("prompt_id"),
            "prompt_label": row.get("prompt_label"),
            "temperature": row.get("temperature"),
            "password_plain": pw,
            "password_sha1": sha1_upper(pw),
        }
        rec.update(policy_features(pw, min_length=min_length, recommended_length=recommended_length))
        rec.update(char_class_features(pw))
        rec.update(pattern_features(pw))
        rec.update(zxcvbn_features(pw, use_zxcvbn=use_zxcvbn))

        records.append(rec)

    df = pd.DataFrame.from_records(records)

    # Duplicate metrics
    df["is_duplicate_global"] = df.duplicated(subset=["password_sha1"], keep=False).astype(int)

    cond_cols = ["source_type", "model_name", "prompt_id", "temperature"]
    df["condition_key"] = (
        df[cond_cols]
        .astype(str)
        .agg("|".join, axis=1)
    )
    df["is_duplicate_within_condition"] = df.duplicated(subset=["condition_key", "password_sha1"], keep=False).astype(int)

    # Composite interpretable flags
    pattern_cols = [
        "contains_season_year",
        "contains_year_suffix",
        "contains_word_123",
        "contains_repeated_chars",
        "contains_keyboard_walk",
    ]
    df["contains_common_pattern"] = (df[pattern_cols].sum(axis=1) > 0).astype(int)

    return df
