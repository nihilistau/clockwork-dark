"""
``scripts/simulate_crossing.py``: NEON CITY's doors harness (v0.28.0 T9, spec §10.1).

The smoke test: each ending's policy on seeds 0-2 reaches its own ending as often as the 40-seed
measurement says it should (``OWN_ON_THREE``, pinned from the measured run: a policy below its band
asserts its measured count, and its CLAUDE.md deferred row names it), one drifter run deals a
person-keyed card after a wait, a run replays from its seed, and the worker processes give the same
report. Played once for the module, in process. ``slow``: 27 runs, a few minutes. The 40-seed tables are
the root CHANGELOG's, not pinned here.

Version: v0.1.0 [2026-12-05]
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from engine.games import registry
from scripts import simulate_crossing as sc

#: 27 runs in one process (the fail-forward's three play to day 29): the module fixture's first test
#: carries their time, so the limit is the module's.
pytestmark = [pytest.mark.slow, pytest.mark.timeout(2400)]

SEEDS = [0, 1, 2]

#: The nine ending policies (the fail-forward's included).
ENDING_POLICIES = sorted(n for n, p in sc.POLICIES.items() if p.target)

#: policy -> own-ending runs on seeds 0-2 at the T9 measurement (cap 600). Over 40 seeds the eight pens and
#: the lift reached their own in 40 of 40, the fail-forward in 31 (in its band, 70%+); on seeds 0-2 the
#: fail-forward's seed 1 ends at Long Quiet (a uniform pursuit takes the Bunker's commission first).
OWN_ON_THREE: dict[str, int] = {name: 3 for name in ENDING_POLICIES} | {sc.FAIL_FORWARD: 2}


@pytest.fixture(scope="module")
def three_seeds() -> dict[str, Any]:
    try:
        return sc.report(ENDING_POLICIES, SEEDS)
    finally:
        registry.deactivate()


def test_there_is_a_policy_for_every_ending_and_three_more() -> None:
    from engine.game import endings

    try:
        registry.activate(sc.SLUG)
        declared = set(endings.declared())
    finally:
        registry.deactivate()
    assert {p.target for p in sc.POLICIES.values() if p.target} == declared
    assert set(sc.POLICIES) - declared == {sc.DRIFTER, sc.HUNTED_POLICY, sc.WANDERER}
    assert all(not sc.POLICIES[n].target for n in sc.UNIFORM)


@pytest.mark.parametrize("name", ENDING_POLICIES)
def test_each_policy_reaches_its_own_ending_as_measured(three_seeds: dict[str, Any], name: str) -> None:
    row = three_seeds["policies"][name]
    assert row["endings"].get(row["target"], 0) == OWN_ON_THREE[name], row["endings"]


def test_a_drifter_run_deals_a_person_keyed_card_after_a_wait() -> None:
    """Spec §10.1's pursuit: the drifter rests at a card's place until its person and hour arrive."""
    try:
        rep = sc.run(sc.POLICIES[sc.DRIFTER], 5)
    finally:
        registry.deactivate()
    try:
        registry.activate(sc.SLUG)
        waited = [(card, hours) for card, hours in rep.waits if sc._person_keyed(card) and hours > 0]
    finally:
        registry.deactivate()
    assert waited, rep.waits


def test_a_drifter_run_replays_from_its_seed() -> None:
    try:
        first = sc.run(sc.POLICIES[sc.DRIFTER], 5).to_dict()
        second = sc.run(sc.POLICIES[sc.DRIFTER], 5).to_dict()
    finally:
        registry.deactivate()
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


def test_pending_sets_aside_place_person_and_hour_only() -> None:
    """After the opening's quests start, only the decks whose whole `when:` but place, person and hour holds
    are pending: F1 (anywhere, the shard held), and the cards keyed to a person or a place alone (B1, B2, W1);
    X4 is not (Lyra's standing is under 24), nor the pen (no descent)."""
    from engine.game.procgen import new_game_state
    from engine.game.quests import QuestEngine

    try:
        registry.activate(sc.SLUG)
        state = new_game_state(seed=1, location_id=registry.get(sc.SLUG).entry_location)
        QuestEngine.evaluate(state)
        rows = dict(sc.pending(state))
    finally:
        registry.deactivate()
    assert rows.get("f1_forty_seconds") == ""
    assert rows.get("b1_the_review_desk") == "synthsec_gridpoint"
    assert rows.get("b2_the_trial") == "omnicorp_plaza"
    assert "x4_lyra_in_person" not in rows and "c9_the_pen" not in rows


@pytest.mark.process
def test_worker_processes_give_the_same_report() -> None:
    """``--jobs`` only spreads the runs over processes: the report is byte-identical."""
    try:
        one = sc.report([sc.DRIFTER], [5, 6], jobs=1)
        two = sc.report([sc.DRIFTER], [5, 6], jobs=2)
    finally:
        registry.deactivate()
    assert json.dumps(one, sort_keys=True) == json.dumps(two, sort_keys=True)


def test_a_run_leaves_the_engines_item_fingerprint_as_it_found_it() -> None:
    """T9 review finding 1: the harness's item-fingerprint memo lasts one run (or one report) and the
    engine's own ``inventory._fingerprint`` is back in place afterwards, so a later caller in the same
    process sees an item file edited after the run."""
    from engine.game import inventory

    original = inventory._fingerprint
    try:
        sc.run(sc.POLICIES["walk_away"], 1)
    finally:
        registry.deactivate()
    assert inventory._fingerprint is original


@pytest.mark.parametrize("condition,holds", [
    # A place clause read as true where it stands, so only the rest decides.
    ({"all": [{"at_location": "nowhere"}, {"min_day": 1}]}, True),
    # Under `none` a set-aside clause must not decide either: `none: [place]` is not "never pending".
    ({"all": [{"none": [{"at_location": "nowhere"}]}, {"min_day": 1}]}, True),
    ({"all": [{"none": [{"npc_here": "nobody"}, {"hour_between": [0, 0]}]}, {"min_day": 1}]}, True),
    # And the clauses that are not set aside still decide, under `none` too.
    ({"none": [{"min_day": 1}, {"hour_between": [0, 0]}]}, False),
])
def test_strip_sets_aside_a_place_clause_under_none_too(condition: Any, holds: bool) -> None:
    """T9 review finding 8: ``_strip`` reads a set-aside clause as true in a positive position and as false
    under ``none`` (the grammar's one negation), so the clause never constrains the condition either way."""
    from engine.game.procgen import new_game_state
    from engine.game.quests import evaluate_condition

    try:
        registry.activate(sc.SLUG)
        state = new_game_state(seed=1, location_id=registry.get(sc.SLUG).entry_location)
        assert bool(evaluate_condition(state, sc._strip(condition, sc.PLACE_KEYS))) is holds
    finally:
        registry.deactivate()
