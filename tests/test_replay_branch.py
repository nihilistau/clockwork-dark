"""Item 5's branch and what-if from a checkpoint (v0.26.0, spec §6.4 and §6.7)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine.games import registry


def _narrator():
    body = json.dumps({"narration": "The square holds its breath while you decide, and nothing moves. " * 3,
                       "choices": [{"id": "a", "text": "Go on"}]})
    return lambda messages, **kw: body


def _played(tmp_path, monkeypatch, turns: int = 3):
    """A flagship run of ``turns`` narrated turns on a real store; turn 2 chose a road while another
    road was offered."""
    from engine.game import intents
    from engine.persistence.saves import SaveStore
    from engine.scenes import default_state

    registry.activate("clockwork-dark")
    monkeypatch.setattr(default_state, "_background_tick", lambda st: 0.0)
    session = default_state.SessionStore().create(seed=3, llm_fn=_narrator())
    store = SaveStore(root=tmp_path, slug="clockwork-dark")
    session.saves = store
    for n in range(1, turns + 1):
        if n == 2:
            roads = intents.find_verb(intents.legal_intents(session.engine.state), "travel").targets
            session.last_turn = dict(session.last_turn or {}, choices=[
                {"id": "a", "text": "Go one way", "intent": {"action": "travel", "target": roads[0]}},
                {"id": "b", "text": "Go the other", "intent": {"action": "travel", "target": roads[1]}}])
            default_state.run_turn(session, "The player chooses: Go one way",
                                   intent={"action": "travel", "target": roads[0]})
        else:
            default_state.run_turn(session, "The player chooses: Go on")
    return session, store


def _snapshot(folder: Path) -> dict[str, tuple[bytes, int]]:
    return {p.name: (p.read_bytes(), p.stat().st_mtime_ns) for p in sorted(folder.iterdir())}


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]


def test_a_branch_is_the_checkpoint_under_a_new_save(tmp_path, monkeypatch) -> None:
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch)
    folder = store.path_for(session.save_id)
    pre = replay.read_checkpoint(folder, 2)
    new_id = replay.branch(store, session.save_id, 2)
    assert new_id != session.save_id
    state, memory = store.load(new_id)
    got = state.to_save_dict()
    assert got["session_id"] not in (pre.state["session_id"], session.engine.state.session_id)
    assert {k: v for k, v in got.items() if k != "session_id"} == \
        {k: v for k, v in pre.state.items() if k != "session_id"}
    assert memory == pre.memory
    new_folder = store.path_for(new_id)
    assert [r["turn"] for r in _jsonl(new_folder / "transcript.jsonl")] == [1]
    assert [r["turn"] for r in _jsonl(new_folder / "turns.jsonl")] == [1]
    assert not [p for p in new_folder.iterdir() if p.name.startswith("checkpoint-")]
    row = json.loads((tmp_path / "index.json").read_text(encoding="utf-8"))
    entry = {e["save_id"]: e for e in row["saves"]}[new_id]
    assert entry["branched_from"] == {"save_id": session.save_id, "turn": 2}


def test_a_branch_keeps_its_origin_through_its_next_save(tmp_path, monkeypatch) -> None:
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch, turns=2)
    new_id = replay.branch(store, session.save_id, 2)
    state, _memory = store.load(new_id)
    store.save(state, save_id=new_id)
    entry = {e["save_id"]: e for e in json.loads((tmp_path / "index.json").read_text("utf-8"))["saves"]}[new_id]
    assert entry["branched_from"] == {"save_id": session.save_id, "turn": 2}


def test_a_branch_leaves_the_original_untouched(tmp_path, monkeypatch) -> None:
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch)
    folder = store.path_for(session.save_id)
    before = _snapshot(folder)
    replay.branch(store, session.save_id, 3)
    assert _snapshot(folder) == before


def test_a_branch_copies_rotated_journal_rows_too(tmp_path, monkeypatch) -> None:
    from engine.config import set_overlay
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch, turns=1)
    folder = store.path_for(session.save_id)
    set_overlay({"replay": {"journal": {"max_bytes": 120, "keep": 3}}})
    try:
        for turn in range(2, 6):
            replay.append_turn(folder, {"turn": turn, "pad": "y" * 40})
    finally:
        set_overlay(None)
    replay.write_checkpoint(folder, 5, replay.read_checkpoint(folder, 1))
    assert (folder / "turns.jsonl.1").exists()
    new_id = replay.branch(store, session.save_id, 5)
    assert sorted(r["turn"] for r in _jsonl(store.path_for(new_id) / "turns.jsonl")) == [1, 2, 3, 4]


def test_a_phone_story_branch_is_refused(tmp_path) -> None:
    from engine.persistence import replay
    from engine.persistence.saves import SaveStore

    registry.activate("read-receipts")
    store = SaveStore(root=tmp_path, slug="read-receipts")
    with pytest.raises(replay.ReplayRefused, match="Branching a phone story is not wired"):
        replay.branch(store, "abc123", 1)
    assert list(tmp_path.iterdir()) == []


def test_another_storys_save_is_refused(tmp_path) -> None:
    from engine.persistence import replay
    from engine.persistence.saves import SaveStore

    registry.activate("clockwork-dark")
    store = SaveStore(root=tmp_path, slug="hue-and-cry")
    with pytest.raises(replay.ReplayRefused, match="Activate hue-and-cry first"):
        replay.branch(store, "abc123", 1)
    with pytest.raises(replay.ReplayRefused, match="Activate hue-and-cry first"):
        replay.whatif(store, "abc123", 1, 0, 3)


def test_a_turn_with_no_checkpoint_is_refused(tmp_path, monkeypatch) -> None:
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch, turns=1)
    with pytest.raises(replay.ReplayRefused, match="no checkpoint"):
        replay.branch(store, session.save_id, 9)


def test_whatif_runs_under_forking_and_saves_nothing(tmp_path, monkeypatch) -> None:
    from engine.agents import tool_dispatcher
    from engine.game.forkstate import FORKING
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch)
    folder = store.path_for(session.save_id)
    before = {p.name: _snapshot(p) for p in tmp_path.iterdir() if p.is_dir()}
    index = (tmp_path / "index.json").read_bytes()
    seen: list[bool] = []
    real = tool_dispatcher.execute_intent
    monkeypatch.setattr(tool_dispatcher, "execute_intent",
                        lambda intent, engine, **kw: seen.append(FORKING.get()) or real(intent, engine, **kw))
    out = replay.whatif(store, session.save_id, 2, 1, 2)
    assert seen == [True, True]
    assert {p.name: _snapshot(p) for p in tmp_path.iterdir() if p.is_dir()} == before
    assert (tmp_path / "index.json").read_bytes() == index
    assert set(out) == {"taken", "not_taken", "deltas", "steps", "ms", "notes"}
    assert out["taken"]["label"] == "Go one way" and out["not_taken"]["label"] == "Go the other"
    assert out["steps"] > 0 and out["ms"] >= 0 and isinstance(out["deltas"], list)
    assert "decks, the patrol and NPC plans are not projected" in out["notes"]
    assert replay.NOTE_LEGACY_SLOTS not in out["notes"]   # the flagship declares its slots under `events:`
    assert folder.exists()


def test_whatif_clamps_its_horizon_and_its_choice(tmp_path, monkeypatch) -> None:
    from engine.game import fork
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch)
    days: list[int] = []
    real = fork.step
    monkeypatch.setattr(fork, "step", lambda fk, d, **kw: days.append(d) or real(fk, 1, **kw))
    replay.whatif(store, session.save_id, 2, 0, 99)
    replay.whatif(store, session.save_id, 2, 0, 0)
    assert days == [14, 14, 1, 1]
    with pytest.raises(replay.ReplayRefused, match="no offered choice"):
        replay.whatif(store, session.save_id, 2, 7, 3)


def test_whatif_banners_name_a_legacy_slot_and_a_phone_story(monkeypatch) -> None:
    from engine import social
    from engine.persistence import replay
    from engine.world import schedules

    monkeypatch.setattr(schedules, "load_schedules", lambda: {"caravan_arrival": {"chance": 0.1}})
    monkeypatch.setattr(social, "declared", lambda: True)
    assert replay._notes() == [replay.NOTE_EVERY_STORY, replay.NOTE_LEGACY_SLOTS, replay.NOTE_PHONE]
    monkeypatch.setattr(schedules, "load_schedules", lambda: {"events": {"caravan_arrival": {}}})
    monkeypatch.setattr(social, "declared", lambda: False)
    assert replay._notes() == [replay.NOTE_EVERY_STORY]


def test_a_branch_origin_survives_reindex_and_pruning(tmp_path, monkeypatch) -> None:
    """`branched_from.json` beside the branch restores the index row's origin after `reindex` and after
    the index bound pruned the row (review M4)."""
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch, turns=2)
    new_id = replay.branch(store, session.save_id, 2)
    origin = {"save_id": session.save_id, "turn": 2}
    assert json.loads((store.path_for(new_id) / "branched_from.json").read_text("utf-8")) == origin
    store.reindex()
    rows = {e["save_id"]: e for e in json.loads((tmp_path / "index.json").read_text("utf-8"))["saves"]}
    assert rows[new_id]["branched_from"] == origin and "branched_from" not in rows[session.save_id]
    index = json.loads((tmp_path / "index.json").read_text("utf-8"))
    index["saves"] = [e for e in index["saves"] if e["save_id"] != new_id]      # as the bound prunes it
    (tmp_path / "index.json").write_text(json.dumps(index), encoding="utf-8")
    state, _memory = store.load(new_id)
    store.save(state, save_id=new_id)
    rows = {e["save_id"]: e for e in json.loads((tmp_path / "index.json").read_text("utf-8"))["saves"]}
    assert rows[new_id]["branched_from"] == origin


def test_branch_and_whatif_are_refused_in_hosted_mode(tmp_path, monkeypatch) -> None:
    import engine.config as config
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch, turns=2)
    monkeypatch.setattr(config, "hosting_enabled", lambda: True)
    with pytest.raises(replay.ReplayRefused, match="local only"):
        replay.branch(store, session.save_id, 2)
    with pytest.raises(replay.ReplayRefused, match="local only"):
        replay.whatif(store, session.save_id, 2, 1, 2)


def test_whatif_refuses_a_horizon_that_is_not_a_number(tmp_path, monkeypatch) -> None:
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch, turns=2)
    with pytest.raises(replay.ReplayRefused, match="number of days"):
        replay.whatif(store, session.save_id, 2, 1, "soon")


def test_a_phone_storys_missing_checkpoint_says_why(tmp_path, monkeypatch) -> None:
    from engine import social
    from engine.persistence import replay

    session, store = _played(tmp_path, monkeypatch, turns=1)
    monkeypatch.setattr(social, "declared", lambda: True)
    with pytest.raises(replay.ReplayRefused, match=r"Turn 9 has no checkpoint \(a phone story keeps one every 5th"):
        replay.whatif(store, session.save_id, 9, 0, 2)


def test_whatif_on_a_phone_story_saves_nothing_and_says_the_phone_is_silent(tmp_path) -> None:
    """READ RECEIPTS end to end (review M5): a checkpoint and its journal row, `whatif`, the phone's
    banner, and nothing under the store's root changed."""
    from engine.game import fork, intents
    from engine.game.procgen import new_game_state
    from engine.memory import StoryLedger
    from engine.persistence import replay
    from engine.persistence.saves import SaveStore

    registry.activate("read-receipts")
    state = new_game_state(seed=3)
    store = SaveStore(root=tmp_path / "saves", slug="read-receipts")
    save_id = store.save(state)
    folder = store.path_for(save_id)
    verbs = [v for v in intents.legal_intents(state) if v.targets]
    assert verbs, "a READ RECEIPTS world verb with a target"
    offered = [{"label": "one", "intent": {"action": verbs[0].action, "target": verbs[0].targets[0]}},
               {"label": "two", "intent": {"action": verbs[-1].action, "target": verbs[-1].targets[-1]}}]
    replay.write_checkpoint(folder, 1, fork.capture(state, StoryLedger()))
    replay.append_turn(folder, {"turn": 1, "offered": offered, "chosen": dict(offered[0])})
    before = {p.relative_to(tmp_path).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
              for p in sorted(tmp_path.rglob("*")) if p.is_file()}
    out = replay.whatif(store, save_id, 1, 1, 1)
    after = {p.relative_to(tmp_path).as_posix(): (p.read_bytes(), p.stat().st_mtime_ns)
             for p in sorted(tmp_path.rglob("*")) if p.is_file()}
    assert after == before
    assert replay.NOTE_PHONE in out["notes"] and out["steps"] > 0
