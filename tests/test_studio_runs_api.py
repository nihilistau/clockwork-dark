"""Studio's Runs routes over the turn journal (v0.26.0 T11, spec §6.5)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from flask import Flask

from engine.persistence.saves import SaveStore
from engine.studio import api as studio_api
from engine.studio import studio_blueprint
from tests.test_replay_branch import _played

BASE = "/api/studio/runs/clockwork-dark"


@pytest.fixture
def run(tmp_path, monkeypatch):
    """Three narrated flagship turns on a store under ``tmp_path``, and a client with only Studio."""
    session, store = _played(tmp_path, monkeypatch)
    monkeypatch.setattr(studio_api, "_store_for", lambda slug: SaveStore(root=tmp_path, slug=slug))
    app = Flask(__name__)
    app.register_blueprint(studio_blueprint())
    app.config.update(TESTING=True)
    return app.test_client(), session.save_id, tmp_path


def test_the_list_route_returns_the_save_with_its_turns(run) -> None:
    client, save_id, _ = run
    body = client.get(BASE).get_json()
    rows = body["saves"]
    assert [r["save_id"] for r in rows] == [save_id]
    assert rows[0]["turns"] == 3
    assert rows[0]["branched_from"] is None
    assert {"name", "updated_at"} <= set(rows[0])


def test_the_turns_route_pages_and_summarises(run) -> None:
    client, save_id, _ = run
    body = client.get(f"{BASE}/{save_id}/turns").get_json()
    rows = body["rows"]
    assert [r["turn"] for r in rows] == [1, 2, 3]
    for row in rows:
        for heavy in ("tool_receipts", "negotiation", "evaluation"):
            assert heavy not in row
        assert {"day", "hour", "location_id", "label", "markers", "checkpoint", "pivotal"} <= set(row)
    assert "checkpoint" in rows[1]["markers"]
    assert body["more"] is False
    ranged = client.get(f"{BASE}/{save_id}/turns?from=2&to=2").get_json()["rows"]
    assert [r["turn"] for r in ranged] == [2]


def test_the_turns_route_pages_at_200(run) -> None:
    client, save_id, tmp_path = run
    folder = SaveStore(root=tmp_path, slug="clockwork-dark").path_for(save_id)
    journal = folder / "turns.jsonl"
    with open(journal, "a", encoding="utf-8") as out:
        for n in range(4, 504):
            out.write(json.dumps({"turn": n, "day": 1, "hour": 8, "location_id": "x", "offered": [],
                                  "chosen": {"label": "L", "intent": None}}) + "\n")
    body = client.get(f"{BASE}/{save_id}/turns").get_json()
    assert len(body["rows"]) == 200 and body["more"] is True and body["next"] == 201
    tail = client.get(f"{BASE}/{save_id}/turns?from=201").get_json()
    assert tail["rows"][0]["turn"] == 201


def test_the_one_turn_route_returns_the_full_row_and_the_narration(run) -> None:
    client, save_id, _ = run
    body = client.get(f"{BASE}/{save_id}/turns/2").get_json()
    assert body["checkpoint"] is True
    row = body["row"]
    assert row["turn"] == 2 and "tool_receipts" in row and "evaluation" in row
    assert row["tool_receipts"][0]["skill"] == "move_to"
    assert body["receipt_lines"] and isinstance(body["receipt_lines"][0], str)
    assert "holds its breath" in body["narration"]
    assert client.get(f"{BASE}/{save_id}/turns/99").status_code == 404


def test_branch_returns_a_new_save(run) -> None:
    client, save_id, _ = run
    reply = client.post(f"{BASE}/{save_id}/branch", json={"turn": 2})
    assert reply.status_code == 200
    new_id = reply.get_json()["save_id"]
    assert new_id and new_id != save_id
    listed = client.get(BASE).get_json()["saves"]
    branched = [r for r in listed if r["save_id"] == new_id][0]
    assert branched["branched_from"] == {"save_id": save_id, "turn": 2}


def test_a_turn_with_no_checkpoint_is_refused_with_the_engines_words(run) -> None:
    client, save_id, _ = run
    for path, body in (("branch", {"turn": 99}),
                       ("whatif", {"turn": 99, "choice_index": 0, "horizon_days": 2})):
        reply = client.post(f"{BASE}/{save_id}/{path}", json=body)
        assert reply.status_code == 400
        assert "has no checkpoint" in reply.get_json()["error"]


def test_whatif_returns_the_projection(run) -> None:
    client, save_id, _ = run
    reply = client.post(f"{BASE}/{save_id}/whatif", json={"turn": 2, "choice_index": 1, "horizon_days": 2})
    assert reply.status_code == 200, reply.get_json()
    body = reply.get_json()
    assert {"taken", "not_taken", "deltas", "steps", "ms", "notes"} <= set(body)
    assert body["taken"]["label"] == "Go one way" and body["not_taken"]["label"] == "Go the other"
    bad = client.post(f"{BASE}/{save_id}/whatif", json={"turn": 2, "choice_index": 7, "horizon_days": 2})
    assert bad.status_code == 400 and "no offered choice" in bad.get_json()["error"]


def test_a_replay_that_fails_past_its_refusals_answers_json_with_a_reference(run, monkeypatch) -> None:
    """v0.26.0 T13 (review M4): a fork that reaches a guard or a malformed checkpoint answers a JSON 500
    naming the failure and a logged reference, never Flask's HTML error page."""
    from engine.game import forkstate
    from engine.persistence import replay

    client, save_id, _ = run

    def escaped(*_a, **_k):
        raise forkstate.ForkEscaped("SaveStore.save")

    def malformed(*_a, **_k):
        raise KeyError("state")

    monkeypatch.setattr(replay, "branch", escaped)
    monkeypatch.setattr(replay, "whatif", malformed)
    for path, body, name in (("branch", {"turn": 2}, "ForkEscaped"),
                             ("whatif", {"turn": 2, "choice_index": 1, "horizon_days": 2}, "KeyError")):
        reply = client.post(f"{BASE}/{save_id}/{path}", json=body)
        assert reply.status_code == 500 and reply.is_json, reply.data[:200]
        error = reply.get_json()
        assert name in error["error"] and error["ref"] in error["error"] and len(error["ref"]) == 8


def test_an_unknown_save_is_404_and_a_separator_is_refused(run) -> None:
    client, _save_id, _ = run
    assert client.get(f"{BASE}/nosuchsave1/turns").status_code == 404
    assert client.get(f"{BASE}/nosuchsave1/turns/1").status_code == 404
    assert client.post(f"{BASE}/nosuchsave1/branch", json={"turn": 1}).status_code == 404
    assert client.post(f"{BASE}/nosuchsave1/whatif", json={"turn": 1, "choice_index": 0}).status_code == 404
    for bad in ("..", "a%5Cb", "a%2Fb", "..%5C..", "C%3A"):
        assert client.get(f"{BASE}/{bad}/turns").status_code in (400, 404), bad
    assert client.get("/api/studio/runs/..%5Cx").status_code in (400, 404)
    assert client.get("/api/studio/runs/no-such-story").status_code == 404


def test_the_routes_are_absent_in_hosted_mode(monkeypatch, tmp_path: Path) -> None:
    from tests.hosted_app import build, teardown

    try:
        hosted = build(monkeypatch, tmp_path)
        rules = {r.rule for r in hosted.app.url_map.iter_rules()}
        assert not [r for r in rules if r.startswith("/api/studio")]
    finally:
        teardown()
