from __future__ import annotations

import re
from typing import Dict

# Keep these transparent and interpretable for the paper
_SEASON_RE = re.compile(r"(spring|summer|autumn|winter)\s*[-_]?\s*(19|20)?\d{2}", re.IGNORECASE)
_YEAR_SUFFIX_RE = re.compile(r"(19|20)\d{2}[!@#$%^&*()_+\-=]?\s*$")
_WORD_123_RE = re.compile(r"[A-Za-z]{3,}123[!@#$%^&*()_+\-=]?\s*$")
_REPEATED_CHAR_RE = re.compile(r"(.)\1{2,}")
_LEETY_RE = re.compile(r"[@$01357]")
_KEYBOARD_WALKS = ("qwerty", "asdf", "zxcv", "12345", "password")

def pattern_features(pw: str) -> Dict[str, int]:
    low = pw.lower()
    return {
        "contains_season_year": int(bool(_SEASON_RE.search(pw))),
        "contains_year_suffix": int(bool(_YEAR_SUFFIX_RE.search(pw))),
        "contains_word_123": int(bool(_WORD_123_RE.search(pw))),
        "contains_repeated_chars": int(bool(_REPEATED_CHAR_RE.search(pw))),
        "contains_keyboard_walk": int(any(k in low for k in _KEYBOARD_WALKS)),
        "possible_leetspeak": int(bool(_LEETY_RE.search(pw))),
    }
