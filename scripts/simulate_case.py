"""
THE LONG CON's doors harness (v0.29.0 T9, spec §10.1; rule 10).

Plays the real story the way a player plays it: one deck dealt a turn (``director.ensure_scene``), every
dealt card answered through ``director.resolve``, every other move through the engine's verbs
(``execute_intent``; the book's ``buy``/``use`` with ``overlay=True``), the gated roads walked through the
travel intent, the inquest on the clock, quests evaluated around each deal as ``run_turn`` does. A run starts
from ``procgen.new_game_state`` (E1's 15:00 in the office, Delphine in the chair) with its policy's
archetype, and stops at a lock or at the cap (400 turns). Every draw is on a named stream (rule 4):
``case.policy.<name>`` for a policy's choices, ``case.archetype.<name>`` for the drifter's and the
wanderer's archetype. A turn is one action, one card answered or one encounter round.

THE LIVING ROUTINE every policy shares (spec §10.1): below 30 stamina the detective walks home to the
office's cot (``rest`` ``sleep_bed``) and sleeps; below 15 it takes a short rest where it stands first (rule
6: never refused). Money is earned when a purchase needs it (the lamp, Pell's price, a carton or rye): the
weighbridge (``weighbridge_nights``, a carton in kind on a success), and the Cadenza's door when the
weighbridge is spent for the day (the story's two shifts, ``labour.yaml``). No hunger: the story ships none.

THE PURSUIT (v0.28.0's). A policy holds a target card, walks the fewest hours of open road to its place
(E1's refusals re-read every leg, so a closed road is never planned through; a refusal met is counted by its
clause), and WAITS there (``rest`` ``rest_short``, two-hour steps) until the card's person and hour arrive
and its deck deals, giving up after ``WAIT_GIVE_UP_HOURS`` and choosing again. A card dealt at one of two
places (``O1``, ``D2``, ``D3``) is pursued to the one where its person is soonest, the road included. A card
answered ``not_yet`` stays pending (its deck is repeatable): the runner steps out and back in. A road closed
by an item (the drying room's lamp) is opened by buying it from Pell (earning the price first when short): a
road's own ``requires`` met by a verb, as ``meet`` meets a card's. No narrative flag is ever raised (the
four stages are card-carried).

``pending(state)``: every deck not yet spent (a repeatable one counts whether or not it is re-armed: it is
dealt again on the next visit) whose ``when:`` holds once its ``at_location``, ``npc_here`` and
``hour_between`` clauses are set aside, with its place (or ``""``).

THE POLICIES.
  * Six ending policies, named for their endings, each with its archetype (Plan decision 14: the fixer for
    ``clean_hands``, ``the_second_envelope`` and ``sarns_arithmetic``; the gumshoe for ``fourth_page``,
    ``the_frame_holds``, ``carrying_it`` and ``hothead``). Each walks its ending's path (spec §4.6, the order
    ``tests/long_con_walks.py``'s ``PATHS`` walk it) as GOALS, never a script of moves: a card (its deck
    pursued when pending), a thing bought, heat cooled by cartons, standing bought back by rye, money earned,
    the harbour roads walked (the car's), or the office. The first goal not done that can be acted on now is
    acted on. A card is answered by the policy's writers (``WRITERS``), else by the beat that moves its
    ending's clauses its way most (``aims``, ``help_score``, read from ``endings.yaml``), uniform among ties.
    ``clean_hands`` answers ``O1`` ``not_yet`` (spec §4.6).
  * ``drifter`` (banded): its target drawn uniformly from the pending cards; every card answered uniformly; a
    carton handed round when heat is 55 or more and one is held; when nothing is pending, a free action
    uniform over the verbs (work, rest, buy, use, travel), each with its first offered target (a road drawn
    uniformly).
  * ``hothead`` (banded): the drifter's pursuit, every check taken where a card offers one, never Pell's price,
    never the book (no carton, no rye, no settle). The lamp, which the drying room's road asks for, it buys as
    every pursuer does.
  * ``wanderer`` (reported, not banded): the living routine, uniform roads, uniform answers, no pursuit.

WHAT IT REPORTS (spec §10.1): per policy the share reaching its own ending, another, none by the cap; turns
and days at the lock (median, p10, p90); waits by card and gave-ups; heat, standing and the frame at the
cold room and at the lock; the interview dealt, each ``TI_02`` beat taken and what followed (``TI_03`` or
``TI_04``), ``AR1`` dealt; refusals by gated road and clause; encounters by row and degree, and the carbon the
car took; threads sealed, settled, broken; cartons and rye used, cartons by source (bought, the weighbridge's
pay in kind); the ``clean_hands`` runs that took the retainer and what it cost; ``Z1``'s share of
``carrying_it``; stamina at or under 20 by share of turns; card coverage (the union, 22); the runs keeping a
counterfactual line (each card answered with another beat on offer captured and passed through
``counterfactuals.run_pass``, as ``run_turn`` does). ``bands(report)`` reads spec §10.2's rows.

    python scripts/simulate_case.py --policy all --seeds 40 --json --jobs 12
    python scripts/simulate.py --game the-long-con --policy drifter --seeds 2 --seed 5 --json

THE HARNESS'S CHOICES (each recorded; the first two ruled by the controller, v0.29.0 T9 fix round 1, as v0.28.0
T9's were): the guarded walk (``GUARD``: the fail-forward's policy, walking the harbour roads after Ruse let it
walk, keeps heat under 70 and standing over 25 first, so the frame's two unfired meter rules stay unfired); the
living routine walks home when the road home would leave it at stamina 25 or under (``STAMINA_PER_HOUR``); a
card answered ``not_yet`` is not pursued again for ``NOT_YET_HOURS`` (6); ``carrying_it`` answers ``D2``
``not_yet`` (a failed ``D2`` writes the frame) and ``C2`` ``ask_her_to_remember``; ``clean_hands``,
``fourth_page`` and ``the_frame_holds`` answer ``C2`` ``not_yet`` (it costs the standing their gates read). The
carbon row is judged on ``CARBON_ENDINGS`` only (the endings whose clauses read the carbon: ``sarns_arithmetic``'s
``his_page``, the ``proof`` of ``clean_hands`` and ``fourth_page``; controller ruling), every policy's figure
reported beside it (``encounters.carbon.all``, ``.without_carrying_it``); the pooled rows read ``BANDED`` (all
but the wanderer). ``row_policies()`` names each pooled row's policies.

MEASURED (v0.29.0 T9 and its fix round 1, seeds 0-39, cap 400; the root CHANGELOG has every table). No lever
kept: ``D1``'s heat +16 to +14 brought ``the_second_envelope``'s other share 17.5% to 15% but pushed
``clean_hands``' carbon 40% to 42.5%, out of the judged carbon row, so it was reverted. Rows missed, deferred
by data:
  other.clean_hands 25% (band 15% or less): the second car or the statement after the frame fills; the
      policy declines the retainer and works the weighbridge, so it walks the car's roads longest.
  other.the_second_envelope 17.5% (band 15%): `the_frame_holds`, the frame filled before its door.
  turns.fourth_page 22, turns.sarns_arithmetic 19 (band 25-100): the paths are short (days 2, in band).
  own.carrying_it 67.5% / other 32.5% (bands 70% / 15%): the car that takes the carbon writes the frame each
      failure, and a frame full again after ``TI_04`` deals ``AR1``.
  inquest.carrying_it 6 runs (band none): the fail-forward's slow walks reach day 15, its own ending.
  coverage 21 of 22: ``R1`` (standing 50 at the Ninth) is never dealt; the card-only walks deal it.
  hothead.interview 77.5% (band 80%+).
Met at the band's edge: encounters.carbon (``clean_hands`` 40%; ``fourth_page`` 25%, ``sarns_arithmetic``
22.5%) and other.sarns_arithmetic 15%. Met: every other row, the drifter's echoes in 100% of runs (the
counterfactual block is kept).

Version: v0.1.1 [2026-12-08] -- T9 fix round 1: the carbon row judged by its endings
"""

from __future__ import annotations

import argparse
import heapq
import json
import statistics
import sys
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable, Iterator, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SLUG = "the-long-con"
CAP = 400
WAIT_GIVE_UP_HOURS = 24
#: A card a policy answered ``not_yet`` is not pursued again for this many hours (a harness choice: §10.1's
#: "walks out and back" with a pause, so a policy whose writers include ``not_yet`` does not re-deal it at once).
NOT_YET_HOURS = 6.0

#: The fail-forward ending (spec §4.2) and its two doors (spec §4.3): deck id -> door name.
FAIL_FORWARD = "carrying_it"
FF_DOORS = {"z1_the_drawer_that_locks": "drawer", "z9_the_inquest": "inquest"}
#: The clauses a pursuit sets aside (spec §10.1).
PLACE_KEYS = ("at_location", "npc_here", "hour_between")
#: The living routine's marks (spec §10.1).
TIRED = 30
#: What a road costs in stamina an hour (the hours of `locations.yaml`, walked).
STAMINA_PER_HOUR = 5
SPENT = 15
LOW_STAMINA = 20
#: Heat at which the drifter hands a carton round (spec §10.1).
HOT = 55

OFFICE = "the_office"
HARBOUR = "harbour_road"
CADENZA = "cadenza_bar"
MIRADO = "club_mirado"
LEDGER = "the_ledger_offices"
PRECINCT = "precinct_steps"
HILL = "hillcrest"
DRYING = "the_drying_room"

PELL = "npc_pell"
CARBON = "weighbridge_carbon"
COAT = "the_dry_coat"
LAMP = "hand_lamp"
CARTON = "carton_of_cigarettes"
RYE = "bonded_rye"
#: The story's two shifts, the weighbridge first (spec §10.1).
JOBS = (("weighbridge_nights", HARBOUR), ("cadenza_door", CADENZA))
#: The car (spec §5.7): its failure takes the carbon.
CAR = "a_car_that_keeps_pace"
#: The interview's cards (spec §4.4).
INTERVIEW = "TI_01_the_small_room"
TI_02 = "TI_02_what_you_give_him"
TI_03 = "TI_03_the_statement"
TI_04 = "TI_04_he_lets_you_out"
AR1 = "AR1_the_car_is_parked"
D1 = "D1_the_cold_room"
#: Every road that touches the harbour (the car's, spec §5.7).
CAR_ROADS = {HARBOUR}


# ---------------------------------------------------------------------------
# Conditions read from the story
# ---------------------------------------------------------------------------


#: A condition that never holds (the grammar's empty ``any`` holds, as its empty ``all`` does).
_NEVER = {"max_day": -1}


def _strip(node: Any, keys: tuple[str, ...], positive: bool = True) -> Any:
    """``node`` with every clause keyed by one of ``keys`` set aside: true in a positive position (an empty
    ``all``), false under a ``none`` (``_NEVER``), so a set-aside clause never constrains the condition."""
    if isinstance(node, list):
        return [_strip(item, keys, positive) for item in node]
    if not isinstance(node, dict):
        return node
    if any(k in node for k in keys) and not any(k in node for k in ("all", "any", "none", "not")):
        return {"all": []} if positive else _NEVER
    if "any" in node and isinstance(node["any"], list) and node["any"] and all(
            isinstance(o, dict) and any(k in o for k in keys) and not any(k in o for k in ("all", "any", "none"))
            for o in node["any"]):
        # An `any` of places alone (`O1`, `D2`, `D3`: the office or Mirado) is set aside whole.
        return {"all": []} if positive else _NEVER
    out: dict[str, Any] = {}
    for key, value in node.items():
        if key in ("all", "any"):
            out[key] = _strip(value, keys, positive)
        elif key == "none":
            out[key] = _strip(value, keys, not positive)
        else:
            out[key] = value
    return out


def _top_clauses(when: Any) -> list[Any]:
    if isinstance(when, dict) and isinstance(when.get("all"), list):
        return list(when["all"])
    return [when] if when is not None else []


def places_of(when: Any) -> list[str]:
    """Every place a deck's ``when:`` deals at: its top-level ``at_location``, or each of an ``any`` of them."""
    out: list[str] = []
    for clause in _top_clauses(when):
        if not isinstance(clause, dict):
            continue
        if clause.get("at_location"):
            out.append(str(clause["at_location"]))
        elif isinstance(clause.get("any"), list):
            out += [str(o["at_location"]) for o in clause["any"] if isinstance(o, dict) and o.get("at_location")]
    return out


def _place_of(when: Any) -> str:
    got = places_of(when)
    return got[0] if got else ""


def _person_of(when: Any) -> str:
    for clause in _top_clauses(when):
        if isinstance(clause, dict) and clause.get("npc_here"):
            return str(clause["npc_here"])
    return ""


_DECKS: dict[str, tuple[str, Any]] = {}       # card id -> (deck id, deck)
_CARD_OF: dict[str, str] = {}                 # deck id -> card id


def _decks() -> dict[str, tuple[str, Any]]:
    from engine.content import deck as deck_module

    if not _DECKS:
        for deck_id in deck_module.deck_ids():
            deck = deck_module.load_deck(deck_id)
            for card in (deck.cards if deck is not None else []):
                _DECKS[card.id] = (deck_id, deck)
                _CARD_OF.setdefault(deck_id, card.id)
    return _DECKS


def card_of(deck_id: str) -> str:
    _decks()
    return _CARD_OF.get(deck_id, "")


def _holds(state: Any, condition: Any, ledger: Any = None) -> bool:
    from engine.game.quests import evaluate_condition

    return bool(evaluate_condition(state, condition, ledger=ledger))


def _spent(state: Any, deck_id: str) -> bool:
    from engine.content import director

    return bool(state.flags.get(director._played_flag(deck_id)))


def pending(state: Any) -> list[tuple[str, str]]:
    """Every deck not yet spent (a repeatable deck counts spent or re-armed: it deals again on the next visit)
    whose ``when:`` holds once its place, person and hour clauses are set aside (spec §10.1), with the deck's
    place (its first, for a deck dealt at two) or ``""``."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for _card_id, (deck_id, deck) in sorted(_decks().items()):
        if deck_id in seen or deck is None or deck.when is None:
            continue
        seen.add(deck_id)
        if _spent(state, deck_id) and not deck.repeatable:
            continue
        if _holds(state, _strip(deck.when, PLACE_KEYS)):
            out.append((deck_id, _place_of(deck.when)))
    return sorted(out)


_SCHEDULE: dict[str, Any] = {}


def hours_until(person: str, place: str, hour: float) -> float:
    """Hours from ``hour`` (of the day, fractional) until ``person``'s routine has them at ``place`` and
    available (``npc_schedules.yaml``); 0 when they are there now, 99 when never."""
    from engine.world import npc_sim

    if not _SCHEDULE:
        _SCHEDULE.update(npc_sim.load_npc_schedules().get("npcs") or {})
    cfg = _SCHEDULE.get(person) or {}
    whole = int(hour) % 24
    for k in range(25):
        slot = npc_sim._routine_slot(cfg, (whole + k) % 24)
        if slot and str(slot.get("location")) == place and slot.get("available", True) is not False:
            return 0.0 if k == 0 else k - (hour - int(hour))
    return 99.0


# ---------------------------------------------------------------------------
# What helps an ending: its clauses, read from the story (the Garden's `aims`)
# ---------------------------------------------------------------------------


@dataclass
class Aims:
    values: dict[str, float] = field(default_factory=dict)       # value or clock name -> direction weight
    flags: dict[str, float] = field(default_factory=dict)
    items: dict[str, float] = field(default_factory=dict)
    templates: dict[str, float] = field(default_factory=dict)    # thread template -> +wanted / -not


FLAG_WEIGHT = 10.0


def _walk_clause(node: Any, sign: float, aims: Aims) -> None:
    if isinstance(node, list):
        for item in node:
            _walk_clause(item, sign, aims)
        return
    if not isinstance(node, dict):
        return
    if "all" in node:
        _walk_clause(node["all"], sign, aims)
    if "any" in node:
        options = node["any"] if isinstance(node["any"], list) else [node["any"]]
        for option in options:
            _walk_clause(option, sign / max(len(options), 1), aims)
    if "none" in node:
        _walk_clause(node["none"], -sign, aims)
    for key in ("value", "clock"):
        value = node.get(key)
        if isinstance(value, dict) and value.get("name"):
            name = str(value["name"])
            if "min" in value:
                aims.values[name] = aims.values.get(name, 0.0) + sign / max(abs(float(value["min"])), 1.0)
            elif "max" in value:
                aims.values[name] = aims.values.get(name, 0.0) - sign / max(100.0 - float(value["max"]), 10.0)
    if node.get("flag"):
        aims.flags[str(node["flag"])] = aims.flags.get(str(node["flag"]), 0.0) + sign
    got = node.get("has_item")
    if got:
        item = str(got.get("id")) if isinstance(got, dict) else str(got)
        aims.items[item] = aims.items.get(item, 0.0) + sign
    thread = node.get("thread")
    if isinstance(thread, dict) and thread.get("template"):
        aims.templates[str(thread["template"])] = aims.templates.get(str(thread["template"]), 0.0) + sign


_AIMS: dict[str, Aims] = {}


def aims(ending_id: str) -> Aims:
    """``ending_id``'s clauses (``requires`` and ``completable``) as directions. Cached."""
    from engine.game import endings

    if ending_id not in _AIMS:
        body = endings.declared().get(ending_id) or {}
        found = Aims()
        _walk_clause(body.get("requires"), 1, found)
        _walk_clause(body.get("completable"), 1, found)
        _AIMS[ending_id] = found
    return _AIMS[ending_id]


def _beat(card_id: str, beat_id: str) -> dict[str, Any]:
    deck = _decks().get(card_id, ("", None))[1]
    for card in (deck.cards if deck is not None else []):
        if card.id == card_id:
            for beat in card.beats:
                if isinstance(beat, dict) and str(beat.get("id")) == beat_id:
                    return beat
    return {}


def _effects_of(beat: dict[str, Any], *, fail: bool = False) -> list[dict[str, Any]]:
    """A beat's effects and its gate's ``on_pass`` (and ``on_fail`` too, when ``fail``)."""
    out = [e for e in beat.get("effects") or [] if isinstance(e, dict)]
    gate = beat.get("gate")
    if isinstance(gate, dict):
        out += [e for e in (gate.get("on_pass") or {}).get("effects") or [] if isinstance(e, dict)]
        if fail:
            out += [e for e in (gate.get("on_fail") or {}).get("effects") or [] if isinstance(e, dict)]
    return out


def help_score(effects: list[dict[str, Any]], want: Aims) -> float:
    """How far a set of effects moves an ending's clauses its way (positive) or away (negative)."""
    from engine.game import threads

    score = 0.0
    for effect in effects:
        kind = str(effect.get("type") or "")
        if kind == "value" and str(effect.get("name")) in want.values:
            score += float(effect.get("delta") or 0) * want.values[str(effect["name"])]
        elif kind == "flag" and str(effect.get("flag")) in want.flags:
            score += FLAG_WEIGHT * want.flags[str(effect["flag"])] * (1.0 if effect.get("value", True) else -1.0)
        elif kind == "item" and str(effect.get("item_id")) in want.items:
            score += FLAG_WEIGHT * want.items[str(effect["item_id"])]
        elif kind == "remove_item" and str(effect.get("item_id")) in want.items:
            score -= FLAG_WEIGHT * want.items[str(effect["item_id"])]
        elif kind == "thread" and str(effect.get("op")) == "seal":
            template = str(effect.get("template") or "")
            body = threads.templates().get(template) or {}
            score += FLAG_WEIGHT * want.templates.get(template, 0.0)
            score += help_score([e for e in body.get("on_seal") or [] if isinstance(e, dict)], want)
    return score


def has_check(beat: dict[str, Any]) -> bool:
    gate = beat.get("gate")
    return isinstance(gate, dict) and isinstance(gate.get("check"), dict)


def pays(beat: dict[str, Any]) -> bool:
    """A beat that spends money (Pell's price)."""
    return any(e.get("type") == "gold" and float(e.get("delta") or 0) < 0 for e in _effects_of(beat))


# ---------------------------------------------------------------------------
# The policies
# ---------------------------------------------------------------------------


@dataclass
class Goal:
    """One step of an ending's path (spec §4.6): ``kind`` and its ``arg``, done when ``done`` holds."""

    kind: str          # card | buy | cool | vouch | earn | legs | visit
    arg: Any
    done: Any


@dataclass
class Policy:
    name: str
    target: str                                                  # an ending id, or "" (drifter, hothead, wanderer)
    prefer: dict[str, list[str]] = field(default_factory=dict)   # card id -> beat ids, best first
    goals: list[Goal] = field(default_factory=list)              # the path, in order
    book: bool = True                                            # presses the book's `use` (cartons, rye)


OBIT = {"flag": "nf_read_the_obituary"}
TAILOR = {"flag": "nf_sonia_named_the_tailor"}
MANIFEST = {"flag": "nf_saw_the_manifest"}
OPENED = {"flag": "nf_opened_the_cold_room"}
HYPHEN = {"flag": "nf_hyphen_named"}
SISTER = {"any": [HYPHEN, {"flag": "nf_named_the_sister"}]}
REPORTED = {"flag": "reported_to_her"}
CLOSED = {"flag": "the_case_closed"}
RETAINER = {"thread": {"template": "the_retainer", "status": ""}}
MARKER = {"thread": {"template": "sarns_marker", "status": ""}}
LIT = {"any": [{"has_item": LAMP}, OPENED]}
INTERVIEWED = {"flag": "ti_small_room_done"}
#: The guarded walk's margins: the frame's `frame_from_burning` (heat 75) and `frame_from_no_friends`
#: (standing 20) rules, five short.
GUARD, GUARD_HEAT, GUARD_STANDING = "guard", 70.0, 25.0
NO_EVIDENCE = {"none": [{"has_item": COAT}, {"has_item": CARBON}]}


def card(card_id: str, done: Any) -> Goal:
    return Goal("card", card_id, done)


def _spine(*, laugh: str = "make_her_laugh", morgue: str = "trade_for_it") -> dict[str, list[str]]:
    return {"L1_the_morgue": [morgue], "C1_who_dresses_a_man": [laugh]}


#: ending -> the beats its policy prefers (spec §4.6's per-ending table; tests/long_con_walks.py's WRITERS).
WRITERS: dict[str, dict[str, list[str]]] = {
    "clean_hands": {"O1_the_retainer": ["not_yet"], **_spine(), "H1_pells_price": ["pay_him"],
                    "H2_over_sarns_shoulder": ["not_yet"], "D2_the_hyphen": ["ask_about_the_hyphen"],
                    "S1_sarns_table": ["not_yet"], "C2_an_alibi": ["not_yet"], TI_02: ["TI_02_her_name"],
                    "X1_a_public_corridor": ["put_it_in_his_hands"]},
    "fourth_page": {"O1_the_retainer": ["take_her_money"], **_spine(), "H1_pells_price": ["pay_him"],
                    "H2_over_sarns_shoulder": ["not_yet"], "S1_sarns_table": ["not_yet"],
                    "D3_the_report": ["not_yet"], "C2_an_alibi": ["not_yet"],
                    "X2_the_fourth_page": ["give_her_the_story"]},
    "sarns_arithmetic": {"O1_the_retainer": ["take_her_money"], **_spine(), "H1_pells_price": ["pay_him"],
                         "H2_over_sarns_shoulder": ["not_yet"], "S1_sarns_table": ["take_his_money"],
                         "X3_sarns_arithmetic": ["sell_him_his_page"]},
    "the_second_envelope": {"O1_the_retainer": ["take_her_money"],
                            **_spine(laugh="spend_a_favour", morgue="read_it_yourself"),
                            "H2_over_sarns_shoulder": ["read_it_over_his_shoulder"], "H1_pells_price": ["pay_him"],
                            "D3_the_report": ["tell_her"], "S1_sarns_table": ["not_yet"],
                            "X4_the_second_envelope": ["give_her_the_coat"]},
    "the_frame_holds": {"O1_the_retainer": ["take_her_money"], **_spine(),
                        "H2_over_sarns_shoulder": ["read_it_over_his_shoulder"], "H1_pells_price": ["not_yet"],
                        "D3_the_report": ["tell_her"], "S1_sarns_table": ["not_yet"],
                        "C2_an_alibi": ["not_yet"], TI_02: ["TI_02_where_you_were"]},
    "carrying_it": {"O1_the_retainer": ["take_her_money"], **_spine(),
                    "H2_over_sarns_shoulder": ["read_it_over_his_shoulder"], "H1_pells_price": ["not_yet"],
                    "D3_the_report": ["tell_her"], "S1_sarns_table": ["not_yet"], "D2_the_hyphen": ["not_yet"],
                    "C2_an_alibi": ["ask_her_to_remember"], TI_02: ["TI_02_the_coat"]},
}

#: Plan decision 14: each named policy's archetype (``drifter`` and ``wanderer`` draw theirs).
ARCHETYPE_OF: dict[str, str] = {
    "clean_hands": "fixer", "the_second_envelope": "fixer", "sarns_arithmetic": "fixer",
    "fourth_page": "gumshoe", "the_frame_holds": "gumshoe", "carrying_it": "gumshoe", "hothead": "gumshoe",
}
ARCHETYPES = ("gumshoe", "fixer")


def _goals(ending: str) -> list[Goal]:
    """``ending``'s path (spec §4.6) as goals, in the order the card-only walks take it."""
    from engine.game import endings

    body = endings.declared().get(ending) or {}
    clauses = {str(c.get("id")): c for c in endings._clause_list(body.get("requires")) if isinstance(c, dict)}

    def bound(cid: str, key: str) -> float:
        return float(((clauses.get(cid) or {}).get("value") or {}).get(key, 0))

    spine_head = [card("L1_the_morgue", OBIT), card("C1_who_dresses_a_man", TAILOR)]
    # Pell's price (`pay_him`'s gold) and the lamp's, so the harbour is paid for in one trip.
    fee = -sum(int(e.get("delta", 0)) for e in _effects_of(_beat("H1_pells_price", "pay_him"))
               if e.get("type") == "gold") + 8
    harbour = [Goal("earn", fee, {"any": [{"min_gold": fee}, MANIFEST]}),
               card("H1_pells_price", MANIFEST)]
    cold = [Goal("buy", LAMP, LIT), card(D1, OPENED)]
    if ending == "clean_hands":
        return [*spine_head, card("D2_the_hyphen", HYPHEN), *harbour, *cold,
                Goal("cool", bound("quiet", "max"), {"value": {"name": "heat", "max": bound("quiet", "max")}}),
                Goal("vouch", bound("vouched", "min"), {"value": {"name": "standing", "min": bound("vouched", "min")}}),
                card("X1_a_public_corridor", _NEVER)]
    if ending == "fourth_page":
        return [card("O1_the_retainer", RETAINER), *spine_head, *harbour, *cold,
                Goal("cool", bound("not_burned", "max"),
                     {"value": {"name": "heat", "max": bound("not_burned", "max")}}),
                Goal("vouch", bound("printable", "min"),
                     {"value": {"name": "standing", "min": bound("printable", "min")}}),
                card("X2_the_fourth_page", _NEVER)]
    if ending == "sarns_arithmetic":
        return [card("O1_the_retainer", RETAINER), *spine_head, *harbour, *cold,
                card("S1_sarns_table", MARKER), card("X3_sarns_arithmetic", _NEVER)]
    if ending == "the_second_envelope":
        return [card("O1_the_retainer", RETAINER), *spine_head,
                card("H2_over_sarns_shoulder", MANIFEST), card("D3_the_report", REPORTED), *cold,
                card("X4_the_second_envelope", _NEVER)]
    if ending == "the_frame_holds":
        return [card("O1_the_retainer", RETAINER), *spine_head,
                card("H2_over_sarns_shoulder", MANIFEST), card("D3_the_report", REPORTED), *cold,
                Goal("legs", "", _NEVER)]
    if ending == "carrying_it":
        return [card("O1_the_retainer", RETAINER), *spine_head,
                card("H2_over_sarns_shoulder", MANIFEST), card("D3_the_report", REPORTED), *cold,
                Goal("legs", "", INTERVIEWED), Goal("legs", GUARD, {"none": [{"has_item": CARBON}]}),
                Goal("visit", OFFICE, _NEVER)]
    raise KeyError(ending)


DRIFTER, HOTHEAD, WANDERER = "drifter", "hothead", "wanderer"
UNIFORM = (DRIFTER, HOTHEAD, WANDERER)
ENDINGS = ("clean_hands", "fourth_page", "sarns_arithmetic", "the_second_envelope", "the_frame_holds",
           "carrying_it")


def _policies() -> dict[str, Policy]:
    out: dict[str, Policy] = {}
    for ending in ENDINGS:
        out[ending] = Policy(ending, ending, dict(WRITERS[ending]), [], True)
    out[DRIFTER] = Policy(DRIFTER, "", {}, [], True)
    out[HOTHEAD] = Policy(HOTHEAD, "", {}, [], False)
    out[WANDERER] = Policy(WANDERER, "", {}, [], False)
    return out


POLICIES: dict[str, Policy] = _policies()


# ---------------------------------------------------------------------------
# One run
# ---------------------------------------------------------------------------


@dataclass
class RunReport:
    policy: str
    seed: int
    archetype: str = ""
    ending: str = ""
    door: str = ""                                                     # "<deck>/<beat>"
    turns: int = 0
    days: int = 0
    waits: list[tuple[str, float]] = field(default_factory=list)       # (card id, hours) per pursuit
    gave_up: list[str] = field(default_factory=list)                    # cards waited on past 24 h
    at_cold_room: dict[str, float] = field(default_factory=dict)        # heat, standing, the_frame after D1
    at_lock: dict[str, float] = field(default_factory=dict)
    interview: bool = False
    ti_02: str = ""
    after_ti_02: str = ""                                               # TI_03 / TI_04
    ar1: bool = False
    refusals: dict[str, int] = field(default_factory=dict)              # "<from>><to>:<clause>" -> count
    legs: int = 0
    encounters: dict[str, int] = field(default_factory=dict)            # row -> scenes opened
    rounds: dict[str, int] = field(default_factory=dict)                # "<row>/<degree>" -> rounds
    carbon_taken: int = 0
    threads: dict[str, dict[str, int]] = field(default_factory=dict)    # template -> {sealed, settled, broken}
    cartons_used: int = 0
    rye_used: int = 0
    cartons_bought: int = 0
    cartons_in_kind: int = 0
    shifts: dict[str, int] = field(default_factory=dict)                # job -> shifts worked
    low_stamina_turns: int = 0
    cards: list[str] = field(default_factory=list)
    counterfactual_lines: int = 0
    max_day: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def archetype_for(policy: Policy, seed: int) -> str:
    """Plan decision 14: the named archetype, or one drawn on ``case.archetype.<name>`` for the drifter and the
    wanderer (from a probe state of the same seed, so the draw replays)."""
    if policy.name in ARCHETYPE_OF:
        return ARCHETYPE_OF[policy.name]
    from engine.game.procgen import new_game_state
    from engine.game.rng import world_rng

    probe = new_game_state(seed=seed)
    return ARCHETYPES[world_rng(probe, f"case.archetype.{policy.name}").randrange(len(ARCHETYPES))]


class _Run:
    """One run of one policy on one seed."""

    def __init__(self, policy: Policy, seed: int, cap: int, echoes: bool) -> None:
        from engine.game.procgen import new_game_state
        from engine.memory.ledger import StoryLedger

        self.policy, self.cap, self.echoes = policy, cap, echoes
        archetype = archetype_for(policy, seed)
        self.state = new_game_state(seed=seed, archetype=archetype)
        self.ledger = StoryLedger()
        self.rep = RunReport(policy=policy.name, seed=seed, archetype=archetype)
        self.stream = f"case.policy.{policy.name}"
        self.goals = _goals(policy.target) if policy.target else []
        self.target: Optional[tuple[str, str]] = None      # (card id or "vendor:/job:" key, place)
        self.arrived_at: Optional[float] = None
        self.blocked: dict[str, float] = {}
        self.waited_out = ""
        self.last_ti = ""

    # -- reading ------------------------------------------------------------------------------------

    def rng(self) -> Any:
        from engine.game.rng import world_rng

        return world_rng(self.state, self.stream)

    def holds(self, condition: Any) -> bool:
        return _holds(self.state, condition, self.ledger)

    def value(self, name: str) -> float:
        from engine.state.active import store_for

        return float(store_for(self.state).get(name))

    def snapshot(self) -> dict[str, float]:
        return {n: self.value(n) for n in ("heat", "standing", "the_frame")}

    def gold(self) -> int:
        return int(self.state.stats.gold)

    def hours(self) -> float:
        return float(self.state.world_clock_hours)

    def hour(self) -> float:
        return self.hours() % 24

    def qty(self, item: str) -> int:
        from engine.game import inventory

        return int(inventory.quantity(self.state, item))

    def locked(self) -> bool:
        from engine.game import endings

        return endings.locked(self.state) != endings.NONE_ID

    def done(self) -> bool:
        return self.locked() or bool(self.state.ended) or self.rep.turns >= self.cap

    # -- the engine's verbs ---------------------------------------------------------------------------

    def intent(self, intent: dict[str, Any], *, overlay: bool = False) -> dict[str, Any]:
        from engine.agents.tool_dispatcher import execute_intent
        from engine.game.engine import GameEngine, active_engine

        engine = GameEngine(self.state)
        with active_engine(engine):
            receipts = execute_intent(intent, engine, overlay=overlay)
        return receipts[0] if receipts else {}

    def offered(self, action: str) -> list[str]:
        from engine.game import intents

        builder = {"travel": intents._travel, "work": intents._work}.get(action)
        if builder is not None and not intents._card_open(self.state) and not intents._scene_open(self.state):
            verb = builder(self.state)
        else:
            verb = next((v for v in intents.legal_intents(self.state) if v.action == action), None)
        return [t for t, _ in verb.options] if verb is not None else []

    def overlay_rows(self, action: str) -> list[str]:
        from engine.game import intents, trade

        if action in ("buy", "sell") and not trade.vendors_at(self.state.location_id, state=self.state):
            return []
        try:
            return [str(row[0]) for row in intents._OVERLAY_ROWS[action](self.state)]
        except Exception:  # noqa: BLE001 -- as overlay_targets: one verb's rows never cost the turn
            return []

    def tick(self) -> None:
        self.rep.turns += 1
        if self.state.stats.stamina <= LOW_STAMINA:
            self.rep.low_stamina_turns += 1
        self.rep.max_day = max(self.rep.max_day, int(self.state.world_day))

    # -- the turn -------------------------------------------------------------------------------------

    def quests(self) -> None:
        from engine.game.quests import QuestEngine

        QuestEngine.evaluate(self.state, self.ledger)

    def deal(self) -> None:
        from engine.content import director

        director.ensure_scene(self.state, ledger=self.ledger)

    def answer_card(self) -> None:
        from engine.content import director
        from engine.game import counterfactuals, fork

        current = director.current_card(self.state)
        assert current is not None
        offered = [row["id"] for row in director.options(self.state)]
        chosen = self.choose(current.id, offered)
        intent = {"action": "card", "target": chosen}
        shim = pre = None
        if self.echoes and len(offered) > 1:
            shim = SimpleNamespace(engine=SimpleNamespace(state=self.state), ledger=self.ledger,
                                   last_turn={"choices": [{"intent": {"action": "card", "target": b}}
                                                          for b in offered]})
            if counterfactuals.wanted(shim, intent):
                pre = fork.capture(self.state, self.ledger)
        locked_before = self.locked()
        receipt = director.resolve(self.state, chosen=chosen, ledger=self.ledger)
        assert receipt.get("ok"), (current.id, chosen, receipt)
        self.rep.cards.append(current.id)
        self.note_card(current.id, chosen)
        if self.target and self.target[0] == current.id:
            self.rep.waits.append((current.id, round(self.hours() - (self.arrived_at or self.hours()), 2)))
            self.target, self.arrived_at = None, None
        if chosen == "not_yet":
            self.waited_out = current.id
            self.blocked[current.id] = self.hours() + NOT_YET_HOURS
        if not locked_before and self.locked():
            self.rep.door = f"{_decks()[current.id][0]}/{chosen}"
        self.tick()
        if pre is not None and counterfactuals.run_pass(shim, pre, intent, [], receipts=None) is not None:
            self.rep.counterfactual_lines += 1

    def note_card(self, card_id: str, chosen: str) -> None:
        if card_id == D1:
            self.rep.at_cold_room = self.snapshot()
        elif card_id == INTERVIEW:
            self.rep.interview = True
        elif card_id == TI_02:
            self.rep.ti_02 = chosen
        elif card_id in (TI_03, TI_04) and not self.rep.after_ti_02:
            self.rep.after_ti_02 = card_id
        elif card_id == AR1:
            self.rep.ar1 = True

    def choose(self, card_id: str, offered: list[str]) -> str:
        """The beat: a writer by name, else the best for the ending's clauses, else uniform among ties."""
        if len(offered) == 1:
            return offered[0]
        name = self.policy.name
        if name in (DRIFTER, WANDERER):
            return offered[self.rng().randrange(len(offered))]
        if name == HOTHEAD:
            beats = {b: _beat(card_id, b) for b in offered}
            checks = [b for b in offered if has_check(beats[b])]
            pool = checks or [b for b in offered if not pays(beats[b])] or offered
            return pool[self.rng().randrange(len(pool))]
        for beat in self.policy.prefer.get(card_id, []):
            if beat in offered:
                return beat
        want = aims(self.policy.target)
        scores = [help_score(_effects_of(_beat(card_id, b)), want) for b in offered]
        best = max(scores)
        top = [b for b, s in zip(offered, scores) if s >= best - 1e-9]
        return top[self.rng().randrange(len(top))]

    def answer_encounter(self) -> None:
        """One round: an approach drawn uniformly (every policy answers the road uniformly)."""
        offered = self.offered("encounter")
        if not offered:
            return
        row = str(self.state.encounter.get("id") or "")
        carbon = self.qty(CARBON)
        pick = offered[self.rng().randrange(len(offered))]
        receipt = self.intent({"action": "encounter", "target": pick})
        degree = str((receipt.get("result") or {}).get("degree") or "?")
        key = f"{row}/{degree}"
        self.rep.rounds[key] = self.rep.rounds.get(key, 0) + 1
        if row == CAR and carbon and self.qty(CARBON) < carbon:
            self.rep.carbon_taken += 1
        self.tick()

    # -- moving ---------------------------------------------------------------------------------------

    def _edge_hours(self, a: str, b: str) -> float:
        from engine.game.locations import get_edge

        edge = get_edge(a, b) or {}
        return float(edge.get("hours", 1) or 0) + float(edge.get("minutes", 0) or 0) / 60.0 or 1.0

    def route(self, goal: str, *, gated: bool = True) -> Optional[list[str]]:
        """The fewest hours from here to ``goal`` over known places, through open roads (``gated``) or any."""
        from engine.game.locations import get_edge, is_known, neighbours, road_refusal

        start = self.state.location_id
        if start == goal:
            return []
        frontier = [(0.0, start, [start])]
        seen: set[str] = set()
        while frontier:
            cost, here, path = heapq.heappop(frontier)
            if here in seen:
                continue
            seen.add(here)
            if here == goal:
                return path[1:]
            for there in sorted(neighbours(here)):
                if there in seen or get_edge(here, there) is None:
                    continue
                if not is_known(self.state, there):
                    continue
                if gated and road_refusal(self.state, here, there):
                    continue
                heapq.heappush(frontier, (cost + self._edge_hours(here, there), there, path + [there]))
        return None

    def route_hours(self, goal: str) -> Optional[float]:
        steps = self.route(goal)
        if steps is None:
            return None
        return sum(self._edge_hours(a, b) for a, b in zip([self.state.location_id, *steps], steps))

    def failing_clauses(self, a: str, b: str) -> list[dict[str, Any]]:
        from engine.game.locations import get_edge

        requires = (get_edge(a, b) or {}).get("requires")
        clauses = requires.get("all") if isinstance(requires, dict) and "all" in requires else [requires]
        return [c for c in clauses or [] if isinstance(c, dict) and not self.holds(c)]

    def toward(self, goal: str) -> bool:
        """One leg toward ``goal``. A road closed by an item is opened by buying it (the lamp); False when no
        open road leads there and none can be opened."""
        steps = self.route(goal)
        if steps is None:
            ideal = self.route(goal, gated=False)
            if not ideal:
                return False
            # The closed leg on the ideal way.
            path = [self.state.location_id, *ideal]
            for a, b in zip(path, path[1:]):
                failing = self.failing_clauses(a, b)
                if not failing:
                    continue
                for clause in failing:
                    key = f"{a}>{b}:{clause.get('id') or 'default'}"
                    self.rep.refusals[key] = self.rep.refusals.get(key, 0) + 1
                items = [str(c["has_item"]) for c in failing if isinstance(c.get("has_item"), str)]
                if items and len(items) == len(failing) and self.policy.name != WANDERER:
                    return self.buy(items[0])
                return False
            return False
        if not steps:
            return True
        self.step(steps[0])
        return True

    def step(self, there: str) -> None:
        from engine.game import encounter

        before = self.state.location_id
        self.intent({"action": "travel", "target": there})
        if self.state.location_id != before:
            self.rep.legs += 1
            if encounter.active(self.state):
                row = str(self.state.encounter.get("id") or "")
                self.rep.encounters[row] = self.rep.encounters.get(row, 0) + 1
        self.waited_out = ""
        self.tick()

    def rest(self, kind: str = "rest_short") -> None:
        self.intent({"action": "rest", "target": kind})
        self.tick()

    def step_out(self) -> None:
        """Out to the nearest open neighbour and back ("once a visit")."""
        roads = self.offered("travel")
        if roads:
            self.step(sorted(roads, key=lambda r: (self._edge_hours(self.state.location_id, r), r))[0])
        else:
            self.rest()

    # -- the living routine ---------------------------------------------------------------------------

    def living(self) -> bool:
        """The shared upkeep (spec §10.1). True when it spent the turn."""
        stamina = self.state.stats.stamina
        # Tired: under TIRED, or too low to walk home and arrive over LOW_STAMINA + 5 (a leg costs
        # STAMINA_PER_HOUR an hour), so the walk home is not the turns spent at stamina 20 or under.
        home = 0.0 if self.state.location_id == OFFICE else (self.route_hours(OFFICE) or 0.0)
        if stamina < TIRED or stamina - STAMINA_PER_HOUR * home <= LOW_STAMINA + 5:
            if self.state.location_id == OFFICE:
                self.rest("sleep_bed")
                return True
            if stamina < SPENT or self.route(OFFICE) is None:
                self.rest("rest_short")
                return True
            return self.toward(OFFICE)
        if self.policy.name == DRIFTER and self.value("heat") >= HOT and self.qty(CARTON):
            self.use(CARTON)
            return True
        return False

    def use(self, item: str) -> None:
        self.intent({"action": "use", "target": item}, overlay=True)
        if item == CARTON:
            self.rep.cartons_used += 1
        elif item == RYE:
            self.rep.rye_used += 1
        self.tick()

    def work(self, job_id: str) -> None:
        cartons = self.qty(CARTON)
        self.intent({"action": "work", "target": job_id})
        self.rep.shifts[job_id] = self.rep.shifts.get(job_id, 0) + 1
        self.rep.cartons_in_kind += max(0, self.qty(CARTON) - cartons)
        self.tick()

    def earn(self) -> bool:
        """A shift: the weighbridge, else the Cadenza's door, each once a day (walking to it, waiting there for
        its hours). False when both are spent for the day."""
        from engine.game import economy

        for job_id, place in JOBS:
            if economy.shifts_worked(self.state, job_id) >= 1 or economy.shifts_worked(self.state) >= 2:
                continue
            if self.state.location_id != place:
                if self.route(place) is None:
                    continue
                return self.toward(place)
            if job_id in self.offered("work"):
                self.work(job_id)
                return True
            return self.pursue(f"job:{job_id}", [place], "")
        return False

    def price(self, item: str) -> int:
        from engine.game import trade

        return int(trade.quote(self.state, PELL, item).get("total") or 0)

    def buy(self, item: str, qty: int = 1) -> bool:
        """``qty`` of ``item`` from Pell (the harbour, 18-03), earned for first when the purse is short."""
        from engine.game import trade

        place = trade.vendor_location(PELL)
        cost = self.price(item) * qty
        if cost and self.gold() < cost:
            return self.earn() or self.idle_rest()
        if self.state.location_id != place:
            return self.toward(place) if self.route(place) is not None else False
        row = f"{PELL}/{item}"
        if row in self.overlay_rows("buy"):
            for _ in range(qty):
                receipt = self.intent({"action": "buy", "target": row}, overlay=True)
                if item == CARTON and receipt.get("success"):
                    self.rep.cartons_bought += 1
            self.tick()
            return True
        return self.pursue(f"vendor:{PELL}", [place], "", person=PELL)

    def idle_rest(self) -> bool:
        """Nothing to do until a new day: the night (the cot at the office, a short rest elsewhere)."""
        hour = int(self.hour())
        if (hour >= 20 or hour < 6) and self.state.location_id != OFFICE and self.route(OFFICE) is not None:
            return self.toward(OFFICE)
        self.rest("sleep_bed" if self.state.location_id == OFFICE and (hour >= 20 or hour < 6) else "rest_short")
        return True

    def cool(self, ceiling: float) -> bool:
        """Cartons handed round (heat -4 each) until heat is at ``ceiling``: carried ones first, then bought."""
        if self.value("heat") <= ceiling:
            return False
        if self.qty(CARTON):
            self.use(CARTON)
            return True
        need = int(-(-(self.value("heat") - ceiling) // 4))
        return self.buy(CARTON, max(1, min(need, self.gold() // max(self.price(CARTON), 1) or 1)))

    def vouch(self, floor: float) -> bool:
        if self.value("standing") >= floor:
            return False
        if self.qty(RYE):
            self.use(RYE)
            return True
        return self.buy(RYE)

    # -- the pursuit ----------------------------------------------------------------------------------

    def choose_place(self, places: list[str], person: str) -> Optional[str]:
        """The place where ``person`` will be soonest, the road there included (the first, without one)."""
        here = self.state.location_id
        best: Optional[tuple[float, int, str]] = None
        for rank, place in enumerate(places):
            travel = 0.0 if place == here else self.route_hours(place)
            if travel is None:
                continue
            wait = hours_until(person, place, (self.hours() + travel) % 24) if person else 0.0
            cand = (travel + wait, rank, place)
            if best is None or cand < best:
                best = cand
        return best[2] if best else None

    def pursue(self, key: str, places: list[str], deck_id: str, *, person: str = "") -> bool:
        """One action toward ``key``: a leg, or a wait at its place. False when it cannot be reached."""
        here = self.state.location_id
        place = self.choose_place(places, person) if places else ""
        if places and place is None:
            # No open road: the first place's closed leg is counted (and an item it asks for bought).
            return self.toward(places[0])
        if place and here != place:
            self.arrived_at = None
            if self.waited_out and self.waited_out == key:
                self.waited_out = ""
            return self.toward(place)
        if self.target is None or self.target[0] != key:
            self.target = (key, place or "")
            self.arrived_at = self.hours()
        if self.arrived_at is None:
            self.arrived_at = self.hours()
        if deck_id and _spent(self.state, deck_id):
            # Answered not_yet on this visit: out and back in.
            self.step_out()
            return True
        if self.hours() - self.arrived_at >= WAIT_GIVE_UP_HOURS:
            self.rep.gave_up.append(key)
            self.blocked[key] = self.hours() + WAIT_GIVE_UP_HOURS
            self.target, self.arrived_at = None, None
            return False
        self.rest("rest_short")
        return True

    def pursue_card(self, card_id: str) -> bool:
        deck_id, deck = _decks()[card_id]
        return self.pursue(card_id, places_of(deck.when), deck_id, person=_person_of(deck.when))

    def pool(self) -> list[tuple[str, str]]:
        """(card id, deck id) over the pending decks not blocked."""
        now = self.hours()
        rows = [(card_of(d), d) for d, _p in pending(self.state)]
        return [r for r in rows if r[0] and self.blocked.get(r[0], -1.0) <= now]

    def free_action(self) -> None:
        """Nothing pending: uniform over the verbs (work, rest, buy, use, travel), each with its first offered
        target, a road drawn uniformly (spec §10.1)."""
        options: list[tuple[str, str]] = [("rest", "rest_short")]
        options += [("work", j) for j in self.offered("work")[:1]]
        if self.policy.book:
            options += [("buy", b) for b in self.overlay_rows("buy")[:1]]
            options += [("use", u) for u in self.overlay_rows("use")[:1]]
        roads = self.offered("travel")
        if roads:
            options.append(("travel", roads[self.rng().randrange(len(roads))]))
        action, target = options[self.rng().randrange(len(options))]
        if action == "work":
            self.work(target)
        elif action == "buy":
            receipt = self.intent({"action": "buy", "target": target}, overlay=True)
            if target.endswith(f"/{CARTON}") and receipt.get("success"):
                self.rep.cartons_bought += 1
            self.tick()
        elif action == "use":
            self.use(target)
        elif action == "travel":
            self.step(target)
        else:
            self.rest(target)

    def uniform_pursuit(self) -> None:
        """The drifter's and the hothead's: a target drawn from the pending cards, pursued until dealt, given
        up or no longer pending."""
        pool = self.pool()
        keys = {k for k, _d in pool}
        if self.target is not None and self.target[0] not in keys:
            self.target, self.arrived_at = None, None
        if self.target is None and pool:
            key, _deck = pool[self.rng().randrange(len(pool))]
            self.target = (key, "")
            self.arrived_at = None
        if self.target is not None:
            key = self.target[0]
            if self.pursue_card(key):
                return
            self.blocked[key] = self.hours() + WAIT_GIVE_UP_HOURS
            self.target, self.arrived_at = None, None
        self.free_action()

    def wander(self) -> None:
        roads = self.offered("travel")
        if roads:
            self.step(roads[self.rng().randrange(len(roads))])
        else:
            self.rest()

    # -- the goals (an ending's path) -------------------------------------------------------------------

    def goal_action(self) -> bool:
        """The first goal not done that can be acted on now, acted on. False when none can."""
        for goal in self.goals:
            if self.holds(goal.done):
                continue
            if self.act(goal):
                return True
        return False

    def act(self, goal: Goal) -> bool:
        kind, arg = goal.kind, goal.arg
        if kind == "card":
            if self.blocked.get(arg, -1.0) > self.hours():
                return False
            deck_id = _decks()[arg][0]
            if any(d == deck_id for d, _p in pending(self.state)):
                return self.pursue_card(arg)
            return False
        if kind == "buy":
            return self.buy(str(arg))
        if kind == "earn":
            return self.gold() < int(arg) and (self.earn() or self.idle_rest())
        if kind == "cool":
            return self.cool(float(arg))
        if kind == "vouch":
            return self.vouch(float(arg))
        if kind == "legs":
            # The harbour roads (the car's), up to the Cadenza and back. A guarded walk (the fail-forward's,
            # after Ruse let it walk) keeps the frame's two unfired meter rules unfired first: heat under 75
            # (cartons) and standing over 20 (rye), or the frame fills again and the second car comes.
            if arg == GUARD:
                if self.value("heat") >= GUARD_HEAT and self.cool(GUARD_HEAT - 5):
                    return True
                if self.value("standing") <= GUARD_STANDING and self.vouch(GUARD_STANDING + 1):
                    return True
            if self.state.location_id == HARBOUR:
                self.step(CADENZA)
                return True
            return self.toward(HARBOUR) or self.idle_rest()
        if kind == "visit":
            if self.state.location_id == arg:
                return False
            return self.toward(str(arg))
        return False

    # -- the whole run ---------------------------------------------------------------------------------

    def play(self) -> None:
        from engine.content import director
        from engine.game import encounter

        while not self.done():
            if encounter.active(self.state):
                self.answer_encounter()
                continue
            self.quests()
            self.deal()
            if director.active(self.state):
                self.answer_card()
                self.quests()
                continue
            if self.done():
                break
            if self.living():
                continue
            name = self.policy.name
            if name == WANDERER:
                self.wander()
            elif self.goals:
                if not self.goal_action():
                    self.idle_rest()
            else:
                self.uniform_pursuit()


def run(policy: Policy, seed: int, *, cap: int = CAP, echoes: Optional[bool] = None) -> RunReport:
    """One run: a new game at 15:00 in the office, then turns until a lock or the cap."""
    from engine.game import endings, threads

    _ensure_active()
    with _steady_items():
        one = _Run(policy, seed, cap, True if echoes is None else echoes)
        one.play()
    state, rep = one.state, one.rep
    locked = endings.locked(state)
    rep.ending = "" if locked == endings.NONE_ID else locked
    rep.days = int(state.world_day)
    rep.at_lock = one.snapshot()
    for thread in state.threads:
        row = rep.threads.setdefault(str(thread.get("template")), {})
        row["sealed"] = row.get("sealed", 0) + 1
        status = str(thread.get("status") or "")
        status = {threads.STATUS_DISCHARGED: "settled", threads.STATUS_BROKEN: "broken"}.get(status, status)
        row[status] = row.get(status, 0) + 1
    return rep


def _ensure_active() -> None:
    from engine.games import registry

    try:
        if registry.active_slug() == SLUG:
            return
    except Exception:  # noqa: BLE001 -- nothing active yet
        pass
    _DECKS.clear()
    _CARD_OF.clear()
    _AIMS.clear()
    _SCHEDULE.clear()
    registry.activate(SLUG)


@contextmanager
def _steady_items() -> Iterator[None]:
    """For the length of a run (or a report): the item files' fingerprint read once per directory (as
    scripts/simulate_crossing.py's: a measurement edits no content; the engine's function is put back)."""
    from engine.game import inventory

    if getattr(inventory._fingerprint, "_case_steady", False):
        yield
        return
    original = inventory._fingerprint
    memo: dict[str, Any] = {}

    def steady(directory: Path) -> Any:
        key = str(directory)
        if key not in memo:
            memo[key] = original(directory)
        return memo[key]

    steady._case_steady = True  # type: ignore[attr-defined]
    inventory._fingerprint = steady  # type: ignore[assignment]
    try:
        yield
    finally:
        inventory._fingerprint = original  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# The report
# ---------------------------------------------------------------------------


def _median(values: list[float]) -> Optional[float]:
    return round(float(statistics.median(values)), 1) if values else None


def _pct(values: list[float], q: float) -> Optional[float]:
    if not values:
        return None
    ordered = sorted(values)
    return round(float(ordered[min(len(ordered) - 1, int(q * len(ordered)))]), 1)


def _share(count: int, n: int) -> float:
    return round(count / n, 3) if n else 0.0


def _person_keyed(card_id: str) -> bool:
    deck = _decks().get(card_id, ("", None))[1]
    return bool(deck is not None and _person_of(deck.when))


def _spread(values: list[float]) -> dict[str, Optional[float]]:
    return {"median": _median(values), "p10": _pct(values, 0.1), "p90": _pct(values, 0.9)}


def _summary(policy: Policy, rows: list[RunReport]) -> dict[str, Any]:
    n = len(rows)
    endings_seen: dict[str, int] = {}
    for row in rows:
        endings_seen[row.ending or "none"] = endings_seen.get(row.ending or "none", 0) + 1
    own = sum(1 for r in rows if policy.target and r.ending == policy.target)
    none = sum(1 for r in rows if not r.ending)
    locked = [r for r in rows if r.ending]
    waits: dict[str, list[float]] = {}
    for row in rows:
        for card_id, hours in row.waits:
            waits.setdefault(card_id, []).append(float(hours))
    gave_up: dict[str, int] = {}
    for row in rows:
        for key in row.gave_up:
            gave_up[key] = gave_up.get(key, 0) + 1
    person_waits = [h for r in rows for c, h in r.waits if _person_keyed(c)]
    pursuits = sum(len(r.waits) + len(r.gave_up) for r in rows)
    refusals: dict[str, int] = {}
    for row in rows:
        for key, count in row.refusals.items():
            refusals[key] = refusals.get(key, 0) + count
    threads_rows: dict[str, dict[str, int]] = {}
    for row in rows:
        for key, counts in row.threads.items():
            into = threads_rows.setdefault(key, {})
            for status, count in counts.items():
                into[status] = into.get(status, 0) + count
            into["runs"] = into.get("runs", 0) + 1
    rounds: dict[str, int] = {}
    scenes: dict[str, int] = {}
    for row in rows:
        for key, count in row.rounds.items():
            rounds[key] = rounds.get(key, 0) + count
        for key, count in row.encounters.items():
            scenes[key] = scenes.get(key, 0) + count
    ti_02: dict[str, int] = {}
    after: dict[str, int] = {}
    for row in rows:
        if row.ti_02:
            ti_02[row.ti_02] = ti_02.get(row.ti_02, 0) + 1
            k = f"{row.ti_02}>{row.after_ti_02 or 'none'}"
            after[k] = after.get(k, 0) + 1
    doors: dict[str, int] = {}
    for row in rows:
        if row.ending == FAIL_FORWARD:
            name = FF_DOORS.get(row.door.partition("/")[0], row.door or "?")
            doors[name] = doors.get(name, 0) + 1
    cards_dealt: dict[str, int] = {}
    for row in rows:
        for card_id in set(row.cards):
            cards_dealt[card_id] = cards_dealt.get(card_id, 0) + 1

    def marker_of(template: str) -> tuple[int, int]:
        sealed = sum(1 for r in rows if (r.threads.get(template) or {}).get("sealed"))
        broken = sum(1 for r in rows if (r.threads.get(template) or {}).get("broken"))
        return sealed, broken

    retainer_sealed, retainer_broken = marker_of("the_retainer")
    marker_sealed, marker_broken = marker_of("sarns_marker")
    cold = [r for r in rows if r.at_cold_room]
    took = [r for r in rows if (r.threads.get("the_retainer") or {}).get("sealed")]
    turns_total = sum(r.turns for r in rows)
    cartons = [r.cartons_used for r in rows]
    sources = sum(r.cartons_bought + r.cartons_in_kind for r in rows)
    return {
        "target": policy.target,
        "runs": n,
        "archetypes": {a: sum(1 for r in rows if r.archetype == a) for a in ARCHETYPES},
        "own": _share(own, n),
        "other": _share(n - own - none, n) if policy.target else _share(n - none, n),
        "none": _share(none, n),
        "endings": dict(sorted(endings_seen.items())),
        "turns": _spread([r.turns for r in locked]),
        "days": _spread([r.days for r in locked]),
        "reached_day_15": sum(1 for r in rows if r.max_day >= 15),
        "waits": {c: {"count": len(h), "median_hours": _median(h)} for c, h in sorted(waits.items())},
        "person_wait_median_hours": _median(person_waits),
        "person_waits": len(person_waits),
        "gave_up": dict(sorted(gave_up.items())),
        "gave_up_share": _share(sum(gave_up.values()), pursuits),
        "at_cold_room": {k: _median([r.at_cold_room[k] for r in cold]) for k in ("heat", "standing", "the_frame")},
        "cold_room_runs": _share(len(cold), n),
        "at_lock": {k: _median([r.at_lock[k] for r in locked]) for k in ("heat", "standing", "the_frame")},
        "interview": _share(sum(1 for r in rows if r.interview), n),
        "ti_02": dict(sorted(ti_02.items())),
        "after_ti_02": dict(sorted(after.items())),
        "ar1": _share(sum(1 for r in rows if r.ar1), n),
        "refusals": dict(sorted(refusals.items())),
        "legs_median": _median([r.legs for r in rows]),
        "encounters_median": _median([sum(r.encounters.values()) for r in rows]),
        "encounters": dict(sorted(scenes.items())),
        "rounds": dict(sorted(rounds.items())),
        "carbon_taken_runs": _share(sum(1 for r in rows if r.carbon_taken), n),
        "threads": dict(sorted(threads_rows.items())),
        "retainer_broken_of_sealed": _share(retainer_broken, retainer_sealed),
        "marker_broken_of_sealed": _share(marker_broken, marker_sealed),
        "cartons_used": _spread(cartons),
        "rye_used_median": _median([r.rye_used for r in rows]),
        "cartons_bought": sum(r.cartons_bought for r in rows),
        "cartons_in_kind": sum(r.cartons_in_kind for r in rows),
        "cartons_in_kind_share": _share(sum(r.cartons_in_kind for r in rows), sources),
        "shifts": {j: sum(r.shifts.get(j, 0) for r in rows) for j, _p in JOBS},
        "took_retainer": _share(len(took), n),
        "took_retainer_cost": {s: sum(1 for r in took if (r.threads.get("the_retainer") or {}).get(s))
                               for s in ("settled", "broken", "active")},
        "fail_forward_doors": dict(sorted(doors.items())),
        "low_stamina_turn_share": _share(sum(r.low_stamina_turns for r in rows), turns_total),
        "cards_dealt": dict(sorted(cards_dealt.items())),
        "echo_runs": _share(sum(1 for r in rows if r.counterfactual_lines), n),
    }


#: The policies a pooled row reads (spec §10.1: the wanderer is reported, never banded).
BANDED = tuple(n for n in POLICIES if n != WANDERER)

#: The endings whose clauses read the carbon (endings.yaml): `sarns_arithmetic`'s `his_page` (the carbon alone)
#: and the `proof` clauses of `clean_hands` and `fourth_page` (the coat or the carbon). The carbon row is judged
#: on their policies only (controller ruling, v0.29.0 T9 fix round 1); every other policy's figure, the
#: fail-forward's (whose path is to lose it) and the wanderer's included, is reported, not banded.
CARBON_ENDINGS = ("clean_hands", "fourth_page", "sarns_arithmetic")


def row_policies() -> dict[str, tuple[str, ...]]:
    """Which policies each pooled row of ``bands`` reads."""
    return {"waits.median": BANDED, "waits.gave_up": BANDED, "stamina": BANDED,
            "encounters.carbon": CARBON_ENDINGS}


def _pooled(by_policy: dict[str, list[RunReport]]) -> dict[str, Any]:
    """The rows spec §10.2 reads over every banded policy (all but ``wanderer``)."""
    banded = [r for n, rows in by_policy.items() if n in BANDED for r in rows]
    person = [h for r in banded for c, h in r.waits if _person_keyed(c)]
    pursuits = sum(len(r.waits) + len(r.gave_up) for r in banded)
    return {
        "banded_person_wait_median_hours": _median(person),
        "banded_person_waits": len(person),
        "banded_gave_up_share": _share(sum(len(r.gave_up) for r in banded), pursuits),
    }


def _one_run(name: str, seed: int, cap: int) -> dict[str, Any]:
    """One run as plain data (a worker process hands it back)."""
    return run(POLICIES[name], seed, cap=cap).to_dict()


def report(names: list[str], seeds: list[int], *, cap: int = CAP, jobs: int = 1) -> dict[str, Any]:
    """Every named policy over every seed, summarised; plus card coverage, the endings' union and the bands.

    ``jobs`` > 1 plays the runs in that many worker processes; a run shares nothing with another, so the
    report is the same either way."""
    _ensure_active()
    every_card = sorted(_decks())
    pairs = [(name, seed) for name in names for seed in seeds]
    if jobs > 1 and len(pairs) > 1:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=min(jobs, len(pairs))) as pool:
            rows = list(pool.map(_one_run, [n for n, _ in pairs], [s for _, s in pairs],
                                 [cap] * len(pairs), chunksize=1))
    else:
        with _steady_items():
            rows = [_one_run(name, seed, cap) for name, seed in pairs]
    by_policy: dict[str, list[RunReport]] = {name: [] for name in names}
    for (name, _seed), row in zip(pairs, rows):
        row["waits"] = [tuple(w) for w in row["waits"]]
        by_policy[name].append(RunReport(**row))
    dealt: set[str] = set()
    union: dict[str, int] = {}
    out: dict[str, Any] = {"config": {"game": SLUG, "seeds": list(seeds), "cap": cap, "policies": list(names)},
                           "policies": {}}
    for name, runs in by_policy.items():
        for row in runs:
            dealt.update(row.cards)
            if row.ending:
                union[row.ending] = union.get(row.ending, 0) + 1
        out["policies"][name] = _summary(POLICIES[name], runs)
    out["union"] = dict(sorted(union.items()))
    out["pooled"] = _pooled(by_policy)
    out["coverage"] = {"cards": len(every_card), "dealt": len(dealt & set(every_card)),
                       "never": sorted(set(every_card) - dealt)}
    out["bands"] = bands(out)
    return out


def _between(value: Optional[float], low: float, high: float) -> Optional[bool]:
    return None if value is None else low <= value <= high


def bands(rep: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Spec §10.2's rows read from a report: ``{row: {"value": ..., "band": ..., "met": bool | None}}`` (None
    when a policy the row reads was not run)."""
    pols = rep["policies"]
    out: dict[str, dict[str, Any]] = {}

    def put(row: str, value: Any, band: str, met: Optional[bool]) -> None:
        out[row] = {"value": value, "band": band, "met": met}

    for ending in ENDINGS:
        row = pols.get(ending)
        if row is None:
            continue
        floor = 0.6 if ending == "the_frame_holds" else 0.7
        put(f"own.{ending}", row["own"], f">= {floor:.0%}", row["own"] >= floor)
        put(f"other.{ending}", row["other"], "<= 15%", row["other"] <= 0.15)
        put(f"days.{ending}", row["days"]["median"], "2-7", _between(row["days"]["median"], 2, 7))
        put(f"turns.{ending}", row["turns"]["median"], "25-100", _between(row["turns"]["median"], 25, 100))
        put(f"inquest.{ending}", row["reached_day_15"], "0 runs at day 15", row["reached_day_15"] == 0)
    if len(pols) == len(POLICIES):
        union = rep["union"]
        put("union", union, "all 6, each >= 5 runs", all(union.get(e, 0) >= 5 for e in ENDINGS))
        put("coverage", rep["coverage"]["dealt"], "22 of 22", rep["coverage"]["never"] == [])
        pooled = rep["pooled"]
        put("waits.median", pooled["banded_person_wait_median_hours"], "<= 6 h",
            None if pooled["banded_person_wait_median_hours"] is None
            else pooled["banded_person_wait_median_hours"] <= 6)
        put("waits.gave_up", pooled["banded_gave_up_share"], "<= 10%", pooled["banded_gave_up_share"] <= 0.10)
        reads = row_policies()
        stamina = {n: pols[n]["low_stamina_turn_share"] for n in reads["stamina"]}
        put("stamina", stamina, "<= 10% each", all(v <= 0.10 for v in stamina.values()))
        carbon = {n: pols[n]["carbon_taken_runs"] for n in reads["encounters.carbon"]}
        put("encounters.carbon", carbon, "<= 40% each (the carbon's endings)", all(v <= 0.40 for v in carbon.values()))
        put("encounters.carbon.all", {n: pols[n]["carbon_taken_runs"] for n in pols}, "reported", None)
        put("encounters.carbon.without_carrying_it",
            {n: pols[n]["carbon_taken_runs"] for n in pols if n != FAIL_FORWARD}, "reported", None)
    d = pols.get(DRIFTER)
    if d is not None:
        top = max((v for k, v in d["endings"].items() if k != "none"), default=0) / max(d["runs"], 1)
        put("drifter.top", round(top, 3), "<= 40%", top <= 0.40)
        ff = d["endings"].get(FAIL_FORWARD, 0) / max(d["runs"], 1)
        inquest = d["fail_forward_doors"].get("inquest", 0) / max(d["runs"], 1)
        put("drifter.fail_forward", round(ff, 3), "<= 35%", ff <= 0.35)
        put("drifter.inquest", round(inquest, 3), "<= 15%", inquest <= 0.15)
        put("drifter.interview", d["interview"], "25-65%", _between(d["interview"], 0.25, 0.65))
        put("drifter.heat_at_cold_room", d["at_cold_room"]["heat"], "median 40-70",
            _between(d["at_cold_room"]["heat"], 40, 70))
        put("drifter.encounters", d["encounters_median"], "median 1-5", _between(d["encounters_median"], 1, 5))
        put("drifter.retainer_broken", d["retainer_broken_of_sealed"], "<= 25% of sealed",
            d["retainer_broken_of_sealed"] <= 0.25)
        put("drifter.marker_broken", d["marker_broken_of_sealed"], "<= 30% of sealed",
            d["marker_broken_of_sealed"] <= 0.30)
        put("drifter.echoes", d["echo_runs"], ">= 30%", d["echo_runs"] >= 0.30)
    h = pols.get(HOTHEAD)
    if h is not None:
        put("hothead.interview", h["interview"], ">= 80%", h["interview"] >= 0.80)
    c = pols.get("clean_hands")
    if c is not None:
        put("clean_hands.cartons", c["cartons_used"]["median"], "median <= 3", (c["cartons_used"]["median"] or 0) <= 3)
        put("clean_hands.retainer", c["took_retainer"], "reported (0 expected)", None)
    return out


def render(rep: dict[str, Any]) -> str:
    """The report as prose: one line a policy, then the union, the coverage and the bands."""
    cfg = rep["config"]
    seeds = cfg["seeds"]
    lines = [f"{cfg['game']}: seeds {seeds[0]}-{seeds[-1]}, cap {cfg['cap']} turns" if seeds
             else f"{cfg['game']}: no seeds"]
    for name, row in rep["policies"].items():
        shares = (f"own {row['own']:.0%}  other {row['other']:.0%}  none {row['none']:.0%}" if row["target"]
                  else f"none {row['none']:.0%}")
        lines.append(f"  {name:<20} {shares}  turns {row['turns']['median']}  days {row['days']['median']}"
                     f"  interview {row['interview']:.0%}  {row['endings']}")
    lines.append(f"union: {rep['union']}")
    cov = rep["coverage"]
    lines.append(f"cards dealt: {cov['dealt']} of {cov['cards']}; never: {', '.join(cov['never']) or 'none'}")
    for name, row in rep.get("bands", {}).items():
        mark = {True: "met", False: "MISSED", None: "reported"}[row["met"]]
        lines.append(f"  band {name:<28} {row['value']}  ({row['band']})  {mark}")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="THE LONG CON's doors harness (v0.29.0 T9).")
    parser.add_argument("--policy", default="all", help="a policy name, or 'all'")
    parser.add_argument("--seeds", type=int, default=40, help="how many seeds")
    parser.add_argument("--seed", type=int, default=0, help="the first seed")
    parser.add_argument("--cap", type=int, default=CAP, help="turns before a run is called")
    parser.add_argument("--json", action="store_true", help="emit JSON, not prose")
    parser.add_argument("--jobs", type=int, default=1, help="worker processes (the report is the same)")
    args = parser.parse_args(argv)
    return run_cli(args.policy, seeds=args.seeds, seed=args.seed, cap=args.cap, as_json=args.json,
                   error=parser.error, jobs=args.jobs)


def run_cli(policy: str, *, seeds: int, seed: int, cap: int, as_json: bool, error: Any, jobs: int = 1) -> int:
    """The CLI's body, shared with ``scripts/simulate.py --game the-long-con``."""
    names = list(POLICIES) if policy == "all" else [policy]
    unknown = [n for n in names if n not in POLICIES]
    if unknown:
        error(f"argument --policy: no {SLUG} policy {unknown[0]!r} (one of: all, {', '.join(POLICIES)})")
    rep = report(names, list(range(seed, seed + seeds)), cap=cap, jobs=jobs)
    print(json.dumps(rep, indent=2) if as_json else render(rep))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
