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


# ---------------------------------------------------------------------------
# v0.27.0 T9: what each v0.26.0 save does next (spec §11.1, §12.4)
# ---------------------------------------------------------------------------


def _deals_to(state: Any, *, until: str = "", guard: int = 400) -> list[tuple[str, int]]:
    """Play on as v0.27.0 deals it -- each card's first offered beat, a morning with no action
    after each night -- until ``until`` has been dealt and answered whole (or nothing is dealt).
    Returns ``(deck id, cards in its hand)`` for every deal."""
    from engine.content import director

    dealt: list[tuple[str, int]] = []
    night = False
    for _ in range(guard):
        for receipt in director.ensure_scene(state, deal=not night):
            dealt.append((receipt["args"]["deck_id"], len(state.scene.get("card_ids") or [])))
        night = False
        if not director.active(state):
            if not dealt or (until and dealt[-1][0] == until) or not until:
                return dealt
            continue
        receipt = director.resolve(state, chosen=director.options(state)[0]["id"])
        assert receipt.get("ok"), receipt
        night = bool(receipt.get("night"))
    raise AssertionError(f"never finished: {dealt[-3:]}")


def _finish_the_hand(state: Any) -> list[str]:
    from engine.content import director

    answered = []
    for _ in range(64):                          # a hand is never longer (director.MAX_SCENE_CARDS)
        if not director.active(state):
            break
        card = director.current_card(state)      # skips a card gone from its deck
        if card is None:
            break
        answered.append(card.id)
        assert director.resolve(state, chosen=director.options(state)[0]["id"]).get("ok")
    return answered


def test_an_unturned_calendar_is_dealt_day_two_next(garden) -> None:
    from engine.content import director

    state = load_fixture("after_day_one_unturned")
    assert not director.active(state)
    receipts = director.ensure_scene(state)
    assert [r["args"]["deck_id"] for r in receipts] == ["day_02_laws"]


def test_a_day_five_past_d5_01_finishes_short_a_toll_and_never_reaches_a_hundred_days(garden) -> None:
    """The cards that moved to `day_05_heart` are skipped ("card gone from deck"), the hand
    finishes, and with no threshold flag `day_06_roots` is next: the heart and its toll are
    lost, so the run is ten days short to the end (spec §11.1, plan review Minor 14). This save
    already owed one shard besides its five tolls, so it ends at 91, not a v0.27.0 run's 101."""
    from engine.content import deck, director
    from engine.game import clocks, endings
    from engine.game.quests import evaluate_condition

    state = load_fixture("day5_past_d5_01")
    debt = clocks.value_of(state, "time_debt_mortal_days")
    _finish_the_hand(state)
    assert not state.flags.get("labyrinth_threshold_crossed")
    assert clocks.value_of(state, "time_debt_mortal_days") == debt == 51
    assert [r["args"]["deck_id"] for r in director.ensure_scene(state)] == ["day_06_roots"]
    _finish_the_hand(state)
    dealt = [d for d, _n in _deals_to(state, until="day_08_mirrors")]
    assert dealt[-1] == "day_08_mirrors"
    _deals_to(state)                                  # the finale, dealt and played to F5b
    rooms = next(c for c in deck.load_deck("day_09_finale").cards
                 if c.id == "F5b_the_empty_rooms").beats[0]["gate"]["when"]
    assert not evaluate_condition(state, rooms), "F5b's rooms were shown"
    assert clocks.value_of(state, "time_debt_mortal_days") == debt + 40 == 91
    report = endings.eligible(state)
    assert "E1d" not in report.eligible
    reason = endings.declared()["E1d"]["lock_reasons"]["e1d_the_debt"]
    assert reason in report.locked["E1d"]             # the one place `e1d_the_debt` is seen failing
    assert not clocks.is_full(state, "mortal_collapse")
    assert not state.flags.get("mortal_life_unrecoverable")


def test_a_day_five_before_d5_01_is_dealt_the_interior_and_then_the_heart(garden) -> None:
    from engine.content import director

    state = load_fixture("day5_before_d5_01")
    answered = _finish_the_hand(state)
    assert answered == ["D5_00_entry_bias", "D5_01_deal_the_interior"], answered
    assert state.flags.get("labyrinth_threshold_crossed")
    assert [r["args"]["deck_id"] for r in director.ensure_scene(state)] == ["thorn_labyrinth"]
    _finish_the_hand(state)
    assert [r["args"]["deck_id"] for r in director.ensure_scene(state)] == ["day_05_heart"]


def test_a_finished_old_day_five_is_dealt_day_six(garden) -> None:
    from engine.content import director

    state = load_fixture("day5_finished")
    assert [r["args"]["deck_id"] for r in director.ensure_scene(state)] == ["day_06_roots"]


def test_a_lost_day_eight_keeps_its_loss_and_is_never_dealt_a_one_card_hand_again(garden) -> None:
    """The save holds v0.26.0's one-card hand (`D8_06b` alone, the lost day 8): no state is
    rewritten, so it is answered as saved. Its promise is spent, nothing forced is pending,
    and from there every chapter is dealt whole -- day 6, day 7, then the finale, day 8 kept
    lost -- with no card of a played chapter ever dealt alone again (E2's guard)."""
    from engine.content import director
    from engine.game import clocks

    state = load_fixture("sophia_break_day5_lost_day8")
    assert state.scene["card_ids"] == ["D8_06b_sophia_unmasked"]
    assert _finish_the_hand(state) == ["D8_06b_sophia_unmasked"]
    assert "D8_06b_sophia_unmasked" not in clocks.forced_scenes(state)
    dealt = _deals_to(state, until="day_09_finale")
    assert [d for d, _n in dealt] == ["day_06_roots", "day_07_reckoning", "day_09_finale"], dealt
    assert all(n > 1 for _d, n in dealt), dealt
    assert not director.active(state)


def test_a_finale_saved_before_f3_finishes_without_a_lock_and_never_shows_f4_or_f6(garden) -> None:
    from engine.game import endings

    state = load_fixture("mid_finale_before_f3")
    answered = _finish_the_hand(state)
    assert "F3_point_of_no_return" in answered
    assert not {"F4_ending_module", "F6_gallery_and_ng_plus"} & set(answered), answered
    assert endings.locked(state) == endings.NONE_ID


def test_a_save_locked_to_e6e_stays_locked(garden) -> None:
    from engine.content import director
    from engine.game import endings

    state = load_fixture("locked_e6e")
    assert endings.locked(state) == "E6e"
    director.ensure_scene(state)
    _finish_the_hand(state)
    assert endings.locked(state) == "E6e"
