"""
The per-model compliance record (v0.26.0 item 6, spec §7): its context, its
reducers, its file and rotation, its salt, its writers and the harness's off
switch. No model is called: every backend here has stub clients.
"""

from __future__ import annotations

import ast
import json
import threading
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from engine.telemetry import compliance
from tests.social_fixtures import receipts_active  # noqa: F401

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def records(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The compliance file under ``tmp_path``; returns a reader of its rows."""
    monkeypatch.setattr(compliance, "_root", lambda: tmp_path)

    def read() -> list[dict[str, Any]]:
        rows = []
        for path in sorted(tmp_path.glob("compliance*.jsonl*")):
            rows += [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line]
        return rows

    return read


# -- the context --------------------------------------------------------------


def test_a_call_outside_any_context_is_unknown_never_dropped(records) -> None:
    compliance.record("call", outcome="ok")
    (row,) = records()
    assert row["role"] == "unknown" and row["kind"] == "call" and row["v"] == 1


def test_a_context_names_its_role_and_an_inner_one_inherits_the_rest(records) -> None:
    with compliance.compliance_context("storyteller", story="clockwork-dark", turn=4, session="s-1"):
        outer = compliance.current()
        with compliance.compliance_context("summarizer"):
            inner = compliance.current()
            compliance.record("call", outcome="ok")
    assert outer["role"] == "storyteller" and inner["role"] == "summarizer"
    assert inner["story"] == "clockwork-dark" and inner["turn"] == 4 and inner["session"] == outer["session"]
    assert len(outer["session"]) == 12 and outer["session"] != "s-1"
    assert compliance.current()["role"] == "unknown"
    assert records()[0]["role"] == "summarizer"


def test_an_unknown_role_is_written_as_unknown(records) -> None:
    with compliance.compliance_context("narrator-of-doom"):
        assert compliance.current()["role"] == "unknown"


def test_carrying_takes_the_context_into_a_pool_thread_as_the_planner() -> None:
    seen: list[dict[str, Any]] = []
    with compliance.compliance_context("storyteller", story="wicked-garden", turn=2):
        work = compliance.carrying(lambda: seen.append(compliance.current()))
    thread = threading.Thread(target=work)
    thread.start()
    thread.join()
    assert seen[0]["role"] == "planner" and seen[0]["story"] == "wicked-garden" and seen[0]["turn"] == 2


def test_gather_runs_every_plan_as_the_planner(monkeypatch: pytest.MonkeyPatch) -> None:
    """``pipeline._gather``'s workers carry the turn's context, role ``planner`` (spec §7.1, I9)."""
    from engine.agents import pipeline

    roles: list[str] = []

    def plan_for(spec: Any, *args: Any, **kwargs: Any) -> Any:
        roles.append(f"{compliance.current()['role']}:{compliance.current()['story']}")
        return SimpleNamespace()

    monkeypatch.setattr(pipeline, "plan_for", plan_for)
    roster = SimpleNamespace(
        pipeline_agents=lambda: [SimpleNamespace(id="a"), SimpleNamespace(id="b")], knowledge=lambda: None
    )
    with compliance.compliance_context("storyteller", story="neon-city"):
        pipeline._gather(roster, None, "wait", None)
        one = SimpleNamespace(pipeline_agents=lambda: [SimpleNamespace(id="a")], knowledge=lambda: None)
        pipeline._gather(one, None, "wait", None)
    assert roles == ["planner:neon-city"] * 3


# -- the reducers (I8) -----------------------------------------------------------


def test_a_model_path_keeps_only_its_last_component() -> None:
    assert compliance.model_name("C:\\Users\\someone\\models\\qwen3-4b.gguf") == "qwen3-4b.gguf"
    assert compliance.model_name("/home/someone/models/Qwen/Qwen3-1.7B/") == "Qwen3-1.7B"
    assert compliance.model_name("gemma4-26b") == "gemma4-26b"
    assert len(compliance.model_name("x" * 200)) == 80


def test_a_finish_reason_is_one_of_a_closed_set() -> None:
    assert [compliance.finish(v) for v in ("stop", "LENGTH", None, "", "eos_token", "tool_calls")] == [
        "stop", "length", "none", "none", "other", "tool_calls",
    ]


def test_conformed_away_names_only_known_keys() -> None:
    assert compliance.conformed_away(["stat_changes", "Maya smiles at you", "narration"]) == {
        "count": 3, "known": ["narration", "stat_changes"], "other": 1,
    }


def test_the_known_turn_keys_are_the_schemas_and_the_parsers() -> None:
    from engine.agents.storyteller import _PARSE_DEFAULTS
    from engine.llm.schemas import KNOWN_TURN_KEYS, PARSE_DEFAULT_KEYS, storyteller_turn_schema

    assert PARSE_DEFAULT_KEYS == frozenset(_PARSE_DEFAULTS)
    assert set(storyteller_turn_schema()["schema"]["properties"]) <= KNOWN_TURN_KEYS
    assert "tool_calls" in KNOWN_TURN_KEYS


def _evaluator_notes() -> list[str]:
    """Every literal note the evaluator writes: each ``notes.append("...")`` and each ``contradicts`` return."""
    tree = ast.parse((ROOT / "engine" / "agents" / "evaluator.py").read_text(encoding="utf-8"))
    notes: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "attr", "") == "append":
            if getattr(node.func.value, "id", "") == "notes" and node.args and isinstance(node.args[0], ast.Constant):
                notes.append(node.args[0].value)
        if isinstance(node, ast.FunctionDef) and node.name == "contradicts":
            for inner in ast.walk(node):
                if isinstance(inner, ast.Return) and isinstance(inner.value, ast.Constant) and inner.value.value:
                    notes.append(inner.value.value)
    return notes


def test_every_evaluator_note_has_a_code() -> None:
    from engine.agents.cast import cast_note
    from engine.agents.continuity import continuity_note
    from engine.agents.evaluator import NOTE_CODES, note_code

    literals = _evaluator_notes()
    assert len(literals) >= 9
    assert set(literals) == set(NOTE_CODES), set(literals) ^ set(NOTE_CODES)
    assert note_code(cast_note("Maris Vell")) == "cast_intrusion"
    assert note_code(continuity_note("Odran")) == "continuity_reintroduction"
    assert note_code("You named nobody at all.") == "other"
    assert len(set(NOTE_CODES.values())) == len(NOTE_CODES)


# -- the file -----------------------------------------------------------------------


def test_disabled_writes_nothing_and_makes_no_salt(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from engine.config import set_overlay

    monkeypatch.setattr(compliance, "_root", lambda: tmp_path)
    set_overlay({"telemetry": {"compliance": {"enabled": False}}})
    try:
        assert not compliance.enabled()
        with compliance.compliance_context("storyteller", session="abc"):
            compliance.record("call", outcome="ok")
            assert compliance.current()["session"] == ""
    finally:
        set_overlay(None)
    assert not list(tmp_path.iterdir())


def test_switched_off_writes_nothing(records) -> None:
    with compliance.switched_off():
        assert not compliance.enabled()
        compliance.record("turn", retries=0)
    assert compliance.enabled()
    assert records() == []


def test_the_file_rotates_and_keeps_keep(tmp_path: Path) -> None:
    from engine.persistence import jsonl

    for index in range(40):
        assert jsonl.append_rotating(tmp_path, "c.jsonl", {"i": index, "pad": "x" * 40}, max_bytes=200, keep=2)
    names = sorted(p.name for p in tmp_path.iterdir())
    assert names == ["c.jsonl", "c.jsonl.1", "c.jsonl.2"]
    newest = [json.loads(line)["i"] for line in (tmp_path / "c.jsonl").read_text(encoding="utf-8").splitlines()]
    older = [json.loads(line)["i"] for line in (tmp_path / "c.jsonl.1").read_text(encoding="utf-8").splitlines()]
    assert newest[-1] == 39 and older[-1] < newest[0]
    assert jsonl.rotated_path(tmp_path, 2, "c.jsonl") == tmp_path / "c.jsonl.2"


def test_an_append_that_cannot_be_written_never_raises(tmp_path: Path) -> None:
    from engine.persistence import jsonl

    blocker = tmp_path / "file"
    blocker.write_text("x", encoding="utf-8")
    assert jsonl.append_rotating(blocker, "c.jsonl", {"a": 1}, max_bytes=100, keep=1) is False


def test_hosted_mode_writes_one_file_per_process(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("engine.config.hosting_enabled", lambda: True)
    monkeypatch.setenv("CLOCKWORK_GAME", "clockwork-dark")
    assert compliance._file_name() == "compliance-clockwork-dark.jsonl"
    monkeypatch.delenv("CLOCKWORK_GAME")
    monkeypatch.setenv("CLOCKWORK_BUS_ROLE", "frontdoor")
    assert compliance._file_name() == "compliance-frontdoor.jsonl"
    monkeypatch.setattr("engine.config.hosting_enabled", lambda: False)
    assert compliance._file_name() == "compliance.jsonl"


def test_a_salt_with_a_newline_byte_is_written_as_it_is(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """v0.26.0 T13: the salt file is written in binary mode, so a 0x0A byte is not turned into CR LF on
    Windows (the file then held 33+ bytes, and a restart hashed every session differently)."""
    salt = bytes([10]) * 4 + bytes(range(100, 128))
    monkeypatch.setattr(compliance, "_root", lambda: tmp_path)
    monkeypatch.setattr(compliance, "_SALT", None)
    monkeypatch.setattr(compliance.os, "urandom", lambda n: salt[:n])
    one = compliance.session_hash("session-1")
    assert (tmp_path / "compliance.salt").read_bytes() == salt
    monkeypatch.setattr(compliance, "_SALT", None)
    assert compliance.session_hash("session-1") == one, "a restart reads the salt it hashed with"


def test_the_salt_is_made_once_per_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    monkeypatch.setattr(compliance, "_root", lambda: first)
    one = compliance.session_hash("session-1")
    assert one == compliance.session_hash("session-1") and len(one) == 12
    salt = (first / "compliance.salt").read_bytes()
    assert len(salt) == 32
    monkeypatch.setattr(compliance, "_SALT", None)
    assert compliance.session_hash("session-1") == one, "a restart reads the same salt"
    monkeypatch.setattr(compliance, "_root", lambda: second)
    assert compliance.session_hash("session-1") != one, "another storage root, another salt"
    assert compliance.session_hash("") == ""


# -- the writers ------------------------------------------------------------------------


class _Client:
    """A route client's stand-in: the responses in order, the calls kept."""

    def __init__(self, *responses: Any) -> None:
        self.responses = list(responses)
        self.calls: list[dict[str, Any]] = []

    def chat(self, messages: Any, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        answer = self.responses.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer


def _backend(compat: Any, native: Any):
    from engine.config import reset_config
    from engine.llm.backend import LMStudioBackend

    reset_config()
    backend = LMStudioBackend(compat=compat, native=native, prefer_native=True)
    backend._native_available = True
    return backend


def test_every_http_call_leaves_one_call_record_with_its_net(records) -> None:
    from engine.llm.events import LMSResponse

    starved = LMSResponse(content="", reasoning_content="...", finish_reason="length", model="C:/m/qwen3-4b.gguf",
                          output_tokens=3000, reasoning_tokens=3000, transport="openai")
    good = LMSResponse(content='{"narration": "x"}', finish_reason="stop", model="qwen3-4b", output_tokens=40,
                       transport="native")
    backend = _backend(_Client(starved), _Client(good))
    with compliance.compliance_context("storyteller", story="clockwork-dark", turn=3):
        backend.chat([{"role": "user", "content": "x"}], profile="big", response_format={"type": "json_object"})
    first, second = records()
    assert first["outcome"] == "starved" and first["starved"] is True and first["net"] == ""
    assert first["rung"] == 2 and first["model"] == "qwen3-4b.gguf" and first["finish_reason"] == "length"
    assert first["transport"] == "openai" and first["profile"] == "big" and first["provider"] == "lmstudio"
    assert second["net"] == "reasoning_off" and second["outcome"] == "ok" and second["input_tokens"] is None
    assert second["rung"] == 3 and second["output_tokens"] == 40 and second["role"] == "storyteller"


def test_a_grammared_answer_that_is_no_json_is_unparsed_and_a_refused_call_unavailable(records) -> None:
    import httpx

    from engine.llm.events import LMSResponse

    backend = _backend(_Client(LMSResponse(content="not json", finish_reason="stop"),
                               httpx.ConnectError("refused")), _Client())
    fmt = {"type": "json_schema", "json_schema": {"name": "storyteller_turn", "schema": {}}}
    backend.chat([{"role": "user", "content": "x"}], response_format=fmt)
    with pytest.raises(httpx.ConnectError):
        backend.chat([{"role": "user", "content": "x"}], response_format=fmt)
    unparsed, refused = records()
    assert unparsed["outcome"] == "unparsed" and unparsed["rung"] == 1
    assert refused["outcome"] == "unavailable" and refused["output_tokens"] is None


def test_recording_changes_no_request(records) -> None:
    """The same request bytes with the record on and off (the LM Studio golden pins them too)."""
    from engine.llm.events import LMSResponse

    sent = []
    for off in (False, True):
        compat = _Client(LMSResponse(content="{}", finish_reason="stop"))
        backend = _backend(compat, _Client())
        if off:
            with compliance.switched_off():
                backend.chat([{"role": "user", "content": "x"}], response_format={"type": "json_object"})
        else:
            backend.chat([{"role": "user", "content": "x"}], response_format={"type": "json_object"})
        sent.append(compat.calls)
    assert sent[0] == sent[1]


def test_a_stream_leaves_one_call_record(records) -> None:
    from engine.llm.events import LMSResponse

    class _Streamer(_Client):
        def chat_stream(self, messages: Any, **kwargs: Any):
            self.calls.append(kwargs)
            yield "hi"
            return LMSResponse(content="hi", finish_reason="stop", output_tokens=2, transport="native")

    backend = _backend(_Client(), _Streamer())
    with compliance.compliance_context("storyteller"):
        generator = backend.chat_stream([{"role": "user", "content": "x"}], profile="big")
        try:
            while True:
                next(generator)
        except StopIteration:
            pass
    (row,) = records()
    assert row["kind"] == "call" and row["transport"] == "native" and row["outcome"] == "ok"


def test_a_turn_record_keeps_codes_and_counts(records) -> None:
    with compliance.compliance_context("storyteller", story="clockwork-dark", turn=1) as ctx:
        compliance.record("call", provider="lmstudio", model="m.gguf", profile="big", outcome="ok")
    compliance.record_in(
        ctx, "turn",
        evaluation={"overall": 0.8, "passed": False, "notes": ["narrated arrival over a refused move"], "flag": True},
        retries=1, retry_reasons=["evaluator", "made-up"], fallback="", governance=[{"rule": "R003", "x": "y"}],
        intent_declared=True, intent_resolved=False, choices=3, choices_without_intent=2, schema_valid=True,
        conformed_away=["stat_changes"],
    )
    turn = records()[-1]
    assert turn["model"] == "m.gguf" and turn["profile"] == "big", "the turn names the model that narrated it"
    assert turn["evaluation"]["notes"] == ["arrival_over_refused_move"] and turn["evaluation"]["overall"] == 0.8
    assert turn["retry_reasons"] == ["evaluator", "other"] and turn["governance"] == ["R003"]
    assert turn["conformed_away"] == {"count": 1, "known": ["stat_changes"], "other": 0}


def test_a_flagship_turn_is_recorded(records) -> None:
    from engine.persistence import reset_save_store
    from engine.scenes.default_state import SessionStore, run_turn

    narration = "The oven ticks as it cools, and the room keeps the smell of the morning's bread. " * 2

    def llm(_messages: Any) -> str:
        return json.dumps({"narration": narration, "choices": [{"id": "a", "text": "Wait"},
                                                               {"id": "b", "text": "Ask again"}]})

    reset_save_store()
    try:
        session = SessionStore().create(seed=42, llm_fn=llm)
        run_turn(session, "The player chooses: Wait")
    finally:
        reset_save_store()
    turns = [r for r in records() if r["kind"] == "turn"]
    assert len(turns) == 1
    (turn,) = turns
    assert turn["role"] == "storyteller" and turn["story"] == "clockwork-dark" and turn["turn"] >= 1
    assert turn["choices"] == 2 and turn["choices_without_intent"] == 2 and turn["intent_declared"] is False
    assert turn["schema_valid"] is True and len(turn["session"]) == 12 and "passed" in turn["evaluation"]


def test_the_turns_memory_step_runs_under_the_summarizers_context(records, monkeypatch) -> None:
    """v0.26.0 T13 (review M1): `_record_memory` (the summarizer's model call) names the turn's story,
    turn and session -- before, it ran after every context had closed and inherited none."""
    from engine.persistence import reset_save_store
    from engine.scenes import default_state
    from engine.scenes.default_state import SessionStore, run_turn

    narration = "The oven ticks as it cools, and the room keeps the smell of the morning's bread. " * 2

    def llm(_messages: Any) -> str:
        return json.dumps({"narration": narration, "choices": [{"id": "a", "text": "Wait"},
                                                               {"id": "b", "text": "Ask again"}]})

    seen: list[dict[str, Any]] = []
    real = default_state._record_memory
    monkeypatch.setattr(default_state, "_record_memory",
                        lambda *a, **k: (seen.append(compliance.current()), real(*a, **k))[1])
    reset_save_store()
    try:
        session = SessionStore().create(seed=42, llm_fn=llm)
        run_turn(session, "The player chooses: Wait")
        want = compliance.session_hash(session.engine.state.session_id)
    finally:
        reset_save_store()
    (ctx,) = seen
    assert ctx["role"] == "summarizer" and ctx["story"] == "clockwork-dark" and ctx["turn"] >= 1
    assert ctx["session"] == want and len(want) == 12


def test_a_voiced_reply_is_recorded_with_its_check_names(records, receipts_active) -> None:
    from engine.social import voicing
    from tests.test_social_voicing import _good, _snapshot

    with compliance.compliance_context("texter", story="read-receipts"):
        for stub in (lambda m, f: _good(), lambda m, f: "not json"):
            trace: dict[str, Any] = {}
            reply = voicing.voice(_snapshot(), stub, trace)
            assert records() == [] or len(records()) == 1, "voice itself writes nothing"
            compliance.record("reply", **voicing.reply_record(reply, trace))
        assert voicing.reply_record(voicing.voice(_snapshot(), None, {}), {"asked": False}) is None
    first, second = records()
    assert first["kind"] == "reply" and first["role"] == "texter"
    assert first["attempts"] == 1 and first["outcome"] == "first_pass" and first["failures"] == []
    assert second["attempts"] == 2 and second["outcome"] == "fallback" and second["failures"] == ["unparsed", "unparsed"]


# -- the harness's off switch (I13) ------------------------------------------------------


def test_the_harness_turns_compliance_off() -> None:
    import sys

    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import scripts.simulate_social as sim

    assert compliance.enabled()
    with sim._quiet_summaries():
        assert not compliance.enabled()
    assert compliance.enabled()


def test_a_salt_another_process_made_is_read_never_replaced(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Review M1: the salt is made with O_EXCL, so a worker that finds one reads it."""
    import hashlib

    monkeypatch.setattr(compliance, "_root", lambda: tmp_path)
    monkeypatch.setattr(compliance, "_SALT", None)
    theirs = bytes(range(32))
    (tmp_path / "compliance.salt").write_bytes(theirs)
    assert compliance.session_hash("s") == hashlib.sha256(theirs + b"s").hexdigest()[:12]
    assert (tmp_path / "compliance.salt").read_bytes() == theirs
