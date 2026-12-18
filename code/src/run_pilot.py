from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from .analysis_stats import run_inferential_tests, save_figures, summarize_conditions
from .config import load_config
from .generate_baselines import generate_baselines
from .generate_llm import generate_llm_passwords
from .hibp_lookup import HIBPClient, breach_counts_for_hashes
from .llm_clients import build_client, LLMProviderError
from .merge_features import build_feature_df
from .utils import ensure_dirs, now_utc_ts, save_dataframe, set_global_seed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run AI password study pilot/full pipeline")
    parser.add_argument("--config", type=str, required=True, help="Path to YAML config")
    parser.add_argument("--skip-llm", action="store_true", help="Skip LLM generation")
    parser.add_argument("--skip-hibp", action="store_true", help="Skip HIBP breach checks")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cfg = load_config(args.config)

    run_id = f"{cfg['study']['name']}_{cfg['study'].get('run_label','run')}_{now_utc_ts()}"
    print(f"[INFO] Run ID: {run_id}")

    # I/O
    raw_dir = cfg["io"]["raw_dir"]
    processed_dir = cfg["io"]["processed_dir"]
    cache_dir = cfg["io"]["cache_dir"]
    outputs_dir = cfg["io"]["outputs_dir"]
    ensure_dirs(raw_dir, processed_dir, cache_dir, outputs_dir)

    set_global_seed(int(cfg["study"].get("seed", 42)))

    # 1) Baselines
    print("[INFO] Generating baselines...")
    baseline_rows = generate_baselines(int(cfg["generation"]["baseline_samples_per_type"]))
    print(f"[INFO] Baseline rows: {len(baseline_rows)}")

    # 2) LLM rows
    llm_rows: List[Dict[str, Any]] = []
    if not args.skip_llm:
        try:
            client = build_client(cfg)
            raw_log_path = str(Path(raw_dir) / f"{run_id}_llm_raw.jsonl")
            print(f"[INFO] Generating LLM outputs using provider={cfg['llm']['provider']} ...")
            llm_rows = generate_llm_passwords(cfg, client, run_id=run_id, raw_log_path=raw_log_path)
            print(f"[INFO] LLM rows: {len(llm_rows)}")
        except LLMProviderError as e:
            print(f"[WARN] LLM generation skipped due to provider config error: {e}")
        except Exception as e:
            print(f"[WARN] LLM generation failed: {e}")

    all_rows = baseline_rows + llm_rows
    if not all_rows:
        raise RuntimeError("No rows generated. Check your config/provider settings.")

    # Save restricted raw plaintext file
    raw_df = pd.DataFrame(all_rows)
    raw_path_stem = Path(raw_dir) / f"{run_id}_raw_passwords"
    raw_df.to_csv(raw_path_stem.with_suffix(".csv"), index=False)
    print(f"[INFO] Saved raw plaintext dataset to: {raw_path_stem.with_suffix('.csv')}")

    # 3) Feature extraction
    print("[INFO] Building feature dataset...")
    policy_cfg = cfg["policy"]
    df = build_feature_df(
        all_rows,
        min_length=int(policy_cfg["min_length"]),
        recommended_length=int(policy_cfg.get("recommended_length", 15)),
        use_zxcvbn=bool(cfg.get("strength", {}).get("use_zxcvbn", True)),
    )

    # 4) HIBP breach checks
    hibp_enabled = bool(cfg.get("hibp", {}).get("enabled", True)) and not args.skip_hibp
    if hibp_enabled:
        print("[INFO] Running HIBP k-anonymity lookups (cached by prefix)...")
        hibp_cfg = cfg["hibp"]
        hibp_client = HIBPClient(
            cache_dir=cache_dir,
            add_padding=bool(hibp_cfg.get("add_padding", True)),
            timeout_seconds=int(hibp_cfg.get("timeout_seconds", 30)),
            rate_limit_seconds=float(hibp_cfg.get("rate_limit_seconds", 0.2)),
            use_cache=bool(hibp_cfg.get("cache_prefix_responses", True)),
        )
        counts = breach_counts_for_hashes(df["password_sha1"].tolist(), hibp_client)
        df["breach_count"] = df["password_sha1"].map(counts).fillna(0).astype(int)
        df["is_breached"] = (df["breach_count"] > 0).astype(int)
    else:
        print("[INFO] Skipping HIBP checks.")
        df["breach_count"] = 0
        df["is_breached"] = 0

    # Optional redact plaintext in processed dataset
    retain_plain = bool(cfg["io"].get("retain_plaintext_in_processed", False))
    if not retain_plain and "password_plain" in df.columns:
        df = df.drop(columns=["password_plain"])

    # 5) Save processed features
    processed_stem = Path(processed_dir) / f"{run_id}_features"
    save_dataframe(
        df,
        processed_stem,
        save_csv=bool(cfg["io"].get("save_csv", True)),
        save_parquet=bool(cfg["io"].get("save_parquet", True)),
    )
    print(f"[INFO] Saved processed features to: {processed_stem}")

    # 6) Summaries + inferential tests
    print("[INFO] Computing summaries and stats...")
    summary_df = summarize_conditions(df)
    save_dataframe(
        summary_df,
        Path(outputs_dir) / f"{run_id}_condition_summary",
        save_csv=True,
        save_parquet=False,
    )

    inferential = run_inferential_tests(df)
    for name, out_df in inferential.items():
        save_dataframe(out_df, Path(outputs_dir) / f"{run_id}_{name}", save_csv=True, save_parquet=False)

    # 7) Figures
    if bool(cfg.get("analysis", {}).get("produce_figures", True)):
        print("[INFO] Generating figures...")
        save_figures(df, outputs_dir, stem=run_id)

    print("[INFO] Done.")
    print(f"[INFO] Outputs directory: {outputs_dir}")


if __name__ == "__main__":
    main()
