"""The three-pass chain search (paper §5).

Pass 1 maps each tactic's swept intensities and names an operating intensity.
Pass 2 composes tactics with a diverse beam under four exclusion rules. Pass 3
moves a shortlist onto the preservation floor by trying one stronger intensity
per step.

The engine consumes measurements rather than running attacks itself: a scorer
maps a strategy to a removal rate and a preservation score. That keeps the
budget rules testable against a hand-computed fixture, and lets Week 3 feed the
same engine from a corpus run.

Every evaluated chain and every skipped extension is written to a JSON Lines
log, with the rule that decided the skip. `SearchEngine.log()` returns the
records; `write_log` serialises them.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from efface.search.config import SearchSettings
from efface.search.strategy import Strategy, strategy_key, strategy_slug


@dataclass(frozen=True)
class Measurement:
    """One evaluated chain: removal rate and mean preservation."""

    strategy: Strategy
    removal: float
    preservation: float
    n_documents: int = 0
    n_prompts: int = 0

    def __post_init__(self) -> None:
        if not 0.0 <= self.removal <= 1.0:
            raise ValueError(f"removal must lie in [0, 1], got {self.removal}")
        if not 0.0 <= self.preservation <= 1.0:
            raise ValueError(f"preservation must lie in [0, 1], got {self.preservation}")


Scorer = Callable[[Strategy], Measurement]


@dataclass
class Node:
    measurement: Measurement
    depth: int
    origin: str
    parent: Strategy | None = None
    admissible: bool = False
    dropped: bool = False
    not_extendable: bool = False

    @property
    def strategy(self) -> Strategy:
        return self.measurement.strategy


@dataclass
class SearchResult:
    recommended: Node | None
    shortlist: list[Node]
    beams: dict[int, list[Node]]
    operating: dict[str, float | None]
    events: list[dict[str, Any]] = field(default_factory=list)

    def summary(self) -> dict[str, Any]:
        def row(node: Node) -> dict[str, Any]:
            return {
                "strategy": strategy_slug(node.strategy),
                "depth": node.depth,
                "removal": round(node.measurement.removal, 6),
                "preservation": round(node.measurement.preservation, 6),
                "n_documents": node.measurement.n_documents,
                "n_prompts": node.measurement.n_prompts,
            }

        return {
            "recommended": row(self.recommended) if self.recommended else None,
            "shortlist": [row(node) for node in self.shortlist],
            "beams": {
                depth: [strategy_slug(node.strategy) for node in nodes]
                for depth, nodes in sorted(self.beams.items())
            },
            "operating_intensity": self.operating,
            "evaluated": sum(1 for event in self.events if event["event"] == "evaluated"),
            "skipped": sum(1 for event in self.events if event["event"] == "skipped"),
        }


class SearchEngine:
    """Run the three passes against a scorer and keep a full decision log."""

    def __init__(self, settings: SearchSettings, scorer: Scorer) -> None:
        self.settings = settings
        self.scorer = scorer
        self._nodes: dict[Strategy, Node] = {}
        self._events: list[dict[str, Any]] = []
        self.operating: dict[str, float | None] = {}
        self.beams: dict[int, list[Node]] = {}
        self.shortlist: list[Node] = []
        self._screened: set[Strategy] = set()

    @property
    def events(self) -> list[dict[str, Any]]:
        """Decision log written so far, including after a budget stop."""
        return list(self._events)

    def summary(self) -> dict[str, Any]:
        return self._summary()

    # ------------------------------------------------------------------ logging
    def _log(self, event: str, **fields: Any) -> None:
        self._events.append({"event": event, **fields})

    def _skip(self, strategy: Strategy, parent: Strategy, rule: str, detail: str) -> None:
        self._log(
            "skipped",
            strategy=strategy_slug(strategy),
            parent=strategy_slug(parent),
            rule=rule,
            detail=detail,
        )

    # --------------------------------------------------------------- evaluation
    def _node(self, strategy: Strategy, *, origin: str, parent: Strategy | None = None) -> Node:
        key = strategy_key(strategy)
        existing = self._nodes.get(key)
        if existing is not None:
            return existing
        measurement = self.scorer(key)
        if strategy_key(measurement.strategy) != key:
            raise ValueError("scorer returned a measurement for a different strategy")
        node = Node(
            measurement=Measurement(
                strategy=key,
                removal=measurement.removal,
                preservation=measurement.preservation,
                n_documents=measurement.n_documents,
                n_prompts=measurement.n_prompts,
            ),
            depth=len(key),
            origin=origin,
            parent=parent,
            admissible=self.settings.admissible(measurement.preservation),
        )
        self._nodes[key] = node
        self._log(
            "evaluated",
            strategy=strategy_slug(key),
            depth=node.depth,
            origin=origin,
            parent=strategy_slug(parent) if parent else None,
            removal=round(measurement.removal, 6),
            preservation=round(measurement.preservation, 6),
            admissible=node.admissible,
        )
        return node

    def _best_prefix_removal(self, strategy: Strategy) -> tuple[float | None, Strategy | None]:
        best: tuple[float, Strategy] | None = None
        for length in range(1, len(strategy)):
            prefix = strategy[:length]
            node = self._nodes.get(strategy_key(prefix))
            if node is None:
                continue
            if best is None or node.measurement.removal > best[0]:
                best = (node.measurement.removal, node.strategy)
        return (best[0], best[1]) if best else (None, None)

    # ------------------------------------------------------------- pass 1
    def _pass1(self) -> None:
        for tactic in self.settings.tactics:
            levels = self.settings.intensities[tactic]
            for level in levels:
                self._node(((tactic, level),), origin="intensity_map")
            admissible = [
                self._nodes[strategy_key(((tactic, level),))]
                for level in levels
                if self.settings.admissible(
                    self._nodes[strategy_key(((tactic, level),))].measurement.preservation
                )
            ]
            if not admissible:
                self.operating[tactic] = None
                self._log(
                    "operating_intensity",
                    tactic=tactic,
                    level=None,
                    rule="no_admissible_level",
                )
                continue
            chosen = max(
                admissible,
                key=lambda node: (
                    round(node.measurement.removal, 9),
                    round(node.measurement.preservation, 9),
                    -node.strategy[0][1],
                ),
            )
            level = chosen.strategy[0][1]
            self.operating[tactic] = level
            self._log(
                "operating_intensity",
                tactic=tactic,
                level=level,
                rule="highest_removal_within_tolerance",
                removal=round(chosen.measurement.removal, 6),
                preservation=round(chosen.measurement.preservation, 6),
            )

    # ------------------------------------------------------------- beam
    def _rank_removal(self, node: Node) -> tuple[float, float, str]:
        return (
            -round(node.measurement.removal, 9),
            -round(node.measurement.preservation, 9),
            strategy_slug(node.strategy),
        )

    def _final_family(self, node: Node) -> str:
        return self.settings.family(node.strategy[-1][0])

    def _select_beam(self, candidates: Iterable[Node]) -> list[Node]:
        pool = [
            node
            for node in candidates
            if node.admissible and not node.dropped and not node.not_extendable
        ]
        width = self.settings.beam_width
        if len(pool) <= width:
            return sorted(pool, key=self._rank_removal)
        removal_slots = width // 2
        preservation_slots = width // 4
        family_slots = width - removal_slots - preservation_slots
        kept: list[Node] = []
        remaining = sorted(pool, key=self._rank_removal)
        kept.extend(remaining[:removal_slots])
        remaining = remaining[removal_slots:]

        by_preservation = sorted(
            remaining,
            key=lambda node: (
                -round(node.measurement.preservation, 9),
                -round(node.measurement.removal, 9),
                strategy_slug(node.strategy),
            ),
        )
        chosen = by_preservation[:preservation_slots]
        kept.extend(chosen)
        chosen_keys = {node.strategy for node in chosen}
        remaining = [node for node in remaining if node.strategy not in chosen_keys]

        used_families = {self._final_family(node) for node in kept}
        diverse: list[Node] = []
        for node in sorted(remaining, key=self._rank_removal):
            if len(diverse) == family_slots:
                break
            family = self._final_family(node)
            if family in used_families:
                continue
            diverse.append(node)
            used_families.add(family)
        kept.extend(diverse)
        remaining = [node for node in remaining if node not in diverse]

        if len(kept) < width:
            kept.extend(sorted(remaining, key=self._rank_removal)[: width - len(kept)])
        return kept[:width]

    # ------------------------------------------------------------- exclusions
    def _headroom_ok(self, parent: Node, tactic: str) -> tuple[bool, float, float]:
        lowest = self.settings.intensities[tactic][0]
        base = self._nodes[strategy_key(((tactic, lowest),))]
        predicted = parent.measurement.preservation + base.measurement.preservation - 1.0
        admissible = predicted >= self.settings.floor - self.settings.headroom_margin
        return admissible, predicted, base.measurement.preservation

    def _extend(
        self,
        parent: Node,
        tactic: str,
        *,
        origin: str,
        depth: int,
        screened: bool = False,
    ) -> Node | None:
        level = self.operating.get(tactic)
        if level is None:
            self._skip(
                parent.strategy + ((tactic, self.settings.intensities[tactic][0]),),
                parent.strategy,
                "no_operating_intensity",
                "tactic has no admissible depth-one level",
            )
            return None
        strategy = parent.strategy + ((tactic, level),)
        # Rule 1: never extend a prefix below the floor.
        if not parent.admissible:
            self._skip(
                strategy,
                parent.strategy,
                "floor",
                f"prefix preservation {parent.measurement.preservation:.3f} < "
                f"{self.settings.floor_with_tolerance:.3f}",
            )
            return None
        # A screened pair that failed the screen is not extended further.
        if parent.strategy in self._screened and parent.not_extendable:
            self._skip(
                strategy,
                parent.strategy,
                "screen_no_gain",
                "screened pair did not beat its better length-one prefix",
            )
            return None
        # Rule 2: additive headroom prediction at the mildest swept level.
        ok, predicted, base = self._headroom_ok(parent, tactic)
        if not ok:
            self._skip(
                strategy,
                parent.strategy,
                "headroom",
                f"predicted {predicted:.3f} < "
                f"{self.settings.floor - self.settings.headroom_margin:.3f} "
                f"(prefix {parent.measurement.preservation:.3f} + tact {base:.3f} - 1)",
            )
            return None
        node = self._node(strategy, origin=origin, parent=parent.strategy)
        # Rule 4: a measured step must buy more than the gap over its best prefix.
        if depth >= 2 and not node.dropped:
            best, best_strategy = self._best_prefix_removal(strategy)
            if best is not None and node.measurement.removal - best <= self.settings.gap + 1e-12:
                node.dropped = True
                self._log(
                    "dropped",
                    strategy=strategy_slug(strategy),
                    rule="no_gain",
                    detail=(
                        f"removal {node.measurement.removal:.3f} does not exceed "
                        f"{strategy_slug(best_strategy)} at {best:.3f} by "
                        f"{self.settings.gap:.3f}"
                    ),
                )
        return node

    def _order_screen(self) -> list[Node]:
        """Rule 3: score the declared pairs before the beam grows past depth one."""
        pairs = self.settings.order_screen.pairs()
        nodes = []
        for first, second in pairs:
            level_first = self.operating[first]
            level_second = self.operating[second]
            if level_first is None or level_second is None:
                lowest_first = self.settings.intensities[first][0]
                lowest_second = self.settings.intensities[second][0]
                self._skip(
                    ((first, lowest_first), (second, lowest_second)),
                    ((first, lowest_first),),
                    "no_operating_intensity",
                    "screened tactic has no admissible depth-one level",
                )
                continue
            strategy = ((first, level_first), (second, level_second))
            key = strategy_key(strategy)
            self._screened.add(key)
            node = self._node(strategy, origin="order_screen")
            best, best_strategy = self._best_prefix_removal(strategy)
            margin = self.settings.order_screen.margin
            if best is not None and node.measurement.removal - best <= margin + 1e-12:
                node.not_extendable = True
                self._log(
                    "screen_no_gain",
                    strategy=strategy_slug(strategy),
                    better_prefix=strategy_slug(best_strategy) if best_strategy else None,
                    removal=round(node.measurement.removal, 6),
                    prefix_removal=round(best, 6),
                )
            nodes.append(node)
        return nodes

    # ------------------------------------------------------------- run
    def run(self) -> SearchResult:
        self._pass1()
        depth_one = [
            self._nodes[strategy_key(((tactic, self.operating[tactic]),))]
            for tactic in self.settings.tactics
            if self.operating[tactic] is not None
        ]
        self.beams[1] = self._select_beam(depth_one)
        self._log(
            "beam",
            depth=1,
            members=[strategy_slug(node.strategy) for node in self.beams[1]],
        )

        for depth in range(2, self.settings.max_depth + 1):
            candidates: list[Node] = []
            if depth == 2:
                candidates.extend(self._order_screen())
            for parent in self.beams[depth - 1]:
                for tactic in self.settings.tactics:
                    if depth == 2:
                        # The order screen has already measured these pairs.
                        level = self.operating[tactic]
                        if level is None:
                            continue
                        pair = parent.strategy + ((tactic, level),)
                        if strategy_key(pair) in self._screened:
                            continue
                    node = self._extend(
                        parent, tactic, origin=f"beam_depth{depth}", depth=depth
                    )
                    if node is not None:
                        candidates.append(node)
            unique = {node.strategy: node for node in candidates}
            self.beams[depth] = self._select_beam(unique.values())
            self._log(
                "beam",
                depth=depth,
                members=[strategy_slug(node.strategy) for node in self.beams[depth]],
            )
            if not self.beams[depth]:
                self._log("stopped", depth=depth, reason="empty_beam")
                break

        self.shortlist = self._pass3()
        self._log(
            "shortlist",
            chains=[strategy_slug(node.strategy) for node in self.shortlist],
        )
        recommended = max(
            self.shortlist,
            key=lambda node: (
                round(node.measurement.removal, 9),
                round(node.measurement.preservation, 9),
                len(node.strategy),
            ),
            default=None,
        )
        self._log(
            "result",
            recommended=strategy_slug(recommended.strategy) if recommended else None,
            summary=self._summary(),
        )
        return SearchResult(
            recommended=recommended,
            shortlist=self.shortlist,
            beams=self.beams,
            operating=self.operating,
            events=self._events,
        )

    def _pass3(self) -> list[Node]:
        admissible = [
            node
            for node in self._nodes.values()
            if node.admissible and not node.dropped and node.depth <= self.settings.max_depth
        ]
        admissible.sort(key=self._rank_removal)
        shortlist: list[Node] = []
        seen_sequences: set[tuple[str, ...]] = set()
        for node in admissible:
            sequence = tuple(tactic for tactic, _ in node.strategy)
            if sequence in seen_sequences:
                # One entry per ordered tactic sequence; pass 3 chooses the
                # intensity, so a weaker level of the same chain is redundant.
                continue
            seen_sequences.add(sequence)
            shortlist.append(node)
            if len(shortlist) == self.settings.shortlist_size:
                break
        singles = sorted(
            (node for node in admissible if node.depth == 1), key=self._rank_removal
        )
        if singles and all(node.strategy != singles[0].strategy for node in shortlist):
            shortlist.append(singles[0])

        adjusted: list[Node] = []
        for node in shortlist:
            current = node
            for index, (tactic, level) in enumerate(node.strategy):
                stronger = self.settings.stronger_level(tactic, level)
                if stronger is None:
                    continue
                trial = (
                    current.strategy[:index]
                    + ((tactic, stronger),)
                    + current.strategy[index + 1 :]
                )
                candidate = self._node(trial, origin="shortlist", parent=current.strategy)
                keep = (
                    candidate.admissible
                    and candidate.measurement.removal
                    >= current.measurement.removal + self.settings.gap - 1e-12
                )
                self._log(
                    "shortlist_step",
                    strategy=strategy_slug(current.strategy),
                    step=index,
                    tactic=tactic,
                    from_level=level,
                    to_level=stronger,
                    removal=round(candidate.measurement.removal, 6),
                    preservation=round(candidate.measurement.preservation, 6),
                    kept=keep,
                )
                if keep:
                    current = candidate
            adjusted.append(current)
        return adjusted

    def _summary(self) -> dict[str, Any]:
        return SearchResult(None, [], self.beams, self.operating, self._events).summary()


def write_log(events: Sequence[dict[str, Any]], path: str | Path) -> int:
    """Write the decision log as JSON Lines; return the record count."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        for event in events:
            handle.write(json.dumps(event, ensure_ascii=False, sort_keys=False) + "\n")
    return len(events)


def measurements_from_jsonl(path: str | Path) -> dict[Strategy, Measurement]:
    """Read ``strategy``, ``removal``, ``preservation`` rows into a scorer table."""
    table: dict[Strategy, Measurement] = {}
    with Path(path).open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            steps: Strategy = tuple(
                (step["tactic"], float(step["intensity"])) for step in row["strategy"]
            )
            table[strategy_key(steps)] = Measurement(
                strategy=strategy_key(steps),
                removal=float(row["removal"]),
                preservation=float(row["preservation"]),
                n_documents=int(row.get("n_documents", 0)),
                n_prompts=int(row.get("n_prompts", 0)),
            )
    return table


def table_scorer(table: dict[Strategy, Measurement]) -> Scorer:
    """Scorer over precomputed measurements; a missing chain is a hard error."""

    def score(strategy: Strategy) -> Measurement:
        try:
            return table[strategy_key(strategy)]
        except KeyError:
            raise KeyError(
                f"no measurement for {strategy_slug(strategy)}; the search needs it"
            ) from None

    return score
