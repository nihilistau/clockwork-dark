"""E1 -- a gated road (v0.28.0 spec §6.1, §12.3): one reader, five callers, one answer."""

from __future__ import annotations

import pytest

from engine.game.state import GameState

GATE = {
    "requires": {"all": [{"id": "papers", "flag": "papers_ok"}, {"id": "calm", "not_flag": "hunted"}]},
    "refusals": {"papers": "The checkpoint passes paper or nobody.", "calm": "The mast reads faces."},
}


def _doc(gate: dict, *, mirror: bool = False) -> dict:
    wire = {"name": "Wire", "ring": 1, "connections": {} if mirror else {"yard": {"hours": 1}}}
    return {"locations": {
        "yard": {"name": "Yard", "ring": 0, "connections": {"wire": {"hours": 1, **gate},
                                                            "shed": {"hours": 1}}},
        "shed": {"name": "Shed", "ring": 0, "connections": {"yard": {"hours": 1}}},
        "wire": wire,
    }}


@pytest.fixture()
def graph(tmp_path):
    import yaml

    from engine.game import locations

    def load(gate: dict = GATE, *, mirror: bool = False) -> dict:
        path = tmp_path / "locations.yaml"
        path.write_text(yaml.safe_dump(_doc(gate, mirror=mirror)), encoding="utf-8")
        loaded = locations.load_locations(path)
        locations.LOCATIONS.clear()
        locations.LOCATIONS.update(loaded)
        return loaded

    saved = dict(locations.LOCATIONS)
    try:
        yield load
    finally:
        locations.LOCATIONS.clear()
        locations.LOCATIONS.update(saved)


def _state(**flags: bool) -> GameState:
    state = GameState(session_id="gate")
    state.location_id = "yard"
    state.flags.update(flags)
    return state


def test_an_ungated_road_has_no_refusal(graph) -> None:
    from engine.game.locations import road_refusal

    graph()
    assert road_refusal(_state(), "yard", "shed") == ""
    assert road_refusal(_state(), "wire", "yard") == ""


def test_the_first_failing_clause_speaks(graph) -> None:
    from engine.game.locations import road_refusal

    graph()
    assert road_refusal(_state(), "yard", "wire") == "The checkpoint passes paper or nobody."
    assert road_refusal(_state(papers_ok=True, hunted=True), "yard", "wire") == "The mast reads faces."
    assert road_refusal(_state(papers_ok=True), "yard", "wire") == ""


def test_an_unnamed_failure_says_the_edges_refusal_then_the_engines_line(graph) -> None:
    from engine.game.locations import ROAD_CLOSED, road_refusal

    graph({"requires": {"flag": "papers_ok"}, "refusal": "Not tonight."})
    assert road_refusal(_state(), "yard", "wire") == "Not tonight."
    graph({"requires": {"flag": "papers_ok"}})
    assert road_refusal(_state(), "yard", "wire") == ROAD_CLOSED == "That road is closed to you."


def test_a_sessionless_map_shows_no_closure(graph) -> None:
    from engine.game.locations import road_refusal
    from engine.scenes.default_api import _roads

    loaded = graph()
    assert road_refusal(None, "yard", "wire") == ""
    assert all("closed" not in road for road in _roads(None, "yard", loaded["yard"]))


def test_travel_move_map_and_resume_agree(graph) -> None:
    from engine.game.engine import GameEngine
    from engine.game.intents import _travel
    from engine.memory.ledger import StoryLedger
    from engine.scenes.default_api import _roads
    from engine.scenes.default_state import resume_opening

    loaded = graph()
    state = _state()
    assert "wire" not in {t for t, _ in _travel(state).options}
    moved = GameEngine(state).move_to("wire")
    assert not moved.success and moved.message == "The checkpoint passes paper or nobody."
    assert state.location_id == "yard"
    roads = {r["to"]: r for r in _roads(state, "yard", loaded["yard"])}
    assert roads["wire"]["closed"] == "The checkpoint passes paper or nobody."
    assert "closed" not in roads["shed"]
    resumed = {(c.get("intent") or {}).get("target") for c in resume_opening(state, StoryLedger())["choices"]}
    assert "wire" not in resumed and "shed" in resumed
    state.flags["papers_ok"] = True
    assert "wire" in {t for t, _ in _travel(state).options}
    assert "closed" not in {r["to"]: r for r in _roads(state, "yard", loaded["yard"])}["wire"]
    assert GameEngine(state).move_to("wire").success and state.location_id == "wire"


def test_a_mirrored_return_carries_no_requires(graph) -> None:
    loaded = graph(mirror=True)
    back = loaded["wire"]["connections"]["yard"]
    assert back.get("mirrored") is True and "requires" not in back and "refusals" not in back


def test_a_discovered_hidden_path_is_a_way_round(graph, monkeypatch) -> None:
    """The enum, the map, the resume roads and the move all take the way round (review M1)."""
    from engine.game import foraging
    from engine.game.engine import GameEngine
    from engine.game.intents import _travel
    from engine.memory.ledger import StoryLedger
    from engine.scenes.default_api import _roads
    from engine.scenes.default_state import resume_opening

    loaded = graph()
    monkeypatch.setattr(foraging, "shortcut_targets", lambda state, here: ["wire"] if here == "yard" else [])
    monkeypatch.setattr(foraging, "shortcut_hours",
                        lambda state, a, b: 1 if {a, b} == {"yard", "wire"} else None)
    state = _state()
    assert "wire" in {t for t, _ in _travel(state).options}
    assert "closed" not in {r["to"]: r for r in _roads(state, "yard", loaded["yard"])}["wire"]
    resumed = {(c.get("intent") or {}).get("target") for c in resume_opening(state, StoryLedger())["choices"]}
    assert "wire" in resumed
    assert GameEngine(state).move_to("wire").success and state.location_id == "wire"


@pytest.fixture()
def bound(graph):
    """The fixture graph behind an engine the dispatcher can run (review I1)."""
    from engine.game.engine import GameEngine, active_engine

    graph()
    with active_engine(GameEngine(_state())) as engine:
        yield engine


def _refused(engine, target: str) -> str:
    from engine.agents.tool_dispatcher import execute_intent

    receipts = execute_intent({"action": "travel", "target": target}, engine)
    assert len(receipts) == 1 and receipts[0]["success"] is False, receipts
    result = receipts[0]["result"]
    return str(result.get("error") or result.get("message") or "")


def test_a_stale_choice_to_a_closed_road_is_refused_in_the_gates_words(bound) -> None:
    """A choice offered while the road was open, then pressed once it closed (review I1)."""
    assert _refused(bound, "wire") == "The checkpoint passes paper or nobody."
    assert bound.state.location_id == "yard"
    bound.state.flags["papers_ok"] = True
    bound.state.flags["hunted"] = True
    assert _refused(bound, "wire") == "The mast reads faces."


def test_a_resume_or_floor_chip_to_a_closed_road_is_refused_in_the_gates_words(bound) -> None:
    """The resume roads of an earlier frame carry the same travel intent; the road closed since."""
    from engine.memory.ledger import StoryLedger
    from engine.scenes.default_state import resume_opening

    bound.state.flags["papers_ok"] = True
    chip = next(c["intent"] for c in resume_opening(bound.state, StoryLedger())["choices"]
                if (c.get("intent") or {}).get("target") == "wire")
    bound.state.flags["papers_ok"] = False
    from engine.agents.tool_dispatcher import execute_intent

    result = execute_intent(dict(chip), bound)[0]["result"]
    assert str(result.get("error") or result.get("message")) == "The checkpoint passes paper or nobody."


def test_every_road_closed_still_says_the_gates_words(bound) -> None:
    """With no open road the travel verb is gone; the gate still speaks, not "not something you can do"."""
    from engine.game import locations

    locations.LOCATIONS["yard"]["connections"]["shed"]["requires"] = {"flag": "never"}
    assert _refused(bound, "wire") == "The checkpoint passes paper or nobody."
    assert _refused(bound, "shed") == locations.ROAD_CLOSED


def test_a_card_owned_turn_says_so_before_any_gate(bound, monkeypatch) -> None:
    """A stale road chip pressed while a dealt card owns the turn (v0.28.0 T14 review m1).

    The card is the real reason the road is not on offer, so the prose is told that, not the
    gate's sentence (which would still refuse the road once the card was answered, for a reason
    the player was never given). The same holds for an open encounter, set-piece or job: each is
    ``intents.scene_owns_turn``.
    """
    from engine.game import intents

    monkeypatch.setattr(intents, "_card_open", lambda state: True)
    monkeypatch.setattr(intents, "_card", lambda state: None)
    assert intents.scene_owns_turn(bound.state)
    assert _refused(bound, "wire") == "travel is not something you can do here right now."
    assert bound.state.location_id == "yard"


def test_a_road_that_does_not_exist_keeps_the_generic_line(bound) -> None:
    text = _refused(bound, "nowhere")
    assert "not a legal travel target" in text and "Legal now" in text


def test_typed_text_declares_no_travel(bound) -> None:
    """Typed text in a graph story carries no intent, so it can never reach a closed road (review I1)."""
    from types import SimpleNamespace

    from engine.scenes.default_state import resolve_player_intent

    session = SimpleNamespace(last_turn={"choices": []})
    assert resolve_player_intent(session, "", "I go to the wire") == {}


@pytest.mark.parametrize("gate, words", [
    ({"requires": {"days_in_stage": 2}}, "days_in_stage"),
    ({"requires": {"all": [{"id": "papers", "flag": "papers_ok"}]}, "refusals": {"cool": "x"}}, "cool"),
    ({"refusals": {"papers": "x"}}, "no `requires`"),
    ({"refusal": "x"}, "no `requires`"),
])
def test_the_validator_reads_every_gate(tmp_path, gate: dict, words: str) -> None:
    import yaml

    from engine.games import validation
    from tests.test_story_content_integrity import _story

    path = tmp_path / "locations.yaml"
    path.write_text(yaml.safe_dump(_doc(gate)), encoding="utf-8")
    issues = validation.errors_only(validation.validate_story(_story(tmp_path, {"locations": str(path)})))
    assert any(words in str(issue) and "wire" in str(issue) for issue in issues), [str(i) for i in issues]


def test_a_well_formed_gate_validates_clean(tmp_path) -> None:
    """The negative control (review M5): `id`'d clauses with matching `refusals` raise nothing on the edge."""
    import yaml

    from engine.games import validation
    from tests.test_story_content_integrity import _story

    for gate in (GATE, {**GATE, "refusal": "Not tonight."}, {"requires": {"flag": "papers_ok"}}):
        path = tmp_path / "locations.yaml"
        path.write_text(yaml.safe_dump(_doc(gate)), encoding="utf-8")
        issues = validation.validate_story(_story(tmp_path, {"locations": str(path)}))
        assert not [str(i) for i in issues if "yard>wire" in str(i)], [str(i) for i in issues]
