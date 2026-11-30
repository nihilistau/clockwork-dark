"""The scope corpus's results on a tree (spec §3.5 "before"): {case id: [failing check names]}."""

from __future__ import annotations

import json
import os
from pathlib import Path

import yaml

from tests.social_fixtures import receipts_active  # noqa: F401

CORPUS = Path(__file__).parent / "fixtures" / "social_agreement" / "scope_corpus.yaml"
BEFORE = Path(__file__).parent / "fixtures" / "social_agreement" / "scope_before_v0250.json"
RECORD = os.environ.get("CLOCKWORK_FLAGSHIP_RECORD") == "1"


def results() -> dict[str, list[str]]:
    from engine.social import agreement

    corpus = yaml.safe_load(CORPUS.read_text(encoding="utf-8"))
    out: dict[str, list[str]] = {}
    for row in corpus["texter"]:
        case = {**corpus["bases"][row["check"]], **corpus["people"], "reply": {"bubbles": [{"text": row["text"]}]}}
        out[row["id"]] = sorted({f.check for f in agreement.check(case["reply"], agreement.decision_of(case),
                                                                  agreement.view_of(case))})
    return out


def test_the_scope_before_is_recorded_or_made_now(receipts_active) -> None:
    if RECORD:
        BEFORE.write_text(json.dumps(results(), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    assert BEFORE.is_file()
