"""NEON CITY's roads bite (v0.28.0 T9b; spec §5.3, §10.2).

Until T9b the story declared no encounter ``trigger:`` block and no row a ``min_chance``, so
``encounter.leg_chance`` was 0.0 on every road and no walk ever opened a street, wire or shadow scene
(pre-existing since the story's v0.1.0). These tests hold the trigger block in place, walk a real road
until it opens a scene, resolve that scene through the ``encounter`` intent, and hold the validator's
warning for a story whose rows can never fire.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml


@pytest.fixture()
def neon():
    from engine.game import procgen
    from engine.games import registry

    registry.activate("neon-city")
    try:
        yield procgen.new_game_state(player_name="Ash", seed=7)
    finally:
        registry.deactivate()


def _edges():
    from engine.game.locations import LOCATIONS

    for src, row in sorted(LOCATIONS.items()):
        for dst, edge in sorted((row.get("connections") or {}).items()):
            yield src, dst, dict(edge)


def test_every_dangerous_neon_leg_can_open_an_encounter(neon) -> None:
    """A leg with ``danger_dc`` > 0 has a chance above zero, by day and by night (it was 0.0 everywhere)."""
    from engine.game import encounter
    from engine.game.clock import advance_time

    dangerous = [(a, b) for a, b, edge in _edges() if int(edge.get("danger_dc", 0) or 0) > 0]
    assert dangerous
    for _ in range(2):  # the opening hour, then twelve hours on (the other half of the day)
        for a, b in dangerous:
            assert encounter.leg_chance(neon, a, b) > 0.0, (a, b, neon.time_of_day)
        advance_time(neon, 12.0)
    # A door with no danger stays a door (the lift's descent is danger 0).
    for a, b, edge in _edges():
        if int(edge.get("danger_dc", 0) or 0) == 0:
            assert encounter.leg_chance(neon, a, b) == 0.0, (a, b)


def test_the_ladder_bites_harder_on_the_dangerous_roads(neon) -> None:
    """Danger 3-4 is the low band, 8-9 the medium, 12 the wire, 15 the shadow ground (locations.yaml's ladder)."""
    from engine.game import encounter

    low = encounter.trigger_chance(neon, "the_grid", "neon_strip")              # 4
    medium = encounter.trigger_chance(neon, "neon_strip", "omnicorp_plaza")      # 9
    severe = encounter.trigger_chance(neon, "synthsec_gridpoint", "shadow_crossing")  # 15
    assert 0.0 < low < medium < severe


def test_the_scene_rules_end_a_failure_and_fall_back_between_degrees(neon) -> None:
    """A failure ends the scene (its price is paid once, not three rounds running), and a degree a row does not
    write falls back to one it does: the shape of the flagship's ``scene``/``degree_fallback`` blocks."""
    from engine.game import encounter

    table = encounter.load_encounters()
    assert "failure" in (table.get("scene") or {}).get("ends_on", [])
    assert (table.get("degree_fallback") or {}).get("partial")
    # No free exit is merged into every scene: each NEON row carries its own three ways through.
    assert not table.get("default_approaches")


def _walk_until_a_scene(state, a: str, b: str, legs: int = 60) -> int:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import encounter
    from engine.game.effects import apply_effect
    from engine.game.engine import GameEngine, active_engine

    for leg in range(legs):
        there = b if state.location_id == a else a
        engine = GameEngine(state)
        with active_engine(engine):
            receipt = execute_intent({"action": "travel", "target": there}, engine)[0]
        assert receipt.get("success"), receipt
        if encounter.active(state):
            return leg + 1
        # Kept on their feet: what the walk measures is the road, not survival.
        if state.hunger > 0:
            apply_effect(state, {"type": "hunger", "delta": -state.hunger})
        if state.stats.stamina < state.stats.max_stamina // 2:
            apply_effect(state, {"type": "stamina", "delta": state.stats.max_stamina - state.stats.stamina})
    raise AssertionError(f"{legs} legs between {a} and {b} opened no encounter")


def test_a_walk_opens_a_scene_and_the_approach_intent_resolves_it(neon) -> None:
    """The Grid to the Strip and back (danger 4, the opening's own neighbourhood) until the road deals a scene,
    then the scene answered through the ``encounter`` intent, as the narrator's choice would press it."""
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import encounter, intents
    from engine.game.engine import GameEngine, active_engine

    state = neon
    assert state.location_id == "the_grid"
    _walk_until_a_scene(state, "the_grid", "neon_strip")
    scene_id = state.encounter["id"]
    assert encounter.get_definition(scene_id) is not None
    # Travel is not on offer while the scene owns the turn; the approaches are.
    verbs = {v.action: v for v in intents.legal_intents(state)}
    assert "encounter" in verbs and "travel" not in verbs, sorted(verbs)
    rounds = 0
    while encounter.active(state):
        verbs = {v.action: v for v in intents.legal_intents(state)}
        target = verbs["encounter"].options[0][0]
        engine = GameEngine(state)
        with active_engine(engine):
            receipt = execute_intent({"action": "encounter", "target": target}, engine)[0]
        assert receipt.get("ok", receipt.get("success")), receipt
        rounds += 1
        assert rounds <= 3, state.encounter
    assert not encounter.active(state)


def test_the_same_seed_walks_into_the_same_scene() -> None:
    """Rule 4: the draw is on the encounter stream, so a seed replays its road."""
    from engine.game import procgen
    from engine.games import registry

    registry.activate("neon-city")
    try:
        seen = []
        for _ in range(2):
            state = procgen.new_game_state(player_name="Ash", seed=11)
            legs = _walk_until_a_scene(state, "the_grid", "neon_strip")
            seen.append((legs, state.encounter["id"], state.world_day, state.world_hour))
        assert seen[0] == seen[1], seen
    finally:
        registry.deactivate()


# -- the validator -----------------------------------------------------------------------------------

NO_TRIGGER = "no leg can open an encounter"


def _story_with(tmp_path: Path, files: dict[str, dict]):
    from tests.test_story_content_integrity import _story

    enc = tmp_path / "encounters"
    enc.mkdir(parents=True)
    for name, doc in files.items():
        (enc / name).write_text(yaml.safe_dump(doc), encoding="utf-8")
    return _story(tmp_path, {"encounters": str(enc)})


def _warned(manifest) -> list[str]:
    from engine.games import validation

    return [str(i) for i in validation.validate_story(manifest)
            if i.severity == "warning" and NO_TRIGGER in i.message]


ROW = {"id": "toll", "weight": 10}


def test_rows_with_no_trigger_and_no_floor_are_warned(tmp_path) -> None:
    assert _warned(_story_with(tmp_path, {"streets.yaml": {"band": "streets", "encounters": [ROW]}}))


def test_a_trigger_block_or_a_row_floor_silences_the_warning(tmp_path) -> None:
    trigger = {"trigger": {"per_danger_dc": 0.02}}
    assert not _warned(_story_with(tmp_path / "a", {"streets.yaml": {"encounters": [ROW]},
                                                    "rules.yaml": trigger}))
    floor = {"encounters": [{**ROW, "min_chance": 0.1}]}
    assert not _warned(_story_with(tmp_path / "b", {"streets.yaml": floor}))
    # A trigger block that can give nothing (no base, no per-danger rate) is still a dead table.
    dead = {"trigger": {"base": 0.0, "per_danger_dc": 0.0}}
    assert _warned(_story_with(tmp_path / "c", {"streets.yaml": {"encounters": [ROW]}, "rules.yaml": dead}))
    # A block whose ceiling is 0 clamps every leg to 0.0, a positive rate and a row floor notwithstanding.
    shut = {"trigger": {"per_danger_dc": 0.02, "max_chance": 0.0}}
    assert _warned(_story_with(tmp_path / "e", {"streets.yaml": {"encounters": [ROW]}, "rules.yaml": shut}))
    assert _warned(_story_with(tmp_path / "f", {"streets.yaml": {"encounters": [{**ROW, "min_chance": 0.1}]},
                                                "rules.yaml": shut}))
    # Its own floor lifts the clamp back (`trigger_chance` applies `min_chance` last), so that one is live.
    floored = {"trigger": {"per_danger_dc": 0.02, "max_chance": 0.0, "min_chance": 0.05}}
    assert not _warned(_story_with(tmp_path / "g", {"streets.yaml": {"encounters": [ROW]}, "rules.yaml": floored}))
    # A dead block with no row floor (base and rate both 0) is warned; with a row floor it is not.
    zero = {"trigger": {"base": 0.0, "per_danger_dc": 0.0, "max_chance": 0.5}}
    assert _warned(_story_with(tmp_path / "h", {"streets.yaml": {"encounters": [ROW]}, "rules.yaml": zero}))
    assert not _warned(_story_with(tmp_path / "i", {"streets.yaml": {"encounters": [{**ROW, "min_chance": 0.1}]},
                                                    "rules.yaml": zero}))
    # A table with no rows is not warned: nothing is waiting to fire.
    assert not _warned(_story_with(tmp_path / "d", {"streets.yaml": {"band": "streets", "encounters": []}}))


def test_the_shipped_stories_warned_are_exactly_the_dead_tables() -> None:
    """NEON CITY's warning is gone (its trigger block); THE LONG CON's one road encounter declares neither a
    trigger block nor a floor, so it never fires and is warned (its overhaul, v0.29.0, is the fix)."""
    from engine.games import registry

    from engine.games import validation
    from tests.test_story_content_integrity import KNOWN_ADVISORIES

    warned = {slug for slug in sorted(registry.discover()) if _warned(registry.get(slug))}
    assert warned == {"the-long-con"}, warned
    # It is the one recorded advisory of its kind, so the strict check still holds every other story clean.
    assert {row[0] for row in KNOWN_ADVISORIES if row[3] == validation.NO_ENCOUNTER_TRIGGER} == warned
