"""
v0.28.0 LONG CON saves load and play on v0.29.0 (spec §11.1, §12.4). Recorded ONCE by plan T0 from a
worktree at a39569e under CLOCKWORK_LONG_CON_RECORD=1, each built as v0.28.0 played the story: quest stages
raised by `QuestEngine.set_narrative_flag` (the narrator's one write), values and flags by `apply_effect`,
time by `advance_time`.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

import pytest

SAVES = Path(__file__).parent / "fixtures" / "long_con_saves_v0280"
RECORD = os.environ.get("CLOCKWORK_LONG_CON_RECORD") == "1"
SLUG = "the-long-con"
NAMES = ("new_run", "at_ask_the_bar", "cold_room_no_lamp", "case_closed", "starving", "frame_at_three")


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
    _pass(state)


def _give(state: Any, **row: Any) -> None:
    from engine.game.effects import apply_effect

    apply_effect(state, row)


def _stage(state: Any, quest: str = "the_dead_man_photographed") -> Any:
    return (state.quests.get(quest) or {}).get("stage_index")


def _new_run(state: Any) -> None:
    _pass(state)


def _at_ask_the_bar(state: Any) -> None:
    _pass(state)
    _at(state, "the_ledger_offices")
    _nf(state, "nf_read_the_obituary")
    assert _stage(state) == 1, state.quests.get("the_dead_man_photographed")


def _cold_room_no_lamp(state: Any) -> None:
    _at_ask_the_bar(state)
    _at(state, "cadenza_bar")
    _nf(state, "nf_sonia_named_the_tailor")
    _at(state, "harbour_road")
    _nf(state, "nf_saw_the_manifest")
    _at(state, "the_drying_room")
    assert _stage(state) == 3, state.quests.get("the_dead_man_photographed")
    assert not any(i.id == "hand_lamp" for i in state.inventory), "no such item exists at v0.28.0"


def _case_closed(state: Any) -> None:
    from engine.game import endings

    _cold_room_no_lamp(state)
    _nf(state, "nf_opened_the_cold_room")
    assert endings.locked(state) == "carrying_it"
    assert state.flags.get("the_case_closed")


def _starving(state: Any) -> None:
    from engine.game.clock import advance_time

    for _ in range(400):
        if state.world_day >= 4:
            break
        advance_time(state, 1.0)
        _pass(state)
    assert state.world_day >= 4
    assert state.hunger >= 85, state.hunger
    assert state.stats.hp == 0, state.stats.hp


def _frame_at_three(state: Any) -> None:
    from engine.game import clocks
    from engine.game.clock import advance_time

    _give(state, type="value", name="heat", delta=50)
    _give(state, type="value", name="standing", delta=-30)
    _give(state, type="flag", flag="nf_opened_the_cold_room")
    advance_time(state, 1.0)
    assert clocks.value_of(state, "the_frame") == 3
    for beat in ("clock_beat_frame_from_heat", "clock_beat_frame_from_no_friends",
                 "clock_beat_frame_from_the_cold_room", "being_looked_at"):
        assert state.flags.get(beat), beat
    assert not state.flags.get("clock_beat_frame_full")


BUILDERS: dict[str, Callable[[Any], None]] = {
    "new_run": _new_run,
    "at_ask_the_bar": _at_ask_the_bar,
    "cold_room_no_lamp": _cold_room_no_lamp,
    "case_closed": _case_closed,
    "starving": _starving,
    "frame_at_three": _frame_at_three,
}
assert tuple(BUILDERS) == NAMES


def load_fixture(name: str) -> Any:
    from engine.game.state import GameState
    from engine.persistence.migrations import migrate

    raw = json.loads((SAVES / f"{name}.json").read_text(encoding="utf-8"))
    return GameState.from_dict(migrate(raw, slug=SLUG))


@pytest.fixture
def long_con():
    from tests.flagship_overhaul_recorder import active

    with active(SLUG):
        yield


def test_the_v0280_long_con_saves_exist_or_are_made_now(long_con) -> None:
    if RECORD:
        from tests.test_flagship_overhaul_isolation import _at_v0280

        _at_v0280()
        SAVES.mkdir(parents=True, exist_ok=True)
        for name, build in BUILDERS.items():
            state = _new_state()
            build(state)
            save = state.to_save_dict()
            save["session_id"] = name
            (SAVES / f"{name}.json").write_text(json.dumps(save, indent=1, sort_keys=True) + "\n",
                                                encoding="utf-8")
    assert sorted(p.stem for p in SAVES.glob("*.json")) == sorted(NAMES)


STUB_TURN = json.dumps({"narration": "The laundry below starts its afternoon, and steam climbs the stairs. " * 3,
                        "choices": [{"id": "a", "text": "Go on"}]})


@pytest.mark.parametrize("name", NAMES)
def test_a_v0280_long_con_save_loads_plays_a_stub_turn_and_round_trips(long_con, name: str, tmp_path: Path) -> None:
    from engine.persistence.saves import SaveStore
    from engine.scenes.default_state import SessionStore, run_turn

    state = load_fixture(name)
    session = SessionStore().create(seed=7, llm_fn=lambda m, **k: STUB_TURN)
    session.engine.state = state
    run_turn(session, "The player chooses: Go on")
    store = SaveStore(root=tmp_path)
    save_id = store.save(session.engine.state, memory=session.ledger.to_dict())
    again, _memory = store.load(save_id)
    assert again.to_save_dict() == session.engine.state.to_save_dict()


# ---------------------------------------------------------------------------
# v0.29.0 T8: what each v0.28.0 save does on v0.29.0 (spec §11.1)
# ---------------------------------------------------------------------------

LIGHT = "Down there you take a light or you do not go down."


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


def _run(state: Any) -> Any:
    """The card-only walker over a loaded save (`tests/long_con_walks.py`): roads, rests and card answers through
    the engine's own verbs and the deal, `not_yet` where a card offers it."""
    from tests.long_con_walks import Run

    return Run(state=state)


def test_new_run_keeps_its_hour_and_o1_deals_when_delphine_is_in(long_con) -> None:
    """(1) `new_run` (08:00): the hour is kept; a stub turn with no intent moves no clock; `O1` is dealt when
    Delphine is next at the office (14:00), rested to."""
    state = load_fixture("new_run")
    assert (state.world_day, state.world_hour) == (1, 8)
    after = _stub_turn(state)
    assert (after.world_day, after.world_hour) == (1, 8)
    run = _run(after)
    assert run.settle() == []
    run.wait_for("O1_the_retainer")
    assert run.dealt == ["O1_the_retainer"] and run.state.world_hour >= 14
    assert run.answered == [("O1_the_retainer", "not_yet")]


def test_at_ask_the_bar_keeps_its_stage_and_c1_is_next_at_the_cadenza(long_con) -> None:
    """(2) `at_ask_the_bar`: the completed morgue stays completed; at the Cadenza from 16:00 the next deal is
    `C1_who_dresses_a_man`."""
    state = load_fixture("at_ask_the_bar")
    run = _run(state)
    run.settle()
    assert run.stage() == 1
    run.go("cadenza_bar")
    run.wait_for("C1_who_dresses_a_man", max_hours=30)
    assert run.dealt[run.arrived] == "C1_who_dresses_a_man", run.dealt
    assert run.stage() == 2                                             # its first beat (no `not_yet`) carried it


def test_cold_room_no_lamp_walks_out_and_is_refused_back_in(long_con) -> None:
    """(3) `cold_room_no_lamp`: in the drying room without a lamp (no such item at v0.28.0), the road out to
    the harbour is open (the gate is inbound only), and the road back in is refused in the `light` sentence."""
    from engine.game.engine import GameEngine

    state = load_fixture("cold_room_no_lamp")
    assert state.location_id == "the_drying_room"
    run = _run(state)
    run.settle()
    assert "harbour_road" in run.roads()
    run.go("harbour_road")
    assert "the_drying_room" not in run.roads()
    refused = GameEngine(run.state).move_to("the_drying_room")
    assert not refused.success and refused.message == LIGHT, refused
    assert run.state.location_id == "harbour_road"


def test_case_closed_stays_carrying_it_and_its_epilogue_renders(long_con) -> None:
    """(4) `case_closed`: v0.28.0's id-less lock took `carrying_it`; it stays locked, and its epilogue renders."""
    from engine.game import endings, epilogue

    state = load_fixture("case_closed")
    assert endings.locked(state) == "carrying_it"
    after = _stub_turn(state)
    assert endings.locked(after) == "carrying_it"
    card = epilogue.render(after, endings.locked(after))
    assert card.title == str(epilogue.declared()["carrying_it"].get("title") or "carrying_it")


def test_starving_is_fed_by_the_story_and_healed_by_the_cot(long_con) -> None:
    """(5) `starving` (hunger 100, hp 0 at v0.28.0): this story's hunger is 0 (`survival.yaml`), so after the
    first action that spends hours the hunger is 0 and the prompt's condition block no longer says
    "starving"; after one sleep on the office cot it no longer says "hurt"."""
    from engine.agents.prompts import _condition_block

    state = load_fixture("starving")
    assert "starving" in _condition_block(state)
    run = _run(state)
    run.rest("rest_short")
    assert run.state.hunger == 0
    assert "starving" not in _condition_block(run.state)
    assert run.state.location_id == "the_office"
    run.rest("sleep_bed")
    assert "hurt" not in _condition_block(run.state), _condition_block(run.state)


def test_frame_at_three_fires_no_kept_rule_twice_and_waits_for_the_fourth(long_con) -> None:
    """(6) `frame_at_three`: none of the kept rules fires again, the interview is NOT dealt on load or on the
    next turn (no `clock_beat_frame_full`; revision C1), the two new rules may fire, and a fill to 4 forces
    `the_interview` at the next hour spent."""
    from engine.content import director
    from engine.game import clocks

    state = load_fixture("frame_at_three")
    assert clocks.value_of(state, "the_frame") == 3
    run = _run(state)
    run.settle()
    assert not run.dealt and director.due(state)[0] != "the_interview"
    after = _stub_turn(run.state)
    run = _run(after)
    run.rest("rest_short")
    new = {"frame_from_burning": run.value("heat") >= 75, "frame_from_her_brother": False}
    assert clocks.value_of(run.state, "the_frame") == 3 + sum(new.values())
    assert not run.state.flags.get("clock_beat_frame_full")
    assert "TI_01_the_small_room" not in run.dealt
    _give(run.state, type="value", name="the_frame", delta=1)
    run.rest("rest_short")
    assert run.state.flags.get("clock_beat_frame_full")
    assert "TI_01_the_small_room" in run.dealt, run.dealt
