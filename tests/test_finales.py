"""
Every shipped game can be finished.

NOTHING TESTED THIS. The engine has an ending system, an ending MODULE
(Speak/Act/Seal) and an epilogue system, all three well covered in isolation --
and no test anywhere drove a single story through
``ending_lock -> ending_module -> epilogue``. The consequences were not
theoretical:

* **The Wicked Garden could not be finished by playing it.** Its only
  ``ending_lock`` sits on a card in ``day_09_finale``, and nothing in a running
  game ever dealt a deck.
* **THE LONG CON could not end at all.** No ``endings:``, no ``epilogues:``,
  and its single quest had no ``on_complete`` -- finishing all four stages
  awarded nothing and set no flag.
* **dev-story declared three endings and three epilogue cards** and emitted
  neither ``ending_lock`` nor ``ending_module`` anywhere.

The nearest thing that existed was ``test_wicked_garden_scenes.py``, which
calls ``deck.resolve_card`` directly -- i.e. it tested the offline walker's
path, not the game's. So these tests deliberately assert the CHAIN rather than
its parts, and the graph cases go through ``run_turn``, because "the effect
applies" and "a player can reach the effect" are the two claims that came apart.
"""

from __future__ import annotations

import json
from collections import namedtuple

import pytest

from engine.games import registry
from engine.persistence import reset_save_store

from endings_driver import Door, EndingDoor, drive
from tests import clockwork_doors as cd
from tests import garden_doors as gd
from tests import long_con_walks as lw
from tests import neon_walks as nw
# The measured standing A Lantern gates on, pinned to endings.yaml by
# test_hue_and_cry.py::test_a_lanterns_standing_is_the_measured_one.
from test_hue_and_cry import LANTERN_STANDING
# Guildmaster's measured standing, pinned the same way (v0.17 T6).
from test_hue_and_cry import GUILD_STANDING


@pytest.fixture(autouse=True)
def _saves(tmp_path, monkeypatch):
    from engine.persistence.saves import SaveStore

    reset_save_store()
    store = SaveStore(root=tmp_path / "saves")
    monkeypatch.setattr("engine.scenes.default_state.get_save_store", lambda: store)
    yield
    reset_save_store()


def _activate(slug: str):
    registry.activate(slug)


def _finish_chain(state) -> None:
    """Lock an ending and play its module, the way a finale quest does."""
    from engine.game import effects

    effects.apply_effect(state, {"type": "ending_lock"})
    effects.apply_effect(state, {"type": "ending_module"})


def _assert_finale(state, slug: str) -> None:
    from engine.game import endings as endings_module
    from engine.game import epilogue as epilogue_module

    locked = endings_module.locked(state)
    assert locked, f"{slug}: ending_lock produced no locked ending"

    card = epilogue_module.for_state(state)
    assert card is not None, (
        f"{slug}: the ending locked and its module ran, and no epilogue came "
        "back -- the run reaches its end and the player is shown nothing"
    )
    rendered = card.to_dict()
    assert rendered.get("title"), f"{slug}: epilogue has no title"


# -- every game declares a reachable finale ------------------------------


#: Every story that can be played to an ending; any other shipped story says
#: `endless: true` (v0.22.0, AUTHORING §2.6).
FINALE_SLUGS = ["clockwork-dark", "neon-city", "wicked-garden", "the-long-con", "dev-story", "hue-and-cry"]


def test_an_endless_story_declares_no_ending_and_says_so() -> None:
    """Every shipped manifest is in the finale list or says `endless: true` (spec §2.4)."""
    from engine.games import registry

    finale = set(FINALE_SLUGS)
    for slug, manifest in registry.discover().items():
        if slug in finale:
            assert not manifest.endless, manifest.slug
        else:
            assert manifest.endless, f"{slug} is neither finishable nor endless"
            assert not manifest.paths.get("endings") and not manifest.paths.get("epilogues")


@pytest.mark.parametrize("slug", FINALE_SLUGS)
def test_every_shipped_game_can_reach_an_epilogue(slug: str) -> None:
    """
    THE HEADLINE GATE. Two of these five could not do this at all.

    Driven through the effect pair the finale quests and finale cards actually
    declare, rather than through one story's content, so it asks the same
    question of a graph story, a deck story and a hybrid.
    """
    _activate(slug)
    try:
        from engine.game.state import GameState

        state = GameState()
        _finish_chain(state)
        _assert_finale(state, slug)
    finally:
        registry.deactivate()


@pytest.mark.parametrize("slug", FINALE_SLUGS)
def test_every_shipped_game_declares_a_fail_forward(slug: str) -> None:
    """
    A run that qualifies for nothing still has to land somewhere.

    Without this the finale depends on the player having earned a specific
    ending, and the ones who did not get a locked story with no last page.
    """
    _activate(slug)
    try:
        from engine.game import endings as endings_module

        assert endings_module.fail_forward_id(), f"{slug} declares no fail_forward"
    finally:
        registry.deactivate()


# -- every registered ending, through its own door (v0.17) ---------------
#
# `tests/endings_driver.py` drives ONE ending through ONE real door -- a quest,
# a card beat, a set-piece or a death -- and asserts it locked that ending and
# shows that ending's card. The shape of a row is in its docstring. A story in
# COMPLETE_DOORS must register every ending it declares, so an ending added
# without a door (or a door that locks the wrong ending) fails here, not at
# the end of somebody's run.


def _earn_an_honest_wage(state) -> None:
    """HUE & CRY's labour record (v0.17 T5): a shift for Dock Mag through the
    `work` code a turn runs -- the real roll -- repeated each morning until
    one is paid."""
    from engine.game import economy
    from engine.game.clock import advance_time
    from engine.game.effects import apply_effect

    state.location_id = "tallow_docks"
    for _ in range(8):
        hour = int(state.world_hour)
        if not 5 <= hour < 13:
            advance_time(state, (7 - hour) % 24 or 24)
        apply_effect(state, {"type": "hunger", "delta": -state.hunger})
        apply_effect(state, {"type": "stamina", "delta": state.stats.max_stamina})
        assert economy.work(state, "dock_portering")["worked"]
        if state.flags.get("honest_wage_earned"):
            return
    raise AssertionError("eight mornings on the quay and never paid")


def _to_the_hour(state, hour: int) -> None:
    from engine.game.clock import advance_time
    from engine.game.effects import apply_effect

    apply_effect(state, {"type": "hunger", "delta": -state.hunger})
    advance_time(state, (hour - int(state.world_hour)) % 24 or 24)


def _board_the_evening_barge(state) -> None:
    """HUE & CRY's barge: an honest wage earned (v0.17 T5: the barge takes
    only a thief who has earned Honest After All), then on the docks, in the
    evening, aboard."""
    from engine.game.effects import apply_effect

    assert state.location_id == "tallow_docks"
    _earn_an_honest_wage(state)
    _to_the_hour(state, 18)
    apply_effect(state, {"type": "flag", "flag": "nf_boarded_the_evening_barge"})


def _aboard_without_a_wage(state) -> None:
    """The barge's door, unearned: a clean name, square with the fences, and
    never a day's honest work."""
    from engine.game.effects import apply_effect

    _to_the_hour(state, 18)
    apply_effect(state, {"type": "flag", "flag": "nf_boarded_the_evening_barge"})


def _aboard_with_the_heart(state) -> None:
    """The barge's door, unearned by the heart alone: a wage earned, the
    Magpie named rightly, the Showing's heist won (F2's own on_pass effects,
    the sacrilege filed on the Magpie's mask), then aboard at dusk."""
    from engine.game.effects import apply_effect

    _earn_an_honest_wage(state)
    _name_the_magpie_rightly(state)
    _lift_the_heart(state)
    _to_the_hour(state, 18)
    apply_effect(state, {"type": "flag", "flag": "nf_boarded_the_evening_barge"})


def _name_the_magpie_rightly(state) -> None:
    """What the front desk's right naming writes about the Watch's belief
    (lantern_house_desk.yaml `name_them` on_pass): the flag, the link broken."""
    from engine.game.effects import apply_effect

    assert apply_effect(state, {"type": "flag", "flag": "magpie_unmasked"})["ok"]
    assert apply_effect(state, {"type": "law_unlink", "a": "self", "b": "magpie"})["ok"]


def _on_the_green_at_the_fair(state) -> None:
    _fed_until(state, _hanging_fair_day(state), 10)
    state.location_id = "gallows_green"


def _unmasked_at_the_fair(state) -> None:
    """HUE & CRY's Cleared: the Magpie named rightly, then onto the Green
    while the fair is on -- where F3 is dealt."""
    _name_the_magpie_rightly(state)
    _on_the_green_at_the_fair(state)


def _after_the_fair_at_the_desk(state) -> None:
    """The morning after the fair, at the Lantern House. The quests pass runs
    once during the fair, as every turn runs it, recording it as seen."""
    from engine.game.quests import QuestEngine
    from engine.world import schedules

    spec = schedules.load_schedules()["events"]["hanging_fair"]
    _fed_until(state, int(spec["on_day"]), 10)
    QuestEngine.evaluate(state)
    _fed_until(state, int(spec["on_day"]) + int(spec["duration_days"]), 9)
    state.location_id = "lantern_house"


def _unmasked_after_the_fair(state) -> None:
    """HUE & CRY's Cleared, its second door (T5 fix round 1): the fair has
    come and gone, the Magpie named rightly after it, the captain at the
    front desk at nine -- D4."""
    _after_the_fair_at_the_desk(state)
    _name_the_magpie_rightly(state)


def _at_the_desk_with_the_lamps(state, *, standing: int = LANTERN_STANDING) -> None:
    """HUE & CRY's A Lantern: the Magpie named rightly, the Watch's good
    opinion (lamps kept with it), never the captain's file used against her;
    at the Lantern House front desk at nine the next morning, while she is in."""
    from engine.game.effects import apply_effect

    _name_the_magpie_rightly(state)
    apply_effect(state, {"type": "reputation", "faction": "lantern_watch", "delta": standing})
    state.location_id = "lantern_house"
    _to_the_hour(state, 9)


def _at_the_desk_unnamed_with_the_lamps(state) -> None:
    """The Watch's good opinion kept, the Magpie never named: at the desk at nine."""
    from engine.game.effects import apply_effect

    apply_effect(state, {"type": "reputation", "faction": "lantern_watch",
                         "delta": LANTERN_STANDING})
    state.location_id = "lantern_house"
    _to_the_hour(state, 9)


def _at_the_desk_short_of_the_lamps(state) -> None:
    _at_the_desk_with_the_lamps(state, standing=LANTERN_STANDING - 1)


def _fed_until(state, day: int, hour: int) -> None:
    """The clock walked to ``day``/``hour`` through `advance_time` -- the path
    that raises a declared world event on its day -- fed before each step."""
    from engine.game.clock import advance_time
    from engine.game.effects import apply_effect

    target = float((day - 1) * 24 + hour)
    while state.world_clock_hours < target:
        if state.hunger > 0:
            apply_effect(state, {"type": "hunger", "delta": -state.hunger})
        advance_time(state, min(6.0, target - state.world_clock_hours))


def _hanging_fair_day(state, *, offset: int = 0) -> int:
    """HUE & CRY's `hanging_fair` (data/world/schedules.yaml): its first day,
    plus ``offset``, bounded by its length."""
    from engine.world import schedules

    spec = schedules.load_schedules()["events"]["hanging_fair"]
    assert 0 <= offset < int(spec["duration_days"])
    return int(spec["on_day"]) + offset


def _held_when_the_fair_comes(state) -> None:
    """Arrested on the quay's charge the day before the fair, and questioned
    -- the interrogation dealt and answered the way a turn deals it."""
    from engine.content import director
    from engine.game.effects import apply_effect

    _fed_until(state, _hanging_fair_day(state) - 1, 12)
    state.location_id = "tallow_docks"
    apply_effect(state, {"type": "report", "deed": "pickpocket", "guise": "magpie",
                         "jurisdiction": "quay", "precision": 0.3})
    assert apply_effect(state, {"type": "arrest"})["ok"]
    assert director.ensure_scene(state)
    while director.active(state):
        director.resolve(state, chosen=director.options(state)[-1]["id"])


def _held_at_the_hanging_fair(state) -> None:
    """HUE & CRY's The Rope, its death door (death.yaml `terminal`): in the
    cells on the quay's charge while the Hanging Fair is on. The fair is the
    declared event (data/world/schedules.yaml), raised by the calendar
    itself: the clock is walked into its first day."""
    _held_when_the_fair_comes(state)
    _fed_until(state, _hanging_fair_day(state), 10)


def _held_on_the_fairs_last_morning(state) -> None:
    """HUE & CRY's The Rope, its hanging door: held since before the fair,
    walked to nine on its last morning, when the gallows deck falls due."""
    from engine.world import schedules

    spec = schedules.load_schedules()["events"]["hanging_fair"]
    _held_when_the_fair_comes(state)
    _fed_until(state, _hanging_fair_day(state, offset=int(spec["duration_days"]) - 1), 9)


# -- endings II (v0.17 T6) ------------------------------------------------

#: Where each suspect is found alone enough to be asked, and an hour they are
#: there (data/scenes/the_confrontation.yaml).
_HAUNTS = {"npc_wren": ("the_snuffs", 22), "npc_silas": ("the_snuffs", 21),
           "npc_imelda": ("silk_row", 10)}


def _play_hand(state, picks: dict) -> list:
    """Deal what is due here and answer it: ``picks`` by card id, otherwise the
    last option (every door card's last option is its roll-free "not yet")."""
    from engine.content import director

    dealt = director.ensure_scene(state)
    assert dealt and dealt[0]["result"].get("ok"), dealt
    answered = []
    guard = 0
    while director.active(state) and guard < 16:
        guard += 1
        card = director.current_card(state)
        answered.append(card.id)
        chosen = picks.get(card.id) or director.options(state)[-1]["id"]
        assert director.resolve(state, chosen=chosen)["ok"]
    return answered


def _sworn_to_the_company(state) -> None:
    """The initiation, dealt at the long table on the first evening and
    answered roll-free where it can be (its last option), as a player swears."""
    from engine.content import director

    _fed_until(state, 1, 20)
    state.location_id = "the_snuffs"
    dealt = director.ensure_scene(state)
    assert dealt and dealt[0]["result"]["deck_id"] == "initiation", dealt
    while director.active(state):
        card = director.current_card(state)
        options = director.options(state)
        director.resolve(state, chosen=options[-1]["id"] if card.id != "I3_the_oath"
                         else options[0]["id"])
    assert state.flags.get("guild_initiated")


def _the_magpies_partner(state) -> None:
    """PARTNERS' first half: two of the real Magpie's clues carried out of the
    city's houses (the engine's own `clues.take`), then to the Magpie's haunt
    at an hour they are there, where the confrontation deck is dealt, and the
    name said -- rightly."""
    from engine.world import agendas, clues

    magpie = agendas.role(state, "magpie")
    rows = [cid for cid, row in clues.spec()["clues"].items()
            if row["points_to"] == magpie][:2]
    for cid in rows:
        assert clues.take(state, {"id": f"prem_{cid}", "name": "a house", "clue": cid})
    where, hour = _HAUNTS[magpie]
    _fed_until(state, 2, hour)
    state.location_id = where
    card = {"npc_wren": "C1_wrens_stair", "npc_silas": "C1_silas_taproom",
            "npc_imelda": "C1_imeldas_parlour"}[magpie]
    # In the Snuffs of an evening a thief not yet sworn meets the Company
    # first (the initiation is due there too); the confrontation is dealt on
    # the next turn, as a player would find it.
    for _ in range(3):
        if card in _play_hand(state, {card: "say_it"}):
            break
    assert state.flags.get("partners_with_the_magpie")


def _on_the_hill_after_the_fair(state) -> None:
    """The fair come (the quests pass runs once during it) and gone, and up
    on Margrave's Hill at eleven on the night after its last day."""
    from engine.game.quests import QuestEngine
    from engine.world import schedules

    spec = schedules.load_schedules()["events"]["hanging_fair"]
    _fed_until(state, int(spec["on_day"]), 10)
    QuestEngine.evaluate(state)
    _fed_until(state, int(spec["on_day"]) + int(spec["duration_days"]), 23)
    state.location_id = "margraves_hill"


def _partners_on_the_hill_after_the_fair(state) -> None:
    """HUE & CRY's Partners, its second door (T8 fix round 1): the Magpie
    found out and thrown in with, and the fair gone by -- up the Hill by
    night, where the_last_job is dealt."""
    _the_magpies_partner(state)
    _on_the_hill_after_the_fair(state)


def _partners_at_the_fair(state) -> None:
    """HUE & CRY's Partners: the Magpie found out and thrown in with, then
    onto the Green at the Hanging Fair -- where F6 is dealt."""
    _the_magpies_partner(state)
    _on_the_green_at_the_fair(state)


def _the_hearts_getaway_begun(state) -> None:
    """HUE & CRY's The Legend: on the Green at the fair, the fair hand dealt
    and played through the director -- the Showing answered `lift_the_heart`,
    its severe stealth roll forced to succeed (the only thing forced) --
    then the quests pass at the turn's end (the getaway quest starts), then
    one street home to the Snuffs."""
    from unittest import mock

    from engine.content import director
    from engine.game import checks, inventory
    from engine.game.quests import QuestEngine

    real = checks.resolve

    def succeeds(*args, **kwargs):
        result = real(*args, **kwargs)
        result.degree = "success"
        return result

    _on_the_green_at_the_fair(state)
    dealt = director.ensure_scene(state)
    assert dealt and dealt[0]["result"]["deck_id"] == "fair_day", dealt
    assert "F2_the_showing" in dealt[0]["result"]["card_ids"]
    with mock.patch.object(checks, "resolve", succeeds):
        while director.active(state):
            card = director.current_card(state)
            chosen = ("lift_the_heart" if card.id == "F2_the_showing"
                      else director.options(state)[0]["id"])
            assert director.resolve(state, chosen=chosen)["ok"]
    assert inventory.quantity(state, "everflame_heart") == 1
    QuestEngine.evaluate(state)
    state.location_id = "the_snuffs"


def _on_the_green_without_the_heart(state) -> None:
    """The Legend's door, unearned: the fair on, the heart never lifted, the
    thief walks home to the Snuffs anyway."""
    from engine.game.quests import QuestEngine

    _on_the_green_at_the_fair(state)
    QuestEngine.evaluate(state)
    state.location_id = "the_snuffs"


def _at_the_long_table_after_the_fair(state) -> None:
    """The fair come (the quests pass runs once during it, as a turn runs it,
    recording it as seen) and gone, and back at the long table on the first
    evening after it. (T8 fix round 1: Gannet names nobody before the fair.
    The Guildmaster rows run on seed 2, where Silas's rise never fills on its
    own by then; on seed 11 it does on day 7.)"""
    from engine.game.quests import QuestEngine
    from engine.world import schedules

    spec = schedules.load_schedules()["events"]["hanging_fair"]
    _fed_until(state, int(spec["on_day"]), 10)
    QuestEngine.evaluate(state)
    _fed_until(state, int(spec["on_day"]) + int(spec["duration_days"]), 22)
    state.location_id = "the_snuffs"


def _the_hall_at(state, standing: int) -> None:
    """The Hall's good opinion brought to ``standing`` (after the walk, which
    Silas's robberies of the Company's ward can lower)."""
    from engine.game.effects import apply_effect

    now = int(state.reputations.get("honest_company", 0))
    apply_effect(state, {"type": "reputation", "faction": "honest_company",
                         "delta": standing - now})


def _gannets_lever(state) -> None:
    """Gannet's lever held: the strike fund's IOUs read at her house (the
    flag a job's getaway writes, jobs.SECRET_HELD_PREFIX)."""
    from engine.game.effects import apply_effect
    from engine.world import jobs

    apply_effect(state, {"type": "flag",
                         "flag": f"{jobs.SECRET_HELD_PREFIX}prem_gannets_house:fund_of_ious"})


def _gannets_measure_taken(state, *, standing: int = GUILD_STANDING) -> None:
    """HUE & CRY's Guildmaster: sworn on the first evening, the fair come and
    gone, the Hall's good opinion brought to ``standing`` and Gannet's lever
    held -- then at the long table that evening."""
    _sworn_to_the_company(state)
    _at_the_long_table_after_the_fair(state)
    _the_hall_at(state, standing)
    _gannets_lever(state)


def _gannets_measure_short_of_the_hall(state) -> None:
    _gannets_measure_taken(state, standing=GUILD_STANDING - 1)


def _gannets_measure_before_the_fair(state) -> None:
    """Guildmaster, unearned by the calendar alone (T8 fix round 1): sworn,
    trusted and measured on the first night -- at the long table, long
    before the Hanging Fair."""
    _sworn_to_the_company(state)
    _the_hall_at(state, GUILD_STANDING)
    _gannets_lever(state)
    _fed_until(state, 1, 22)
    state.location_id = "the_snuffs"


def _silas_has_split_the_company(state) -> None:
    """Silas Crook's clock wound full (clocks.yaml `silas_rise`) and its beat
    fired through the clock table, as `advance_time` fires it."""
    from engine.game import clocks

    clocks.advance(state, "silas_rise", 5, why="test: the Company split")
    clocks.resolve(state)
    assert state.flags.get("silas_splits_the_company")


def _sworn_when_silas_moves(state) -> None:
    """HUE & CRY's The Dapper's City: sworn to the Company, Silas's rise
    complete, and onto the Green at the fair -- where F4 is dealt."""
    _sworn_to_the_company(state)
    _silas_has_split_the_company(state)
    _on_the_green_at_the_fair(state)


def _unsworn_when_silas_moves(state) -> None:
    """The Dapper's City's door, unearned: Silas's rise complete, the thief
    never sworn to the Company."""
    _silas_has_split_the_company(state)
    _on_the_green_at_the_fair(state)


# -- all eight, held (v0.17 T7): one unearned setup per gate clause ---------
#
# Each leaves out exactly ONE clause of its ending's gate (endings.yaml) and
# meets the rest, so the row proves that clause alone keeps the door shut.


def _at_the_desk_having_squeezed_her(state) -> None:
    """A Lantern, unearned by the squeeze alone: the captain's own Magpie
    file read in her office (the flag a job's getaway writes) and struck
    against her while the Watch held something on you -- then the Magpie
    named rightly and the lamps kept, at the desk at nine."""
    from engine.game import threads
    from engine.game.effects import apply_effect
    from engine.world import jobs

    state.location_id = "lantern_house"
    _to_the_hour(state, 19)
    apply_effect(state, {"type": "flag",
                         "flag": f"{jobs.SECRET_HELD_PREFIX}prem_captains_office:magpie_file"})
    assert apply_effect(state, {"type": "report", "deed": "pickpocket", "guise": "magpie",
                                "jurisdiction": "wick", "precision": 1.0})["ok"]
    sealed = threads.seal(state, threads.offer(state, "ardane_magpie_file"))
    assert sealed["ok"], sealed
    _at_the_desk_with_the_lamps(state)


def _aboard_and_sought_on_the_quay(state) -> None:
    """Honest After All, unearned by your own record alone: a wage earned,
    then your own face filed on the Quay until it is `sought` there, aboard
    at dusk."""
    from test_hue_and_cry import _sought_on_the_quay

    _earn_an_honest_wage(state)
    _sought_on_the_quay(state)
    state.location_id = "tallow_docks"
    _aboard_without_a_wage(state)


def _aboard_having_stolen_unseen(state) -> None:
    """Honest After All, unearned by a theft nobody saw (T8 fix round 1, the
    owner's ruling): a wage earned, one purse lifted where nobody was --
    no witness, no report, the Watch's file clean -- then aboard at dusk."""
    from engine.world import law

    _earn_an_honest_wage(state)
    assert law.commit_deed(state, "pickpocket", location="old_bell_tower")["witnesses"] == []
    state.location_id = "tallow_docks"
    _aboard_without_a_wage(state)


def _aboard_having_squeezed(state) -> None:
    """Honest After All, unearned by a squeeze struck and PAID (T8 fix round
    2): nothing committed, nothing filed -- only the Blackmail thread
    remembers -- then aboard at dusk."""
    from test_hue_and_cry import _squeezed_and_paid

    _earn_an_honest_wage(state)
    _squeezed_and_paid(state)
    _aboard_without_a_wage(state)


def _aboard_on_pells_credit(state) -> None:
    """Honest After All, unearned by a fence's open credit alone."""
    from test_hue_and_cry import _on_credit

    _earn_an_honest_wage(state)
    _on_credit(state)
    state.location_id = "tallow_docks"
    _aboard_without_a_wage(state)


def _aboard_having_welshed(state) -> None:
    """Honest After All, unearned by a welsh on a fence's book alone."""
    from test_hue_and_cry import _welshed

    _earn_an_honest_wage(state)
    _welshed(state)
    _aboard_without_a_wage(state)


def _lift_the_heart(state) -> None:
    """F2's `lift_the_heart` on_pass effects, through `apply_effect` (no
    session ledger here, so the ledger fact is left out)."""
    from engine.content import deck
    from engine.game.effects import apply_effect

    card = next(c for c in deck.load_deck("fair_day").cards if c.id == "F2_the_showing")
    beat = next(b for b in card.beats if b["id"] == "lift_the_heart")
    for effect in beat["gate"]["on_pass"]["effects"]:
        if effect["type"] != "ledger_fact":
            assert apply_effect(state, effect)["ok"], effect


def _partners_with_the_heart_already(state) -> None:
    """Partners, unearned by the heart already taken alone: the Magpie found
    out and thrown in with, the heart lifted, then on the Green at the fair."""
    _the_magpies_partner(state)
    _lift_the_heart(state)
    _on_the_green_at_the_fair(state)


def _partners_who_gave_them_up(state) -> None:
    """Partners, out of reach: the Magpie thrown in with, then named at the
    captain's desk all the same -- on the Green at the fair."""
    _the_magpies_partner(state)
    _name_the_magpie_rightly(state)
    _on_the_green_at_the_fair(state)


def _home_with_the_heart_but_held(state) -> None:
    """The Legend, unearned by the Watch's hand alone: the heart lifted and
    the getaway begun, home to the Snuffs -- and arrested there."""
    from engine.game.effects import apply_effect

    _the_hearts_getaway_begun(state)
    apply_effect(state, {"type": "report", "deed": "pickpocket", "guise": "self",
                         "jurisdiction": "wick", "precision": 1.0})
    assert apply_effect(state, {"type": "arrest"})["ok"]
    from engine.world import law

    assert law.in_custody(state)


def _gannets_measure_unsworn(state) -> None:
    """Guildmaster, unearned by the oath alone: the Hall's good opinion and
    Gannet's lever held, never sworn at the long table."""
    _at_the_long_table_after_the_fair(state)
    _the_hall_at(state, GUILD_STANDING)
    _gannets_lever(state)


def _sworn_and_trusted_without_her_measure(state) -> None:
    """Guildmaster, unearned by Gannet's measure alone: sworn, the Hall's
    good opinion, and neither her blessing nor her lever."""
    _sworn_to_the_company(state)
    _at_the_long_table_after_the_fair(state)
    _the_hall_at(state, GUILD_STANDING)


def _gannets_measure_with_the_heart(state) -> None:
    """Guildmaster, unearned by the heart alone: everything else held, and
    the Everflame's heart under the coat."""
    _gannets_measure_taken(state)
    _lift_the_heart(state)


def _gannets_measure_after_silas_won(state) -> None:
    """Guildmaster, out of reach: sworn, trusted and measured -- and Silas
    Crook's rise complete, nobody having stood against him."""
    _sworn_to_the_company(state)
    _at_the_long_table_after_the_fair(state)
    _silas_has_split_the_company(state)
    _the_hall_at(state, GUILD_STANDING)
    _gannets_lever(state)


def _sworn_before_silas_moves(state) -> None:
    """The Dapper's City, unearned by Silas's rise alone: sworn, on the Green
    at the fair, his clock not yet full."""
    _sworn_to_the_company(state)
    _on_the_green_at_the_fair(state)
    assert not state.flags.get("silas_splits_the_company")


def _sworn_when_silas_was_stopped(state) -> None:
    """The Dapper's City, out of reach: sworn, Silas's rise complete, and
    stood against and beaten (F4 `stand_against_him`'s on_pass effects) --
    on the Green at the fair."""
    from engine.content import deck
    from engine.game.effects import apply_effect

    _sworn_to_the_company(state)
    _silas_has_split_the_company(state)
    card = next(c for c in deck.load_deck("fair_day").cards
                if c.id == "F4_silas_makes_his_move")
    beat = next(b for b in card.beats if b["id"] == "stand_against_him")
    for effect in beat["gate"]["on_pass"]["effects"]:
        if effect["type"] != "ledger_fact":
            assert apply_effect(state, effect)["ok"], effect
    _on_the_green_at_the_fair(state)


def _sworn_when_silas_moves_having_named_one(state) -> None:
    """The Dapper's City, out of reach: sworn, Silas's rise complete, and a
    name laid on the captain's desk (rightly) -- on the Green at the fair."""
    _sworn_to_the_company(state)
    _silas_has_split_the_company(state)
    _name_the_magpie_rightly(state)
    _on_the_green_at_the_fair(state)


def _sworn_when_silas_moves_as_a_partner(state) -> None:
    """The Dapper's City, out of reach: sworn, the Magpie's partner, Silas's
    rise complete -- on the Green at the fair."""
    _sworn_to_the_company(state)
    _the_magpies_partner(state)
    _silas_has_split_the_company(state)
    _on_the_green_at_the_fair(state)


ENDING_DOORS = [
    EndingDoor("hue-and-cry", "honest_after_all", Door.quest("the_evening_barge"),
               _board_the_evening_barge, seed=11),
    # v0.17 T5: Cleared at the fair (F3, the real Magpie taken), A Lantern at
    # the front desk (D3, the captain's badge).
    EndingDoor("hue-and-cry", "cleared",
               Door.card("fair_day", "F3_the_real_magpie", "see_it_done"),
               _unmasked_at_the_fair, seed=11),
    # Cleared after the fair (fix round 1): the captain, at the front desk.
    EndingDoor("hue-and-cry", "cleared",
               Door.card("lantern_house_desk", "D4_cleared_at_the_desk", "hear_it_said"),
               _unmasked_after_the_fair, seed=11),
    EndingDoor("hue-and-cry", "a_lantern",
               Door.card("lantern_house_desk", "D3_the_badge", "take_the_badge"),
               _at_the_desk_with_the_lamps, seed=11),
    # Fix round 2: with both earned, the badge card is also Cleared's door.
    EndingDoor("hue-and-cry", "cleared",
               Door.card("lantern_house_desk", "D3_the_badge", "clear_my_name"),
               _at_the_desk_with_the_lamps, seed=11),
    EndingDoor("hue-and-cry", "the_rope", Door.death(), _held_at_the_hanging_fair, seed=11),
    # The Rope's other door (v0.17 T3): the hanging itself, no death needed.
    EndingDoor("hue-and-cry", "the_rope",
               Door.card("the_gallows", "G1_the_last_morning", "head_up"),
               _held_on_the_fairs_last_morning, seed=11),
    # v0.17 T6. Partners at the fair (F6, the heart taken with the Magpie the
    # confrontation found); The Legend on the getaway home (the quest the
    # heist starts); Guildmaster at the long table (the Porters' Hall); The
    # Dapper's City at the fair (F4), standing with Silas -- or failing to
    # stop him (test_hue_and_cry.py drives that branch on a forced roll).
    EndingDoor("hue-and-cry", "partners",
               Door.card("fair_day", "F6_the_heist_together", "take_it_together"),
               _partners_at_the_fair, seed=11),
    EndingDoor("hue-and-cry", "the_legend", Door.quest("the_heart_goes_home"),
               _the_hearts_getaway_begun, seed=11),
    EndingDoor("hue-and-cry", "guildmaster",
               Door.card("porters_hall", "P1_the_needles", "take_the_chair"),
               _gannets_measure_taken, seed=2),
    # T8 fix round 1: Partners after the fair, up the Hill by night.
    EndingDoor("hue-and-cry", "partners",
               Door.card("the_last_job", "L1_the_heart_by_night", "take_it_together"),
               _partners_on_the_hill_after_the_fair, seed=11),
    EndingDoor("hue-and-cry", "the_dappers_city",
               Door.card("fair_day", "F4_silas_makes_his_move", "stand_with_him"),
               _sworn_when_silas_moves, seed=11),
    # The Wicked Garden (v0.27.0 §4.2, §12.1): every ending through its door at its
    # ground, each earned by a card-only walk from a new game (tests/garden_doors.py:
    # cards answered, morning roads and overlay presses, never an effect written), and
    # the fail-forward twice: at the Pools with Lior's legion unearned, and by the
    # backstop for a run that walks past every door into day 12.
    *[EndingDoor("wicked-garden", ending, Door.card(*gd.DOORS[ending]), gd.walk_to(ending),
                 seed=gd.SEEDS[ending])
      for ending in sorted(gd.DOORS)],
    EndingDoor("wicked-garden", "E4e", Door.card(*gd.BACKSTOP),
               gd.walk_to("E4e", linger_until_day=gd.BACKSTOP_DAY), seed=gd.SEEDS["E4e"]),
    # The Clockwork Dark (v0.25.0 §4.2): ten doors, every ending locked by name.
    EndingDoor("clockwork-dark", "the_hearth_holds",
               Door.card("the_morning_firing", "H1_the_question", "stay"), cd.hearth_door, seed=7),
    EndingDoor("clockwork-dark", "the_dark_keeps_its_hours",
               Door.card("the_morning_firing", "H1_the_question", "stay_anyway"), cd.stay_anyway_door, seed=7),
    EndingDoor("clockwork-dark", "the_dark_keeps_its_hours", Door.death(), cd.second_death_door, seed=7),
    EndingDoor("clockwork-dark", "the_long_witness",
               Door.card("the_count_kept", "W1_the_list", "give_it"), cd.witness_door, seed=7),
    EndingDoor("clockwork-dark", "the_counted_march",
               Door.card("the_muster_roll", "M1_strike_the_name", "strike_it"), cd.march_door, seed=7),
    EndingDoor("clockwork-dark", "the_named_wound",
               Door.card("the_morning_firing", "Q1_tell_her_or_dont", "tell_her"), cd.named_wound_door, seed=7),
    EndingDoor("clockwork-dark", "the_named_wound",
               Door.card("the_morning_firing", "Q1_tell_her_or_dont", "say_nothing"), cd.named_wound_door, seed=7),
    # (`pay_the_pin` and `pay_the_shard`, door 8's other beats, are walked by
    # test_clockwork_dark.py::test_s2_takes_exactly_the_thing_offered_and_the_price_is_asked.)
    EndingDoor("clockwork-dark", "the_price_asked",
               Door.card("the_price", "S2_pay_it", "pay_the_name"), cd.price_door_for("the_written_name"), seed=7),
    EndingDoor("clockwork-dark", "the_pin_and_the_join",
               Door.card("the_join", "J1_the_pin", "set_it"), cd.pin_door, seed=7),
    EndingDoor("clockwork-dark", "the_stopped_wheel",
               Door.card("the_stopped_wheel", "Z1_the_last_morning"), cd.last_hour_door, seed=7),
    # NEON CITY: THE CROSSING (v0.28.0 §4.3): twelve doors for nine endings, every one walked card-only
    # (tests/neon_walks.py), every ending locked by name.
    *[EndingDoor("neon-city", ending, Door.card(*nw.DOORS[path]), nw.walk_to(path), seed=nw.SEEDS[path])
      for path, ending in nw.ENDING_OF.items() if path != "third_knockout"],
    EndingDoor("neon-city", "a_name_they_stopped_saying", Door.death(), nw.walk_to("third_knockout"),
               seed=nw.SEEDS["third_knockout"]),
    # THE LONG CON (v0.29.0 §4.3): eight doors for six endings, every one walked card-only
    # (tests/long_con_walks.py), every ending locked by name.
    *[EndingDoor("the-long-con", ending, Door.card(*lw.DOORS[path]), lw.walk_to(path), seed=lw.SEEDS[path])
      for path, ending in lw.ENDING_OF.items()],
]

#: Stories whose every declared ending must have a row above (and, for each
#: gate clause of each earned ending, an UNEARNED_DOORS row below).
COMPLETE_DOORS = {"hue-and-cry", "clockwork-dark", "wicked-garden", "neon-city", "the-long-con"}


@pytest.mark.parametrize("case", ENDING_DOORS, ids=[c.label() for c in ENDING_DOORS])
def test_each_registered_ending_is_reached_through_its_own_door(case: EndingDoor) -> None:
    drive(case)


#: Each earned ending's REAL door, walked with the gate unmet: the setup
#: stands the player where the door is and leaves out ONE clause the ending
#: asks, meeting the rest. The door must not open -- the driver fails where
#: it would have locked -- and nothing is locked. (`match`: the driver's own
#: words for why. `clause`: the endings.yaml clause id the setup leaves out
#: -- or a tuple, where one state change fails two at once; the test asserts
#: these are the ONLY reasons the ending is not eligible, so each row proves
#: that clause keeps the door shut. v0.17 T7: every clause of
#: every earned ending has a row -- `test_every_gate_clause_has_an_unearned_row`.)
UnearnedDoor = namedtuple("UnearnedDoor", "ending_id door setup match clause seed slug entry",
                          defaults=(11, "hue-and-cry", "tallow_docks"))

UNEARNED_DOORS = [
    # Cleared: on the Green at the fair, the Magpie never named. The fair is
    # dealt; F3 is not in the hand.
    UnearnedDoor("cleared", Door.card("fair_day", "F3_the_real_magpie", "see_it_done"),
                 _on_the_green_at_the_fair, "is not in the hand", "unmasked"),
    # Cleared after the fair: at the desk the morning after, never named.
    UnearnedDoor("cleared", Door.card("lantern_house_desk", "D4_cleared_at_the_desk",
                                      "hear_it_said"),
                 _after_the_fair_at_the_desk, "does not hold", "unmasked"),
    # Cleared through the badge card, never named: nothing at the desk.
    UnearnedDoor("cleared", Door.card("lantern_house_desk", "D3_the_badge", "clear_my_name"),
                 _at_the_desk_unnamed_with_the_lamps, "does not hold", "unmasked"),
    # (Cleared's `no_wrong_name_standing` holds whenever `unmasked` does --
    # it is `any: [no wrong naming, unmasked]` -- so `unmasked` is its one
    # clause a state can lack.)
    #
    # A Lantern: at the desk in her hours, named rightly, one short of the
    # Watch's good opinion. Nothing at the desk is dealt.
    UnearnedDoor("a_lantern", Door.card("lantern_house_desk", "D3_the_badge", "take_the_badge"),
                 _at_the_desk_short_of_the_lamps, "does not hold", "lamps_kept"),
    # A Lantern: the lamps kept, never named.
    UnearnedDoor("a_lantern", Door.card("lantern_house_desk", "D3_the_badge", "take_the_badge"),
                 _at_the_desk_unnamed_with_the_lamps, "does not hold", "unmasked"),
    # A Lantern: named and the lamps kept, the captain's own file struck
    # against her.
    UnearnedDoor("a_lantern", Door.card("lantern_house_desk", "D3_the_badge", "take_the_badge"),
                 _at_the_desk_having_squeezed_her, "does not hold", "never_squeezed_her"),
    # Honest After All: aboard at dusk, never a wage. The quest never completes.
    UnearnedDoor("honest_after_all", Door.quest("the_evening_barge"), _aboard_without_a_wage,
                 "never completed", "an_honest_wage"),
    # Honest After All with the heart (T6 review round 1): an honest wage, the
    # Magpie named rightly -- so the heist's sacrilege is the Magpie's alone
    # and your own record is clean -- and the Everflame's heart in the pack.
    # (Since T8 fix round 1 a hand on the heart is thieving too, so the heart
    # never shuts it alone: `empty_handed` fails with `never_stole`.)
    UnearnedDoor("honest_after_all", Door.quest("the_evening_barge"), _aboard_with_the_heart,
                 "never completed", ("never_stole", "empty_handed")),
    # Honest After All: one purse lifted where nobody saw (T8 fix round 1).
    UnearnedDoor("honest_after_all", Door.quest("the_evening_barge"),
                 _aboard_having_stolen_unseen, "never completed", "never_stole"),
    # ...and by a squeeze struck and paid (T8 fix round 2).
    UnearnedDoor("honest_after_all", Door.quest("the_evening_barge"),
                 _aboard_having_squeezed, "never completed", "never_stole"),
    # Honest After All: your own face sought on the Quay; on Pell's credit;
    # welshed on Marrow's book.
    UnearnedDoor("honest_after_all", Door.quest("the_evening_barge"),
                 _aboard_and_sought_on_the_quay, "never completed", "a_clean_name"),
    UnearnedDoor("honest_after_all", Door.quest("the_evening_barge"), _aboard_on_pells_credit,
                 "never completed", "square_with_the_fences"),
    UnearnedDoor("honest_after_all", Door.quest("the_evening_barge"), _aboard_having_welshed,
                 "never completed", "square_with_the_fences"),
    # v0.17 T6. Partners: on the Green at the fair, never having found the
    # Magpie out. The fair is dealt; F6 is not in the hand.
    UnearnedDoor("partners", Door.card("fair_day", "F6_the_heist_together", "take_it_together"),
                 _on_the_green_at_the_fair, "is not in the hand", "in_league"),
    # Partners: the heart already taken alone; the Magpie given up.
    UnearnedDoor("partners", Door.card("fair_day", "F6_the_heist_together", "take_it_together"),
                 _partners_with_the_heart_already, "is not in the hand", "nothing_shared_yet"),
    UnearnedDoor("partners", Door.card("fair_day", "F6_the_heist_together", "take_it_together"),
                 _partners_who_gave_them_up, "is not in the hand", "never_gave_them_up"),
    # Partners after the fair: up the Hill by night, never having found the
    # Magpie out. Nothing on the Hill is dealt.
    UnearnedDoor("partners",
                 Door.card("the_last_job", "L1_the_heart_by_night", "take_it_together"),
                 _on_the_hill_after_the_fair, "does not hold", "in_league"),
    # The Legend: home to the Snuffs with the heart never lifted. The getaway
    # never starts.
    UnearnedDoor("the_legend", Door.quest("the_heart_goes_home"), _on_the_green_without_the_heart,
                 "never completed", "the_heart"),
    # The Legend: home with the heart, and held. The arrest takes the heart
    # with it (a `named` item is always hot: effects.py's arrest confiscates
    # every hot unit), so `still_free` never fails alone -- both reasons.
    UnearnedDoor("the_legend", Door.quest("the_heart_goes_home"), _home_with_the_heart_but_held,
                 "never completed", ("the_heart", "still_free")),
    # Guildmaster: sworn and Gannet's lever held, one short of the Hall's
    # good opinion. Nothing at the long table is dealt.
    UnearnedDoor("guildmaster", Door.card("porters_hall", "P1_the_needles", "take_the_chair"),
                 _gannets_measure_short_of_the_hall, "does not hold", "the_hall_trusts_you", seed=2),
    # Guildmaster: never sworn; no measure of Gannet's; the heart; Silas won.
    UnearnedDoor("guildmaster", Door.card("porters_hall", "P1_the_needles", "take_the_chair"),
                 _gannets_measure_unsworn, "does not hold", "sworn", seed=2),
    UnearnedDoor("guildmaster", Door.card("porters_hall", "P1_the_needles", "take_the_chair"),
                 _sworn_and_trusted_without_her_measure, "does not hold", "gannets_measure", seed=2),
    UnearnedDoor("guildmaster", Door.card("porters_hall", "P1_the_needles", "take_the_chair"),
                 _gannets_measure_with_the_heart, "does not hold", "no_heart_in_the_hall", seed=2),
    UnearnedDoor("guildmaster", Door.card("porters_hall", "P1_the_needles", "take_the_chair"),
                 _gannets_measure_after_silas_won, "does not hold", "silas_has_not_won", seed=2),
    # Guildmaster: everything else held on the first night, before the fair
    # (T8 fix round 1, the owner's ruling).
    UnearnedDoor("guildmaster", Door.card("porters_hall", "P1_the_needles", "take_the_chair"),
                 _gannets_measure_before_the_fair, "does not hold", "the_fair_has_come",
                 seed=2),
    # The Dapper's City: Silas's rise complete, the thief never sworn. The
    # fair is dealt; F4 is not in the hand.
    UnearnedDoor("the_dappers_city",
                 Door.card("fair_day", "F4_silas_makes_his_move", "stand_with_him"),
                 _unsworn_when_silas_moves, "is not in the hand", "sworn"),
    # The Dapper's City: sworn, Silas not yet risen (seed 2: on seed 11 his
    # clock fills on its own before the fair); stopped; a name taken to the
    # captain; the Magpie's partner.
    UnearnedDoor("the_dappers_city",
                 Door.card("fair_day", "F4_silas_makes_his_move", "stand_with_him"),
                 _sworn_before_silas_moves, "is not in the hand", "silas_won", seed=2),
    UnearnedDoor("the_dappers_city",
                 Door.card("fair_day", "F4_silas_makes_his_move", "stand_with_him"),
                 _sworn_when_silas_was_stopped, "is not in the hand", "nobody_stopped_him"),
    UnearnedDoor("the_dappers_city",
                 Door.card("fair_day", "F4_silas_makes_his_move", "stand_with_him"),
                 _sworn_when_silas_moves_having_named_one, "is not in the hand",
                 "nobody_stopped_him"),
    UnearnedDoor("the_dappers_city",
                 Door.card("fair_day", "F4_silas_makes_his_move", "stand_with_him"),
                 _sworn_when_silas_moves_as_a_partner, "is not in the hand",
                 "nobody_stopped_him"),
    # The Clockwork Dark (v0.25.0 §12.1): every clause of every earned ending.
    # `does not hold`: the door deck's `when:` fails (Plan decision 3: its tail
    # is `any:` of its cards' own gates, so no card eligible means no deal);
    # `is not in the hand`: the deck is dealt but the door card is not
    # (ruling I1); `refused`: the card is dealt and the door's beat is
    # filtered by its own `when:` (E5).
    *[UnearnedDoor(ending, door, setup, match, clause, 7, "clockwork-dark", "forest_clearing")
      for ending, door, setup, match, clause in (
        ("the_hearth_holds", Door.card("the_morning_firing", "H1_the_question", "stay"),
         cd.hearth_unplaced, "refused", "a_place_here"),
        # With `nf_hearth_taking_stock` unset at stage 1, no card of the
        # morning firing is eligible, so its `when:` fails (Plan decision 3).
        ("the_hearth_holds", Door.card("the_morning_firing", "H1_the_question", "stay"),
         cd.hearth_larder_unwalked, "does not hold", "larder_kept"),
        ("the_hearth_holds", Door.card("the_morning_firing", "H1_the_question", "stay"),
         cd.hearth_knowing, "refused", "unknowing"),
        ("the_hearth_holds", Door.card("the_morning_firing", "H1_the_question", "stay"),
         cd.hearth_consumed, "refused", "village_stands"),
        ("the_long_witness", Door.card("the_count_kept", "W1_the_list", "give_it"),
         cd.witness_blind, "does not hold", "eyes_open"),
        ("the_long_witness", Door.card("the_count_kept", "W1_the_list", "give_it"),
         cd.witness_deaf, "does not hold", "listened"),
        ("the_long_witness", Door.card("the_count_kept", "W1_the_list", "give_it"),
         cd.witness_uncounted, "does not hold", "counted"),
        ("the_long_witness", Door.card("the_count_kept", "W1_the_list", "give_it"),
         cd.witness_early, "does not hold", "stayed_three_counts"),
        ("the_long_witness", Door.card("the_count_kept", "W1_the_list", "give_it"),
         cd.witness_too_late, "does not hold", "world_still_turning"),
        ("the_counted_march", Door.card("the_muster_roll", "M1_strike_the_name", "strike_it"),
         cd.march_unmarched, "does not hold", "marched"),
        ("the_counted_march", Door.card("the_muster_roll", "M1_strike_the_name", "strike_it"),
         cd.march_uncounted, "does not hold", "counted"),
        ("the_counted_march", Door.card("the_muster_roll", "M1_strike_the_name", "strike_it"),
         cd.march_unserved, "does not hold", "served"),
        ("the_counted_march", Door.card("the_muster_roll", "M1_strike_the_name", "strike_it"),
         cd.march_marked, "does not hold", "still_on_the_rolls"),
        ("the_named_wound", Door.card("the_morning_firing", "Q1_tell_her_or_dont", "tell_her"),
         cd.named_unnamed, "does not hold", "named"),
        ("the_named_wound", Door.card("the_morning_firing", "Q1_tell_her_or_dont", "tell_her"),
         cd.named_undecided, "does not hold", "decided"),
        ("the_named_wound", Door.card("the_morning_firing", "Q1_tell_her_or_dont", "tell_her"),
         cd.named_unbaked, "does not hold", "baked"),
        ("the_named_wound", Door.card("the_morning_firing", "Q1_tell_her_or_dont", "tell_her"),
         cd.named_too_late, "does not hold", "wheel_still_turning"),
        # Plan decision 6: the price's clauses fail where the deck or the card refuses.
        ("the_price_asked", Door.card("the_price", "S2_pay_it", "pay_the_name"),
         cd.price_nothing_open, "does not hold", ("named", "chose", "paid")),
        ("the_price_asked", Door.card("the_price", "S2_pay_it", "pay_the_name"),
         cd.price_nothing_offered, "is not in the hand", ("chose", "paid")),
        ("the_pin_and_the_join", Door.card("the_join", "J1_the_pin", "set_it"),
         cd.pin_untaken, "does not hold", "pin_taken"),
        ("the_pin_and_the_join", Door.card("the_join", "J1_the_pin", "set_it"),
         cd.pin_spent, "does not hold", "pin_held"),
        ("the_pin_and_the_join", Door.card("the_join", "J1_the_pin", "set_it"),
         cd.pin_unwalked, "is not in the hand", "join_walked"),
        ("the_pin_and_the_join", Door.card("the_join", "J1_the_pin", "set_it"),
         cd.pin_too_late, "does not hold", "wheel_still_turning"),
        ("the_stopped_wheel", Door.card("the_stopped_wheel", "Z1_the_last_morning"),
         cd.wheel_still_turning, "is not eligible", "wheel_stopped"),
    )],
    # The Wicked Garden (v0.27.0 §12.1): every clause of every earned ending but those
    # UNFAILABLE names, each through its ending's door with that clause's writer avoided
    # (tests/garden_doors.py UNEARNED). The ground's deck is dealt and the door card is in
    # the hand; the ending's beat is filtered by its own `{ending: {eligible}}` gate, so the
    # driver's answer is `refused` (E5).
    *[UnearnedDoor(ending, Door.card(*gd.DOORS[ending]), gd.unearned(ending, clause), "refused", clause,
                   row.seed, "wicked-garden", "mortal_threshold")
      for (ending, clause), row in gd.UNEARNED.items()],
    # NEON CITY (v0.28.0 §12.1): every clause of every earned ending but those UNFAILABLE names, each
    # through its ending's door with that clause's writer avoided (tests/neon_walks.py UNEARNED). At the pen
    # the hall's deck is dealt and the pen is in the hand, and the ending's beat is filtered by its own
    # `{ending: {eligible}}` gate, so the driver refuses the door card; `L1`'s deck reads its door's gate in
    # its own `when:`, so at the lift the deck's `when:` does not hold. Matched on the driver's own words
    # (T8 review M4), so a walk that broke early on some other refusal cannot pass.
    *[UnearnedDoor(ending, Door.card(*nw.DOORS[ending]), nw.unearned(ending, clause),
                   r"own `when:` does not hold" if ending == "walk_away" else r"card door: '\w+' refused",
                   clause,
                   nw.UNEARNED_SEEDS.get((ending, clause), nw.SEEDS[ending]), "neon-city", "the_grid")
      for (ending, clause) in nw.UNEARNED],
    # THE LONG CON (v0.29.0 §12.1): every clause of every earned ending but those UNFAILABLE names, each at its
    # ending's first door (tests/long_con_walks.py FIRST_DOOR; `door_of` names the one row that stands at AR1)
    # with that clause's writer avoided or undone. Every door deck reads its ending's eligibility in its own
    # `when:` (the menus' and the interview's), so the driver refuses on the deck's `when:`; the walk itself
    # asserts every other part of that `when:` holds where it ends (`door_holds`, T8 fix round 1).
    *[UnearnedDoor(ending, Door.card(*lw.DOORS[lw.door_of(ending, clause)]), lw.unearned(ending, clause),
                   r"own `when:` does not hold", clause,
                   lw.UNEARNED_SEEDS.get((ending, clause), lw.SEEDS[lw.FIRST_DOOR[ending]]),
                   "the-long-con", "the_office")
      for (ending, clause) in lw.UNEARNED],
]


def _gate_clause_ids(body: dict) -> list[tuple[str, bool]]:
    """``(clause id, is_completable)`` for every clause `endings.eligible`
    reports on: the named top-level clauses of `requires` and `completable`."""
    from engine.game import endings

    out = [(str(c.get("id")), False)
           for c in endings._clause_list(body.get("requires")) if isinstance(c, dict)]
    out += [(str(c.get("id")), True)
            for c in endings._clause_list(body.get("completable")) if isinstance(c, dict)]
    return out


def _clauses(row: UnearnedDoor) -> tuple[str, ...]:
    return (row.clause,) if isinstance(row.clause, str) else tuple(row.clause)


#: Clauses that cannot fail while their ending's `requires` holds (each row comment says why).
#: The Garden's first group cannot fail while the rest of its gate holds; its second
#: (garden_doors.UNWALKABLE, each with its reason) no card-only walk can leave alone unmet,
#: measured over seeds 1-20 in v0.27.0 T9 -- debt for T10's levers, not an exemption.
UNFAILABLE = {
    "hue-and-cry": {("cleared", "no_wrong_name_standing")},
    "clockwork-dark": set(),
    "wicked-garden": {
        # Her word is one of the three ways out (`e1_a_way_out` is `any:` of it).
        ("E1a", "e1_a_way_out"),
        # Ten tolls are charged before any door is dealt (the finale's F5 is the tenth):
        # every run that stands at a door owes the hundred days.
        ("E1d", "e1d_the_debt"),
        # `thrall_mark_accepted` is written only by E3's Speak beats, which play after a lock.
        ("E2a", "e2_not_thrall"), ("E2b", "e2_not_thrall"), ("E2c", "e2_not_thrall"),
        # `abandon_seat` needs equality 3 at F2b and the peer attempt that makes the cost
        # visible gives 2; equality never falls.
        ("E2b", "e2_seed"), ("E2c", "e2_seed"),
        # Autonomy 25 or less is autonomy 40 or less.
        ("E3c", "e3_autonomy"),
        # F2b's mercy and removal both need `ambition_declared`.
        ("E5a", "e5_ambition"), ("E5b", "e5_ambition"),
        *gd.UNWALKABLE,
    },
    "neon-city": {
        # `crew_burned` is written only by `ditas_cut`'s break, and v0.28.0 gives the crew's threads no due
        # day and no cutter (spec §5.5), so no walk can write it; the corporate pens' `crew_kept` holds.
        ("quiet_floor", "crew_kept"), ("beta_city", "crew_kept"), ("standing_order", "crew_kept"),
        # The same for `crew_squared`'s first half, and its second (`visited: core_hall`) cannot hold at
        # `L1`: the descent is one-way, so a runner who has stood in the hall never stands at the lift again.
        ("walk_away", "crew_squared"),
        # `O6` deals only inside the Bunker. `gate_intel` (which finds it) also starts `heat_forty`; its first
        # stage (heat 40 or under) completes on the quest pass at the Grid Point before the road there opens
        # (the road refuses above 40, and every heat change is followed by a pass), and its second completes
        # on arrival whatever the heat, writing `bunker_entered`: the pen never meets `long_quiet` without it.
        ("long_quiet", "bunker"),
        # The hall is reached only by the descent, which wants `crew_committed` (`X2`, at the lift once
        # `keys_and_hands` has started on `lift_reached`), and `lift_reached` is the crossing quest's stage
        # after the one that writes `shadow_crossed`: no runner stands at the pen uncrossed.
        ("blackout", "crossed"),
        *nw.UNWALKABLE,
    },
    # THE LONG CON: every clause has a walk (tests/long_con_walks.py UNEARNED) but those no card-only walk
    # leaves alone unmet at seeds 1-20 (long_con_walks.UNWALKABLE, each with its reason).
    "the-long-con": {*lw.UNWALKABLE},
}


@pytest.mark.parametrize("row", UNEARNED_DOORS,
                         ids=[f"{r.slug}:{r.ending_id}:{r.door.label()}:{r.setup.__name__.strip('_')}"
                              for r in UNEARNED_DOORS])
def test_an_unearned_ending_cannot_lock_at_its_door(row: UnearnedDoor) -> None:
    from endings_driver import drive_ending

    _activate(row.slug)
    try:
        from engine.game import endings
        from engine.game.procgen import new_game_state

        state = new_game_state(seed=row.seed, location_id=row.entry)
        with pytest.raises(AssertionError, match=row.match):
            drive_ending(None, row.ending_id, row.door, row.setup, state=state)
        assert endings.locked(state) == endings.NONE_ID
        report = endings.eligible(state)
        assert row.ending_id not in report.eligible
        # The row leaves out exactly the clause it names, and nothing else.
        body = endings.declared()[row.ending_id]
        kinds = dict(_gate_clause_ids(body))
        expected = []
        for clause in _clauses(row):
            reason = str(body["lock_reasons"][clause])
            expected.append(f"cannot complete: {reason}" if kinds[clause] else reason)
        assert report.locked[row.ending_id] == expected, (row.clause, report.locked[row.ending_id])
    finally:
        registry.deactivate()


@pytest.mark.parametrize("slug", sorted(COMPLETE_DOORS))
def test_every_gate_clause_has_an_unearned_row(slug: str) -> None:
    """v0.17 T7: where an ending has several gate clauses, EACH has a row
    above -- not just one -- but the ones `UNFAILABLE` names (HUE & CRY's
    Cleared `no_wrong_name_standing`, which cannot fail while its `requires`
    holds: see the row comment). v0.25.0: every story in COMPLETE_DOORS."""
    _activate(slug)
    try:
        from engine.game import endings

        wanted = {(ending_id, clause)
                  for ending_id, body in endings.declared().items()
                  if ending_id != endings.fail_forward_id()
                  for clause, _ in _gate_clause_ids(body)}
    finally:
        registry.deactivate()
    covered = {(r.ending_id, c) for r in UNEARNED_DOORS if r.slug == slug for c in _clauses(r)}
    assert wanted - covered == UNFAILABLE[slug], sorted(wanted - covered)
    assert covered <= wanted, sorted(covered - wanted)


# -- The Rope, all in one place (v0.17 T7) --------------------------------
#
# Its two doors are ENDING_DOORS rows above (hp 0 held at the fair: death.yaml
# `terminal`; the hanging: the_gallows G1). These are the deaths that are NOT
# the Rope, through the same calendar walk the doors use: the fair raised by
# `advance_time`, the arrest by the quay's charge. (tests/test_hue_and_cry.py's
# "v0.17 Task 2" section has the respawn's own details: the purse, the wound,
# the stay and the fine kept.)


def _free_at_the_fair(state) -> None:
    _on_the_green_at_the_fair(state)


def _free_on_the_first_day(state) -> None:
    state.location_id = "tallow_docks"


@pytest.mark.parametrize("setup,held,wakes_at", [
    (_free_on_the_first_day, False, "the_snuffs"),
    (_free_at_the_fair, False, "the_snuffs"),
    (_held_when_the_fair_comes, True, "lantern_house"),
], ids=["free-an-ordinary-day", "free-at-the-fair", "held-the-day-before"])
def test_a_death_that_is_not_the_rope_respawns(setup, held, wakes_at) -> None:
    """Ordinary hp 0 is a setback, not an ending: the thief wakes (still
    held, if held -- dying is no way out of the cells), nothing is locked,
    and no epilogue shows. Only held AND at the fair is the Rope."""
    _activate("hue-and-cry")
    try:
        from engine.game import encounter, endings, epilogue
        from engine.game.effects import apply_effect
        from engine.game.procgen import new_game_state
        from engine.world import law

        state = new_game_state(seed=11, location_id="tallow_docks")
        setup(state)
        assert law.in_custody(state) is held
        apply_effect(state, {"type": "hp", "delta": -int(state.stats.hp)})
        death = encounter.check_death(state)
        assert death and death["died"] and not death["terminal"], death
        assert bool(death.get("kept_in_custody")) is held
        assert law.in_custody(state) is held
        assert state.location_id == wakes_at
        assert state.stats.hp > 0 and not state.ended
        assert endings.locked(state) == endings.NONE_ID
        assert epilogue.for_state(state) is None
    finally:
        registry.deactivate()


def test_the_ropes_two_doors_are_registered() -> None:
    """The death at the fair and the hanging, both driven above."""
    doors = {c.door.label() for c in ENDING_DOORS if c.ending_id == "the_rope"}
    assert doors == {"death", "card:the_gallows/G1_the_last_morning/head_up"}, doors


@pytest.mark.parametrize("slug", sorted(COMPLETE_DOORS))
def test_a_complete_story_registers_a_door_for_every_ending(slug: str) -> None:
    _activate(slug)
    try:
        from engine.game import endings as endings_module

        declared = set(endings_module.declared())
    finally:
        registry.deactivate()
    registered = {c.ending_id for c in ENDING_DOORS if c.slug == slug}
    assert declared - registered == set(), (
        f"{slug}: endings with no registered door: {sorted(declared - registered)}"
    )
    assert registered - declared == set(), (
        f"{slug}: doors registered for endings it does not declare: "
        f"{sorted(registered - declared)}"
    )


# -- the graph shape, through a real turn --------------------------------


@pytest.mark.parametrize("slug", ["clockwork-dark", "neon-city", "hue-and-cry"])
def test_a_graph_story_reports_its_ending_on_the_turn_it_happens(slug: str) -> None:
    """
    Through ``run_turn``, not through the effect dispatcher.

    This is the difference the whole file exists for: the effects applied
    correctly the entire time, and no player could reach them. It also pins the
    payload ordering -- quest evaluation runs BEFORE the client dict is built,
    so a quest-fired ending is reported on its own turn rather than the next.
    """
    _activate(slug)
    try:
        from engine.scenes.default_state import SessionStore, run_turn
        import engine.scenes.default_state as ds

        llm = lambda _m: json.dumps(  # noqa: E731
            {
                "narration": "The hour closes over the whole of it, and holds.",
                "choices": [{"id": "a", "text": "Wait"}],
            }
        )
        session = SessionStore().create(seed=7, llm_fn=llm)

        def _ending_quest(sess):
            _finish_chain(sess.engine.state)
            return [{"kind": "completed", "quest_id": "finale", "text": "Done."}]

        original = ds._evaluate_quests
        ds._evaluate_quests = _ending_quest
        try:
            turn = run_turn(session, "The player chooses: Wait")
        finally:
            ds._evaluate_quests = original

        assert "ending" in turn, (
            f"{slug}: the story ended on this turn and the payload did not say so"
        )
        assert turn["ending"].get("title")
    finally:
        registry.deactivate()


# -- the deck shape, through the director --------------------------------


def test_the_wicked_garden_reaches_its_finale_deck_by_playing() -> None:
    """
    The Garden's only ``ending_lock`` is on a card in ``day_09_finale``.

    Nothing dealt that deck, so the largest body of authored prose in the repo
    ended in a deck the player could never see. This walks the scheduling rule
    that now deals it.
    """
    _activate("wicked-garden")
    try:
        from engine.content import deck, director
        from engine.game.state import GameState

        state = GameState(location_id="mortal_threshold")
        # Day 9's deck is gated on the day it belongs to.
        state.meters["garden_days"] = 9.0
        while state.world_day < 9:
            from engine.game.clock import advance_time

            advance_time(state, 24)

        # Every earlier deck has been played by the time the finale is due.
        for day in range(9):
            for deck_id in deck.deck_ids():
                if deck_id.startswith(f"day_{day:02d}"):
                    state.flags[f"{director.PLAYED_FLAG_PREFIX}{deck_id}"] = True

        deck_id, _forced, source = director.due(state)
        assert deck_id == "day_09_finale", (
            f"the finale deck is not what comes due on day 9; got {deck_id!r}"
        )
        assert source == "scheduled"
    finally:
        registry.deactivate()


def test_the_doors_carry_the_locks_and_the_finale_carries_none() -> None:
    """
    The other half: the Garden's endings are locked at its doors (v0.27.0 T6).

    The finale hand ends at the threshold and locks nothing; each door deck
    locks its endings by name. Asserted against the loaded decks rather than
    the YAML, so a door whose effect was renamed or dropped fails here rather
    than at the end of somebody's run.
    """
    _activate("wicked-garden")
    try:
        from engine.content import deck

        def locks(deck_id: str) -> list[str]:
            loaded = deck.load_deck(deck_id)
            assert loaded is not None, deck_id
            return [
                str(effect.get("ending") or "")
                for card in loaded.cards
                for beat in card.beats
                for effect in (
                    (beat.get("gate") or {}).get("on_pass", {}).get("effects", [])
                    or beat.get("effects")
                    or []
                )
                if isinstance(effect, dict) and effect.get("type") == "ending_lock"
            ]

        assert locks("day_09_finale") == [], "the finale hand locks an ending again"
        doors = {d: locks(d) for d in ("the_gate_at_dawn", "the_throne", "the_soft_hours",
                                       "the_garden_keeps_you")}
        assert all(doors.values()), doors
        assert all(all(doors[d]) for d in doors), f"an id-less lock at a door: {doors}"
    finally:
        registry.deactivate()


# -- the hybrid shape ----------------------------------------------------


def test_the_long_cons_clock_can_fill_from_the_graph() -> None:
    """
    ``the_frame`` fills to 4 from play, and the interview is forced on that turn.

    What this held before (v0.29.0 spec §1.5): ``>= 3``. The three advance rules
    (``heat >= 55``, ``standing <= 20``, the cold-room flag) each fire once, so
    the clock's ceiling was 3 of its 4 and ``frame_full`` never fired: the deck
    the hybrid exists to deal was dealt by no play, and the assertion sat
    exactly on the ceiling. Since v0.29.0 T6 the frame has two more rules (the
    burning heat, the report to her) and direct writers on beats (a failed
    ``H2`` or ``D2``, the car, Sarn's marker broken), and ``frame_full`` no
    longer resets it. From a new game, through the writers' own effects and
    ``advance_time``: a failed ``H2`` (+1), the report (+1 at the next hour),
    the case's heat (46, then the cold room's +16) and the cold room (+1 each).
    """
    _activate("the-long-con")
    try:
        from engine.content import director
        from engine.game import clocks, procgen
        from engine.game.clock import advance_time
        from engine.game.effects import apply_effect

        state = procgen.new_game_state(player_name="Ash", seed=7)
        state.location_id = "precinct_steps"
        for delta in (6, 4, 6):                                   # L1 failed, L1, C1
            apply_effect(state, {"type": "value", "name": "heat", "delta": delta})
        apply_effect(state, {"type": "value", "name": "heat", "delta": 12})          # H2 failed
        apply_effect(state, {"type": "value", "name": "the_frame", "delta": 1})      # its frame +1
        apply_effect(state, {"type": "value", "name": "heat", "delta": 8})           # H2 passed
        apply_effect(state, {"type": "flag", "flag": "reported_to_her"})             # D3
        advance_time(state, 2.0)
        assert clocks.value_of(state, "the_frame") == 2
        assert state.flags.get("being_looked_at") and not state.flags.get("clock_beat_frame_full")
        assert "the_interview" not in clocks.forced_scenes(state)
        apply_effect(state, {"type": "value", "name": "heat", "delta": 16})          # D1
        apply_effect(state, {"type": "flag", "flag": "nf_opened_the_cold_room"})
        assert clocks.value_of(state, "the_frame") == 2
        advance_time(state, 2.0)

        assert clocks.value_of(state, "the_frame") == 4, (
            "the frame cannot fill from graph play; it is still waiting on the "
            "deck it is supposed to force"
        )
        assert "the_interview" in clocks.forced_scenes(state)
        assert director.due(state) == ("the_interview", "", "forced")
    finally:
        registry.deactivate()


def test_the_long_cons_case_closing_opens_the_doors_and_ends_nothing() -> None:
    """
    The case's ``on_complete`` writes ``the_case_closed`` and its ledger fact,
    and locks nothing.

    What this held before: the quest had no ``on_complete`` at all (four
    stages, then nothing), and then an id-less ``ending_lock`` and the module,
    so the highest-scoring eligible class ended the story the moment the case
    closed. Since v0.29.0 T7 every ending is locked by name at its own door
    (spec §4.1, §4.3): the precinct's corridor, the Ledger's fourth page,
    Sarn's table, Delphine's garden door, the statement and the second car,
    the drawer that locks and the inquest. Closing the case opens the first
    four and the drawer; it ends nothing.
    """
    _activate("the-long-con")
    try:
        import yaml

        raw = yaml.safe_load(
            open(
                "games/the-long-con/data/quests/the_case/"
                "the_dead_man_photographed.yaml",
                encoding="utf-8",
            )
        )
        effects = [e for e in ((raw.get("on_complete") or {}).get("effects") or []) if isinstance(e, dict)]
        kinds = [str(e.get("type")) for e in effects]
        assert {"type": "flag", "flag": "the_case_closed"} in effects
        assert "ledger_fact" in kinds
        assert "ending_lock" not in kinds and "ending_module" not in kinds, (
            "closing the case still ends the story; the doors should"
        )
    finally:
        registry.deactivate()
