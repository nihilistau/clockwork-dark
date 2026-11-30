"""E1 (spec §6.1): a deck that ends with a night, the morning after it, and deck priority."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest
import yaml


def _write_story_decks(tmp_path: Path, decks: dict[str, dict]) -> Path:
    folder = tmp_path / "scenes"
    folder.mkdir(exist_ok=True)
    for old in folder.glob("*.yaml"):
        old.unlink()
    for deck_id, body in decks.items():
        (folder / f"{deck_id}.yaml").write_text(yaml.safe_dump({"id": deck_id, **body}), encoding="utf-8")
    return folder


def _card(card_id: str) -> dict[str, Any]:
    return {"id": card_id, "required": True, "tags": ["sequence"], "title": card_id,
            "beats": [{"id": "go", "text": "Go on."}]}


@pytest.fixture
def decks(tmp_path):
    """A scratch deck folder under the Garden (whose clocks and threads exist), `paths.decks` repointed.

    ``ConfigManager`` has no item access, so the repoint is the supported one: the activated story's
    own config overlay with ``paths.decks`` replaced (``set_overlay``, as tests/test_card_beat_death.py
    points scratch decks), put back before the story is deactivated."""
    from engine.config import overlay, set_overlay
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        story_overlay = copy.deepcopy(overlay())

        def build(spec: dict[str, dict]) -> Any:
            folder = _write_story_decks(tmp_path, spec)
            layer = copy.deepcopy(story_overlay)
            layer.setdefault("paths", {})["decks"] = str(folder)
            set_overlay(layer)
            return folder

        try:
            yield build
        finally:
            set_overlay(story_overlay)


def _state() -> Any:
    from engine.game.procgen import new_game_state

    return new_game_state(player_name="Ash", seed=3)


def test_a_finished_on_finish_hand_advances_to_the_next_hour(decks) -> None:
    from engine.content import director

    decks({"a_day": {"draw": 0, "when": {"min_day": 0}, "on_finish": {"advance_to_hour": 8},
                     "cards": [_card("C1")]}})
    state = _state()
    assert state.world_day == 1 and int(state.world_hour) == 8
    director.ensure_scene(state)
    receipt = director.resolve(state)
    assert receipt["scene_complete"] is True
    assert receipt["night"] == {"from_day": 1, "to_day": 2, "hours": 24.0}
    assert state.world_day == 2 and int(state.world_hour) == 8


def test_no_night_without_the_key(decks) -> None:
    from engine.content import director

    decks({"a_day": {"draw": 0, "when": {"min_day": 0}, "cards": [_card("C1")]}})
    state = _state()
    director.ensure_scene(state)
    receipt = director.resolve(state)
    assert "night" not in receipt and state.world_day == 1


def test_the_turn_that_carries_a_night_deals_nothing(decks) -> None:
    from engine.content import director

    decks({"a_day": {"draw": 0, "when": {"min_day": 0}, "on_finish": {"advance_to_hour": 8},
                     "cards": [_card("C1")]},
           "b_day": {"draw": 0, "when": {"flag": "deck_played_a_day"}, "cards": [_card("C2")]}})
    state = _state()
    director.ensure_scene(state)
    director.resolve(state)
    assert director.ensure_scene(state, deal=False) == []
    assert not director.active(state)
    dealt = director.ensure_scene(state)
    assert dealt and dealt[0]["args"]["deck_id"] == "b_day"


def test_run_turn_reads_the_night_from_its_own_receipts() -> None:
    from engine.scenes.default_state import _night_fell

    assert _night_fell([{"skill": "resolve_scene_card", "result": {"ok": True, "night": {"hours": 24.0}}}])
    assert not _night_fell([{"skill": "resolve_scene_card", "result": {"ok": True}}])
    assert not _night_fell([{"skill": "move_to", "result": "not a dict"}])
    # Only a CARD receipt counts (plan review Minor 2): another skill's `night` key is not a night.
    assert not _night_fell([{"skill": "strike_bargain", "result": {"ok": True, "night": {"hours": 24.0}}}])


def test_priority_orders_the_scheduled_loop_and_zero_is_todays_order(decks) -> None:
    from engine.content import deck as deck_module
    from engine.content import director

    decks({"a_chapter": {"draw": 0, "when": {"min_day": 0}, "cards": [_card("C1")]},
           "z_visit": {"draw": 0, "priority": 1, "when": {"min_day": 0}, "cards": [_card("C2")]}})
    assert director.due(_state())[0] == "z_visit"
    decks_zero = sorted(deck_module.deck_ids())
    assert decks_zero == ["a_chapter", "z_visit"]


def test_a_death_or_an_ending_takes_no_night(decks, monkeypatch) -> None:
    from engine.content import director
    from engine.game import endings

    decks({"a_day": {"draw": 0, "when": {"min_day": 0}, "on_finish": {"advance_to_hour": 8},
                     "cards": [_card("C1")]}})
    state = _state()
    director.ensure_scene(state)
    calls = {"n": 0}
    real = endings.module_ran
    monkeypatch.setattr(endings, "module_ran", lambda s: calls.__setitem__("n", calls["n"] + 1) or
                        ("E1a" if calls["n"] > 1 else real(s)))
    receipt = director.resolve(state)
    assert "night" not in receipt and state.world_day == 1


def test_a_played_flag_is_engine_written_for_the_validator() -> None:
    """A chapter gated on the one before it (`when: {flag: deck_played_<id>}`) reads a flag only
    the director writes: the validator must count it as written, not as a gate that never opens."""
    from engine.content import director
    from engine.games import validation

    assert validation.engine_owned_flag(f"{director.PLAYED_FLAG_PREFIX}day_00_prologue")


def test_the_validator_refuses_a_bad_hour_and_a_bad_priority(decks) -> None:
    from engine.games import validation

    folder = decks({"bad": {"draw": 0, "when": {"min_day": 0}, "on_finish": {"advance_to_hour": 24},
                            "priority": "high", "cards": [_card("C1")]}})
    issues = validation.check_deck_calendar_keys_in(folder)
    assert {i.code for i in issues} >= {"deck_on_finish_hour", "deck_priority_type"}
