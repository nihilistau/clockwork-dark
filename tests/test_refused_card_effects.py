"""v0.27.0 T14 (review finding 1): which card effects the narration input calls REFUSED.

`prompts._refused_card_effects` (T3 fix round 1) adds a REFUSED line for a beat effect that did not
take place. A value written at its bound is NOT one: `effects._e_value` reports a clamp with
`ok: False` ("already at bound"), but the beat's fiction happened -- the engine only held the
number at its end. So a clamp adds no line, a hidden clock's label is never named, and a story whose
cards only move values (Dev Story's `campus_day`) reads as it did at v0.26.0, when no REFUSED line
existed at all.
"""

from __future__ import annotations

from typing import Any

import pytest


def _value(state: Any, name: str, **how: float) -> dict[str, Any]:
    from engine.game.effects import apply_effect

    return apply_effect(state, {"type": "value", "name": name, **how})


def _card_receipt(*effects: dict[str, Any]) -> dict[str, Any]:
    return {"ok": True, "chosen": "x", "beats": [{"id": "b", "effects": list(effects)}]}


def _v026_text(receipt: dict[str, Any], monkeypatch: pytest.MonkeyPatch) -> str:
    """`summarise_receipt` as v0.26.0 wrote it: no REFUSED lines existed."""
    from engine.agents import prompts

    with monkeypatch.context() as m:
        m.setattr(prompts, "_refused_card_effects", lambda result: [])
        return prompts.summarise_receipt(receipt)


@pytest.fixture
def garden():
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        from engine.game.procgen import new_game_state

        yield new_game_state(player_name="Ash", seed=7)


def test_a_value_at_its_bound_is_not_refused(garden) -> None:
    from engine.agents.prompts import summarise_receipt

    _value(garden, "autonomy", set=0)
    clamped = _value(garden, "autonomy", delta=-5)
    assert clamped["ok"] is False and clamped["after"] == 0          # the clamp's receipt, as built
    line = summarise_receipt({"skill": "resolve_scene_card", "result": _card_receipt(clamped)})
    assert "REFUSED" not in line, line


def test_a_full_hidden_clock_is_neither_refused_nor_named(garden) -> None:
    from engine.agents.prompts import summarise_receipt

    _value(garden, "briar_hunger", set=5)
    clamped = _value(garden, "briar_hunger", delta=1)
    assert clamped["ok"] is False and clamped["visibility"] == "hidden"
    line = summarise_receipt({"skill": "resolve_scene_card", "result": _card_receipt(clamped)})
    assert "REFUSED" not in line and "What the roots want" not in line, line


def test_a_real_refusal_beside_a_clamp_still_reaches_the_prose(garden) -> None:
    """The discriminator drops the clamp only: a refused bargain keeps its line (rule 1)."""
    from engine.agents.prompts import summarise_receipt
    from engine.game.effects import apply_effect

    _value(garden, "autonomy", set=0)
    clamped = _value(garden, "autonomy", delta=-5)
    refused = apply_effect(garden, {"type": "thread", "op": "seal", "template": "no_such_bargain"})
    line = summarise_receipt({"skill": "resolve_scene_card", "result": _card_receipt(clamped, refused)})
    assert line.count("REFUSED") == 1
    assert "REFUSED: the thread seal did NOT happen: no bargain named no_such_bargain." in line


def test_dev_storys_campus_day_at_zero_reads_as_it_did_at_v0_26_0(monkeypatch) -> None:
    """`eat_and_go` lowers popularity by 2; at 0 the clamp must add nothing to the narration input."""
    from tests.flagship_overhaul_recorder import active

    with active("dev-story"):
        from engine.agents.prompts import receipts_block, summarise_receipt
        from engine.content import director
        from engine.game.procgen import new_game_state

        state = new_game_state(player_name="Ash", seed=7)
        _value(state, "popularity", set=0)
        director.begin(state, "campus_day")
        assert director.active(state)
        state.scene["cursor"] = list(state.scene["card_ids"]).index("CD_02_lunch_queue")
        result = director.resolve(state, chosen="eat_and_go")
        assert result["ok"], result
        pop = [e for b in result["beats"] for e in b["effects"] if e.get("name") == "popularity"]
        assert pop and pop[0]["ok"] is False                     # the clamp really happened
        receipt = {"skill": "resolve_scene_card", "args": {"chosen": "eat_and_go"},
                   "result": result, "success": True}
        assert summarise_receipt(receipt) == _v026_text(receipt, monkeypatch)
        assert "REFUSED" not in receipts_block([receipt])
