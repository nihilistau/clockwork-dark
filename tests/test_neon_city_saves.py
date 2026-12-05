"""
v0.27.0 NEON CITY saves load and play on v0.28.0 (spec §11.1, §12.4). Recorded ONCE by plan T0 from a
worktree at b8f0cfb under CLOCKWORK_NEON_RECORD=1, each built as v0.27.0 played the story: quest stages
raised by `QuestEngine.set_narrative_flag` (the narrator's one write), values by `apply_effect`, time by
`advance_time`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

import pytest

SAVES = Path(__file__).parent / "fixtures" / "neon_saves_v0270"
RECORD = os.environ.get("CLOCKWORK_NEON_RECORD") == "1"
SLUG = "neon-city"


def _new_state() -> Any:
    from engine.game import procgen

    return procgen.new_game_state(player_name="Ash", seed=7)


def _pass(state: Any) -> None:
    from engine.game.quests import QuestEngine

    for _ in range(3):                           # stages chain within a turn
        QuestEngine.evaluate(state)


def _nf(state: Any, *flags: str) -> None:
    from engine.game.quests import QuestEngine

    for flag in flags:
        assert QuestEngine.set_narrative_flag(state, flag), flag
        _pass(state)


def _at(state: Any, place: str) -> None:
    state.location_id = place
    _pass(state)                                 # the visited ledger records it


def _give(state: Any, **row: Any) -> None:
    from engine.game.effects import apply_effect

    apply_effect(state, row)


def _stage(state: Any, quest: str) -> Any:
    return (state.quests.get(quest) or {}).get("stage_index")


def _new_run(state: Any) -> None:
    _pass(state)


def _at_a_reader(state: Any) -> None:
    _pass(state)
    _nf(state, "nf_shard_watched")
    assert _stage(state, "forty_seconds") == 1, state.quests.get("forty_seconds")


def _gate_open(state: Any) -> None:
    from engine.game.quests import QuestEngine

    _at_a_reader(state)
    _at(state, "ghost_alley")
    _nf(state, "nf_read_lyra")
    _at(state, "club_noir")
    _nf(state, "nf_registry_bought")
    _nf(state, "nf_registry_read")
    assert state.flags.get("floor87_named")
    _give(state, type="value", name="standing_lyra", delta=15)
    _at(state, "junkyard_sprawl")
    _nf(state, "nf_shift_worked")
    _nf(state, "nf_chassis_hauled")
    _nf(state, "nf_chassis_sold_yard")
    _at(state, "synthsec_gridpoint")
    assert state.location_id == "synthsec_gridpoint"
    assert "the_gate" in state.arcs_unlocked


def _beyond_the_wire_hot(state: Any) -> None:
    _gate_open(state)
    _give(state, type="value", name="heat", delta=75)
    _at(state, "shadow_crossing")
    assert not state.flags.get("wire_open")
    from engine.state.active import store_for

    assert store_for(state).get("heat") >= 75      # delta 75 on the opening heat (7 at seed 7)


def _one_hand_at_the_lift(state: Any) -> None:
    _beyond_the_wire_hot(state)
    # The Count opens on a gate option; the crossing then wants provisions and the walk to the lift head
    # (`lift_reached` is the_shadow_crossing's, and keys_and_hands starts on it).
    _give(state, type="flag", flag="gate_option_papers")
    _give(state, type="item", item_id="sealed_ration", name="Sealed Ration", qty=1)
    _pass(state)
    _nf(state, "nf_provisioned")
    _at(state, "shadow_crossing")
    _at(state, "the_lift")
    assert state.flags.get("lift_reached")
    _give(state, type="item", item_id="access_codes", name="Lift Access Codes", qty=1)
    _give(state, type="flag", flag="dita_crewed")
    _pass(state)
    assert _stage(state, "keys_and_hands") == 1, state.quests.get("keys_and_hands")


def _in_the_core(state: Any) -> None:
    _one_hand_at_the_lift(state)
    _nf(state, "nf_crew_sworn")
    _nf(state, "nf_descend")
    _at(state, "core_hall")
    assert _stage(state, "who_holds_the_pen") == 0, state.quests.get("who_holds_the_pen")


def _past_the_date(state: Any) -> None:
    from engine.game.clock import advance_time

    _pass(state)
    for _ in range(60):
        if state.world_day >= 22:
            break
        advance_time(state, 24.0)
        _pass(state)
    assert state.world_day >= 22
    assert state.flags.get("timestamp_due")
    # The Count opens on a gate option, here at the date itself (the quest starts on `timestamp_final_week`).
    _give(state, type="flag", flag="gate_option_papers")
    _pass(state)
    assert "the_count" in state.arcs_unlocked
    assert (state.quests.get("the_appointment") or {}).get("status") == "active"
    assert _stage(state, "the_appointment") == 0


def _crew_threads_live(state: Any) -> None:
    from engine.game import threads

    _gate_open(state)
    for thread, source in (("ditas_cut", "dita_halvorsen"), ("danes_arrangement", "ivo_dane")):
        threads.seal(state, threads.offer(state, thread, source=source))
    due = {t["template"]: t["due_day"] for t in threads.active(state)}
    assert due == {"ditas_cut": 11, "danes_arrangement": 10}, due


def _locked_walk_away(state: Any) -> None:
    from engine.game import endings

    # Not (6): walk_away is completable only while the player has NOT stood in the core hall
    # (`visited: core_hall` closes it), so it is locked from the lift head with the crew intact.
    _one_hand_at_the_lift(state)
    _give(state, type="flag", flag="nf_walk_away")
    _give(state, type="flag", flag="appointment_broken")
    _give(state, type="ending_lock", ending="walk_away")
    assert endings.locked(state) == "walk_away"


BUILDERS: dict[str, Callable[[Any], None]] = {
    "new_run": _new_run,
    "at_a_reader": _at_a_reader,
    "gate_open": _gate_open,
    "beyond_the_wire_hot": _beyond_the_wire_hot,
    "one_hand_at_the_lift": _one_hand_at_the_lift,
    "in_the_core": _in_the_core,
    "past_the_date": _past_the_date,
    "crew_threads_live": _crew_threads_live,
    "locked_walk_away": _locked_walk_away,
}
NAMES = ("new_run", "at_a_reader", "gate_open", "beyond_the_wire_hot", "one_hand_at_the_lift",
         "in_the_core", "past_the_date", "crew_threads_live", "locked_walk_away")
assert tuple(BUILDERS) == NAMES


def load_fixture(name: str) -> Any:
    from engine.game.state import GameState
    from engine.persistence.migrations import migrate

    raw = json.loads((SAVES / f"{name}.json").read_text(encoding="utf-8"))
    return GameState.from_dict(migrate(raw, slug=SLUG))


@pytest.fixture
def neon():
    from tests.flagship_overhaul_recorder import active

    with active(SLUG):
        yield


def test_the_v0270_neon_saves_exist_or_are_made_now(neon) -> None:
    if RECORD:
        from tests.test_flagship_overhaul_isolation import _at_v0270

        _at_v0270()
        SAVES.mkdir(parents=True, exist_ok=True)
        for name, build in BUILDERS.items():
            state = _new_state()
            build(state)
            save = state.to_save_dict()
            save["session_id"] = name
            (SAVES / f"{name}.json").write_text(json.dumps(save, indent=1, sort_keys=True) + "\n",
                                                encoding="utf-8")
    assert sorted(p.stem for p in SAVES.glob("*.json")) == sorted(NAMES)


@pytest.mark.parametrize("name", NAMES)
def test_a_v0270_neon_save_loads_plays_a_stub_turn_and_round_trips(neon, name: str, tmp_path: Path) -> None:
    from engine.persistence.saves import SaveStore
    from engine.scenes.default_state import SessionStore, run_turn

    state = load_fixture(name)
    session = SessionStore().create(seed=7, llm_fn=lambda m, **k: json.dumps(
        {"narration": "The Grid's tickers stutter, hold one frame too long, and resume. " * 3,
         "choices": [{"id": "a", "text": "Go on"}]}))
    session.engine.state = state
    run_turn(session, "The player chooses: Go on")
    store = SaveStore(root=tmp_path)
    save_id = store.save(session.engine.state, memory=session.ledger.to_dict())
    again, _memory = store.load(save_id)
    assert again.to_save_dict() == session.engine.state.to_save_dict()


# -- v0.28.0 T8: each fixture's outcome under v0.28.0 (spec §11.1, §12.4) ------------------------------

STUB_TURN = json.dumps({"narration": "The Grid's tickers stutter, hold one frame too long, and resume. " * 3,
                        "choices": [{"id": "a", "text": "Go on"}]})


def _session(state: Any) -> Any:
    from engine.scenes.default_state import SessionStore

    session = SessionStore().create(seed=7, llm_fn=lambda m, **k: STUB_TURN)
    session.engine.state = state
    return session


def _stub_turn(state: Any) -> Any:
    """One turn whose choice declares no intent, through `run_turn` (the stub narrator)."""
    from engine.scenes.default_state import run_turn

    session = _session(state)
    run_turn(session, "The player chooses: Go on")
    return session.engine.state


def _fed(state: Any) -> None:
    from engine.game.effects import apply_effect

    if state.hunger > 0:
        apply_effect(state, {"type": "hunger", "delta": -state.hunger})
    if state.stats.hp < state.stats.max_hp:
        apply_effect(state, {"type": "hp", "delta": state.stats.max_hp - state.stats.hp})


def _to_hour(state: Any, hour: int) -> None:
    """The clock moved by its one writer to ``hour`` (the runner fed first), and the turn's quest pass."""
    from engine.game.clock import advance_time, hours_until

    _fed(state)
    if state.world_hour != hour:
        advance_time(state, hours_until(state, hour))
    _fed(state)
    _pass(state)


def _due(state: Any) -> str:
    from engine.content import director

    return director.due(state)[0]


def _value(state: Any, name: str) -> float:
    from engine.state.active import store_for

    return store_for(state).get(name)


def test_new_run_a_turn_with_no_intent_moves_no_clock(neon) -> None:
    """(1) `tick_hours: 0.0`: a resumed v0.27.0 run's turn with no action leaves the clock where it was."""
    state = load_fixture("new_run")
    before = (state.world_day, state.world_hour)
    after = _stub_turn(state)
    assert (after.world_day, after.world_hour) == before


def test_at_a_reader_lyra_reads_the_shard(neon) -> None:
    """(2) `forty_seconds` at `walk_it_to_a_reader`: at Ghost Alley with Lyra there, `F2` is the next deal."""
    from engine.game.quests import evaluate_condition

    state = load_fixture("at_a_reader")
    state.location_id = "ghost_alley"
    _to_hour(state, 21)
    assert evaluate_condition(state, {"npc_here": "lyra_vance"})
    assert _due(state) == "f2_lyra_reads_it"


def test_gate_open_dane_is_dealt_at_the_anchor(neon) -> None:
    """(3) The gate open: at the Anchor at 20:00, `S1` is the next deal."""
    state = load_fixture("gate_open")
    assert "the_gate" in state.arcs_unlocked
    state.location_id = "rusty_anchor"
    _to_hour(state, 20)
    assert _due(state) == "s1_drink_where_he_drinks"


def test_an_undercroft_mapped_save_knows_the_undercroft(neon) -> None:
    """§11.1: a save with `undercroft_mapped` knows `the_undercroft` at load (`known_when`), its road open."""
    from engine.game.effects import apply_effect
    from engine.game.locations import is_known, road_refusal

    state = load_fixture("gate_open")
    assert not is_known(state, "the_undercroft")
    apply_effect(state, {"type": "flag", "flag": "undercroft_mapped"})
    assert is_known(state, "the_undercroft")
    assert road_refusal(state, "ripper_street", "the_undercroft") == ""


def test_beyond_the_wire_hot_walks_back_and_is_refused_out_by_the_wire(neon) -> None:
    """(4) At `shadow_crossing` at heat 82 (75 on the opening's 7), no `wire_open`: the travel intent offers the
    Grid Point and the walk back succeeds; from there the wire refuses with its own sentence (the first failing
    clause: `wire`, before `mast`)."""
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import intents
    from engine.game.engine import GameEngine, active_engine
    from engine.game.locations import road_refusal

    state = load_fixture("beyond_the_wire_hot")
    assert state.location_id == "shadow_crossing" and _value(state, "heat") == 82
    assert not state.flags.get("wire_open")
    roads = {t for v in intents.legal_intents(state) if v.action == "travel" for t, _ in v.options}
    assert "synthsec_gridpoint" in roads
    _fed(state)
    engine = GameEngine(state)
    with active_engine(engine):
        (receipt,) = execute_intent({"action": "travel", "target": "synthsec_gridpoint"}, engine)
    assert receipt.get("success") and state.location_id == "synthsec_gridpoint", receipt
    assert road_refusal(state, "synthsec_gridpoint", "shadow_crossing") == (
        "The checkpoint passes paper, a corporal's four seconds, or nobody.")
    roads = {t for v in intents.legal_intents(state) if v.action == "travel" for t, _ in v.options}
    assert "shadow_crossing" not in roads


def test_one_hand_at_the_lift_waits_for_a_second(neon) -> None:
    """(5) At the lift with `keys_and_hands` at `the_hands` and one crew flag (`dita_crewed`, set by the v0.27.0
    recorder as an effect: synthetic, as is the Count's opener `gate_option_papers`): the stage now wants
    `crew_committed` (two of four, `X2`), so it stays at `the_hands`, and `X2` is not dealt until a second crew
    flag is set."""
    from engine.content import deck as deck_module
    from engine.game.effects import apply_effect
    from engine.game.quests import evaluate_condition

    state = load_fixture("one_hand_at_the_lift")
    assert state.location_id == "the_lift" and state.flags.get("dita_crewed")
    x2 = deck_module.load_deck("x2_hands_on_the_winch")
    _pass(state)
    assert _stage(state, "keys_and_hands") == 1
    assert not evaluate_condition(state, x2.when)
    assert _due(state) != "x2_hands_on_the_winch"
    apply_effect(state, {"type": "flag", "flag": "anchor_family"})
    _pass(state)
    assert _stage(state, "keys_and_hands") == 1
    assert evaluate_condition(state, x2.when)


def test_in_the_core_the_pen_is_dealt_on_the_next_turn(neon) -> None:
    """(6) In `core_hall` with `who_holds_the_pen` active: the next turn deals `C9_the_pen`."""
    from engine.content import director

    state = _stub_turn(load_fixture("in_the_core"))
    assert director.active(state)
    assert director.current_card(state).id == "C9_the_pen"


def test_past_the_date_deals_the_appointment_by_its_own_when(neon) -> None:
    """(7) Past the date with `timestamp_due` fired in v0.27.0 and the appointment unanswered (the arc opened
    after day 22 by the recorder's synthetic `gate_option_papers`): the beat's world-ledger row carries no
    forced scene (review m2), so `AP2` is SCHEDULED by its deck's `when:` and the next turn deals it; a copy that
    answered through the narrator (the stage's flag, the quest pass run) deals nothing."""
    from engine.content import director
    from engine.game import clocks
    from engine.game.effects import apply_effect

    state = load_fixture("past_the_date")
    assert "ap2_wherever_you_stand" not in clocks.forced_scenes(state)
    assert director.due(state) == ("ap2_wherever_you_stand", "", "scheduled")
    played = _stub_turn(load_fixture("past_the_date"))
    assert director.current_card(played).id == "AP2_wherever_you_stand"

    other = load_fixture("past_the_date")
    apply_effect(other, {"type": "flag", "flag": "appointment_kept"})
    _pass(other)
    assert (other.quests.get("the_appointment") or {}).get("status") == "completed"
    assert _due(other) != "ap2_wherever_you_stand"
    other = _stub_turn(other)
    assert not director.active(other) or director.current_card(other).id != "AP2_wherever_you_stand"


def test_past_the_date_with_the_appointment_expired_is_not_dealt_it_again(neon) -> None:
    """T8 review M2: a v0.27.0 run whose appointment expired (`timestamp_final_week` on day 14, nine days to
    answer) had only `appointment_missed` written (v0.27.0's `on_fail`; v0.28.0's also writes
    `appointment_resolved`), and its quest is failed, not completed. `AP2` must not deal it a second chance:
    its `break_the_pattern` would write `walk_away`'s `pattern_broken` on a run that missed the date."""
    from engine.game.effects import apply_effect

    state = load_fixture("past_the_date")
    apply_effect(state, {"type": "flag", "flag": "appointment_missed"})
    assert not state.flags.get("appointment_resolved")
    assert _due(state) != "ap2_wherever_you_stand"


def test_crew_threads_live_keep_their_v0270_terms(neon) -> None:
    """(8) Review m8: v0.27.0's records keep the terms they were sealed with -- their due days, no
    `discharge_requires` (a free Settle, anywhere) -- so a live `ditas_cut` still breaks on its old due day
    (`crew_burned`), and a cut naming a cutter v0.28.0 removed is refused in the engine's words."""
    from engine.game import threads
    from engine.game.clock import advance_time

    state = load_fixture("crew_threads_live")
    live = {t["template"]: t for t in threads.active(state)}
    assert {k: v["due_day"] for k, v in live.items()} == {"ditas_cut": 11, "danes_arrangement": 10}
    for place in ("synthsec_gridpoint", "neon_strip", "the_lift"):
        state.location_id = place
        assert all(threads.can_discharge(state, t) for t in live.values()), place
    ok, why = threads.can_cut(state, live["ditas_cut"]["id"], "paid_in_full")
    assert not ok and "not a thing that cuts" in why, why
    assert not state.flags.get("crew_burned")
    while state.world_day <= 11:
        _fed(state)
        advance_time(state, 6.0)
    assert threads.get(state, live["ditas_cut"]["id"])["status"] == "broken"
    assert state.flags.get("crew_burned")


def test_locked_walk_away_stays_locked(neon) -> None:
    """(9) Locked to `walk_away` (built from fixture 5, its flags and the lock set as effects by the recorder,
    not through the narrator): the lock holds under v0.28.0 and its epilogue row is `walk_away`'s."""
    from engine.game import endings, epilogue

    state = load_fixture("locked_walk_away")
    assert endings.locked(state) == "walk_away"
    state = _stub_turn(state)
    assert endings.locked(state) == "walk_away"
    card = epilogue.render(state, endings.locked(state))
    assert card is not None and card.ending_id == "walk_away"
    assert card.title == str(epilogue.declared()["walk_away"].get("title") or "walk_away")


@pytest.mark.parametrize("name", NAMES)
def test_a_v0270_neon_save_keeps_its_world_and_gains_no_forage_ground(neon, name: str) -> None:
    """Review M3 (v0.28.0 T5, S32): `state.procgen` rides the save, so a v0.27.0 run keeps the world it was
    generated with -- no forage node, so no scavenge verb -- while a new run is dealt the fourteen nodes."""
    from engine.game import foraging, intents

    state = load_fixture(name)
    assert not (state.procgen.forest or {}).get("forage_nodes")
    for place in ("neon_strip", "ghost_alley", "junkyard_sprawl"):
        assert foraging.nodes_at(state, place) == [], place
    state.location_id = "neon_strip"
    assert "forage" not in {v.action for v in intents.legal_intents(state)}
    fresh = _new_state()
    assert len(fresh.procgen.forest["forage_nodes"]) == 14
    assert foraging.nodes_at(fresh, "neon_strip")
