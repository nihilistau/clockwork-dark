"""
A story's start hour (v0.29.0 E1, spec §6.1, §12.3): `entry.start_hour` in `game.yaml`.

A new run is BORN at the declared hour -- GameState's keyword, as READ RECEIPTS' `creation.yaml` hour has
been since v0.22.0 -- not advanced to it, so no hunger accrues, no clock fires and no event rolls. A story
that declares nothing keeps the dataclass default (08:00), and a phone story keeps its creation hour. The
seam lands on a temp manifest (dev-story's, with the key added); no story declares it in this task.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest

from engine.games import registry, validation
from tests import flagship_overhaul_recorder as rec
from tests.test_story_content_integrity import _story

#: The save keys a start hour may move: the clock itself, nothing derived from it (day and hour are
#: properties, not save fields; a birth runs no `advance_time`).
MOVED_BY_THE_HOUR = {"world_clock_hours"}

#: A run's own identity (`GameState.session_id`, a uuid4 per state): two undeclared runs differ in it too.
PER_RUN = {"session_id"}


def _moved(a: dict[str, Any], b: dict[str, Any]) -> set[str]:
    return {k for k in set(a) | set(b) if a.get(k) != b.get(k)}


def _with_start_hour(monkeypatch: pytest.MonkeyPatch, hour: Any) -> None:
    base = registry.get("dev-story")
    assert base is not None
    declared = dataclasses.replace(base, entry={**base.entry, "start_hour": hour})
    monkeypatch.setattr(registry, "entry_manifest", lambda: declared)


def _new_game() -> Any:
    from engine.game import procgen

    return procgen.new_game_state(player_name="Ash", seed=7)


def test_a_declared_start_hour_sets_a_new_games_clock_and_nothing_else(monkeypatch: pytest.MonkeyPatch) -> None:
    with rec.active("dev-story"):
        plain = _new_game().to_save_dict()
        again = _new_game().to_save_dict()
        _with_start_hour(monkeypatch, 15)
        state = _new_game()
    assert state.world_clock_hours == 15.0
    assert state.world_day == 1
    assert state.world_hour == 15
    declared = state.to_save_dict()
    assert plain["world_clock_hours"] == 8.0
    assert _moved(plain, again) <= PER_RUN
    moved = _moved(plain, declared) - PER_RUN
    assert moved == MOVED_BY_THE_HOUR, sorted(moved)


def test_an_undeclared_start_hour_keeps_the_default() -> None:
    manifest = registry.get("dev-story")
    assert manifest is not None and manifest.start_hour is None
    with rec.active("dev-story"):
        assert _new_game().world_clock_hours == 8.0


def test_a_declared_hour_survives_a_save_and_an_older_save_keeps_its_own(monkeypatch: pytest.MonkeyPatch) -> None:
    """The hour is read at birth only: a run born at 15 resumes at 15, and a run born before the story
    declared an hour (08:00) resumes at 08:00 under the declaring manifest -- THE LONG CON's v0.28.0 saves."""
    from engine.game.state import GameState

    with rec.active("dev-story"):
        older = _new_game().to_save_dict()
        _with_start_hour(monkeypatch, 15)
        born = _new_game().to_save_dict()
        assert GameState.from_dict(born).world_clock_hours == 15.0
        resumed = GameState.from_dict(older)
        assert resumed.world_clock_hours == 8.0
        assert (resumed.world_day, resumed.world_hour) == (1, 8)


def test_a_social_storys_creation_hour_is_unchanged() -> None:
    assert rec.start_hour("read-receipts") == 19.0


def test_a_start_hour_beside_paths_social_is_ignored_at_birth(monkeypatch: pytest.MonkeyPatch) -> None:
    """READ RECEIPTS' manifest given `start_hour: 3` (a monkeypatched copy, never the live tree) is still born
    at its `creation.yaml` 19:00: the social branch reads its own hour and never this key. The validator
    refuses the pair (`test_the_validator_refuses_a_start_hour_beside_paths_social`); this pins the runtime."""
    base = registry.get("read-receipts")
    assert base is not None and base.paths.get("social")
    declared = dataclasses.replace(base, entry={**base.entry, "start_hour": 3})
    assert declared.start_hour == 3
    monkeypatch.setattr(registry, "entry_manifest", lambda: declared)
    assert registry.entry_start_hour() == 3
    assert rec.start_hour("read-receipts") == 19.0


@pytest.mark.parametrize("bad", [24, -1, "15", 15.5, True])
def test_the_validator_refuses_a_bad_start_hour(tmp_path: Path, bad: Any) -> None:
    base = _story(tmp_path, {})
    manifest = dataclasses.replace(base, entry={**base.entry, "start_hour": bad})
    assert manifest.start_hour is None
    checker = validation.StoryValidator(manifest)
    checker.check_start_hour()
    rows = [(i.source, i.ref_id, i.severity) for i in checker.issues]
    assert rows == [("game.yaml", "entry.start_hour", "error")], checker.issues
    assert repr(bad) in checker.issues[0].message


def test_the_validator_refuses_a_start_hour_beside_paths_social(tmp_path: Path) -> None:
    base = _story(tmp_path, {})
    manifest = dataclasses.replace(base, entry={**base.entry, "start_hour": 15},
                                   paths={**base.paths, "social": str(tmp_path / "social")})
    checker = validation.StoryValidator(manifest)
    checker.check_start_hour()
    assert len(checker.issues) == 1 and checker.issues[0].severity == "error", checker.issues
    message = checker.issues[0].message
    assert "entry.start_hour" in message and "paths.social" in message


def test_an_int_start_hour_is_clean(tmp_path: Path) -> None:
    base = _story(tmp_path, {})
    manifest = dataclasses.replace(base, entry={**base.entry, "start_hour": 15})
    assert manifest.start_hour == 15
    checker = validation.StoryValidator(manifest)
    checker.check_start_hour()
    assert checker.issues == []


def test_validate_story_reports_a_bad_start_hour(tmp_path: Path) -> None:
    base = _story(tmp_path, {})
    manifest = dataclasses.replace(base, entry={**base.entry, "start_hour": 24})
    issues = validation.validate_story(manifest)
    assert any(i.ref_id == "entry.start_hour" and i.severity == "error" for i in issues), issues
