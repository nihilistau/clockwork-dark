"""
The compliance report (v0.26.0 item 6, spec §7.3): a synthetic file of two
models and three roles, of known counts, and every column's value checked; a
malformed line counted in the footer. The script runs no model and writes
nothing.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import scripts.compliance_report as report  # noqa: E402


def _call(model: str, role: str, **over: Any) -> dict[str, Any]:
    row = {"v": 1, "ts": 1_800_000_000.0, "kind": "call", "role": role, "story": "clockwork-dark", "session": "",
           "turn": 1, "provider": "lmstudio", "model": model, "profile": "big", "transport": "native", "rung": 1,
           "latency_ms": 100, "input_tokens": 50, "output_tokens": 100, "reasoning_tokens": None,
           "finish_reason": "stop", "starved": False, "net": "", "outcome": "ok"}
    row.update(over)
    return row


def _turn(model: str, **over: Any) -> dict[str, Any]:
    row = {"v": 1, "ts": 1_800_000_000.0, "kind": "turn", "role": "storyteller", "story": "clockwork-dark",
           "session": "", "turn": 1, "provider": "lmstudio", "model": model, "profile": "big",
           "evaluation": {"overall": 0.8, "tone": 0.75, "passed": True, "notes": []}, "retries": 0,
           "retry_reasons": [], "fallback": "", "governance": [], "intent_declared": False, "intent_resolved": None,
           "choices": 3, "choices_without_intent": 3, "schema_valid": True}
    row.update(over)
    return row


def _reply(model: str, outcome: str, failures: list[str]) -> dict[str, Any]:
    return {"v": 1, "ts": 1_800_000_000.0, "kind": "reply", "role": "texter", "story": "read-receipts",
            "session": "", "turn": 0, "provider": "lmstudio", "model": model, "profile": "texter",
            "attempts": 1 + bool(failures), "failures": failures, "outcome": outcome}


def _write(folder: Path) -> None:
    rows = [
        # Model A, storyteller: four calls (one starved and its net), two turns.
        _call("A", "storyteller", latency_ms=100, output_tokens=100, reasoning_tokens=50),
        _call("A", "storyteller", latency_ms=200, output_tokens=None, starved=True, outcome="starved",
              finish_reason="length"),
        _call("A", "storyteller", latency_ms=300, output_tokens=300, reasoning_tokens=None, net="reasoning_off"),
        _call("A", "storyteller", latency_ms=400, output_tokens=200, outcome="unparsed"),
        _turn("A", retries=2, retry_reasons=["evaluator", "cut_short"], intent_declared=True, intent_resolved=False,
              choices=4, choices_without_intent=1, evaluation={"overall": 0.5, "tone": 0.5, "passed": False,
                                                               "notes": ["cast_intrusion"]}),
        _turn("A", retries=0, fallback="llm_unavailable", intent_declared=True, intent_resolved=True, choices=2,
              choices_without_intent=0, schema_valid=False),
        # Model A, planner: one call.
        _call("A", "planner", latency_ms=50),
        # Model B, texter: three replies, a scene.
        _reply("B", "first_pass", []),
        _reply("B", "corrected", ["plan_claimed"]),
        _reply("B", "fallback", ["plan_claimed", "another_person"]),
        {"v": 1, "ts": 1_800_000_000.0, "kind": "scene", "role": "texter", "story": "read-receipts", "session": "",
         "turn": 0, "provider": "lmstudio", "model": "B", "profile": "texter", "attempts": 1, "failures": [],
         "outcome": "first_pass"},
        # Before --since.
        _call("A", "storyteller", ts=1_000_000_000.0),
    ]
    folder.mkdir(parents=True, exist_ok=True)
    lines = [json.dumps(r) for r in rows[:6]] + ["{not json", "[1, 2]"] + [json.dumps(r) for r in rows[6:]]
    (folder / "compliance.jsonl").write_text("\n".join(lines[:5]) + "\n", encoding="utf-8")
    (folder / "compliance.jsonl.1").write_text("\n".join(lines[5:]) + "\n", encoding="utf-8")
    (folder / "compliance.salt").write_bytes(b"x" * 32)


def _groups(folder: Path, **kwargs: Any) -> dict[tuple[str, ...], dict[str, Any]]:
    from collections import Counter

    counts: Counter = Counter()
    by = kwargs.pop("by", ["role", "model"])
    summaries = report.build_report(report.read_records(report.record_files(folder), counts), by=by, **kwargs)
    out = {tuple(s[f] for f in by): s for s in summaries}
    out[("_counts",)] = dict(counts)
    return out


def test_every_column_of_a_known_file(tmp_path: Path) -> None:
    _write(tmp_path)
    groups = _groups(tmp_path, since=1_500_000_000.0)
    assert groups[("_counts",)] == {"files": 2, "records": 12, "malformed": 2}

    st = groups[("storyteller", "A")]
    assert (st["calls"], st["turns"], st["replies"], st["scenes"]) == (4, 2, 0, 0)
    assert st["schema_pass"] == 0.75 and st["turn_schema_valid"] == 0.5
    assert st["evaluator_pass"] == 0.5
    assert st["subscores"]["overall"] == 0.65 and st["subscores"]["tone"] == 0.625
    assert st["retries_mean"] == 1.0 and st["retries_p95"] == 2
    assert st["top_retry_reasons"] == [["cut_short", 1], ["evaluator", 1]]
    assert st["fallback_rate"] == 0.5
    assert st["refusal_rate"] == 0.5
    assert st["choices_without_intent"] == round(1 / 6, 3)
    assert st["starved"] == 0.25 and st["net_fired"] == 0.25
    assert st["latency_p50"] == 200 and st["latency_p95"] == 400
    assert st["tokens_out_mean"] == 200.0 and st["reasoning_share"] == round(50 / 600, 3)
    assert st["reply_first_pass"] is None and st["scene_first_pass"] is None

    planner = groups[("planner", "A")]
    assert planner["calls"] == 1 and planner["latency_p50"] == 50 and planner["turns"] == 0

    texter = groups[("texter", "B")]
    assert (texter["replies"], texter["scenes"], texter["calls"]) == (3, 1, 0)
    assert texter["reply_first_pass"] == round(1 / 3, 3) and texter["reply_corrected"] == round(1 / 3, 3)
    assert texter["reply_dropped"] == 0.0 and texter["reply_fallback"] == round(1 / 3, 3)
    assert texter["top_reply_failures"] == [["plan_claimed", 2], ["another_person", 1]]
    assert texter["fallback_rate"] == round(1 / 3, 3) and texter["scene_first_pass"] == 1.0


def test_since_story_and_role_filter(tmp_path: Path) -> None:
    _write(tmp_path)
    everything = _groups(tmp_path)
    assert everything[("storyteller", "A")]["calls"] == 5, "the old call counts without --since"
    only = _groups(tmp_path, story="read-receipts")
    assert set(only) == {("texter", "B"), ("_counts",)}
    role = _groups(tmp_path, role="planner", by=["model"])
    assert set(role) == {("A",), ("_counts",)} and role[("A",)]["calls"] == 1


def test_percentiles_index_sorted_whole_numbers() -> None:
    assert report.percentile([], 50) is None
    assert report.percentile([5], 95) == 5
    assert report.percentile(list(range(1, 101)), 95) == 95
    assert report.percentile([400, 100, 300, 200], 50) == 200


def test_the_script_prints_a_table_and_a_footer_and_writes_nothing(tmp_path: Path, capsys) -> None:
    _write(tmp_path)
    before = sorted((p.name, p.stat().st_size) for p in tmp_path.iterdir())
    assert report.main(["--path", str(tmp_path), "--since", "2027-01-01"]) == 0
    out = capsys.readouterr().out
    assert "storyteller" in out and "texter" in out and "2 malformed lines skipped" in out
    assert "failing checks plan_claimed 2, another_person 1" in out
    assert report.main(["--path", str(tmp_path), "--json", "--by", "model"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["malformed"] == 2 and {g["model"] for g in data["groups"]} == {"A", "B"}
    assert sorted((p.name, p.stat().st_size) for p in tmp_path.iterdir()) == before


def test_schema_pass_counts_only_grammared_answered_calls() -> None:
    """Review M4: a rung-3 call, an error and an unreachable server are not schema passes."""
    rows = [_call("C", "storyteller", rung=3), _call("C", "storyteller", outcome="error"),
            _call("C", "storyteller", outcome="unavailable"), _call("C", "storyteller", outcome="unparsed"),
            _call("C", "storyteller", rung=2)]
    (summary,) = report.build_report(rows, by=["model"])
    assert summary["calls"] == 5 and summary["schema_pass"] == 0.5
    (none,) = report.build_report([_call("D", "storyteller", rung=3)], by=["model"])
    assert none["schema_pass"] is None
