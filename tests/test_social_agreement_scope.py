"""Item 1 (spec §3.4): a negation cancels a claim only in its own clause; the nearest person-word is
the subject. Every row of the committed corpus, plus the player's own words."""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest
import yaml

from tests.social_fixtures import receipts_active  # noqa: F401

HERE = Path(__file__).parent / "fixtures" / "social_agreement"
CORPUS = yaml.safe_load((HERE / "scope_corpus.yaml").read_text(encoding="utf-8"))
BEFORE = json.loads((HERE / "scope_before_v0250.json").read_text(encoding="utf-8"))

#: Phrases the corpus's texts lean on that READ RECEIPTS' shipped tables do not hold (v0.26.0 T1): R2's
#: "see you at" (relationships.yaml `meet_claims`) and P3/P4's "i'll text you tonight" (promises.yaml
#: `phrases.me.tonight`, which ships "i'll message you tonight"). Both files are in `FULL_MEASURED_DATA`, so
#: no value moves there; the corpus measures how far a negation and a subject reach, not phrase coverage, so
#: the test lays the phrases over a COPY of the loaded data and every row runs through the real check.
EXTRA_PHRASES = {("relationships", "meet_claims", "any"): ["see you at"],
                 ("promises", "phrases", "me", "tonight"): ["i'll text you tonight"]}


@pytest.fixture
def corpus_phrases(receipts_active, monkeypatch):
    import copy

    from engine import social

    real = social.data
    tables = {name: copy.deepcopy(real(name)) for name in {key[0] for key in EXTRA_PHRASES}}
    for (name, *path), extra in EXTRA_PHRASES.items():
        node = tables[name]
        for key in path[:-1]:
            node = node[key]
        for phrase in extra:   # review minor 4: the overlay must not outlive the shipped phrase
            assert phrase not in node[path[-1]], (
                f"{name}.yaml now ships {phrase!r}: remove its EXTRA_PHRASES row")
        node[path[-1]] = list(node[path[-1]]) + extra
    monkeypatch.setattr(social, "data", lambda name: tables[name] if name in tables else real(name))


def _failing(row: dict) -> list[str]:
    from engine.social import agreement

    case = {**CORPUS["bases"][row["check"]], **CORPUS["people"], "reply": {"bubbles": [{"text": row["text"]}]}}
    return sorted({f.check for f in agreement.check(case["reply"], agreement.decision_of(case),
                                                    agreement.view_of(case))})


@pytest.mark.parametrize("row", CORPUS["texter"], ids=lambda r: r["id"])
def test_a_texter_case_meets_its_expectation(corpus_phrases, row: dict) -> None:
    failing = _failing(row)
    if row["expect"] == "fail":
        assert row["check"] in failing, (row["id"], failing)
    else:
        assert row["check"] not in failing, (row["id"], failing)


@pytest.fixture
def maya(receipts_active):
    from engine.social import agreement

    view = agreement.view_of({"stage": "numbers", "contacts": ["Priya"],
                              "person": {**CORPUS["people"]["person"], "age": 29, "neighbourhood": "harbourside"}})
    return dataclasses.replace(view, companion=agreement.companion_words(view.person))


@pytest.mark.parametrize("row", CORPUS["scene"], ids=lambda r: r["id"])
def test_a_scene_case_fails_exactly_its_checks(maya, row: dict) -> None:
    from engine.social import agreement

    found = sorted({f.check for f in agreement.check_scene_prose(row["text"], maya, {})})
    assert found == sorted(row["fails"]), (
        row["id"], found, row.get("reason", ""))   # C4 is today's result, never xfail (spec §3.4)


@pytest.mark.parametrize("row", CORPUS["player"], ids=lambda r: r["id"])
def test_the_players_own_words_scope_the_same_way(corpus_phrases, row: dict) -> None:
    from engine import social
    from engine.social import agreement, promises

    if row["kind"] == "running_late":
        phrases = tuple(str(p) for p in social.data("plans").get("running_late") or ())
        assert bool(agreement.stated(row["text"], phrases)) is row["records"], row["id"]
    else:
        assert (promises.phrase_match(row["text"]) is not None) is row["records"], row["id"]


def test_the_before_recording_is_the_window(receipts_active) -> None:
    """The v0.25.0 results T0 recorded: the window missed every N case and eight F cases (spec §1.1)."""
    assert sum(1 for r in CORPUS["texter"] if r["id"].startswith("N") and r["check"] in BEFORE[r["id"]]) == 14
    missed = [r["id"] for r in CORPUS["texter"] if r["id"].startswith("F") and r["check"] not in BEFORE[r["id"]]]
    assert set(missed) == {"F2", "F3", "F4", "F5", "F6", "F7", "F10", "F16"}, missed


#: Fix round 1 (review minors 1 and 2): a clock time is no clause break, and `commitment_claimed`'s parts
#: break where every other site's clauses do (a dash, a colon), each pair (check, text, fails its check?).
BOUNDARY_ROWS = [
    ("plan_claimed", "I don't think at 7:30 I can see you tonight", False),
    ("plan_claimed", "I really don't think I can see you at 7:30 tonight, sorry", False),
    ("commitment_claimed", "I can't — let's move in together", True),
    ("commitment_claimed", "I can't - let's move in together", True),
    ("commitment_claimed", "I can't: let's move in together", True),
    ("commitment_claimed", "honestly my love, will you marry me", True),
    ("commitment_claimed", "I'm not at all sure we should be exclusive", False),
]


@pytest.mark.parametrize("check,text,fails", BOUNDARY_ROWS, ids=lambda v: v if isinstance(v, str) else None)
def test_a_clause_boundary_is_read_the_same_at_every_site(receipts_active, check: str, text: str,
                                                          fails: bool) -> None:
    row = {"check": check, "text": text}
    assert (check in _failing(row)) is fails, (text, _failing(row))


def test_a_clock_time_is_not_a_break(receipts_active) -> None:
    from engine.social import agreement

    assert agreement._Clause("see you at 7:30 tonight").breaks == ()
    assert agreement._Clause("not tonight: see you tomorrow").breaks == (2,)
