from __future__ import annotations

import string
from typing import Dict


def char_class_features(pw: str) -> Dict[str, int]:
    has_lower = any(c.islower() for c in pw)
    has_upper = any(c.isupper() for c in pw)
    has_digit = any(c.isdigit() for c in pw)
    has_symbol = any(c in string.punctuation for c in pw)
    return {
        "has_lower": int(has_lower),
        "has_upper": int(has_upper),
        "has_digit": int(has_digit),
        "has_symbol": int(has_symbol),
        "char_classes_count": int(has_lower) + int(has_upper) + int(has_digit) + int(has_symbol),
    }


def policy_features(pw: str, min_length: int = 12, recommended_length: int = 15) -> Dict[str, int]:
    return {
        "length": len(pw),
        "meets_min_length": int(len(pw) >= min_length),
        "meets_recommended_length": int(len(pw) >= recommended_length),
    }
