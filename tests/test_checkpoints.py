"""Item 5's checkpoints beside a save (v0.26.0, spec §6.3 and §6.7): the thinning policy, the
round trip, byte equality, pivotal turns, deletion, and the measured cost (§6.3)."""

from __future__ import annotations

import json
import os
import statistics
import time

import pytest

from engine.games import registry


def _narrator(text: str = "The square holds its breath while you decide. Smoke stands over the bakehouse. "):
    body = json.dumps({"narration": text * 3, "choices": [{"id": "a", "text": "Go on"}]})
    return lambda messages, **kw: body


def _session(tmp_path, slug: str = "clockwork-dark", seed: int = 3):
    from engine.persistence.saves import SaveStore
    from engine.scenes.default_state import SessionStore

    registry.activate(slug)
    session = SessionStore().create(seed=seed, llm_fn=_narrator())
    session.saves = SaveStore(root=tmp_path, slug=slug)
    return session


def test_the_thinning_keeps_exactly_the_policy_over_1200_turns() -> None:
    from engine.persistence.replay import kept_turns

    pivotal = {7, 333, 901}
    kept = set()
    for now in range(1, 1201):
        kept = kept_turns(kept | {now}, now=now, pivotal=pivotal, max_files=200)
    expected = ({t for t in range(1151, 1201)} | {t for t in range(701, 1151) if t % 10 == 0}
                | {t for t in range(1, 701) if t % 50 == 0} | {1} | pivotal)
    assert kept <= expected and len(kept) <= 200
    assert pivotal <= kept and 1 in kept and set(range(1151, 1201)) <= kept


def test_the_cap_drops_the_oldest_thinned_turns_first() -> None:
    from engine.persistence.replay import kept_turns

    turns = set(range(1, 1201))
    kept = kept_turns(turns, now=1200, pivotal={7}, max_files=60)
    # 50 recent + turn 1 + pivotal 7 are protected; the cap leaves room for 8 thinned turns: the newest.
    assert set(range(1151, 1201)) | {1, 7} <= kept and len(kept) == 60
    thinned = sorted(kept - set(range(1151, 1201)) - {1, 7})
    assert thinned == [1080, 1090, 1100, 1110, 1120, 1130, 1140, 1150]


def test_a_checkpoint_is_byte_equal_for_equal_content(tmp_path) -> None:
    from engine.game.fork import PreTurn
    from engine.persistence.replay import write_checkpoint

    pre = PreTurn({"turn_number": 4, "flags": {"a": True}}, {"facts": []})
    a = write_checkpoint(tmp_path / "a", 4, pre)
    b = write_checkpoint(tmp_path / "b", 4, pre)
    assert a.read_bytes() == b.read_bytes()
    assert a.name == "checkpoint-4.json.gz"


def test_a_checkpoint_round_trips_the_pre_intent_state_and_ledger(tmp_path, monkeypatch) -> None:
    """The checkpoint of turn n is the capture taken before turn n's intent: `to_save_dict` and the
    ledger's `to_dict`, exactly (spec §6.7)."""
    from engine.game import fork
    from engine.persistence.replay import read_checkpoint
    from engine.scenes import default_state

    session = _session(tmp_path)
    monkeypatch.setattr(default_state, "_background_tick", lambda st: 0.0)
    seen: list = []
    real = fork.capture
    monkeypatch.setattr(fork, "capture", lambda s, l: seen.append(real(s, l)) or seen[-1])
    default_state.run_turn(session, "The player chooses: Go on")
    assert len(seen) == 1
    folder = session.saves.path_for(session.save_id)
    back = read_checkpoint(folder, session.engine.state.turn_number)
    assert back.state == json.loads(json.dumps(seen[0].state))
    assert back.memory == json.loads(json.dumps(seen[0].memory))
    assert back.state["turn_number"] == session.engine.state.turn_number - 1


def test_pivotal_turns_are_always_kept(tmp_path) -> None:
    from engine.game.fork import PreTurn
    from engine.persistence.replay import checkpoint_path, thin, write_checkpoint

    for turn in range(1, 121):
        write_checkpoint(tmp_path, turn, PreTurn({"t": turn}, {}))
    thin(tmp_path, now=120, pivotal={13, 17}, max_files=200)
    left = {int(p.name[len("checkpoint-"):-len(".json.gz")]) for p in tmp_path.iterdir()}
    assert {13, 17, 1} <= left
    assert left == set(range(71, 121)) | {1, 10, 20, 30, 40, 50, 60, 70, 13, 17}
    assert not checkpoint_path(tmp_path, 12).exists()


def test_thinning_never_touches_other_files(tmp_path) -> None:
    from engine.game.fork import PreTurn
    from engine.persistence.replay import thin, write_checkpoint

    (tmp_path / "save.json").write_text("{}", encoding="utf-8")
    (tmp_path / "checkpoint-notes.txt").write_text("x", encoding="utf-8")
    for turn in range(1, 80):
        write_checkpoint(tmp_path, turn, PreTurn({"t": turn}, {}))
    thin(tmp_path, now=79, pivotal=set(), max_files=200)
    assert (tmp_path / "save.json").exists() and (tmp_path / "checkpoint-notes.txt").exists()


def test_delete_removes_a_save_holding_checkpoints(tmp_path) -> None:
    from engine.game.fork import PreTurn
    from engine.game.procgen import new_game_state
    from engine.persistence.replay import write_checkpoint
    from engine.persistence.saves import SaveStore

    registry.activate("clockwork-dark")
    store = SaveStore(root=tmp_path)
    save_id = store.save(new_game_state(seed=1))
    folder = store.path_for(save_id)
    write_checkpoint(folder, 1, PreTurn({"x": 1}, {}))
    assert store.delete(save_id) and not folder.exists()
    assert save_id not in {s.save_id for s in store.list_saves()}


def test_the_subfolder_layout_would_not_delete(tmp_path) -> None:
    """The canary (spec §6.7): the first draft's subfolder makes `SaveStore.delete` raise."""
    from engine.game.procgen import new_game_state
    from engine.persistence.saves import SaveStore

    registry.activate("clockwork-dark")
    store = SaveStore(root=tmp_path)
    save_id = store.save(new_game_state(seed=1))
    sub = store.path_for(save_id) / "checkpoints"
    sub.mkdir()
    (sub / "checkpoint-1.json.gz").write_bytes(b"x")
    with pytest.raises((PermissionError, IsADirectoryError, OSError)):
        store.delete(save_id)


def test_a_turn_writes_its_checkpoint_beside_save_json(tmp_path, monkeypatch) -> None:
    from engine.scenes import default_state

    session = _session(tmp_path)
    monkeypatch.setattr(default_state, "_background_tick", lambda st: 0.0)
    for _ in range(3):
        default_state.run_turn(session, "The player chooses: Go on")
    folder = session.saves.path_for(session.save_id)
    names = sorted(p.name for p in folder.iterdir())
    assert [n for n in names if n.startswith("checkpoint-")] == [
        "checkpoint-1.json.gz", "checkpoint-2.json.gz", "checkpoint-3.json.gz"]
    assert all(p.is_file() for p in folder.iterdir())


# -- the cost (spec §6.3, Step 5) --------------------------------------------------------------------


def _time_checkpoints(state, ledger, folder, turns: int) -> tuple[float, int]:
    from engine.game import fork
    from engine.persistence import replay

    times: list[float] = []
    size = 0
    for turn in range(1, turns + 1):
        started = time.perf_counter()
        path = replay.write_checkpoint(folder, turn, fork.capture(state, ledger))
        times.append((time.perf_counter() - started) * 1000.0)
        size = path.stat().st_size
    return statistics.median(times), size


def test_the_flagship_checkpoint_costs_little(tmp_path, capsys) -> None:
    """Capture + gzip + write on a flagship state over 20 turns. Printed always; held under 5 ms only
    under `CLOCKWORK_FORK_COST_BOUND=1` (plan review M10: a shared machine times noise)."""
    from engine.game.procgen import new_game_state
    from engine.memory import StoryLedger
    from tests.test_v025_saves_load import load_fixture

    registry.activate("clockwork-dark")
    medians = []
    for name, state in (("new game", new_game_state(seed=3)),
                        ("v0.25.0 mid-levy save", load_fixture("clockwork-dark", "flagship_mid_levy"))):
        median, size = _time_checkpoints(state, StoryLedger(), tmp_path / name.replace(" ", "_"), 20)
        medians.append(median)
        with capsys.disabled():
            print(f"\n[checkpoint cost] clockwork-dark, {name}: median {median:.2f} ms, gzip {size} bytes")
    median = max(medians)
    if os.environ.get("CLOCKWORK_FORK_COST_BOUND", "").strip() == "1":
        assert median < 5.0, f"median {median:.2f} ms"


@pytest.mark.slow
@pytest.mark.timeout(3600)
def test_the_phone_story_checkpoint_cost_at_day_60(receipts_active, tmp_path, capsys) -> None:
    """READ RECEIPTS' day-60 state (`tests/test_social_turn_cost.py`'s builder; slow, about 11 minutes,
    unless `CLOCKWORK_TURN_COST_SAVE` already holds the run): the added cost per checkpointed world turn.
    Over 15 ms median, the phone story checkpoints every 5th world turn (`replay.checkpoints.every_phone`).
    Opt-in (`CLOCKWORK_FORK_COST_BOUND=1`): measured once by T10 (52.8 ms, so `every_phone: 5`, CHANGELOG),
    and a third day-60 build in every `full` run would cost about 7.5 minutes for a settled number."""
    if os.environ.get("CLOCKWORK_FORK_COST_BOUND", "").strip() != "1":
        pytest.skip("opt-in: CLOCKWORK_FORK_COST_BOUND=1 (measured in v0.26.0 T10: 52.8 ms, every_phone 5)")
    from engine.config import get_config
    from engine.persistence.saves import SaveStore
    from tests.test_social_turn_cost import _day_save

    source = _day_save(tmp_path)
    store = SaveStore(root=source.parent, slug="read-receipts")
    state, memory = store.load(source.name)
    from engine.memory import StoryLedger

    ledger = StoryLedger.from_dict(memory)
    median, size = _time_checkpoints(state, ledger, tmp_path / "out", 9)
    every = int(get_config().get("replay.checkpoints.every_phone", 1))
    with capsys.disabled():
        print(f"\n[checkpoint cost] read-receipts day 60: median {median:.2f} ms, gzip {size} bytes, "
              f"every_phone {every}")
    assert (median <= 15.0) or every == 5, (median, every)


from tests.social_fixtures import receipts_active  # noqa: E402,F401


def test_a_pivotal_turn_through_run_turn_survives_later_thinning(tmp_path, monkeypatch) -> None:
    """Spec §6.3/§6.7 (review I1): a turn whose counterfactual pass classed a candidate is journalled
    `pivotal: true`, and its checkpoint is kept by every later thinning, though nothing was kept as a
    counterfactual (the diff is empty) and the turn is on no 10/50 boundary."""
    from engine.game import counterfactuals, fork, intents
    from engine.scenes import default_state

    session = _session(tmp_path)
    monkeypatch.setattr(default_state, "_background_tick", lambda st: 0.0)
    monkeypatch.setattr(counterfactuals, "classify", lambda *a, **k: "c")
    monkeypatch.setattr(fork, "diff", lambda a, b: [])
    for _ in range(2):
        default_state.run_turn(session, "The player chooses: Go on")
    roads = intents.find_verb(intents.legal_intents(session.engine.state), "travel").targets
    session.last_turn = dict(session.last_turn or {}, choices=[
        {"id": "a", "text": "a", "intent": {"action": "travel", "target": roads[0]}},
        {"id": "b", "text": "b", "intent": {"action": "travel", "target": roads[-1]}}])
    default_state.run_turn(session, "The player chooses: a", intent={"action": "travel", "target": roads[0]})
    assert session.engine.state.turn_number == 3
    assert not (session.engine.state.counterfactuals or {}).get("kept")
    for _ in range(60):
        default_state.run_turn(session, "The player chooses: Go on")
    folder = session.saves.path_for(session.save_id)
    rows = [json.loads(line) for line in (folder / "turns.jsonl").read_text("utf-8").splitlines()]
    assert [r["turn"] for r in rows if r["pivotal"]] == [3]
    assert (folder / "checkpoint-3.json.gz").exists()
    assert not (folder / "checkpoint-4.json.gz").exists()          # the ordinary thinning still ran
    assert json.loads((folder / "pivotal.json").read_text("utf-8")) == [3]
