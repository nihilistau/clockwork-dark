"""Item 4's counterfactuals (spec §5.3-§5.7)."""

from __future__ import annotations

import json

import pytest

from engine.games import registry

SENTINEL = "ZZ-NARRATOR-SENTINEL"


def _narrator(choices):
    body = json.dumps({"narration": "The square holds its breath while you decide, and nothing in it moves "
                                    "until you do. Smoke stands over the bakehouse. " * 2,
                       "choices": choices})
    return lambda messages, **kw: body


def _session(choices, seed: int = 3):
    from engine.scenes.default_state import SessionStore

    registry.activate("clockwork-dark")
    return SessionStore().create(seed=seed, llm_fn=_narrator(choices))


def test_a_story_with_no_block_takes_no_capture(monkeypatch) -> None:
    from engine.game import counterfactuals
    from engine.scenes.default_state import SessionStore, run_turn

    from engine.game import fork

    registry.activate("hue-and-cry")
    calls: list[int] = []
    session = SessionStore().create(seed=3, llm_fn=_narrator([{"id": "a", "text": "Go on"}]))
    monkeypatch.setattr(fork, "capture", lambda *a, _orig=fork.capture: calls.append(1) or _orig(*a))
    session.last_turn = {"choices": [{"id": str(i), "text": t, "intent": {"action": "travel", "target": t}}
                                     for i, t in enumerate("xy")]}
    assert not counterfactuals.wanted(session, {"action": "travel", "target": "x"})
    # The turn journal (v0.26.0 T10) takes its own checkpoint capture on a store that keeps files;
    # switched off here, so the count is the counterfactual pass's alone.
    from engine.config import set_overlay

    set_overlay({"replay": {"journal": {"enabled": False}}})
    try:
        run_turn(session, "The player chooses: x", intent={"action": "travel", "target": "x"})
    finally:
        set_overlay(None)
    assert calls == []
    assert "counterfactuals" not in session.engine.state.to_save_dict()


def test_the_capture_is_before_the_intent(monkeypatch) -> None:
    from engine.game import counterfactuals, intents

    session = _session([])
    state = session.engine.state
    target = intents.find_verb(intents.legal_intents(state), "travel").targets[0]
    session.last_turn = {"choices": [
        {"id": "a", "text": f"Go {SENTINEL}", "intent": {"action": "travel", "target": target}},
        {"id": "b", "text": "Rest", "intent": {"action": "rest", "target": "sleep_rough"}}]}
    pre = counterfactuals.capture_if_needed(session, {"action": "travel", "target": target})
    assert pre is not None and pre.state["location_id"] == state.location_id


def test_run_turn_captures_after_the_tick_and_before_the_intent(monkeypatch) -> None:
    """In `run_turn` the capture sees the world before the chosen intent ran (spec §5.7, Capture)."""
    from engine.game import counterfactuals, intents
    from engine.scenes import default_state

    session = _session([])
    state = session.engine.state
    roads = intents.find_verb(intents.legal_intents(state), "travel").targets
    start = state.location_id
    session.last_turn = {"choices": [
        {"id": "a", "text": "a", "intent": {"action": "travel", "target": roads[0]}},
        {"id": "b", "text": "b", "intent": {"action": "travel", "target": roads[1]}}]}
    seen: list = []
    real = counterfactuals.capture_if_needed
    monkeypatch.setattr(counterfactuals, "capture_if_needed",
                        lambda s, i: seen.append(real(s, i)) or seen[-1])
    monkeypatch.setattr(default_state, "_background_tick", lambda st: 0.0)
    default_state.run_turn(session, "The player chooses: a", intent={"action": "travel", "target": roads[0]})
    assert seen and seen[0] is not None
    assert seen[0].state["location_id"] == start and state.location_id == roads[0]


def test_no_other_intent_offered_means_no_capture() -> None:
    from engine.game import counterfactuals, intents

    session = _session([])
    target = intents.find_verb(intents.legal_intents(session.engine.state), "travel").targets[0]
    intent = {"action": "travel", "target": target}
    session.last_turn = {"choices": [{"id": "a", "text": "Go", "intent": intent},
                                     {"id": "b", "text": "Talk"}]}
    assert not counterfactuals.wanted(session, intent)
    assert counterfactuals.capture_if_needed(session, intent) is None
    assert not counterfactuals.wanted(session, None)


def test_labels_are_the_engines_never_the_narrators(monkeypatch) -> None:
    """A sentinel in every offered label reaches neither the state, the lines nor the save (I2)."""
    from engine.game import counterfactuals, fork, intents

    session = _session([])
    state = session.engine.state
    roads = intents.find_verb(intents.legal_intents(state), "travel").targets
    assert len(roads) >= 2
    session.last_turn = {"choices": [
        {"id": "a", "text": f"{SENTINEL} one", "intent": {"action": "travel", "target": roads[0]}},
        {"id": "b", "text": f"{SENTINEL} two", "intent": {"action": "travel", "target": roads[1]}}]}
    intent = {"action": "travel", "target": roads[0]}
    pre = counterfactuals.capture_if_needed(session, intent)
    monkeypatch.setattr(counterfactuals, "classify", lambda *a, **k: "b")   # force a door candidate
    monkeypatch.setattr(fork, "score", lambda deltas: 7)                    # force a kept receipt
    receipt = counterfactuals.run_pass(session, pre, intent, [])
    assert receipt is not None and receipt["not_taken"]["label"]
    blob = json.dumps(state.to_save_dict()) + json.dumps(receipt)
    assert SENTINEL not in blob
    assert SENTINEL not in " ".join(counterfactuals.render_lines(state, counterfactuals.spec()))


def test_an_unresolved_intent_is_not_a_candidate(monkeypatch) -> None:
    from engine.game import counterfactuals, intents

    session = _session([])
    roads = intents.find_verb(intents.legal_intents(session.engine.state), "travel").targets
    session.last_turn = {"choices": [{"id": "a", "text": "a", "intent": {"action": "travel", "target": roads[0]}},
                                     {"id": "b", "text": "b", "intent": {"action": "travel", "target": roads[1]}}]}
    intent = {"action": "travel", "target": roads[0]}
    pre = counterfactuals.capture_if_needed(session, intent)
    monkeypatch.setattr(counterfactuals, "classify", lambda *a, **k: "b")
    assert counterfactuals.run_pass(session, pre, intent, [], receipts=[{"success": False}]) is None
    assert session.engine.state.counterfactuals == {}


def test_a_door_is_always_computed_and_a_c_after_an_a_is_not() -> None:
    from engine.game import counterfactuals

    marks = {"day": 4, "class": "a"}
    assert counterfactuals.may_compute(marks, day=4, cls="b")
    assert not counterfactuals.may_compute(marks, day=4, cls="c")
    assert counterfactuals.may_compute({"day": 4, "class": "c"}, day=4, cls="a")
    assert counterfactuals.may_compute(marks, day=5, cls="c")
    assert not counterfactuals.may_compute({"day": 4, "class": "c"}, day=4, cls="c")
    assert counterfactuals.may_compute({}, day=4, cls="c")


def test_a_resume_on_the_same_day_does_not_reopen_it() -> None:
    from engine.game import counterfactuals
    from engine.game.effects import apply_effect
    from engine.game.state import GameState

    state = GameState()
    apply_effect(state, {"type": "counterfactual", "op": "mark_day", "day": 4, "class": "c"})
    resumed = GameState.from_dict(state.to_save_dict())
    assert resumed.counterfactuals == {"day": 4, "class": "c"}
    assert not counterfactuals.may_compute(resumed.counterfactuals, day=4, cls="c")


def test_top_two_kept_ties_to_the_earlier_turn() -> None:
    from engine.game.counterfactuals import keep

    kept: list[dict] = []
    for turn, score in ((1, 5), (2, 9), (3, 5), (4, 6)):
        kept = keep(kept, {"turn": turn, "score": score})
    assert [(r["turn"], r["score"]) for r in kept] == [(2, 9), (4, 6)]


def test_the_effect_is_engine_only() -> None:
    from engine.game import effects

    assert "counterfactual" in effects.ENGINE_ONLY_EFFECTS


def test_the_effect_is_the_one_writer() -> None:
    from engine.game.effects import apply_effect
    from engine.game.state import GameState

    state = GameState()
    assert "counterfactuals" not in state.to_save_dict()
    apply_effect(state, {"type": "counterfactual", "op": "keep", "receipt": {"turn": 3, "score": 4}})
    apply_effect(state, {"type": "counterfactual", "op": "mark_day", "day": 2, "class": "b"})
    assert state.counterfactuals == {"kept": [{"turn": 3, "score": 4}], "day": 2, "class": "b"}
    assert state.to_save_dict()["counterfactuals"] == state.counterfactuals
    before = dict(state.counterfactuals)
    apply_effect(state, {"type": "counterfactual", "op": "nonsense"})
    assert state.counterfactuals == before


def test_a_receipt_names_only_endings_fork_a_shows() -> None:
    from engine.game import fork

    session = _session([])
    pre = fork.capture(session.engine.state, session.ledger)
    a, b = fork.fork(pre), fork.fork(pre)
    with fork.forking():
        fork.step(a, 1)
        fork.step(b, 1)
    _scores, shown = fork._shown_endings(a)
    assert all(d.id in shown for d in fork.diff(a, b) if d.signal.startswith("ending_"))


def test_the_pass_is_deterministic_with_the_tick_pinned(monkeypatch) -> None:
    from engine.game import intents
    from engine.scenes import default_state

    monkeypatch.setattr(default_state, "_background_tick", lambda state: 0.0)
    runs = []
    for _ in range(2):
        session = _session([])
        default_state.run_turn(session, "The player chooses: look")
        roads = intents.find_verb(intents.legal_intents(session.engine.state), "travel").targets
        session.last_turn = {"choices": [
            {"id": "a", "text": "a", "intent": {"action": "travel", "target": roads[0]}},
            {"id": "b", "text": "b", "intent": {"action": "travel", "target": roads[-1]}}]}
        default_state.run_turn(session, "The player chooses: a", intent={"action": "travel", "target": roads[0]})
        runs.append(json.dumps(session.engine.state.counterfactuals, sort_keys=True))
    assert runs[0] == runs[1]


def test_a_door_turns_own_counterfactual_is_in_that_turns_epilogue(monkeypatch) -> None:
    """The Hearth's `stay` locks and plays the ending on the turn it is chosen, and the pass runs
    before the payload's epilogue, so the counterfactual it keeps is in that turn's `ending` (§5.5).

    The real projection of `stay` against `not_yet` differs in nothing the signals read (the world
    walks on alike for seven days), so the diff is forced to a phase delta: what is tested is the
    wiring, a door computed and worded on its own turn."""
    from pathlib import Path

    from engine.content import director
    from engine.game import fork
    from engine.game.state import GameState
    from engine.scenes import default_state

    session = _session([])
    saved = json.loads((Path(__file__).parent / "fixtures" / "v025_saves" / "flagship_door_dealt.json")
                       .read_text(encoding="utf-8"))
    session.engine.state = GameState.from_dict(saved)
    state = session.engine.state
    offered = [o["id"] for o in director.options(state)]
    assert offered == ["stay", "not_yet"]
    session.last_turn = {"choices": [{"id": str(i), "text": f"{SENTINEL} {o}",
                                      "intent": {"action": "card", "target": o}} for i, o in enumerate(offered)]}
    monkeypatch.setattr(default_state, "_background_tick", lambda st: 0.0)
    monkeypatch.setattr(fork, "diff", lambda a, b: [fork.Delta("phase", "", "dormant", "stirring")])
    payload = default_state.run_turn(session, "The player chooses: stay", intent={"action": "card", "target": "stay"})
    assert state.counterfactuals["class"] == "b"
    assert payload["ending"]["counterfactuals"] == [
        f"Had you chosen “Let the morning be a morning” instead, the count would have reached stirring by "
        f"day {state.counterfactuals['kept'][0]['day'] + 7}."]
    assert SENTINEL not in json.dumps(payload["ending"])


def test_a_real_door_projection_keeps_nothing_when_the_world_walks_on_alike(monkeypatch) -> None:
    """Measured, not tuned: locking the Hearth against letting the morning be differs in no signal
    over seven days, so the door is computed (marked) and nothing is kept."""
    from pathlib import Path

    from engine.game.state import GameState
    from engine.scenes import default_state

    session = _session([])
    saved = json.loads((Path(__file__).parent / "fixtures" / "v025_saves" / "flagship_door_dealt.json")
                       .read_text(encoding="utf-8"))
    session.engine.state = GameState.from_dict(saved)
    session.last_turn = {"choices": [{"id": "0", "text": "s", "intent": {"action": "card", "target": "stay"}},
                                     {"id": "1", "text": "n", "intent": {"action": "card", "target": "not_yet"}}]}
    monkeypatch.setattr(default_state, "_background_tick", lambda st: 0.0)
    payload = default_state.run_turn(session, "The player chooses: stay", intent={"action": "card", "target": "stay"})
    assert session.engine.state.counterfactuals == {"day": session.engine.state.world_day, "class": "b"}
    assert "counterfactuals" not in payload["ending"]


# -- the engine's chip wording for an option (fix round 1, review I1) ------------------------------------

def test_a_road_is_worded_set_out_for_its_place() -> None:
    from engine.game import counterfactuals

    state = _flagship_state()
    assert counterfactuals.phrase(state, "travel", "edgewood_square") == "Set out for Edgewood Square"
    assert counterfactuals.phrase(state, "travel", "no_such_place") == ""


def test_a_target_less_verb_takes_the_engines_fixed_words() -> None:
    from engine.game import counterfactuals

    state = _flagship_state()
    assert counterfactuals.phrase(state, "serve", "") == "Serve your time"
    assert counterfactuals.phrase(state, "pay_fine", "") == "Pay the fine"
    assert counterfactuals.phrase(state, "nonsense", "") == ""


def test_a_card_beat_takes_its_player_label() -> None:
    from pathlib import Path

    from engine.game import counterfactuals
    from engine.game.state import GameState

    _flagship_state()
    saved = json.loads((Path(__file__).parent / "fixtures" / "v025_saves" / "flagship_door_dealt.json")
                       .read_text(encoding="utf-8"))
    state = GameState.from_dict(saved)
    assert counterfactuals.phrase(state, "card", "not_yet") == "Let the morning be a morning"


def test_a_targeted_verb_takes_describe_intent_and_a_raw_id_is_dropped() -> None:
    from engine.game import counterfactuals, intents

    state = _flagship_state()
    check = intents.find_verb(intents.legal_intents(state), "check").targets[0]
    assert counterfactuals.phrase(state, "check", check) == intents.describe_intent(
        state, {"action": "check", "target": check})
    assert counterfactuals.phrase(state, "check", check) != check
    forage = intents.find_verb(intents.legal_intents(state), "forage").targets[0]
    assert intents.describe_intent(state, {"action": "forage", "target": forage}) == forage
    assert counterfactuals.phrase(state, "forage", forage) == ""


def test_an_option_with_no_wording_is_not_an_alternative(monkeypatch) -> None:
    from engine.game import counterfactuals, fork, intents

    session = _session([])
    state = session.engine.state
    road = intents.find_verb(intents.legal_intents(state), "travel").targets[0]
    forage = intents.find_verb(intents.legal_intents(state), "forage").targets[0]
    session.last_turn = {"choices": [{"id": "a", "text": "a", "intent": {"action": "travel", "target": road}},
                                     {"id": "b", "text": "b", "intent": {"action": "forage", "target": forage}}]}
    intent = {"action": "travel", "target": road}
    pre = counterfactuals.capture_if_needed(session, intent)
    monkeypatch.setattr(counterfactuals, "classify", lambda *a, **k: "b")
    monkeypatch.setattr(fork, "score", lambda deltas: 7)
    assert counterfactuals.run_pass(session, pre, intent, []) is None


# -- classification (spec §5.4 step 1) -------------------------------------------------------------------

def _flagship_state():
    from engine.game.procgen import new_game_state

    registry.activate("clockwork-dark")
    return new_game_state(seed=5)


def test_a_structural_move_is_class_c() -> None:
    from engine.game import counterfactuals
    from engine.game.state import GameState

    pre = _flagship_state()
    post = GameState.from_dict(pre.to_save_dict())
    assert counterfactuals.classify(pre, post, {"action": "travel", "target": "x"}, []) == ""
    post.arcs_unlocked = list(post.arcs_unlocked) + ["whisper"]
    assert counterfactuals.classify(pre, post, {"action": "travel", "target": "x"}, []) == "c"


def test_an_ending_tier_moved_is_class_b(monkeypatch) -> None:
    from engine.game import counterfactuals, endings
    from engine.game.state import GameState

    pre = _flagship_state()
    post = GameState.from_dict(pre.to_save_dict())
    post.flags["zz_marker"] = True
    real = endings.eligible

    def fake(state, **kw):
        report = real(state, **kw)
        if state.flags.get("zz_marker"):
            report.eligible = list(report.eligible) + ["the_hearth_holds"]
        return report

    monkeypatch.setattr(endings, "eligible", fake)
    assert counterfactuals.classify(pre, post, {"action": "travel", "target": "x"}, []) == "b"


def test_a_pivotal_stage_completed_is_class_a(monkeypatch) -> None:
    from engine.game import counterfactuals, quests
    from engine.game.state import GameState

    pre = _flagship_state()
    quest_id = next(iter(quests.load_quests()))
    post = GameState.from_dict(pre.to_save_dict())
    pre.quests[quest_id] = {"quest_id": quest_id, "status": "active", "stage_index": 0}
    post.quests[quest_id] = {"quest_id": quest_id, "status": "active", "stage_index": 1}
    real = quests.load_quests()
    patched = {**real, quest_id: {**real[quest_id],
                                  "stages": [dict(s, pivotal=(i == 0)) for i, s in
                                             enumerate(real[quest_id].get("stages") or [])]}}
    monkeypatch.setattr(quests, "load_quests", lambda: patched)
    assert counterfactuals.classify(pre, post, {"action": "travel", "target": "x"}, []) == "a"
    patched[quest_id]["stages"][0]["pivotal"] = False
    assert counterfactuals.classify(pre, post, {"action": "travel", "target": "x"}, []) == ""


def test_a_door_beat_chosen_is_class_b_and_a_pivotal_beat_class_a(monkeypatch) -> None:
    from engine.game import counterfactuals

    pre = _flagship_state()
    door = {"id": "stay", "gate": {"on_pass": {"effects": [{"type": "ending_lock", "ending": "x"}]}}}
    monkeypatch.setattr(counterfactuals, "_chosen_beats", lambda state, intent: [door])
    assert counterfactuals.classify(pre, pre, {"action": "card", "target": "stay"}, []) == "b"
    monkeypatch.setattr(counterfactuals, "_chosen_beats", lambda state, intent: [{"id": "x", "pivotal": True}])
    assert counterfactuals.classify(pre, pre, {"action": "card", "target": "x"}, []) == "a"


# -- pivotal binding and the validator (spec §5.4, §5.6) ---------------------------------------------------

def test_bound_beats_keeps_pivotal_only_when_authored() -> None:
    from engine.content.deck import bound_beats

    plain, marked = bound_beats([{"id": "a", "text": "A."}, {"id": "b", "text": "B.", "pivotal": True}], "d", "c")
    assert "pivotal" not in plain and marked["pivotal"] is True


def test_the_flagship_block_validates_clean() -> None:
    from engine.games.validation import validate_story

    problems = [i for i in validate_story("clockwork-dark")
                if i.severity == "error" and ("counterfactual" in i.message or "pivotal" in i.message)]
    assert problems == []


GOOD_BLOCK = {"horizon_days": 7, "max_alternatives": 2, "max_shown": 2,
              "text": {"phase": "Had you chosen to {not_taken}, {phase} by day {day_end}."}}


def test_the_block_checks_its_fields() -> None:
    from engine.games.validation import counterfactual_block_problems

    assert counterfactual_block_problems(GOOD_BLOCK, schedules={}, social=False) == []
    bad = {**GOOD_BLOCK, "text": {"phase": "Had you {chosen} to {not_taken}."}}
    assert any("chosen" in p for p in counterfactual_block_problems(bad, schedules={}, social=False))
    unknown = {**GOOD_BLOCK, "text": {"weather": "Had you chosen to {not_taken}."}}
    assert any("weather" in p for p in counterfactual_block_problems(unknown, schedules={}, social=False))


@pytest.mark.parametrize("key,value", [("horizon_days", 0), ("horizon_days", 15), ("max_alternatives", 3),
                                       ("max_alternatives", 0), ("max_shown", 3), ("max_shown", "two")])
def test_the_block_checks_its_clamps(key: str, value) -> None:
    from engine.games.validation import counterfactual_block_problems

    assert any(key in p for p in counterfactual_block_problems({**GOOD_BLOCK, key: value},
                                                               schedules={}, social=False))


def test_the_block_refuses_a_legacy_slot_and_a_phone_story() -> None:
    from engine.games.validation import counterfactual_block_problems

    legacy = {"caravan_arrival": {"probability": 0.1}}
    assert any("caravan_arrival" in p for p in counterfactual_block_problems(GOOD_BLOCK, schedules=legacy,
                                                                               social=False))
    declared = {"events": {"caravan_arrival": {"probability_per_day": 0.1}}}
    assert counterfactual_block_problems(GOOD_BLOCK, schedules=declared, social=False) == []
    assert any("paths.social" in p for p in counterfactual_block_problems(GOOD_BLOCK, schedules={}, social=True))


def test_pivotal_must_be_a_boolean() -> None:
    from engine.games.validation import pivotal_problem

    assert pivotal_problem({"pivotal": True}) == "" and pivotal_problem({}) == ""
    assert "boolean" in pivotal_problem({"pivotal": "yes"})


# -- the epilogue (spec §5.6) ------------------------------------------------------------------------------

def _receipt(signal: str, **delta) -> dict:
    return {"turn": 4, "day": 2, "horizon_days": 7, "projection": "engine", "score": 9,
            "taken": {"action": "card", "target": "stay", "label": "Tell her you are staying"},
            "not_taken": {"action": "card", "target": "not_yet", "label": "Let the morning be a morning"},
            "deltas": [{"signal": signal, **delta}]}


def test_the_flagship_renders_its_lines_from_its_templates() -> None:
    from engine.game import counterfactuals, epilogue
    from engine.game.effects import apply_effect

    state = _flagship_state()
    apply_effect(state, {"type": "counterfactual", "op": "keep",
                         "receipt": _receipt("phase", id="", taken="stirring", not_taken="spreading")})
    road = dict(_receipt("standing", id="militia", taken="neutral", not_taken="trusted", text="trusted"),
                turn=6, score=4)
    road["not_taken"] = {"action": "travel", "target": "edgewood_square",
                         "label": counterfactuals.phrase(state, "travel", "edgewood_square")}
    cell = dict(_receipt("law", id="custody", taken=True, not_taken=False), turn=8, score=3)
    cell["not_taken"] = {"action": "serve", "target": "", "label": counterfactuals.phrase(state, "serve", "")}
    apply_effect(state, {"type": "counterfactual", "op": "keep", "receipt": road})
    lines = epilogue.render(state, "the_hearth_holds").to_dict()["counterfactuals"]
    assert lines[0] == "Had you chosen “Let the morning be a morning” instead, the count would have reached spreading by day 9."
    assert lines[1].startswith("Had you chosen “Set out for Edgewood Square” instead, ")
    assert lines[1].endswith(" would have held you trusted.")
    state.counterfactuals = {}
    apply_effect(state, {"type": "counterfactual", "op": "keep", "receipt": cell})
    assert counterfactuals.render_lines(state, counterfactuals.spec()) == [
        "Had you chosen “Serve your time” instead, the watch would have held you otherwise by day 9."]
    state.counterfactuals = {}
    apply_effect(state, {"type": "counterfactual", "op": "keep",
                         "receipt": _receipt("phase", id="", taken="stirring", not_taken="spreading")})
    rendered = epilogue.render(state, "the_hearth_holds").to_dict()
    assert rendered["counterfactuals"] == [
        "Had you chosen “Let the morning be a morning” instead, the count would have reached spreading by day 9."]
    assert "counterfactuals" in rendered["order"]
    assert counterfactuals.render_lines(state, counterfactuals.spec()) == rendered["counterfactuals"]


def test_the_strongest_delta_picks_the_template_and_max_shown_holds() -> None:
    from engine.game import counterfactuals
    from engine.game.effects import apply_effect

    state = _flagship_state()
    row = _receipt("moved", id="", taken=False, not_taken=True, text="The caravan came early.")
    row["deltas"].append({"signal": "ending_closer", "id": "the_long_witness", "taken": 0.1, "not_taken": 0.4,
                          "text": "The Long Witness"})
    apply_effect(state, {"type": "counterfactual", "op": "keep", "receipt": row})
    apply_effect(state, {"type": "counterfactual", "op": "keep",
                         "receipt": dict(_receipt("law", id="custody", taken=False, not_taken=True), turn=9, score=2)})
    lines = counterfactuals.render_lines(state, dict(counterfactuals.spec(), max_shown=1))
    assert lines == ["Had you chosen “Let the morning be a morning” instead, The Long Witness would have stood "
                     "nearer by day 9."]


def test_an_epilogue_with_nothing_kept_has_no_key() -> None:
    from engine.game import epilogue

    state = _flagship_state()
    assert "counterfactuals" not in epilogue.render(state, "the_hearth_holds").to_dict()


@pytest.mark.parametrize("slug", ["hue-and-cry", "dev-story"])
def test_an_epilogue_with_no_block_has_no_key(slug: str) -> None:
    from engine.game import epilogue
    from engine.game.procgen import new_game_state

    registry.activate(slug)
    for ending in epilogue.declared():
        rendered = epilogue.render(new_game_state(seed=1), ending)
        assert rendered is None or "counterfactuals" not in rendered.to_dict()


def test_the_garden_opts_in_and_renders_a_kept_ending_line() -> None:
    from engine.game import counterfactuals, epilogue
    from engine.game.effects import apply_effect
    from engine.game.procgen import new_game_state
    from engine.games import validation

    registry.activate("wicked-garden")
    sp = counterfactuals.spec()
    assert sp and (sp["horizon_days"], sp["max_alternatives"], sp["max_shown"]) == (1, 2, 2)
    assert set(sp["text"]) == {"ending_closer", "ending_further", "thread"}
    problems = [i for i in validation.validate_story("wicked-garden") if "counterfactuals" in str(i)]
    assert problems == []
    state = new_game_state(seed=5)
    row = {"turn": 4, "day": 3, "horizon_days": 1, "projection": "engine", "score": 5,
           "taken": {"action": "card", "target": "a", "label": "Take the door"},
           "not_taken": {"action": "card", "target": "b", "label": "Keep to the hedge"},
           "deltas": [{"signal": "ending_closer", "id": "E1a", "taken": 0.1, "not_taken": 0.4,
                       "text": "She Opened the Gate"}]}
    apply_effect(state, {"type": "counterfactual", "op": "keep", "receipt": row})
    rendered = epilogue.render(state, "E1a").to_dict()
    order = rendered["order"]
    assert order.index("counterfactuals") == order.index("echoes") + 1
    assert len(rendered["counterfactuals"]) == 1
    assert rendered["counterfactuals"][0].startswith("Had you chosen “Keep to the hedge” instead, ")
    assert rendered["counterfactuals"][0].endswith("by day 4.")


def test_neon_city_opts_in_and_renders_a_kept_ending_line() -> None:
    from engine.game import counterfactuals, epilogue
    from engine.game.effects import apply_effect
    from engine.game.procgen import new_game_state
    from engine.games import validation

    registry.activate("neon-city")
    sp = counterfactuals.spec()
    assert sp and (sp["horizon_days"], sp["max_alternatives"], sp["max_shown"]) == (1, 2, 2)
    assert set(sp["text"]) == {"ending_closer", "ending_further", "thread"}
    problems = [i for i in validation.validate_story("neon-city") if "counterfactuals" in str(i)]
    assert problems == []
    state = new_game_state(seed=5)
    row = {"turn": 4, "day": 3, "horizon_days": 1, "projection": "engine", "score": 5,
           "taken": {"action": "card", "target": "a", "label": "Sign the page"},
           "not_taken": {"action": "card", "target": "b", "label": "Keep the signal open"},
           "deltas": [{"signal": "ending_closer", "id": "open_signal", "taken": 0.1, "not_taken": 0.4,
                       "text": "Open Signal"}]}
    apply_effect(state, {"type": "counterfactual", "op": "keep", "receipt": row})
    rendered = epilogue.render(state, "open_signal").to_dict()
    order = rendered["order"]
    assert order.index("counterfactuals") == order.index("echoes") + 1
    assert len(rendered["counterfactuals"]) == 1
    assert rendered["counterfactuals"][0].startswith("Had you taken “Keep the signal open” instead, ")
    assert rendered["counterfactuals"][0].endswith("by day 4.")


def test_the_long_con_opts_in_and_renders_a_kept_ending_line() -> None:
    from engine.game import counterfactuals, epilogue
    from engine.game.effects import apply_effect
    from engine.game.procgen import new_game_state
    from engine.games import validation

    registry.activate("the-long-con")
    sp = counterfactuals.spec()
    assert sp and (sp["horizon_days"], sp["max_alternatives"], sp["max_shown"]) == (1, 2, 2)
    assert set(sp["text"]) == {"ending_closer", "ending_further", "thread"}
    problems = [i for i in validation.validate_story("the-long-con") if "counterfactuals" in str(i)]
    assert problems == []
    state = new_game_state(seed=5)
    row = {"turn": 4, "day": 3, "horizon_days": 1, "projection": "engine", "score": 5,
           "taken": {"action": "card", "target": "a", "label": "Put it in his hands"},
           "not_taken": {"action": "card", "target": "b", "label": "Not yet"},
           "deltas": [{"signal": "ending_closer", "id": "fourth_page", "taken": 0.1, "not_taken": 0.4,
                       "text": "The Fourth Page"}]}
    apply_effect(state, {"type": "counterfactual", "op": "keep", "receipt": row})
    rendered = epilogue.render(state, "clean_hands").to_dict()
    order = rendered["order"]
    assert order.index("counterfactuals") == order.index("echoes") + 1
    assert len(rendered["counterfactuals"]) == 1
    assert rendered["counterfactuals"][0].startswith("Another door was still open. Had you gone with “Not yet”, ")
    assert rendered["counterfactuals"][0].endswith("by day 4.")
