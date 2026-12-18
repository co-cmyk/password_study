from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, Iterable, Tuple

import requests


class HIBPClient:
    def __init__(
        self,
        cache_dir: str | Path,
        add_padding: bool = True,
        timeout_seconds: int = 30,
        rate_limit_seconds: float = 0.2,
        use_cache: bool = True,
    ) -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.add_padding = add_padding
        self.timeout_seconds = timeout_seconds
        self.rate_limit_seconds = rate_limit_seconds
        self.use_cache = use_cache
        self.session = requests.Session()
        self._last_call_ts = 0.0

    def _cache_path(self, prefix: str) -> Path:
        return self.cache_dir / f"{prefix.upper()}.txt"

    def _sleep_if_needed(self) -> None:
        elapsed = time.time() - self._last_call_ts
        if elapsed < self.rate_limit_seconds:
            time.sleep(self.rate_limit_seconds - elapsed)

    def fetch_range(self, prefix: str) -> str:
        prefix = prefix.upper()
        cache_path = self._cache_path(prefix)

        if self.use_cache and cache_path.exists():
            return cache_path.read_text(encoding="utf-8")

        self._sleep_if_needed()
        headers = {"User-Agent": "ai-password-study/0.1"}
        if self.add_padding:
            headers["Add-Padding"] = "true"

        url = f"https://api.pwnedpasswords.com/range/{prefix}"
        r = self.session.get(url, headers=headers, timeout=self.timeout_seconds)
        self._last_call_ts = time.time()
        r.raise_for_status()
        text = r.text

        if self.use_cache:
            cache_path.write_text(text, encoding="utf-8")
        return text

    def breach_count_for_sha1(self, sha1_upper: str) -> int:
        sha1_upper = sha1_upper.upper()
        prefix, suffix = sha1_upper[:5], sha1_upper[5:]
        text = self.fetch_range(prefix)
        for line in text.splitlines():
            if ":" not in line:
                continue
            returned_suffix, count = line.split(":", 1)
            if returned_suffix.strip().upper() == suffix:
                try:
                    return int(count.strip())
                except ValueError:
                    return 0
        return 0


def breach_counts_for_hashes(hash_iter: Iterable[str], client: HIBPClient) -> Dict[str, int]:
    """Efficiently fetch by unique SHA1 and prefix cache."""
    uniq_hashes = sorted(set(h.upper() for h in hash_iter if isinstance(h, str) and len(h) >= 6))
    out: Dict[str, int] = {}
    for h in uniq_hashes:
        out[h] = client.breach_count_for_sha1(h)
    return out
