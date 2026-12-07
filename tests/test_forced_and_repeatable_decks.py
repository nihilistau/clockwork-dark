"""
World events that force a scene, and decks that can deal again (v0.13.0, T3).

THE GAP. Two, both in the scene director's reach and neither expressible:

- A deck is dealt when a clock beat FORCES it (``forces_scene:`` on a beat,
  read back by ``clocks.forced_scenes``) or when its own ``when:`` holds. A
  story-declared world event -- the ``events:`` block of ``world_schedules``,
  on the calendar -- could not force anything: ``schedules._declared_event``
  dropped every key but text, rumour and cast. A raid on day 3 had no way to
  put its scene in front of the player.
- Every deck was one-shot. ``deck_played_<id>`` (and, for a forced deck,
  ``scene_played_<id>``) retire it for the rest of the run, so a scene that
  should happen on every arrest happened on the first one only.

WHAT THESE TESTS HOLD.

- A declared event may carry ``forces_scene: <deck or card id>``. It flows
  through the SAME ``clocks.forced_scenes`` path a clock beat uses: the deck
  is dealt, source ``forced``, on a day the event is active.
- A deck may declare ``repeatable: true``. It still deals once per RISING
  EDGE: after it is played it re-arms only once its trigger has been seen
  false (its ``when:`` fell, or no active world event forces it any more).
  The "has fallen" bit is the played flag itself, cleared through
  ``apply_effect`` -- so it is state, survives save/load, and does not depend
  on how the clock was cut between turns.
- A deck with no ``repeatable`` is exactly as one-shot as it was.
- A forced deck with its own ``when:`` waits for it (v0.17): the fair forced
  while the thief is in the Snuffs is neither dealt nor retired, deals once
  they reach Gallows Green, and an arrest on fair day deals the interrogation
  meanwhile. If the event lapses first, the fair is never dealt.
- A forced CARD keeps its chapter (v0.27.0 E2): it waits for its deck's own
  ``when:`` and never deals into a played deck; it keeps its authored place
  in the hand; a deal retires every card in it a clock beat names (listed in
  ``state.scene["retired"]``, never the forced card itself, which
  ``state.scene["forced_card"]`` names); the guard retires a promise left
  behind a played one-shot deck; ``abandon`` clears exactly those flags.
- The shipped deck stories deal byte-identically: a fixed director walk of
  the-long-con, wicked-garden and dev-story, recorded at b59a3ea (before this
  change), replays to the same hands and the same played flags.
- Validation: an event's ``forces_scene`` must name a deck or card, and a
  story with no decks declaring one is an error naming the schedules file;
  ``repeatable`` must be a bool.

Version: v0.1.0 [2026-09-25]
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Iterator

import pytest
import yaml

from engine.config import set_overlay
from engine.content import director
from engine.game import clock as clock_module
from engine.game.effects import apply_effect
from engine.game.state import GameState
from engine.world import law, schedules

from test_law_arrest import _file, _paths, _world


def _card(card_id: str) -> dict[str, Any]:
    return {
        "id": card_id,
        "required": True,
        "tags": ["sequence"],
        "title": card_id.replace("_", " ").title(),
        "text": "INTENT: a scene.",
        "beats": [{"id": f"{card_id}_go", "text": "It happens."}],
    }


def _deck(deck_id: str, *, when: Any = None, repeatable: Any = None) -> dict[str, Any]:
    doc: dict[str, Any] = {"id": deck_id, "draw": 1, "cards": [_card(f"{deck_id}_card")]}
    if when is not None:
        doc["when"] = when
    if repeatable is not None:
        doc["repeatable"] = repeatable
    return doc


DECKS = {
    # Forced by a declared event, one-shot.
    "raid": _deck("raid"),
    # Forced by a declared event on a cadence, repeatable.
    "market_brawl": _deck("market_brawl", repeatable=True),
    # Scheduled on custody, repeatable and one-shot.
    "the_cells": _deck("the_cells", when={"in_custody": True}, repeatable=True),
    "first_night_inside": _deck("first_night_inside", when={"in_custody": True}),
    # Forced by a declared event (the fair), but only where the fair IS and
    # only to a free thief: its own `when:` must hold before it deals (v0.17).
    # `event_active` too, because a deck with a `when:` is also SCHEDULED by
    # it: without it the green would deal the fair on any day.
    "fair_day": _deck(
        "fair_day",
        when={"all": [{"event_active": "hanging_fair"}, {"at_location": "gallows_green"},
                      {"in_custody": False}]},
    ),
}

EVENTS = {
    "events": {
        "the_raid": {
            "on_day": 3,
            "duration_days": 1,
            "text": "The watch kicks in doors along the quay.",
            "forces_scene": "raid",
        },
        "market_day": {
            "every_days": 2,
            "first_day": 2,
            "duration_days": 1,
            "text": "The market is loud and short-tempered.",
            "forces_scene": "market_brawl",
        },
        "the_raid_again": {
            "on_day": 5,
            "duration_days": 1,
            "text": "They come back for the ones they missed.",
            "forces_scene": "raid",
        },
        "hanging_fair": {
            "on_day": 3,
            "duration_days": 1,
            "location_id": "gallows_green",
            "text": "The gallows are dressed in bunting.",
            "forces_scene": "fair_day",
        },
    }
}


def _write_story(tmp_path: Path, decks: dict[str, Any], events: dict[str, Any]) -> dict[str, str]:
    paths = _paths(tmp_path)
    deck_dir = tmp_path / "scenes"
    deck_dir.mkdir(exist_ok=True)
    for deck_id, doc in decks.items():
        (deck_dir / f"{deck_id}.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    sched = tmp_path / "schedules.yaml"
    sched.write_text(yaml.safe_dump(events), encoding="utf-8")
    paths["decks"] = str(deck_dir)
    paths["world_schedules"] = str(sched)
    return paths


@pytest.fixture()
def story(tmp_path: Path) -> Iterator[Any]:
    """A factory: ``story("raid")`` installs a story shipping only those decks.

    One deck per test, rather than retiring the others by flag: retiring a
    repeatable deck by flag is exactly what ``rearm`` undoes once its trigger
    is false, so the only honest way to watch one deck is to ship one.
    """

    def install(*deck_ids: str) -> Path:
        decks = {d: DECKS[d] for d in deck_ids}
        set_overlay({"paths": _write_story(tmp_path, decks, EVENTS)})
        schedules._SCHEDULE_CACHE = None
        return tmp_path

    director._WARNED_FORCED = None
    try:
        yield install
    finally:
        schedules._SCHEDULE_CACHE = None
        director._WARNED_FORCED = None
        set_overlay(None)


def _turn(state: GameState) -> list[str]:
    """One turn's worth of director: open what is due, answer it through."""
    dealt = [r["result"]["deck_id"] for r in director.ensure_scene(state) if r["result"].get("ok")]
    guard = 0
    while director.active(state) and guard < 64:
        director.resolve(state, chosen=director.options(state)[0]["id"])
        guard += 1
    return dealt


def _to_day(state: GameState, day: int) -> None:
    while state.world_day < day:
        clock_module.advance_time(state, 24)


# -- declared events force a scene -----------------------------------------------


def test_a_declared_event_carries_its_forced_scene_into_the_world(story: Any) -> None:
    story("raid")
    state = _world([])
    _to_day(state, 3)
    event = next(e for e in state.world_events if e["event_id"] == "the_raid")
    assert event["payload"]["forces_scene"] == "raid"
    from engine.game import clocks

    assert "raid" in clocks.forced_scenes(state)


def test_a_declared_event_deals_its_deck_on_the_day_it_is_active(story: Any) -> None:
    story("raid")
    state = _world([])
    _to_day(state, 2)
    assert director.due(state) == ("", "", "")
    _to_day(state, 3)
    assert director.due(state) == ("raid", "", "forced")
    assert _turn(state) == ["raid"]
    assert _turn(state) == []


def test_a_one_shot_forced_deck_is_dealt_once_ever(story: Any) -> None:
    """``the_raid_again`` forces the same deck on day 5; a one-shot deck stays spent."""
    story("raid")
    state = _world([])
    dealt: list[str] = []
    for day in range(1, 8):
        _to_day(state, day)
        dealt += _turn(state)
    assert dealt == ["raid"]


def test_an_event_may_force_a_single_card(tmp_path: Path) -> None:
    events = {"events": {"the_raid": {"on_day": 2, "forces_scene": "raid_card"}}}
    set_overlay({"paths": _write_story(tmp_path, {"raid": _deck("raid")}, events)})
    schedules._SCHEDULE_CACHE = None
    try:
        state = _world([])
        _to_day(state, 2)
        assert director.due(state) == ("raid", "raid_card", "forced")
    finally:
        schedules._SCHEDULE_CACHE = None
        set_overlay(None)


def test_a_repeatable_forced_deck_deals_on_every_firing_of_its_event(story: Any) -> None:
    """Market day every other day: dealt on 2, 4 and 6 -- once each, never twice in a window."""
    story("market_brawl")
    state = _world([])
    dealt: list[tuple[int, str]] = []
    for day in range(1, 8):
        _to_day(state, day)
        for _ in range(3):  # three turns a day
            dealt += [(state.world_day, d) for d in _turn(state)]
            clock_module.advance_time(state, 2)
    assert dealt == [(2, "market_brawl"), (4, "market_brawl"), (6, "market_brawl")]


# -- a forced deck honours its own `when:` (v0.17) --------------------------------


def _scene_played(state: GameState, scene_id: str) -> bool:
    from engine.game import clocks

    return bool(state.flags.get(f"{clocks.SCENE_PLAYED_FLAG_PREFIX}{scene_id}"))


def test_a_forced_deck_waits_for_its_when_and_deals_once_it_holds(story: Any) -> None:
    """The fair is forced, but the thief is in the Snuffs: nothing is dealt,
    nothing is spent, and the promise stands. Walked to Gallows Green, it deals."""
    story("fair_day")
    state = _world([])
    state.location_id = "the_snuffs"
    _to_day(state, 3)
    from engine.game import clocks

    assert "fair_day" in clocks.forced_scenes(state)
    assert director.due(state) == ("", "", "")
    receipts = director.ensure_scene(state)
    assert receipts == [], receipts  # not "no cards were eligible"
    assert not state.flags.get(director._played_flag("fair_day"))
    assert not _scene_played(state, "fair_day"), "retired without being dealt"
    assert "fair_day" in clocks.forced_scenes(state)

    state.location_id = "gallows_green"
    assert director.due(state) == ("fair_day", "", "forced")
    assert _turn(state) == ["fair_day"]
    assert _scene_played(state, "fair_day")
    assert _turn(state) == []


def test_other_due_decks_deal_while_a_forced_deck_waits(story: Any) -> None:
    """An arrest on fair day deals the interrogation, not the fair: the fair
    wants a free thief on the green, and a forced promise it cannot yet keep
    must not hold the turn from a deck that can deal."""
    story("fair_day", "the_cells")
    state = _world([])
    state.location_id = "gallows_green"
    _to_day(state, 3)
    _arrest(state)
    state.location_id = "gallows_green"  # arrested on the green itself
    assert _turn(state) == ["the_cells"]
    assert not _scene_played(state, "fair_day")
    _release(state)
    state.location_id = "gallows_green"
    assert _turn(state) == ["fair_day"]


def test_a_forced_deck_whose_when_never_held_is_simply_not_dealt(story: Any) -> None:
    """The event lapses with the thief elsewhere the whole day: the fair is
    never dealt, and nothing about it is left pending once the row expires."""
    story("fair_day")
    state = _world([])
    state.location_id = "the_snuffs"
    dealt: list[str] = []
    for day in range(1, 6):
        _to_day(state, day)
        dealt += _turn(state)
    from engine.game import clocks

    assert dealt == []
    assert "fair_day" not in clocks.forced_scenes(state)
    state.location_id = "gallows_green"
    assert _turn(state) == []


# -- repeatable decks deal once per rising edge ---------------------------------


def _arrest(state: GameState) -> None:
    _file(state, "fencing", 1)
    assert apply_effect(state, {"type": "arrest"})["ok"]


def _release(state: GameState) -> None:
    out = apply_effect(state, {"type": "release"})
    assert out["ok"], out


def test_a_repeatable_deck_deals_on_each_arrest_and_not_while_held(story: Any) -> None:
    story("the_cells")
    state = _world([])
    assert _turn(state) == []
    _arrest(state)
    assert _turn(state) == ["the_cells"]
    assert _turn(state) == [], "dealt again while still held"
    clock_module.advance_time(state, 24)
    assert _turn(state) == [], "dealt again while still held, a day on"
    _release(state)
    assert _turn(state) == []
    _arrest(state)
    assert _turn(state) == ["the_cells"], "the second arrest did not re-deal"
    assert _turn(state) == []


def test_a_repeatable_deal_held_behind_an_open_job_deals_when_the_job_closes(
    story: Any,
) -> None:
    """A burglary owns the turn (`ensure_scene`), so a deal due during it
    waits -- and is not lost: the second arrest's rising edge is still owed
    when the job ends."""
    story("the_cells")
    state = _world([])
    _arrest(state)
    assert _turn(state) == ["the_cells"]
    _release(state)
    assert _turn(state) == []
    state.jobs = {"active": {"id": "job_1", "stage": "inside"}}
    _arrest(state)
    assert _turn(state) == [], "dealt over an open job"
    state.jobs = {}
    assert _turn(state) == ["the_cells"], "the held deal was lost with the job"
    assert _turn(state) == []


def test_a_repeatable_deck_forced_by_a_card_id_rearms_and_redeals(tmp_path: Path) -> None:
    """An event forcing one CARD of a repeatable deck (`scene_played_<card>`
    as well as the deck's flag) re-arms when the event lapses."""
    events = {"events": {"market_day": {
        "every_days": 2, "first_day": 2, "duration_days": 1,
        "text": "The market is loud.", "forces_scene": "market_brawl_card",
    }}}
    set_overlay({"paths": _write_story(
        tmp_path, {"market_brawl": DECKS["market_brawl"]}, events)})
    schedules._SCHEDULE_CACHE = None
    try:
        state = _world([])
        dealt: list[tuple[int, str]] = []
        for day in range(1, 8):
            _to_day(state, day)
            for _ in range(3):
                dealt += [(state.world_day, d) for d in _turn(state)]
                clock_module.advance_time(state, 2)
        assert dealt == [(2, "market_brawl"), (4, "market_brawl"), (6, "market_brawl")]
    finally:
        schedules._SCHEDULE_CACHE = None
        set_overlay(None)


def test_a_one_shot_deck_on_the_same_gate_deals_once(story: Any) -> None:
    story("first_night_inside")
    state = _world([])
    dealt: list[str] = []
    for _ in range(2):
        _arrest(state)
        dealt += _turn(state) + _turn(state)
        _release(state)
        dealt += _turn(state)
    assert dealt == ["first_night_inside"]


def test_the_fall_is_state_written_through_an_effect_and_survives_a_save(
    story: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    story("the_cells")
    state = _world([])
    _arrest(state)
    assert _turn(state) == ["the_cells"]
    _release(state)

    import engine.game.effects as effects_module

    seen: list[dict[str, Any]] = []
    real = effects_module.apply_effect

    def spy(s: GameState, effect: dict[str, Any], *a: Any, **k: Any) -> dict[str, Any]:
        seen.append(dict(effect))
        return real(s, effect, *a, **k)

    monkeypatch.setattr(effects_module, "apply_effect", spy)
    assert _turn(state) == []
    monkeypatch.undo()
    assert {"type": "flag", "flag": director._played_flag("the_cells"), "value": False} in seen

    restored = GameState.from_dict(json.loads(json.dumps(state.to_save_dict())))
    _arrest(restored)
    assert _turn(restored) == ["the_cells"]


def test_repeatable_dealing_does_not_depend_on_how_the_clock_was_cut(story: Any) -> None:
    """Edges are read at the turn, where a deal can happen; the hours between are one fact."""
    story("the_cells")

    def run(chunks: int) -> list[tuple[int, str]]:
        state = _world([])
        log: list[tuple[int, str]] = []
        for step in range(12):
            # Hunger is not what is under test, and a death in the cells is a
            # release of its own (on its own clock): keep the thief fed.
            state.stats.hp = state.stats.max_hp
            if step in (1, 6):
                _arrest(state)
            # Twelve-hour turns can serve a short sentence on their own, so
            # the release is only written where the cell still holds.
            if step in (4, 9) and law.in_custody(state):
                _release(state)
            log += [(state.world_day, d) for d in _turn(state)]
            for _ in range(chunks):
                clock_module.advance_time(state, 12 / chunks)
        return log

    one = run(1)
    assert one == run(4) == run(12)
    assert [d for _, d in one].count("the_cells") == 2


# -- the shipped deck stories are unchanged --------------------------------------


#: Where a story's walk stands, when its one deck is not dealt at the entry.
#: HUE & CRY's initiation is dealt in the Snuffs (v0.16), not on the quay.
_WALK_FROM = {"hue-and-cry": "the_snuffs"}

#: Walks kept fed. Left standing forty eight-hour turns, HUE & CRY's walk
#: starved to 0 hp by its third day -- recorded in its digest, and nothing to
#: do with dealing. Fed at each step (hunger set to 0), it records the deal
#: alone. The other walks were recorded unfed and stay as recorded. (The
#: "Death rules missing" line it logged until v0.17 was not starvation: every
#: advance_time asks for death.yaml, which HUE & CRY ships since v0.17.)
_WALK_FED = {"hue-and-cry"}

#: Arrests and releases at fixed steps (``arrest`` / ``release`` effects, before
#: the step's deal). HUE & CRY's interrogation (v0.16 T5) is the first shipped
#: REPEATABLE deck -- dealt by `in_custody: true` on every stay -- so its walk
#: is taken to the cells twice, and the record holds both deals and the
#: re-arm between them (the `deck_played_interrogation` False write).
_WALK_CUSTODY = {"hue-and-cry": {4: "arrest", 6: "release", 9: "arrest", 11: "release"}}


def _walk(slug: str, winds: dict[int, list[tuple[str, float]]]) -> dict[str, Any]:
    """A fixed director walk: a turn every eight hours, first answer every time."""
    from engine.game import clocks
    from engine.game.procgen import new_game_state
    from engine.games import registry

    registry.activate(slug)
    try:
        state = new_game_state(
            seed=7, location_id=_WALK_FROM.get(slug) or registry.get(slug).entry_location
        )
        log: list[Any] = []
        for step in range(40):
            if slug in _WALK_FED:
                state.hunger = 0.0
            for name, by in winds.get(step, []):
                clocks.advance(state, name, by)
            clocks.resolve(state)
            custody = (_WALK_CUSTODY.get(slug) or {}).get(step)
            if custody:
                assert apply_effect(state, {"type": custody})["ok"], (slug, step, custody)
            for receipt in director.ensure_scene(state):
                result = receipt["result"]
                log.append([step, state.world_day, result.get("deck_id"), result.get("source"),
                            result.get("card_ids"), result.get("ok")])
            guard = 0
            while director.active(state) and guard < 64:
                director.resolve(state, chosen=director.options(state)[0]["id"])
                guard += 1
            clock_module.advance_time(state, 8)
        # Every played-flag WRITE, falsy values included: a re-arm that
        # cleared a shipped deck's flag would show here as a `False`.
        flags = sorted(
            [k, v] for k, v in state.flags.items()
            if k.startswith((director.PLAYED_FLAG_PREFIX, "scene_played_"))
        )
        return {"log": log, "flags": flags}
    finally:
        registry.deactivate()


#: The first three recorded at b59a3ea, before repeatable decks and
#: event-forced scenes existed; later rows say when they were recorded.
#: (slug, clock winds, dealt deck sequence, sha256 of the full walk).
SHIPPED_WALKS = [
    (
        "wicked-garden",
        {},
        ["day_00_prologue", "day_01_guest", "day_02_laws", "day_03_heat",
         "day_04_ashen", "day_05_labyrinth", "thorn_labyrinth", "day_05_heart",
         "day_06_roots", "day_07_reckoning", "day_08_mirrors", "day_09_finale",
         "the_garden_keeps_you"],
        # RE-RECORDED at v0.27.0 T1, and why: the chapters follow played flags
        # and end with a night (`on_finish`), so the walk's 8-hour steps no
        # longer decide when each is dealt. The deck sequence is unchanged; the
        # rest of the record (each deal's day, its hand) is the night's.
        # RE-RECORDED at v0.27.0 T2, and why: a clock's card is retired by its
        # chapter's deal and waits for its deck, so `day_09_finale` is dealt
        # once. (Until T2 it was dealt twice: F5b's forced card came due after
        # the scheduled deal and was re-dealt as a one-card hand.) Day 8's and
        # day 9's deals now write `scene_played_` for the four clock cards.
        # RE-RECORDED at v0.27.0 T3: three discharge cards open days 1, 3 and 4
        # (`D1_00_dawn_keeps_its_word`, `D3_00_three_nights_kept`,
        # `D4_00_the_service_rendered`). The deck sequence is unchanged.
        # RE-RECORDED at v0.27.0 T5: day 5 splits around the labyrinth; the slots are events.
        # The interior (`thorn_labyrinth`) and the day's second half (`day_05_heart`) are now
        # dealt between `day_05_labyrinth` and `day_06_roots`, each on its predecessor's flag.
        # RE-RECORDED at v0.27.0 T6: the finale ends at the threshold and no longer locks; F4
        # and F6 are gone. The walk never leaves the Garden's entry, so no ground's door is
        # dealt, and the backstop `the_garden_keeps_you` is dealt on day 12 and locks E4e.
        "38431bb38ef58676816121c6859acb1149bb499c8f2978bb068316e920578369",
    ),
    (
        "the-long-con",
        {3: [("the_frame", 10.0)]},
        ["o1_the_retainer", "the_interview", "ti_02_what_you_give_him", "ti_04_he_lets_you_out"],
        # RE-RECORDED at v0.29.0 T5: the walk stands in the office from 15:00 with Delphine in the client
        # chair, so the retainer (`o1_the_retainer`, repeatable) is dealt on its first step and its first
        # beat seals it; the interview is dealt as before when the frame fills.
        # RE-RECORDED at v0.29.0 T6: the interview is five decks keyed on clock_beat_frame_full (T7 adds the
        # locks); the frame no longer resets. The wound frame forces `the_interview` (`TI_01`), `TI_02` is dealt on
        # `ti_small_room_done` and answered by its first beat, and the frame still holding (>= 3, the gate
        # until T7) deals `TI_03`; `TI_04` and `AR1` are not reached by this walk.
        # RE-RECORDED at v0.29.0 T7: `the_frame_holds` reads `inside` (the cold room opened) beside a full frame,
        # so on this walk, which never opens the cold room, the ending is not eligible and the interview lets the
        # detective out (`TI_04`, the frame -1, `ruse_let_you_walk`) instead of dealing `TI_03`.
        "61f82f5520ed577db10b1fb788ca936e8c0c69d597e07774a5d1c358141c8fe5",
    ),
    ("dev-story", {}, [], "82dfe7a6e57ac5fb42c513213580018f7ebf23a5e7d5dcfe9b312774785d8a96"),
    # Recorded at v0.16 T4 (fix round 1), when HUE & CRY gained its first
    # deck: the initiation, dealt once in the Snuffs on the first turn Gannet
    # holds court (18:00-04:00). Walked from the Snuffs, fed (`_WALK_FED`).
    # RE-RECORDED at v0.16 T5, and why: the interrogation joined it -- the
    # first shipped repeatable deck -- and a walk that is never arrested
    # would pin nothing of it (its digest came out unchanged). The walk is
    # now taken to the cells twice (`_WALK_CUSTODY`): the initiation, then
    # the interrogation on each arrest, re-armed by the release between.
    # RE-RECORDED at v0.16 T7, and why: the Lantern House front desk joined
    # (lantern_house_desk.yaml, repeatable). The first stay (steps 4-6) holds
    # the thief through the Magpie's small hours, so the release at step 6
    # leaves a free thief in the Lantern House with an alibi earned: the
    # desk deals D1_the_alibi, the walk's first answer presents it, and the
    # second stay's hand has no Q4 (the alibi was closed at the desk). The
    # desk's played flag is re-armed once its `when:` falls. The same run
    # twice gave the same digest.
    ("hue-and-cry", {}, ["initiation", "interrogation", "lantern_house_desk", "interrogation"],
     "83e47fb3974971b797898c1b9b26b7df91ddfb08afc51ba6730327b074b718ae"),
]


@pytest.mark.parametrize("slug,winds,decks,digest", SHIPPED_WALKS, ids=[w[0] for w in SHIPPED_WALKS])
def test_shipped_deck_stories_deal_as_recorded(
    slug: str, winds: dict[int, list[tuple[str, float]]], decks: Any, digest: Any
) -> None:
    walk = _walk(slug, winds)
    if decks is not None:
        assert [row[2] for row in walk["log"]] == decks
    encoded = json.dumps(walk, sort_keys=True).encode("utf-8")
    assert hashlib.sha256(encoded).hexdigest() == digest


#: The shipped decks that opt in to `repeatable`, and nothing else. Until
#: v0.16 this set was empty and the test asserted that nothing shipped opted
#: in. HUE & CRY's interrogation (v0.16 T5) is the first: dealt on every
#: arrest, which is exactly the case the key was built for (v0.13). Its walk
#: in SHIPPED_WALKS covers two deals and the re-arm between them; every other
#: story still declares neither key, so their walks stay byte-identical.
#: v0.16 T7 adds the second: HUE & CRY's Lantern House front desk (the
#: alibi and the accusation), dealt on each visit that finds something to
#: offer. The same walk now deals it once, after the first release.
#: v0.17 T3 (review round 1): the Hanging Fair re-deals on each return to the
#: Green while it is on, so a door card come due since the last visit is met.
SHIPPED_REPEATABLE = {("hue-and-cry", "interrogation"), ("hue-and-cry", "lantern_house_desk"),
                      ("hue-and-cry", "fair_day"),
                      # v0.17 T6: Guildmaster's door and Partners' first half.
                      ("hue-and-cry", "porters_hall"), ("hue-and-cry", "the_confrontation"),
                      # v0.17 T8 fix round 1: Partners' door after the fair.
                      ("hue-and-cry", "the_last_job"),
                      # v0.23.0 T17: READ RECEIPTS' life-event moments come round again (a boiler goes more than once).
                      ("read-receipts", "boiler"), ("read-receipts", "parcel"),
                      # v0.24.0 T2: the four remaining life-event decks.
                      ("read-receipts", "neighbour_party"), ("read-receipts", "lift_out"),
                      ("read-receipts", "family_visit"), ("read-receipts", "wedding_invite"),
                      # v0.25.0 T6: the flagship's first three door decks (§4.3).
                      ("clockwork-dark", "the_morning_firing"), ("clockwork-dark", "the_count_kept"),
                      ("clockwork-dark", "the_muster_roll"),
                      # v0.25.0 T7: the price and the join (the stopped wheel is forced once, not repeatable).
                      ("clockwork-dark", "the_price"), ("clockwork-dark", "the_join"),
                      # v0.25.0 T8: the seven critical-path decks (the press is forced once, not repeatable).
                      ("clockwork-dark", "the_bakehouse"), ("clockwork-dark", "nessas_drawings"),
                      ("clockwork-dark", "the_naming"), ("clockwork-dark", "the_village_meeting"),
                      ("clockwork-dark", "the_levy_table"), ("clockwork-dark", "the_ninth_pin"),
                      ("clockwork-dark", "the_inward_road"),
                      # v0.27.0 T6: the Garden's first three grounds' doors (§4.2; the backstop is not).
                      ("wicked-garden", "the_gate_at_dawn"), ("wicked-garden", "the_throne"),
                      ("wicked-garden", "the_soft_hours"),
                      # v0.27.0 T7: the other five grounds' doors (§4.2) and the four court visits (§5.5).
                      ("wicked-garden", "the_deep"), ("wicked-garden", "the_spindle"),
                      ("wicked-garden", "the_pools"), ("wicked-garden", "the_glade"),
                      ("wicked-garden", "the_ledger"), ("wicked-garden", "the_night_market"),
                      ("wicked-garden", "the_aviary"), ("wicked-garden", "lior_at_the_water"),
                      ("wicked-garden", "the_gate_watch")}
#: v0.28.0 T5: NEON CITY's Act I-II decks, every one but f1_forty_seconds (one card a deck, spec §4.4: a card
#: answered or declined is offered again once its condition falls and rises).
SHIPPED_REPEATABLE |= {("neon-city", deck) for deck in (
                       "a1_ask_the_yard", "a2_the_north_face", "a3_tell_ines", "b2_the_trial",
                       "b3_the_second_protocol", "c1_his_last_route", "c2_the_dead_drop",
                       "c3_who_gets_the_manifest", "d1_deliver_to_the_line", "f2_lyra_reads_it",
                       "f3_frankie_reads_it", "h1_the_registry", "h2_read_it", "k1_hear_the_terms",
                       "k2_the_arrangement", "m1_the_ten_seconds", "m2_a_name_off_a_list", "m3_the_favour_named",
                       "n2_test_the_paper", "o1_the_quiet_floor_commission", "o2_the_beta_commission",
                       "o4_the_house_commission", "o5_the_wire_commission", "o6_the_long_quiet_commission",
                       "p1_authenticate", "p2_return_or_resell", "r1_the_angle_nobody_stood_at",
                       "s1_drink_where_he_drinks", "s2_the_mast_reads_faces", "s3_the_care_plan",
                       "t1_say_the_number", "t2_the_rehearsal", "t3_the_window", "w1_on_account",
                       "x1_plan_it_in_a_bar", "x3_the_proxy", "x4_lyra_in_person", "y1_the_crane_shift",
                       "y2_haul_the_chassis", "y3_choose_the_buyer", "z1_the_errand", "z2_paid_in_a_door",
                       "z3_the_intake_office")}
#: v0.28.0 T6: NEON CITY's Act III decks that can be declined or answered again; the appointment's two
#: (ap1_the_minute, ap2_wherever_you_stand) are dealt once and carry no key.
SHIPPED_REPEATABLE |= {("neon-city", deck) for deck in (
                       "b1_the_review_desk", "g1_the_mast", "g2_show_the_paper", "l1_the_doors",
                       "o3_the_standing_order_commission", "v1_the_manifest_feed", "v2_bring_him_the_answer",
                       "x2_hands_on_the_winch")}
#: v0.28.0 T7: the closed counter, dealt again to a runner burned before they return to Mira (the pen,
#: c9_the_pen, is dealt once and carries no key).
SHIPPED_REPEATABLE |= {("neon-city", "z0_the_closed_counter")}
#: v0.29.0 T5: THE LONG CON's Acts I-II (spec §4.4, Revision 1 C2): every card that offers `not_yet`, or whose
#: failed check leaves its stage waiting, is dealt again on the next visit in its person's hours.
SHIPPED_REPEATABLE |= {("the-long-con", deck) for deck in (
                       "o1_the_retainer", "l1_the_morgue", "c1_who_dresses_a_man", "h1_pells_price",
                       "h2_over_sarns_shoulder", "s1_sarns_table", "d2_the_hyphen", "d3_the_report",
                       "c2_an_alibi", "r1_the_third_drawer")}
#: v0.29.0 T7: THE LONG CON's four menu doors (spec §4.3, Revision 1 C2): a "Not yet" keeps the door, dealt again
#: on the next visit in its person's hours, until any ending locks.
SHIPPED_REPEATABLE |= {("the-long-con", deck) for deck in (
                       "x1_a_public_corridor", "x2_the_fourth_page", "x3_sarns_arithmetic", "x4_the_second_envelope")}


def test_only_the_shipped_repeatable_decks_opt_in() -> None:
    """Byte-identical by construction for every other story: nothing else
    shipped declares either key (HUE & CRY's six, READ RECEIPTS' six life-event moments: two since v0.23.0 T17, four since v0.24.0 T2,
    which only a story with `paths.social` can ever deal, and since v0.25.0 the flagship's decks, §4.3: every one
    repeatable but the_stopped_wheel, forced once by `the_last_hour`, and the_press, forced once by the levy clock)."""
    root = Path(__file__).resolve().parents[1] / "games"
    opted: set[tuple[str, str]] = set()
    for path in root.glob("*/data/**/*.yaml"):
        # A DECK's `repeatable` is a top-level key of its file. Read as YAML
        # rather than grepped: since v0.15 a thread TEMPLATE may declare its
        # own `repeatable` (HUE & CRY's fence credit, threads.yaml), nested
        # under `templates:`, which is not a deck opting in.
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        if isinstance(doc, dict) and "repeatable" in doc:
            assert doc["repeatable"] is True, path
            assert path.parent.name == "scenes", path
            opted.add((path.relative_to(root).parts[0], path.stem))
    assert opted == SHIPPED_REPEATABLE
    # An event that forces a scene: HUE & CRY's Hanging Fair (v0.17 T3), the
    # flagship's last hour (v0.25.0 T7, plan decision 15), NEON CITY's backstop
    # (v0.28.0 T3, spec §4.3), THE LONG CON's inquest (v0.29.0 T3, spec §5.8),
    # and nothing in any other story.
    forcing: set[tuple[str, str, str]] = set()
    for path in root.glob("*/data/world/schedules.yaml"):
        doc = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for event_id, spec in (doc.get("events") or {}).items():
            if "forces_scene" in (spec or {}):
                forcing.add((path.relative_to(root).parts[0], str(event_id),
                             str(spec["forces_scene"])))
    assert forcing == {("hue-and-cry", "hanging_fair", "fair_day"),
                       ("clockwork-dark", "the_last_hour", "the_stopped_wheel"),
                       ("neon-city", "the_count_closes", "n9_eleven_weeks"),
                       ("the-long-con", "the_inquest", "z9_the_inquest")}


# -- validation ------------------------------------------------------------------


def _issues(tmp_path: Path, decks: dict[str, Any], events: dict[str, Any]) -> list[str]:
    from engine.games import registry, validation

    manifest = registry.get("dev-story")
    paths = dict(manifest.paths)
    # dev-story's own clock forces one of its own cards; with its decks swapped
    # out that promise would be reported too and drown the one under test.
    paths.pop("clocks", None)
    story_paths = _write_story(tmp_path, decks, events)
    if decks:
        paths["decks"] = story_paths["decks"]
    else:
        paths.pop("decks", None)
    paths["world_schedules"] = story_paths["world_schedules"]
    patched = type(manifest)(**{**manifest.__dict__, "paths": paths})
    return [
        f"{i.source}|{i.ref_id}|{i.message}"
        for i in validation.errors_only(validation.validate_story(patched))
    ]


def test_an_event_forcing_a_scene_that_does_not_exist_is_an_error(tmp_path: Path) -> None:
    events = {"events": {"the_raid": {"on_day": 3, "forces_scene": "no_such_deck"}}}
    issues = _issues(tmp_path, {"raid": _deck("raid")}, events)
    hits = [i for i in issues if "no_such_deck" in i]
    assert hits and "schedules.yaml" in hits[0], issues


def test_an_event_forcing_a_scene_in_a_story_with_no_decks_is_an_error(tmp_path: Path) -> None:
    events = {"events": {"the_raid": {"on_day": 3, "forces_scene": "raid"}}}
    issues = _issues(tmp_path, {}, events)
    hits = [i for i in issues if "ships no decks" in i]
    assert hits and "schedules.yaml" in hits[0], issues


def test_an_event_forcing_a_real_deck_or_card_is_clean(tmp_path: Path) -> None:
    events = {"events": {
        "a": {"on_day": 3, "forces_scene": "raid"},
        "b": {"on_day": 4, "forces_scene": "raid_card"},
    }}
    issues = _issues(tmp_path, {"raid": _deck("raid", repeatable=True)}, events)
    assert not [i for i in issues if "forces_scene" in i or "repeatable" in i], issues


def test_repeatable_must_be_a_bool(tmp_path: Path) -> None:
    issues = _issues(tmp_path, {"raid": _deck("raid", repeatable="yes")}, {"events": {}})
    assert [i for i in issues if "repeatable" in i], issues


# -- event ids in conditions name declared events (v0.17 T3, review round 1) --


def test_an_event_predicate_naming_no_declared_event_is_an_error(tmp_path: Path) -> None:
    """A typo in `event_active` / `held_before_event` / `event_seen` is false
    forever and silently: the validator names it."""
    events = {"events": {"hanging_fair": {"on_day": 3, "forces_scene": "fair"}}}
    decks = {"fair": _deck("fair", when={"all": [{"event_active": "hanging_fiar"},
                                                 {"held_before_event": "hanging_fair"}]})}
    issues = _issues(tmp_path, decks, events)
    hits = [i for i in issues if "hanging_fiar" in i]
    assert hits and "fair.yaml" in hits[0], issues
    assert not [i for i in issues if "'hanging_fair'" in i], issues


def test_an_event_predicate_naming_a_declared_event_is_clean(tmp_path: Path) -> None:
    events = {"events": {"hanging_fair": {"on_day": 3, "forces_scene": "fair"}}}
    decks = {"fair": _deck("fair", when={"all": [{"event_active": "hanging_fair"},
                                                 {"event_seen": ["hanging_fair"]},
                                                 {"held_before_event": "hanging_fair"}]})}
    issues = _issues(tmp_path, decks, events)
    assert not [i for i in issues if "event" in i.split("|")[-1] and "declare" in i], issues


# -- the re-arm trigger, by the kind of row that forces (T3 review round 2) -----


def _one_story(tmp_path: Path, decks: dict[str, Any], events: dict[str, Any]) -> None:
    set_overlay({"paths": _write_story(tmp_path, decks, events)})
    schedules._SCHEDULE_CACHE = None
    director._WARNED_FORCED = None


def _clear_story() -> None:
    schedules._SCHEDULE_CACHE = None
    director._WARNED_FORCED = None
    set_overlay(None)


def test_a_card_forced_repeatable_deck_is_dealt_once_per_event(tmp_path: Path) -> None:
    """The reviewer's probe, under v0.27.0 E2's rule: a repeatable deck with
    one of its CARDS forced by an event. A forced card waits for its deck's
    own `when:` (it ignored it before v0.27.0), so nothing deals while the
    `when:` is false; once it holds the card deals in its deck's hand, forced,
    and while the event stands the deck stays spent -- one deal, not one a
    turn, though the `when:` keeps holding."""
    deck = _deck("brawl", when={"flag": "crowd_gathered"}, repeatable=True)
    events = {"events": {"market_day": {"on_day": 2, "duration_days": 1,
                                        "forces_scene": "brawl_card"}}}
    _one_story(tmp_path, {"brawl": deck}, events)
    try:
        state = _world([])
        _to_day(state, 2)
        dealt = []
        for _ in range(2):
            dealt += _turn(state)
            clock_module.advance_time(state, 1)
        assert dealt == [], dealt
        apply_effect(state, {"type": "flag", "flag": "crowd_gathered", "value": True})
        assert director.due(state) == ("brawl", "brawl_card", "forced")
        for _ in range(4):
            dealt += _turn(state)
            clock_module.advance_time(state, 1)
        assert dealt == ["brawl"], dealt
    finally:
        _clear_story()


def test_a_deck_forced_repeatable_deck_with_a_when_re_arms_on_its_when(tmp_path: Path) -> None:
    """The fair's shape: forced as a DECK by a declared event and gated on its
    own `when:`. Walking off the green (the `when:` falls) re-arms it while
    the event still stands; coming back deals it again, once."""
    deck = _deck("fair", when={"all": [{"event_active": "the_fair"}, {"flag": "on_green"}]},
                 repeatable=True)
    events = {"events": {"the_fair": {"on_day": 2, "duration_days": 2, "forces_scene": "fair"}}}
    _one_story(tmp_path, {"fair": deck}, events)
    try:
        state = _world([])
        _to_day(state, 2)
        dealt = []
        for on_green in (True, True, False, True, True):
            apply_effect(state, {"type": "flag", "flag": "on_green", "value": on_green})
            dealt += _turn(state)
        assert dealt == ["fair", "fair"], dealt
    finally:
        _clear_story()


def test_a_clock_forced_repeatable_deck_never_re_arms(tmp_path: Path) -> None:
    """A clock beat's row is permanent, so a deck it forces is its promise
    kept once -- `when:` or no `when:` (rearm's docstring)."""
    deck = _deck("omen", when={"flag": "on_green"}, repeatable=True)
    _one_story(tmp_path, {"omen": deck}, {"events": {}})
    try:
        state = _world([])
        state.world_events.append({"event_id": "clock_beat_omen", "forces_scene": "omen"})
        dealt = []
        for on_green in (True, True, False, True, False, True):
            apply_effect(state, {"type": "flag", "flag": "on_green", "value": on_green})
            dealt += _turn(state)
        assert dealt == ["omen"], dealt
    finally:
        _clear_story()


# -- a forced card keeps its chapter (v0.27.0 E2, spec §6.2) ---------------------------------------
#
# The Garden's four clock beats name CARDS of day 8 and day 9. A card a clock may force is retired
# by its chapter's deal (filled or not), a forced card waits for its deck's own `when:` and never
# deals into a played deck, the guard retires a promise a v0.26.0 save left pending behind a played
# chapter, and `abandon` clears exactly what the deal wrote.


def _garden_state() -> Any:
    from engine.game.procgen import new_game_state
    from engine.games import registry

    registry.activate("wicked-garden")
    return new_game_state(seed=7, location_id=registry.get("wicked-garden").entry_location)


def _play_flags_through(state: Any, last: str) -> None:
    """Mark the chapters before ``last`` played, through the one writer (a test bridge, stated)."""
    from engine.game.effects import apply_effect

    order = ["day_00_prologue", "day_01_guest", "day_02_laws", "day_03_heat", "day_04_ashen",
             "day_05_labyrinth", "day_06_roots", "day_07_reckoning", "day_08_mirrors",
             "day_09_finale"]
    for deck_id in order[: order.index(last)]:
        apply_effect(state, {"type": "flag", "flag": f"deck_played_{deck_id}", "value": True})


def test_a_clock_card_filled_early_waits_for_its_chapter_and_is_dealt_in_order() -> None:
    from engine.content import director
    from engine.game import clocks
    from engine.game.clock import advance_time
    from engine.game.effects import apply_effect
    from engine.games import registry

    try:
        state = _garden_state()
        _play_flags_through(state, "day_05_labyrinth")
        apply_effect(state, {"type": "value", "name": "sophia_break", "set": 5, "why": "test"})
        advance_time(state, 1)
        assert "D8_06b_sophia_unmasked" in clocks.forced_scenes(state)
        receipts = director.ensure_scene(state)
        assert not receipts or receipts[0]["args"]["deck_id"] != "day_08_mirrors", receipts
        director.end(state)
        _play_flags_through(state, "day_08_mirrors")
        receipts = director.ensure_scene(state)
        assert receipts[0]["args"]["deck_id"] == "day_08_mirrors"
        assert state.scene["card_ids"][0] == "D8_01_summons"          # authored order (I8)
        assert "D8_06b_sophia_unmasked" in state.scene["card_ids"]
        assert "D8_06b_sophia_unmasked" not in clocks.forced_scenes(state)
        # The forced card's promise is kept by begin's `source == "forced"` branch, never listed in
        # `retired`; the other two clock cards are retired by the deal (plan review I5).
        assert state.scene["source"] == "forced"
        assert state.scene["forced_card"] == "D8_06b_sophia_unmasked"
        assert {"D8_06_briar_threshold", "D8_06c_ashen_collects"} <= set(state.scene["retired"])
        assert "D8_06b_sophia_unmasked" not in state.scene["retired"]
    finally:
        registry.deactivate()


def test_a_clock_that_fills_after_its_chapter_forces_nothing() -> None:
    from engine.content import director
    from engine.game import clocks
    from engine.game.clock import advance_time
    from engine.game.effects import apply_effect
    from engine.games import registry

    try:
        state = _garden_state()
        _play_flags_through(state, "day_08_mirrors")
        director.ensure_scene(state)          # day 8 dealt: its three clock cards retired
        director.end(state)
        apply_effect(state, {"type": "value", "name": "sophia_break", "set": 5, "why": "test"})
        advance_time(state, 1)
        assert clocks.forced_scenes(state) == []
    finally:
        registry.deactivate()


def test_a_lost_day_eight_is_not_dealt_its_card_alone_again(caplog) -> None:
    from engine.content import director
    from engine.game import clocks
    from engine.game.clock import advance_time
    from engine.game.effects import apply_effect
    from engine.games import registry

    director._WARNED_FORCED = None     # warn-once state outlives a test in a worker (plan review Minor 5)
    try:
        state = _garden_state()
        apply_effect(state, {"type": "flag", "flag": "deck_played_day_08_mirrors", "value": True})
        apply_effect(state, {"type": "value", "name": "sophia_break", "set": 5, "why": "test"})
        advance_time(state, 1)
        receipts = director.ensure_scene(state)
        assert all(r["args"]["deck_id"] != "day_08_mirrors" for r in receipts)
        assert "D8_06b_sophia_unmasked" not in clocks.forced_scenes(state)
        assert "retired" in caplog.text
    finally:
        registry.deactivate()


def test_abandon_clears_the_promises_the_deal_retired() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_state()
        _play_flags_through(state, "day_08_mirrors")
        director.ensure_scene(state)
        retired = list(state.scene["retired"])
        assert director.abandon(state) == "unspent"
        assert not any(state.flags.get(f"scene_played_{c}") for c in retired)
    finally:
        registry.deactivate()


def test_abandon_on_a_forced_deal_clears_the_forced_card_not_the_first_card() -> None:
    """Authored order puts D8_01 first, so `card_ids[0]` is not the forced card (plan review Minor 4)."""
    from engine.content import director
    from engine.game import clocks
    from engine.game.clock import advance_time
    from engine.game.effects import apply_effect
    from engine.games import registry

    try:
        state = _garden_state()
        _play_flags_through(state, "day_08_mirrors")
        apply_effect(state, {"type": "value", "name": "sophia_break", "set": 5, "why": "test"})
        advance_time(state, 1)
        director.ensure_scene(state)
        assert state.scene["source"] == "forced" and state.scene["card_ids"][0] == "D8_01_summons"
        retired = list(state.scene["retired"])
        assert director.abandon(state) == "unspent"
        assert not state.flags.get("scene_played_D8_06b_sophia_unmasked")
        assert "D8_06b_sophia_unmasked" in clocks.forced_scenes(state)      # the promise is pending again
        assert not any(state.flags.get(f"scene_played_{c}") for c in retired)
    finally:
        registry.deactivate()


def test_the_setpieces_read_their_clocks_in_the_hand() -> None:
    from engine.content import director
    from engine.game.effects import apply_effect
    from engine.games import registry

    try:
        state = _garden_state()
        _play_flags_through(state, "day_08_mirrors")
        director.ensure_scene(state)
        apply_effect(state, {"type": "value", "name": "sophia_break", "set": 5, "why": "test"})
        while director.current_card(state).id != "D8_06b_sophia_unmasked":
            director.resolve(state, chosen=director.options(state)[0]["id"])
        receipt = director.resolve(state, chosen="hold_still_and_witness")
        assert receipt["beats"][0]["passed"] is True, receipt
    finally:
        registry.deactivate()


def _hand_at(last: str, card_id: str, *, deck_id: str) -> Any:
    """A Garden run with the chapters before ``last`` played, its hand dealt and answered (first
    offered beat) up to ``card_id``, which is current."""
    from engine.content import director

    state = _garden_state()
    _play_flags_through(state, last)
    director.ensure_scene(state)
    assert state.scene["deck_id"] == deck_id, state.scene
    for _ in range(64):
        card = director.current_card(state)
        assert card is not None, f"{card_id} never came up"
        if card.id == card_id:
            return state
        director.resolve(state, chosen=director.options(state)[0]["id"])
    raise AssertionError(f"{card_id} never came up")


def _player_flags_cleared(state: Any, *flags: str) -> None:
    for flag in flags:
        assert not state.flags.get(flag), flag


@pytest.mark.parametrize("thread_live,passes", [(False, False), (True, True)])
def test_winter_collects_in_the_hand_only_over_a_live_debt(thread_live: bool, passes: bool) -> None:
    """D8_06c reads the full clock AND an active Vale thread (v0.27.0 T2 fix round 1, review M3): a
    full `ashen_pressure` with no debt stays silent; over a sealed `ashen_service_owed` it speaks."""
    from engine.content import director
    from engine.game import threads
    from engine.games import registry

    try:
        state = _hand_at("day_08_mirrors", "D8_06c_ashen_collects", deck_id="day_08_mirrors")
        _player_flags_cleared(state, "ashen_collection_due")
        apply_effect(state, {"type": "value", "name": "ashen_pressure", "set": 5, "why": "test"})
        if thread_live:
            threads.seal(state, threads.offer(state, "ashen_service_owed", source="ashen_vale"))
        receipt = director.resolve(state, chosen="carry_winters_errand")
        assert receipt["beats"][0]["passed"] is passes, receipt
    finally:
        registry.deactivate()


@pytest.mark.parametrize("debt,passes", [(99, False), (100, True)])
def test_the_empty_rooms_read_the_debt_in_the_hand(debt: int, passes: bool) -> None:
    """F5b reads the debt at one hundred as well as `mortal_life_unrecoverable` (v0.27.0 T2 fix
    round 1, review M3): the toll one card before charges the debt, not the clock."""
    from engine.content import director
    from engine.games import registry

    try:
        state = _hand_at("day_09_finale", "F5b_the_empty_rooms", deck_id="day_09_finale")
        _player_flags_cleared(state, "mortal_life_unrecoverable")
        apply_effect(state, {"type": "value", "name": "time_debt_mortal_days", "set": debt,
                             "why": "test"})
        receipt = director.resolve(state, chosen="resolve")     # a sequence card: one "go on"
        assert receipt["beats"][0]["passed"] is passes, receipt
    finally:
        registry.deactivate()
