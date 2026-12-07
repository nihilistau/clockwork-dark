"""
``scripts/simulate_case.py``: THE LONG CON's doors harness (v0.29.0 T9, spec §10.1).

The smoke test: each ending's policy on seeds 0-2 reaches its own ending as often as the 40-seed
measurement says it should (``OWN_ON_THREE``, pinned from the measured run: a policy below its band
asserts its measured count, and its CLAUDE.md deferred row names it), one drifter run deals a
person-keyed card after a wait, a run replays from its seed, and the worker processes give the same
report. Played once for the module, in process. ``slow``: 18 runs, under a minute. The 40-seed tables are
the root CHANGELOG's, not pinned here.

Version: v0.1.0 [2026-12-08]
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from engine.games import registry
from scripts import simulate_case as sc

pytestmark = [pytest.mark.slow, pytest.mark.timeout(1200)]

SEEDS = [0, 1, 2]

#: The six ending policies (the fail-forward's included).
ENDING_POLICIES = sorted(n for n, p in sc.POLICIES.items() if p.target)

#: policy -> own-ending runs on seeds 0-2 at the T9 measurement (cap 400; the root CHANGELOG's tables). Over
#: 40 seeds every ending's policy is in its own-ending band but the fail-forward's (CLAUDE.md's deferred row);
#: on seeds 0-2 `clean_hands`' seed 2 is taken by the second car (the frame filled again after the interview).
OWN_ON_THREE: dict[str, int] = {name: 3 for name in ENDING_POLICIES} | {"clean_hands": 2}

#: A drifter seed whose run rests at a card's place until its person arrives.
WAIT_SEED = 5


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
    assert set(sc.POLICIES) - declared == {sc.DRIFTER, sc.HOTHEAD, sc.WANDERER}
    assert all(not sc.POLICIES[n].target for n in sc.UNIFORM)
    assert set(sc.ARCHETYPE_OF) == set(sc.POLICIES) - {sc.DRIFTER, sc.WANDERER}


@pytest.mark.parametrize("name", ENDING_POLICIES)
def test_each_policy_reaches_its_own_ending_as_measured(three_seeds: dict[str, Any], name: str) -> None:
    row = three_seeds["policies"][name]
    assert row["endings"].get(row["target"], 0) == OWN_ON_THREE[name], row["endings"]


def test_a_drifter_run_deals_a_person_keyed_card_after_a_wait() -> None:
    """Spec §10.1's pursuit: the drifter rests at a card's place until its person and hour arrive."""
    try:
        rep = sc.run(sc.POLICIES[sc.DRIFTER], WAIT_SEED)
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
        first = sc.run(sc.POLICIES[sc.DRIFTER], WAIT_SEED).to_dict()
        second = sc.run(sc.POLICIES[sc.DRIFTER], WAIT_SEED).to_dict()
    finally:
        registry.deactivate()
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


def test_every_policy_draw_is_on_its_own_stream(monkeypatch) -> None:
    """Rule 4, by behaviour: every draw the harness itself asks for is on ``case.policy.<name>`` or
    ``case.archetype.<name>``, and a run leaves the process's global ``random`` exactly as it found it (a stray
    ``random.choice`` or ``Random()`` seeded from it would move it)."""
    import random
    import sys as _sys
    from pathlib import Path

    from engine.game import rng as rng_module

    real = rng_module.world_rng
    harness = Path(sc.__file__).resolve()
    streams: list[str] = []

    def recording(state: Any, stream: str, *args: Any, **kwargs: Any) -> Any:
        caller = Path(_sys._getframe(1).f_code.co_filename).resolve()
        if caller == harness:
            streams.append(stream)
        return real(state, stream, *args, **kwargs)

    monkeypatch.setattr(rng_module, "world_rng", recording)
    before = random.getstate()
    try:
        sc.run(sc.POLICIES[sc.DRIFTER], WAIT_SEED, echoes=False)
    finally:
        registry.deactivate()
    assert random.getstate() == before
    assert streams and set(streams) <= {"case.policy.drifter", "case.archetype.drifter"}, sorted(set(streams))


def test_bands_reads_each_pooled_row_over_its_named_policies() -> None:
    """Which policies each pooled row reads (review M3): the waits and stamina over every policy but the
    wanderer (reported, never banded); the carbon row over the endings whose clauses read the carbon, which
    endings.yaml names (the carbon alone or the coat or the carbon); and the frame's 60% floor."""
    from engine.game import endings

    reads = sc.row_policies()
    assert reads["waits.median"] == reads["waits.gave_up"] == reads["stamina"] ==         tuple(n for n in sc.POLICIES if n != sc.WANDERER)
    try:
        registry.activate(sc.SLUG)
        declared = endings.declared()
        carbon_endings = tuple(e for e in sc.ENDINGS
                               if "weighbridge_carbon" in json.dumps((declared[e] or {}).get("requires")))
    finally:
        registry.deactivate()
    assert reads["encounters.carbon"] == sc.CARBON_ENDINGS == carbon_endings

    def policy(name: str, carbon: float) -> dict[str, Any]:
        return {"own": 1.0, "other": 0.0, "days": {"median": 3}, "turns": {"median": 50}, "reached_day_15": 0,
                "low_stamina_turn_share": 0.5 if name == sc.WANDERER else 0.0, "carbon_taken_runs": carbon,
                "endings": {}, "runs": 1, "fail_forward_doors": {}, "interview": 0.5,
                "at_cold_room": {"heat": 50}, "encounters_median": 2, "retainer_broken_of_sealed": 0.0,
                "marker_broken_of_sealed": 0.0, "echo_runs": 1.0, "cartons_used": {"median": 0},
                "took_retainer": 0.0}

    pols = {n: policy(n, 0.0 if n in sc.CARBON_ENDINGS else 0.9) for n in sc.POLICIES}
    pols["the_frame_holds"]["own"] = 0.6
    rep = {"policies": pols, "union": {e: 5 for e in sc.ENDINGS}, "coverage": {"dealt": 22, "never": []},
           "pooled": {"banded_person_wait_median_hours": 1.0, "banded_gave_up_share": 0.0}}
    rows = sc.bands(rep)
    assert rows["stamina"]["met"] is True and sc.WANDERER not in rows["stamina"]["value"]
    assert rows["encounters.carbon"]["met"] is True
    assert set(rows["encounters.carbon"]["value"]) == set(sc.CARBON_ENDINGS)
    assert rows["encounters.carbon.all"]["met"] is None and set(rows["encounters.carbon.all"]["value"]) == set(pols)
    assert sc.FAIL_FORWARD not in rows["encounters.carbon.without_carrying_it"]["value"]
    assert rows["own.the_frame_holds"]["met"] is True
    pols["clean_hands"]["carbon_taken_runs"] = 0.425
    assert sc.bands(rep)["encounters.carbon"]["met"] is False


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
    """The harness's item-fingerprint memo lasts one run (or one report): the engine's own
    ``inventory._fingerprint`` is back in place afterwards."""
    from engine.game import inventory

    original = inventory._fingerprint
    try:
        sc.run(sc.POLICIES["fourth_page"], 1)
    finally:
        registry.deactivate()
    assert inventory._fingerprint is original


@pytest.mark.parametrize("condition,holds", [
    ({"all": [{"at_location": "nowhere"}, {"min_day": 1}]}, True),
    ({"all": [{"none": [{"at_location": "nowhere"}]}, {"min_day": 1}]}, True),
    ({"all": [{"none": [{"npc_here": "nobody"}, {"hour_between": [0, 0]}]}, {"min_day": 1}]}, True),
    ({"none": [{"min_day": 1}, {"hour_between": [0, 0]}]}, False),
])
def test_strip_sets_aside_a_place_clause_under_none_too(condition: Any, holds: bool) -> None:
    """``_strip`` reads a set-aside clause as true in a positive position and as false under ``none``, so
    the clause never constrains the condition either way."""
    from engine.game.procgen import new_game_state
    from engine.game.quests import evaluate_condition

    try:
        registry.activate(sc.SLUG)
        state = new_game_state(seed=1, location_id=registry.get(sc.SLUG).entry_location)
        assert bool(evaluate_condition(state, sc._strip(condition, sc.PLACE_KEYS))) is holds
    finally:
        registry.deactivate()
