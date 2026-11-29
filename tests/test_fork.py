"""Item 4's fork machinery (spec §5.1, §5.7): a fork of a capture never touches the live run."""

from __future__ import annotations

import json

import pytest

from engine.games import registry
from tests.social_fixtures import matched, receipts_active, receipts_state  # noqa: F401

STORIES = ["clockwork-dark", "hue-and-cry", "neon-city", "wicked-garden", "the-long-con", "dev-story"]


def _canon(state) -> str:
    return json.dumps({k: v for k, v in state.to_save_dict().items() if k != "session_id"},
                      sort_keys=True, default=str)


def _live(slug: str):
    from engine.game.procgen import new_game_state
    from engine.memory.ledger import StoryLedger

    registry.activate(slug)
    return new_game_state(player_name="Sam", seed=7), StoryLedger()


@pytest.mark.parametrize("slug", STORIES)
def test_a_fork_stepped_seven_days_leaves_the_live_run_alone(slug: str) -> None:
    from engine.game import fork

    state, ledger = _live(slug)
    before, counters, memory = _canon(state), dict(state.rng_counters), json.dumps(ledger.to_dict(), sort_keys=True)
    pre = fork.capture(state, ledger)
    a, b = fork.fork(pre), fork.fork(pre)
    with fork.forking():
        fork.step(a, 7)
        fork.step(b, 7)
    assert _canon(state) == before and dict(state.rng_counters) == counters
    assert json.dumps(ledger.to_dict(), sort_keys=True) == memory
    assert _canon(a.state) == _canon(b.state)
    assert a.state.session_id.startswith("fork-") and a.state.session_id != state.session_id


def test_a_wanted_band_in_one_fork_only_is_a_law_delta() -> None:
    """v0.26.0 T13 (review M2, spec §5.3): `law` is "a wanted band or custody in one fork only" -- two
    forks that differ only in the face's wanted band now score it (custody alone did before)."""
    from engine.game import fork
    from engine.game.effects import apply_effect

    state, ledger = _live("hue-and-cry")
    pre = fork.capture(state, ledger)
    a, b = fork.fork(pre), fork.fork(pre)
    with fork.forking():
        assert apply_effect(b.state, {"type": "report", "deed": "assault_watch", "guise": "self",
                                      "jurisdiction": "wick", "precision": 1.0})["ok"]
    law = [d for d in fork.diff(a, b) if d.signal == "law"]
    assert [(d.id, d.taken, d.not_taken) for d in law] == [("wanted:wick", "unknown", "sought")]
    assert fork.score(law) == fork.SIGNALS["law"]


def test_read_receipts_forks_too(receipts_state, matched) -> None:
    from engine.game import fork
    from engine.memory.ledger import StoryLedger

    matched("matchstick")
    before = _canon(receipts_state)
    fk = fork.fork(fork.capture(receipts_state, StoryLedger()))
    with fork.forking():
        fork.step(fk, 7)
    assert _canon(receipts_state) == before


def _backend():
    from engine.llm.backend import LMStudioBackend

    class _NoClient:   # the guard is the first statement, so no transport is ever reached
        def __getattr__(self, name):
            raise AssertionError(f"a transport was reached: {name}")

    return LMStudioBackend(compat=_NoClient(), native=_NoClient(), prefer_native=False)


def _calls(tmp_path):
    from engine.media.queue import MediaJob, MediaQueue
    from engine.persistence.saves import SaveStore
    from engine.scenes import default_state
    from engine.scenes.flask_scene import FlaskScene
    from engine.session.store import SessionStore
    from engine.social import saves as social_saves
    from engine.llm import backend
    from engine.media.comfy.jobs import MediaJobWorker
    from engine.media.providers import ImageWorker
    from engine.media.tts import SpeechWorker

    state, _ledger = _live("clockwork-dark")
    return {
        "session_store": lambda: SessionStore().create(seed=1),
        "autosave": lambda: default_state._autosave(type("S", (), {"engine": None, "ending": False})(), "", ""),
        "save_store": lambda: SaveStore(root=tmp_path).save(state),
        "mark_dirty": lambda: social_saves.mark_dirty(object(), "test"),
        "llm_chat": lambda: _backend().chat(messages=[]),
        "llm_stream": lambda: list(_backend().chat_stream(messages=[])),
        "llm_probe": lambda: backend.chat_probe(),
        "media_submit": lambda: MediaQueue().enqueue(MediaJob.__new__(MediaJob)),
        "scene_emit": lambda: FlaskScene.emit_to_session(object.__new__(FlaskScene), "s", "e", {}),
        "image_submit": lambda: ImageWorker.__new__(ImageWorker).submit(None),
        "speech_submit": lambda: SpeechWorker.__new__(SpeechWorker).submit(""),
        "phone_media_submit": lambda: MediaJobWorker.__new__(MediaJobWorker).submit(None),
    }


@pytest.mark.parametrize("site", ["session_store", "autosave", "save_store", "mark_dirty", "llm_chat",
                                  "llm_stream", "llm_probe", "media_submit", "scene_emit",
                                  "image_submit", "speech_submit", "phone_media_submit"])
def test_every_guarded_entry_point_raises_in_a_fork(site: str, tmp_path) -> None:
    from engine.game import fork
    from engine.game.forkstate import ForkEscaped

    call = _calls(tmp_path)[site]
    with fork.forking(), pytest.raises(ForkEscaped):
        call()


def test_survival_is_held_only_inside_a_fork(monkeypatch) -> None:
    from engine.game import clock, fork, survival

    state, ledger = _live("clockwork-dark")
    ticks: list[float] = []
    monkeypatch.setattr(survival, "tick", lambda s, h, *a, **k: ticks.append(h))
    clock.advance_time(state, 2.0)
    assert ticks == [2.0]
    with fork.forking():
        clock.advance_time(state, 2.0)
    assert ticks == [2.0]


def test_an_unseeded_roll_raises_in_a_fork() -> None:
    from engine.game import dice, fork
    from engine.game.forkstate import ForkEscaped

    with fork.forking(), pytest.raises(ForkEscaped):
        dice.roll_dice(20)


def test_the_cut_is_clamped_and_one_when_the_story_ticks_nothing() -> None:
    from engine.game import fork

    _live("clockwork-dark")
    assert fork.cut_hours() == 2.0
    _live("wicked-garden")
    assert fork.cut_hours() == 1.0


def test_one_24_hour_step_and_24_one_hour_steps_agree_on_the_world_signals() -> None:
    """Survival held (spec §5.7 'Cut'). Where they differ the test names the path and the cut stands."""
    from engine.game import fork

    state, ledger = _live("clockwork-dark")
    pre = fork.capture(state, ledger)
    a, b = fork.fork(pre), fork.fork(pre)
    with fork.forking():
        fork.step(a, 7, cut=24.0)
        fork.step(b, 7, cut=1.0)
    deltas = fork.diff(a, b)
    assert deltas == [] or all(d.signal in fork.CUT_DEPENDENT for d in deltas), deltas


def test_apply_intent_runs_the_intent_alone_and_says_so() -> None:
    from engine.game import fork, intents

    state, ledger = _live("clockwork-dark")
    target = intents.find_verb(intents.legal_intents(state), "travel").targets[0]
    fk = fork.fork(fork.capture(state, ledger))
    with fork.forking():
        receipts = fork.apply_intent(fk, {"action": "travel", "target": target})
    assert receipts and all(r.get("projection") == "engine" for r in receipts)
    assert fk.state.location_id == target and state.location_id != target
