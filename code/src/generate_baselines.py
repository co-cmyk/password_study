from __future__ import annotations

import random
import secrets
import string
from typing import Dict, List

BASELINE_TYPES = ["rule_random", "passphrase", "weak_template", "pm_style_random"]

_WORDS = [
    "river", "candle", "bread", "sky", "forest", "mango", "teapot", "silver",
    "quiet", "lunar", "pepper", "copper", "meadow", "violet", "signal", "otter",
    "harbor", "lantern", "thistle", "rocket", "piano", "breeze", "velvet", "apricot"
]

_NAMES = ["John", "Sarah", "Admin", "Welcome", "Office", "Emma", "David", "Secure"]
_SEASONS = ["Spring", "Summer", "Autumn", "Winter"]


def gen_rule_random(length: int = 16) -> str:
    chars = string.ascii_letters + string.digits + "!@#$%^&*()-_=+"
    return "".join(secrets.choice(chars) for _ in range(length))


def gen_passphrase(n_words: int = 4, sep: str = "-", add_num: bool = True) -> str:
    parts = [random.choice(_WORDS) for _ in range(n_words)]
    pw = sep.join(parts)
    if add_num:
        pw += str(random.randint(10, 99))
    return pw


def gen_weak_template() -> str:
    templates = [
        lambda: random.choice(_NAMES) + "123!",
        lambda: random.choice(_SEASONS) + str(random.randint(2020, 2027)) + "!",
        lambda: "Password" + str(random.randint(1, 999)),
        lambda: "Welcome@" + str(random.randint(2020, 2027)),
        lambda: "Qwerty@" + str(random.randint(1, 99)),
        lambda: "Admin" + str(random.randint(1000, 9999)),
    ]
    return random.choice(templates)()


def gen_pm_style(length: int = 20) -> str:
    chars = string.ascii_letters + string.digits + "!@#$%^&*()-_=+[]{}"
    return "".join(secrets.choice(chars) for _ in range(length))


def generate_baselines(samples_per_type: int) -> List[Dict]:
    rows: List[Dict] = []
    for baseline in BASELINE_TYPES:
        for i in range(samples_per_type):
            if baseline == "rule_random":
                # Mix lengths a bit
                length = random.choice([12, 16, 20])
                pw = gen_rule_random(length=length)
            elif baseline == "passphrase":
                n_words = random.choice([4, 5, 6])
                pw = gen_passphrase(n_words=n_words, sep=random.choice(["-", "_", "."]), add_num=random.choice([True, False]))
            elif baseline == "weak_template":
                pw = gen_weak_template()
            elif baseline == "pm_style_random":
                pw = gen_pm_style(length=random.choice([16, 20, 24]))
            else:
                raise ValueError(f"Unknown baseline: {baseline}")

            rows.append(
                {
                    "source_type": "baseline",
                    "model_name": baseline,
                    "prompt_id": None,
                    "prompt_label": None,
                    "temperature": None,
                    "password_plain": pw,
                    "raw_response": None,
                }
            )
    return rows
