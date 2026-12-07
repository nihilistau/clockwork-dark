"""
The other six stories are byte-identical to v0.24.0 (spec §11.3, §12.5).

Against the recording plan T0 made from the v0.24.0 tree
(``tests/flagship_overhaul_recorder.py``). The flagship is held at its
OPENINGS only (plan decision 8): its four new people change who is present,
and so the turn schema's ``npc_id`` enum, from T4 on.
"""

from __future__ import annotations

import json
import os

import pytest

from tests import flagship_overhaul_recorder as rec

RECORD = os.environ.get("CLOCKWORK_FLAGSHIP_RECORD") == "1"


def test_the_v0240_recording_exists_or_is_made_now() -> None:
    """Under CLOCKWORK_FLAGSHIP_RECORD=1 (plan T0, in the v0.24.0 worktree) this WRITES the recording."""
    if RECORD:
        rec.refuse_a_dirty_tree()
        rec.FIXTURE.parent.mkdir(parents=True, exist_ok=True)
        rec.FIXTURE.write_text(json.dumps(rec.record_all(), indent=1, sort_keys=True) + "\n",
                               encoding="utf-8")
    assert rec.FIXTURE.is_file(), "plan T0 records this from 3c6882f"


def test_the_recorder_refuses_a_dirty_tree() -> None:
    """T14 review (d6): an uncommitted change under engine/ or games/ stops a re-recording, by name."""
    with pytest.raises(pytest.fail.Exception, match="engine/game/clock.py"):
        rec.refuse_a_dirty_tree(lambda: " M engine/game/clock.py\n?? games/x/new.yaml\n")
    rec.refuse_a_dirty_tree(lambda: " M docs/GOVERNANCE.md\n?? tests/new_test.py\n")   # outside: passes
    rec.refuse_a_dirty_tree(lambda: "")


#: Entries v0.28.0 moves on purpose, each with its reason (spec §4.4: only an entry whose `counts`
#: show a verb over eight may appear here). None against v0270.json.
SANCTIONED_ENTRIES: dict[str, str] = {}


def test_the_v0250_recording_exists_or_is_made_now() -> None:
    if RECORD:
        rec.refuse_a_dirty_tree()
        rec.FIXTURE_V0250.parent.mkdir(parents=True, exist_ok=True)
        rec.FIXTURE_V0250.write_text(json.dumps(rec.record_all_v0250(), indent=1, sort_keys=True) + "\n",
                                     encoding="utf-8")
    assert rec.FIXTURE_V0250.is_file(), "plan T0 records this from b4542f8"


def test_the_v0260_recording_exists_or_is_made_now() -> None:
    if os.environ.get("CLOCKWORK_GARDEN_RECORD") == "1":
        rec.FIXTURE_V0260.parent.mkdir(parents=True, exist_ok=True)
        rec.FIXTURE_V0260.write_text(json.dumps(rec.record_all_v0260(), indent=1, sort_keys=True) + "\n",
                                     encoding="utf-8")
    assert rec.FIXTURE_V0260.is_file(), "plan T0 records this from 20daffd"


def _at_v0270() -> None:
    """Review finding 14: the v0.27.0 baselines are written only from a clean tree at b8f0cfb."""
    import subprocess

    rec.refuse_a_dirty_tree()
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    assert head.startswith("b8f0cfb"), f"v0270 recordings are made at b8f0cfb only, not {head}"


def test_the_v0270_recording_exists_or_is_made_now() -> None:
    if os.environ.get("CLOCKWORK_NEON_RECORD") == "1":
        _at_v0270()
        rec.FIXTURE_V0270.parent.mkdir(parents=True, exist_ok=True)
        rec.FIXTURE_V0270.write_text(json.dumps(rec.record_all_v0270(), indent=1, sort_keys=True) + "\n",
                                     encoding="utf-8")
    assert rec.FIXTURE_V0270.is_file(), "plan T0 records this from b8f0cfb"


def _at_v0280() -> None:
    """The v0.28.0 baselines are written only from a clean tree at a39569e (v0.28.0 plan review finding 14's rule)."""
    import subprocess

    rec.refuse_a_dirty_tree()
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    assert head.startswith("a39569e"), f"v0280 recordings are made at a39569e only, not {head}"


def test_the_v0280_recording_exists_or_is_made_now() -> None:
    if os.environ.get("CLOCKWORK_LONG_CON_RECORD") == "1":
        _at_v0280()
        rec.FIXTURE_V0280.parent.mkdir(parents=True, exist_ok=True)
        rec.FIXTURE_V0280.write_text(json.dumps(rec.record_all_v0280(), indent=1, sort_keys=True) + "\n",
                                     encoding="utf-8")
    assert rec.FIXTURE_V0280.is_file(), "plan T0 records this from a39569e"


@pytest.fixture(scope="module")
def recorded() -> dict:
    return json.loads(rec.FIXTURE_V0280.read_text(encoding="utf-8"))


def _same(key: str, now: dict, then: dict) -> None:
    """A catalogue entry equals its recording, or is sanctioned -- and only an over-cap one may be."""
    if key in SANCTIONED_ENTRIES:
        assert then["over"], f"{key} is sanctioned but was not over the cap at v0.26.0"
        # Only the over-cap verb's eight moves: the counts, the verbs and each list's length stand.
        assert now["counts"] == then["counts"], key
        assert set(now["over"]) == set(then["over"]), key
        for verb, lists in now["over"].items():
            assert [len(x) for x in lists] == [len(x) for x in then["over"][verb]] == [8] * len(lists), (key, verb)
            # The diff is pinned, per entry: exactly one id out and one in, and no other (measured on
            # all 21 recorded entries; the recording holds only v0.25.0's eight, not its uncapped rows).
            assert verb == "buy" and len(lists) == 1, (key, verb)
            assert set(then["over"][verb][0]) - set(lists[0]) == {"mira_vex/rain_shell"}, key
            assert set(lists[0]) - set(then["over"][verb][0]) == {"mira_vex/sump_coffee"}, key
        return
    assert now == then, key


@pytest.mark.parametrize("slug", rec.SEVEN)
def test_every_storys_opening_catalogue_is_v0280s(recorded: dict, slug: str) -> None:
    if slug in rec.UNDER_CHANGE:
        pytest.skip("v0.29.0: the story under change; held by tests/test_long_con_doors.py")
    now = rec.openings_v0250(slug, (rec.OPENING_SEED,))
    for seed, entry in recorded["openings"][slug].items():
        _same(f"opening/{slug}/{seed}", now[seed], entry)


def test_the_flagship_catalogue_at_the_golden_seeds_is_v0280s(recorded: dict) -> None:
    now = rec.openings_v0250(rec.FLAGSHIP, rec.FLAGSHIP_GOLDEN_SEEDS)
    for seed, entry in recorded["flagship_golden"].items():
        _same(f"golden/{seed}", now[seed], entry)


@pytest.mark.parametrize("slug", rec.OTHER_SIX)
def test_every_shipped_decks_bound_beats_are_v0280s(recorded: dict, slug: str) -> None:
    if slug in rec.UNDER_CHANGE:
        pytest.skip("v0.29.0: the story under change; held by tests/test_long_con_doors.py")
    assert rec.bound_beats(slug) == recorded["beats"][slug]


@pytest.mark.parametrize("slug", [s for s in rec.RUN_STORIES if s != rec.FLAGSHIP])
def test_a_20_turn_stub_run_is_v0280s(recorded: dict, slug: str) -> None:
    if slug in rec.UNDER_CHANGE:
        pytest.skip("v0.29.0: the story under change; held by tests/test_long_con_doors.py")
    now, then = rec.stub_run_v0250(slug), recorded["runs"][slug]
    for index, (a, b) in enumerate(zip(now["catalogues"], then["catalogues"], strict=True)):
        _same(f"run/{slug}/{index}", a, b)
    moved = {f"run/{slug}/{i}" for i, (a, b) in enumerate(zip(now["catalogues"], then["catalogues"])) if a != b}
    if not moved:
        assert now["prompts"] == then["prompts"] and now["save"] == then["save"], slug


@pytest.mark.parametrize("slug", rec.LEGACY_SLOT_STORIES)
def test_the_legacy_slots_roll_as_in_v0250(recorded: dict, slug: str) -> None:
    if slug in rec.UNDER_CHANGE:
        pytest.skip("v0.29.0: the story under change; held by tests/test_long_con_doors.py")
    assert rec.legacy_rolls(slug) == recorded["legacy"][slug]


def test_hue_and_crys_endings_block_is_v0280s(recorded: dict) -> None:
    assert rec.hue_endings() == recorded["hue_endings"]


def test_a_sanctioned_entry_names_a_recorded_key(recorded: dict) -> None:
    keys = {f"opening/{s}/{seed}" for s, rows in recorded["openings"].items() for seed in rows}
    keys |= {f"golden/{seed}" for seed in recorded["flagship_golden"]}
    keys |= {f"run/{s}/{i}" for s, run in recorded["runs"].items() for i in range(len(run["catalogues"]))}
    assert set(SANCTIONED_ENTRIES) <= keys


OTHERS = [s for s in rec.SEVEN if s not in rec.UNDER_CHANGE]
BEFORE_V028 = [s for s in OTHERS if s != "neon-city"]


@pytest.mark.parametrize("slug", OTHERS)
def test_every_storys_overlay_lists_are_v0280s(recorded: dict, slug: str) -> None:
    assert rec.overlay_dict(slug) == recorded["overlay"][slug]


@pytest.mark.parametrize("slug", OTHERS)
def test_every_storys_map_roads_are_v0280s(recorded: dict, slug: str) -> None:
    assert rec.map_roads(slug) == recorded["map_roads"][slug]


@pytest.mark.parametrize("slug", OTHERS)
def test_every_storys_encounter_eligibility_is_v0280s(recorded: dict, slug: str) -> None:
    assert rec.encounter_eligibility(slug) == recorded["encounters"][slug]


@pytest.mark.parametrize("slug", OTHERS)
def test_every_storys_buy_quotes_are_v0280s(recorded: dict, slug: str) -> None:
    assert rec.buy_quotes(slug) == recorded["quotes"][slug]


@pytest.mark.parametrize("slug", OTHERS)
def test_no_other_storys_deck_gains_a_key(recorded: dict, slug: str) -> None:
    assert rec.deck_keys(slug) == recorded["deck_keys"][slug]


@pytest.mark.parametrize("slug", BEFORE_V028)
def test_no_other_story_declares_a_gated_road(slug: str) -> None:
    """No other story declares a gated road: NEON CITY declares these since v0.28.0, so it is held by its own tests."""
    from engine.game.locations import LOCATIONS

    with rec.active(slug):
        gated = [f"{a}>{b}" for a, row in LOCATIONS.items() for b, e in (row.get("connections") or {}).items()
                 if {"requires", "refusals", "refusal"} & set(e or {})]
    assert gated == [], gated


@pytest.mark.parametrize("slug", BEFORE_V028)
def test_no_other_story_declares_an_encounter_when(slug: str) -> None:
    """No other story declares an encounter `when`: NEON CITY declares these since v0.28.0, so it is held by its own tests."""
    from engine.game import encounter

    with rec.active(slug):
        declared = [r.get("id") for r in encounter.all_encounters()
                    if isinstance(r.get("triggers"), dict) and "when" in r["triggers"]]
    assert declared == [], declared


@pytest.mark.parametrize("slug", BEFORE_V028)
def test_no_other_story_declares_a_markup(slug: str) -> None:
    """No other story declares a markup: NEON CITY declares these since v0.28.0, so it is held by its own tests."""
    from engine.game import trade

    with rec.active(slug):
        assert not trade.load_rules().get("markup")


@pytest.mark.parametrize("slug", OTHERS)
def test_no_other_story_declares_a_start_hour(slug: str) -> None:
    """`entry.start_hour` (v0.29.0 E1) is THE LONG CON's alone; every other story is born at its v0.28.0 hour."""
    from engine.games import registry

    assert "start_hour" not in registry.get(slug).entry


@pytest.mark.parametrize("slug", OTHERS)
def test_every_storys_new_game_hour_is_v0280s(recorded: dict, slug: str) -> None:
    assert rec.start_hour(slug) == recorded["start_hours"][slug]
