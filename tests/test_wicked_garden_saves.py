"""
v0.26.0 Wicked Garden saves load and play on v0.27.0 (spec §11.1, §12.4). Recorded ONCE by plan T0
from a worktree at 20daffd under CLOCKWORK_GARDEN_RECORD=1, each built through the director exactly
as v0.26.0 dealt the story (chapters by `min_day`, a day walked as 24 hours of `advance_time`).
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

import pytest

SAVES = Path(__file__).parent / "fixtures" / "garden_saves_v0260"
RECORD = os.environ.get("CLOCKWORK_GARDEN_RECORD") == "1"
SLUG = "wicked-garden"


def _answer(state: Any, *, stop_at: str = "", guard: int = 64) -> None:
    """Answer the open hand's first offered beat, card by card, stopping BEFORE ``stop_at``."""
    from engine.content import director

    for _ in range(guard):
        card = director.current_card(state)
        if card is None or (stop_at and card.id == stop_at):
            return
        director.resolve(state, chosen=director.options(state)[0]["id"])


def _play_to(state: Any, deck_id: str, *, stop_at: str = "", whole: bool = False) -> None:
    """Deal and answer each chapter as v0.26.0 did until ``deck_id`` is dealt; then stop at
    ``stop_at`` inside it, or answer it whole."""
    from engine.content import director
    from engine.game.clock import advance_time

    for _ in range(40):
        for receipt in director.ensure_scene(state):
            assert receipt["result"].get("ok"), receipt
        if state.scene.get("deck_id") == deck_id:
            if whole:
                _answer(state)
            else:
                _answer(state, stop_at=stop_at)
            return
        _answer(state)
        advance_time(state, 24)
    raise AssertionError(f"{deck_id} was never dealt")


def _after_day_one(state: Any) -> None:
    from engine.content import director

    for _ in range(2):
        director.ensure_scene(state)
        _answer(state)


def _sophia_breaks_on_day_five(state: Any) -> None:
    from engine.content import director
    from engine.game.clock import advance_time
    from engine.game.effects import apply_effect

    _play_to(state, "day_05_labyrinth", whole=True)
    apply_effect(state, {"type": "value", "name": "sophia_break", "set": 5, "why": "T0 fixture"})
    advance_time(state, 1)              # a walk: the beat fires only in advance_time (spec §1.5)
    director.ensure_scene(state)        # v0.26.0 deals D8_06b alone here: the lost day 8
    assert state.scene.get("card_ids") == ["D8_06b_sophia_unmasked"], state.scene


def _locked_e6e(state: Any) -> None:
    from engine.game.effects import apply_effect

    apply_effect(state, {"type": "flag", "flag": "mara_pact"})
    _play_to(state, "day_09_finale", stop_at="F3_point_of_no_return")
    assert apply_effect(state, {"type": "ending_intent", "ending": "E6e"})["ok"]
    _answer(state)


BUILDERS: dict[str, Callable[[Any], None]] = {
    "new_run": lambda state: None,
    "after_day_one_unturned": _after_day_one,
    "day5_past_d5_01": lambda s: _play_to(s, "day_05_labyrinth", stop_at="D5_04_pressure_or_shortcut"),
    "day5_before_d5_01": lambda s: _play_to(s, "day_05_labyrinth", stop_at="D5_00_entry_bias"),
    "day5_finished": lambda s: _play_to(s, "day_05_labyrinth", whole=True),
    "sophia_break_day5_lost_day8": _sophia_breaks_on_day_five,
    "mid_finale_before_f3": lambda s: _play_to(s, "day_09_finale", stop_at="F3_point_of_no_return"),
    "locked_e6e": _locked_e6e,
}
NAMES = tuple(BUILDERS)


def _new_state() -> Any:
    from engine.game.procgen import new_game_state
    from engine.games import registry

    return new_game_state(player_name="Ash", seed=7, location_id=registry.get(SLUG).entry_location)


def load_fixture(name: str) -> Any:
    from engine.game.state import GameState
    from engine.persistence.migrations import migrate

    raw = json.loads((SAVES / f"{name}.json").read_text(encoding="utf-8"))
    return GameState.from_dict(migrate(raw, slug=SLUG))


@pytest.fixture
def garden():
    from tests.flagship_overhaul_recorder import active

    with active(SLUG):
        yield


def test_the_v0260_garden_saves_exist_or_are_made_now(garden) -> None:
    if RECORD:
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
def test_a_v0260_garden_save_loads_plays_a_stub_turn_and_round_trips(garden, name: str, tmp_path: Path) -> None:
    from engine.persistence.saves import SaveStore
    from engine.scenes.default_state import SessionStore, run_turn

    state = load_fixture(name)
    session = SessionStore().create(seed=7, llm_fn=lambda m, **k: json.dumps(
        {"narration": "The Garden holds its breath, and then lets it go, slowly, as it always does. " * 3,
         "choices": [{"id": "a", "text": "Go on"}]}))
    session.engine.state = state
    run_turn(session, "The player chooses: Go on")
    store = SaveStore(root=tmp_path)
    save_id = store.save(session.engine.state, memory=session.ledger.to_dict())
    again, _memory = store.load(save_id)
    assert again.to_save_dict() == session.engine.state.to_save_dict()
