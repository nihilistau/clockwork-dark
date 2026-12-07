"""E3 (spec §6.3): the authored `thread` effect, against the Garden's threads.yaml.

Plus the §5.3 card rows (each beat that now keeps a bargain, its thread receipt and the
spec §10.4 values for that path) and the three discharge cards (`D1_00`, `D3_00`, `D4_00`).
"""

from __future__ import annotations

from typing import Any

import pytest


@pytest.fixture
def garden():
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        from engine.game.procgen import new_game_state

        yield new_game_state(player_name="Ash", seed=7)


def _do(state: Any, **effect: Any) -> dict[str, Any]:
    from engine.game.effects import apply_effect

    return apply_effect(state, {"type": "thread", **effect})


def _flag(state: Any, flag: str) -> None:
    from engine.game.effects import apply_effect

    apply_effect(state, {"type": "flag", "flag": flag, "value": True})


def _set(state: Any, name: str, value: float) -> None:
    from engine.game.effects import apply_effect

    apply_effect(state, {"type": "value", "name": name, "set": value, "why": "test"})


def test_seal_strikes_a_template_once(garden) -> None:
    first = _do(garden, op="seal", template="hospitality_dawn")
    assert first["ok"] and first["thread"]["template"] == "hospitality_dawn"
    again = _do(garden, op="seal", template="hospitality_dawn")
    assert not again["ok"] and "already" in again["text"]


def test_seal_a_variant_honours_its_requires(garden) -> None:
    refused = _do(garden, op="seal", template="obligation_gift", variant="service_named")
    assert not refused["ok"]
    _set(garden, "knowledge", 30)
    sealed = _do(garden, op="seal", template="obligation_gift", variant="service_named")
    assert sealed["ok"] and sealed["thread"]["negotiated"] == ["service_named"]


def test_a_refusal_well_made_is_ok_and_seals_nothing(garden) -> None:
    out = _do(garden, op="seal", template="obligation_gift", variant="refuse")
    assert out["ok"] is True and out["outcome"] == "none"
    assert garden.threads == []


def test_an_undeclared_template_is_refused_with_a_receipt(garden) -> None:
    out = _do(garden, op="seal", template="no_such_bargain")
    assert out == {"ok": False, "type": "thread", "op": "seal", "template": "no_such_bargain",
                   "text": "no bargain named no_such_bargain"}
    assert _do(garden, op="weave", template="hospitality_dawn")["ok"] is False


def test_gift_grants_the_item_and_seals_the_auto_thread(garden) -> None:
    out = _do(garden, op="gift", item_id="collar_soft_thorns", name="Collar of Soft Thorns", **{"from": "sophia"})
    assert out["ok"] and out["thread"]["template"] == "obligation_gift"
    entry = next(e for e in garden.inventory if e.id == "collar_soft_thorns")
    assert entry.name == "Collar of Soft Thorns"          # the display name, never the id (plan review Minor 8)
    assert out["thread"]["bound_items"] == ["collar_soft_thorns"]
    again = _do(garden, op="gift", item_id="thorn_ring", name="Thorn Ring", **{"from": "sophia"})
    assert not again["ok"] and "already" in again["text"]
    assert not any(e.id == "thorn_ring" for e in garden.inventory)


@pytest.mark.parametrize("effect,first", [
    ({"op": "seal", "template": "hospitality_dawn"}, None),
    ({"op": "seal", "template": "obligation_gift", "variant": "costly_gift"}, None),
    ({"op": "gift", "item_id": "collar_soft_thorns", "name": "Collar of Soft Thorns", "from": "sophia"}, None),
    ({"op": "discharge", "template": "three_nights_or_truths"}, "three_nights_or_truths"),
    ({"op": "cut", "template": "three_nights_or_truths", "using": "law"}, "three_nights_or_truths"),
])
def test_by_is_honoured_on_every_op(garden, monkeypatch, effect, first) -> None:
    """The writer id reaches the hooks' effects (spec §6.3, §12.3; plan review Minor 8/15)."""
    from engine.game import effects as effects_module
    from engine.game.effects import apply_effect

    if first:
        assert _do(garden, op="seal", template=first)["ok"]
        _set(garden, "knowledge", 40)      # `law` cuts from knowledge 35
        _flag(garden, "deck_played_day_03_heat")      # the bargain's own moment (discharge_requires)
    seen: list[str] = []
    real = effects_module.apply_effects
    monkeypatch.setattr(effects_module, "apply_effects",
                        lambda state, effs, **kw: seen.append(kw.get("by")) or real(state, effs, **kw))
    apply_effect(garden, {"type": "thread", **effect}, by="gm")
    assert seen and set(seen) == {"gm"}, seen


def test_the_service_flag_lets_d4_00_discharge_the_variant_and_only_it(garden) -> None:
    """C2: the variant keeps template `obligation_gift`; its seal writes the flag D4_00 reads."""
    from engine.game.quests import evaluate_condition

    gate = {"all": [{"flag": "service_named_owed"},
                    {"thread": {"template": "obligation_gift", "status": "active"}}]}
    _set(garden, "knowledge", 30)
    sealed = _do(garden, op="seal", template="obligation_gift", variant="service_named")
    assert sealed["thread"]["template"] == "obligation_gift" and garden.flags.get("service_named_owed")
    assert evaluate_condition(garden, gate)
    refused = _do(garden, op="discharge", template="obligation_gift")      # D4_00's day is not dealt yet
    assert not refused["ok"]
    _flag(garden, "deck_played_day_04_ashen")
    assert _do(garden, op="discharge", template="obligation_gift")["ok"]
    assert not evaluate_condition(garden, gate)


def test_a_service_transformed_into_costly_gift_is_not_the_service(garden) -> None:
    from engine.game import threads

    _set(garden, "knowledge", 30)
    _set(garden, "autonomy", 60)
    sealed = _do(garden, op="seal", template="obligation_gift", variant="service_named")
    assert threads.transform(garden, sealed["thread"]["id"], "costly_gift")["ok"]
    assert not garden.flags.get("service_named_owed")


def test_a_refused_service_seal_writes_no_flag(garden) -> None:
    refused = _do(garden, op="seal", template="obligation_gift", variant="service_named")  # knowledge < 25
    assert not refused["ok"] and not garden.flags.get("service_named_owed")
    assert refused["text"] == "those terms are not open to you now"


def test_the_validator_refuses_a_thread_effect_inside_a_thread_hook(tmp_path) -> None:
    """Plan review Minor 7: a break must not seal another bargain from inside `expire_due`."""
    from pathlib import Path

    import yaml

    from engine.games import registry, validation

    manifest = registry.get("wicked-garden")
    repo = Path(__file__).resolve().parents[1]
    source = Path(manifest.paths["threads"])
    source = source if source.is_absolute() else repo / source
    doc = yaml.safe_load(source.read_text(encoding="utf-8"))

    def issues_with(mutate) -> list[Any]:
        body = yaml.safe_load(yaml.safe_dump(doc))
        mutate(body)
        scratch = tmp_path / "threads.yaml"
        scratch.write_text(yaml.safe_dump(body), encoding="utf-8")
        paths = dict(manifest.paths)
        paths["threads"] = str(scratch)
        patched = type(manifest)(**{**manifest.__dict__, "paths": paths})
        return [i for i in validation.validate_story(patched) if i.code == "thread_effect_in_thread_hook"]

    assert issues_with(lambda body: None) == []
    seal = {"type": "thread", "op": "seal", "template": "obligation_gift"}

    def on_break(body) -> None:
        body["templates"]["hospitality_dawn"]["on_break"].append(dict(seal))

    def in_a_variant(body) -> None:
        body["templates"]["obligation_gift"]["renegotiations"]["costly_gift"]["on_seal"].append(dict(seal))

    hits = issues_with(on_break)
    assert [(i.ref_id, i.severity) for i in hits] == [("hospitality_dawn", "error")], hits
    hits = issues_with(in_a_variant)
    assert [i.ref_id for i in hits] == ["obligation_gift/costly_gift"], hits


def test_discharge_and_cut_take_the_live_thread_of_the_template(garden) -> None:
    _do(garden, op="seal", template="hospitality_dawn")
    _flag(garden, "deck_played_day_01_guest")
    assert _do(garden, op="discharge", template="hospitality_dawn")["ok"]
    assert not _do(garden, op="discharge", template="hospitality_dawn")["ok"]
    _do(garden, op="seal", template="three_nights_or_truths")
    assert not _do(garden, op="cut", template="three_nights_or_truths", using="law")["ok"]   # knowledge < 35
    _set(garden, "knowledge", 40)
    assert _do(garden, op="cut", template="three_nights_or_truths", using="law")["ok"]


def test_a_model_composed_spec_has_the_effect_dropped() -> None:
    from engine.challenges import spec

    raw = {"text": "x", "effects": [{"type": "thread", "op": "seal", "template": "hospitality_dawn"}]}
    adjustments: list[str] = []
    out = spec.clamp_outcome(raw, adjustments, authored=False)
    assert out["effects"] == [] and adjustments
    assert spec.clamp_outcome(raw, [], authored=True)["effects"]


def test_no_story_without_threads_keeps_a_bargain(story_declaring_nothing: str) -> None:
    """A story that declares no `paths.threads` refuses every thread effect in words. The absence is built
    (conftest's `story_declaring_nothing`), not borrowed: THE LONG CON was this test's story until v0.29.0 T3
    declared its book (`threads.is_declared` is `bool(load_rules())`)."""
    from engine.game.state import GameState

    out = _do(GameState(), op="seal", template="anything")
    assert out["ok"] is False and "keeps no bargains" in out["text"]


def test_every_garden_beat_stays_inside_four_effects() -> None:
    """`check_truncated_content` reports a cut (text or a fifth effect) by its message."""
    from engine.games import registry, validation

    issues = validation.validate_story(registry.get("wicked-garden"))
    cut = [i for i in issues if "cut to" in i.message or "kept first" in i.message]
    assert not cut, cut


# ---------------------------------------------------------------------------
# §5.3: the beats that keep a bargain (spec §10.4's values per path)
# ---------------------------------------------------------------------------


def _deal(state: Any, deck_id: str, predecessor: str = "") -> None:
    from engine.content import director
    from engine.game.effects import apply_effect

    if predecessor:
        apply_effect(state, {"type": "flag", "flag": f"deck_played_{predecessor}"})
    director.begin(state, deck_id)
    assert director.active(state), deck_id


def _play(state: Any, deck_id: str, card_id: str, beat: str, predecessor: str = "") -> dict[str, Any]:
    """Deal ``deck_id``, put the hand at ``card_id`` (test-side) and resolve ``beat``."""
    from engine.content import director

    _deal(state, deck_id, predecessor)
    state.scene["cursor"] = list(state.scene["card_ids"]).index(card_id)
    receipt = director.resolve(state, chosen=beat)
    assert receipt["ok"], receipt
    return receipt


def _thread_results(receipt: dict[str, Any]) -> list[dict[str, Any]]:
    return [e for b in receipt["beats"] for e in b["effects"] if e.get("type") == "thread"]


_VALUES = ("favor", "autonomy", "knowledge", "corruption", "desire", "ashen_route", "briar_hunger")


def _values(state: Any) -> dict[str, float]:
    from engine.game.clocks import value_of

    return {name: value_of(state, name) for name in _VALUES}


def _delta(before: dict[str, float], after: dict[str, float]) -> dict[str, float]:
    return {k: after[k] - before[k] for k in before if after[k] != before[k]}


def test_accept_the_gift_grants_the_collar_and_seals_the_auto_thread(garden) -> None:
    before = _values(garden)
    receipt = _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "accept_the_gift", "day_00_prologue")
    [result] = _thread_results(receipt)
    assert result["ok"] and result["op"] == "gift" and result["thread"]["sealed_by"] == "gift"
    assert result["thread"]["template"] == "obligation_gift"
    assert next(e for e in garden.inventory if e.id == "collar_soft_thorns").name == "Collar of Soft Thorns"
    assert _delta(before, _values(garden)) == {"favor": 14, "autonomy": -10}       # §10.4: favour 0


def test_extract_a_costly_gift_on_fail_is_the_auto_thread_with_the_ring(garden) -> None:
    _set(garden, "autonomy", 40)
    before = _values(garden)
    receipt = _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "extract_a_costly_gift",
                    "day_00_prologue")
    [result] = _thread_results(receipt)
    assert result["ok"] and result["op"] == "gift" and result["thread"]["template"] == "obligation_gift"
    assert next(e for e in garden.inventory if e.id == "thorn_ring").name == "Thorn Ring"
    assert _delta(before, _values(garden)) == {"favor": 6, "autonomy": -4}         # net +6, as it paid
    assert garden.flags.get("gift_renegotiated")


def test_extract_a_costly_gift_on_pass_seals_the_costly_variant(garden) -> None:
    before = _values(garden)
    receipt = _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "extract_a_costly_gift",
                    "day_00_prologue")
    [result] = _thread_results(receipt)
    assert result["ok"] and result["thread"]["negotiated"] == ["costly_gift"]
    assert result["thread"]["due_day"] == garden.world_day + 20
    assert any(e.id == "kiss_petal" for e in garden.inventory)
    assert _delta(before, _values(garden)) == {"favor": 12, "knowledge": 8, "desire": 8}


def test_renegotiate_seals_the_named_service(garden) -> None:
    _set(garden, "knowledge", 25)
    before = _values(garden)
    receipt = _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "renegotiate", "day_00_prologue")
    [result] = _thread_results(receipt)
    assert result["ok"] and result["thread"]["negotiated"] == ["service_named"]
    assert garden.flags.get("service_named_owed") and garden.flags.get("gift_renegotiated")
    assert _delta(before, _values(garden)) == {"knowledge": 5, "autonomy": 4}


def test_renegotiate_from_too_little_knowledge_is_refused_in_the_receipt(garden) -> None:
    before = _values(garden)
    receipt = _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "renegotiate", "day_00_prologue")
    [result] = _thread_results(receipt)
    assert result["ok"] is False and result["text"] == "those terms are not open to you now"
    assert garden.threads == [] and not garden.flags.get("service_named_owed")
    assert _delta(before, _values(garden)) == {"knowledge": 5}


def test_refuse_cleanly_aftermath_is_a_refusal_well_made(garden) -> None:
    before = _values(garden)
    receipt = _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "refuse_cleanly_aftermath",
                    "day_00_prologue")
    [result] = _thread_results(receipt)
    assert result["ok"] is True and result["outcome"] == "none"
    assert garden.threads == [] and garden.flags.get("gift_refused")
    assert _delta(before, _values(garden)) == {"autonomy": 8, "knowledge": 3}


def test_take_the_passport_seals_the_winter_service(garden) -> None:
    before = _values(garden)
    receipt = _play(garden, "day_04_ashen", "D4_05_the_honest_cold", "outcome_take_the_passport",
                    "day_03_heat")
    [result] = _thread_results(receipt)
    assert result["ok"] and result["thread"]["template"] == "ashen_service_owed"
    assert any(e.id == "ashen_passport" for e in garden.inventory)
    assert _delta(before, _values(garden)) == {"knowledge": 10, "corruption": 2, "ashen_route": 1}


def test_enter_as_guest_seals_hospitality(garden) -> None:
    before = _values(garden)
    receipt = _play(garden, "day_00_prologue", "P4_question_of_entry", "enter_as_guest")
    [result] = _thread_results(receipt)
    assert result["ok"] and result["thread"]["template"] == "hospitality_dawn"
    assert result["thread"]["due_day"] == garden.world_day + 1
    assert _delta(before, _values(garden)) == {"favor": 8, "corruption": 2, "knowledge": 3}


def test_bargain_at_the_threshold_seals_three_nights(garden) -> None:
    before = _values(garden)
    receipt = _play(garden, "day_00_prologue", "P4_question_of_entry", "bargain_at_the_threshold")
    [result] = _thread_results(receipt)
    assert result["ok"] and result["thread"]["template"] == "three_nights_or_truths"
    assert result["thread"]["due_day"] == garden.world_day + 3
    assert _delta(before, _values(garden)) == {"favor": 4, "knowledge": 7}


def test_feed_her_ambition_seals_the_witness(garden) -> None:
    before = _values(garden)
    receipt = _play(garden, "day_06_roots", "D6_06_the_three_hungers", "feed_her_ambition",
                    "day_05_labyrinth")
    [result] = _thread_results(receipt)
    assert result["ok"] and result["thread"]["template"] == "briar_witness"
    assert result["thread"]["due_day"] is None
    assert _delta(before, _values(garden)) == {"knowledge": 6, "briar_hunger": 1}


def test_the_bargain_verb_cannot_strike_a_card_template_before_its_card(garden) -> None:
    """Each card-sealed template's `requires:` reads its card's moment (spec §5.3)."""
    from engine.game import threads

    for template in ("obligation_gift", "ashen_service_owed", "hospitality_dawn",
                     "three_nights_or_truths", "briar_witness"):
        assert not threads.can_strike(garden, template), template
    _do(garden, op="seal", template="hospitality_dawn")          # a card seal ignores `requires:`
    assert threads.get(garden, "hospitality_dawn_1") is not None


# ---------------------------------------------------------------------------
# The three discharge cards
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("card,deck,predecessor,template,values", [
    ("D1_00_dawn_keeps_its_word", "day_01_guest", "day_00_prologue", "hospitality_dawn", {}),
    ("D3_00_three_nights_kept", "day_03_heat", "day_02_laws", "three_nights_or_truths",
     {"favor": 4, "autonomy": 2}),
])
def test_a_discharge_card_keeps_its_bargain(garden, card, deck, predecessor, template, values) -> None:
    from engine.content import director

    _do(garden, op="seal", template=template)
    _deal(garden, deck, predecessor)
    assert garden.scene["card_ids"][0] == card
    before = _values(garden)
    receipt = director.resolve(garden)
    [result] = _thread_results(receipt)
    assert result["ok"] and result["op"] == "discharge" and result["thread"]["status"] == "discharged"
    assert _delta(before, _values(garden)) == values


@pytest.mark.parametrize("card,deck,predecessor", [
    ("D1_00_dawn_keeps_its_word", "day_01_guest", "day_00_prologue"),
    ("D3_00_three_nights_kept", "day_03_heat", "day_02_laws"),
    ("D4_00_the_service_rendered", "day_04_ashen", "day_03_heat"),
])
def test_without_the_bargain_a_discharge_card_is_quiet(garden, card, deck, predecessor) -> None:
    from engine.content import director

    _deal(garden, deck, predecessor)
    assert garden.scene["card_ids"][0] == card
    receipt = director.resolve(garden)
    assert receipt["ok"]
    [beat] = receipt["beats"]
    assert beat["passed"] is False and beat["effects"] == []


def test_d4_00_discharges_the_service_named_on_day_one(garden) -> None:
    """Fails against Revision 1's `template: service_named` gate (plan review C2)."""
    from engine.content import director

    _set(garden, "knowledge", 25)
    _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "renegotiate", "day_00_prologue")
    [service] = [t for t in garden.threads if t["status"] == "active"]
    director.end(garden)
    _deal(garden, "day_04_ashen", "day_03_heat")
    assert garden.scene["card_ids"][0] == "D4_00_the_service_rendered"
    before = _values(garden)
    receipt = director.resolve(garden)
    [result] = _thread_results(receipt)
    assert result["ok"] and result["thread"]["id"] == service["id"]
    assert service["status"] == "discharged"
    assert _delta(before, _values(garden)) == {"favor": 8, "autonomy": 4}


def test_d4_00_leaves_a_costly_gift_alone(garden) -> None:
    from engine.content import director

    _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "extract_a_costly_gift", "day_00_prologue")
    director.end(garden)
    _deal(garden, "day_04_ashen", "day_03_heat")
    receipt = director.resolve(garden)
    assert receipt["beats"][0]["passed"] is False
    assert [t["status"] for t in garden.threads] == ["active"]


# ---------------------------------------------------------------------------
# Fix round 1 (review C1): a refused card effect reaches the narration input
# ---------------------------------------------------------------------------


def test_a_refused_card_effect_reaches_the_narration_input(garden) -> None:
    """D1_05 `renegotiate` at knowledge 0: the seal is refused, and the narrator is told so."""
    from engine.agents.prompts import receipts_block

    receipt = _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "renegotiate", "day_00_prologue")
    block = receipts_block([{"skill": "resolve_scene_card", "args": {"chosen": "renegotiate"},
                             "result": receipt, "success": True}])
    assert "- resolve scene card: chosen renegotiate." in block
    assert ("REFUSED: the thread seal did NOT happen: those terms are not open to you now."
            in block), block


def test_a_card_with_no_refused_effect_reads_as_it_always_did(garden) -> None:
    from engine.agents.prompts import receipts_block

    _set(garden, "knowledge", 25)
    receipt = _play(garden, "day_01_guest", "D1_05_gift_of_soft_thorns", "renegotiate", "day_00_prologue")
    block = receipts_block([{"skill": "resolve_scene_card", "args": {"chosen": "renegotiate"},
                             "result": receipt, "success": True}])
    assert block.endswith("- resolve scene card: chosen renegotiate.") or \
        "- resolve scene card: chosen renegotiate.\n" in block
    assert "REFUSED" not in block
