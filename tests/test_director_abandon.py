"""A respawn closes an open hand; an unanswered one is dealt again by its own rule (spec §16.5)."""

from __future__ import annotations

from engine.games import registry
from tests import clockwork_doors as doors

L1 = "L1_watch_them_choose"


def _flagship_with_the_levy_dealt(*, forced_card: str = ""):
    """L1 dealt. Every card of the levy table gates on a quest, so `militia_press` is set active at
    stage 0 first: on a bare `new_game_state` `begin` deals nothing (plan review I3)."""
    from engine.content import director
    from engine.game.procgen import new_game_state

    registry.activate("clockwork-dark")
    state = new_game_state(seed=7)
    doors.stand(state, "edgewood_square", 19)              # Sera at the notice board
    doors.at_stage(state, "militia_press", 0)
    director.end(state)
    kwargs = {"forced_card": forced_card, "source": "forced"} if forced_card else {}
    assert director.begin(state, "the_levy_table", **kwargs).get("ok")
    assert director.active(state)
    assert state.scene["card_ids"][0] == (forced_card or L1), state.scene["card_ids"]
    return state


def test_a_respawn_ends_an_unanswered_hand_and_unspends_it() -> None:
    from engine.content import director
    from engine.game import encounter

    state = _flagship_with_the_levy_dealt()
    state.stats.hp = 0
    encounter.check_death(state)
    assert not director.active(state)
    assert not state.flags.get("deck_played_the_levy_table")


def test_the_unspent_deck_deals_l1_again_when_its_when_holds() -> None:
    """Spec §16.5: with the deck's `when:` true again, `ensure_scene` deals L1 again (plan review M6)."""
    from engine.content import director
    from engine.game import encounter

    state = _flagship_with_the_levy_dealt()
    state.stats.hp = 0
    encounter.check_death(state)
    assert not director.active(state) and not state.scene   # the hand is closed, so the deal below is new
    doors.stand(state, "edgewood_square", 19)              # back where, and when, Sera is
    doors.at_stage(state, "militia_press", 0)              # the stage as it was, if the hours moved it
    director.ensure_scene(state)
    assert director.active(state) and state.scene["card_ids"][0] == L1, state.scene


def test_abandon_on_an_answered_hand_ends_it_spent() -> None:
    from engine.content import director

    state = _flagship_with_the_levy_dealt()
    state.scene = {**state.scene, "cursor": 1, "card_ids": list(state.scene["card_ids"]) + ["x"]}
    assert director.abandon(state) == "ended"
    assert not director.active(state) and state.flags.get("deck_played_the_levy_table")


def test_abandon_clears_only_the_flags_this_deal_wrote() -> None:
    """Card A was forced and ANSWERED earlier; card B is forced now and abandoned unanswered: only
    `scene_played_B` (and `scene_played_<deck>`, if set) is cleared, so A is never re-forced (plan
    review I5)."""
    from engine.content import director
    from engine.game import effects

    state = _flagship_with_the_levy_dealt(forced_card=L1)
    effects.apply_effect(state, {"type": "flag", "flag": "scene_played_L5_ask_her_straight", "value": True})
    assert state.flags.get(f"scene_played_{L1}")
    assert director.abandon(state) == "unspent"
    assert not state.flags.get(f"scene_played_{L1}")
    assert not state.flags.get("deck_played_the_levy_table")
    assert state.flags.get("scene_played_L5_ask_her_straight")


def test_a_cards_own_death_keeps_its_hand_through_the_respawn(monkeypatch) -> None:
    """Plan decision 8 (plan review I8): `director.resolve` passes `keep_hand=True`, so `abandon`
    does not run on a card's own death and the hand is closed by `resolve` afterwards, as today."""
    from engine.content import director
    from engine.game import encounter

    state = _flagship_with_the_levy_dealt()
    state.scene = {**state.scene, "cursor": 1, "card_ids": list(state.scene["card_ids"]) + ["x"]}
    state.stats.hp = 0
    calls: list[str] = []
    monkeypatch.setattr(director, "abandon", lambda s: calls.append("abandon") or "", raising=False)
    encounter.check_death(state, keep_hand=True)
    assert calls == [] and director.active(state)


def test_abandon_with_no_hand_does_nothing() -> None:
    from engine.content import director
    from engine.game.procgen import new_game_state

    registry.activate("hue-and-cry")
    state = new_game_state(seed=11)
    director.end(state)
    before = state.to_save_dict()
    assert director.abandon(state) == ""
    assert state.to_save_dict() == before


def test_a_death_with_no_hand_writes_what_it_wrote_before(monkeypatch) -> None:
    """Spec §16.5: the death path with no hand open writes the same state as before, asserted on a
    HUE & CRY respawn's `to_save_dict`, against the same death with `abandon` taken out (plan review
    M6)."""
    from engine.content import director
    from engine.game import encounter
    from engine.game.procgen import new_game_state

    def died(*, without_abandon: bool) -> dict:
        registry.activate("hue-and-cry")
        state = new_game_state(seed=11)
        state.session_id = "fixed"                          # a random id would differ between the runs
        director.end(state)
        state.stats.hp = 0
        with monkeypatch.context() as patch:
            if without_abandon:
                patch.setattr(director, "abandon", lambda s: "", raising=False)
            encounter.check_death(state)
        return state.to_save_dict()

    assert died(without_abandon=False) == died(without_abandon=True)
