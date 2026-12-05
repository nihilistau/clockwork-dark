"""V1 -- the validator reports what the bounder dropped or clamped (v0.28.0 spec §6.4, §12.3)."""

from __future__ import annotations

import pytest
import yaml

from engine.games import validation

SEVEN = ("clockwork-dark", "wicked-garden", "neon-city", "hue-and-cry", "the-long-con", "dev-story",
         "read-receipts")

#: (slug, source, ref_id, code) for every V1 finding in a shipped story other than NEON CITY, recorded
#: by plan T3 and never silently fixed: each row has a CLAUDE.md Deliberately deferred row (spec §6.4).
#: Empty since T3 fix round 1: the one other finding (the Garden's `hospitality_dawn` break, -20 clamped to
#: -17) was written as -17, the value it always played at.
KNOWN_BOUND_DEBT: set[tuple[str, str, str, str]] = set()


def _v1(issues) -> list:
    return [i for i in issues if i.code in (validation.BOUND_DROPPED, validation.BOUND_CLAMPED)]


def test_a_dropped_stat_hook_is_an_error(tmp_path) -> None:
    from tests.test_story_content_integrity import _story

    path = tmp_path / "threads.yaml"
    path.write_text(yaml.safe_dump({"version": 1, "tags": [], "templates": {"dane": {
        "source": "x", "tags": [], "terms": "Four hundred.",
        "on_seal": [{"type": "stat", "stat": "gold", "delta": -400}]}}}), encoding="utf-8")
    found = _v1(validation.validate_story(_story(tmp_path, {"threads": str(path)})))
    assert any(i.code == validation.BOUND_DROPPED and i.ref_id == "dane" and "'stat'" in i.message
               and i.severity == "error" for i in found), [str(i) for i in found]


def test_a_clamped_gold_beat_is_an_error(tmp_path) -> None:
    from tests.test_story_content_integrity import _story

    decks = tmp_path / "scenes"
    decks.mkdir()
    (decks / "d.yaml").write_text(yaml.safe_dump({"id": "d", "draw": 1, "cards": [{
        "id": "C1", "title": "T", "text": "INTENT: x.", "beats": [{"id": "pay", "text": "Pay.",
        "gate": {"on_pass": {"effects": [{"type": "gold", "delta": 600}]}}}]}]}), encoding="utf-8")
    found = _v1(validation.validate_story(_story(tmp_path, {"decks": str(decks)})))
    assert any(i.code == validation.BOUND_CLAMPED and i.ref_id == "C1/pay" and "+600" in i.message
               for i in found), [str(i) for i in found]


def test_a_storys_own_bounds_and_values_are_read_without_activating_it(tmp_path) -> None:
    from tests.test_story_content_integrity import _story

    (tmp_path / "bounds.yaml").write_text(yaml.safe_dump({"ceilings": {"gold": 1500}}), encoding="utf-8")
    decks = tmp_path / "scenes"
    decks.mkdir()
    (decks / "d.yaml").write_text(yaml.safe_dump({"id": "d", "draw": 1, "cards": [{
        "id": "C1", "title": "T", "text": "INTENT: x.", "beats": [{"id": "pay", "text": "Pay.",
        "gate": {"on_pass": {"effects": [{"type": "gold", "delta": 600}]}}}]}]}), encoding="utf-8")
    found = _v1(validation.validate_story(_story(tmp_path, {"decks": str(decks),
                                                            "challenge_bounds": str(tmp_path / "bounds.yaml")})))
    assert found == [], [str(i) for i in found]


@pytest.mark.parametrize("slug", SEVEN)
def test_every_shipped_storys_bound_report_is_its_known_debt(slug: str) -> None:
    from engine.games import registry

    issues = validation.validate_story(registry.get(slug))
    found = {(slug, i.source, i.ref_id, i.code) for i in _v1(issues)}
    assert found == {row for row in KNOWN_BOUND_DEBT if row[0] == slug}


def test_neon_city_carries_no_bound_debt() -> None:
    assert not [row for row in KNOWN_BOUND_DEBT if row[0] == "neon-city"]


@pytest.mark.parametrize("slug", SEVEN)
def test_v1_is_independent_of_the_running_story(slug: str) -> None:
    """Review finding 1: the doctor and the studio validate every story while ONE is active; V1's set for a
    story is the same whichever story (or none) is running."""
    from engine.games import registry

    def found() -> set:
        return {(i.source, i.ref_id, i.code) for i in _v1(validation.validate_story(registry.get(slug)))}

    alone = found()
    for running in ("clockwork-dark", "wicked-garden", "hue-and-cry", "neon-city"):
        registry.activate(running)
        try:
            assert found() == alone, (slug, running)
        finally:
            registry.deactivate()


def test_the_validating_scope_is_reset_after_validation_even_when_it_raises(monkeypatch) -> None:
    """Review M1: V1's scope never outlives one story's bounding. A leaked scope would make the next turn on
    this thread bound its effects by another story's ceilings, so the reset is pinned, raise or no raise."""
    from engine.challenges import spec
    from engine.games import registry

    registry.activate("clockwork-dark")
    try:
        validation.validate_story(registry.get("neon-city"))
        assert spec._VALIDATING.get() is None
        assert spec.effect_ceilings()["gold"] == 25

        def boom(self) -> None:
            assert spec._VALIDATING.get() is not None  # the scope was entered
            raise RuntimeError("boom")

        monkeypatch.setattr(validation.StoryValidator, "_check_truncated_content", boom)
        with pytest.raises(RuntimeError, match="boom"):
            validation.StoryValidator(registry.get("neon-city")).check_truncated_content()
        assert spec._VALIDATING.get() is None
        assert spec.effect_ceilings()["gold"] == 25
    finally:
        registry.deactivate()


def test_a_clamped_opening_choice_is_an_error(tmp_path) -> None:
    """Review M2: an authored opening choice's effects pass the same bounder, so V1 reports them too."""
    from tests.test_story_content_integrity import _story

    entry = {"location_id": "a", "archetypes": [], "opening": {"narration": "x", "choices": [
        {"id": "a", "text": "Pay", "on_pass": {"text": "Paid.", "effects": [{"type": "gold", "delta": 600}]}}]}}
    found = _v1(validation.validate_story(_story(tmp_path, {}, {"entry": entry})))
    assert any(i.code == validation.BOUND_CLAMPED and i.ref_id == "entry.opening.a" for i in found), \
        [str(i) for i in found]
