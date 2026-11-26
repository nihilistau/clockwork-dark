"""
v0.25.0 saves load and play on v0.26.0 (spec §9.1). Recorded ONCE by plan T0 from a worktree at
b4542f8 under CLOCKWORK_FLAGSHIP_RECORD=1: four flagship saves (H1_the_question dealt with The
Hearth Holds open; L1_watch_them_choose dealt mid-levy; H1_the_question dealt with that ending shut,
its beat-level `when:` taking the other branch; an ending locked) and one save per other story.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

import pytest

from tests import clockwork_doors as doors

SAVES = Path(__file__).parent / "fixtures" / "v025_saves"
RECORD = os.environ.get("CLOCKWORK_FLAGSHIP_RECORD") == "1"
OTHERS = ("hue-and-cry", "neon-city", "wicked-garden", "the-long-con", "dev-story", "read-receipts")


def _deal(deck_id: str, first_card: str) -> Callable[[Any], None]:
    """Deal ``deck_id`` and assert which card came first. Every card of the flagship's door and
    levy decks gates on a quest, so the caller sets that gate first: on a bare
    ``new_game_state`` nothing is eligible and ``begin`` returns ``ok: False`` (plan review I3)."""
    def build(state: Any) -> None:
        from engine.content import director

        director.end(state)
        receipt = director.begin(state, deck_id)
        assert receipt.get("ok"), (deck_id, receipt)
        assert director.active(state), deck_id
        assert state.scene["card_ids"][0] == first_card, (deck_id, state.scene["card_ids"])
    return build


def _door(state: Any) -> None:
    """H1_the_question dealt with The Hearth Holds eligible: its `stay` beat's `when:` is true."""
    doors.hearth_door(state)
    _deal("the_morning_firing", "H1_the_question")(state)


def _mid_levy(state: Any) -> None:
    """L1_watch_them_choose dealt: `militia_press` active at stage 0 (L1's own gate). `begin` reads
    the cards' gates only; the deck's `at_location`/`npc_here` matter to `due`, not here, but the
    player is stood in the square in Sera's evening hours anyway so the save is one play can reach."""
    doors.stand(state, "edgewood_square", 19)          # Sera at the notice board, 18-20
    doors.at_stage(state, "militia_press", 0)          # after the walk, so the stage starts today
    _deal("the_levy_table", "L1_watch_them_choose")(state)


def _menu_when(state: Any) -> None:
    """A menu card with beat-level `when:`s, the other branch: H1_the_question dealt through
    `doors.stay_anyway_door` (the larder walked, The Hearth Holds NOT eligible), so its `stay` beat
    is hidden and `stay_anyway` is offered -- not the same save as `_door`."""
    doors.stay_anyway_door(state)
    _deal("the_morning_firing", "H1_the_question")(state)


def _locked(state: Any) -> None:
    doors.effect(state, type="ending_lock", ending="the_hearth_holds")


FLAGSHIP: dict[str, Callable[[Any], None]] = {
    "flagship_door_dealt": _door,
    "flagship_mid_levy": _mid_levy,
    "flagship_menu_when": _menu_when,
    "flagship_locked": _locked,
}
NAMES = (*FLAGSHIP, *OTHERS)


def _state(slug: str) -> Any:
    from engine.game.procgen import new_game_state

    return new_game_state(player_name="Ash", seed=7)


def load_fixture(slug: str, name: str) -> Any:
    from engine.game.state import GameState
    from engine.persistence.migrations import migrate

    raw = json.loads((SAVES / f"{name}.json").read_text(encoding="utf-8"))
    return GameState.from_dict(migrate(raw, slug=slug))


def _slug(name: str) -> str:
    return "clockwork-dark" if name in FLAGSHIP else name


@pytest.fixture
def story(request):
    from tests.flagship_overhaul_recorder import active

    with active(_slug(request.param)):
        yield request.param


def test_the_v025_saves_exist_or_are_made_now() -> None:
    from tests.flagship_overhaul_recorder import active

    if RECORD:
        SAVES.mkdir(parents=True, exist_ok=True)
        for name in NAMES:
            with active(_slug(name)):
                state = _state(_slug(name))
                FLAGSHIP.get(name, lambda s: None)(state)
                save = state.to_save_dict()
                save["session_id"] = name        # minted per run, so pinned: a recording must reproduce
                (SAVES / f"{name}.json").write_text(
                    json.dumps(save, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    assert sorted(p.stem for p in SAVES.glob("*.json")) == sorted(NAMES)


@pytest.mark.parametrize("story", NAMES, indirect=True)
def test_a_v025_save_loads_plays_a_stub_turn_and_round_trips(story: str, tmp_path: Path) -> None:
    from engine.persistence.saves import SaveStore
    from engine.scenes.default_state import SessionStore, run_turn

    state = load_fixture(_slug(story), story)
    session = SessionStore().create(seed=7, llm_fn=lambda m, **k: json.dumps(
        {"narration": "The moment holds, and the world goes on around you for a while longer. " * 3,
         "choices": [{"id": "a", "text": "Go on"}]}))
    session.engine.state = state
    run_turn(session, "The player chooses: Go on")
    store = SaveStore(root=tmp_path)
    save_id = store.save(session.engine.state, memory=session.ledger.to_dict())
    again, _memory = store.load(save_id)
    assert again.to_save_dict() == session.engine.state.to_save_dict()
