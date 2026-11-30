"""
The Wicked Garden as a story with doors (v0.27.0, spec §12.2).

Every bullet of spec §12.2 is a test, here or where its seam is tested:

- No id-less lock; no door card over eight beats: ``test_no_garden_lock_is_id_less``,
  ``test_no_door_card_offers_more_than_eight_beats``.
- The calendar: ``test_a_run_that_never_travels_reaches_the_finale_on_day_ten``,
  ``test_every_chapter_with_a_night_ends_at_eight_the_next_morning``,
  (the night's own turn dealing nothing is asserted there and in
  ``tests/test_deck_on_finish.py::test_the_turn_that_carries_a_night_deals_nothing``),
  ``test_a_thread_due_in_one_day_is_discharged_by_d1_00_and_breaks_when_nothing_does``,
  ``test_the_epilogue_counts_ten_days_at_the_standard_pace``,
  ``test_both_act_one_mortal_days_reach_day_five_at_fifty_two_and_the_heart``.
- Card-only paths, one per ending: ``tests/test_finales.py`` ``ENDING_DOORS`` (24 Garden
  rows, each a ``tests/garden_doors.py`` walk from a new game) and ``UNEARNED_DOORS`` (a
  row per gate clause); held here by ``test_every_garden_door_row_is_a_card_only_walk`` and
  ``test_the_walker_writes_no_state_of_its_own``.
- Doors where they belong: ``test_every_door_beat_reads_its_own_eligibility``,
  ``test_each_person_bound_door_reads_its_person``,
  ``test_a_person_bound_door_is_shut_while_its_person_is_away``,
  ``test_the_door_people_keep_to_their_grounds_on_days_ten_and_eleven`` and, over ten
  seeds, ``test_over_ten_seeds_every_door_person_stands_at_their_ground``.
- The deal order: ``test_a_visit_is_dealt_ahead_of_a_due_chapter``,
  ``test_the_door_is_dealt_at_its_ground_and_outranks_the_backstop``.
- Swearing: ``tests/test_overlay_intents.py`` (unlisted before the mirror and after a lock,
  executed while ``D8_05`` is dealt), ``test_swearing_the_door_home_shuts_the_kept_doors``,
  ``test_after_swearing_the_door_home_the_quiet_night_is_kept``.
- The labyrinth: ``test_the_labyrinth_is_dealt_between_d5_01_and_d5_03`` and its neighbours
  below; ``test_the_dual_standing_is_not_offered_without_the_peer_attempt``.
- Forced cards: ``tests/test_forced_and_repeatable_decks.py`` (the clock card that waits
  for its chapter, the lost day 8 never dealt alone, the setpieces and the empty rooms read
  in the hand); ``test_day_eight_is_dealt_whole_in_authored_order``.
- Bargains: ``tests/test_thread_effect.py`` and ``tests/test_overlay_intents.py``; §10.4's
  values are T10's measurement.
- Visits: the ``test_a_visit_*`` tests below.
- Flags: ``tests/test_story_content_integrity.py`` runs the validator over every story.

The tests T5-T7 wrote in ``tests/test_wicked_garden_scenes.py`` for the labyrinth, the
world's events, the doors and the visits moved here in T9.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Iterator

import pytest
import yaml

from engine.content import deck as deck_module
from engine.game import effects
from engine.game import endings as endings_module
from engine.game.state import GameState

_ROOT = Path(__file__).resolve().parents[1]
GARDEN = _ROOT / "games" / "wicked-garden"


def _read(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


# ---------------------------------------------------------------------------
# v0.27.0 T5: the labyrinth in its place (spec 5.4) and the world's events (5.6).
#
# These states are BUILT, not played from the prologue: the chapters before the
# one under test are marked played through the one writer (`apply_effect`), a
# stated test bridge. The calendar-wide cases, played from a new game, are at
# the end of this file (T9).
# ---------------------------------------------------------------------------

_CHAPTERS = ["day_00_prologue", "day_01_guest", "day_02_laws", "day_03_heat", "day_04_ashen",
             "day_05_labyrinth", "day_06_roots", "day_07_reckoning", "day_08_mirrors",
             "day_09_finale"]
_GROUNDS = {"thornwake": "gate_of_briars", "mara_quill": "gate_of_briars",
            "ashen_vale": "winter_spindle", "lior": "mirror_pools", "mother_briar": "briar_deep"}


def _garden_through(last_played: str, *, seed: int = 7) -> GameState:
    """The real story, activated; every chapter up to and including ``last_played`` marked played."""
    from engine.game.procgen import new_game_state
    from engine.games import registry

    registry.activate("wicked-garden")
    state = new_game_state(seed=seed, location_id=registry.get("wicked-garden").entry_location)
    for deck_id in _CHAPTERS[: _CHAPTERS.index(last_played) + 1]:
        effects.apply_effect(state, {"type": "flag", "flag": f"deck_played_{deck_id}", "value": True})
    return state


@pytest.fixture
def garden_at_day_five() -> Iterator[GameState]:
    from engine.games import registry

    try:
        yield _garden_through("day_04_ashen")
    finally:
        registry.deactivate()


@pytest.fixture
def garden_after_day_seven() -> Iterator[GameState]:
    """Day 7 dealt (on day 8) and played; day 8 not yet."""
    from engine.game.clock import set_clock
    from engine.games import registry

    try:
        state = _garden_through("day_07_reckoning")
        set_clock(state, day=8, hour=20)
        yield state
    finally:
        registry.deactivate()


@pytest.fixture
def garden_after_day_eight() -> Iterator[GameState]:
    """Day 8 dealt (on day 9) and played; the clock at 20:00 on day 9, the night about to roll into day 10."""
    from engine.game.clock import set_clock
    from engine.games import registry

    try:
        state = _garden_through("day_08_mirrors")
        set_clock(state, day=9, hour=20)
        yield state
    finally:
        registry.deactivate()


def _receipt_decks(receipts: list[dict[str, Any]]) -> list[str]:
    return [r["args"]["deck_id"] for r in receipts]


def _answer_the_hand(state: GameState) -> None:
    from engine.content import director

    guard = 0
    while director.active(state) and guard < 64:
        director.resolve(state, chosen=director.options(state)[0]["id"])
        guard += 1
    assert not director.active(state)


def test_the_labyrinth_is_dealt_between_d5_01_and_d5_03(garden_at_day_five: GameState) -> None:
    from engine.content import director

    state = garden_at_day_five
    dealt = _receipt_decks(director.ensure_scene(state))
    assert dealt == ["day_05_labyrinth"]
    order: list[str] = []
    for _ in range(3):
        _answer_the_hand(state)
        order += _receipt_decks(director.ensure_scene(state))
    assert order[:2] == ["thorn_labyrinth", "day_05_heart"], order
    assert "labyrinth_threshold_crossed" in state.flags


def test_the_threshold_flag_is_written_by_d5_01_and_not_before(garden_at_day_five: GameState) -> None:
    from engine.content import director

    state = garden_at_day_five
    director.ensure_scene(state)
    assert not state.flags.get("labyrinth_threshold_crossed")
    assert state.scene["card_ids"] == ["D5_00_entry_bias", "D5_01_deal_the_interior"]
    director.resolve(state, chosen=director.options(state)[0]["id"])  # D5_00
    assert not state.flags.get("labyrinth_threshold_crossed")
    assert director.current_card(state).id == "D5_01_deal_the_interior"
    director.resolve(state, chosen=director.options(state)[0]["id"])  # D5_01
    assert state.flags.get("labyrinth_threshold_crossed")


def test_a_finished_old_day_five_goes_to_day_six(garden_at_day_five: GameState) -> None:
    from engine.content import director

    state = garden_at_day_five
    effects.apply_effect(state, {"type": "flag", "flag": "deck_played_day_05_labyrinth", "value": True})
    assert director.due(state)[0] == "day_06_roots"


def test_a_run_between_the_threshold_and_its_answer_is_dealt_nothing_early(
        garden_at_day_five: GameState) -> None:
    """day_06_roots' second branch is true while D5_01 waits; the open hand owns the turn."""
    from engine.content import director

    state = garden_at_day_five
    director.ensure_scene(state)
    assert director.active(state)
    assert director.ensure_scene(state) == []


def test_the_door_people_keep_to_their_grounds_on_days_ten_and_eleven(
        garden_after_day_eight: GameState) -> None:
    from engine.game.clock import advance_time
    from engine.world import npc_sim

    state = garden_after_day_eight
    advance_time(state, 5)
    assert state.world_day == 10, state.world_day
    seen_hours = 0
    for _ in range(48):
        if state.world_day > 11:
            break
        state.hunger = 0.0
        for npc_id, place in _GROUNDS.items():
            presence = npc_sim.resolve_npc(state, npc_id)
            assert presence is not None and presence.location_id == place and presence.available, (
                state.world_day, state.world_hour, npc_id, presence)
        seen_hours += 1
        advance_time(state, 1)
    assert seen_hours >= 40
    assert state.world_day == 12


def _force_every_draw(monkeypatch: pytest.MonkeyPatch) -> None:
    """The worst case: every probabilistic event draws on every eligible day."""
    import copy

    from engine.world import schedules

    real = schedules.load_schedules

    def loaded(*a: Any, **k: Any) -> Any:
        doc = copy.deepcopy(real(*a, **k))
        for spec in (doc.get("events") or {}).values():
            if isinstance(spec, dict) and "probability_per_day" in spec:
                spec["probability_per_day"] = 1.0
        return doc

    monkeypatch.setattr(schedules, "load_schedules", loaded)


def test_no_caravan_can_hold_lior_at_the_market_on_his_doors_days(
        garden_after_day_seven: GameState, monkeypatch: pytest.MonkeyPatch) -> None:
    """The caravan stops at day 7's deal: one forced at the roll into day 9 draws nothing."""
    from engine.game.clock import advance_time
    from engine.world import npc_sim

    _force_every_draw(monkeypatch)
    state = garden_after_day_seven                       # day 8, 20:00, day_07_reckoning played
    advance_time(state, 5)                               # the roll into day 9
    assert state.world_day == 9
    assert "caravan_arrival" not in [e.get("event_id") for e in state.world_events]
    effects.apply_effect(state, {"type": "flag", "flag": "deck_played_day_08_mirrors", "value": True})
    advance_time(state, 23)                              # the roll into day 10
    assert state.world_day == 10
    for _ in range(48):
        if state.world_day > 11:
            break
        state.hunger = 0.0
        assert "caravan_arrival" not in [e.get("event_id") for e in state.world_events]
        presence = npc_sim.resolve_npc(state, "lior")
        assert presence.location_id == "mirror_pools" and presence.available, (
            state.world_day, state.world_hour, presence)
        advance_time(state, 1)


def test_on_days_ten_and_eleven_every_event_naming_a_door_person_places_them_at_their_ground(
        garden_after_day_eight: GameState, monkeypatch: pytest.MonkeyPatch) -> None:
    from engine.game.clock import advance_time
    from engine.world import npc_sim

    _force_every_draw(monkeypatch)
    state = garden_after_day_eight
    state.awareness = 80                                  # the militia press's gate holds
    advance_time(state, 5)
    named = set()
    for _ in range(48):
        if state.world_day > 11:
            break
        state.hunger = 0.0
        for event in state.world_events:
            for npc_id in event.get("npc_ids", []):
                if npc_id in _GROUNDS:
                    named.add(event["event_id"])
                    assert event["location_id"] == _GROUNDS[npc_id], (event, npc_id)
        for npc_id, place in _GROUNDS.items():
            presence = npc_sim.resolve_npc(state, npc_id)
            assert presence.location_id == place and presence.available, (state.world_day, npc_id, presence)
        advance_time(state, 1)
    assert {"the_gate_keeps_its_watch", "winter_waits_at_the_spindle", "the_water_holds_still",
            "the_deep_comes_up", "militia_press"} <= named, named


def test_the_declared_events_are_clean_and_the_legacy_slots_are_gone() -> None:
    from engine.world.schedules import declared_event_problem

    doc = _read(GARDEN / "data" / "world" / "schedules.yaml")
    assert not {"caravan_arrival", "tinker_camp", "militia_press"} & set(doc), "legacy top-level slots remain"
    assert set(doc["events"]) == {"caravan_arrival", "tinker_camp", "militia_press",
                                  "the_gate_keeps_its_watch", "winter_waits_at_the_spindle",
                                  "the_water_holds_still", "the_deep_comes_up"}
    for event_id, spec in doc["events"].items():
        assert declared_event_problem(event_id, spec) is None, (event_id, declared_event_problem(event_id, spec))
        assert "goods" not in spec and "npc_id" not in spec


# ---------------------------------------------------------------------------
# v0.27.0 T6: the doors at their grounds (spec §4). T9 moves these to
# tests/test_wicked_garden_doors.py; T7 extended GROUND_DECKS with its five.
# ---------------------------------------------------------------------------

REPO = _ROOT

#: The eight ground decks (spec §4.2): one repeatable `priority: 1` deck a ground.
GROUND_DECKS = ["the_gate_at_dawn", "the_throne", "the_soft_hours",
                "the_deep", "the_spindle", "the_pools", "the_glade", "the_ledger"]

#: The four court visits (spec §5.5): one repeatable `priority: 1` deck each.
VISIT_DECKS = ["the_night_market", "the_aviary", "lior_at_the_water", "the_gate_watch"]


def _effects(beat: dict[str, Any]) -> list[dict[str, Any]]:
    return list(((beat.get("gate") or {}).get("on_pass") or {}).get("effects") or [])


def _clauses(when: Any) -> list[Any]:
    """A condition's top-level clauses: an `all:`'s members, or the condition itself."""
    if isinstance(when, dict) and set(when) == {"all"}:
        return list(when["all"])
    return [when]


def test_no_garden_lock_is_id_less() -> None:
    import yaml

    root = REPO / "games" / "wicked-garden" / "data"

    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "ending_lock":
                assert node.get("ending"), node
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for path in root.rglob("*.yaml"):
        walk(yaml.safe_load(path.read_text(encoding="utf-8")))


def test_every_door_beat_reads_its_own_eligibility() -> None:
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for deck_id in GROUND_DECKS:
            deck = deck_module.load_deck(deck_id)
            assert deck.priority == 1 and deck.repeatable, deck_id
            (card,) = deck.cards
            assert len(card.beats) <= 8, deck_id
            for beat in card.beats:
                locks = [e for e in _effects(beat) if e.get("type") == "ending_lock"]
                if locks and beat["id"] != "let_it_have_you":
                    assert {"ending": {"eligible": locks[0]["ending"]}} in _clauses(beat["when"]), beat["id"]


def test_every_gate_clause_has_an_id_and_its_own_reason_and_every_variant_a_tease() -> None:
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        table = endings_module.declared()
        assert len(table) == 23
        for ending_id, body in table.items():
            assert body["tease"], ending_id
            assert not any(ch.isdigit() for ch in body["tease"]), ending_id
            for clause in (endings_module._clause_list(body.get("requires"))
                           + endings_module._clause_list(body.get("completable"))):
                assert isinstance(clause, dict) and clause.get("id"), (ending_id, clause)
                reason = body["lock_reasons"].get(clause["id"])
                assert reason and not any(ch.isdigit() for ch in reason), (ending_id, clause["id"])


def test_every_seal_writes_the_gallery_and_the_seed() -> None:
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for ending_id in endings_module.declared():
            seal = endings_module.module_beats(ending_id)[-1]
            flags = {e.get("flag") for e in _effects(seal) if e.get("type") == "flag"}
            assert {"ending_gallery_unlocked", "ng_plus_seed_written"} <= flags, ending_id
            assert len(_effects(seal)) <= 4, ending_id


def test_the_finale_hand_ends_at_the_threshold() -> None:
    """Spec §4.6: F0, F1, F2, F2b, F5, F5b, F3; F4 and F6 gone; F3 the omen with no
    effect; F5 the toll alone; F1 eight grounds; F2's dual-standing beat offered only
    after the peer attempt."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        finale = deck_module.load_deck("day_09_finale")
        assert [c.id for c in finale.required] == [
            "F0_dawn", "F1_approach_vector", "F2_climax_collision", "F2b_declarations",
            "F5_epilogue_dual", "F5b_the_empty_rooms", "F3_point_of_no_return"]
        cards = {c.id: c for c in finale.cards}
        assert not {"F4_ending_module", "F6_gallery_and_ng_plus"} & set(cards)
        (omen,) = cards["F3_point_of_no_return"].beats
        assert _effects(omen) == []
        assert "go to the ground" in cards["F3_point_of_no_return"].text.lower()
        assert [b["id"] for b in cards["F5_epilogue_dual"].beats] == ["the_toll_is_charged_first"]
        approach = [b["id"] for b in cards["F1_approach_vector"].beats]
        assert len(approach) == 8 and {"go_to_the_soft_hours", "go_to_the_market"} <= set(approach)
        dual = next(b for b in cards["F2_climax_collision"].beats
                    if b["id"] == "the_court_rules_on_dual_standing")
        assert dual["when"] == {"flag": "labyrinth_result_peer_attempt"}


def _garden_after_the_finale(day: int, hour: int, where: str) -> GameState:
    """Every chapter played through the finale, the clock walked (fed) to ``day``/``hour``
    through `advance_time` so the presence events fire, the player at ``where``."""
    from engine.game.clock import advance_time

    state = _garden_through("day_09_finale")
    for deck_id in ("thorn_labyrinth", "day_05_heart"):
        effects.apply_effect(state, {"type": "flag", "flag": f"deck_played_{deck_id}", "value": True})
    target = float((day - 1) * 24 + hour)
    while state.world_clock_hours < target:
        state.hunger = 0.0
        advance_time(state, min(6.0, target - state.world_clock_hours))
    state.location_id = where
    return state


def test_the_finale_hand_locks_nothing() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_through("day_08_mirrors")
        dealt = _receipt_decks(director.ensure_scene(state))
        assert dealt == ["day_09_finale"], dealt
        _answer_the_hand(state)
        assert endings_module.locked(state) == endings_module.NONE_ID
        assert state.flags.get("deck_played_day_09_finale")
    finally:
        registry.deactivate()


def test_the_door_is_dealt_at_its_ground_and_outranks_the_backstop() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(12, 9, "gate_of_briars")
        assert director.due(state)[0] == "the_gate_at_dawn"
        state.location_id = "path_first_petals"
        assert director.due(state)[0] == "the_garden_keeps_you"
    finally:
        registry.deactivate()


def test_the_backstop_waits_for_day_twelve_and_locks_the_fail_forward() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(11, 20, "path_first_petals")
        assert director.due(state)[0] != "the_garden_keeps_you"
        registry.deactivate()
        state = _garden_after_the_finale(12, 8, "path_first_petals")
        assert _receipt_decks(director.ensure_scene(state)) == ["the_garden_keeps_you"]
        director.resolve(state, chosen="resolve")
        assert endings_module.locked(state) == "E4e"
        assert endings_module.module_ran(state) == "E4e"
    finally:
        registry.deactivate()


def test_a_ground_with_nothing_open_offers_the_fail_forward_and_not_yet() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(10, 9, "guest_house")
        assert _receipt_decks(director.ensure_scene(state)) == ["the_soft_hours"]
        assert [o["id"] for o in director.options(state)] == ["let_it_have_you", "not_yet"]
        director.resolve(state, chosen="not_yet")
        assert endings_module.locked(state) == endings_module.NONE_ID
        assert not director.active(state)
    finally:
        registry.deactivate()


def test_a_person_bound_door_is_shut_while_its_person_is_away() -> None:
    """E6c is open but Thornwake is not at the Gate (day 9 at noon, before the presence
    events): neither his door nor the fail-forward is offered, only `not_yet`, and a
    press of his door is refused in words."""
    from engine.content import director
    from engine.game.clock import set_clock
    from engine.game.quests import evaluate_condition
    from engine.games import registry

    try:
        state = _garden_through("day_09_finale")
        effects.apply_effect(state, {"type": "flag", "flag": "thornwake_squire_offered", "value": True})
        state.location_id = "gate_of_briars"
        set_clock(state, day=9, hour=12)
        assert not evaluate_condition(state, {"npc_here": "thornwake"})
        assert "E6c" in endings_module.eligible(state).eligible
        assert _receipt_decks(director.ensure_scene(state)) == ["the_gate_at_dawn"]
        assert [o["id"] for o in director.options(state)] == ["not_yet"]
        refused = director.resolve(state, chosen="the_squires_oath")
        assert refused.get("ok") is False and "not on this card" in refused["error"], refused
        assert endings_module.locked(state) == endings_module.NONE_ID
    finally:
        registry.deactivate()


@pytest.mark.parametrize("beat_id,favor", [
    ("inspect_without_swearing", 0), ("swear_the_reflection", 0),
    ("she_is_at_the_edge_of_the_pool", 0), ("she_is_at_the_edge_of_the_pool", 90)])
def test_every_way_through_the_mirror_opens_the_oath(beat_id: str, favor: int) -> None:
    """D8_03's three beats each write `mirror_shown`; the gated one on its fail too
    (plan review Minor 9)."""
    from engine.content import deck as deck_module
    from engine.games import registry

    try:
        state = _garden_through("day_07_reckoning")
        effects.apply_effect(state, {"type": "value", "name": "favor", "set": favor, "why": "test"})
        card = next(c for c in deck_module.load_deck("day_08_mirrors").cards
                    if c.id == "D8_03_mirror_of_endings")
        assert not endings_module.swear_open(state)
        (result,) = deck_module.resolve_card(state, card, chosen=beat_id)
        assert result.passed is (favor >= 65 or beat_id != "she_is_at_the_edge_of_the_pool")
        assert state.flags.get("mirror_shown") is True
        assert endings_module.swear_open(state)
    finally:
        registry.deactivate()


def test_swearing_the_door_home_shuts_the_kept_doors() -> None:
    """Spec §4.4: E1a's `closes:` writes `ending_closed_E3a`..`E3c`, which each variant's
    `completable:` reads, so the soft hours offer only the fail-forward afterwards."""
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(10, 9, "guest_house")
        for name, value in (("favor", 80), ("desire", 70), ("knowledge", 50)):
            effects.apply_effect(state, {"type": "value", "name": name, "set": value, "why": "test"})
        effects.apply_effect(state, {"type": "flag", "flag": "thrall_consent", "value": True})
        # E1a first, to swear: her word and the way out, autonomy enough to walk.
        effects.apply_effect(state, {"type": "flag", "flag": "sophia_will_discuss_leave", "value": True})
        effects.apply_effect(state, {"type": "value", "name": "autonomy", "set": 60, "why": "test"})
        assert "E1a" in endings_module.eligible(state).eligible
        assert effects.apply_effect(state, {"type": "ending_intent", "ending": "E1a"})["ok"]
        # Then down to a kept player's autonomy, where E3a and E3c would be open.
        effects.apply_effect(state, {"type": "value", "name": "autonomy", "set": 20, "why": "test"})
        report = endings_module.eligible(state)
        assert not {"E3a", "E3b", "E3c"} & set(report.eligible), report.eligible
        assert report.locked["E3a"] == [
            "cannot complete: You swore yourself to another way out at the water, and this room heard."]
        assert _receipt_decks(director.ensure_scene(state)) == ["the_soft_hours"]
        assert [o["id"] for o in director.options(state)] == ["let_it_have_you", "not_yet"]
    finally:
        registry.deactivate()


def test_without_the_oath_the_kept_doors_open() -> None:
    """The control for the test above: the same player, unsworn, is offered both."""
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(10, 9, "guest_house")
        for name, value in (("favor", 80), ("desire", 70), ("autonomy", 20)):
            effects.apply_effect(state, {"type": "value", "name": name, "set": value, "why": "test"})
        effects.apply_effect(state, {"type": "flag", "flag": "thrall_consent", "value": True})
        assert _receipt_decks(director.ensure_scene(state)) == ["the_soft_hours"]
        assert [o["id"] for o in director.options(state)] == ["soft_paradise", "dreaming", "not_yet"]
        director.resolve(state, chosen="dreaming")
        assert endings_module.locked(state) == "E3c"
        assert endings_module.module_ran(state) == "E3c"
    finally:
        registry.deactivate()


#: Spec §4.2's person-bound doors: beat id -> the person it needs.
PERSON_DOORS = {"the_squires_oath": "thornwake", "marras_hand": "mara_quill",
                "rooted": "mother_briar", "the_gardens_mouth": "mother_briar",
                "winter_consort": "ashen_vale", "the_mirrored_legion": "lior"}


def test_the_fail_forward_beat_reads_every_other_door_on_its_card() -> None:
    """E4e's `let_it_have_you` is offered exactly while none of its ground's endings is open
    (spec §4.2): its `none:` list is the card's other locks, no more and no fewer."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for deck_id in GROUND_DECKS:
            (card,) = deck_module.load_deck(deck_id).cards
            beats = {b["id"]: b for b in card.beats}
            others = [
                {"ending": {"eligible": lock["ending"]}}
                for b in card.beats if b["id"] != "let_it_have_you"
                for lock in _effects(b) if lock.get("type") == "ending_lock"
            ]
            fallback = beats["let_it_have_you"]
            assert _effects(fallback)[0] == {"type": "ending_lock", "ending": "E4e"}, deck_id
            assert sorted(map(str, fallback["when"]["none"])) == sorted(map(str, others)), deck_id


def test_each_person_bound_door_reads_its_person() -> None:
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        found = {}
        for deck_id in GROUND_DECKS:
            (card,) = deck_module.load_deck(deck_id).cards
            for beat in card.beats:
                people = [c["npc_here"] for c in _clauses(beat.get("when")) if isinstance(c, dict) and "npc_here" in c]
                if people:
                    found[beat["id"]] = people[0]
        assert found == PERSON_DOORS


def test_the_gates_text_gives_its_people_hours_not_presence() -> None:
    """Spec §4.2 (T6 review I1): the narrator is told when Thornwake and Mara keep the Gate, and
    that outside those hours neither is here."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        (card,) = deck_module.load_deck("the_gate_at_dawn").cards
        text = " ".join(card.text.split())
        assert "two days after the last day" in text
        assert "Outside those hours neither is here" in text


# ---------------------------------------------------------------------------
# v0.27.0 T7: the other five grounds' doors, and the four court visits (spec §4.2, §5.5).
# ---------------------------------------------------------------------------


def _doors_after_the_finale(day: int, hour: int, where: str) -> GameState:
    from engine.game.clock import set_clock

    state = _garden_through("day_09_finale")
    state.location_id = where
    set_clock(state, day=day, hour=hour)
    return state


def test_the_pools_door_waits_for_lior_and_then_locks_the_legion() -> None:
    """E6b open, Lior at court (day 9, 19:00): only `not_yet`; at noon he keeps the water and
    the legion's beat is offered and locks E6b by name."""
    from engine.content import director
    from engine.game.quests import evaluate_condition
    from engine.games import registry

    try:
        state = _doors_after_the_finale(9, 19, "mirror_pools")
        for flag in ("met_lior", "false_self_kissed"):
            effects.apply_effect(state, {"type": "flag", "flag": flag, "value": True})
        assert "E6b" in endings_module.eligible(state).eligible
        assert not evaluate_condition(state, {"npc_here": "lior"})
        assert _receipt_decks(director.ensure_scene(state)) == ["the_pools"]
        assert [o["id"] for o in director.options(state)] == ["not_yet"]
        director.resolve(state, chosen="not_yet")
        registry.deactivate()

        state = _doors_after_the_finale(9, 12, "mirror_pools")
        for flag in ("met_lior", "false_self_kissed"):
            effects.apply_effect(state, {"type": "flag", "flag": flag, "value": True})
        assert _receipt_decks(director.ensure_scene(state)) == ["the_pools"]
        assert [o["id"] for o in director.options(state)] == ["the_mirrored_legion", "not_yet"]
        director.resolve(state, chosen="the_mirrored_legion")
        assert endings_module.locked(state) == "E6b"
        assert endings_module.module_ran(state) == "E6b"
    finally:
        registry.deactivate()


@pytest.mark.parametrize("place,deck_id,flag,beat_id,ending", [
    ("night_market", "the_ledger", "market_true_debt", "true_debt", "E6d"),
    ("winter_spindle", "the_spindle", "ashen_victory", "winter_kill", "E4c"),
    ("feasting_glade", "the_glade", "public_feast_humiliation", "the_feast_table", "E4d"),
])
def test_a_ground_with_no_person_offers_its_door_at_any_hour(
        place: str, deck_id: str, flag: str, beat_id: str, ending: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _doors_after_the_finale(9, 4, place)
        effects.apply_effect(state, {"type": "flag", "flag": flag, "value": True})
        assert ending in endings_module.eligible(state).eligible
        assert _receipt_decks(director.ensure_scene(state)) == [deck_id]
        assert beat_id in [o["id"] for o in director.options(state)]
        assert "let_it_have_you" not in [o["id"] for o in director.options(state)]
        director.resolve(state, chosen=beat_id)
        assert endings_module.locked(state) == ending
        assert endings_module.module_ran(state) == ending
    finally:
        registry.deactivate()


def test_every_person_bound_ground_gives_its_people_hours_not_presence() -> None:
    """Spec §4.2 (T6 review I1, carried): each door card whose beats need a person says when
    that person keeps the ground, and that outside those hours they are not here."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for deck_id in ("the_deep", "the_spindle", "the_pools"):
            (card,) = deck_module.load_deck(deck_id).cards
            text = " ".join(card.text.split())
            assert "two days after the last day" in text, deck_id
            assert "Outside those hours" in text and "the narration does not put" in text, deck_id


#: Spec §5.5's visits: deck -> (place, person or None, last chapter played, flags its gate
#: needs, values its gate needs, an hour its person is there, an hour they are away (None:
#: no person), the writer beat, its until-flag, the chapter due beside it).
VISITS: dict[str, tuple] = {
    "the_night_market": ("night_market", None, "day_02_laws", (), {"knowledge": 30}, 22, None,
                         "buy_on_credit", "market_true_debt", "day_03_heat"),
    "the_aviary": ("aviary_unsent", "mara_quill", "day_03_heat", ("gift_refused", "looked_home_d1"),
                   {}, 10, 15, "agree_to_it", "mara_pact", "day_04_ashen"),
    "lior_at_the_water": ("mirror_pools", "lior", "day_02_laws", (), {}, 10, 19,
                          "pay_a_memory", "met_lior", "day_03_heat"),
    "the_gate_watch": ("gate_of_briars", "thornwake", "day_02_laws", (), {}, 7, 12,
                       "ask_it_honestly", "met_thornwake", "day_03_heat"),
}


def _visit_state(deck_id: str, *, hour: int | None = None, at: str | None = None) -> GameState:
    from engine.game.clock import set_clock

    place, _person, last, flags, values, present, _away, _beat, _until, _chapter = VISITS[deck_id]
    state = _garden_through(last)
    for flag in flags:
        effects.apply_effect(state, {"type": "flag", "flag": flag, "value": True})
    for name, value in values.items():
        effects.apply_effect(state, {"type": "value", "name": name, "set": value, "why": "test"})
    state.location_id = at or place
    set_clock(state, day=4, hour=present if hour is None else hour)
    return state


def _unmet(deck_id: str, state: GameState) -> None:
    """The visit's person away (or, for the Market, its knowledge gate unmet)."""
    from engine.game.clock import set_clock

    away = VISITS[deck_id][6]
    if away is None:
        effects.apply_effect(state, {"type": "value", "name": "knowledge", "set": 10, "why": "test"})
    else:
        set_clock(state, day=4, hour=away)


def _met(deck_id: str, state: GameState) -> None:
    from engine.game.clock import set_clock

    if VISITS[deck_id][6] is None:
        effects.apply_effect(state, {"type": "value", "name": "knowledge", "set": 30, "why": "test"})
    else:
        set_clock(state, day=4, hour=VISITS[deck_id][5])


def test_every_visit_is_one_required_menu_card_gated_only_by_its_deck() -> None:
    """Plan review C1: a required card's own `when:` is never read, so no visit card carries one,
    and the deck's `when:` holds the place, the person and the until-flag."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for deck_id, row in VISITS.items():
            place, person, until = row[0], row[1], row[8]
            raw = _read(GARDEN / "data" / "scenes" / f"{deck_id}.yaml")
            deck = deck_module.load_deck(deck_id)
            assert deck.priority == 1 and deck.repeatable and deck.draw == 0, deck_id
            (card,) = deck.cards
            assert card.required and "menu" in card.tags, deck_id
            assert all("when" not in c for c in raw["cards"]), deck_id
            clauses = _clauses(deck.when)
            assert {"at_location": place} in clauses, deck_id
            if person:
                assert {"npc_here": person} in clauses, deck_id
            nones = [c["none"] for c in clauses if isinstance(c, dict) and "none" in c]
            assert nones and {"flag": until} in nones[0], deck_id
            assert all(len(_effects(b)) <= 4 for b in card.beats), deck_id


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_not_due_away_from_its_place(deck_id: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id, at="path_first_petals")
        assert director.due(state)[0] == VISITS[deck_id][9]
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_dealt_ahead_of_a_due_chapter(deck_id: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        assert director.due(state) == (deck_id, "", "scheduled")
        assert _receipt_decks(director.ensure_scene(state)) == [deck_id]
        writer = VISITS[deck_id][7]
        assert writer in [o["id"] for o in director.options(state)]
        director.resolve(state, chosen=writer)
        assert state.flags.get(VISITS[deck_id][8]) is True
        assert not director.active(state)
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_not_due_while_its_person_is_away_and_spends_no_deal(deck_id: str) -> None:
    """Plan review C1: the person (or the gate) unmet, the director deals the chapter instead,
    the visit's played flag stays unset and its until-flag unwritten."""
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        _unmet(deck_id, state)
        assert director.due(state)[0] == VISITS[deck_id][9]
        assert _receipt_decks(director.ensure_scene(state)) == [VISITS[deck_id][9]]
        assert not state.flags.get(f"deck_played_{deck_id}")
        assert not state.flags.get(VISITS[deck_id][8])
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_comes_back_with_its_person_and_re_arms_on_leaving(deck_id: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        _unmet(deck_id, state)
        assert director.due(state)[0] != deck_id
        _met(deck_id, state)
        assert director.due(state)[0] == deck_id
        assert _receipt_decks(director.ensure_scene(state)) == [deck_id]
        decline = "refuse_her" if deck_id == "the_aviary" else "not_yet"
        assert director.resolve(state, chosen=decline).get("ok") is not False
        assert not director.active(state)
        assert not state.flags.get(VISITS[deck_id][8])   # declining writes nothing
        assert director.due(state)[0] != deck_id          # spent while its trigger holds
        state.location_id = "path_first_petals"
        assert deck_id in director.rearm(state)
        state.location_id = VISITS[deck_id][0]
        assert director.due(state)[0] == deck_id
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_not_due_once_its_flag_is_written(deck_id: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        effects.apply_effect(state, {"type": "flag", "flag": VISITS[deck_id][8], "value": True})
        assert director.due(state)[0] == VISITS[deck_id][9]
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_not_due_after_the_finale(deck_id: str) -> None:
    from engine.content import deck as deck_module
    from engine.content import director
    from engine.game.quests import evaluate_condition
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        for chapter in _CHAPTERS:
            effects.apply_effect(state, {"type": "flag", "flag": f"deck_played_{chapter}", "value": True})
        assert not evaluate_condition(state, deck_module.load_deck(deck_id).when)
        assert director.due(state)[0] != deck_id
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", ["lior_at_the_water", "the_gate_watch"])
def test_lior_and_thornwakes_visits_close_once_day_eight_is_played(deck_id: str) -> None:
    """Spec §5.5: these two windows end at `deck_played_day_08_mirrors`, not at the finale
    (T7 review M3): their person there, their flag unwritten, day 8 played, the finale not."""
    from engine.content import deck as deck_module
    from engine.content import director
    from engine.game.quests import evaluate_condition
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        assert director.due(state)[0] == deck_id         # the control: open on day 4
        for chapter in _CHAPTERS[: _CHAPTERS.index("day_08_mirrors") + 1]:
            effects.apply_effect(state, {"type": "flag", "flag": f"deck_played_{chapter}", "value": True})
        assert not state.flags.get("deck_played_day_09_finale")
        assert not evaluate_condition(state, deck_module.load_deck(deck_id).when)
        assert director.due(state)[0] == "day_09_finale"
    finally:
        registry.deactivate()


def test_the_aviary_waits_for_both_of_maras_gates() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state("the_aviary")
        effects.apply_effect(state, {"type": "flag", "flag": "looked_home_d1", "value": False})
        assert director.due(state)[0] == "day_04_ashen"
    finally:
        registry.deactivate()


def test_the_prompt_names_the_eight_grounds_and_the_night() -> None:
    """Spec §3.4: two lines under WHAT IS TRUE HERE, nothing else."""
    text = (GARDEN / "prompts" / "storyteller.md").read_text(encoding="utf-8")
    section = text.split("## WHAT IS TRUE HERE", 1)[1].split("\n## ", 1)[0]
    flat = " ".join(section.split())
    for place in ("Gate of Briars", "Heart Grove", "Guest House of Soft Hours", "Mother Briar's Deep",
                  "Winter Spindle", "Mirror Pools", "Feasting Glade", "Night Market"):
        assert place in flat, place
    assert "A day ends with a night, and the toll is charged before morning." in flat


# ---------------------------------------------------------------------------
# v0.27.0 T9: the calendar, the walks and the rest of spec §12.2, played from a new game
# ---------------------------------------------------------------------------


@pytest.fixture
def garden() -> Iterator[GameState]:
    """A new game of the Garden at its entry (seed 7), the story activated."""
    from engine.game.procgen import new_game_state
    from engine.games import registry

    registry.activate("wicked-garden")
    try:
        yield new_game_state(seed=7, location_id=registry.get("wicked-garden").entry_location)
    finally:
        registry.deactivate()


def test_a_run_that_never_travels_reaches_the_finale_on_day_ten(garden) -> None:
    from engine.content import director

    state = garden
    night = False
    dealt: list[tuple[str, int]] = []
    for _ in range(600):
        for receipt in director.ensure_scene(state, deal=not night):
            dealt.append((receipt["args"]["deck_id"], int(state.world_day)))
        night = False
        if not director.active(state):
            if state.flags.get("deck_played_day_09_finale"):
                break
            continue                       # a morning turn with no action
        receipt = director.resolve(state, chosen=director.options(state)[0]["id"])
        night = bool(receipt.get("night"))
    days = dict(dealt)
    assert days["day_00_prologue"] == 1 and days["day_09_finale"] == 10, dealt
    assert [d for d, _ in dealt].count("day_09_finale") == 1
    assert [d for d, _ in dealt].index("thorn_labyrinth") < [d for d, _ in dealt].index("day_05_heart")


#: The chapters whose finished hand ends with a night (`on_finish: {advance_to_hour: 8}`):
#: every day but the three-deck day 5's first two and the finale.
NIGHTS = ["day_00_prologue", "day_01_guest", "day_02_laws", "day_03_heat", "day_04_ashen",
          "day_05_heart", "day_06_roots", "day_07_reckoning", "day_08_mirrors"]


def test_every_chapter_with_a_night_ends_at_eight_the_next_morning(garden) -> None:
    """Each night moves the clock to 08:00 of the next day; the turn that carries it deals
    nothing (``ensure_scene(deal=False)``), and the next turn deals the next chapter."""
    from engine.content import director

    state = garden
    nights: list[tuple[str, int, int, int]] = []
    following: list[str] = []
    director.ensure_scene(state)
    for _ in range(600):
        if not director.active(state):
            if state.flags.get("deck_played_day_09_finale"):
                break
            dealt = director.ensure_scene(state)               # the morning's turn: it deals
            assert dealt, (state.world_day, state.world_hour)
            following.append(dealt[0]["args"]["deck_id"])
            continue
        deck_id = str(state.scene["deck_id"])
        day = int(state.world_day)
        receipt = director.resolve(state, chosen=director.options(state)[0]["id"])
        if receipt.get("night"):
            nights.append((deck_id, day, int(state.world_day), int(state.world_hour)))
            assert director.ensure_scene(state, deal=False) == []   # the night's own turn
            assert not director.active(state)
        else:
            director.ensure_scene(state)
    assert [n[0] for n in nights] == NIGHTS, nights
    assert all(to_day == day + 1 and hour == 8 for _deck, day, to_day, hour in nights), nights
    assert following == ["day_01_guest", "day_02_laws", "day_03_heat", "day_04_ashen", "day_05_labyrinth",
                         "day_06_roots", "day_07_reckoning", "day_08_mirrors", "day_09_finale"], following


def _thread(state: GameState, template: str) -> dict[str, Any]:
    rows = [t for t in state.threads if t.get("template") == template]
    assert len(rows) == 1, rows
    return rows[0]


def test_a_thread_due_in_one_day_is_discharged_by_d1_00_and_breaks_when_nothing_does(garden) -> None:
    """`hospitality_dawn` (due in one day) is sealed by `enter_as_guest`. Dealt on, `D1_00`
    keeps it; with the clock walked past its day and no chapter dealt, it breaks and its
    price is charged."""
    import copy

    from engine.content import director
    from engine.game import clocks
    from engine.game.clock import advance_time

    from tests import garden_doors as gd

    state = garden
    prefer = gd._with(gd.KEEP, P4_question_of_entry="enter_as_guest")
    gd.play(state, prefer, morning=lambda s, d: None, ground="", stop_at="D1_00_dawn_keeps_its_word")
    assert _thread(state, "hospitality_dawn")["status"] == "active"
    assert int(state.world_day) == 2

    left = copy.deepcopy(state)
    left.scene = {}
    favor = clocks.value_of(left, "favor")
    advance_time(left, 24)                              # past its day, no chapter dealt
    assert _thread(left, "hospitality_dawn")["status"] == "broken"
    assert clocks.value_of(left, "favor") < favor - 10  # on_break: favour -20

    assert director.resolve(state, chosen="resolve")["ok"]
    assert _thread(state, "hospitality_dawn")["status"] == "discharged"


def test_both_act_one_mortal_days_reach_day_five_at_fifty_two_and_the_heart(garden) -> None:
    """Review C1: the iron pin missed (`wander_the_labyrinth_edge` failed) and the gold fruit
    eaten each add a mortal day, so day 5 opens at 52, not 50, and the interior and the
    heart are still dealt: the threshold flag, not the debt, says the player went in."""
    from engine.content import director
    from engine.game import clocks, inventory

    from tests import garden_doors as gd

    state = garden
    prefer = gd._with(gd.KEPT, D1_07_afternoon_fork="wander_the_labyrinth_edge", DX_the_gold_fruit="eat_it")
    gd.play(state, prefer, morning=lambda s, d: None, ground="", stop_at="D5_00_entry_bias")
    assert inventory.quantity(state, "iron_pin") == 0
    assert state.flags.get("deck_drawn_day_03_heat_DX_the_gold_fruit")
    assert clocks.value_of(state, "time_debt_mortal_days") == 52
    dealt = gd.play(state, prefer, morning=lambda s, d: None, ground="", stop_at="D5_03_heart_trial_variants")
    assert [d for d, _ in dealt] == ["thorn_labyrinth", "day_05_heart"], dealt
    assert director.current_card(state).id == "D5_03_heart_trial_variants"


def test_the_epilogue_counts_ten_days_at_the_standard_pace() -> None:
    """A walk to a door ends on day 10 with a hundred days gone at home, and the epilogue's
    time line says so."""
    from endings_driver import Door, drive_ending
    from engine.game import epilogue
    from engine.game.procgen import new_game_state
    from engine.games import registry

    from tests import garden_doors as gd

    registry.activate("wicked-garden")
    try:
        state = new_game_state(seed=gd.SEEDS["E1a"], location_id="mortal_threshold")
        drive_ending(None, "E1a", Door.card(*gd.DOORS["E1a"]), gd.walk_to("E1a"), state=state)
        line = epilogue.time_line(state)
    finally:
        registry.deactivate()
    assert "You spent 10 days in the Wicked Garden" in " ".join(line.split()), line
    assert "roughly 100 days passed" in " ".join(line.split()), line


def test_every_garden_door_row_is_a_card_only_walk() -> None:
    """tests/test_finales.py registers every Garden ending (and the backstop) through a
    garden_doors walk, and every gate clause either has its UNEARNED walk or a reason."""
    from tests import garden_doors as gd
    from test_finales import ENDING_DOORS, UNEARNED_DOORS, UNFAILABLE

    rows = [r for r in ENDING_DOORS if r.slug == "wicked-garden"]
    assert all(isinstance(r.setup, gd.Walk) for r in rows)
    assert sorted(r.ending_id for r in rows) == sorted([*gd.DOORS, "E4e"])
    assert len(rows) == 24
    assert {r.door.target for r in rows if r.ending_id == "E4e"} == {"the_pools", "the_garden_keeps_you"}
    assert set(gd.PATHS) == set(gd.DOORS) == set(gd.BASES) == set(gd.GROUNDS)
    unearned = [r for r in UNEARNED_DOORS if r.slug == "wicked-garden"]
    assert all(isinstance(r.setup, gd.Walk) for r in unearned)
    assert {(r.ending_id, r.clause) for r in unearned} == set(gd.UNEARNED)
    assert set(gd.UNWALKABLE) <= UNFAILABLE["wicked-garden"]
    assert not set(gd.UNWALKABLE) & set(gd.UNEARNED)


#: What tests/garden_doors.py may import (spec §4.7: cards answered, roads walked, overlay
#: presses -- nothing else). An allowlist, so a new back door fails rather than slips past.
WALKER_IMPORTS = {
    "__future__": {"annotations"}, "collections": {"deque"}, "typing": {"Any", "Callable", "Optional"},
    "engine.game.state": {"GameState"}, "engine.game.locations": {"neighbours"},
    "engine.game.engine": {"GameEngine"}, "engine.agents.tool_dispatcher": {"execute_intent"},
    "engine.content": {"director"}, "engine.game": {"intents", "threads"},
    # The tables the doors harness and these walks share (v0.27.0 T10, ruling M13): data, plus one
    # pure helper whose own source is held to this same guard below.
    "scripts.simulate_garden": {"BACKSTOP", "DOORS", "GROUND_DECKS", "GROUNDS", "MORNINGS", "PATHS", "road"},
}
#: The engine module calls it may make: the turn's own entry points and two reads.
WALKER_CALLS = {
    "director": {"ensure_scene", "resolve", "options", "current_card", "active"},
    "intents": {"legal_intents"},
    "threads": {"active"},
}
#: Reflection and deletion, which would let any of the above be got around.
WALKER_FORBIDDEN_CALLS = {"setattr", "getattr", "delattr", "__import__", "exec", "eval", "compile", "vars"}


def walker_violations(source: str) -> list[str]:
    """Every way ``source`` (tests/garden_doors.py) steps outside the walker's allowlist."""
    import ast

    tree = ast.parse(source)
    out: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            out += [f"import {a.name}" for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            allowed = WALKER_IMPORTS.get(node.module or "", set())
            out += [f"from {node.module} import {a.name}" for a in node.names
                    if a.name not in allowed or a.asname]
        elif isinstance(node, ast.Delete):
            out.append(f"del: {ast.unparse(node)}")
    # A state is any parameter annotated GameState, and any name assigned from one (an alias).
    states: set[str] = set()
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            states |= {a.arg for a in fn.args.args + fn.args.kwonlyargs
                       if a.annotation is not None and "GameState" in ast.unparse(a.annotation)}

    def root(expr: ast.AST) -> str:
        """The name an attribute/subscript chain hangs off (a call's result is not that name)."""
        while isinstance(expr, (ast.Attribute, ast.Subscript)):
            expr = expr.value
        return expr.id if isinstance(expr, ast.Name) else ""

    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if not isinstance(target, ast.Name) and root(target) in states:
                    out.append(f"writes the state: {ast.unparse(node)}")
            value = getattr(node, "value", None)
            if isinstance(value, ast.Name) and value.id in states:
                out.append(f"aliases the state: {ast.unparse(node)}")
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        if isinstance(func, ast.Name) and func.id in WALKER_FORBIDDEN_CALLS:
            out.append(f"calls {func.id}: {ast.unparse(node)}")
        if isinstance(func, ast.Attribute):
            base = root(func)
            module = func.value.id if isinstance(func.value, ast.Name) else ""
            if module in WALKER_CALLS and func.attr not in WALKER_CALLS[module]:
                out.append(f"calls {module}.{func.attr}: {ast.unparse(node)}")
            if base in states and func.attr != "get":
                out.append(f"calls a method on the state: {ast.unparse(node)}")
            if base == "importlib":
                out.append(f"imports by name: {ast.unparse(node)}")
    return out


def test_the_walker_writes_no_state_of_its_own() -> None:
    """garden_doors imports only what WALKER_IMPORTS allows, calls only WALKER_CALLS on the
    engine, never writes, aliases or calls a method (but ``.get``) on a state, and never
    deletes or reflects: a walk is cards answered, roads walked and overlay presses (§4.7)."""
    source = (_ROOT / "tests" / "garden_doors.py").read_text(encoding="utf-8")
    assert walker_violations(source) == []
    # The helper it takes from the harness is held to the same allowlist (v0.27.0 T10).
    import inspect

    from scripts import simulate_garden

    assert walker_violations(inspect.getsource(simulate_garden.road)) == []


@pytest.mark.parametrize("back_door", [
    "    director.begin(state, 'day_09_finale')\n",
    "    state.flags.update({'mara_pact': True})\n",
    "    del state.flags['mara_pact']\n",
    "    setattr(state, 'location_id', 'gate_of_briars')\n",
    "    s = state\n",
    "    state.flags['mara_pact'] = True\n",
], ids=["begin", "flags-update", "del", "setattr", "alias", "subscript"])
def test_the_walker_guard_catches_a_back_door(back_door: str) -> None:
    """The guard's canary: each back door, added to the walker's `_toward`, is reported."""
    source = (_ROOT / "tests" / "garden_doors.py").read_text(encoding="utf-8")
    anchor = "def _toward(state: GameState, goal: str) -> None:\n"
    assert anchor in source
    patched = source.replace(anchor, anchor + "    from engine.content import director\n" + back_door, 1)
    assert walker_violations(patched), back_door
    assert walker_violations(source) == []


def test_no_door_card_offers_more_than_eight_beats() -> None:
    """The card verb's cap is eight (spec §4.1); the validator only advises past it."""
    from engine.games import registry

    registry.activate("wicked-garden")
    try:
        for deck_id in [*GROUND_DECKS, "the_garden_keeps_you"]:
            for card in deck_module.load_deck(deck_id).cards:
                assert len(card.beats) <= 8, (deck_id, card.id, len(card.beats))
    finally:
        registry.deactivate()


@pytest.mark.parametrize("seed", range(1, 11))
def test_over_ten_seeds_every_door_person_stands_at_their_ground(seed: int) -> None:
    from engine.game.clock import advance_time, set_clock
    from engine.games import registry
    from engine.world import npc_sim

    try:
        state = _garden_through("day_08_mirrors", seed=seed)
        set_clock(state, day=9, hour=20)
        advance_time(state, 5)
        assert state.world_day == 10
        while state.world_day < 12:
            for npc_id, place in _GROUNDS.items():
                presence = npc_sim.resolve_npc(state, npc_id)
                assert presence is not None and presence.location_id == place and presence.available, (
                    seed, state.world_day, state.world_hour, npc_id, presence)
            advance_time(state, 1)
    finally:
        registry.deactivate()


def test_after_swearing_the_door_home_the_quiet_night_is_kept(garden) -> None:
    """Spec §4.4: the mirror's oath pressed while D8_04 is dealt (a dealt card does not refuse
    `swear`), and D8_07's `the_quiet_night`, gated on that oath, takes its `on_pass`."""
    from engine.content import director
    from engine.game import clocks
    from engine.game import endings

    from tests import garden_doors as gd

    state = garden
    gd.play(state, gd.KEEP, morning=lambda s, d: None, ground="", stop_at="D8_04_false_self")
    assert gd.press(state, {"action": "swear", "target": "E1a"})["success"]
    assert endings.intent(state) == "E1a"
    gd.play(state, gd.KEEP, morning=lambda s, d: None, ground="", stop_at="D8_07_night_before")
    desire = clocks.value_of(state, "desire")
    assert director.resolve(state, chosen="the_quiet_night")["ok"]
    assert clocks.value_of(state, "desire") == max(0, desire - 2)        # on_pass: desire -2
    assert all(state.flags.get(f"ending_closed_{e}") for e in ("E3a", "E3b", "E3c"))


def test_without_the_oath_the_quiet_night_falls_back(garden) -> None:
    from engine.content import director
    from engine.game import clocks

    from tests import garden_doors as gd

    state = garden
    gd.play(state, gd.KEEP, morning=lambda s, d: None, ground="", stop_at="D8_07_night_before")
    desire = clocks.value_of(state, "desire")
    assert director.resolve(state, chosen="the_quiet_night")["ok"]
    assert clocks.value_of(state, "desire") == desire                   # on_fail: knowledge only


def test_the_dual_standing_is_not_offered_without_the_peer_attempt(garden) -> None:
    from engine.content import director

    from tests import garden_doors as gd

    state = garden
    gd.play(state, gd.KEEP, morning=lambda s, d: None, ground="", stop_at="F2_climax_collision")
    assert not state.flags.get("labyrinth_result_peer_attempt")
    assert "the_court_rules_on_dual_standing" not in [o["id"] for o in director.options(state)]


def test_with_the_peer_attempt_the_dual_standing_is_offered(garden) -> None:
    from engine.content import director

    from tests import garden_doors as gd

    state = garden
    gd.play(state, gd.EQUAL, morning=lambda s, d: None, ground="", stop_at="F2_climax_collision")
    assert state.flags.get("labyrinth_result_peer_attempt")
    assert "the_court_rules_on_dual_standing" in [o["id"] for o in director.options(state)]


def test_day_eight_is_dealt_whole_in_authored_order(garden) -> None:
    """Spec §6.2: day 8's hand is its spine in authored order, `D8_01` first, then its pool."""
    from engine.content import director

    from tests import garden_doors as gd

    state = garden
    gd.play(state, gd.KEEP, morning=lambda s, d: None, ground="", stop_at="D8_01_summons")
    deck = deck_module.load_deck("day_08_mirrors")
    spine = [c.id for c in deck.required]
    assert state.scene["deck_id"] == "day_08_mirrors"
    assert state.scene["card_ids"][: len(spine)] == spine
    assert spine[0] == "D8_01_summons" and director.current_card(state).id == "D8_01_summons"


# ---------------------------------------------------------------------------
# v0.27.0 T9 fix round 2: an equal wears no collar (the ruling, docs/GOVERNANCE.md)
# ---------------------------------------------------------------------------


def _collared(garden: GameState) -> str:
    """The gift taken as D1_05's `accept_the_gift` takes it: the collar, and its bond."""
    from engine.game import threads

    receipt = effects.apply_effect(garden, {"type": "thread", "op": "gift", "item_id": "collar_soft_thorns",
                                            "name": "Collar of Soft Thorns", "from": "sophia"})
    assert receipt.get("ok"), receipt
    live = [t for t in threads.active(garden) if t.get("template") == "obligation_gift"]
    assert len(live) == 1 and "collar_soft_thorns" in (live[0].get("bound_items") or []), live
    return str(live[0]["id"])


def _collar_shuts_e2(state: GameState) -> bool:
    from engine.game import inventory

    reason = "cannot complete: " + endings_module.declared()["E2a"]["lock_reasons"]["e2_no_collar"]
    shut = reason in endings_module.eligible(state).locked.get("E2a", [])
    assert shut == bool(inventory.quantity(state, "collar_soft_thorns")), shut
    return shut


def test_the_collar_worn_shuts_the_equal_endings(garden) -> None:
    _collared(garden)
    assert _collar_shuts_e2(garden)


def test_a_renegotiated_bond_still_holding_the_collar_shuts_them(garden) -> None:
    from engine.game import threads

    thread_id = _collared(garden)
    effects.apply_effect(garden, {"type": "value", "name": "knowledge", "set": 30})
    out = threads.transform(garden, thread_id, "service_named")
    assert out["ok"], out
    assert "collar_soft_thorns" in (out["thread"].get("bound_items") or [])
    assert _collar_shuts_e2(garden)


def test_a_cut_takes_the_collar_off(garden) -> None:
    from engine.game import threads

    thread_id = _collared(garden)
    effects.apply_effect(garden, {"type": "item", "item_id": "mirror_glass_knife", "name": "Mirror-Glass Knife"})
    out = threads.cut(garden, thread_id, using="mirror_glass_knife")
    assert out.get("ok"), out
    assert not _collar_shuts_e2(garden)


def test_a_discharged_bond_leaves_the_collar_worn(garden) -> None:
    """The ruling pinned: the bond settled, the gift still worn, the equal endings still shut."""
    from engine.game import threads

    thread_id = _collared(garden)
    effects.apply_effect(garden, {"type": "value", "name": "knowledge", "set": 30})
    new_id = str(threads.transform(garden, thread_id, "service_named")["thread"]["id"])
    effects.apply_effect(garden, {"type": "flag", "flag": "deck_played_day_04_ashen"})
    assert garden.flags.get("service_named_owed")
    out = threads.discharge(garden, new_id)
    assert out.get("ok") and out["thread"]["status"] == "discharged", out
    assert _collar_shuts_e2(garden)


# ---------------------------------------------------------------------------
# v0.27.0 T12: the mirror's ground labels and the people strip (spec 8.2, 8.5).
# ---------------------------------------------------------------------------

import re as _re  # noqa: E402

_GROUNDS_JS = _ROOT / "ui" / "src" / "stories" / "wicked-garden" / "grounds.js"
_GROUND_ROW = _re.compile(r'^\s*(E\d[a-e]):\s*\[\s*"([a-z_]*)"\s*,\s*"([^"]+)"\s*\]\s*,?\s*$', _re.MULTILINE)
_FAIL_FORWARD = "E4e"


def _walk(node: Any) -> Iterator[Any]:
    """Every mapping and list under ``node``, node first."""
    yield node
    if isinstance(node, dict):
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


_BACKSTOP = "the_garden_keeps_you"


def _door_places() -> dict[str, set[str]]:
    """Ending id -> the places of every deck holding an `ending_lock` for it, found anywhere in the deck
    (any beat, outcome or gate branch), the place read from an `at_location` anywhere in its `when`. A deck
    that locks an ending with no place is the backstop and no other."""
    places: dict[str, set[str]] = {}
    for path in sorted((GARDEN / "data" / "scenes").glob("*.yaml")):
        deck = _read(path)
        locks = [n["ending"] for n in _walk(deck.get("cards") or []) if isinstance(n, dict) and n.get("type") == "ending_lock"]
        if not locks:
            continue
        at = [n["at_location"] for n in _walk(deck.get("when") or {}) if isinstance(n, dict) and "at_location" in n]
        if not at:
            assert deck.get("id", path.stem) == _BACKSTOP, f"{path.name} locks an ending and is dealt at no place"
            continue
        assert len(set(at)) == 1, f"{path.name} names more than one place: {at}"
        for ending in locks:
            places.setdefault(ending, set()).add(at[0])
    return places


def test_the_plugins_ground_table_is_the_door_decks_places() -> None:
    """The plugin's table (a JS file, read as text) names, per ending, the ground its door deck is dealt at."""
    table = {m.group(1): (m.group(2), m.group(3)) for m in _GROUND_ROW.finditer(_GROUNDS_JS.read_text(encoding="utf-8"))}
    places = _door_places()
    assert set(table) == set(places), "the table and the door decks name different endings"
    assert len(table) == 23
    locations = {loc["id"]: loc["name"] for loc in _locations()}
    for ending, (place, words) in table.items():
        if ending == _FAIL_FORWARD:
            # E4e has a beat on every ground (and the backstop): the table names no one ground.
            assert place == "" and len(places[ending]) >= 8
            continue
        assert places[ending] == {place}, f"{ending}: the plugin says {place!r}, the deck is dealt at {places[ending]}"
        assert words.lower().removeprefix("the ") == locations[place].lower().removeprefix("the "), (ending, words)


def _locations() -> list[dict[str, Any]]:
    raw = _read(GARDEN / "data" / "world" / "locations.yaml")
    rows = raw.get("locations", raw) if isinstance(raw, dict) else raw
    if isinstance(rows, dict):
        return [{"id": key, **value} for key, value in rows.items()]
    return list(rows)


def test_the_manifest_declares_the_three_panels() -> None:
    manifest = _read(GARDEN / "game.yaml")
    assert manifest["ui"] == {"plugin": "wicked-garden", "panels": ["people", "negotiation", "rolls"]}


def test_a_chapters_last_card_turn_carries_its_night_in_the_payload_and_deals_nothing() -> None:
    """v0.27.0 T12 fix round 1 (M1): through ``run_turn`` with a stub narrator, the turn that answers a
    chapter's last card emits ``tool_receipts`` holding the card receipt's ``night`` (what the client reads),
    the clock has moved to the morning, and no new hand is dealt on that turn (spec 6.1)."""
    import json

    from engine.content import director
    from engine.game.clock import set_clock
    from engine.games import registry
    from engine.scenes.default_state import SessionStore, run_turn

    registry.activate("wicked-garden")
    try:
        llm = lambda _m: json.dumps({"narration": "The hour closes over it.", "choices": [{"id": "a", "text": "Wait"}]})  # noqa: E731
        session = SessionStore().create(seed=7, llm_fn=llm)
        state = session.engine.state
        for deck_id in _CHAPTERS[: _CHAPTERS.index("day_03_heat") + 1]:
            effects.apply_effect(state, {"type": "flag", "flag": f"deck_played_{deck_id}", "value": True})
        set_clock(state, day=4, hour=9)
        run_turn(session, "The player waits")                       # the turn that deals day_04_ashen
        assert director.active(state) and state.scene["deck_id"] == "day_04_ashen"
        night = None
        for _ in range(40):
            card = director.current_card(state)
            assert card is not None
            offered = [row["id"] for row in director.options(state)]
            payload = run_turn(session, "The player chooses", intent={"action": "card", "target": offered[0] if offered else "resolve"})
            receipts = [r for r in payload["tool_receipts"] if r.get("skill") == "resolve_scene_card"]
            found = [r["result"]["night"] for r in receipts if isinstance(r.get("result"), dict) and r["result"].get("night")]
            if found:
                night = found[0]
                break
            assert director.active(state), "the hand ended without a night"
        assert night is not None, "no card turn carried a night"
        assert set(night) >= {"from_day", "to_day", "hours"} and night["to_day"] == night["from_day"] + 1
        assert state.world_hour == 8 and state.world_day == night["to_day"]
        assert not director.active(state), "a new hand was dealt on the night's own turn"
        assert state.scene == {} or not state.scene.get("card_ids")
    finally:
        registry.deactivate()
