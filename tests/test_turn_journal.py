"""Item 5's turn journal, `turns.jsonl` beside a save (v0.26.0, spec §6.2 and §6.7)."""

from __future__ import annotations

import json
from typing import Any

import pytest

from engine.games import registry

SENTINEL = "ZZ-NARRATION-SENTINEL"
ROW_KEYS = {"turn", "day", "hour", "location_id", "offered", "chosen", "intent_resolved", "tool_receipts",
            "evaluation", "negotiation", "governance", "quest_events", "finish_reason", "llm_unavailable",
            "retries", "model", "profile", "tick_hours", "rng_counters_before", "checkpoint", "pivotal",
            "counterfactual"}


def _narrator():
    body = json.dumps({"narration": f"The square holds its breath while you decide. {SENTINEL} " * 3,
                       "choices": [{"id": "a", "text": "Go on"}]})
    return lambda messages, **kw: body


def _session(tmp_path, slug: str = "clockwork-dark"):
    from engine.persistence.saves import SaveStore
    from engine.scenes.default_state import SessionStore

    registry.activate(slug)
    session = SessionStore().create(seed=3, llm_fn=_narrator())
    session.saves = SaveStore(root=tmp_path, slug=slug)
    return session


def _rows(folder) -> list[dict[str, Any]]:
    path = folder / "turns.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


@pytest.fixture
def still(monkeypatch):
    from engine.scenes import default_state

    monkeypatch.setattr(default_state, "_background_tick", lambda st: 0.0)


def test_one_row_per_narrated_turn_with_the_keys(tmp_path, still) -> None:
    from engine.game import intents
    from engine.scenes.default_state import run_turn

    session = _session(tmp_path)
    state = session.engine.state
    roads = intents.find_verb(intents.legal_intents(state), "travel").targets
    run_turn(session, "The player chooses: Go on")
    offered = [{"id": "a", "text": "Walk on", "intent": {"action": "travel", "target": roads[0]}},
               {"id": "b", "text": "Wait", "intent": {"action": "rest", "target": "sleep_rough"}}]
    session.last_turn = dict(session.last_turn or {}, choices=offered)
    run_turn(session, "The player chooses: Walk on", intent={"action": "travel", "target": roads[0]})
    rows = _rows(session.saves.path_for(session.save_id))
    assert [r["turn"] for r in rows] == [1, 2]
    for row in rows:
        assert set(row) == ROW_KEYS, set(row) ^ ROW_KEYS
    second = rows[1]
    assert second["offered"] == [{"label": "Walk on", "intent": {"action": "travel", "target": roads[0]}},
                                 {"label": "Wait", "intent": {"action": "rest", "target": "sleep_rough"}}]
    assert second["chosen"] == {"label": "Walk on",
                                "intent": {"action": "travel", "target": roads[0]}}
    assert second["intent_resolved"] is True and second["location_id"] == roads[0]
    assert second["checkpoint"] is True and second["tick_hours"] == 0.0
    assert isinstance(second["rng_counters_before"], dict) and isinstance(second["retries"], int)
    assert rows[0]["chosen"]["intent"] is None and rows[0]["intent_resolved"] is None


def test_a_phone_save_and_a_phone_action_write_no_row(tmp_path, still) -> None:
    from engine.scenes.default_state import _autosave

    session = _session(tmp_path)
    assert _autosave(session, "", "", record=False)
    assert _autosave(session, "open matchstick", "", entry={"turn": 0, "action": "open matchstick"})
    folder = session.saves.path_for(session.save_id)
    assert not (folder / "turns.jsonl").exists()
    assert not [p for p in folder.iterdir() if p.name.startswith("checkpoint-")]


def test_no_narration_in_the_journal(tmp_path, still) -> None:
    from engine.scenes.default_state import run_turn

    session = _session(tmp_path)
    run_turn(session, "The player chooses: Go on")
    folder = session.saves.path_for(session.save_id)
    assert SENTINEL in (folder / "transcript.jsonl").read_text(encoding="utf-8")
    text = (folder / "turns.jsonl").read_text(encoding="utf-8")
    assert SENTINEL not in text and "narration" not in json.loads(text.splitlines()[0])


def test_the_journal_rotates_at_its_byte_cap(tmp_path) -> None:
    from engine.config import set_overlay
    from engine.persistence.replay import append_turn

    set_overlay({"replay": {"journal": {"max_bytes": 300, "keep": 2}}})
    try:
        for turn in range(1, 21):
            append_turn(tmp_path, {"turn": turn, "pad": "x" * 60})
    finally:
        set_overlay(None)
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == ["turns.jsonl", "turns.jsonl.1", "turns.jsonl.2"]
    assert all(p.stat().st_size <= 300 for p in tmp_path.iterdir())


def test_off_in_hosted_mode_and_checkpoints_with_it(tmp_path, still, monkeypatch) -> None:
    import engine.config as config
    from engine.persistence import replay
    from engine.scenes.default_state import run_turn

    session = _session(tmp_path)
    assert replay.enabled()
    monkeypatch.setattr(config, "hosting_enabled", lambda: True)
    assert not replay.enabled()
    run_turn(session, "The player chooses: Go on")
    folder = session.saves.path_for(session.save_id)
    assert (folder / "save.json").exists()
    assert not (folder / "turns.jsonl").exists()
    assert not [p for p in folder.iterdir() if p.name.startswith("checkpoint-")]


def test_off_by_its_switch(tmp_path, still) -> None:
    from engine.config import set_overlay
    from engine.scenes.default_state import run_turn

    session = _session(tmp_path)
    set_overlay({"replay": {"journal": {"enabled": False}}})
    try:
        run_turn(session, "The player chooses: Go on")
    finally:
        set_overlay(None)
    folder = session.saves.path_for(session.save_id)
    assert sorted(p.name for p in folder.iterdir() if p.name.startswith(("turns", "checkpoint"))) == []


def test_a_harness_store_writes_no_row_and_takes_no_capture(tmp_path, still, monkeypatch) -> None:
    from engine.game import fork
    from engine.scenes.default_state import run_turn

    class KeepsNothing:
        keeps_nothing = True

        def save(self, state, **_):
            return ""

        def append_transcript(self, save_id, record):
            pass

    session = _session(tmp_path)
    session.saves = KeepsNothing()
    calls: list[int] = []
    monkeypatch.setattr(fork, "capture", lambda *a, _o=fork.capture: calls.append(1) or _o(*a))
    run_turn(session, "The player chooses: Go on")
    assert calls == []
    assert list(tmp_path.iterdir()) == []


def test_a_v025_save_starts_its_journal_at_its_next_turn(tmp_path, still) -> None:
    from engine.persistence.saves import SaveStore
    from engine.scenes.default_state import SessionStore, run_turn
    from tests.test_v025_saves_load import load_fixture

    registry.activate("clockwork-dark")
    state = load_fixture("clockwork-dark", "flagship_mid_levy")
    store = SaveStore(root=tmp_path, slug="clockwork-dark")
    save_id = store.save(state)
    folder = store.path_for(save_id)
    assert not (folder / "turns.jsonl").exists()
    session = SessionStore().create(seed=7, llm_fn=_narrator())
    session.engine.state = state
    session.saves, session.save_id = store, save_id
    before = state.turn_number
    run_turn(session, "The player chooses: Go on")
    rows = _rows(folder)
    assert [r["turn"] for r in rows] == [before + 1]
    assert (folder / f"checkpoint-{before + 1}.json.gz").exists()


def test_a_phone_story_checkpoints_every_nth_world_turn(tmp_path, monkeypatch) -> None:
    from engine import social
    from engine.config import get_config
    from engine.scenes import default_state

    session = _session(tmp_path)
    assert int(get_config().get("replay.checkpoints.every_phone")) == 5   # measured, T10 (CHANGELOG)
    monkeypatch.setattr(social, "declared", lambda: True)
    taken = []
    for turn in range(0, 12):
        session.engine.state.turn_number = turn
        taken.append(default_state._checkpoint_turn(session))
    assert [t + 1 for t, yes in enumerate(taken) if yes] == [5, 10]
    monkeypatch.setattr(social, "declared", lambda: False)
    assert default_state._checkpoint_turn(session)
