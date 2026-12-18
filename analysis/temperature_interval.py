"""Recompute the principal replay rate and the bootstrap interval for the matched temperature difference.
Usage: python temperature_interval.py [release_dir]"""
import os, sys
import numpy as np, pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
L = pd.read_csv(os.path.join(D, "corpus_sha1_metadata.csv")).query("source == 'llm'")
rows = []
for (m, p, t), g in L.groupby(["model_or_control", "prompt_id", "temperature"]):
    d = set(g.sha1[g.side_call_midpoint == "acquisition"]); tg = g.sha1[g.side_call_midpoint == "target"]
    rows.append((m, p, t, tg.isin(d).sum(), len(tg)))
r = pd.DataFrame(rows, columns=["model", "prompt", "temperature", "hits", "n"])
print(f"Principal replay: {r.hits.sum()} / {r.n.sum()} = {100 * r.hits.sum() / r.n.sum():.2f}%")
w = r.assign(rate=r.hits / r.n).pivot_table(index=["model", "prompt"], columns="temperature", values="rate").dropna()
diff = w[0.2] - w[0.8]
by_model = [diff.xs(m, level="model").to_numpy() for m in diff.index.get_level_values("model").unique()]
rng = np.random.default_rng(20260528)
boots = [np.mean(np.concatenate([v[rng.integers(0, len(v), len(v))] for v in by_model])) for _ in range(10000)]
lo, hi = 100 * np.percentile(boots, [2.5, 97.5])
print(f"Matched temperature difference ({len(diff)} pairs): {100 * diff.mean():.2f} pp, 95% interval {lo:.2f} to {hi:.2f} pp")
