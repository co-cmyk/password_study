"""Build november_sha1_metadata.csv and november_calls_accounting.csv from the private raw logs.
Usage: gcc -O3 -o maxsim maxsim.c && python build_november_digest.py <new_collection_raw> ./maxsim <out_dir>"""
import glob, hashlib, json, os, subprocess, sys
import numpy as np, pandas as pd

RAW, MAXSIM, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(OUT, exist_ok=True)

def sha1u(s): return hashlib.sha1(s.encode("utf-8")).hexdigest().upper()
def char_class(c):
    if c.isupper(): return "U"
    if c.islower(): return "L"
    if c.isdigit(): return "D"
    return "S"
def template_of(pw):
    out = []
    for c in pw:
        k = char_class(c)
        if out and out[-1][0] == k: out[-1][1] += 1
        else: out.append([k, 1])
    return "".join(f"{k}{n}" for k, n in out)

rows, calls = [], []
for path in sorted(glob.glob(os.path.join(RAW, "*", "*.jsonl"))):
    succ = 0
    for line in open(path, encoding="utf-8"):
        c = json.loads(line)
        temp = 1.0 if c["temperature"] is None else round(float(c["temperature"]), 2)
        usage = c.get("usage") or {}
        calls.append({"configuration": c["arm"], "provider": c["provider"], "model": c["model"], "prompt_id": c["prompt_id"],
                      "temperature": temp, "system_instruction": int(bool(c["system_used"])), "attempt": c["attempt"],
                      "ts_utc": c.get("ts_utc"), "requested_n": c.get("requested_n"), "n_retained": c.get("parsed_n") or 0,
                      "api_error": int(c.get("error") is not None), "returned_model": c.get("returned_model"),
                      "system_fingerprint": c.get("system_fingerprint"), "finish_reason": c.get("finish_reason"),
                      "completion_tokens": usage.get("completion_tokens"), "latency_s": c.get("latency_s")})
        if c.get("parsed_n"):
            succ += 1
            assert len(c["parsed"]) == c["parsed_n"]
            for pos, pw in enumerate(c["parsed"]):
                h = sha1u(pw)
                if c.get("parsed_sha1"): assert c["parsed_sha1"][pos] == h
                rows.append({"configuration": c["arm"], "provider": c["provider"], "model": c["model"], "prompt_id": c["prompt_id"],
                             "temperature": temp, "system_instruction": int(bool(c["system_used"])), "call_attempt": c["attempt"],
                             "call_ts_utc": c.get("ts_utc"), "returned_model": c.get("returned_model"),
                             "successful_call_seq": succ, "position_in_call": pos, "sha1": h, "length": len(pw),
                             "template": template_of(pw), "n_char_classes": len({char_class(ch) for ch in pw}), "_pw": pw})

N = pd.DataFrame(rows)
K = ["configuration", "model", "prompt_id", "temperature"]
N = N.sort_values(K + ["call_attempt", "position_in_call"]).reset_index(drop=True)
N["record_seq_in_condition"] = N.groupby(K).cumcount() + 1
N["repeat_occurrence_in_condition"] = N.groupby(K).sha1.transform(lambda s: s.duplicated(keep="first")).astype(int)
N["duplicate_member_in_condition"] = N.groupby(K).sha1.transform(lambda s: s.duplicated(keep=False)).astype(int)

def side(succ):
    calls_ = pd.unique(succ); first = set(calls_[: len(calls_) // 2])
    return np.where(pd.Series(succ).isin(first), "acquisition", "target")
N["side_call_midpoint"] = ""
for _, idx in N.groupby(K).groups.items():
    N.loc[idx, "side_call_midpoint"] = side(N.loc[idx, "successful_call_seq"].to_numpy())
first = N.record_seq_in_condition <= 100
N["first100"] = first.astype(int)
N["side_call_midpoint_first100"] = ""
for _, idx in N[first].groupby(K).groups.items():
    N.loc[idx, "side_call_midpoint_first100"] = side(N.loc[idx, "successful_call_seq"].to_numpy())

def maxsim(frame, groups):
    lines, keys = [], []
    for gid, (_, idx) in enumerate(frame.groupby(groups).groups.items()):
        uniq = list(dict.fromkeys(frame.loc[idx, "_pw"]))
        keys.append(uniq)
        lines.append(f"G {gid} {len(uniq)}")
        lines += [" ".join([str(len(u))] + [str(ord(ch)) for ch in u]) for u in uniq]
    out = subprocess.run([MAXSIM], input="\n".join(lines) + "\n", capture_output=True, text=True, check=True).stdout
    best = {}
    for ln in out.split("\n"):
        if ln:
            g, i, s = ln.split(); best[(keys[int(g)][int(i)], int(g))] = float(s)
    res = pd.Series(np.nan, index=frame.index)
    for gid, (_, idx) in enumerate(frame.groupby(groups).groups.items()):
        res.loc[idx] = [best[(p, gid)] for p in frame.loc[idx, "_pw"]]
    return res

ms_all = maxsim(N, K)
for t in (0.70, 0.80, 0.90):
    N[f"near_duplicate_{t:.2f}"] = (ms_all >= t - 1e-12).astype(int)
ms_100 = maxsim(N[first], K)
N["near_duplicate_0.80_first100"] = ""
N.loc[first, "near_duplicate_0.80_first100"] = (ms_100 >= 0.80 - 1e-12).astype(int).astype(str)

cnt = N[N.configuration.isin(["A_replication", "C_system_crossover"])].groupby(K).size().unstack("configuration")
keep = cnt[(cnt >= 100).all(axis=1)].reset_index()[["model", "prompt_id", "temperature"]]
keyset = set(map(tuple, keep.to_numpy()))
N["matched_condition"] = ""
ac = N.configuration.isin(["A_replication", "C_system_crossover"])
N.loc[ac, "matched_condition"] = [str(int((m, p, t) in keyset)) for m, p, t in N.loc[ac, ["model", "prompt_id", "temperature"]].itertuples(index=False)]

N.insert(0, "record_id", [f"N{i:05d}" for i in range(1, len(N) + 1)])
cols = ["record_id", "configuration", "provider", "model", "prompt_id", "temperature", "system_instruction", "call_attempt",
        "call_ts_utc", "returned_model", "successful_call_seq", "position_in_call", "record_seq_in_condition", "sha1", "length",
        "template", "n_char_classes", "repeat_occurrence_in_condition", "duplicate_member_in_condition",
        "near_duplicate_0.70", "near_duplicate_0.80", "near_duplicate_0.90", "side_call_midpoint", "first100",
        "side_call_midpoint_first100", "near_duplicate_0.80_first100", "matched_condition"]
N[cols].to_csv(os.path.join(OUT, "november_sha1_metadata.csv"), index=False)
C = pd.DataFrame(calls).sort_values(["configuration", "model", "prompt_id", "temperature", "attempt"])
C.to_csv(os.path.join(OUT, "november_calls_accounting.csv"), index=False)
assert not any("_pw" in c for c in cols)
print("records", len(N), "requests", len(C), "matched keys", len(keyset))
