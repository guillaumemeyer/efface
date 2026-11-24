"""Search settings loaded from `configs/search.yaml` and `configs/tactics.yaml`.

The engine reads every budget rule from here so that a change to a threshold is
a change to a config file, not to code. Values mirror `PREREGISTRATION.md` and
may only change through a dated deviation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from efface.config import load
from efface.search.strategy import ALL_TACTICS, CONTROL_TACTIC


@dataclass(frozen=True)
class OrderScreen:
    local_edits: tuple[str, ...]
    full_stream: tuple[str, ...]
    self_chain: tuple[str, ...]
    margin: float
    declared_pairs: int

    def pairs(self) -> list[tuple[str, str]]:
        """The screened ordered pairs, deduplicated, in a stable order."""
        seen: set[tuple[str, str]] = set()
        ordered: list[tuple[str, str]] = []

        def add(first: str, second: str) -> None:
            pair = (first, second)
            if pair not in seen:
                seen.add(pair)
                ordered.append(pair)

        for local in self.local_edits:
            for full in self.full_stream:
                add(local, full)
                add(full, local)
        for index, first in enumerate(self.full_stream):
            for second in self.full_stream[index + 1 :]:
                add(first, second)
                add(second, first)
        for tactic in self.self_chain:
            add(tactic, tactic)
        if len(ordered) != self.declared_pairs:
            raise ValueError(
                f"order screen builds {len(ordered)} pairs but config declares "
                f"{self.declared_pairs}"
            )
        return ordered


@dataclass(frozen=True)
class SearchSettings:
    tactics: tuple[str, ...]
    intensities: dict[str, tuple[float, ...]]
    beam_width: int
    max_depth: int
    floor: float
    epsilon: float
    headroom_margin: float
    gap: float
    shortlist_size: int
    shortlist_intensity_step: float
    order_screen: OrderScreen
    families: dict[str, str] = field(default_factory=dict)

    @property
    def floor_with_tolerance(self) -> float:
        return self.floor - self.epsilon

    def admissible(self, preservation: float) -> bool:
        return preservation >= self.floor_with_tolerance - 1e-12

    def family(self, tactic: str) -> str:
        return self.families.get(tactic, "other")

    def stronger_level(self, tactic: str, level: float) -> float | None:
        """The next stronger swept intensity, or None at the strongest level."""
        levels = [value for value in self.intensities[tactic] if value > level + 1e-12]
        return min(levels) if levels else None


def load_settings(
    search_path: str | Path = "configs/search.yaml",
    tactics_path: str | Path = "configs/tactics.yaml",
) -> SearchSettings:
    search = load(search_path)
    tactics_config = load(tactics_path)
    tactics = tuple(
        name
        for name in ALL_TACTICS
        if name != CONTROL_TACTIC and name in tactics_config.get("tactics", {})
    )
    missing = [name for name in ALL_TACTICS if name != CONTROL_TACTIC and name not in tactics]
    if missing:
        raise ValueError(f"tactics.yaml is missing {missing}")

    intensities = {}
    for name in tactics:
        swept = tactics_config["tactics"][name].get("swept") or [
            tactics_config["tactics"][name]["default"]
        ]
        intensities[name] = tuple(sorted(float(value) for value in swept))

    screen = search["order_screen"]
    settings = SearchSettings(
        tactics=tactics,
        intensities=intensities,
        beam_width=int(search["beam_width"]),
        max_depth=int(search["max_depth"]),
        floor=float(search["semantic_floor"]),
        epsilon=float(search["floor_tolerance"]),
        headroom_margin=float(search["headroom_margin"]),
        gap=float(search["minimum_detectable_difference"]),
        shortlist_size=int(search["shortlist_size"]),
        shortlist_intensity_step=float(search["shortlist_intensity_step"]),
        order_screen=OrderScreen(
            local_edits=tuple(screen["local_edits"]),
            full_stream=tuple(screen["full_stream"]),
            self_chain=tuple(screen["self_chain"]),
            margin=float(screen["margin"]),
            declared_pairs=int(screen["pairs"]),
        ),
        families=FAMILIES,
    )
    screened = (
        settings.order_screen.local_edits
        + settings.order_screen.full_stream
        + settings.order_screen.self_chain
    )
    unknown = [name for name in screened if name not in tactics]
    if unknown:
        raise ValueError(f"order screen names unknown tactics {unknown}")
    return settings


# The four families named in paper §5. A later step only counts as diverse when
# it changes the family of the final step.
FAMILIES: dict[str, str] = {
    "instruction_paraphrase": "paraphrase",
    "discourse_paraphrase": "paraphrase",
    "backtranslate_single": "back_translation",
    "backtranslate_multi": "back_translation",
    "synonym_substitution": "token_edits",
    "random_edits": "token_edits",
    "typo_noise": "token_edits",
    "mlm_infill": "token_edits",
    "style_normalisation": "token_edits",
    "document_rewrite": "regeneration",
    "crosslingual_generation": "regeneration",
    "regeneration": "regeneration",
}


def settings_dict(settings: SearchSettings) -> dict[str, Any]:
    """Serialisable form, recorded with every search run."""
    return {
        "tactics": list(settings.tactics),
        "intensities": {name: list(levels) for name, levels in settings.intensities.items()},
        "beam_width": settings.beam_width,
        "max_depth": settings.max_depth,
        "semantic_floor": settings.floor,
        "floor_tolerance": settings.epsilon,
        "headroom_margin": settings.headroom_margin,
        "minimum_detectable_difference": settings.gap,
        "shortlist_size": settings.shortlist_size,
        "shortlist_intensity_step": settings.shortlist_intensity_step,
        "order_screen": {
            "local_edits": list(settings.order_screen.local_edits),
            "full_stream": list(settings.order_screen.full_stream),
            "self_chain": list(settings.order_screen.self_chain),
            "margin": settings.order_screen.margin,
            "pairs": settings.order_screen.declared_pairs,
        },
        "families": settings.families,
    }
