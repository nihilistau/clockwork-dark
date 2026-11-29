"""
A save resumed while an encounter is open offers that encounter's approaches.

THE BUG. ``engine/scenes/default_state.py::resume_opening`` rebuilt the
resumed frame's choices as "take stock", the first two roads out and "wait",
whatever the state. While a scene is open the engine accepts only its
approaches (``intents.legal_intents``'s encounter branch), so the roads were
refused and nothing on screen was an approach: every approach button of the
encounter panel (``ui/src/core/panels/approaches.js::matchApproaches``) read
"not offered this turn" until one ordinary turn had passed.

The fix builds the resumed choices from ``legal_intents`` -- the very source
the turn builder hands the narrator -- whenever a scene owns the turn. These
tests open every shipped encounter, in every story that has any, and read the
resumed frame.
"""

from __future__ import annotations

import re
from typing import Any

import pytest

from engine.games import registry


def _stories_with_encounters() -> list[str]:
    from engine.game import encounter

    found: list[str] = []
    try:
        for slug in sorted(registry.discover()):
            registry.activate(slug)
            if encounter.all_encounters():
                found.append(slug)
    finally:
        registry.deactivate()
    return found


STORIES = _stories_with_encounters()


def test_the_story_list_is_not_empty() -> None:
    """Without this every parametrized case below could vanish unnoticed."""
    assert {"clockwork-dark", "hue-and-cry", "neon-city", "the-long-con"} <= set(STORIES)


def _intent_targets(choices: list[dict[str, Any]], action: str) -> set[str]:
    return {
        str((c.get("intent") or {}).get("target"))
        for c in choices
        if (c.get("intent") or {}).get("action") == action
    }


@pytest.mark.parametrize("slug", STORIES)
def test_resume_during_an_open_encounter_offers_its_approaches(slug: str) -> None:
    from engine.game import encounter, intents
    from engine.game.procgen import new_game_state
    from engine.memory.ledger import StoryLedger
    from engine.scenes.default_state import resume_opening

    registry.activate(slug)
    rows = encounter.all_encounters()
    assert rows, slug
    for row in rows:
        state = new_game_state(seed=1021)
        # Only the encounter may own the turn here, or the comparison below
        # would be against another gate's verbs.
        state.encounter = {}
        assert not intents.scene_owns_turn(state), (slug, "something else owns turn one")
        encounter.begin(state, str(row["id"]))
        assert encounter.active(state), (slug, row["id"])
        approaches = {a["id"] for a in encounter.available_approaches(state)}
        assert approaches, (slug, row["id"])

        payload = resume_opening(state, StoryLedger())
        choices = payload["choices"]

        assert _intent_targets(choices, "encounter") == approaches, (slug, row["id"], choices)
        # The same source the turn builder uses: every intent the resumed
        # frame offers is one legal_intents would accept right now.
        legal = {verb.action: set(verb.targets) for verb in intents.legal_intents(state)}
        for choice in choices:
            intent = choice.get("intent")
            if not intent:
                continue
            assert intent["action"] in legal, (slug, row["id"], intent)
            assert str(intent.get("target")) in legal[intent["action"]], (slug, row["id"], intent)
        # Roads are refused while the scene is open, so none is offered.
        assert not _intent_targets(choices, "travel"), (slug, row["id"], choices)
        # Ids are unique: they are what the client sends back.
        ids = [c["id"] for c in choices]
        assert len(ids) == len(set(ids)), ids
        _assert_no_raw_id(choices)
        encounter.end(state)


def test_hue_and_cry_watch_stop_resumes_with_its_approaches() -> None:
    """The case found in play: the Lantern watch's stop, reloaded."""
    from engine.game import encounter
    from engine.game.procgen import new_game_state
    from engine.memory.ledger import StoryLedger
    from engine.scenes.default_state import resume_opening

    registry.activate("hue-and-cry")
    state = new_game_state(seed=1021)
    encounter.begin(state, "watch_stop")
    expected = {a["id"] for a in encounter.available_approaches(state)}
    assert expected

    choices = resume_opening(state, StoryLedger())["choices"]
    assert _intent_targets(choices, "encounter") == expected
    # Each reads as the approach's own authored words, which the panel shows.
    texts = {a["id"]: a["text"] for a in encounter.available_approaches(state)}
    for choice in choices:
        intent = choice.get("intent") or {}
        if intent.get("action") == "encounter":
            assert choice["text"] == texts[intent["target"]], choice


# -- every gate (fix round 1) --------------------------------------------------


def _expected_from_legal_intents(state: Any) -> set[tuple[str, Any]]:
    """
    ``(action, target)`` for every choice the resume can offer, built from
    ``legal_intents`` alone: each target of each verb, and a verb that takes
    no target as ``(action, None)``. Left out, as ``_scene_resume_choices``
    documents: a verb with ``extra`` fields, and a puzzle step (``challenge``
    with no options), whose target is typed.
    """
    from engine.game import intents

    out: set[tuple[str, Any]] = set()
    for verb in intents.legal_intents(state):
        if verb.extra:
            continue
        if not verb.options:
            if verb.action != "challenge":
                out.add((verb.action, None))
            continue
        out.update((verb.action, target) for target in verb.targets)
    return out


def _resumed_intents(state: Any) -> set[tuple[str, Any]]:
    from engine.memory.ledger import StoryLedger
    from engine.scenes.default_state import resume_opening

    choices = resume_opening(state, StoryLedger())["choices"]
    ids = [c["id"] for c in choices]
    assert len(ids) == len(set(ids)), ids
    assert ids[0] == "resume_look" and ids[-1] == "resume_wait", ids
    pairs = [
        (c["intent"]["action"], c["intent"].get("target"))
        for c in choices
        if c.get("intent")
    ]
    assert len(pairs) == len(set(pairs)), pairs
    _assert_no_raw_id(choices)
    return set(pairs)


_RAW_ID = re.compile(r"^[a-z_]+$")


def _assert_no_raw_id(choices: list[dict[str, Any]]) -> None:
    """
    Encfix round 2: no raw engine id reaches a player-facing choice. A
    choice's text is never a bare lowercase identifier, and never its own
    intent's action or target id.
    """
    for choice in choices:
        text = str(choice.get("text") or "").strip()
        assert text, choice
        assert not _RAW_ID.match(text), choice
        intent = choice.get("intent") or {}
        assert text != str(intent.get("action") or ""), choice
        assert text != str(intent.get("target") or ""), choice


def test_resume_during_a_job_offers_the_jobs_verbs_abort_included() -> None:
    """A HUE & CRY burglary under way: its approach, any flashback, and ``abort``."""
    from engine.game import intents
    from engine.game.clock import set_clock
    from engine.game.procgen import new_game_state
    from engine.world import jobs, premises

    registry.activate("hue-and-cry")
    state = new_game_state(seed=3)
    set_clock(state, day=1, hour=23)
    state.location_id = "wickmarket"
    prem = next(p for p in premises.at(state, "wickmarket") if p["tier"] == 1)
    assert jobs.begin(state, prem["id"])["ok"]
    assert intents._job_open(state)

    expected = _expected_from_legal_intents(state)
    assert ("abort", None) in expected and any(a == "job" for a, _ in expected), expected
    assert _resumed_intents(state) == expected


def test_resume_during_a_dealt_card_offers_its_beats() -> None:
    """A Wicked Garden card on the table: its beats, as ``card`` intents."""
    from engine.content import director
    from engine.game import intents
    from engine.game.procgen import new_game_state

    registry.activate("wicked-garden")
    state = new_game_state(seed=1021)
    director.end(state)
    receipt = director.begin(state, "day_00_prologue")
    assert receipt.get("ok"), receipt
    assert intents._card_open(state)

    expected = _expected_from_legal_intents(state)
    assert expected and {a for a, _ in expected} == {"card"}, expected
    assert _resumed_intents(state) == expected


@pytest.mark.parametrize("slug", ["clockwork-dark", "hue-and-cry"])
def test_resume_during_a_running_set_piece_offers_its_step(slug: str) -> None:
    """Every shipped set-piece, started: its step's options; a puzzle offers none."""
    from engine.challenges import runner, set_pieces
    from engine.game import intents
    from engine.game.procgen import new_game_state

    registry.activate(slug)
    set_pieces.reset_set_piece_cache()
    try:
        pieces = set_pieces.load_set_pieces()
        assert pieces, slug
        kinds: set[str] = set()
        for piece_id, piece in sorted(pieces.items()):
            state = new_game_state(seed=1021)
            started = runner.start(state, piece.get("challenge") or {}, authored=True)
            assert started.status != runner.STATUS_ERROR, (piece_id, started)
            assert intents._challenge_open(state), piece_id
            kinds.add(str(state.challenge.get("kind")))
            expected = _expected_from_legal_intents(state)
            assert _resumed_intents(state) == expected, piece_id
            if state.challenge.get("kind") != "puzzle":
                assert expected and {a for a, _ in expected} == {"challenge"}, (piece_id, expected)
        assert "skill_gauntlet" in kinds, kinds
    finally:
        set_pieces.reset_set_piece_cache()


def test_resume_during_an_open_encounter_matches_legal_intents_exactly() -> None:
    """The encounter gate, held to the same exact comparison as the others."""
    from engine.game import encounter
    from engine.game.procgen import new_game_state

    registry.activate("hue-and-cry")
    state = new_game_state(seed=1021)
    encounter.begin(state, "watch_stop")
    expected = _expected_from_legal_intents(state)
    assert expected and {a for a, _ in expected} == {"encounter"}, expected
    assert _resumed_intents(state) == expected


def test_resume_in_a_cell_offers_the_ways_out_and_no_road() -> None:
    """
    Custody is not a scene, so the old resume took the road branch: two roads
    the cell refuses (``_travel`` offers none while held) and no ``pay_fine``
    or ``serve``. It now offers exactly what ``legal_intents`` does.
    """
    from engine.game.effects import apply_effect
    from engine.game.procgen import new_game_state
    from engine.world import law

    registry.activate("hue-and-cry")
    state = new_game_state(seed=1021)
    state.location_id = "wickmarket"
    receipt = apply_effect(state, {"type": "arrest"})
    assert law.in_custody(state), receipt

    expected = _expected_from_legal_intents(state)
    assert ("serve", None) in expected, expected
    assert not any(a == "travel" for a, _ in expected), expected
    resumed = _resumed_intents(state)
    assert resumed == expected
    # With the fine in hand both ways out are offered.
    state.stats.gold = 10_000
    expected = _expected_from_legal_intents(state)
    assert {("pay_fine", None), ("serve", None)} <= expected, expected
    assert _resumed_intents(state) == expected


def test_no_target_verbs_are_worded_from_the_engine_table_on_every_turn() -> None:
    """
    Encfix round 2: ``describe_intent`` worded a verb with no target by its
    id, so a narrated turn's chip -- and the resumed frame -- read "abort",
    "serve", "pay_fine". Every such verb the gates build is worded from
    ``intents.ENGINE_CHOICE_WORDS``, a turn's chip included.
    """
    from engine.game import intents
    from engine.game.clock import set_clock
    from engine.game.effects import apply_effect
    from engine.game.procgen import new_game_state
    from engine.scenes.default_state import _label_intents
    from engine.world import jobs, premises

    registry.activate("hue-and-cry")
    held = new_game_state(seed=1021)
    held.location_id = "wickmarket"
    apply_effect(held, {"type": "arrest"})
    held.stats.gold = 10_000
    burgling = new_game_state(seed=3)
    set_clock(burgling, day=1, hour=23)
    burgling.location_id = "wickmarket"
    prem = next(p for p in premises.at(burgling, "wickmarket") if p["tier"] == 1)
    assert jobs.begin(burgling, prem["id"])["ok"]

    seen: set[str] = set()
    for state in (held, burgling):
        for verb in intents.legal_intents(state):
            if verb.options or verb.action == "challenge":
                continue
            seen.add(verb.action)
            words = intents.describe_intent(state, {"action": verb.action})
            assert words == intents.ENGINE_CHOICE_WORDS[verb.action], verb.action
            assert not _RAW_ID.match(words), words
            # A narrator that wrote the id as the choice's text gets the words.
            labelled = _label_intents(state, [{"id": "a", "text": verb.action, "intent": {"action": verb.action}}])
            assert labelled[0]["text"] == words, labelled
    assert seen == {"abort", "pay_fine", "serve"}, seen


def test_a_set_piece_is_labelled_by_its_authored_title() -> None:
    """
    Encfix round 2: ``_set_piece`` read a piece-level ``title`` the files do
    not carry (it is on the piece's ``challenge:``), so the cell's way out read
    "lantern_house_break" on a chip and on the resumed frame.
    """
    from engine.game import intents
    from engine.game.effects import apply_effect
    from engine.game.procgen import new_game_state

    registry.activate("hue-and-cry")
    state = new_game_state(seed=1021)
    state.location_id = "wickmarket"
    apply_effect(state, {"type": "arrest"})
    verb = intents.find_verb(intents.legal_intents(state), "set_piece")
    assert verb is not None and verb.options, verb
    assert dict(verb.options)["lantern_house_break"] == "The Ring on the Nail"


# -- a narrated turn (v0.25.0 T16) ---------------------------------------------


def _narrator(choices: list[dict[str, Any]]):
    """A model function that answers every call with one narration turn whose choices are `choices`."""
    import json

    body = json.dumps({
        "narration": (
            "The thin brown dog sits in the road and will not be moved. Its ribs show under the wet coat, "
            "and it watches the way you came as if something were following you both. The square's smoke "
            "hangs low, and nobody at the well looks up from the bucket."
        ),
        "choices": choices,
    })
    return lambda messages, **kw: body


def _open_the_dog(choices: list[dict[str, Any]]):
    from engine.game import encounter, intents
    from engine.scenes.default_state import SessionStore

    registry.activate("clockwork-dark")
    session = SessionStore().create(seed=3, llm_fn=_narrator(choices))
    state = session.engine.state
    assert not intents.scene_owns_turn(state)
    encounter.begin(state, "the_dog_that_follows")
    assert encounter.active(state)
    return session, {a["id"] for a in encounter.available_approaches(state)}


def test_a_narrated_turn_with_no_approach_keeps_the_encounters_approaches() -> None:
    """
    Measured live (v0.25.0 T16, LM Studio, gemma4-26b-a4b): the model left the
    optional `intent` out of every choice, so a road that started the dog
    encounter came back with "Seek work at the smithy", "Find food at the
    oven", "Talk to Quill about the fields" and no approach. Every approach on
    the panel read "not offered this turn" and nothing could end the scene
    short of a reload. The scene's own choices now follow the narrator's.
    """
    from engine.scenes.default_state import run_turn

    talk = [
        {"id": "a", "text": "Seek work at the smithy"},
        {"id": "b", "text": "Find food at the oven"},
        {"id": "c", "text": "Talk to Quill about the fields"},
    ]
    session, approaches = _open_the_dog(talk)
    payload = run_turn(session, "The player chooses: Look at the dog")

    choices = payload["choices"]
    assert [c["text"] for c in choices[:3]] == [c["text"] for c in talk]  # the narrator's first, as written
    assert _intent_targets(choices, "encounter") == approaches, choices
    ids = [c["id"] for c in choices]
    assert len(ids) == len(set(ids)), ids
    _assert_no_raw_id(choices)
    # What the client sends back is what the server will find.
    assert choices == session.last_turn["choices"]
    shown = {c["text"] for c in choices if c.get("intent")}
    from engine.game import encounter

    assert shown == {a["text"] for a in encounter.available_approaches(session.engine.state)}


def test_a_narrated_turn_that_offers_an_approach_is_left_as_written() -> None:
    """A model that declares its intents sees no change: no scene row is added."""
    from engine.scenes.default_state import run_turn

    written = [
        {"id": "a", "text": "Back away and keep walking", "intent": {"action": "encounter", "target": "flee"}},
        {"id": "b", "text": "Ask the dog where it came from"},
    ]
    session, _ = _open_the_dog(written)
    payload = run_turn(session, "The player chooses: Look at the dog")
    assert [c["text"] for c in payload["choices"]] == [c["text"] for c in written]
    assert not any(str(c["id"]).startswith("scene_") for c in payload["choices"])


def _held_session(choices: list[dict[str, Any]]):
    """A HUE & CRY thief in the cells at the Wickmarket, with the fine in hand."""
    from engine.game.effects import apply_effect
    from engine.scenes.default_state import SessionStore
    from engine.world import law

    registry.activate("hue-and-cry")
    session = SessionStore().create(seed=1021, llm_fn=_narrator(choices))
    state = session.engine.state
    state.encounter = {}
    state.location_id = "wickmarket"
    apply_effect(state, {"type": "arrest"})
    assert law.in_custody(state)
    state.stats.gold = 10_000
    return session


def _ways_out(state: Any) -> set[tuple[str, Any]]:
    from engine.challenges import set_pieces

    out: set[tuple[str, Any]] = set()
    for action, target in _expected_from_legal_intents(state):
        if action in ("pay_fine", "serve"):
            out.add((action, None))
        elif action == "set_piece" and (set_pieces.load_set_pieces()[target].get("requires") or {}).get("in_custody"):
            out.add((action, target))
    return out


def _appended(payload: dict[str, Any], written: list[dict[str, Any]]) -> set[tuple[str, Any]]:
    choices = payload["choices"]
    assert [c["text"] for c in choices[: len(written)]] == [c["text"] for c in written]
    ids = [c["id"] for c in choices]
    assert len(ids) == len(set(ids)), ids
    _assert_no_raw_id(choices)
    return {(c["intent"]["action"], c["intent"].get("target")) for c in choices[len(written):]}


def test_a_narrated_turn_in_a_cell_adds_only_the_ways_out(monkeypatch) -> None:
    """
    v0.25.0 T16 fix round 1 (review I1): in custody the floor was the whole
    catalogue -- six beds, a purse to lift, the fine, the sentence and the
    break-out -- and a narrator that offered any one legal intent (a rest)
    withheld all of it, ways out included. Now the cell's floor is its ways
    out alone, each added unless the narrator already holds it. (The arrest's
    interrogation deck is held back, or its card would own the turn.)
    """
    from engine.content import director
    from engine.scenes.default_state import run_turn

    monkeypatch.setattr(director, "ensure_scene", lambda *a, **k: [])
    talk = [{"id": "a", "text": "Count the stones in the wall"}, {"id": "b", "text": "Call for the turnkey"}]
    session = _held_session(talk)
    payload = run_turn(session, "The player chooses: Count the stones in the wall")
    state = session.engine.state
    exits = _ways_out(state)
    assert {("pay_fine", None), ("serve", None)} <= exits, exits
    assert _appended(payload, talk) == exits
    assert payload["choices"] == session.last_turn["choices"]

    # A narrator that offered a rest still leaves the ways out on the table.
    rest = next(t for a, t in _expected_from_legal_intents(state) if a == "rest")
    resting = [{"id": "a", "text": "Sleep on the bench", "intent": {"action": "rest", "target": rest}}, talk[1]]
    session = _held_session(resting)
    payload = run_turn(session, "The player chooses: Call for the turnkey")
    assert _appended(payload, resting) == _ways_out(session.engine.state)


def test_a_narrated_turn_with_no_road_adds_every_road() -> None:
    """
    v0.25.0 T16 fix round 1: the live model never wrote a `travel` intent, so
    outside a scene the player could move only by reloading (whose resume
    offers the first two roads). With no scene, card or cell holding the
    player and no road on the narrator's row, every legal road follows it.
    """
    from engine.game import intents
    from engine.scenes.default_state import run_turn

    talk = [{"id": "a", "text": "Listen to the woods"}, {"id": "b", "text": "Check your gear again"}]
    registry.activate("clockwork-dark")
    from engine.scenes.default_state import SessionStore

    session = SessionStore().create(seed=3, llm_fn=_narrator(talk))
    payload = run_turn(session, "The player chooses: Listen to the woods")
    state = session.engine.state
    assert not intents.scene_owns_turn(state)
    roads = {("travel", t) for t in intents.find_verb(intents.legal_intents(state), "travel").targets}
    assert roads
    assert _appended(payload, talk) == roads
    assert all(c["text"].startswith("Set out for ") for c in payload["choices"][len(talk):])
    assert payload["choices"] == session.last_turn["choices"]


def test_a_narrated_turn_that_offers_a_road_is_left_as_written() -> None:
    from engine.game import intents
    from engine.scenes.default_state import SessionStore, run_turn

    registry.activate("clockwork-dark")
    probe = SessionStore().create(seed=3, llm_fn=_narrator([]))
    target = intents.find_verb(intents.legal_intents(probe.engine.state), "travel").targets[0]
    written = [
        {"id": "a", "text": "Take the road", "intent": {"action": "travel", "target": target}},
        {"id": "b", "text": "Stay a while"},
    ]
    session = SessionStore().create(seed=3, llm_fn=_narrator(written))
    payload = run_turn(session, "The player chooses: Stay a while")
    assert [c["text"] for c in payload["choices"]] == [c["text"] for c in written]


def test_resume_with_no_scene_open_is_unchanged() -> None:
    """The ordinary resume keeps its roads (the local-mode golden pins it)."""
    from engine.game.procgen import new_game_state
    from engine.memory.ledger import StoryLedger
    from engine.scenes.default_state import resume_opening

    registry.activate("hue-and-cry")
    state = new_game_state(seed=1021)
    choices = resume_opening(state, StoryLedger())["choices"]
    assert choices[0]["id"] == "resume_look"
    assert choices[-1]["id"] == "resume_wait"
    assert _intent_targets(choices, "travel")
    assert not _intent_targets(choices, "encounter")


def _encounter():
    from engine.game import encounter
    from engine.game.procgen import new_game_state

    registry.activate("clockwork-dark")
    state = new_game_state(seed=3)
    encounter.begin(state, "the_dog_that_follows")
    return state


def _card():
    from engine.content import director
    from engine.game.procgen import new_game_state

    registry.activate("wicked-garden")
    state = new_game_state(seed=1021)
    director.end(state)
    director.begin(state, "day_00_prologue")
    return state


def _job():
    from engine.game.clock import set_clock
    from engine.game.procgen import new_game_state
    from engine.world import jobs, premises

    registry.activate("hue-and-cry")
    state = new_game_state(seed=3)
    set_clock(state, day=1, hour=23)
    state.location_id = "wickmarket"
    jobs.begin(state, next(p for p in premises.at(state, "wickmarket") if p["tier"] == 1)["id"])
    return state


def _cell():
    from engine.game.effects import apply_effect
    from engine.game.procgen import new_game_state

    registry.activate("hue-and-cry")
    state = new_game_state(seed=1021)
    state.encounter = {}
    state.location_id = "wickmarket"
    apply_effect(state, {"type": "arrest"})
    return state


SCENE_KINDS = {"encounter": _encounter, "card": _card, "job": _job, "cell": _cell}


@pytest.mark.parametrize("kind", list(SCENE_KINDS))
def test_the_road_floor_never_fires_inside_a_scene_card_job_or_cell(kind, monkeypatch) -> None:
    """
    What keeps the roads out is TWO things, and this pins both, per kind (plan review I4):
    (1) `legal_intents`' scene and custody gating: with a scene, card or job open, or the player held,
        it offers no `travel` at all (asserted directly);
    (2) `_floor_rows`' early returns: the scene branch's `return ("scene", rows) if rows else None`
        and the cell branch's `return ("cell", rows) if rows else None` never fall through to the
        roads branch. (1) alone would hide a break in (2), so (2) is tested with `legal_intents`
        patched to OFFER a road while the scene still owns the turn: only the early return then
        stands between the narrator's row and a `road_` row.
    """
    from engine.game import intents
    from engine.world import law
    from engine.scenes import default_state

    talk = [{"id": "a", "text": "Listen"}]
    a_road = (intents.IntentVerb("travel", (("edgewood_square", "Edgewood Square"),)),)
    state = SCENE_KINDS[kind]()
    assert intents.scene_owns_turn(state) or law.in_custody(state), kind
    assert intents.find_verb(intents.legal_intents(state), "travel") is None, kind      # (1)
    rows = default_state._with_scene_choices(state, talk)
    assert not any(str(c.get("id", "")).startswith("road_") for c in rows), kind
    assert not any((c.get("intent") or {}).get("action") == "travel" for c in rows), kind
    monkeypatch.setattr(default_state, "_scene_resume_choices", lambda s: [])
    monkeypatch.setattr(intents, "legal_intents", lambda s: a_road)                      # (2)
    assert default_state._with_scene_choices(state, talk) == talk, kind
