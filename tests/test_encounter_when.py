"""E2 -- an encounter row's `when:` (v0.28.0 spec §6.2, §12.3)."""

from __future__ import annotations

import pytest

from engine.game.state import GameState


def _row(when: dict) -> dict:
    return {"id": "tail", "weight": 10, "triggers": {"when": when}}


def test_a_when_filters_eligibility() -> None:
    from engine.game import encounter

    state = GameState(session_id="e2")
    row = _row({"flag": "noticed"})
    assert encounter.matches(state, row, "a", "b") is False
    state.flags["noticed"] = True
    assert encounter.matches(state, row, "a", "b") is True


def test_the_flat_filters_still_come_first() -> None:
    from engine.game import encounter

    state = GameState(session_id="e2")
    state.flags["noticed"] = True
    row = {"id": "tail", "triggers": {"edges": ["x>y"], "when": {"flag": "noticed"}}}
    assert encounter.matches(state, row, "a", "b") is False


def test_a_when_reads_state_and_draws_nothing() -> None:
    from engine.game import encounter

    state = GameState(session_id="e2")
    before = dict(state.rng_counters or {})
    encounter.matches(state, _row({"flag": "noticed"}), "a", "b")
    assert dict(state.rng_counters or {}) == before


def test_the_leg_chance_follows_the_eligible_set_deterministically(monkeypatch) -> None:
    """`row_floor` reads the eligible set: a `when:` moves a declaring story's leg chance, from state
    alone, the same twice over (review finding 10). A two-place graph, one edge with danger, one row
    with `min_chance` and a `when:`. The floor is 0.5, under `max_chance` (0.6): `row_floor` clamps to it."""
    from engine.game import encounter, locations

    graph = {"a": {"name": "A", "ring": 0, "connections": {"b": {"hours": 1, "danger_dc": 8, "awareness_delta": 0}}},
             "b": {"name": "B", "ring": 0, "connections": {"a": {"hours": 1, "danger_dc": 8, "awareness_delta": 0}}}}
    monkeypatch.setattr(locations, "LOCATIONS", graph)
    row = {"id": "tail", "weight": 10, "min_chance": 0.5, "triggers": {"when": {"flag": "noticed"}}}
    monkeypatch.setattr(encounter, "all_encounters", lambda: [row])
    state = GameState(session_id="e2")
    state.location_id = "a"
    assert encounter.trigger_chance(state, "a", "b") < 0.5   # so the floor, not the chance, is what moves
    assert encounter.leg_chance(state, "a", "b") == encounter.trigger_chance(state, "a", "b")
    assert encounter.leg_chance(state, "a", "b") == encounter.leg_chance(state, "a", "b")
    state.flags["noticed"] = True
    assert encounter.leg_chance(state, "a", "b") == pytest.approx(0.5)
    assert encounter.leg_chance(state, "a", "b") == encounter.leg_chance(state, "a", "b")


def test_a_non_matching_when_leaves_the_encounter_stream_alone(monkeypatch) -> None:
    """Spec §12.3: a roll that REACHES its draws (two-place graph, the leg forced to trigger) takes the
    same encounter and leaves the same counters with and without a row whose `when:` fails (review I1:
    the first version rolled a leg with no edge and never reached a draw)."""
    from engine.game import encounter, locations

    graph = {"a": {"name": "A", "ring": 0, "connections": {"b": {"hours": 1, "danger_dc": 8, "awareness_delta": 0}}},
             "b": {"name": "B", "ring": 0, "connections": {"a": {"hours": 1, "danger_dc": 8, "awareness_delta": 0}}}}
    monkeypatch.setattr(locations, "LOCATIONS", graph)
    monkeypatch.setattr(encounter, "leg_chance", lambda state, a, b: 1.0)
    one = {"id": "toll", "weight": 10}
    two = {"id": "toll2", "weight": 10}
    gated = {"id": "tail", "weight": 10, "triggers": {"when": {"flag": "never_set"}}}
    seen = []
    for rows in ([one, two], [one, two, gated]):
        monkeypatch.setattr(encounter, "all_encounters", lambda rows=rows: list(rows))
        state = GameState(session_id="e2", rng_seed=7)
        chosen = encounter.roll_for_encounter(state, "a", "b")
        assert chosen is not None
        seen.append((chosen["id"], dict(state.rng_counters or {})))
    assert seen[0] == seen[1]
    assert seen[0][1], "the roll drew nothing: the test does not reach a draw"


def test_bounty_team_is_never_drawn_on_a_shadow_leg_but_kill_order_is() -> None:
    """Spec §5.3: `bounty_team` is streets and wire, `kill_order` every band (review M1)."""
    from engine.game import encounter, procgen
    from engine.game.effects import apply_effect
    from engine.games import registry

    registry.activate("neon-city")
    try:
        state = procgen.new_game_state(player_name="Ash", seed=7)
        apply_effect(state, {"type": "value", "name": "heat", "delta": 100, "why": "test"})
        for a, b in (("synthsec_gridpoint", "shadow_crossing"), ("shadow_crossing", "synthsec_gridpoint")):
            ids = {r["id"] for r in encounter.eligible(state, a, b)}
            assert "bounty_team" not in ids and "kill_order" in ids, (a, b, ids)
        assert "bounty_team" in {r["id"] for r in encounter.eligible(state, "the_grid", "neon_strip")}
        assert "bounty_team" in {r["id"] for r in encounter.eligible(state, "omnicorp_plaza", "synthsec_gridpoint")}
        # v0.28.0 T5 fix round 1 (review I1): the wire's danger-12 legs that touch the Crossing are wire, not
        # shadow -- the undercroft's four legs and the lift approach; only the two danger-15 roads are shadow.
        for a, b in (("ripper_street", "the_undercroft"), ("the_undercroft", "ripper_street"),
                     ("the_undercroft", "shadow_crossing"), ("shadow_crossing", "the_undercroft"),
                     ("shadow_crossing", "the_lift"), ("the_lift", "shadow_crossing")):
            assert "bounty_team" in {r["id"] for r in encounter.eligible(state, a, b)}, (a, b)
    finally:
        registry.deactivate()


@pytest.mark.parametrize("bad", [{"days_in_stage": 2}, {"days_since_started": 1}, {"disposition": "warm"}])
def test_the_validator_forbids_what_a_context_free_condition_cannot_read(tmp_path, bad: dict) -> None:
    import yaml

    from engine.games import validation
    from tests.test_story_content_integrity import _story

    enc = tmp_path / "encounters"
    enc.mkdir()
    (enc / "streets.yaml").write_text(yaml.safe_dump({"band": "streets", "encounters": [_row(bad)]}),
                                      encoding="utf-8")
    issues = validation.errors_only(validation.validate_story(_story(tmp_path, {"encounters": str(enc)})))
    assert any(next(iter(bad)) in str(i) for i in issues), [str(i) for i in issues]


@pytest.fixture()
def neon():
    from engine.game import procgen
    from engine.games import registry

    registry.activate("neon-city")
    try:
        yield procgen.new_game_state(player_name="Ash", seed=7)
    finally:
        registry.deactivate()


def test_the_weather_chain_reaches_a_storm(neon) -> None:
    """Spec §5.6: the chain is checked before any band is measured on it."""
    from engine.game import procgen
    from engine.game.clock import advance_time

    storms = 0
    for seed in range(40):
        state = procgen.new_game_state(player_name="Ash", seed=seed)
        previous: set[str] = set()
        for _ in range(30):
            advance_time(state, 24.0)
            today = {str(e.get("event_id")) for e in state.world_events}
            if "storm" in today:
                storms += 1
                assert "acid_rain" in previous or "storm" in previous, (seed, previous, today)
            previous = today
    assert storms, "no seed in 40 reached a storm in 30 days"


def test_neon_city_has_no_half_hour_road(neon) -> None:
    import yaml

    from engine.game import locations

    raw = yaml.safe_load(locations._locations_path().read_text(encoding="utf-8"))["locations"]
    for src, row in raw.items():
        for dst, edge in ((row or {}).get("connections") or {}).items():
            assert dict(edge).get("hours") != 0.5, (src, dst)
    eight = ["neon_strip>club_noir", "neon_strip>velvet_pit", "club_noir>neon_strip", "club_noir>velvet_pit",
             "velvet_pit>neon_strip", "velvet_pit>club_noir", "ripper_street>ghost_alley",
             "ghost_alley>ripper_street"]
    for key in eight:
        src, _, dst = key.partition(">")
        assert locations.get_edge(src, dst)["minutes"] == 30, key


def test_each_tier_widens_the_street(neon) -> None:
    from engine.game import encounter
    from engine.game.effects import apply_effect

    thresholds = {"a_tail": 20, "bounty_team": 70, "kill_order": 90}
    heat = 0
    for level in (19, 20, 44, 45, 69, 70, 89, 90):
        apply_effect(neon, {"type": "value", "name": "heat", "delta": level - heat, "why": "test"})
        heat = level
        ids = {r["id"] for r in encounter.eligible(neon, "the_grid", "neon_strip")}
        for row_id, floor in thresholds.items():
            assert (row_id in ids) is (level >= floor), (level, row_id)
        plaza = {r["id"] for r in encounter.eligible(neon, "neon_strip", "omnicorp_plaza")}
        assert ("patrol_stop" in plaza) is (level >= 45), level


def test_no_neon_row_lists_a_leg_it_can_never_be_drawn_on() -> None:
    """
    An `edges:` leg a row can never be drawn on tells the reader (and T9b's per-leg table) something false
    (v0.28.0 T14 review m5): a danger-0 road rolls no encounter (`trigger_chance` is 0.0), and a road whose
    gate refuses heat above X can never carry a row whose `when:` needs heat over X.
    """
    from engine.game import encounter
    from engine.game.locations import get_edge
    from engine.games import registry

    def heat_cap(requires) -> float:
        """The lowest `value: {name: heat, max: X}` among the gate's `all:` clauses, else infinity."""
        if isinstance(requires, list):
            return min([heat_cap(r) for r in requires], default=float("inf"))
        if not isinstance(requires, dict):
            return float("inf")
        value = requires.get("value")
        own = float(value["max"]) if isinstance(value, dict) and value.get("name") == "heat" and "max" in value             else float("inf")
        return min(own, heat_cap(requires.get("all")))

    registry.activate("neon-city")
    try:
        dead = []
        for row in encounter.all_encounters():
            trig = row.get("triggers") or {}
            when = (trig.get("when") or {}).get("value") or {}
            floor = when.get("min") if when.get("name") == "heat" else None
            for leg in trig.get("edges") or []:
                a, b = leg.split(">")
                edge = get_edge(a, b) or {}
                if not int(edge.get("danger_dc", 0) or 0):
                    dead.append((row["id"], leg, "danger 0"))
                elif floor is not None and heat_cap(edge.get("requires")) < floor:
                    dead.append((row["id"], leg, "gate caps heat below the row's floor"))
        assert not dead, dead
    finally:
        registry.deactivate()
