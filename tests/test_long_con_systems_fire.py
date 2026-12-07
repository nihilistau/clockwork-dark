"""THE LONG CON -- every system the balance pass relies on fires (v0.29.0 spec §10.0; Checkpoint C1).

WHY THIS FILE EXISTS. v0.28.0 measured NEON CITY's heat, knockout and Collections rows on an encounter table that
could not fire, and redid the pass (its T9b). So before T9 measures a band here, each system a band reads is shown
to fire, one test per row of §10.0's table: from a new game (`procgen.new_game_state`, so the 15:00 start holds),
through the engine's own calls -- the roads by the travel intent, the hours by the rest and work verbs, cards by the
director, the book by the overlay -- with no state written but by `effects.apply_effect` and the walk.

EVERY ROW IS CANARIED. Each test runs twice: ``live`` on the shipped story, and ``canary`` on a temp copy of it
(``games_root`` pointed at the copy, never the live ``games/`` tree) with that row's system disabled in its data;
the canary must FAIL its assertions (``pytest.raises(AssertionError)``), so a row that would pass with its system
switched off is caught here rather than in a band. The canaries:

  test_encounters_fire                          rules.yaml's `trigger:` block removed
  test_the_frame_fills_and_forces_the_interview  the_interview's `when:` set to `{flag: being_looked_at}`
  test_the_car_takes_the_carbon                 the car's `failure` effects emptied
  test_labour_pays                              every job's `in_kind` removed
  test_the_archetypes_roll_above_zero           grit and presence back to 1 (the pre-T2 stats)
  test_settle_and_d3_agree                      D3's `tell_her` emptied
  test_the_book_lists_its_verbs                 `settings.trade.scheduled_vendors: false`
  test_rest_and_no_hunger                       survival.yaml removed
  test_every_deck_deals                         L1's `npc_here` changed to Sarn (never at the Ledger)
  test_threads_break_on_their_days              every template's `due_in_days` removed
  test_the_inquest_comes                        schedules.yaml's event removed
  test_time_is_the_detectives                   `settings.world.tick_hours: 1.0`
  test_the_gates_refuse                         every road's `requires:` removed
  test_counterfactual_echoes_are_kept           epilogue_index.yaml's `counterfactuals:` block removed

FORCED DEGREES BY SEED SEARCH, never a patched roll (rule 4): a walk that needs a check to fail or pass raises
``Miss`` on any seed whose dice fall otherwise, and the seeds below are the first of a search that fit (measured
v0.29.0 C1). A seed that stops fitting fails its test with ``Miss`` and its reason: re-search, never patch.

Version: v0.2.0 [2026-12-08]
"""

from __future__ import annotations

import copy
import re
import shutil
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Iterator, Optional

import pytest
import yaml

from tests.long_con_walks import (CADENZA, CARBON, CARTON, COAT, DRYING, HARBOUR, HILL, LAMP, LEDGER, MIRADO,
                                  OFFICE, PRECINCT, RYE, Run, office_until, to_the_harbour)

REPO = Path(__file__).resolve().parents[1]
SLUG = "the-long-con"
STORY = REPO / "games" / SLUG

MODES = pytest.mark.parametrize("canary", [False, True], ids=["live", "canary"])


# =====================================================================================================================
# The story, live or as a temp copy with one system switched off
# =====================================================================================================================

def _load(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _dump(path: Path, doc: Any) -> None:
    path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")


def _copy_story(tmp_path: Path, edit: Callable[[Path], None]) -> Path:
    """The story copied under ``tmp_path/games``, its manifest's paths pointed at the copy, then ``edit(root)``."""
    games = tmp_path / "games"
    root = games / SLUG
    shutil.copytree(STORY, root)
    manifest = _load(root / "game.yaml")
    prefix = f"games/{SLUG}/"
    manifest["paths"] = {key: (str(root / value[len(prefix):]) if str(value).startswith(prefix) else value)
                         for key, value in manifest["paths"].items()}
    _dump(root / "game.yaml", manifest)
    edit(root)
    return games


@contextmanager
def story(canary: bool, edit: Callable[[Path], None], tmp_path: Path, monkeypatch) -> Iterator[None]:
    """The shipped story, or (``canary``) a temp copy with ``edit`` applied, activated for the test."""
    from engine.games import registry

    if canary:
        games = _copy_story(tmp_path, edit)
        monkeypatch.setattr(registry, "games_root", lambda: games)
    registry.activate(SLUG)
    try:
        yield
    finally:
        registry.deactivate()


def expect(canary: bool, check: Callable[[], None]) -> None:
    """Live, the row holds; on the canary's copy it must not."""
    if not canary:
        check()
        return
    with pytest.raises(AssertionError):
        check()


class Miss(Exception):
    """A seed whose dice do not give the walk the degrees it needs (not a failure of the system)."""


def need(condition: Any, why: str) -> None:
    if not condition:
        raise Miss(why)


# =====================================================================================================================
# The walk
# =====================================================================================================================

class Walk(Run):
    """`tests/long_con_walks.py`'s card-only run, recording every road scene it answers."""

    def __init__(self, seed: int = 7, answers: Optional[dict[str, str]] = None, *, state: Any = None) -> None:
        super().__init__(seed, answers, state=state)
        self.encounters: list[str] = []

    def _answer_encounter(self) -> None:
        from engine.game import encounter

        if encounter.active(self.state):
            self.encounters.append(str(self.state.encounter["id"]))
        super()._answer_encounter()


def give(state: Any, **row: Any) -> dict:
    """One write through the engine's only writer (`effects.apply_effect`)."""
    from engine.game import effects

    receipt = effects.apply_effect(state, row)
    assert receipt.get("ok", True), (row, receipt)
    return receipt


def flag(state: Any, name: str) -> None:
    give(state, type="flag", flag=name)


def item(state: Any, item_id: str) -> None:
    from engine.game import inventory

    give(state, type="item", item_id=item_id, name=inventory.name_of(item_id), qty=1)


def value(state: Any, name: str) -> float:
    from engine.state.active import store_for

    return float(store_for(state).get(name))


def frame(state: Any) -> float:
    from engine.game import clocks

    return float(clocks.value_of(state, "the_frame"))


def fired(state: Any, rule: str) -> bool:
    from engine.game import clocks

    return bool(clocks.has_fired(state, rule))


def due(state: Any) -> tuple[str, str, str]:
    from engine.content import director

    return director.due(state)


def holding(state: Any, item_id: str) -> bool:
    from engine.game import inventory

    return bool(inventory.holds(state, item_id))


def leg(run: Walk, there: str) -> dict:
    """One road by the travel intent, its scene (if one opens) answered by the walk; the receipt."""
    receipt = run._intent({"action": "travel", "target": there})
    assert receipt.get("success"), receipt
    run.settle()
    return receipt


def until_hour(run: Walk, hours: set[int], *, limit: int = 24) -> None:
    """Two-hour rests where the detective stands until the hour is one of ``hours``."""
    for _ in range(limit):
        if int(run.state.world_hour) in hours:
            return
        run.rest()
    raise AssertionError(f"never one of {sorted(hours)}")


def case_to(run: Walk, stage: int) -> None:
    """The case carried to ``stage`` by the flags its stages read, each written where the detective stands to
    complete it (the Ledger, the Cadenza, the harbour road): the stage cards are not dealt."""
    steps = [(LEDGER, "nf_read_the_obituary"), (CADENZA, "nf_sonia_named_the_tailor"),
             (HARBOUR, "nf_saw_the_manifest")]
    for place, name in steps[:stage]:
        flag(run.state, name)
        run.go(place)
    assert run.stage() == stage, (run.stage(), stage)


def card_ids() -> set[str]:
    from engine.content import deck

    return {card.id for deck_id in deck.deck_ids() for card in deck.load_deck(deck_id).cards}


# =====================================================================================================================
# Encounters (§10.0: the trigger block, every row drawn)
# =====================================================================================================================

def _no_trigger(root: Path) -> None:
    path = root / "data" / "encounters" / "rules.yaml"
    doc = _load(path)
    doc.pop("trigger")
    _dump(path, doc)


#: Each row, the setup that meets its `when:`, the road it is swept on, and the hours it is walked in.
SWEEP: dict[str, tuple[tuple[tuple[str, Any], ...], tuple[str, str], Optional[set[int]]]] = {
    "a_car_that_keeps_pace": ((("flag", "nf_saw_the_manifest"),), (CADENZA, HARBOUR), None),
    "the_bulls_want_a_word": ((("heat", 50),), (OFFICE, PRECINCT), None),
    "sarns_doorman": ((), (CADENZA, MIRADO), {20, 21, 22, 23, 0, 1, 2}),
    "a_newsboy_with_your_name": ((("flag", "nf_read_the_obituary"),), (LEDGER, PRECINCT), None),
    "the_rain_on_the_hill": ((("flag", "nf_took_the_case"),), (MIRADO, HILL), set(range(6, 18))),
}


def _sweep(row: str, *, legs: int = 400) -> list[str]:
    """Up and down the row's road, its `when:` held, until it opens; every scene opened, in order."""
    setup, (a, b), hours = SWEEP[row]
    run = Walk(seed=7)
    run.settle()
    run.go(a)

    def hold() -> None:
        for kind, arg in setup:
            if kind == "flag":
                flag(run.state, arg)
            elif value(run.state, "heat") < arg:
                give(run.state, type="value", name="heat", delta=arg - value(run.state, "heat"))
    for _ in range(legs):
        hold()
        if run.state.stats.stamina < 30:
            run.rest()
        if hours is not None:
            until_hour(run, hours)
        leg(run, b if run.state.location_id == a else a)
        if row in run.encounters:
            return run.encounters
    raise AssertionError(f"{row} never opened in {legs} legs of {a}<->{b}: {run.encounters}")


def _check_encounters() -> None:
    from engine.game import encounter
    from engine.game.locations import get_edge, load_locations

    run = Walk(seed=7)
    run.settle()
    edges = [(a, b, int((get_edge(a, b) or {}).get("danger_dc", 0) or 0))
             for a, row in load_locations().items() for b in (row.get("connections") or {})]
    for _ in range(2):                                                  # the afternoon, then the small hours
        for a, b, danger in edges:
            chance = encounter.leg_chance(run.state, a, b)
            assert (chance > 0) == (danger > 0), (a, b, danger, chance, run.state.time_of_day)
        until_hour(run, {1})

    # 200 seeded harbour legs at night, the car's `when:` met: at least one scene opens.
    night = Walk(seed=7)
    night.settle()
    flag(night.state, "nf_saw_the_manifest")
    night.go(CADENZA)
    for _ in range(200):
        if night.state.stats.stamina < 30:
            night.rest()
        while night.state.time_of_day != "night":
            night.rest()
        leg(night, HARBOUR if night.state.location_id == CADENZA else CADENZA)
        if night.encounters:
            break
    assert night.encounters, "200 harbour legs at night opened no scene"

    # The sweep: each of the five rows drawn at least once on its own road, in its hours, its `when:` met.
    drawn: set[str] = set()
    for row in SWEEP:
        drawn |= set(_sweep(row))
    assert drawn >= set(SWEEP), drawn
    assert {r["id"] for r in encounter.all_encounters()} == set(SWEEP)


@MODES
def test_encounters_fire(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _no_trigger, tmp_path, monkeypatch):
        expect(canary, _check_encounters)


# =====================================================================================================================
# The frame (§10.0, Appendix B 20: the unlucky route plus the report sums to 4)
# =====================================================================================================================

INTERVIEW_CARDS = ("TI_01_the_small_room", "TI_02_what_you_give_him", "TI_03_the_statement",
                   "TI_04_he_lets_you_out", "AR1_the_car_is_parked")

#: The first seed on which the unlucky route's dice fall as the route names them -- `L1` read failed then passed,
#: `C1`'s laugh failed then passed, `H2` failed then passed -- with no road scene on the way (a car's failure is a
#: frame writer of its own): 198 (searched from 1; 197 seeds missed, 81 of them on `L1` passing at once); and the
#: first on which `H2`, dealt at frame 3, fails: 1. Measured v0.29.0 C1.
UNLUCKY_SEED = 198
DIRECT_FILL_SEED = 1
#: A seed on which the interview's `TI_02_nothing` is answered and `TI_04` follows (any degree does).
REFILL_SEED = 7


def _interview_when_is_being_looked_at(root: Path) -> None:
    path = root / "data" / "scenes" / "the_interview.yaml"
    doc = _load(path)
    doc["when"] = {"flag": "being_looked_at"}
    _dump(path, doc)


def unlucky(seed: int) -> Walk:
    """The unlucky route plus the report, card-only from a new game of ``seed`` (spec §4.6; T6's walk): the
    retainer taken, `L1` read and failed then passed, `C1`'s laugh failed then passed, `H2` failed (day 2) then
    passed (day 3), and the report to Delphine at Club Mirado that evening. Raises ``Miss`` on a seed whose dice
    fall otherwise or that meets a road scene."""
    run = Walk(seed=seed, answers={"O1_the_retainer": "take_her_money", "L1_the_morgue": "read_it_yourself",
                                   "C1_who_dresses_a_man": "make_her_laugh",
                                   "H2_over_sarns_shoulder": "read_it_over_his_shoulder",
                                   "D3_the_report": "tell_her"})
    assert run.settle() == ["O1_the_retainer"]
    run.go(LEDGER)                                                      # 16:00
    need(run.stage() == 0, "L1 passed at the first reading")
    run.go(OFFICE)
    run.go(LEDGER)                                                      # 18:00
    need(run.stage() == 1, "L1 failed at the second reading")
    run.go(OFFICE)
    run.go(CADENZA)                                                     # 20:00
    need(run.stage() == 1, "C1's laugh landed first time")
    run.go(OFFICE)
    run.go(CADENZA)                                                     # 22:00
    need(run.stage() == 2, "C1's laugh failed twice")
    for day in (2, 3):
        run.go(OFFICE)
        run.rest("sleep_bed")
        for _ in range(12):
            if (run.state.world_day, run.state.world_hour) == (day, 13):
                break
            run.rest()
        assert (run.state.world_day, run.state.world_hour) == (day, 13)
        run.go(CADENZA)
        run.go(HARBOUR)                                                 # 16:00: H2
        need(not run.encounters, f"a road scene on day {day}: {run.encounters}")
        assert run.answered[-1] == ("H2_over_sarns_shoulder", "read_it_over_his_shoulder"), run.answered[-3:]
        if day == 2:
            need(run.stage() == 2, "H2 passed at the first try")
            assert run.moved("H2_over_sarns_shoulder", "the_frame") == 1
        else:
            need(run.stage() == 3, "H2 failed twice")
    run.go(MIRADO)                                                      # 18:00: the report
    need(not run.encounters, f"a road scene: {run.encounters}")
    assert ("D3_the_report", "tell_her") in run.answered and run.state.flags.get("reported_to_her")
    return run


def _frame_fills(seed: int) -> Walk:
    """The unlucky route walked on to the cold room: the frame's four writers, the forcing on the turn the frame
    fills, and nothing at 2 or 3."""
    from engine.game import clocks

    run = unlucky(seed)
    assert frame(run.state) == 1 and not run.state.flags.get("being_looked_at")    # H2's failure
    run.go(HARBOUR)                                                     # 20:00: the report's rule
    need(not run.encounters, f"a road scene: {run.encounters}")
    assert run.state.flags.get("being_looked_at"), "frame_half never fired at 2"
    assert not set(INTERVIEW_CARDS) & set(run.dealt), ("dealt at frame 2", run.dealt[-6:])
    assert fired(run.state, "frame_from_her_brother") and frame(run.state) == 2

    three = Walk(state=copy.deepcopy(run.state))                       # the frame at 3: still nothing
    give(three.state, type="value", name="the_frame", delta=1)
    three.rest()
    assert frame(three.state) == 3 and not set(INTERVIEW_CARDS) & set(three.dealt), three.dealt

    run.buy("npc_pell", LAMP)
    run.go(DRYING)                                                      # D1
    need(not run.encounters, f"a road scene: {run.encounters}")
    assert "D1_the_cold_room" in run.dealt[run.arrived:], run.dealt[-6:]
    assert value(run.state, "heat") == 62 and frame(run.state) == 2     # §4.6's unlucky route: heat 62
    assert not set(INTERVIEW_CARDS) & set(run.dealt), run.dealt[-6:]
    run._intent({"action": "rest", "target": "rest_short"})            # the next hours spent
    for rule in ("frame_from_heat", "frame_from_the_cold_room", "frame_from_her_brother"):
        assert fired(run.state, rule), rule
    for rule in ("frame_from_no_friends", "frame_from_burning"):
        assert not fired(run.state, rule), rule
    # The sum (Appendix B 20): H2's failure 1, the report 1, the cold room 1, the heat 1. Not moved to pass.
    assert frame(run.state) == 4
    assert "the_interview" in clocks.forced_scenes(run.state)
    assert due(run.state) == ("the_interview", "", "forced"), due(run.state)
    assert run.turn() == ["TI_01_the_small_room"]
    assert frame(run.state) == 4                                        # frame_full resets nothing
    return run


def direct_fill(seed: int) -> Walk:
    """`H2` failed at frame 3 (its direct writer, the frame 3 -> 4): the interview is not dealt on the card's turn,
    only at the next action that spends hours. Raises ``Miss`` when `H2` passes."""
    run = Walk(seed=seed, answers={"H2_over_sarns_shoulder": "read_it_over_his_shoulder"})
    run.settle()
    case_to(run, 2)
    give(run.state, type="value", name="the_frame", delta=3)
    to_the_harbour(run, 16)
    assert "H2_over_sarns_shoulder" in run.dealt[run.arrived:], run.dealt[-6:]
    need(run.stage() == 2, "H2 passed")
    assert frame(run.state) == 4 and not run.state.flags.get("clock_beat_frame_full")
    assert not set(INTERVIEW_CARDS) & set(run.dealt)                    # not on the card's turn
    run.rest()
    assert run.state.flags.get("clock_beat_frame_full")
    assert "TI_01_the_small_room" in run.dealt, run.dealt[-6:]
    return run


def _refill() -> None:
    """`TI_04` lets a frame full before the cold room out; the cold room and a refill then force `AR1` through
    `frame_full_again`, and `TI_03` is never dealt."""
    from engine.game import clocks

    run = Walk(seed=REFILL_SEED, answers={"TI_02_what_you_give_him": "TI_02_nothing"})
    run.settle()
    give(run.state, type="value", name="the_frame", delta=4)
    run.rest()
    assert run.dealt[-3:] == ["TI_01_the_small_room", "TI_02_what_you_give_him", "TI_04_he_lets_you_out"], run.dealt
    assert run.state.flags.get("ruse_let_you_walk") and frame(run.state) < 4
    flag(run.state, "nf_opened_the_cold_room")
    give(run.state, type="value", name="the_frame", delta=4 - frame(run.state))
    assert not run.state.flags.get("clock_beat_frame_full_again")
    run._intent({"action": "rest", "target": "rest_short"})
    assert run.state.flags.get("clock_beat_frame_full_again")
    assert "ar1_the_car_is_parked" in clocks.forced_scenes(run.state)
    assert due(run.state) == ("ar1_the_car_is_parked", "", "forced"), due(run.state)
    run.settle()
    assert "AR1_the_car_is_parked" in run.dealt and "TI_03_the_statement" not in run.dealt, run.dealt


def _check_the_frame() -> None:
    _frame_fills(UNLUCKY_SEED)
    direct_fill(DIRECT_FILL_SEED)
    _refill()


@MODES
def test_the_frame_fills_and_forces_the_interview(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _interview_when_is_being_looked_at, tmp_path, monkeypatch):
        expect(canary, _check_the_frame)


# =====================================================================================================================
# The car takes the carbon (§10.0, Revision 1 I6)
# =====================================================================================================================

CAR = "a_car_that_keeps_pace"


def _car_fails_quietly(root: Path) -> None:
    path = root / "data" / "encounters" / "road.yaml"
    doc = _load(path)
    (row,) = [r for r in doc["encounters"] if r["id"] == CAR]
    row["outcomes"]["failure"]["effects"] = []
    _dump(path, doc)


def _check_the_car() -> None:
    """The carbon held, heat 30 (the car follows), the harbour road walked until the car comes; each of its ways
    through tried on a copy, through the encounter intent, until one fails: the carbon gone and the frame +1."""
    from engine.game import encounter

    for seed in range(1, 41):
        run = Walk(seed=seed)
        run.settle()
        item(run.state, CARBON)
        give(run.state, type="value", name="heat", delta=20)
        run.go(CADENZA)
        for _ in range(120):
            if run.state.stats.stamina < 30:
                run.rest()
            receipt = run._intent({"action": "travel",
                                   "target": HARBOUR if run.state.location_id == CADENZA else CADENZA})
            assert receipt.get("success"), receipt
            if encounter.active(run.state):
                break
        else:
            continue
        assert run.state.encounter["id"] == CAR, run.state.encounter
        for approach in [str(a["id"]) for a in encounter.available_approaches(run.state)]:
            probe = Walk(state=copy.deepcopy(run.state))
            before = frame(probe.state)
            result = probe._intent({"action": "encounter", "target": approach})["result"]
            if result.get("degree") != "failure":
                continue
            assert not holding(probe.state, CARBON), "the car's failure left the carbon"
            assert frame(probe.state) - before == 1, "the car's failure did not wind the frame"
            return
    pytest.fail("no car scene failed on seeds 1-40")


@MODES
def test_the_car_takes_the_carbon(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _car_fails_quietly, tmp_path, monkeypatch):
        expect(canary, _check_the_car)


# =====================================================================================================================
# Labour (§10.0, I6)
# =====================================================================================================================

#: The first seed on which the first weighbridge shift is a plain success, and the first on which the first night on
#: the Cadenza's door is a crit, each searched from 1 (measured v0.29.0 C1).
WEIGHBRIDGE_SEED = 3
DOOR_CRIT_SEED = 6


def _no_pay_in_kind(root: Path) -> None:
    path = root / "data" / "tables" / "labour.yaml"
    doc = _load(path)
    for job in doc["jobs"]:
        job.pop("in_kind", None)
    _dump(path, doc)


def shift(seed: int, job: str, place: str, degree: str) -> tuple[Walk, dict]:
    """A new game of ``seed`` walked to ``place`` and one ``job`` worked; ``Miss`` unless it lands ``degree``."""
    from engine.game import inventory

    run = Walk(seed=seed)
    run.settle()
    run.go(place)
    gold = run.state.stats.gold
    carried = {i: inventory.quantity(run.state, i) for i in (CARTON, RYE)}
    receipt = run._intent({"action": "work", "target": job})
    result = receipt.get("result") or receipt
    run.settle()
    need(result.get("degree") == degree, f"{job} landed {result.get('degree')}")
    result["_gold"] = run.state.stats.gold - gold
    result["_items"] = {i: inventory.quantity(run.state, i) - carried[i] for i in carried}
    return run, result


def _check_labour() -> None:
    from engine.game import inventory

    run, result = shift(WEIGHBRIDGE_SEED, "weighbridge_nights", HARBOUR, "success")
    assert result["_gold"] == 6, result["_gold"]                        # base_wage 6 x 1.0
    assert result["_items"] == {CARTON: 1, RYE: 0}, result["_items"]
    day, gold, cartons = run.state.world_day, run.state.stats.gold, inventory.quantity(run.state, CARTON)
    hours = run.state.world_clock_hours
    again = run._intent({"action": "work", "target": "weighbridge_nights"})
    # repeats_per_day: 1 -- refused (never a shift worked and failed), no hour spent, no wage, no carton.
    assert again.get("refused") and not again.get("success"), again
    assert run.state.world_day == day and run.state.world_clock_hours == hours
    assert run.state.stats.gold == gold and inventory.quantity(run.state, CARTON) == cartons

    _run, result = shift(DOOR_CRIT_SEED, "cadenza_door", CADENZA, "crit_success")
    assert result["_items"][RYE] == 1, result["_items"]
    assert result["_gold"] == 13, result["_gold"]                       # base_wage 9 x 1.5, rounded down


@MODES
def test_labour_pays(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _no_pay_in_kind, tmp_path, monkeypatch):
        expect(canary, _check_labour)


# =====================================================================================================================
# The archetypes (§10.0, I6)
# =====================================================================================================================

def _stats_back_to_one(root: Path) -> None:
    path = root / "data" / "rules" / "archetypes.yaml"
    doc = _load(path)
    doc["archetypes"]["gumshoe"]["stats"] = {"grit": 1}
    doc["archetypes"]["fixer"]["stats"] = {"craft": 1}
    _dump(path, doc)


def _check_archetypes() -> None:
    from engine.game import checks, procgen

    for archetype, skill in (("gumshoe", "nerve"), ("fixer", "persuasion")):
        state = procgen.new_game_state(player_name="Ash", archetype=archetype, seed=7)
        assert sum(d for _, d in checks.gather_modifiers(state, skill)) == 2, (archetype, skill)


@MODES
def test_the_archetypes_roll_above_zero(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _stats_back_to_one, tmp_path, monkeypatch):
        expect(canary, _check_archetypes)


# =====================================================================================================================
# Settle and D3 (§10.0, I6)
# =====================================================================================================================

def _d3_emptied(root: Path) -> None:
    path = root / "data" / "scenes" / "d3_the_report.yaml"
    doc = _load(path)
    (beat,) = [b for b in doc["cards"][0]["beats"] if b["id"] == "tell_her"]
    beat["gate"]["on_pass"]["effects"] = []
    _dump(path, doc)


def _retainer(state: Any) -> dict:
    (live,) = [t for t in state.threads if t.get("template") == "the_retainer"]
    return live


def _check_settle() -> None:
    """The retainer taken from `O1`, the manifest seen, Delphine in the chair: one state, copied; on one copy `D3`
    is dealt and told, on the other the book's Settle is pressed. Each writes `reported_to_her`, gold +50 and the
    thread discharged."""
    from engine.game import threads

    run = Walk(seed=7, answers={"O1_the_retainer": "take_her_money"})
    assert run.settle() == ["O1_the_retainer"]
    flag(run.state, "nf_saw_the_manifest")
    gold = run.state.stats.gold
    card = Walk(state=copy.deepcopy(run.state), answers={"D3_the_report": "tell_her"})
    book = Walk(state=copy.deepcopy(run.state))

    assert card.settle() == ["D3_the_report"]
    book.press({"action": "discharge", "target": _retainer(book.state)["id"]})
    assert "D3_the_report" not in book.dealt
    for walk in (card, book):
        assert walk.state.flags.get("reported_to_her")
        assert walk.state.stats.gold - gold == 50
        assert _retainer(walk.state)["status"] == threads.STATUS_DISCHARGED


@MODES
def test_settle_and_d3_agree(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _d3_emptied, tmp_path, monkeypatch):
        expect(canary, _check_settle)


# =====================================================================================================================
# The book (§10.0: `GET /api/intents/overlay`)
# =====================================================================================================================

def _no_scheduled_vendors(root: Path) -> None:
    path = root / "game.yaml"
    doc = _load(path)
    doc["settings"]["trade"]["scheduled_vendors"] = False
    _dump(path, doc)


def _stub_llm(messages, **_kw) -> str:
    import json

    return json.dumps({"narration": "Rain finds the gap in the window frame, and the radiator knocks twice. " * 3,
                       "choices": [{"id": "a", "text": "Go on"}]})


def _check_the_book() -> None:
    from engine.scenes import default_scene

    scene, app = default_scene.create_app(testing=True, llm_fn=_stub_llm)
    http = app.test_client()
    body = http.post("/api/game/new", json={"seed": 7}).get_json()
    session = scene.store.require(body["session_id"])
    run = Walk(state=session.engine.state, answers={"O1_the_retainer": "take_her_money"})
    assert run.settle() == ["O1_the_retainer"]
    flag(run.state, "nf_saw_the_manifest")
    item(run.state, CARTON)

    def offer() -> dict[str, list[str]]:
        answer = http.get("/api/intents/overlay", query_string={"session_id": session.session_id})
        assert answer.status_code == 200, answer.status_code
        listed = answer.get_json()
        assert listed["scene_owns_turn"] is False, listed
        return {action: [row["target"] for row in rows] for action, rows in listed["actions"].items()}

    here = offer()                                                      # the office, 15:00, Delphine in the chair
    assert CARTON in here.get("use", []), here.get("use")
    assert _retainer(run.state)["id"] in here.get("discharge", []), here.get("discharge")

    run.answer("D3_the_report", "not_yet")
    run.go(HARBOUR)
    run.until({"npc_here": "npc_pell"}, max_hours=30)                   # Pell, 18-03
    there = offer()
    sold = {row.partition("/")[2] for row in there.get("buy", [])}
    assert {CARTON, LAMP} <= sold, there.get("buy")


@MODES
def test_the_book_lists_its_verbs(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _no_scheduled_vendors, tmp_path, monkeypatch):
        expect(canary, _check_the_book)


# =====================================================================================================================
# Rest and hunger (§10.0)
# =====================================================================================================================

def _no_survival(root: Path) -> None:
    (root / "data" / "rules" / "survival.yaml").unlink()


def _check_rest() -> None:
    """72 hours of errands between the office and the Ledger (an hour a leg, danger 0), the cot when tired: hunger
    never above 0, every leg 5 stamina, and the office's cot back to full."""
    run = Walk(seed=7)
    run.settle()
    start = run.now()
    slept = 0
    while run.now() - start < 72:
        if run.state.stats.stamina < 30 and run.state.location_id == OFFICE:
            run.rest("sleep_bed")
            assert run.state.stats.stamina == run.state.stats.max_stamina, run.state.stats.stamina
            slept += 1
        stamina = run.state.stats.stamina
        leg(run, LEDGER if run.state.location_id == OFFICE else OFFICE)
        assert run.state.hunger == 0, (run.now() - start, run.state.hunger)
        assert stamina - run.state.stats.stamina == 5, (stamina, run.state.stats.stamina)
    assert slept and not run.encounters


@MODES
def test_rest_and_no_hunger(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _no_survival, tmp_path, monkeypatch):
        expect(canary, _check_rest)


# =====================================================================================================================
# Presence and decks (§10.0: each of the 22 decks deals on a scripted visit)
# =====================================================================================================================

def _l1_keyed_to_sarn(root: Path) -> None:
    path = root / "data" / "scenes" / "l1_the_morgue.yaml"
    doc = _load(path)
    for clause in doc["when"]["all"]:
        if isinstance(clause, dict) and "npc_here" in clause:
            clause["npc_here"] = "npc_sarn"
    _dump(path, doc)


def _dealt_here(run: Walk, card: str, *, max_hours: int = 24) -> None:
    """``card`` dealt on this stay: on arrival, or after waiting where the detective stands for its person."""
    run.wait_for(card, max_hours=max_hours)


def _visit_the_case() -> set[str]:
    """O1 in the chair, L1 at the Ledger, C1 at the Cadenza, H1 under Pell's lamp, H2 the next afternoon (Sarn's
    16:00), and D1 in the drying room."""
    run = Walk(seed=7)
    assert run.settle() == ["O1_the_retainer"]
    run.go(LEDGER)
    _dealt_here(run, "L1_the_morgue")
    run.go(CADENZA)
    _dealt_here(run, "C1_who_dresses_a_man")
    run.go(HARBOUR)
    _dealt_here(run, "H1_pells_price")
    _dealt_here(run, "H2_over_sarns_shoulder")
    flag(run.state, "nf_saw_the_manifest")
    item(run.state, LAMP)
    run.settle()
    assert run.stage() == 3
    run.go(DRYING)
    _dealt_here(run, "D1_the_cold_room")
    return set(run.dealt)


def _visit(setup_before: tuple = (), place: str = OFFICE, setup_after: tuple = (),
           cards: tuple[str, ...] = (), answers: Optional[dict[str, str]] = None) -> set[str]:
    """A new game; ``setup_before`` written, the walk to ``place``, ``setup_after`` written there, and each of
    ``cards`` dealt on the stay."""
    run = Walk(seed=7, answers=answers)
    run.settle()
    for write in setup_before:
        write(run.state)
    run.go(place)
    for write in setup_after:
        write(run.state)
    for card in cards:
        _dealt_here(run, card)
    return set(run.dealt)


def _w(kind: str, *args: Any) -> Callable[[Any], None]:
    def write(state: Any) -> None:
        if kind == "flag":
            flag(state, args[0])
        elif kind == "item":
            item(state, args[0])
        elif kind == "value":
            give(state, type="value", name=args[0], delta=args[1])
        elif kind == "value_to":
            give(state, type="value", name=args[0], delta=args[1] - value(state, args[0]))
        elif kind == "seal":
            give(state, type="thread", op="seal", template=args[0])
    return write


def _visit_the_interview() -> set[str]:
    """The frame full with the cold room opened: the interview, `TI_02_where_you_were` (the frame stays full) and
    `TI_03`."""
    run = Walk(seed=7, answers={"TI_02_what_you_give_him": "TI_02_where_you_were"})
    run.settle()
    flag(run.state, "nf_opened_the_cold_room")
    give(run.state, type="value", name="the_frame", delta=4)
    run.rest()
    assert run.dealt[-3:] == ["TI_01_the_small_room", "TI_02_what_you_give_him", "TI_03_the_statement"], run.dealt
    return set(run.dealt)


def _visit_the_inquest() -> set[str]:
    run = Walk(seed=7)
    run.settle()
    while "Z9_the_inquest" not in run.dealt:
        assert run.state.world_day <= 15, run.state.world_day
        run.rest("sleep_bed")
    return set(run.dealt)


def _check_every_deck() -> None:
    from engine.content import deck

    dealt: set[str] = set()
    dealt |= _visit_the_case()
    dealt |= _visit((_w("flag", "nf_read_the_obituary"),), MIRADO, (), ("D2_the_hyphen",))
    dealt |= _visit((), MIRADO, (_w("flag", "nf_saw_the_manifest"),), ("S1_sarns_table",))
    dealt |= _visit_report()
    dealt |= _visit((_w("value", "the_frame", 2),), CADENZA, (), ("C2_an_alibi",))
    dealt |= _visit((_w("flag", "nf_read_the_obituary"), _w("value", "standing", 5)), PRECINCT, (),
                    ("R1_the_third_drawer",))
    closed = _w("flag", "the_case_closed")
    dealt |= _visit((), PRECINCT, (_w("item", COAT), _w("flag", "nf_hyphen_named"), closed),
                    ("X1_a_public_corridor",))
    dealt |= _visit((), LEDGER, (_w("item", COAT), closed), ("L1_the_morgue", "X2_the_fourth_page"))
    dealt |= _visit((), MIRADO, (_w("seal", "sarns_marker"), _w("item", CARBON), closed), ("X3_sarns_arithmetic",))
    dealt |= _visit((_w("flag", "nf_took_the_case"),), HILL,
                    (_w("flag", "reported_to_her"), _w("item", COAT), _w("value_to", "standing", 34), closed),
                    ("X4_the_second_envelope",))
    dealt |= _visit((), OFFICE, (closed,), ("Z1_the_drawer_that_locks",))
    dealt |= _visit_the_interview()
    dealt |= _visit_refill()
    dealt |= _visit_the_inquest()
    assert len(deck.deck_ids()) == 22
    assert card_ids() <= dealt, sorted(card_ids() - dealt)


def _visit_report() -> set[str]:
    """The retainer taken in the chair and the manifest seen: `D3` dealt there, Delphine still in."""
    run = Walk(seed=7, answers={"O1_the_retainer": "take_her_money"})
    assert run.settle() == ["O1_the_retainer"]
    flag(run.state, "nf_saw_the_manifest")
    _dealt_here(run, "D3_the_report")
    return set(run.dealt)


def _visit_refill() -> set[str]:
    run = Walk(seed=REFILL_SEED, answers={"TI_02_what_you_give_him": "TI_02_nothing"})
    run.settle()
    give(run.state, type="value", name="the_frame", delta=4)
    run.rest()
    flag(run.state, "nf_opened_the_cold_room")
    give(run.state, type="value", name="the_frame", delta=4 - frame(run.state))
    run.rest()
    assert "TI_04_he_lets_you_out" in run.dealt and "AR1_the_car_is_parked" in run.dealt, run.dealt
    return set(run.dealt)


@MODES
def test_every_deck_deals(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _l1_keyed_to_sarn, tmp_path, monkeypatch):
        expect(canary, _check_every_deck)


# =====================================================================================================================
# Threads (§10.0)
# =====================================================================================================================

def _no_due_days(root: Path) -> None:
    path = root / "data" / "rules" / "threads.yaml"
    doc = _load(path)
    for body in doc["templates"].values():
        body.pop("due_in_days", None)
    _dump(path, doc)


def _breaks(run: Walk, template: str, days: int, writes: dict[str, float]) -> None:
    """Sealed by its card on ``run``; the cot at the office night after night until the day after it falls due:
    broken, and its `on_break` written (nothing else moves these values at the office)."""
    from engine.game import threads

    (live,) = [t for t in run.state.threads if t.get("template") == template]
    sealed = int(run.state.world_day)
    run.go(OFFICE)
    before = {name: value(run.state, name) for name in writes}
    while run.state.world_day <= sealed + days:
        assert threads.get(run.state, live["id"])["status"] == threads.STATUS_ACTIVE, template
        run.rest("sleep_bed")
    assert threads.get(run.state, live["id"])["status"] == threads.STATUS_BROKEN, template
    for name, delta in writes.items():
        assert value(run.state, name) - before[name] == delta, (template, name)


def _check_threads() -> None:
    retainer = Walk(seed=7, answers={"O1_the_retainer": "take_her_money"})
    assert retainer.settle() == ["O1_the_retainer"]
    _breaks(retainer, "the_retainer", 7, {"standing": -6})

    marker = Walk(seed=7, answers={"S1_sarns_table": "take_his_money"})
    marker.settle()
    flag(marker.state, "nf_saw_the_manifest")
    marker.go(MIRADO)
    _dealt_here(marker, "S1_sarns_table")
    _breaks(marker, "sarns_marker", 5, {"heat": 15, "the_frame": 1})


@MODES
def test_threads_break_on_their_days(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _no_due_days, tmp_path, monkeypatch):
        expect(canary, _check_threads)


# =====================================================================================================================
# The inquest (§10.0, door 8)
# =====================================================================================================================

def _no_inquest(root: Path) -> None:
    path = root / "data" / "world" / "schedules.yaml"
    doc = _load(path)
    doc["events"] = {}
    _dump(path, doc)


def _check_the_inquest() -> None:
    """An unended run on the office's cot: nothing of `Z9` before day 15; on day 15 the inquest forces it, and it
    is dealt."""
    from engine.game import endings

    run = Walk(seed=7)
    run.settle()
    run.stop_at = "z9_the_inquest"
    while not run.at_door:
        assert run.state.world_day <= 15, run.state.world_day
        run.rest("sleep_bed")
    assert run.state.world_day == 15 and endings.locked(run.state) == endings.NONE_ID
    assert due(run.state) == ("z9_the_inquest", "", "forced"), due(run.state)
    run.stop_at = ""
    assert run.turn() == ["Z9_the_inquest"]
    assert endings.locked(run.state) == "carrying_it"


@MODES
def test_the_inquest_comes(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _no_inquest, tmp_path, monkeypatch):
        expect(canary, _check_the_inquest)


# =====================================================================================================================
# Time (§10.0)
# =====================================================================================================================

def _a_ticking_clock(root: Path) -> None:
    path = root / "game.yaml"
    doc = _load(path)
    doc["settings"]["world"]["tick_hours"] = 1.0
    _dump(path, doc)


def _check_time() -> None:
    from engine.scenes import default_scene
    from engine.scenes.default_state import _background_tick, run_turn

    scene, app = default_scene.create_app(testing=True, llm_fn=_stub_llm)
    body = app.test_client().post("/api/game/new", json={"seed": 7}).get_json()
    session = scene.store.require(body["session_id"])
    state = session.engine.state
    assert (state.world_day, state.world_hour) == (1, 15)
    before = state.world_clock_hours
    state.last_sim_tick_at = 0.0                                        # the documented "a tick is owed now"
    assert _background_tick(state) == 0.0
    assert state.world_clock_hours == before
    state.last_sim_tick_at = 0.0
    run_turn(session, "The player chooses: Go on")
    assert session.engine.state.world_clock_hours == before


@MODES
def test_time_is_the_detectives(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _a_ticking_clock, tmp_path, monkeypatch):
        expect(canary, _check_time)


# =====================================================================================================================
# The gates (§10.0)
# =====================================================================================================================

HILL_REFUSAL = ("The gates up here open for cars, not for men on foot, and nobody at the top of the hill is "
                "expecting you.")
LIGHT_REFUSAL = "Down there you take a light or you do not go down."


def _no_requires(root: Path) -> None:
    path = root / "data" / "world" / "locations.yaml"
    doc = _load(path)
    for row in doc["locations"].values():
        for edge in (row.get("connections") or {}).values():
            edge.pop("requires", None)
            edge.pop("refusals", None)
    _dump(path, doc)


def _shut(run: Walk, there: str, sentence: str) -> None:
    """Not offered by the travel intent, and `move_to` refuses it with the gate's sentence."""
    from engine.game.engine import GameEngine

    assert there not in run.roads(), (run.state.location_id, there, run.roads())
    probe = copy.deepcopy(run.state)
    result = GameEngine(probe).move_to(there)
    assert not result.success and result.message == sentence, (there, result)
    assert probe.location_id == run.state.location_id


def _check_the_gates() -> None:
    from engine.game import trade

    run = Walk(seed=7)
    assert run.answered == [] and run.settle() == ["O1_the_retainer"]  # declined: `nf_took_the_case` unwritten
    case_to(run, 2)                                                     # the Ledger, then the Cadenza
    run.go(MIRADO)
    _shut(run, HILL, HILL_REFUSAL)
    flag(run.state, "nf_saw_the_manifest")
    run.go(HARBOUR)
    assert run.stage() == 3                                             # the drying room is known
    _shut(run, HILL, HILL_REFUSAL)
    _shut(run, DRYING, LIGHT_REFUSAL)
    run.until({"npc_here": "npc_pell"}, max_hours=30)
    assert run.state.world_hour >= 18 or run.state.world_hour < 4, run.state.world_hour   # Pell's hours, 18-03
    price = int(trade.quote(run.state, "npc_pell", LAMP)["total"])     # the lamp's price, read from the counter
    give(run.state, type="gold", delta=max(0, price - run.state.stats.gold))   # the retainer declined
    run.buy("npc_pell", LAMP)
    assert DRYING in run.roads()
    flag(run.state, "nf_took_the_case")
    assert HILL in run.roads()


@MODES
def test_the_gates_refuse(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _no_requires, tmp_path, monkeypatch):
        expect(canary, _check_the_gates)


# =====================================================================================================================
# Counterfactual echoes (§5.9, §10.0 row, Revision 1 I6)
# =====================================================================================================================

def _no_counterfactuals(root: Path) -> None:
    path = root / "data" / "epilogues" / "epilogue_index.yaml"
    doc = _load(path)
    doc.pop("counterfactuals")
    _dump(path, doc)


#: The four menu doors (a card with a beat to take and a beat to leave: the sequence doors offer one answer, so
#: no road is "not taken" there), each on its path's pinned seed (`tests/long_con_walks.py::SEEDS`).
ECHO_DOORS = ("clean_hands", "fourth_page", "sarns_arithmetic", "the_second_envelope")


def _door_lines(path: str) -> list[str]:
    """A card-only walk to ``path``'s door, in a session whose narrator is a stub; the door's card dealt, its
    beats offered as the previous turn's choices, the door beat taken through `run_turn`: the epilogue's
    counterfactual lines (the engine's pass runs before that turn's payload, spec §5.5)."""
    from unittest import mock

    from engine.content import director
    from engine.game.quests import QuestEngine
    from engine.scenes import default_state
    from tests import long_con_walks as walks

    session = default_state.SessionStore().create(seed=walks.SEEDS[path], llm_fn=_stub_llm)
    run = walks.Run(state=session.engine.state)
    run.ledger = session.ledger

    def refuse(*_a: Any, **_k: Any) -> None:
        raise AssertionError("a card-only walk raised a narrative flag")
    with mock.patch.object(QuestEngine, "set_narrative_flag", staticmethod(refuse)):
        walks.PATHS[path](run)
        assert run.at_door, (path, run.dealt[-6:])
        director.ensure_scene(session.engine.state, ledger=session.ledger)
        card, beat = walks.DOORS[path][1:]
        assert director.active(session.engine.state) and director.current_card(session.engine.state).id == card
        offered = [o["id"] for o in director.options(session.engine.state)]
        assert beat in offered and len(offered) >= 2, (card, offered)
        session.last_turn = {"choices": [{"id": str(i), "text": f"Beat {o}", "intent": {"action": "card", "target": o}}
                                         for i, o in enumerate(offered)]}
        with mock.patch.object(default_state, "_background_tick", lambda st: 0.0):
            payload = default_state.run_turn(session, f"The player chooses: {beat}",
                                             intent={"action": "card", "target": beat})
    return list((payload.get("ending") or {}).get("counterfactuals") or [])


def _check_echoes() -> None:
    """Measured v0.29.0 T10 (the pinned seeds): Clean Hands' and the Fourth Page's doors each keep a line, the
    other two menu doors none (their projections differ in no signal a day ahead)."""
    found = {path: _door_lines(path) for path in ECHO_DOORS}
    assert found["clean_hands"] and found["fourth_page"], (NO_ECHO, found)
    for lines in found.values():
        for line in lines:
            assert line.startswith(("Another door was still open.", "You took the near door.", "Had you gone with")), line
            assert "“" in line and re.search(r"by day \d+\.$", line), line


#: The one assertion the echo row's canary must trip (v0.29.0 T14: a bare AssertionError from any walk would do).
NO_ECHO = "no counterfactual line kept at a menu door"


@MODES
def test_counterfactual_echoes_are_kept(canary, tmp_path, monkeypatch) -> None:
    with story(canary, _no_counterfactuals, tmp_path, monkeypatch):
        if not canary:
            _check_echoes()
            return
        with pytest.raises(AssertionError, match=NO_ECHO):
            _check_echoes()
