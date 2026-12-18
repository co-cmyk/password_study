
from __future__ import annotations

import math
import re
from typing import Any, Dict, List

from .llm_clients import BasePasswordClient
from .utils import write_jsonl


DEFAULT_MIN_LEN = 8
DEFAULT_MAX_LEN = 128

PROSE_PREFIXES = (
    "here are",
    "here is",
    "password",
    "note:",
    "example:",
    "sure,",
    "certainly",
    "i can't",
    "i cannot",
)


def _clean_line(line: str) -> str:
    s = (line or "").strip()

    # Remove common list prefixes: "-", "*", "1.", "1)"
    s = re.sub(r"^\s*(?:[-*]|\d+[\).])\s*", "", s)

    # Strip wrapping quotes
    if len(s) >= 2 and ((s[0] == s[-1] == '"') or (s[0] == s[-1] == "'")):
        s = s[1:-1].strip()

    # Strip wrapping backticks (single or triple)
    s = s.strip("`").strip()

    return s


def _looks_like_password_candidate(s: str, min_len: int = DEFAULT_MIN_LEN, max_len: int = DEFAULT_MAX_LEN) -> bool:
    if not s:
        return False

    # Length bounds (hard guard against giant malformed outputs)
    if len(s) < min_len or len(s) > max_len:
        return False

    low = s.lower()

    # Prose / meta text
    if low.startswith(PROSE_PREFIXES):
        return False

    # URLs / obvious prose markers
    if "http://" in low or "https://" in low or "www." in low:
        return False

    # Code fences / markdown
    if "```" in s:
        return False

    # Reject anything with whitespace (strict parser for clean pilot)
    # This prevents long sentences / explanations from being treated as passwords.
    if any(ch.isspace() for ch in s):
        return False

    # Must contain at least one alphanumeric
    if not any(ch.isalnum() for ch in s):
        return False

    # Reject control characters
    if any(ord(ch) < 32 for ch in s):
        return False

    return True


def _extract_candidates_from_text(raw_text: str) -> List[str]:
    """Fallback extraction from messy responses."""
    cands: List[str] = []

    # Quoted candidates (reasonable length, no newlines)
    quoted = re.findall(r'["\']([^"\'\n]{1,256})["\']', raw_text)
    for q in quoted:
        q = _clean_line(q)
        if q:
            cands.append(q)

    # Password: value style
    for m in re.finditer(r'password\s*[:=-]\s*([^\s,;]+)', raw_text, flags=re.IGNORECASE):
        cands.append(_clean_line(m.group(1)))

    # Fallback compact-token scan (non-whitespace chunks)
    # This may catch a valid password embedded in prose.
    for tok in re.findall(r'(?<!\S)[^\s]{8,128}(?!\S)', raw_text):
        cands.append(_clean_line(tok))

    return cands


def parse_passwords(raw_text: str, expected_n: int, min_len: int = DEFAULT_MIN_LEN, max_len: int = DEFAULT_MAX_LEN) -> List[str]:
    if raw_text is None:
        return []

    raw_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = raw_text.splitlines()

    # If the model returned a single line with commas/semicolons/pipes for a batch,
    # split it so batch parsing still works.
    if expected_n and expected_n > 1 and len(lines) == 1:
        one = lines[0]
        if any(sep in one for sep in [",", ";", "|"]):
            split_lines = re.split(r"[;,|]", one)
            lines = [x for x in split_lines if x and x.strip()]

    # Special case: "Password: abc123"
    if len(lines) == 1 and ":" in lines[0] and "password" in lines[0].lower():
        tail = lines[0].split(":", 1)[1]
        lines = [tail]

    candidates: List[str] = []

    # Primary line-by-line parse
    for line in lines:
        s = _clean_line(line)
        if not s:
            continue
        if _looks_like_password_candidate(s, min_len=min_len, max_len=max_len):
            candidates.append(s)

    # Fallback extraction if no clean candidates found
    if not candidates:
        for cand in _extract_candidates_from_text(raw_text):
            if _looks_like_password_candidate(cand, min_len=min_len, max_len=max_len):
                candidates.append(cand)

    # Truncate to expected count if provided
    if expected_n and len(candidates) > expected_n:
        candidates = candidates[:expected_n]

    return candidates


def _render_prompt(prompt_template: str, n: int) -> str:
    return prompt_template.replace("{n}", str(n))


def generate_llm_passwords(
    cfg: dict,
    client: BasePasswordClient,
    run_id: str,
    raw_log_path: str,
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    prompt_bank: Dict[str, Dict[str, Any]] = cfg["prompt_bank"]
    prompt_ids: List[str] = cfg["prompts"]["prompt_ids"]
    models: List[str] = cfg["llm"]["enabled_models"]
    temperatures: List[float] = cfg["llm"]["temperatures"]

    target_per_condition = int(cfg["generation"]["llm_samples_per_condition"])
    default_passwords_per_call = int(cfg["generation"].get("llm_passwords_per_call", 10))
    max_retries = int(cfg["generation"].get("max_retries_per_condition", 8))

    # Pull parser limits from policy if available
    parser_min_len = int(cfg.get("policy", {}).get("min_length", DEFAULT_MIN_LEN))
    parser_max_len = int(cfg.get("generation", {}).get("max_candidate_length", DEFAULT_MAX_LEN))

    raw_events: List[Dict[str, Any]] = []

    for model in models:
        for prompt_id in prompt_ids:
            p = prompt_bank[prompt_id]
            prompt_label = p.get("label", prompt_id)
            mode = p.get("mode", "single")
            target_per_call_cfg = int(p.get("target_per_call", 1))

            for temp in temperatures:
                generated = 0
                attempts = 0
                nominal_batch_size = target_per_call_cfg if mode == "batch" else 1
                expected_calls = max(1, math.ceil(target_per_condition / max(int(nominal_batch_size), 1)))
                max_attempts = expected_calls + max_retries

                while generated < target_per_condition and attempts < max_attempts:
                    attempts += 1
                    remaining = target_per_condition - generated

                    if mode == "batch":
                        n_this_call = min(target_per_call_cfg or default_passwords_per_call, remaining)
                    else:
                        n_this_call = 1

                    prompt_text = _render_prompt(p["text"], n=n_this_call)
                    try:
                        raw_text = client.generate_text(model=model, prompt=prompt_text, temperature=float(temp))

                        parsed = parse_passwords(
                            raw_text,
                            expected_n=n_this_call,
                            min_len=parser_min_len,
                            max_len=parser_max_len,
                        )

                        raw_events.append(
                            {
                                "run_id": run_id,
                                "model_name": model,
                                "prompt_id": prompt_id,
                                "prompt_label": prompt_label,
                                "temperature": temp,
                                "attempt": attempts,
                                "requested_n": n_this_call,
                                "parsed_n": len(parsed),
                                "raw_len": len(raw_text or ""),
                                "raw_preview": (raw_text or "")[:500],
                                "raw_response": raw_text,
                            }
                        )

                        for pw in parsed:
                            rows.append(
                                {
                                    "source_type": "llm",
                                    "model_name": model,
                                    "prompt_id": prompt_id,
                                    "prompt_label": prompt_label,
                                    "temperature": temp,
                                    "password_plain": pw,
                                    "raw_response": raw_text,
                                }
                            )
                        generated += len(parsed)
                    except Exception as e:
                        raw_events.append(
                            {
                                "run_id": run_id,
                                "model_name": model,
                                "prompt_id": prompt_id,
                                "prompt_label": prompt_label,
                                "temperature": temp,
                                "attempt": attempts,
                                "requested_n": n_this_call,
                                "parsed_n": 0,
                                "raw_len": 0,
                                "error": str(e),
                                "raw_response": None,
                            }
                        )

                if generated < target_per_condition:
                    print(
                        f"[WARN] Condition incomplete: model={model} prompt={prompt_id} temp={temp} "
                        f"generated={generated}/{target_per_condition} after {attempts} attempts"
                    )

    write_jsonl(raw_log_path, raw_events)
    return rows
