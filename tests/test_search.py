"""The three-pass search against a hand-computed fixture (W2.9).

The fixture is small enough to trace by hand: four tactics, one with two
intensities, an additive preservation cost, one order interaction, and one
screened pair that gains exactly the minimum detectable difference. Every
number in the assertions below was computed on paper before the test ran.
"""

from __future__ import annotations

from dataclasses import replace

from efface.search.config import OrderScreen, SearchSettings, load_settings
from efface.search.passes import Measurement, SearchEngine, strategy_key
from efface.search.strategy import Strategy

FAMILIES = {
    "t1": "paraphrase",
    "t2": "token_edits",
    "t3": "regeneration",
    "t4": "back_translation",
}

COST = {"t1": 0.00, "t2": 0.20, "t3": 0.10, "t4": 0.20}
REMOVAL = {"t1": 0.04, "t2": 0.30, "t3": 0.25, "t4": 0.10}


def fixture_settings(**overrides) -> SearchSettings:
    settings = SearchSettings(
        tactics=("t1", "t2", "t3", "t4"),
        intensities={"t1": (0.5, 1.0), "t2": (1.0,), "t3": (1.0,), "t4": (1.0,)},
        beam_width=8,
        max_depth=2,
        floor=0.80,
        epsilon=0.02,
        headroom_margin=0.10,
        gap=0.05,
        shortlist_size=5,
        shortlist_intensity_step=0.05,
        order_screen=OrderScreen(
            local_edits=("t2",),
            full_stream=("t3",),
            self_chain=("t1", "t3"),
            margin=0.05,
            declared_pairs=4,
        ),
        families=FAMILIES,
    )
    return replace(settings, **overrides)


def fixture_scorer(strategy: Strategy) -> Measurement:
    preservation = 1.0 - 0.02 * len(strategy) - sum(COST[tactic] for tactic, _ in strategy)
    removal = sum(
        REMOVAL[tactic] * (0.5 if tactic == "t1" and level == 0.5 else 1.0)
        for tactic, level in strategy
    )
    tactics = [tactic for tactic, _ in strategy]
    if "t2" in tactics and "t3" in tactics and tactics.index("t2") < tactics.index("t3"):
        removal += 0.10
    removal += 0.01 * (len(strategy) - 1)
    return Measurement(
        strategy=strategy_key(strategy),
        removal=round(removal, 9),
        preservation=round(preservation, 9),
        n_documents=100,
        n_prompts=40,
    )


def run_fixture(**overrides):
    engine = SearchEngine(fixture_settings(**overrides), fixture_scorer)
    return engine.run()


def slugs(nodes) -> list[str]:
    from efface.search.strategy import strategy_slug

    return [strategy_slug(node.strategy) for node in nodes]


def test_operating_intensity_uses_highest_removal_within_tolerance() -> None:
    result = run_fixture()
    assert result.operating == {"t1": 1.0, "t2": 1.0, "t3": 1.0, "t4": 1.0}


def test_depth_one_beam_is_every_admissible_single() -> None:
    result = run_fixture()
    assert slugs(result.beams[1]) == ["t2@1", "t3@1", "t4@1", "t1@1"]


def test_depth_two_beam_keeps_only_the_pair_that_clears_the_gap() -> None:
    result = run_fixture()
    assert slugs(result.beams[2]) == ["t1@1+t3@1"]


def test_headroom_rule_skips_an_extension_before_it_runs() -> None:
    result = run_fixture()
    skipped = {
        (event["strategy"], event["rule"])
        for event in result.events
        if event["event"] == "skipped"
    }
    assert ("t2@1+t4@1", "headroom") in skipped
    assert ("t3@1+t4@1", "headroom") in skipped


def test_gap_rule_drops_a_pair_that_matches_its_best_prefix() -> None:
    result = run_fixture()
    dropped = {
        event["strategy"] for event in result.events if event["event"] == "dropped"
    }
    assert "t3@1+t1@1" in dropped
    assert "t3@1+t1@1" not in slugs(result.beams[2])


def test_order_screen_marks_a_pair_that_gains_nothing_for_extension() -> None:
    result = run_fixture()
    no_gain = {
        event["strategy"]
        for event in result.events
        if event["event"] == "screen_no_gain"
    }
    assert "t1@1+t1@1" in no_gain


def test_shortlist_recommends_the_pair_with_the_highest_preservation_on_a_tie() -> None:
    result = run_fixture()
    assert result.recommended is not None
    assert slugs([result.recommended]) == ["t1@1+t3@1"]
    assert len(result.shortlist) == 5


def test_shortlist_pass_promotes_a_stronger_intensity_when_the_chain_holds_the_floor() -> None:
    # t1@1.0 is inadmissible alone, so pass 1 must choose 0.5. With t3 after
    # it the stronger level clears the floor and removes more, which is the
    # case pass 3 exists for.
    def scorer(strategy: Strategy) -> Measurement:
        base = fixture_scorer(strategy)
        if strategy == (("t1", 1.0),):
            return replace(base, removal=0.04, preservation=0.76)
        if strategy == (("t1", 0.5), ("t3", 1.0)):
            return replace(base, removal=0.20, preservation=0.90)
        if strategy == (("t1", 1.0), ("t3", 1.0)):
            return replace(base, removal=0.45, preservation=0.85)
        return base

    engine = SearchEngine(fixture_settings(), scorer)
    result = engine.run()
    assert result.operating["t1"] == 0.5
    steps = [event for event in result.events if event["event"] == "shortlist_step"]
    assert steps, "the shortlist pass must try a stronger intensity"
    assert any(event["kept"] for event in steps)
    assert result.recommended is not None
    assert slugs([result.recommended]) == ["t1@1+t3@1"]


def test_real_config_builds_the_declared_order_screen() -> None:
    settings = load_settings()
    pairs = settings.order_screen.pairs()
    assert len(pairs) == 57
    assert ("synonym_substitution", "document_rewrite") in pairs
    assert ("document_rewrite", "synonym_substitution") in pairs
    assert ("document_rewrite", "backtranslate_multi") in pairs
    assert ("document_rewrite", "document_rewrite") in pairs
    assert ("backtranslate_single", "backtranslate_single") in pairs


def test_shortlist_keeps_one_level_per_tactic_sequence() -> None:
    def scorer(strategy: Strategy) -> Measurement:
        base = fixture_scorer(strategy)
        if strategy in ((("t1", 0.5),), (("t1", 1.0),)):
            return replace(base, removal=0.60 if strategy[0][1] == 0.5 else 0.61)
        return base

    engine = SearchEngine(fixture_settings(max_depth=1), scorer)
    result = engine.run()
    sequences = [tuple(tactic for tactic, _ in node.strategy) for node in result.shortlist]
    assert sequences.count(("t1",)) == 1
    assert len(sequences) == len(set(sequences))
