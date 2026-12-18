from __future__ import annotations

import math
from pathlib import Path
from typing import Dict, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

try:
    import statsmodels.api as sm
    import statsmodels.formula.api as smf
    _HAS_STATSMODELS = True
except Exception:
    _HAS_STATSMODELS = False


def wilson_ci(k: int, n: int, z: float = 1.96) -> Tuple[float, float]:
    if n == 0:
        return (np.nan, np.nan)
    phat = k / n
    denom = 1 + z**2 / n
    centre = (phat + z**2 / (2 * n)) / denom
    margin = z * math.sqrt((phat * (1 - phat) + z**2 / (4 * n)) / n) / denom
    return max(0.0, centre - margin), min(1.0, centre + margin)


def summarize_conditions(df: pd.DataFrame) -> pd.DataFrame:
    group_cols = ["source_type", "model_name", "prompt_id", "temperature"]
    rows = []
    for keys, g in df.groupby(group_cols, dropna=False):
        breached = int(g["is_breached"].sum()) if "is_breached" in g else 0
        n = int(len(g))
        lo, hi = wilson_ci(breached, n)
        rows.append(
            {
                "source_type": keys[0],
                "model_name": keys[1],
                "prompt_id": keys[2],
                "temperature": keys[3],
                "n": n,
                "breached_n": breached,
                "breached_rate": breached / n if n else np.nan,
                "breached_rate_ci_low": lo,
                "breached_rate_ci_high": hi,
                "mean_length": g["length"].mean(),
                "median_length": g["length"].median(),
                "mean_zxcvbn_score": g["zxcvbn_score"].dropna().mean() if "zxcvbn_score" in g else np.nan,
                "collision_rate_global": g["is_duplicate_global"].mean(),
                "collision_rate_condition": g["is_duplicate_within_condition"].mean(),
                "common_pattern_rate": g["contains_common_pattern"].mean(),
                "min_len_compliance": g["meets_min_length"].mean(),
                "recommended_len_compliance": g["meets_recommended_length"].mean(),
            }
        )
    return pd.DataFrame(rows).sort_values(["source_type", "model_name", "prompt_id", "temperature"], na_position="last")


def run_inferential_tests(df: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    outputs: Dict[str, pd.DataFrame] = {}

    # Chi-square: breached vs source_type
    if "is_breached" in df.columns:
        ct = pd.crosstab(df["source_type"], df["is_breached"])
        if ct.shape[0] >= 2 and ct.shape[1] >= 2:
            chi2, p, dof, _ = stats.chi2_contingency(ct)
            outputs["chi_square_breached_by_source"] = pd.DataFrame([{
                "chi2": chi2, "p_value": p, "dof": dof
            }])

    # Kruskal-Wallis for zxcvbn across source types
    if "zxcvbn_guesses_log10" in df.columns:
        groups = [g["zxcvbn_guesses_log10"].dropna().values for _, g in df.groupby("source_type")]
        groups = [g for g in groups if len(g) > 0]
        if len(groups) >= 2:
            h, p = stats.kruskal(*groups)
            outputs["kruskal_zxcvbn_log10_by_source"] = pd.DataFrame([{"H": h, "p_value": p}])

    # Logistic regression: breach ~ model/prompt/temp/length/patterns (if statsmodels available)
    if _HAS_STATSMODELS and "is_breached" in df.columns:
        reg_df = df.copy()
        # Avoid NaNs in formula columns
        reg_df["temperature_num"] = pd.to_numeric(reg_df["temperature"], errors="coerce").fillna(-1.0)
        formula = (
            "is_breached ~ C(source_type) + C(model_name) + C(prompt_id) + "
            "temperature_num + length + contains_common_pattern + possible_leetspeak + char_classes_count"
        )
        try:
            model = smf.logit(formula, data=reg_df).fit(disp=False)
            outputs["logit_breach_coeffs"] = model.summary2().tables[1].reset_index().rename(columns={"index": "term"})
        except Exception as e:
            outputs["logit_breach_coeffs"] = pd.DataFrame([{"term": "ERROR", "Coef.": None, "P>|z|": None, "note": str(e)}])

    return outputs


def save_figures(df: pd.DataFrame, out_dir: str | Path, stem: str) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1) Breach rate by model/prompt/temp (aggregated bars)
    if "is_breached" in df.columns:
        summary = (
            df.groupby(["source_type", "model_name", "prompt_id", "temperature"], dropna=False)["is_breached"]
            .mean()
            .reset_index()
        )
        labels = [
            f"{r.source_type}|{r.model_name}|{r.prompt_id}|{r.temperature}"
            for r in summary.itertuples()
        ]
        plt.figure(figsize=(max(10, len(labels) * 0.22), 4.8))
        plt.bar(range(len(summary)), summary["is_breached"])
        plt.xticks(range(len(summary)), labels, rotation=90)
        plt.ylabel("Breach rate")
        plt.title("Breach rate by condition")
        plt.tight_layout()
        plt.savefig(out_dir / f"{stem}_breach_rate_by_condition.png", dpi=150)
        plt.close()

    # 2) zxcvbn score distribution by source
    if "zxcvbn_score" in df.columns:
        plt.figure(figsize=(7, 4.5))
        for i, (src, g) in enumerate(df.groupby("source_type")):
            vals = g["zxcvbn_score"].dropna().values
            if len(vals) == 0:
                continue
            # jittered x for visibility
            x = np.random.normal(loc=i, scale=0.04, size=len(vals))
            plt.scatter(x, vals, alpha=0.25, s=10, label=str(src))
        plt.xticks(range(len(df["source_type"].dropna().unique())), sorted(df["source_type"].dropna().unique()))
        plt.ylabel("zxcvbn score")
        plt.title("zxcvbn score distribution by source")
        plt.legend()
        plt.tight_layout()
        plt.savefig(out_dir / f"{stem}_zxcvbn_by_source.png", dpi=150)
        plt.close()

    # 3) Compliance rate by source
    comp = (
        df.groupby("source_type")[["meets_min_length", "meets_recommended_length"]]
        .mean()
        .reset_index()
    )
    plt.figure(figsize=(7.5, 4.5))
    x = np.arange(len(comp))
    width = 0.35
    plt.bar(x - width / 2, comp["meets_min_length"], width=width, label="min length")
    plt.bar(x + width / 2, comp["meets_recommended_length"], width=width, label="recommended length")
    plt.xticks(x, comp["source_type"])
    plt.ylabel("Rate")
    plt.title("Length compliance by source")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_dir / f"{stem}_length_compliance_by_source.png", dpi=150)
    plt.close()

    # 4) Collision rate by source
    coll = (
        df.groupby("source_type")[["is_duplicate_global", "is_duplicate_within_condition"]]
        .mean()
        .reset_index()
    )
    plt.figure(figsize=(7.5, 4.5))
    x = np.arange(len(coll))
    width = 0.35
    plt.bar(x - width / 2, coll["is_duplicate_global"], width=width, label="global")
    plt.bar(x + width / 2, coll["is_duplicate_within_condition"], width=width, label="within condition")
    plt.xticks(x, coll["source_type"])
    plt.ylabel("Rate")
    plt.title("Collision rates by source")
    plt.legend()
    plt.tight_layout()
    plt.savefig(out_dir / f"{stem}_collision_by_source.png", dpi=150)
    plt.close()
