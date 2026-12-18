from __future__ import annotations

import math
from typing import Any, Dict


def zxcvbn_features(pw: str, use_zxcvbn: bool = True) -> Dict[str, Any]:
    if not use_zxcvbn:
        return {
            "zxcvbn_score": None,
            "zxcvbn_guesses": None,
            "zxcvbn_guesses_log10": None,
        }

    try:
        from zxcvbn import zxcvbn
    except Exception:
        return {
            "zxcvbn_score": None,
            "zxcvbn_guesses": None,
            "zxcvbn_guesses_log10": None,
        }

    try:
        out = zxcvbn(pw)
        guesses = out.get("guesses")
        if guesses is None:
            guesses_log10 = None
        else:
            guesses_log10 = math.log10(max(float(guesses), 1.0))
        return {
            "zxcvbn_score": out.get("score"),
            "zxcvbn_guesses": guesses,
            "zxcvbn_guesses_log10": guesses_log10,
        }
    except Exception:
        return {
            "zxcvbn_score": None,
            "zxcvbn_guesses": None,
            "zxcvbn_guesses_log10": None,
        }
