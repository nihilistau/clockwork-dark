"""
Headless Balance Harness
========================

Play the game N turns with a scripted policy and no LLM in the loop, then
report the numbers that decide whether it is tuned.

WHY THIS EXISTS: every balance constant in this project was chosen before the
world clock worked. ``advance_time`` was ``state.world_day += int(days_elapsed)``
and the only production caller passed 0.25, so the calendar never moved and
``world.evil_base_rate_per_day`` was multiplied by an elapsed time of zero
forever. No number downstream of the clock -- the evil rate, hunger per hour,
stamina costs, encounter frequency, quest deadlines -- has ever been observed
against a clock that runs. This script is how they get observed.

It deliberately does NOT go through ``run_turn``. A narration pass would put a
language model between the policy and the engine, which is exactly the source
of variance a balance run needs to remove. Policies call the same engine
entry points the ``@skill`` tools call, so what is measured here is what the
game does.

Instrumentation note: ``checks.resolve`` and ``encounter.check_death`` are
wrapped for the duration of a run. Both are reached through several layers
(travel, rest, encounters, quest hooks) and passing a recorder down through all
of them would mean changing engine signatures to serve a script. The wrap is
restored in a finally block and never leaves this module.

WHAT P12 ADDED, and why the harness had to grow to see it: foraging, labour
and a working sell side are three systems whose whole point is that the player
can stay alive and get paid, and this script could measure NEITHER. There was
no gold-earned counter because nothing earned gold; no forage counter because
nothing foraged; and every death was reported as one number when the only
death anybody was dying of was starvation. The `livelihood` block and the
`pauper` policy exist so those claims can be checked rather than asserted.

WHAT THE R-06 CLOSE ADDED: the `hero` policy -- engaged, not merely exposed.
It pursues quests and set-pieces, earns the doom_resistance that slows the
doom clock, and exists so "the clock answers to conduct" is a measurement
(baker >= 2x hero evil per in-game day) rather than a claim. `reckless` stays
untouched as the exposed-but-unengaged control. The evil block now reports the
doom_resistance a run actually held, plus set-pieces played and won.

WHAT ``--game`` DOES, AND WHAT THE POLICIES CANNOT. The five policies are
FLAGSHIP-OWNED by design: they walk Edgewood's location ids, buy from
Edgewood's vendors, and drill flagship skills. ``--game`` activates the named
story first and then dispatches by shape -- a deck-shaped story (``paths.decks``
and no quests/encounters) goes to ``scripts/simulate_decks.py``, the flagship
runs the policy harness exactly as before, HUE & CRY runs its own harnesses
(below), and any OTHER graph story is refused with its reason: the policies
would walk it into location ids it does not have. dev-story is refused
that way (the engine's test bench, never overhauled; ``NO_HARNESS_YET`` is
kept, empty, for a story that waits on its overhaul). The Wicked Garden, deck-shaped by
its manifest, is not walked there: its chapters follow played flags and end
with a night, which the walker's ``deck.draw`` cannot pass, so since v0.27.0
T10 ``--game wicked-garden`` runs ``scripts/simulate_garden.py``, its doors
harness (``--policy`` one of its 24 policies or ``all``, ``--seeds`` from
``--seed``). NEON CITY, refused until v0.28.0 T9, runs ``scripts/simulate_crossing.py``
the same way (``--policy`` one of its 12 policies or ``all``), and THE LONG
CON, refused until v0.29.0 T9, runs ``scripts/simulate_case.py`` (``--policy``
one of its 9 policies or ``all``). No
``--game`` -- or ``--game clockwork-dark`` -- prints byte-for-byte what it
printed before v0.18 (tests/test_simulate_thief.py holds golden copies).

THE THIEF (v0.18): ``--game hue-and-cry``. HUE & CRY's policies already exist,
each a class in ``scripts/simulate_endings.py``, so nothing is re-implemented
here: ``_simulate_thief`` plays that harness's ``play`` over ``--runs`` seeds
from ``--seed`` (default 40 from 0, the endings harness's own) for ``--days``
days (default: to the fair's last day + 2). ``--policy thief`` (the default)
is ``simulate_endings.THIEF_POLICY``, the heister: the policy that burgles for
its own sake, a careful burglar until the fair and then the Everflame's
heart. Its comment says why, and what no endings policy does: sell its loot.
``--policy all`` runs all eleven; any one of them may be named. Each row is
simulate_endings' own table (endings, locks, fair, law: arrests and days
served, jailbreak, heist, barge, trail) plus a ``thief`` block: worst wanted
band at the end, jobs tried and carried out and their loot, clues, deaths and
respawns, purses and gold. KEPT DAYS come from ``scripts/simulate_labour.py``
instead -- the endings harness feeds its thief, so it keeps every day by
construction -- as a ``living`` block: that harness's careful pickpocket,
paying for its own bread and bed over the same seeds and days. Every harness
player is ``simulate_law.Thief``, whose session store keeps nothing
(``_KEEPS_NOTHING``): no run lands in ``data/saves``.

AGENDA COLLISIONS (v0.18 T2): a ``collisions`` block, over every policy the
run played -- where the Magpie, Captain Ardane and Silas Crook met the
player (``simulate_endings.COLLISIONS`` defines each kind): the share of runs,
the count a run, the first day, the policies it happened under.
``--policy thieves`` plays the five it is measured over
(``simulate_endings.THIEF_POLICIES``). The prose header says ``(agendas on)``;
the ``living`` block alone runs with them off.

THE LIVING (v0.18 T3): ``--policy living`` plays scripts/simulate_labour.py's
thieves who pay their own way instead (``LIVING_POLICIES``): the honest
porter for scale, the careful pickpocket, the careful pickpocket who takes a
porter's shift when hungry, and the fencing burglar -- never borrowing, and
welshing on Pell's advance or on Marrow's slate. Kept days, coin, deaths by
cause and day, hauls and the loot left unsold, the credit and collectors, and
the endings open at the end; agendas off, that harness's own default.

TWO FLAGS A ROUTE DOES NOT READ ARE REFUSED (v0.18 T2): ``--days`` outside
hue-and-cry, and any ``--policy`` given to the deck walker, which has none.
Every other flag a route does not read is still ignored in silence:
``--turns``, ``--tick-hours``, ``--max-days`` and ``--thread-rate`` under
hue-and-cry; ``--max-days`` and ``--thread-rate`` on the flagship; ``--turns``
and ``--tick-hours`` on the deck walker.

THE FLAGSHIP OVER SEEDS (v0.25.0 T10): ``--seeds N`` on the flagship plays each
policy over N seeds from ``--seed`` and prints DESIGN.md § EvilTicker's table as
the medians of the seeds' reports (``measure_policy_table``), with the danger
legs and encounters per encounter band (a leg's band is the band file whose
``triggers.edges`` names it). ``--policy doors`` hands over to
``scripts/simulate_doors.py``: one policy per ending's door, over ``--seeds``
(default 40) from ``--seed`` (default 0).

Usage:
    python scripts/simulate.py --turns 200 --seed 42 --policy cautious
    python scripts/simulate.py --policy all --json > balance.json
    python scripts/simulate.py --policy pauper --turns 200   # can you live broke?
    python scripts/simulate.py --policy hero --turns 200     # does pushing back buy time?
    python scripts/simulate.py --policy all --turns 200 --seed 42 --seeds 40   # the table over seeds
    python scripts/simulate.py --policy doors --seeds 40     # scripts/simulate_doors.py
    python scripts/simulate.py --game <deck-story> --runs 200    # the deck walker
    python scripts/simulate.py --game hue-and-cry                # the thief, 40 seeds
    python scripts/simulate.py --game hue-and-cry --policy all --seeds 10 --days 14 --json
    python scripts/simulate.py --game hue-and-cry --policy thieves --seeds 40 --days 14
    python scripts/simulate.py --game hue-and-cry --policy living --seeds 40 --days 14

Version: v0.9.0 [2026-12-08] -- v0.29.0 T9: --game the-long-con runs scripts/simulate_case.py
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import Counter, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from engine.challenges import set_pieces as set_pieces_module  # noqa: E402
from engine.config import get_config  # noqa: E402
from engine.game import checks as checks_module  # noqa: E402
from engine.game import encounter as encounter_module  # noqa: E402
from engine.game import survival  # noqa: E402
from engine.game.clock import advance_time  # noqa: E402
from engine.game.engine import GameEngine, active_engine  # noqa: E402
from engine.game.evil_ticker import PHASE_THRESHOLDS  # noqa: E402
from engine.game.locations import LOCATIONS, get_edge  # noqa: E402
from engine.game.procgen import new_game_state  # noqa: E402
from engine.game.quests import QuestEngine  # noqa: E402
from engine.game import economy as economy_module  # noqa: E402
from engine.game import foraging as foraging_module  # noqa: E402
from engine.game import inventory as inventory_module  # noqa: E402
from engine.game import trade as trade_module  # noqa: E402
from engine.game.state import GameState  # noqa: E402
from engine.memory.ledger import StoryLedger  # noqa: E402
from engine.skills.builtin.mechanics import trade as trade_skill  # noqa: E402
from engine.world.schedules import load_schedules  # noqa: E402
from engine.world.world_sim import WorldSim  # noqa: E402

#: Where each vendor stands. This used to be a hardcoded dict here, because
#: games/clockwork-dark/data/economy.yaml names NPCs without saying where they are and nothing in
#: the engine knew either. games/clockwork-dark/data/tables/trade.yaml now declares it, so the
#: harness reads the same file the game does.
def vendor_locations() -> dict[str, str]:
    """Vendor id -> location id, from the active game's trade table."""
    return {
        npc_id: str(profile.get("location") or "")
        for npc_id, profile in trade_module.vendors().items()
        if profile.get("location")
    }


#: The bought staple: what a player with money eats. Foraging is the answer for
#: a player without, and proving that is the point of the `pauper` policy.
STAPLE_FOOD = ("npc_maris", "loaf")

def _default_tick_hours() -> float:
    """
    In-game hours the background world tick adds per turn.

    READ FROM CONFIG, not restated. This was a literal 6.0 whose docstring
    claimed it mirrored the scene's ``REALTIME_TICK_HOURS`` while nothing
    enforced it -- so the instrument used to tune the clock could silently
    measure a different clock than the one that shipped. That is the shape of
    R-03: the number nobody could see was the number that mattered.

    In production the tick is proportional to REAL time elapsed, so this is the
    pacing of a player who thinks for about one ``world.tick_interval_seconds``
    per turn. Pass ``--tick-hours 0`` to measure action time alone.
    """
    from engine.config import get_config

    return float(get_config().get("world.tick_hours", 2.0))


DEFAULT_TICK_HOURS = _default_tick_hours()

#: Turn budget guard for a policy that somehow never terminates an encounter.
MAX_ENCOUNTER_ROUNDS = 8


# ---------------------------------------------------------------------------
# route helper
# ---------------------------------------------------------------------------


def route(from_id: str, to_id: str) -> list[str]:
    """
    Shortest path through the location graph.

    Args:
        from_id: Current location id.
        to_id: Destination location id.

    Returns:
        Hops after ``from_id``, ending at ``to_id``. Empty when already there
        or when no path exists.
    """
    if from_id == to_id:
        return []
    seen = {from_id}
    queue: deque[tuple[str, list[str]]] = deque([(from_id, [])])
    while queue:
        node, path = queue.popleft()
        for neighbour in (LOCATIONS.get(node, {}).get("connections") or {}):
            if neighbour in seen:
                continue
            step = path + [neighbour]
            if neighbour == to_id:
                return step
            seen.add(neighbour)
            queue.append((neighbour, step))
    return []


# ---------------------------------------------------------------------------
# samples
# ---------------------------------------------------------------------------


@dataclass
class TurnSample:
    """One turn's worth of observable state, recorded after the action ran."""

    turn: int
    day: int
    hour: int
    location_id: str
    action: str
    hp: int
    stamina: int
    stamina_cap: int
    hunger: float
    hunger_stage: str
    gold: int
    evil_progress: float
    evil_phase: str
    awareness: float
    active_arc: str
    #: Earned reprieve against the doom clock (R-06). Sampled so a run can
    #: show whether a policy actually SUSTAINS engagement or only visits it.
    doom_resistance: float = 0.0


@dataclass
class CheckSample:
    """One resolved skill check, whatever layer asked for it."""

    skill: str
    difficulty: str
    degree: str
    total: int
    dc: int


@dataclass
class RunResult:
    """Everything one simulated run produced."""

    policy: str
    seed: int
    turns: int
    tick_hours: float
    samples: list[TurnSample] = field(default_factory=list)
    checks: list[CheckSample] = field(default_factory=list)
    quest_events: list[dict[str, Any]] = field(default_factory=list)
    encounters_drawn: list[str] = field(default_factory=list)
    travel_legs: int = 0
    #: Legs on an edge with danger_dc > 0. The village doors are 0 and can
    #: never produce an encounter, so a rate over all legs understates the road
    #: by whatever fraction of the walk was indoors.
    danger_legs: int = 0
    deaths: int = 0
    gold_start: int = 0
    gold_spent: int = 0
    #: Livelihood instrumentation (P12). Before foraging, labour and a working
    #: sell side existed there was nothing here to count: every policy ended
    #: its run at zero gold having earned nothing, and the only food in the
    #: game had a price. These are the numbers that say whether that changed.
    gold_earned: int = 0
    shifts_worked: int = 0
    shifts_refused: int = 0
    forage_attempts: int = 0
    forage_productive: int = 0
    food_foraged: int = 0
    items_foraged: int = 0
    items_sold: int = 0
    starvation_deaths: int = 0
    #: Set-piece engagement (R-06). The hero policy is the only one that seeks
    #: them out, but any policy standing on an unlocked one would count here.
    set_pieces_played: int = 0
    set_pieces_won: int = 0
    #: Base worth of everything still in the pack at the last turn. A run that
    #: ends broke but carrying forty coppers of brass has an economy; one that
    #: ends broke and empty does not.
    carried_value_end: int = 0
    #: (event_id, start_day, expires_day) of every caravan, tinker and press
    #: instance seen on state, after the tick and after the action (v0.25.0 T1).
    event_instances: set[tuple[str, int, int]] = field(default_factory=set)
    #: Awareness at each day's FIRST sample, for the press's gate (v0.25.0 T1).
    day_awareness: dict[int, float] = field(default_factory=dict)
    #: Danger legs and encounters per encounter band, the leg's band read from the
    #: band files' `triggers.edges` ("other" for a leg no band names; v0.25.0 T10).
    #: Not in `summarize`'s report: `measure_policy_table` and the doors harness read them.
    band_legs: Counter = field(default_factory=Counter)
    band_encounters: Counter = field(default_factory=Counter)
    errors: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# policies
# ---------------------------------------------------------------------------

Action = tuple[str, dict[str, Any]]

#: Skills a policy may drill on when it has nothing else to do. Chosen so the
#: per-skill success table covers every stat in the taxonomy.
_IDLE_CHECKS = {
    "baker": ("craft", "standard"),
    "cautious": ("survival", "easy"),
    "hero": ("lore", "standard"),
    "reckless": ("nerve", "hard"),
    "pauper": ("survival", "standard"),
}


def _edible(state: GameState) -> str:
    """
    Id of the best edible item carried, or empty string.

    "Best" means the one that removes the most hunger. Eating the weakest food
    first is what an inventory-order scan does, and it measures a player who
    eats five mushrooms instead of a loaf -- which is not the decision anybody
    makes and understates what the food economy is worth.
    """
    rules = survival.load_rules()
    best, best_value = "", 0.0
    for item in state.inventory:
        if item.qty <= 0:
            continue
        value = survival.food_value(item.id, list(item.tags), rules)
        if value is None:
            continue
        gain = -float(value.get("hunger", -15))
        if gain > best_value:
            best, best_value = item.id, gain
    return best


def _sellable(state: GameState, npc_id: str) -> tuple[str, int]:
    """
    The most valuable thing here this vendor would buy, and what it fetches.

    Food is never offered: the point of carrying food is not starving, and a
    policy that sells its own dinner measures a bug rather than an economy.
    """
    best, best_total = "", 0
    for entry in state.inventory:
        if inventory_module.has_tag(entry.id, "food", entry.tags):
            continue
        quote = trade_module.quote(state, npc_id, entry.id, trade_module.SELL, entry.qty)
        if not quote.get("ok"):
            continue
        total = int(quote.get("total", 0))
        if total > best_total:
            best, best_total = entry.id, total
    return best, best_total


def _common_upkeep(state: GameState, policy: str) -> Optional[Action]:
    """
    The decisions every policy makes the same way.

    Encounters first (an open scene blocks everything), then food, then rest.
    The rest threshold is the difference between the policies: see callers.
    """
    if encounter_module.active(state):
        approaches = {a["id"] for a in encounter_module.available_approaches(state)}
        for preferred in _APPROACH_PREFERENCE[policy]:
            if preferred in approaches:
                return ("approach", {"approach": preferred})
        return ("approach", {"approach": "flee"})

    if survival.hunger_stage(state) in ("hungry", "starving"):
        item_id = _edible(state)
        if item_id:
            return ("eat", {"item_id": item_id})

    # Sell before you buy. Standing at a counter with a pack full of foraged
    # brass and no money was the exact state the old sell path could not get
    # anybody out of, so a policy that never tries would not notice it was
    # fixed.
    for npc_id, where in vendor_locations().items():
        if where != state.location_id:
            continue
        item_id, total = _sellable(state, npc_id)
        if item_id and total >= 2:
            # The whole stack, not one at a time: a player empties their pack
            # at a counter in one conversation, and selling singly was measured
            # burning fifty turns of two hundred on the same transaction.
            return (
                "sell",
                {
                    "npc_id": npc_id,
                    "item_id": item_id,
                    "qty": inventory_module.quantity(state, item_id),
                },
            )

    # Restock while standing in the only shop that sells food. Buying is
    # unconditional on hunger because the bakery is not on the way to anywhere
    # -- a policy that only shops when already starving never gets there.
    vendor, food_id = STAPLE_FOOD
    price = trade_module.quote(state, vendor, food_id, trade_module.BUY, 1).get(
        "unit_price", 0
    )
    if (
        state.location_id == vendor_locations().get(vendor)
        and price
        and state.stats.gold >= price
        and not _edible(state)
    ):
        # Stock up rather than buying one loaf per turn. At the shipped 6h
        # background tick a turn costs 12 hunger before the action does
        # anything, so buying singly was measured burning more hunger walking
        # back to the counter than the loaf removed.
        return (
            "buy",
            {"npc_id": vendor, "item_id": food_id, "qty": min(4, state.stats.gold // price)},
        )

    # Hungry and broke. These two branches are what did not exist: with no
    # gold, no forage and no wage, the only remaining action was to keep
    # walking until the hunger clock killed you. Every policy gets them,
    # because "I am starving and there is work" is not a playstyle.
    if survival.hunger_stage(state) in ("hungry", "starving") and not _edible(state):
        if foraging_module.forageable(state.location_id) and state.stats.stamina >= 15:
            return ("forage", {})
        # Stamina floor of 45, not 25: a shift is five to eight hours and
        # taking one at 25 stamina was measured putting `cautious` straight
        # into a rest, so the shift cost the hours AND the night. Working
        # yourself into a bed is a net hunger loss.
        if state.stats.gold < 3 and state.stats.stamina >= 45:
            paying = [
                row
                for row in economy_module.available(state)
                if row.get("in_kind")
            ]
            if paying:
                # Only work that FEEDS you. A wage cannot be eaten, and at this
                # pacing the walk back to a counter costs more hunger than the
                # coin buys.
                best = min(paying, key=lambda r: float(r.get("hours", 24)))
                return ("work", {"job_id": best["id"]})

    # STARVING somewhere with nothing to eat, nothing to pick and nobody
    # hiring: walk toward food instead of dying in place. No real player
    # stands in the square repeating themselves until they fall over, and
    # a policy that does measures the stall, not the game. The R-06 arc
    # retune packed quest starts closer together and turned exactly that
    # stall into extra `cautious` starvation deaths (8 -> 12 at seed 42)
    # in a world the doom mechanics had left DORMANT.
    if survival.hunger_stage(state) == "starving" and not _edible(state):
        vendor, food_id = STAPLE_FOOD
        price = trade_module.quote(state, vendor, food_id, trade_module.BUY, 1).get(
            "unit_price", 0
        )
        target = ""
        if price and state.stats.gold >= price:
            target = vendor_locations().get(vendor, "")
        elif state.stats.stamina >= 45:
            # The kitchens that pay in meals, nearest first -- the same list
            # the baker walks.
            target = _nearest_hiring(
                state, ("edgewood_bakery", "well_row", "the_forge", "fallow_farm")
            )
        if target and target != state.location_id:
            hops = route(state.location_id, target)
            if hops:
                return ("travel", {"to": hops[0]})
    return None


_APPROACH_PREFERENCE: dict[str, tuple[str, ...]] = {
    # A careful player talks, pays, and leaves. A reckless one swings first.
    "cautious": ("talk", "pay", "sneak", "flee", "fight"),
    "reckless": ("fight", "talk", "sneak", "pay", "flee"),
    "baker": ("talk", "pay", "flee", "sneak", "fight"),
    "pauper": ("talk", "flee", "sneak", "pay", "fight"),
    # The hero stands their ground but is not stupid about it.
    "hero": ("talk", "sneak", "pay", "fight", "flee"),
}


def _pending_flag(state: GameState) -> str:
    """
    One narrative flag the engine would currently accept, or empty string.

    In a real turn the Storyteller raises these when the fiction earns them.
    A policy raising the first legal one models a player who actually does the
    thing the objective asks for -- which is what a balance run wants, since
    the alternative measures a game where nobody ever finishes anything.
    """
    allowed = sorted(QuestEngine.allowed_narrative_flags(state))
    for flag_id in allowed:
        if not state.flags.get(flag_id):
            return flag_id
    return ""


def policy_baker(state: GameState) -> Action:
    """
    The thesis case: never leaves Edgewood, never asks a question.

    Exists to answer one question -- how far does the evil get while the player
    is doing something the game says is a complete way to play?
    """
    upkeep = _common_upkeep(state, "baker")
    if upkeep:
        return upkeep

    if state.stats.stamina < 40:
        return ("rest", {"kind": "sleep_bed"})

    # Work if there is work. This is the whole of the Quiet Life arc's economy
    # and until games/clockwork-dark/data/tables/labour.yaml existed there was no such action: the
    # baker policy's entire day was a craft check against nothing, for nothing.
    shift = _best_shift(state)
    if shift:
        return ("work", {"job_id": shift})

    # Nothing on offer here. A village has more than one counter, and which of
    # them is hiring moves with the evil phase, so walking to the next one is
    # a real decision rather than a fallback.
    target = _nearest_hiring(state, ("edgewood_bakery", "well_row", "the_forge", "fallow_farm"))
    if target and target != state.location_id:
        hops = route(state.location_id, target)
        if hops:
            return ("travel", {"to": hops[0]})

    if state.location_id != "edgewood_bakery":
        hops = route(state.location_id, "edgewood_bakery")
        if hops:
            return ("travel", {"to": hops[0]})

    flag_id = _pending_flag(state)
    if flag_id:
        return ("flag", {"flag_id": flag_id})

    skill, difficulty = _IDLE_CHECKS["baker"]
    return ("check", {"skill": skill, "difficulty": difficulty, "hours": 3.0})


def _best_shift(state: GameState) -> str:
    """Highest-paying job on offer where the player stands, or empty string."""
    offers = economy_module.available(state)
    if not offers:
        return ""
    return max(offers, key=lambda row: int(row.get("expected_wage", 0)))["id"]


def _nearest_hiring(state: GameState, candidates: tuple[str, ...]) -> str:
    """First place in the list that currently has work on offer."""
    for location_id in candidates:
        if economy_module.available(state, location_id):
            return location_id
    return ""


def policy_pauper(state: GameState) -> Action:
    """
    Starts broke, stays broke on purpose, and never buys food.

    THIS IS THE POLICY THAT ANSWERS THE QUESTION. Before P12 the only food in
    the game had a price, so "can a player survive without gold" had one
    answer: no, and the measured cost was 62-79 starvation deaths per 200
    turns on every other policy. This one spends nothing, works nothing, and
    lives entirely off what it can find -- so its death count IS the answer.

    It rotates between forage grounds rather than standing in one, because a
    depleted node is meant to make you walk, and a policy that never walks
    measures the depletion curve instead of the food economy.
    """
    upkeep = _common_upkeep(state, "pauper")
    if upkeep:
        return upkeep

    # 40, not 30. The `exhausted` situational in games/clockwork-dark/data/rules/skills.yaml bites
    # at 20 and a forage costs 6, so a policy that rests at 30 spends most of
    # its life inside a -3 on the only check that feeds it.
    if state.stats.stamina < 40:
        return (
            "rest",
            {"kind": "sleep_bed" if state.location_id == "edgewood_square" else "sleep_rough"},
        )

    # Eat before hunger becomes a stamina cap, not after it becomes damage.
    if survival.hunger_stage(state) != "fed":
        item_id = _edible(state)
        if item_id:
            return ("eat", {"item_id": item_id})

    grounds = [
        loc
        for loc in ("forest_clearing", "herb_glen", "deeper_forest")
        if foraging_module.forageable(loc)
    ]
    if not grounds:
        skill, difficulty = _IDLE_CHECKS["pauper"]
        return ("check", {"skill": skill, "difficulty": difficulty, "hours": 2.0})

    here = foraging_module.preview(state)
    # Move on only once the ground under you is genuinely picked over. Rotating
    # sooner was measured spending 54 turns of 200 walking between three woods
    # that are all one hop apart -- travel is the most expensive way to not eat.
    worn = int(here.get("node_uses", 0)) >= 3
    if here.get("available") and not worn:
        return ("forage", {})

    target = grounds[(state.turn_number // 7) % len(grounds)]
    if target != state.location_id:
        hops = route(state.location_id, target)
        if hops:
            return ("travel", {"to": hops[0]})
    return ("forage", {})


def policy_cautious(state: GameState) -> Action:
    """
    Travels, but pays the upkeep first. Rests before it has to, eats early,
    walks the Millhaven road only in daylight.
    """
    upkeep = _common_upkeep(state, "cautious")
    if upkeep:
        return upkeep

    if state.stats.stamina < 60:
        return ("rest", {"kind": "sleep_bed"})

    flag_id = _pending_flag(state)
    if flag_id:
        return ("flag", {"flag_id": flag_id})

    # A loop around the village, extending to Millhaven only by day. The night
    # multiplier on encounter chance is the whole reason this policy differs
    # from `reckless` on the same road.
    circuit = ["edgewood_square", "edgewood_bakery", "edgewood_square", "tinker_caravan"]
    if state.time_of_day == "day" and state.stats.stamina >= 80:
        circuit.append("millhaven_gate")
    target = circuit[state.turn_number % len(circuit)]
    hops = route(state.location_id, target)
    if hops:
        return ("travel", {"to": hops[0]})

    skill, difficulty = _IDLE_CHECKS["cautious"]
    return ("check", {"skill": skill, "difficulty": difficulty, "hours": 2.0})


def policy_reckless(state: GameState) -> Action:
    """
    Walks the dangerous road until it cannot, fights everything, rests only
    when the engine refuses to move it.
    """
    upkeep = _common_upkeep(state, "reckless")
    if upkeep:
        return upkeep

    # 20 is the exact cost of the Millhaven leg (4h * 5). Resting only at the
    # floor is what makes this policy the stamina soft-lock canary.
    if state.stats.stamina < 20:
        return ("rest", {"kind": "sleep_bed"})

    flag_id = _pending_flag(state)
    if flag_id:
        return ("flag", {"flag_id": flag_id})

    target = "millhaven_gate" if state.location_id != "millhaven_gate" else "edgewood_square"
    hops = route(state.location_id, target)
    if hops:
        return ("travel", {"to": hops[0]})

    skill, difficulty = _IDLE_CHECKS["reckless"]
    return ("check", {"skill": skill, "difficulty": difficulty, "hours": 1.0})


def _condition_places(condition: Any) -> list[tuple[str, str]]:
    """
    Every place a condition tree names, as ``(predicate, location_id)`` pairs.

    Walks the same YAML shapes ``quests.evaluate_condition`` accepts, but only
    reads -- it exists so a policy can answer "where is this stage waiting for
    me to stand" without re-implementing the predicate grammar.
    """
    out: list[tuple[str, str]] = []
    if isinstance(condition, dict):
        for key, value in condition.items():
            if key in ("at_location", "visited"):
                values = value if isinstance(value, list) else [value]
                out.extend((str(key), str(v)) for v in values)
            else:
                out.extend(_condition_places(value))
    elif isinstance(condition, list):
        for entry in condition:
            out.extend(_condition_places(entry))
    return out


def _quest_destination(state: GameState) -> str:
    """
    The place an active quest stage is waiting for the player to stand.

    Quest evaluation runs at every turn end, so a stage gated on
    ``at_location`` plus flags completes on the very turn the player arrives --
    the policy raises flags wherever it happens to be (they persist) and then
    walks. Among the waiting places, the LOWEST evil_multiplier wins: the hero
    holds the nearest line first and walks into the current only when nothing
    closer needs doing, which is also what keeps an engaged run from reading
    as mere exposure.
    """
    visited = set((state.quests.get("_meta") or {}).get("visited") or [])
    candidates: list[str] = []
    for definition, record in QuestEngine.active_quests(state):
        stage = QuestEngine.current_stage(definition, record)
        if stage is None:
            continue
        for kind, loc in _condition_places(stage.get("complete_when")):
            if loc not in LOCATIONS or loc == state.location_id:
                continue
            if kind == "visited" and loc in visited:
                continue
            if loc not in candidates:
                candidates.append(loc)
    if not candidates:
        return ""
    return min(
        candidates,
        key=lambda lid: (float(LOCATIONS[lid].get("evil_multiplier", 1.0)), lid),
    )


def _set_piece_destination(state: GameState) -> str:
    """
    Location of the first set-piece whose flag gates are open, or empty string.

    ``set_pieces.available`` answers only for where the player STANDS; seeking
    one out needs the same gates checked minus the location, which is what the
    ``location_id`` override below does.
    """
    for piece_id, piece in sorted(set_pieces_module.load_set_pieces().items()):
        where = str(piece.get("location_id", "")).strip()
        if not where or where not in LOCATIONS:
            continue
        unplaced = {**piece, "location_id": ""}
        if set_pieces_module.is_available(state, unplaced):
            return where
    return ""


def policy_hero(state: GameState) -> Action:
    """
    Engaged, not merely exposed: pursues quests and set-pieces on purpose.

    THE R-06 CONTROL PAIR IS hero/reckless. Both leave the village; only this
    one finishes what it starts, so only this one earns the doom_resistance
    that slows the clock. ``reckless`` stays untouched as the exposed-but-
    unengaged control. The policy is deterministic: everything it reads is
    state, and everything it rolls goes through the world RNG streams.
    """
    upkeep = _common_upkeep(state, "hero")
    if upkeep:
        return upkeep

    if state.stats.stamina < 45:
        village = LOCATIONS.get(state.location_id, {}).get("ring", 0) >= 1
        return ("rest", {"kind": "sleep_bed" if village else "sleep_rough"})

    # A set-piece here and now is the most engaged thing on offer.
    pieces = set_pieces_module.available(state)
    if pieces:
        return ("set_piece", {"id": str(pieces[0].get("id", ""))})

    # Say what the fiction has earned: raising a stage's narrative flag is the
    # sim's stand-in for actually doing the thing the objective asks.
    flag_id = _pending_flag(state)
    if flag_id:
        return ("flag", {"flag_id": flag_id})

    # Nothing is asking for anywhere YET. Awareness is the hinge every arc gate
    # turns on, and the caravan doorway is where listening happens (it carries
    # an awareness_delta) -- so listen FIRST. This sits above the wage branch
    # on purpose: an earlier draft worked for bread before it listened and
    # spent ten days in the bakery at awareness 7, which is the baker's run
    # with extra steps. 20 clears the Whisper gate (min_awareness 15) with a
    # margin; the rest arrives with the quests themselves.
    if state.awareness < 20:
        goal = (
            "edgewood_square"
            if state.location_id == "tinker_caravan"
            else "tinker_caravan"
        )
        hops = route(state.location_id, goal)
        if hops:
            return ("travel", {"to": hops[0]})

    # Food comes from the margins, not the counter. An earlier draft worked
    # bakery shifts whenever the purse ran low and spent half its run behind
    # the oven -- a hero policy that lives the baker's life measures nothing.
    # Forage like the pauper does, in the two quietest grounds on the map,
    # before hunger becomes a stamina cap.
    if survival.hunger_stage(state) != "fed" and not _edible(state):
        grounds = [
            loc
            for loc in ("herb_glen", "forest_clearing")
            if foraging_module.forageable(loc)
        ]
        if grounds:
            if state.location_id in grounds:
                return ("forage", {})
            hops = route(state.location_id, grounds[0])
            if hops:
                return ("travel", {"to": hops[0]})

    target = _quest_destination(state) or _set_piece_destination(state)
    if target and target != state.location_id:
        hops = route(state.location_id, target)
        if hops:
            return ("travel", {"to": hops[0]})

    # Nothing is asking for anywhere. Awareness is the hinge every arc gate
    # turns on, and the caravan doorway is where listening happens (it carries
    # an awareness_delta) -- so walk the caravan<->shrine pair until the story
    # bites: one warded doorstep to listen at, one to think on.
    # Story satisfied for now: keep vigil at the shrine rather than loitering
    # in the square. The hero's idle hours are spent on the most warded ground
    # in the valley, studying the mural -- which is what an engaged player
    # does with a quiet afternoon, and it is the half of engagement that mere
    # exposure (see `reckless`) never buys.
    if state.location_id != "edgewood_shrine":
        hops = route(state.location_id, "edgewood_shrine")
        if hops:
            return ("travel", {"to": hops[0]})

    # Four hours, not two: a vigil is an evening, not an errand. The engaged
    # player's calendar runs on the story's clock, and short idle turns were
    # compressing the defended half of the run into fewer in-game days than
    # the fiction spends.
    skill, difficulty = _IDLE_CHECKS["hero"]
    return ("check", {"skill": skill, "difficulty": difficulty, "hours": 4.0})


POLICIES: dict[str, Callable[[GameState], Action]] = {
    "baker": policy_baker,
    "cautious": policy_cautious,
    "hero": policy_hero,
    "pauper": policy_pauper,
    "reckless": policy_reckless,
}


# ---------------------------------------------------------------------------
# the run
# ---------------------------------------------------------------------------


def edge_bands() -> dict[str, str]:
    """Each road ("from>to") an encounter band's `triggers.edges` names -> that band (v0.25.0 T10)."""
    out: dict[str, str] = {}
    for row in encounter_module.load_encounters().get("encounters") or []:
        triggers = row.get("triggers") if isinstance(row, dict) else None
        edges = triggers.get("edges") if isinstance(triggers, dict) else None
        for edge in (edges if isinstance(edges, list) else [edges] if edges else []):
            out.setdefault(str(edge), str(row.get("band") or ""))
    return out


def band_rates(results: Iterable[RunResult]) -> dict[str, dict[str, Any]]:
    """Danger legs, encounters and encounters per leg per band, summed over runs."""
    legs: Counter = Counter()
    drawn: Counter = Counter()
    for result in results:
        legs.update(result.band_legs)
        drawn.update(result.band_encounters)
    return {band: {"legs": legs[band], "encounters": drawn[band],
                   "per_leg": round(drawn[band] / legs[band], 3) if legs[band] else None}
            for band in sorted(legs)}


class Simulation:
    """One scripted playthrough with metric collection."""

    def __init__(
        self,
        *,
        policy: str,
        seed: int,
        turns: int,
        tick_hours: float = DEFAULT_TICK_HOURS,
    ) -> None:
        self.policy_name = policy
        self.policy = POLICIES[policy]
        self.turns = turns
        self.tick_hours = tick_hours
        self.state: GameState = new_game_state(seed=seed)
        self.engine = GameEngine(self.state)
        self._edge_bands = edge_bands()
        self.ledger = StoryLedger()
        self.result = RunResult(
            policy=policy,
            seed=seed,
            turns=turns,
            tick_hours=tick_hours,
            gold_start=self.state.stats.gold,
        )

    # -- instrumentation -------------------------------------------------

    def _install_probes(self) -> tuple[Any, Any]:
        """
        Wrap the two engine functions whose results no caller returns upward.

        Returns the originals so the caller can restore them.
        """
        original_resolve = checks_module.resolve
        original_death = encounter_module.check_death

        def recording_resolve(*args: Any, **kwargs: Any) -> Any:
            outcome = original_resolve(*args, **kwargs)
            self.result.checks.append(
                CheckSample(
                    skill=outcome.skill,
                    difficulty=outcome.difficulty,
                    degree=outcome.degree,
                    total=outcome.total,
                    dc=outcome.dc,
                )
            )
            return outcome

        def recording_death(*args: Any, **kwargs: Any) -> Any:
            # Read the cause BEFORE the call: check_death respawns the player
            # and clears the scene, so anything sampled afterwards says
            # "starved" for every death in the run.
            starving = survival.hunger_stage(self.state) == "starving"
            fighting = encounter_module.active(self.state)
            record = original_death(*args, **kwargs)
            if record:
                self.result.deaths += 1
                if starving and not fighting:
                    self.result.starvation_deaths += 1
            return record

        checks_module.resolve = recording_resolve  # type: ignore[assignment]
        encounter_module.check_death = recording_death  # type: ignore[assignment]
        return original_resolve, original_death

    # -- actions ---------------------------------------------------------

    def _execute(self, action: str, args: dict[str, Any]) -> None:
        """Apply one policy decision to the world."""
        state = self.state

        if action == "travel":
            before = state.location_id
            edge = get_edge(before, str(args["to"])) or {}
            move = self.engine.move_to(str(args["to"]))
            if move.success and move.to_id != before:
                self.result.travel_legs += 1
                if int(edge.get("danger_dc", 0) or 0) > 0:
                    self.result.danger_legs += 1
                    band = self._edge_bands.get(f"{before}>{move.to_id}", "other")
                    self.result.band_legs[band] += 1
                    if move.encounter:
                        self.result.band_encounters[band] += 1
                if move.encounter:
                    self.result.encounters_drawn.append(str(move.encounter.get("id", "")))
            elif not move.success:
                # A refused move still costs the turn; that is the whole point
                # of tracking it. "Not enough stamina" with no rest available
                # is the soft-lock signature.
                self.result.errors.append(f"move refused: {move.message}")
                advance_time(state, 1.0)

        elif action == "rest":
            survival.rest(state, str(args.get("kind", "rest_short")))

        elif action == "eat":
            survival.eat(state, str(args["item_id"]))

        elif action == "buy":
            # Through the registered skill, not a reimplementation of it: the
            # point of a balance run is to measure the code that ships.
            with active_engine(self.engine):
                payload = json.loads(
                    trade_skill(
                        action="buy",
                        item_id=str(args["item_id"]),
                        npc_id=str(args["npc_id"]),
                        qty=int(args.get("qty", 1)),
                    )
                )
            if not payload.get("success"):
                self.result.errors.append(f"buy refused: {payload.get('message', '')}")
            else:
                self.result.gold_spent += int(payload.get("gold_spent", 0))
            advance_time(state, 0.5)

        elif action == "sell":
            # Through the registered skill for the same reason `buy` is: the
            # point of a balance run is to measure the code that ships. This
            # branch is new because before P12 the sell path refused almost
            # everything and there was nothing to measure.
            with active_engine(self.engine):
                payload = json.loads(
                    trade_skill(
                        action="sell",
                        item_id=str(args["item_id"]),
                        npc_id=str(args["npc_id"]),
                        qty=int(args.get("qty", 1)),
                    )
                )
            if payload.get("success"):
                self.result.gold_earned += int(payload.get("gold_gained", 0))
                self.result.items_sold += int(payload.get("qty", 0))
            advance_time(state, 0.5)

        elif action == "forage":
            outcome = foraging_module.forage(state, ledger=self.ledger)
            self.result.forage_attempts += 1
            if outcome.get("found"):
                self.result.forage_productive += 1
            for row in outcome.get("found") or []:
                qty = int(row.get("qty", 0))
                self.result.items_foraged += qty
                if inventory_module.has_tag(str(row.get("item_id")), "food"):
                    self.result.food_foraged += qty
            if not outcome.get("success") and outcome.get("message"):
                self.result.errors.append(f"forage refused: {outcome['message']}")

        elif action == "work":
            outcome = economy_module.work(state, str(args["job_id"]), ledger=self.ledger)
            if outcome.get("message") and "check" not in outcome:
                self.result.shifts_refused += 1
            else:
                self.result.shifts_worked += 1
                self.result.gold_earned += int(outcome.get("wage", 0))

        elif action == "check":
            checks_module.resolve(
                state,
                str(args["skill"]),
                str(args.get("difficulty", "standard")),
                ledger=self.ledger,
            )
            advance_time(state, float(args.get("hours", 1.0)))

        elif action == "approach":
            rounds = 0
            while encounter_module.active(state) and rounds < MAX_ENCOUNTER_ROUNDS:
                encounter_module.resolve_approach(
                    state, str(args["approach"]), ledger=self.ledger
                )
                rounds += 1
                # One approach id may stop being legal mid-scene (gold spent on
                # a toll, for instance). Fall through to walking away.
                legal = {a["id"] for a in encounter_module.available_approaches(state)}
                if args["approach"] not in legal:
                    args = {"approach": "flee"}
            advance_time(state, 0.5)

        elif action == "set_piece":
            # Through the same start/resolve pair the skill tools call. The
            # policy plays to win: it submits the stored answer and takes the
            # first option, which measures a player who engages with the scene
            # rather than the odds of guessing.
            started = set_pieces_module.start(state, str(args["id"]))
            outcome = started
            rounds = 0
            while state.challenge and rounds < MAX_ENCOUNTER_ROUNDS:
                stored = state.challenge
                kind = str(stored.get("kind", ""))
                if kind == "puzzle":
                    outcome = set_pieces_module.resolve(
                        state, answer=str(stored.get("answer", "")), ledger=self.ledger
                    )
                elif kind == "decision_tree":
                    node = (stored.get("nodes") or {}).get(stored.get("current", "")) or {}
                    options = node.get("options") or []
                    choice = str(options[0].get("id", "")) if options else ""
                    outcome = set_pieces_module.resolve(
                        state, choice=choice, ledger=self.ledger
                    )
                else:
                    outcome = set_pieces_module.resolve(state, ledger=self.ledger)
                rounds += 1
            if getattr(started, "status", "") != "error":
                self.result.set_pieces_played += 1
                if getattr(outcome, "success", False):
                    self.result.set_pieces_won += 1
            advance_time(state, 1.0)

        elif action == "flag":
            QuestEngine.set_narrative_flag(state, str(args["flag_id"]))
            advance_time(state, 0.5)

        else:  # wait
            advance_time(state, float(args.get("hours", 1.0)))

    # -- loop ------------------------------------------------------------

    def run(self) -> RunResult:
        """
        Play the configured number of turns.

        Returns:
            RunResult with one sample per turn plus every check, quest event
            and encounter the run produced.
        """
        original_resolve, original_death = self._install_probes()
        try:
            for _ in range(self.turns):
                self._one_turn()
        finally:
            checks_module.resolve = original_resolve  # type: ignore[assignment]
            encounter_module.check_death = original_death  # type: ignore[assignment]
        self.result.carried_value_end = inventory_module.carried_value(self.state)
        return self.result

    def _observe_events(self) -> None:
        """Note every rate event instance on state, and the day's first awareness (v0.25.0 T1)."""
        state = self.state
        self.result.day_awareness.setdefault(int(state.world_day), float(state.awareness))
        for raw in state.world_events:
            event_id = str(raw.get("event_id") or "")
            if event_id in RATE_EVENTS:
                try:
                    self.result.event_instances.add(
                        (event_id, int(raw.get("day", 0) or 0), int(raw.get("expires_day", 0) or 0)))
                except (TypeError, ValueError):
                    continue

    def _one_turn(self) -> None:
        state = self.state

        # The background world tick, exactly as run_turn applies it.
        if self.tick_hours > 0:
            WorldSim.on_tick(state, hours=self.tick_hours)
        self._observe_events()

        action, args = self.policy(state)
        try:
            self._execute(action, args)
        except Exception as exc:  # noqa: BLE001 — a harness must survive to report
            self.result.errors.append(f"turn {state.turn_number}: {action}: {exc}")
        self._observe_events()

        state.turn_number += 1

        for event in QuestEngine.evaluate(state, self.ledger):
            self.result.quest_events.append(
                {
                    "turn": state.turn_number,
                    "day": state.world_day,
                    "kind": event.kind,
                    "quest_id": event.quest_id,
                }
            )

        self.result.samples.append(
            TurnSample(
                turn=state.turn_number,
                day=state.world_day,
                hour=state.world_hour,
                location_id=state.location_id,
                action=action,
                hp=state.stats.hp,
                stamina=state.stats.stamina,
                stamina_cap=state.effective_stamina_cap,
                hunger=round(state.hunger, 1),
                hunger_stage=state.hunger_stage,
                gold=state.stats.gold,
                evil_progress=round(state.evil_progress, 5),
                evil_phase=state.evil_phase.value,
                awareness=round(state.awareness, 1),
                active_arc=state.active_arc,
                doom_resistance=round(state.doom_resistance, 1),
            )
        )


# ---------------------------------------------------------------------------
# reporting
# ---------------------------------------------------------------------------


#: The three events whose rates v0.25.0 T1 measures (spec §6.1 "Rates").
RATE_EVENTS = ("caravan_arrival", "tinker_camp", "militia_press")


def rate_gates() -> dict[str, Callable[[int, dict[int, float]], bool]]:
    """Each event's own gate, read from the ACTIVE story's schedules (legacy block or declared event)."""
    sched = load_schedules()

    def spec(event_id: str) -> dict[str, Any]:
        return dict((sched.get("events") or {}).get(event_id) or sched.get(event_id) or {})

    # An authored 0 stays 0: only a key that is absent takes the legacy default.
    caravan_day = spec("caravan_arrival").get("min_day")
    caravan_min = 5 if caravan_day is None else int(caravan_day)
    press = spec("militia_press")
    press_awareness = press.get("min_awareness")
    press_min = 20.0 if press_awareness is None else float(press_awareness)
    when = press.get("when")
    if isinstance(when, dict) and "min_awareness" in when:
        press_min = float(when["min_awareness"])
    return {
        "caravan_arrival": lambda d, aw: d >= caravan_min and d in aw,
        "tinker_camp": lambda d, aw: d in aw,
        "militia_press": lambda d, aw: d in aw and aw[d] >= press_min,
    }


def event_rates(
    instances: Iterable[tuple[str, int, int]],
    day_awareness: dict[int, float],
    *,
    first_day: int,
    last_day: int,
    gates: dict[str, Callable[[int, dict[int, float]], bool]],
) -> dict[str, dict[str, Any]]:
    """
    Starts per ELIGIBLE day, per event: a day is eligible when no instance that
    started before it is active on it and the event's gate holds. A day with no
    sample (a long sleep crossed it) fails every gate, so it is never counted.
    """
    rows = sorted(set(instances))
    out: dict[str, dict[str, Any]] = {}
    for event_id in RATE_EVENTS:
        mine = [(start, expires) for eid, start, expires in rows if eid == event_id]
        starts = eligible = 0
        for day in range(int(first_day), int(last_day) + 1):
            if any(start < day < expires for start, expires in mine):
                continue
            if not gates[event_id](day, day_awareness):
                continue
            eligible += 1
            starts += sum(1 for start, _ in mine if start == day)
        out[event_id] = {"starts": starts, "eligible_days": eligible,
                         "per_day": (starts / eligible) if eligible else 0.0}
    return out


def _distribution(values: list[float]) -> dict[str, float]:
    """Five-number-ish summary. Empty input yields zeros rather than raising."""
    if not values:
        return {"min": 0.0, "p10": 0.0, "median": 0.0, "mean": 0.0, "max": 0.0}
    ordered = sorted(values)
    return {
        "min": round(ordered[0], 2),
        "p10": round(ordered[max(0, int(len(ordered) * 0.10) - 1)], 2),
        "median": round(statistics.median(ordered), 2),
        "mean": round(statistics.fmean(ordered), 2),
        "max": round(ordered[-1], 2),
    }


def _evil_curve(samples: list[TurnSample]) -> list[dict[str, Any]]:
    """One row per in-game day: the reading at the last turn of that day."""
    by_day: dict[int, TurnSample] = {}
    for sample in samples:
        by_day[sample.day] = sample
    return [
        {
            "day": day,
            "evil_progress": by_day[day].evil_progress,
            "evil_phase": by_day[day].evil_phase,
            "turn": by_day[day].turn,
        }
        for day in sorted(by_day)
    ]


def _phase_days(curve: list[dict[str, Any]]) -> dict[str, Optional[int]]:
    """First in-game day each phase was observed."""
    seen: dict[str, Optional[int]] = {phase.value: None for _, phase in PHASE_THRESHOLDS}
    for row in curve:
        phase = str(row["evil_phase"])
        if seen.get(phase) is None:
            seen[phase] = int(row["day"])
    return seen


def _skill_table(checks: list[CheckSample]) -> dict[str, dict[str, Any]]:
    """Attempts and outcome mix per skill."""
    table: dict[str, dict[str, Any]] = {}
    for sample in checks:
        row = table.setdefault(
            sample.skill,
            {"attempts": 0, "crit_success": 0, "success": 0, "partial": 0, "failure": 0},
        )
        row["attempts"] += 1
        row[sample.degree] = row.get(sample.degree, 0) + 1
    for row in table.values():
        wins = row["crit_success"] + row["success"]
        row["success_rate"] = round(wins / row["attempts"], 3) if row["attempts"] else 0.0
        row["partial_rate"] = (
            round(row["partial"] / row["attempts"], 3) if row["attempts"] else 0.0
        )
    return dict(sorted(table.items()))


def summarize(result: RunResult) -> dict[str, Any]:
    """
    Fold a run into the report payload.

    Args:
        result: Completed run.

    Returns:
        JSON-serializable dict: summary, evil curve, distributions, per-skill
        rates, gold movement, encounter frequency and quest outcomes.
    """
    samples = result.samples
    last = samples[-1] if samples else None
    curve = _evil_curve(samples)

    days_elapsed = max(1, (last.day if last else 1) - 1)
    evil_per_day = (last.evil_progress / days_elapsed) if last and days_elapsed else 0.0
    consuming_at = PHASE_THRESHOLDS[-1][0]

    completed = [e for e in result.quest_events if e["kind"] == "completed"]
    failed = [e for e in result.quest_events if e["kind"] == "failed"]
    started = [e for e in result.quest_events if e["kind"] == "started"]
    arcs = [e for e in result.quest_events if e["kind"] == "arc_unlocked"]

    stamina = [float(s.stamina) for s in samples]
    hunger = [float(s.hunger) for s in samples]
    gold = [float(s.gold) for s in samples]

    stage_counts = Counter(s.hunger_stage for s in samples)
    zero_stamina = sum(1 for s in samples if s.stamina <= 0)
    # Where the turns actually went. Added in P12 because "foraging feeds you"
    # and "the policy spent 13% of its turns foraging" are different claims and
    # only the second one explains a death count.
    action_counts = dict(Counter(s.action for s in samples).most_common())

    return {
        "config": {
            "policy": result.policy,
            "seed": result.seed,
            "turns": result.turns,
            "tick_hours": result.tick_hours,
            "evil_base_rate_per_day": float(
                get_config().get("world.evil_base_rate_per_day", 0.01)
            ),
        },
        "summary": {
            "turns_played": len(samples),
            "day_reached": last.day if last else 1,
            "hours_elapsed": round((last.day - 1) * 24 + last.hour, 1) if last else 0.0,
            "in_game_hours_per_turn": (
                round(((last.day - 1) * 24 + last.hour - 8) / len(samples), 2)
                if last and samples
                else 0.0
            ),
            "final_evil_progress": last.evil_progress if last else 0.0,
            "final_evil_phase": last.evil_phase if last else "dormant",
            "final_awareness": last.awareness if last else 0.0,
            "final_arc": last.active_arc if last else "quiet_life",
            "deaths": result.deaths,
            "starvation_deaths": result.starvation_deaths,
            "errors": len(result.errors),
        },
        # Livelihood (P12). The block that tells you whether a player can stay
        # alive and get paid, which is the pair of questions the game had no
        # mechanical answer to.
        "livelihood": {
            "gold_earned": result.gold_earned,
            "gold_spent": result.gold_spent,
            "shifts_worked": result.shifts_worked,
            "shifts_refused": result.shifts_refused,
            "forage_attempts": result.forage_attempts,
            "forage_productive": result.forage_productive,
            "forage_hit_rate": (
                round(result.forage_productive / result.forage_attempts, 3)
                if result.forage_attempts
                else 0.0
            ),
            "items_foraged": result.items_foraged,
            "food_foraged": result.food_foraged,
            "food_per_forage": (
                round(result.food_foraged / result.forage_attempts, 2)
                if result.forage_attempts
                else 0.0
            ),
            "items_sold": result.items_sold,
            "carried_value_end": result.carried_value_end,
            "actions": action_counts,
        },
        "evil": {
            "per_in_game_day": round(evil_per_day, 5),
            # Engagement instrumentation (R-06): did this policy EARN and HOLD
            # reprieve, or merely visit it? Mean over the whole run is the
            # number the engagement factor actually integrates.
            "doom_resistance": _distribution([float(s.doom_resistance) for s in samples]),
            "set_pieces_played": result.set_pieces_played,
            "set_pieces_won": result.set_pieces_won,
            "days_to_consuming_projected": (
                round(consuming_at / evil_per_day, 1) if evil_per_day > 0 else None
            ),
            "turns_to_consuming_projected": (
                round((consuming_at / evil_per_day) * (len(samples) / max(1, days_elapsed)), 0)
                if evil_per_day > 0
                else None
            ),
            "first_day_in_phase": _phase_days(curve),
            "curve": curve,
        },
        "stamina": {
            **_distribution(stamina),
            "turns_at_zero": zero_stamina,
            "final_cap": last.stamina_cap if last else 0,
        },
        "hunger": {
            **_distribution(hunger),
            "turns_by_stage": dict(stage_counts),
        },
        "gold": {
            **_distribution(gold),
            "start": result.gold_start,
            "end": last.gold if last else result.gold_start,
            "spent_on_food": result.gold_spent,
            "net": (last.gold if last else result.gold_start) - result.gold_start,
            "per_day": round(
                ((last.gold if last else result.gold_start) - result.gold_start)
                / days_elapsed,
                3,
            ),
        },
        "skills": _skill_table(result.checks),
        "encounters": {
            "travel_legs": result.travel_legs,
            "danger_legs": result.danger_legs,
            "encounters": len(result.encounters_drawn),
            "per_leg": (
                round(len(result.encounters_drawn) / result.travel_legs, 3)
                if result.travel_legs
                else 0.0
            ),
            "per_danger_leg": (
                round(len(result.encounters_drawn) / result.danger_legs, 3)
                if result.danger_legs
                else 0.0
            ),
            "by_id": dict(Counter(result.encounters_drawn)),
        },
        "quests": {
            "started": [e["quest_id"] for e in started],
            "completed": [e["quest_id"] for e in completed],
            "failed": [e["quest_id"] for e in failed],
            "arcs_unlocked": [e["quest_id"] for e in arcs],
        },
        "errors": result.errors[:20],
    }


def _livelihood_line(report: dict[str, Any]) -> str:
    """The livelihood block minus the action histogram, which prints separately."""
    return str({k: v for k, v in report.get("livelihood", {}).items() if k != "actions"})


def _render(report: dict[str, Any]) -> str:
    """Human-readable rendering of one report."""
    cfg, summary = report["config"], report["summary"]
    evil, skills = report["evil"], report["skills"]
    lines = [
        "=" * 68,
        f"policy={cfg['policy']}  seed={cfg['seed']}  turns={cfg['turns']}  "
        f"tick_hours={cfg['tick_hours']}  rate={cfg['evil_base_rate_per_day']}/day",
        "=" * 68,
        f"day reached          {summary['day_reached']} "
        f"({summary['hours_elapsed']}h, {summary['in_game_hours_per_turn']}h/turn)",
        f"evil                 {summary['final_evil_progress']} "
        f"({summary['final_evil_phase']}), {evil['per_in_game_day']}/day",
        f"engagement           resistance {evil['doom_resistance']}  "
        f"set-pieces {evil['set_pieces_won']}/{evil['set_pieces_played']}",
        f"projected CONSUMING  day {evil['days_to_consuming_projected']} "
        f"(~{evil['turns_to_consuming_projected']} turns)",
        f"phase first seen     {evil['first_day_in_phase']}",
        f"awareness / arc      {summary['final_awareness']} / {summary['final_arc']}",
        f"deaths / errors      {summary['deaths']} "
        f"({summary.get('starvation_deaths', 0)} starvation) / {summary['errors']}",
        "",
        f"stamina              {report['stamina']}",
        f"hunger               {report['hunger']}",
        f"gold                 {report['gold']}",
        f"livelihood           {_livelihood_line(report)}",
        f"turns spent on       {report.get('livelihood', {}).get('actions', {})}",
        f"encounters           {report['encounters']}",
        "",
        "skill                attempts  success  partial",
    ]
    for name, row in skills.items():
        lines.append(
            f"  {name:<18} {row['attempts']:>8}  {row['success_rate']:>7}  "
            f"{row['partial_rate']:>7}"
        )
    quests = report["quests"]
    lines += [
        "",
        f"quests started       {quests['started']}",
        f"quests completed     {quests['completed']}",
        f"quests failed        {quests['failed']}",
        f"arcs unlocked        {quests['arcs_unlocked']}",
    ]
    if report["errors"]:
        lines += ["", "errors:"] + [f"  {e}" for e in report["errors"]]
    return "\n".join(lines)


def simulate(
    *,
    policy: str,
    seed: int,
    turns: int,
    tick_hours: float = DEFAULT_TICK_HOURS,
) -> dict[str, Any]:
    """
    Run one policy and return its report.

    Args:
        policy: One of ``POLICIES``.
        seed: World seed. The same seed replays identically.
        turns: Number of turns to play.
        tick_hours: Background world tick per turn, in in-game hours.

    Returns:
        Report dict, as produced by :func:`summarize`.
    """
    return summarize(
        Simulation(policy=policy, seed=seed, turns=turns, tick_hours=tick_hours).run()
    )


def measure_event_rates(
    policies: list[str], seeds: list[int], turns: int, tick_hours: float
) -> dict[str, Any]:
    """Per policy: summed starts and eligible days over the seeds, and the first caravan's median day."""
    gates = rate_gates()
    report: dict[str, Any] = {"seeds": [seeds[0], seeds[-1]], "turns": turns, "policies": {}}
    for name in policies:
        totals = {e: {"starts": 0, "eligible_days": 0} for e in RATE_EVENTS}
        firsts: list[int] = []
        for seed in seeds:
            result = Simulation(policy=name, seed=seed, turns=turns, tick_hours=tick_hours).run()
            last_day = max(result.day_awareness) if result.day_awareness else 1
            rates = event_rates(result.event_instances, result.day_awareness,
                                first_day=1, last_day=last_day, gates=gates)
            for event_id, row in rates.items():
                totals[event_id]["starts"] += row["starts"]
                totals[event_id]["eligible_days"] += row["eligible_days"]
            caravans = sorted(s for e, s, _ in result.event_instances if e == "caravan_arrival")
            if caravans:
                firsts.append(caravans[0])
        row = {e: {**t, "per_day": round(t["starts"] / t["eligible_days"], 4) if t["eligible_days"] else 0.0}
               for e, t in totals.items()}
        row["first_caravan_day"] = statistics.median(firsts) if firsts else None
        report["policies"][name] = row
    report["mean"] = mean_rates(report["policies"])
    return report


def measure_policy_table(policies: list[str], seeds: list[int], turns: int, tick_hours: float) -> dict[str, Any]:
    """DESIGN.md § EvilTicker's table over seeds: per policy, the medians of each seed's report."""
    out: dict[str, Any] = {"seeds": [seeds[0], seeds[-1]], "turns": turns, "policies": {}}
    every: list[RunResult] = []
    for name in policies:
        results = [Simulation(policy=name, seed=s, turns=turns, tick_hours=tick_hours).run() for s in seeds]
        every += results
        reports = [summarize(r) for r in results]
        hours = [float(r["summary"]["in_game_hours_per_turn"]) for r in reports]
        evil = [float(r["summary"]["final_evil_progress"]) for r in reports]
        out["policies"][name] = {
            "hours_per_turn": round(statistics.median(hours), 2),
            "evil_progress": round(statistics.median(evil), 3),
            "deaths": sum(int(r["summary"]["deaths"]) for r in reports),
            "starvation_deaths": sum(int(r["summary"]["starvation_deaths"]) for r in reports),
            # Per seed, as DESIGN.md's single-seed table counts them (§10.2's "at most 30").
            "deaths_median": statistics.median(int(r["summary"]["deaths"]) for r in reports),
            "deaths_max": max(int(r["summary"]["deaths"]) for r in reports),
            "bands": band_rates(results),
        }
    out["bands"] = band_rates(every)
    return out


def mean_rates(rows: dict[str, dict[str, Any]]) -> dict[str, float]:
    """
    Each event's per-day rate averaged over the policies that HAD an eligible
    day for it: a policy whose awareness never reached the press's threshold
    measured no press rate, not a rate of zero. Six decimals, so the tinker's
    small rate keeps three significant figures.
    """
    out: dict[str, float] = {}
    for event_id in RATE_EVENTS:
        rates = [row[event_id]["starts"] / row[event_id]["eligible_days"]
                 for row in rows.values() if row[event_id]["eligible_days"]]
        out[event_id] = round(statistics.fmean(rates), 6) if rates else 0.0
    return out


#: The one graph story the policies can actually play. Their location ids,
#: vendor names and skill picks are all Edgewood's; see the module docstring.
FLAGSHIP_SLUG = "clockwork-dark"

#: The deck-shaped story the deck walker no longer walks (v0.27.0 T1): its doors
#: harness, scripts/simulate_garden.py, plays it (v0.27.0 T10).
GARDEN_SLUG = "wicked-garden"

#: The graph story whose doors harness, scripts/simulate_crossing.py, plays it (v0.28.0 T9).
NEON_SLUG = "neon-city"

#: The graph/deck hybrid whose doors harness, scripts/simulate_case.py, plays it (v0.29.0 T9).
LONG_CON_SLUG = "the-long-con"


def story_shape(manifest: Any) -> str:
    """
    Which harness a story's manifest asks for.

    ``deck``: declares ``paths.decks`` and no quests or encounters -- the
    Garden shape, walked by ``scripts/simulate_decks.py`` (the Garden itself
    is played by ``scripts/simulate_garden.py`` since v0.27.0 T10, ``GARDEN_SLUG``). ``graph``: declares
    quests or encounters -- the flagship shape, run by the policies here (and
    HUE & CRY's, run by its own harnesses; ``_dispatch_game`` routes by slug
    within the shape). Anything else is ``other`` and has no harness yet.
    """
    paths = getattr(manifest, "paths", None) or {}
    if "decks" in paths and "quests" not in paths and "encounters" not in paths:
        return "deck"
    if "quests" in paths or "encounters" in paths:
        return "graph"
    return "other"


def _dispatch_game(args: argparse.Namespace, parser: argparse.ArgumentParser) -> Optional[int]:
    """
    Activate ``--game`` and route by shape. None means "run the policies here".

    Activation happens BEFORE any policy runs so every loader in this module
    reads the requested story's content; the engine's cache reset refreshes
    the module-level ``LOCATIONS`` mapping in place.
    """
    from engine.games.registry import activate

    manifest = activate(args.game)
    shape = story_shape(manifest)

    if manifest.slug == GARDEN_SLUG:
        # The Garden's chapters follow played flags and end with a night (v0.27.0 T1), which the
        # deck walker's `deck.draw` cannot pass: its doors harness plays it instead (v0.27.0 T10),
        # `--policy` naming one of its policies (default all), `--seeds` from `--seed` (40 from 0).
        if args.days is not None:
            parser.error(
                f"argument --days: hue-and-cry only; '{manifest.slug}' plays to a lock or "
                f"its harness's cap"
            )
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import simulate_garden

        return simulate_garden.run_cli(
            args.policy or "all",
            seeds=40 if args.runs is None else args.runs,
            seed=0 if args.seed is None else args.seed,
            cap=simulate_garden.CAP,
            as_json=args.json,
            error=parser.error,
        )

    if manifest.slug == NEON_SLUG:
        # NEON CITY's doors harness (v0.28.0 T9, spec §10.1): `--policy` naming one of its policies
        # (default all), `--seeds` from `--seed` (40 from 0), as the Garden's.
        if args.days is not None:
            parser.error(
                f"argument --days: hue-and-cry only; '{manifest.slug}' plays to a lock or "
                f"its harness's cap"
            )
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import simulate_crossing

        return simulate_crossing.run_cli(
            args.policy or "all",
            seeds=40 if args.runs is None else args.runs,
            seed=0 if args.seed is None else args.seed,
            cap=simulate_crossing.CAP,
            as_json=args.json,
            error=parser.error,
        )

    if manifest.slug == LONG_CON_SLUG:
        # THE LONG CON's doors harness (v0.29.0 T9, spec §10.1): `--policy` naming one of its policies
        # (default all), `--seeds` from `--seed` (40 from 0), as NEON CITY's.
        if args.days is not None:
            parser.error(
                f"argument --days: hue-and-cry only; '{manifest.slug}' plays to a lock or "
                f"its harness's cap"
            )
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import simulate_case

        return simulate_case.run_cli(
            args.policy or "all",
            seeds=40 if args.runs is None else args.runs,
            seed=0 if args.seed is None else args.seed,
            cap=simulate_case.CAP,
            as_json=args.json,
            error=parser.error,
        )

    if shape == "deck":
        # The deck walker has no policies and no --days (it walks --max-days):
        # refused rather than silently ignored (v0.18 T2).
        if args.policy is not None:
            parser.error(
                f"argument --policy: the deck walker (scripts/simulate_decks.py) has "
                f"no policies; '{manifest.slug}' is deck-shaped -- drop --policy "
                f"(--thread-rate sets how often it seals a bargain)"
            )
        if args.days is not None:
            parser.error(
                f"argument --days: hue-and-cry only; '{manifest.slug}' is deck-shaped "
                f"-- use --max-days for its day budget"
            )
        # The deck walker lives beside this script; imported by path so the
        # scripts directory needs no package machinery.
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import simulate_decks

        report = simulate_decks.simulate_deck_story(
            runs=200 if args.runs is None else args.runs,
            seed=42 if args.seed is None else args.seed,
            max_days=args.max_days,
            thread_rate=args.thread_rate,
        )
        if args.json:
            print(json.dumps(report, indent=2))
        else:
            print(simulate_decks._render(report))
        return 0

    if manifest.slug == THIEF_SLUG:
        return _simulate_thief(args, parser)

    if manifest.slug != FLAGSHIP_SLUG:
        overhaul = NO_HARNESS_YET.get(manifest.slug)
        parser.error(
            f"the scripted policies are flagship-owned -- they walk Edgewood's "
            f"location ids and vendors, which '{manifest.slug}' does not have. "
            f"This harness can run '{FLAGSHIP_SLUG}' (graph), '{THIEF_SLUG}' "
            f"(graph, through its own harnesses) or any deck-shaped story "
            f"(paths.decks, no quests/encounters); '{manifest.slug}' is "
            f"{shape}-shaped and has no headless harness yet"
            + (f" -- its overhaul, {overhaul} on the roadmap, is where it gets one."
               if overhaul else ".")
        )
    return None


# ---------------------------------------------------------------------------
# HUE & CRY: the thief (v0.18)
# ---------------------------------------------------------------------------


#: The graph story with harnesses of its own: scripts/simulate_endings.py's
#: policies, scripts/simulate_labour.py's cost of living.
THIEF_SLUG = "hue-and-cry"

#: Graph stories with no harness, and the roadmap release that overhauls each
#: (CLAUDE.md's in-flight table). The refusal names it rather than implying
#: the harness is merely missing a flag. Kept as the mechanism, empty: no story
#: waits for its harness now (THE LONG CON's, scripts/simulate_case.py, landed
#: in v0.29.0 T9; dev-story, the test bench, is refused with no release named).
NO_HARNESS_YET: dict[str, str] = {}

#: The policy ``--policy thief`` names is ``simulate_endings.THIEF_POLICY``
#: (the heister; its comment says why). The days a thief keeps on its own coin
#: come from this simulate_labour policy -- see ``_simulate_thief``.
LIVING_POLICY = "careful"

#: ``--policy thieves``: every policy the agenda collisions are measured over
#: (``simulate_endings.THIEF_POLICIES``: the heister, the three investigators
#: and the loyalist -- the ones the collisions ruling names).
THIEVES = "thieves"

#: ``--policy living`` (v0.18 T3): the thieves who pay their own way, from
#: scripts/simulate_labour.py -- see ``_simulate_living``.
LIVING = "living"
LIVING_POLICIES = ("porter", "careful", "careful_porter",
                   "burglar", "burglar_pell", "burglar_marrow")

#: ``--runs`` / ``--seed`` when HUE & CRY is named and they are not: the
#: endings harness's own 40 seeds from 0, so the tables match its CHANGELOG's.
THIEF_RUNS = 40
THIEF_FIRST_SEED = 0


def _thief_row(runs: list[Any]) -> dict[str, Any]:
    """What a thief is measured by beyond simulate_endings' table, from the
    fields its ``_play`` reads when a run is over."""
    from engine.world import law

    bands = list(law.load_spec()["wanted"]["bands"])

    def mean(values: list[float]) -> Optional[float]:
        return round(statistics.fmean(values), 2) if values else None

    # A terminal death (The Rope by a death in the cells) is a death that did
    # not respawn; every other death counted respawned (death.yaml).
    terminal = [int(r.ending == "the_rope" and r.door == "death") for r in runs]
    return {
        "worst_band": {b: sum(r.worst_band == b for r in runs) for b in bands
                       if any(r.worst_band == b for r in runs)},
        "jobs_tried_per_run": mean([float(r.jobs_tried) for r in runs]),
        "jobs_carried_out_per_run": mean([float(r.jobs_carried_out) for r in runs]),
        "loot_value_per_run": mean([float(r.loot_value) for r in runs]),
        "clues_per_run": mean([float(r.clues) for r in runs]),
        "deaths_per_run": mean([float(r.deaths) for r in runs]),
        "respawns_per_run": mean([float(max(0, r.deaths - t)) for r, t in zip(runs, terminal)]),
        "income_per_run": mean([float(r.income) for r in runs]),
        "end_gold": mean([float(r.gold) for r in runs]),
        "end_gold_min": min((r.gold for r in runs), default=None),
    }


def _thief_span(args: argparse.Namespace,
                parser: argparse.ArgumentParser) -> tuple[int, int, int]:
    """The first seed, the seed count and the days a HUE & CRY run plays."""
    from scripts import simulate_endings

    if (args.runs is not None and args.runs < 1) or (args.days is not None and args.days < 1):
        parser.error("--runs/--seeds and --days take a whole number from 1")
    first = THIEF_FIRST_SEED if args.seed is None else int(args.seed)
    count = THIEF_RUNS if args.runs is None else int(args.runs)
    days = (int(args.days) if args.days is not None
            else simulate_endings.fair_days()[1] + simulate_endings.DAYS_AFTER_THE_FAIR)
    return first, count, days


def _simulate_living(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    """
    ``--game hue-and-cry --policy living`` (v0.18 T3): the thieves who pay
    their own way, from scripts/simulate_labour.py and nothing re-implemented
    -- ``LIVING_POLICIES``: the honest porter for scale, the careful
    pickpocket, the careful pickpocket who takes a porter's shift when hungry,
    and the fencing burglar never borrowing, and welshing on Pell's advance
    or Marrow's slate. Each is that harness's own ``measure`` (kept days,
    coin, deaths by cause and by day, the hauls and the loot left unsold,
    the credit and the collectors, the endings open at the end), over the
    same seeds and days, with the agendas off (its own default).
    """
    import logging

    from scripts import simulate_labour, simulate_law

    first, count, days = _thief_span(args, parser)
    quiet = logging.root.manager.disable
    logging.disable(logging.WARNING)
    try:
        with simulate_law.agendas_off():
            living = {p: simulate_labour.measure(p, count, days, first=first)
                      for p in LIVING_POLICIES}
    finally:
        logging.disable(quiet)
    payload = {
        "config": {"game": THIEF_SLUG, "policy": LIVING,
                   "seeds": [first, first + count - 1], "days": days, "agendas": "off"},
        "living": living,
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    print(f"{THIEF_SLUG}: seeds {first}-{first + count - 1}, {days} days, the living "
          f"(scripts/simulate_labour.py, agendas off)\n\n"
          + "\n\n".join(simulate_labour.render(p, r) for p, r in living.items()))
    return 0


def _simulate_thief(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    """
    ``--game hue-and-cry``: HUE & CRY's own harnesses, reused and not copied.

    Every policy is a class in scripts/simulate_endings.py, played through its
    ``play`` over the seeds (``--seed`` .. ``--seed + --runs - 1``), for
    ``--days`` days or to its own horizon (the fair's last day + 2), with the
    city's agendas on, exactly as that harness plays it. Each policy's row is
    that harness's own ``summarise`` plus a ``thief`` block read off the
    finished runs (``_thief_row``).

    KEPT DAYS come from scripts/simulate_labour.py, because the endings
    harness feeds and rests its thief every few hours (``Burglar.wait_until``)
    and so keeps every day by construction. The ``living`` block is that
    harness's careful pickpocket -- the one thief there who pays for its own
    bread and bed -- over the same seeds and days, with its agendas off (its
    own default). The owner's v0.14 ruling stands: its starving on purses
    alone is deliberate pressure, reported here, not tuned.
    """
    import logging

    from scripts import simulate_endings, simulate_labour, simulate_law

    if args.policy == LIVING:
        return _simulate_living(args, parser)
    if args.policy in (None, "thief"):
        names = [simulate_endings.THIEF_POLICY]
    elif args.policy == THIEVES:
        names = list(simulate_endings.THIEF_POLICIES)
    elif args.policy == "all":
        names = list(simulate_endings.POLICIES)
    elif args.policy in simulate_endings.POLICIES:
        names = [args.policy]
    else:
        parser.error(
            f"argument --policy: '{args.policy}' is not a HUE & CRY policy; "
            f"--game {THIEF_SLUG} plays scripts/simulate_endings.py's: thief "
            f"(= {simulate_endings.THIEF_POLICY}), {THIEVES} "
            f"(= {', '.join(simulate_endings.THIEF_POLICIES)}), "
            f"{', '.join(simulate_endings.POLICIES)}, {LIVING} "
            f"(= scripts/simulate_labour.py's {', '.join(LIVING_POLICIES)}), or all."
        )

    first, count, days = _thief_span(args, parser)
    seeds = list(range(first, first + count))

    # The harnesses' own quiet (simulate_endings.main), put back afterwards
    # so an in-process caller keeps its logging.
    quiet = logging.root.manager.disable
    logging.disable(logging.WARNING)
    try:
        reports: dict[str, dict[str, Any]] = {}
        played: dict[str, list[Any]] = {}
        for name in names:
            runs = [simulate_endings.play(seed, name, days=args.days) for seed in seeds]
            played[name] = runs
            reports[name] = {**simulate_endings.summarise(runs), "thief": _thief_row(runs)}
        collisions = simulate_endings.summarise_collisions(played)
        with simulate_law.agendas_off():
            living = simulate_labour.measure(LIVING_POLICY, count, days, first=first)
    finally:
        logging.disable(quiet)

    payload = {
        "config": {"game": THIEF_SLUG, "policy": args.policy or "thief",
                   "thief": simulate_endings.THIEF_POLICY,
                   "seeds": [first, first + count - 1],   # the first and the last
                   "days": days, "agendas": "on (living: off)"},
        "policies": reports,
        "reach": simulate_endings.reach(reports),
        "collisions": collisions,
        "living": {"policy": LIVING_POLICY, **living},
    }
    if args.json:
        print(json.dumps(payload, indent=2))
        return 0
    blocks = []
    for name, row in reports.items():
        t = row["thief"]
        blocks.append(
            simulate_endings.render(name, row)
            + f"\n  thief            worst band {t['worst_band']}; jobs tried/run "
            f"{t['jobs_tried_per_run']}, carried out/run {t['jobs_carried_out_per_run']} "
            f"(loot {t['loot_value_per_run']}); clues/run {t['clues_per_run']}; deaths/run "
            f"{t['deaths_per_run']} (respawns {t['respawns_per_run']}); crowns lifted/run "
            f"{t['income_per_run']}; gold at the end {t['end_gold']} (min {t['end_gold_min']})"
        )
    blocks.append(simulate_endings.render_reach(payload["reach"]))
    blocks.append(simulate_endings.render_collisions(collisions))
    blocks.append("living -- the days a thief keeps on its own coin "
                  "(scripts/simulate_labour.py, agendas off)\n"
                  + simulate_labour.render(LIVING_POLICY, living))
    print(f"{THIEF_SLUG}: seeds {first}-{first + count - 1}, {days} days (agendas on)\n\n"
          + "\n\n".join(blocks))
    return 0


def main(argv: Optional[list[str]] = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description=(
            "Headless balance harness. Default: the flagship's five scripted "
            "policies. --game <slug> activates a story first and dispatches "
            "by shape: deck-shaped stories run scripts/simulate_decks.py; "
            "hue-and-cry runs its own harnesses (scripts/simulate_endings.py's "
            "policies, --policy thief); other graph stories are refused, "
            "because the flagship's policies are flagship-owned."
        )
    )
    parser.add_argument("--turns", type=int, default=200, help="Turns to play.")
    parser.add_argument(
        "--seed",
        type=int,
        default=None,
        help="World seed (default 42); hue-and-cry: the first seed (default 0).",
    )
    parser.add_argument(
        "--game",
        default="",
        help=(
            "Story slug to activate and simulate. Deck-shaped stories dispatch "
            "to the deck walker; hue-and-cry to its own harnesses; other graph "
            "stories than the flagship are refused (the policies are "
            "flagship-owned). Default: the flagship."
        ),
    )
    parser.add_argument(
        "--runs",
        "--seeds",
        dest="runs",
        type=int,
        default=None,
        help="Deck stories: seeded runs to walk (default 200). hue-and-cry: "
        "seeds per policy (default 40). The flagship: seeds per policy from --seed, "
        "printed as the medians' table (JSON); --policy doors: default 40.",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=None,
        help="hue-and-cry only (refused elsewhere): days per run (default: to the "
        "fair's last day + 2).",
    )
    parser.add_argument(
        "--max-days",
        type=int,
        default=30,
        help="Deck stories only: day budget per run.",
    )
    parser.add_argument(
        "--thread-rate",
        type=float,
        default=0.35,
        help="Deck stories only: per-chapter chance the policy seals a bargain.",
    )
    parser.add_argument(
        "--policy",
        default=None,
        help=(
            f"Scripted policy ({', '.join(sorted(POLICIES))}; default cautious), "
            "or 'all' to run each in turn, or 'doors' (scripts/simulate_doors.py: "
            "one policy per ending's door). hue-and-cry: 'thief' (the default), "
            "'thieves' (the five the agenda collisions are measured over), "
            "'living' (scripts/simulate_labour.py's thieves who pay their own "
            "way: the fencing burglar, the adaptive pickpocket), "
            "any of scripts/simulate_endings.py's policies, or 'all'. "
            "wicked-garden: one of scripts/simulate_garden.py's policies, or 'all' "
            "(the default). neon-city: one of scripts/simulate_crossing.py's policies, "
            "or 'all' (the default). the-long-con: one of scripts/simulate_case.py's policies, "
            "or 'all' (the default). Other deck stories: refused (the deck walker has no policies)."
        ),
    )
    parser.add_argument(
        "--tick-hours",
        type=float,
        default=DEFAULT_TICK_HOURS,
        help=(
            "Background world tick per turn, in in-game hours. 0 measures "
            "action time only."
        ),
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON, not prose.")
    parser.add_argument(
        "--event-rates",
        action="store_true",
        help=(
            "The flagship only (v0.25.0 T1): starts per eligible in-game day of the "
            "caravan, tinker and press, per policy, over --seeds seeds from --seed."
        ),
    )
    args = parser.parse_args(argv)
    if args.policy == "doors":
        import simulate_doors  # noqa: PLC0415 -- beside this script (plan decision 14)

        forward = ["--seeds", str(args.runs or 40)] + (["--seed", str(args.seed)] if args.seed is not None else [])
        return simulate_doors.main(forward + (["--json"] if args.json else []))
    if args.event_rates and args.game and args.game != FLAGSHIP_SLUG:
        parser.error("argument --event-rates: the flagship's events only")

    if args.game:
        dispatched = _dispatch_game(args, parser)
        if dispatched is not None:
            return dispatched

    # The flagship's defaults, resolved here rather than in argparse so that
    # hue-and-cry can tell "not given" from "given" (it has its own).
    if args.days is not None:
        parser.error("argument --days: hue-and-cry only; the flagship plays --turns")
    if args.seed is None:
        args.seed = 42
    if args.policy is None:
        args.policy = "cautious"
    if args.policy != "all" and args.policy not in POLICIES:
        parser.error(
            f"argument --policy: invalid choice: '{args.policy}' (choose from "
            f"{', '.join(repr(p) for p in [*sorted(POLICIES), 'all'])})"
        )

    names = sorted(POLICIES) if args.policy == "all" else [args.policy]
    if args.event_rates:
        seeds = list(range(args.seed, args.seed + int(args.runs or 1)))
        print(json.dumps(measure_event_rates(names, seeds, args.turns, args.tick_hours), indent=2))
        return 0
    if args.runs and not args.event_rates:
        seeds = list(range(args.seed, args.seed + int(args.runs)))
        print(json.dumps(measure_policy_table(names, seeds, args.turns, args.tick_hours), indent=2))
        return 0
    reports = [
        simulate(
            policy=name,
            seed=args.seed,
            turns=args.turns,
            tick_hours=args.tick_hours,
        )
        for name in names
    ]

    if args.json:
        payload = reports[0] if len(reports) == 1 else {r["config"]["policy"]: r for r in reports}
        print(json.dumps(payload, indent=2))
    else:
        print("\n\n".join(_render(r) for r in reports))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
