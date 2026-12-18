"""Recompute Table S7, Table 14 and the upper part of Table S8 from the released files
(November HIBP and top-score values are not released).
Usage: python table14_from_digests.py [release_dir]"""
import math, os, random, sys
import numpy as np, pandas as pd

D = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
F = pd.read_csv(os.path.join(D, "corpus_sha1_metadata.csv"))
N = pd.read_csv(os.path.join(D, "november_sha1_metadata.csv"))
C = pd.read_csv(os.path.join(D, "november_calls_accounting.csv"))
F = F[F.source == "llm"].rename(columns={"model_or_control": "model"})
KEY = ["model", "prompt_id", "temperature"]
GROUPS = {"API": ["gpt-4.1-mini", "gpt-4o-mini"], "Local": ["llama3.2", "qwen2.5:3b"]}

s7 = C.groupby(["configuration", "model"]).agg(requests=("attempt", "size"), with_value=("n_retained", lambda s: int((s > 0).sum())),
                                             api_errors=("api_error", "sum"), retained=("n_retained", "sum"))
print("Table S7\n", s7.to_string(), "\nTotal", s7.sum().to_dict(), "\n")

def acq(succ):
    calls = pd.unique(succ)
    return np.isin(succ, calls[: len(calls) // 2])

def measures(g, nd_col, feb):
    vc = g.sha1.value_counts()
    a = acq(g.successful_call_seq.to_numpy())
    d = set(g.sha1[a]); t = g.sha1[~a]; u = t.unique()
    return dict(n=len(g), rep=len(g) - len(vc), pmax=vc.iloc[0] / len(g), hits=int(t.isin(d).sum()), nt=len(t),
                dh=sum(x in d for x in u), dn=len(u), nd=g[nd_col].astype(float).sum() if nd_col else np.nan,
                hibp=g.hibp_match_archived.sum() if feb else np.nan, top=(g.zxcvbn_score_rescored == 4).sum() if feb else np.nan)

def target_calls(g):
    a = acq(g.successful_call_seq.to_numpy()); d = set(g.sha1[a]); tc = {}
    for s, f, c in zip(g.sha1, a, g.successful_call_seq):
        if not f: tc.setdefault(c, []).append(s in d)
    return list(tc.values())

def boot(conds, B=2000, seed=20261117):
    rng = random.Random(seed); vals = []
    for _ in range(B):
        h = n = 0
        for cl in conds:
            for _ in range(len(cl)):
                c = cl[rng.randrange(len(cl))]; h += sum(c); n += len(c)
        vals.append(h / n)
    return np.percentile(vals, [2.5, 97.5])

nov = lambda cfg: N[N.configuration == cfg]
first100 = lambda df: df[df.first100 == 1] if "first100" in df else df[df.record_seq_in_condition <= 100]
excluded = set(map(tuple, nov("A_replication").loc[lambda x: x.matched_condition == 0, KEY].drop_duplicates().to_numpy()))
excluded |= set(map(tuple, nov("C_system_crossover").loc[lambda x: x.matched_condition == 0, KEY].drop_duplicates().to_numpy()))
SETS = [("February 2026", first100(F), "near_duplicate_0.80_first100", True),
        ("November 2026", first100(nov("A_replication")), "near_duplicate_0.80_first100", True),
        ("November, instruction changed", first100(nov("C_system_crossover")), "near_duplicate_0.80_first100", True),
        ("November, T=1.0, first 100", first100(nov("B_default_temperature")), "near_duplicate_0.80_first100", False),
        ("November, T=1.0, all", nov("B_default_temperature"), "near_duplicate_0.80", False)]
rows = []
for grp, models in GROUPS.items():
    for lab, df, nd_col, matched in SETS:
        for tlab, temps in [("0.2 and 0.8", (0.2, 0.8)), ("0.2", (0.2,)), ("0.8", (0.8,)), ("1.0", (1.0,))]:
            items = [(k, g.sort_values("record_seq_in_condition")) for k, g in df.groupby(KEY)
                     if k[0] in models and k[2] in temps and not (matched and k in excluded)]
            if not items: continue
            m = pd.DataFrame([measures(g, nd_col, lab.startswith("February")) for _, g in items])
            lo, hi = boot([target_calls(g) for _, g in items])
            rows.append({"group": grp, "collection": lab, "temperature": tlab, "conditions": len(items), "records": int(m.n.sum()),
                         "repeat_occurrence": 100 * m.rep.sum() / m.n.sum(), "mean_top_value": 100 * m.pmax.mean(),
                         "H_inf_bits": -math.log2(m.pmax.mean()), "replay_records": 100 * m.hits.sum() / m.nt.sum(),
                         "ci_low": 100 * lo, "ci_high": 100 * hi, "replay_distinct": 100 * m.dh.sum() / m.dn.sum(),
                         "near_duplicate": 100 * m.nd.sum() / m.n.sum() if nd_col else np.nan,
                         "hibp": 100 * m.hibp.sum() / m.n.sum() if m.hibp.notna().all() else np.nan,
                         "top_score": 100 * m.top.sum() / m.n.sum() if m.top.notna().all() else np.nan})
T = pd.DataFrame(rows).round(2)
pd.set_option("display.width", 200)
print("Table 14\n", T[T.temperature.isin(["0.2 and 0.8", "1.0"])].to_string(index=False), "\n")
print("Table S8 (upper part)\n", T[T.temperature.isin(["0.2", "0.8"])].to_string(index=False))
