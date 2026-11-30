"""
No play text reaches the compliance file (spec §7.2), modelled on tests/test_admin_no_play_text.py.

A SENTINEL is put in every place play text or a model-chosen string could
ride in: the player's name and typed action, the narration, a choice's words,
a top-level key the model invented, a server ``model`` id that is a path
through a sentinel directory, a free-text ``finish_reason``, an evaluator note,
a READ RECEIPTS player's name and messages and a texter's bubble. None of it
may reach the file; the file must not be empty either. The hosted half (one
file per process, the same scan) is ``tests/test_admin_no_play_text.py``'s
``test_no_compliance_record_holds_play_text``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tests.social_fixtures import receipts_active  # noqa: F401

SENTINEL = "ZZQX-SENTINEL"


def _text(root: Path) -> str:
    return "".join(p.read_text(encoding="utf-8") for p in sorted(root.rglob("compliance*.jsonl*")))


def test_no_sentinel_reaches_the_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from engine.telemetry import compliance

    monkeypatch.setattr(compliance, "_root", lambda: tmp_path)
    with compliance.compliance_context("storyteller", story="clockwork-dark", turn=1):
        compliance.record("call", transport="native", rung=1, latency_ms=12, input_tokens=1, output_tokens=2,
                          reasoning_tokens=None, finish_reason=f"{SENTINEL} stop", starved=False, net="",
                          outcome="ok", conformed_away=compliance.conformed_away([f"{SENTINEL} key", "narration"]),
                          model=compliance.model_name(f"C:/Users/{SENTINEL}/models/qwen3-4b.gguf"),
                          provider="lmstudio", profile="big")
        compliance.record("turn", evaluation={"passed": True, "notes": [f"{SENTINEL} note"]},
                          retries=0, retry_reasons=[], fallback="", governance=[], intent_declared=True,
                          intent_resolved=True, choices=3, choices_without_intent=1, schema_valid=True)
    text = _text(tmp_path)
    assert text and SENTINEL not in text
    rows = [json.loads(line) for line in text.splitlines()]
    assert rows[0]["model"] == "qwen3-4b.gguf" and rows[0]["finish_reason"] == "other"
    assert rows[0]["conformed_away"] == {"count": 2, "known": ["narration"], "other": 1}
    assert rows[1]["evaluation"]["notes"] == ["other"]


def test_a_string_the_writer_did_not_reduce_is_reduced_anyway(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The writer holds every closed field to its set, whatever a caller passed (I8)."""
    from engine.telemetry import compliance

    monkeypatch.setattr(compliance, "_root", lambda: tmp_path)
    compliance.record("call", model=f"/srv/{SENTINEL}/m.gguf", provider=SENTINEL, profile=SENTINEL,
                      transport=SENTINEL, net=SENTINEL, outcome=SENTINEL, conformed_away=[SENTINEL])
    compliance.record("reply", failures=[SENTINEL, "unparsed"], outcome=SENTINEL)
    compliance.record("turn", governance=[{"rule": SENTINEL}], fallback=SENTINEL, retry_reasons=[SENTINEL],
                      session=SENTINEL, story=SENTINEL, role=SENTINEL)
    text = _text(tmp_path)
    assert text and SENTINEL not in text and SENTINEL.lower() not in text.lower()


def test_a_voiced_reply_and_a_backend_call_hold_no_sentinel(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, receipts_active
) -> None:
    """
    A backend call whose server answers with a sentinel model path and finish
    reason (its request and an invented key carrying it too), and a READ
    RECEIPTS reply (the player's name and job, the texter's bubble): the file
    holds both records and no sentinel.
    """
    from engine.config import reset_config
    from engine.llm.backend import LMStudioBackend
    from engine.llm.events import LMSResponse
    from engine.social import voicing
    from engine.telemetry import compliance
    from tests.test_social_voicing import _good, _snapshot

    monkeypatch.setattr(compliance, "_root", lambda: tmp_path)

    # A READ RECEIPTS reply first (its story is active): the player's words and the bubble carry it.
    snap = _snapshot(player={"name": SENTINEL, "age": 29, "sex": "female", "neighbourhood": "harbourside",
                             "looking_for": "long_term", "hobbies": ["climbing"], "attributes": {"job": SENTINEL}})
    with compliance.compliance_context("texter", story="read-receipts", session=f"{SENTINEL}-session"):
        trace: dict[str, Any] = {}
        reply = voicing.voice(snap, lambda m, f: _good(f"{SENTINEL} how was your day?"), trace)
        compliance.record("reply", **voicing.reply_record(reply, trace))

    # A backend call: the server's model id is a path through the sentinel, its finish reason free text.
    class _Client:
        def chat(self, messages: Any, **kwargs: Any) -> Any:
            return LMSResponse(content=json.dumps({"narration": SENTINEL, f"{SENTINEL}": 1}),
                               model=f"/home/{SENTINEL}/models/qwen3-4b.gguf", finish_reason=f"{SENTINEL}",
                               output_tokens=12, transport="native")

    reset_config()
    backend = LMStudioBackend(compat=_Client(), native=_Client(), prefer_native=True)
    backend._native_available = True
    with compliance.compliance_context("storyteller", story="clockwork-dark", turn=1, session=SENTINEL):
        backend.chat([{"role": "user", "content": SENTINEL}], response_format={"type": "json_object"},
                     label=SENTINEL)

    text = _text(tmp_path)
    kinds = {json.loads(line)["kind"] for line in text.splitlines()}
    assert {"reply", "call"} <= kinds, kinds
    assert SENTINEL not in text and SENTINEL.lower() not in text.lower()


def test_a_played_flagship_turn_holds_no_sentinel(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A real flagship turn whose narration, choices, an invented key, the player's name and action carry it."""
    from engine.persistence import reset_save_store
    from engine.scenes.default_state import SessionStore, run_turn
    from engine.telemetry import compliance

    monkeypatch.setattr(compliance, "_root", lambda: tmp_path)
    narration = f"{SENTINEL} hums by the birch trunks while the light goes amber over the clearing. " * 3

    def llm(_messages: Any) -> str:
        return json.dumps({"narration": narration,
                           "choices": [{"id": "a", "text": f"Follow {SENTINEL}"}, {"id": "b", "text": "Wait"}],
                           SENTINEL: {"claim": SENTINEL}, "stat_changes": {SENTINEL: 50}})

    reset_save_store()
    try:
        session = SessionStore().create(seed=42, llm_fn=llm, player_name=SENTINEL[:12])
        run_turn(session, f"The player says: {SENTINEL}")
    finally:
        reset_save_store()

    text = _text(tmp_path)
    kinds = {json.loads(line)["kind"] for line in text.splitlines()}
    assert "turn" in kinds, kinds
    assert SENTINEL not in text
    assert SENTINEL.lower() not in text.lower()
    assert SENTINEL[:12] not in text


def test_a_conformed_away_sentinel_key_is_counted_never_named(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Review M5: a turn whose reply `conform` stripped of an invented key, through the turn writer itself."""
    from types import SimpleNamespace

    from engine.agents.evaluator import EvaluationResult
    from engine.agents.storyteller import conform_turn
    from engine.llm.schemas import storyteller_turn_schema
    from engine.scenes.default_state import _record_turn_compliance
    from engine.telemetry import compliance

    monkeypatch.setattr(compliance, "_root", lambda: tmp_path)
    parsed = conform_turn({"narration": "x" * 240, "choices": [{"id": "a", "text": "Wait"}, {"id": "b", "text": "Go"}],
                           SENTINEL: {"claim": SENTINEL}}, storyteller_turn_schema())
    result = SimpleNamespace(parsed=parsed, choices=parsed["choices"], llm_unavailable=False, prose_fallback=False,
                             evaluation=EvaluationResult(0.8, 0.75, 0.8, 1.0, 1.0, 1.0, 1.0, True), retries=0,
                             retry_reasons=[], governance=[])
    with compliance.compliance_context("storyteller", story="clockwork-dark", turn=1) as ctx:
        pass
    _record_turn_compliance(ctx, result, None, {}, None)
    text = _text(tmp_path)
    assert SENTINEL not in text
    (row,) = [json.loads(line) for line in text.splitlines()]
    assert row["conformed_away"] == {"count": 1, "known": [], "other": 1}
