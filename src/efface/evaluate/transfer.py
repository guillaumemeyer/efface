"""Statistics for a cross-scheme comparison.

Nothing here pools two schemes. Each arm keeps its own denominator, and a
paired comparison uses only the prompts the two arms share.
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from collections.abc import Sequence


def normalised_removal(*, control: float, observed: float) -> float:
    """Removal above the control cell, as a share of the available signal.

    The control cell is an identity attack. Its removal is the share of
    unedited watermarked documents that the detector already misses. That
    share is the floor of the measurement, not the ceiling, so the available
    signal is ``1 - control``.
    """
    available = 1.0 - control
    if available <= 0.0:
        raise ValueError("the control cell leaves no signal to remove")
    return max(0.0, min(1.0, (observed - control) / available))


def _ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start
        while end + 1 < len(order) and values[order[end + 1]] == values[order[start]]:
            end += 1
        average = (start + end) / 2.0 + 1.0
        for position in range(start, end + 1):
            ranks[order[position]] = average
        start = end + 1
    return ranks


def spearman(left: Sequence[float], right: Sequence[float]) -> float:
    """Spearman rank correlation, with average ranks for ties."""
    if len(left) != len(right):
        raise ValueError("the two sequences must have the same length")
    if len(left) < 2:
        raise ValueError("at least two points are needed")
    a, b = _ranks(left), _ranks(right)
    mean_a = sum(a) / len(a)
    mean_b = sum(b) / len(b)
    numerator = sum((x - mean_a) * (y - mean_b) for x, y in zip(a, b, strict=True))
    denom_a = sum((x - mean_a) ** 2 for x in a) ** 0.5
    denom_b = sum((y - mean_b) ** 2 for y in b) ** 0.5
    if denom_a == 0.0 or denom_b == 0.0:
        raise ValueError("a constant sequence has no rank correlation")
    return numerator / (denom_a * denom_b)


def mcnemar_exact(pairs: Sequence[tuple[bool, bool]]) -> float:
    """Two-sided exact McNemar p-value for paired removal flags.

    Each pair is ``(cell, baseline)`` for the same document. Only the
    documents where the two cells disagree carry information. The p-value is
    the two-sided exact binomial tail on those discordant counts.
    """
    if not pairs:
        raise ValueError("pairs must not be empty")
    arm_only = sum(1 for cell, base in pairs if cell and not base)
    base_only = sum(1 for cell, base in pairs if base and not cell)
    discordant = arm_only + base_only
    if discordant == 0:
        return 1.0
    tail = sum(math.comb(discordant, i) for i in range(min(arm_only, base_only) + 1))
    return min(1.0, 2.0 * tail / 2**discordant)


def paired_delta(
    arm: Sequence[tuple[str, bool]],
    base: Sequence[tuple[str, bool]],
    *,
    n_resamples: int = 2000,
    seed: int = 20261117,
) -> tuple[float, float, float]:
    """Mean per-prompt difference in removal, with a bootstrap interval.

    Documents are averaged inside a prompt first, so a prompt with several
    documents keeps its weight.
    """
    arm_by_prompt: dict[str, list[bool]] = defaultdict(list)
    base_by_prompt: dict[str, list[bool]] = defaultdict(list)
    for prompt_id, removed in arm:
        arm_by_prompt[prompt_id].append(bool(removed))
    for prompt_id, removed in base:
        base_by_prompt[prompt_id].append(bool(removed))
    shared = sorted(set(arm_by_prompt) & set(base_by_prompt))
    if not shared:
        raise ValueError("the two arms share no prompt")
    diffs = [
        sum(arm_by_prompt[p]) / len(arm_by_prompt[p])
        - sum(base_by_prompt[p]) / len(base_by_prompt[p])
        for p in shared
    ]
    observed = sum(diffs) / len(diffs)
    rng = random.Random(seed)
    draws = []
    for _ in range(n_resamples):
        sample = [diffs[rng.randrange(len(diffs))] for _ in diffs]
        draws.append(sum(sample) / len(sample))
    draws.sort()
    low = draws[int(0.025 * len(draws))]
    high = draws[int(0.975 * len(draws)) - 1]
    return observed, low, high
