from __future__ import annotations

import math
from collections import Counter


def counter_to_probabilities(counter: Counter[str]) -> dict[str, float]:
    total = sum(counter.values())
    if total == 0:
        return {}
    return {token: count / total for token, count in counter.items()}


def shannon_entropy(counter: Counter[str]) -> float:
    probabilities = counter_to_probabilities(counter)
    return -sum(p * math.log2(p) for p in probabilities.values() if p > 0)


def top_items(counter: Counter[str], top_k: int = 50) -> list[tuple[str, int]]:
    return counter.most_common(top_k)