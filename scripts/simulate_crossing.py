"""
NEON CITY's doors harness (v0.28.0 T9, spec §10.1; rule 10).

Plays the real story the way a player plays it: one deck dealt a turn (``director.ensure_scene``), every
dealt card answered through ``director.resolve``, every other move through the engine's verbs
(``execute_intent``; the kit's ``buy``/``use``/``sell`` and the paper's ``discharge`` with
``overlay=True``), E1's gated roads walked through the travel intent, the declared events (the weather,
the count closing) on the clock, quests evaluated around each deal as ``run_turn`` does. A run stops at a
lock or at the cap (600 turns). Every draw is on a named stream (rule 4): ``crossing.policy.<name>`` for a
policy's own choices. A turn is one action, one card answered or one encounter approach.

THE LIVING ROUTINE every policy shares (the flagship's ``cautious`` shape, spec §10.1): eat at 60 hunger
or more (the "hungry" mark) from what it carries, a food brick bought where food is sold when it carries
none; sleep (``rest`` ``sleep_bed``: a bunk where there is one, rough elsewhere; rule 6, never refused)
below 30 stamina; sell salvage where a buyer is present (the whole pack in one turn, never an item a
card, stage or arc reads); work a shift where one is posted when credits are under 300. Three readings
the spec does not spell out, each a careful player's upkeep and each the same for every policy: a medkit
used at a third of hp or less (bought at a medical counter one stands at, at half or less); a Debt
thread settled on the paper (``discharge``) as soon as its terms can be met; and an ending policy's
Hunted reflex (heat-work from Mira's kit at heat 70 or more, the purse allowing), which the drifter
shares by its own rule.

THE PURSUIT. A policy holds a target -- a pending card at its place, or a quest objective that only
asks the runner to stand somewhere (``objectives``: the crossing, the lift head, the hall, the Bunker's
door) -- walks the shortest open road toward it (hours, E1's refusals re-read every leg, so a closed
road is never planned through; a refusal met is counted by its clause), and WAITS there (``rest``
``rest_short``, two-hour steps) until the card's person and hour arrive and its deck deals, giving up
after ``WAIT_GIVE_UP_HOURS`` and choosing again. A storm that alone closes the crossing is waited out
where the runner stands. A card answered ``not_yet`` stays pending; its deck re-arms when the runner
leaves (``director.rearm``), so the runner steps out and back in ("once a visit"). It never raises a
narrative flag for a card-carried stage; it raises only ``the_wrong_tray``'s flags by hand, as
``scripts/simulate.py`` raises flags (Plan decision 30), reported in ``side_flags``.

``pending(state)``: every deck not yet spent whose ``when:`` holds once its ``at_location``,
``npc_here`` and ``hour_between`` clauses are set aside, with its place (or ``""``).

THE POLICIES.
  * Nine ending policies, named for their endings. Each walks its ending's path (spec §4.6, the order
    tests/neon_walks.py's PATHS walks it) as GOALS, never a script of moves: each goal is a card (its
    deck pursued when pending; when not, the clauses of its ``when:`` a verb can meet are met first: an
    item foraged or bought, credits worked for, heat cooled, a standing laboured up), a place, a standing
    to labour for, heat to cool, or a debt to settle, with the condition that marks it done. The first
    goal not done that can be acted on now is acted on; the rest wait their turn. A card is answered by
    the policy's writers (``WRITERS``: the beat that writes its clause or carries its path), and any other
    card by the beat that moves the ending's clauses its way most (``aims``, ``help_score``: the class and
    variant ``requires`` and ``completable``, read from the story; a named writer's own gate counts, the
    v0.27.0 ruling), uniform among the beats that tie. A clause that must stay false (``no_patron``,
    ``survived``) is kept by the beat that does not write it: declining a commission is the writer of
    "no patron". The fail-forward's policy is Plan decision 23's: heat-paying beats preferred, no
    heat-work, and Mira's counter once heat reads 90 or two Debts are broken.
  * ``drifter`` (banded; Revision 1, I5): its target is drawn uniformly, on its own stream, from the
    pending cards and objectives; it answers every card uniformly over the beats offered; it presses the
    kit's ``use`` for the cheapest heat-work when Hunted and able to pay (walking to Mira's counter for
    it); it takes a uniform free action (work, forage, sell, rest: uniform over the verbs, each with its
    first offered target) when nothing is pending. It never
    prefers a beat.
  * ``hunted`` (banded): the drifter's pursuit, the tunnels' cards first when pending, the beats that pay
    heat preferred, no heat-work, and the undercroft's road out when it is open.
  * ``wanderer`` (reported, not banded): the living routine, uniform roads, uniform answers, no pursuit.

WHAT IT REPORTS (spec §10.1): per policy the share reaching its own ending, another, none by the cap;
turns and days at the lock (median, p10, p90); waits by card and gave-ups; heat's tier at each day's end
and the peak; refusals by road and clause; weather days and storm waits; knockouts and terminal deaths;
threads by template/variant; commissions and standings at the lock; the appointment's answer and day;
labour days per job; the lift's day; crossings by road; the fail-forward's door. Over all policies: card
coverage and the union of endings. For ``drifter`` and every policy: the share of runs keeping a
counterfactual line (each card answered with another beat on offer captured and passed through
``counterfactuals.run_pass``, as ``run_turn`` does; ``scripts/simulate_garden.py``'s mechanism). Since T9b
also the road scenes: every leg walked and every scene it opened, by the road's danger band (locations.yaml's
ladder, ``DANGER_BANDS``) and the heat tier at the leg (``encounters``).

    python scripts/simulate_crossing.py --policy all --seeds 40 --json --jobs 12
    python scripts/simulate.py --game neon-city --policy drifter --seeds 2 --seed 5 --json

MEASURED (v0.28.0 T9b, seeds 0-39, cap 600, with the one kept lever, the weather, and the roads' encounter
trigger, `data/encounters/rules.yaml`; spec §10.2's bands, the root CHANGELOG has every table, T9's figures
beside them, the levers screened and the harness's choices):

    own ending, each ending policy          100% (the fail-forward 77.5%)  band 70%+            met
    another ending                          0% (the fail-forward 20%)      band 15% or less     MISSED
    union, every ending in 5+ runs          all 9 (40-120)                 band all 9           met
    drifter: top ending, the fail-forward   57.5% (backstop 27.5%, core 30%) band 35% (15%)     MISSED
    days at the lock (median)               6-13 (the fail-forward 28)     band 14-24           MISSED
    lift by day 21, the eight               100%                           band 60%+            met
    labour days per pen (median paying)     4, 4, 4, 2, 1, 0               band <= +2 over      met
    waits: person-keyed median; gave up     6.0 h; 0%                      band 6 h; 10%        met
    heat: drifter Hunted days; Burned runs  0%; 0%                         band 10-35%; 15%     Hunted MISSED
    heat: hunted reaches Hunted             12.5%                          band 80%+            MISSED
    the wire: hunted by the undercroft      100%                           band 50%+            met
    knockouts: drifter mean; terminal       0.0; 0%                        band 1.0; 5%         met
    Collections: drifter marker sealed      0%                             band 20-60%          MISSED
    broken unpaid: Dita, Dane; grid marker  0, 0; 1.5% of runs             band 0; 25%          met
    storms: one in a run; wait; day 25      54.4%; 24.2 h; none            band 50%; 24 h; none wait MISSED
    turns to the lock (median)              119-146.5 (5 of 9 miss)        band 180-400         MISSED
    card coverage                           55 of 57                       band 57              MISSED
    drifter counterfactual lines            100%                           band 30%+            met
    road scenes per leg (reported)          low 7.3%, medium 21.5%, the wire 31.6%, the shadow ground 44.1%

Version: v0.1.0 [2026-12-05]
"""

from __future__ import annotations

import argparse
import heapq
import json
import statistics
import sys
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from contextlib import contextmanager
from typing import Any, Callable, Iterator, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SLUG = "neon-city"
CAP = 600
WAIT_GIVE_UP_HOURS = 24

#: The fail-forward ending (spec §4.2) and its four doors (spec §4.3): card id -> door name.
FAIL_FORWARD = "a_name_they_stopped_saying"
FF_DOORS = {"C9_the_pen": "core", "Z0_the_closed_counter": "counter", "N9_eleven_weeks": "backstop"}
#: The clauses a pursuit sets aside (spec §10.1).
PLACE_KEYS = ("at_location", "npc_here", "hour_between")
#: The living routine's marks (spec §10.1).
HUNGRY = 60.0
TIRED = 30
POOR = 300
#: Heat's tiers, at their floors (the kit's markup rows, `trade.yaml`).
TIERS = ((90, "burned"), (70, "hunted"), (45, "wanted"), (20, "noticed"), (0, "clean"))
HUNTED = 70
BURNED = 90
#: The six factions and the pens' jobs (spec §4.6; `labour.yaml`'s `faction:` rows).
FACTIONS = ("omnicorp", "neotech", "synthsec", "blackmarket", "ghost_net", "deepstate")
#: The tunnels' cards (`hunted` pursues them first when pending).
TUNNELS = ("T1_say_the_number", "T2_the_rehearsal", "T3_the_window")
#: The side quest raised by hand (Plan decision 30).
SIDE_QUEST = "the_wrong_tray"
#: The weather events (spec §5.6).
WEATHER = ("rain", "acid_rain", "storm")
#: The two roads out to the dark ground: crossings counted by the road taken.
CROSSING_ROADS = {"synthsec_gridpoint": "wire", "the_undercroft": "undercroft"}


def tier_of(heat: float) -> str:
    for floor, name in TIERS:
        if heat >= floor:
            return name
    return "clean"


#: locations.yaml's danger ladder (its header): 3-4 low, 8-9 medium, 12 high (the wire), 15 severe (the shadow
#: ground); a road of danger 0 is a door.
DANGER_BANDS = ((13, "severe"), (10, "high"), (5, "medium"), (1, "low"), (0, "door"))


def danger_band(danger_dc: int) -> str:
    for floor, name in DANGER_BANDS:
        if danger_dc >= floor:
            return name
    return "door"


def encounter_rows(rows: list["RunReport"]) -> dict[str, Any]:
    """Scenes per leg by danger band and by heat tier (T9b): legs walked, scenes opened, the rate."""
    legs: dict[str, int] = {}
    opened: dict[str, int] = {}
    ids: dict[str, int] = {}
    for row in rows:
        for key, count in row.legs.items():
            legs[key] = legs.get(key, 0) + count
        for key, count in row.encounters.items():
            opened[key] = opened.get(key, 0) + count
        for key, count in row.encounter_ids.items():
            ids[key] = ids.get(key, 0) + count

    def by(part: int) -> dict[str, dict[str, Any]]:
        out: dict[str, dict[str, Any]] = {}
        for key, count in legs.items():
            name = key.split("/")[part]
            cell = out.setdefault(name, {"legs": 0, "scenes": 0})
            cell["legs"] += count
            cell["scenes"] += opened.get(key, 0)
        for cell in out.values():
            cell["per_leg"] = _share(cell["scenes"], cell["legs"])
        return dict(sorted(out.items()))
    return {
        "legs": sum(legs.values()),
        "scenes": sum(opened.values()),
        "per_leg": _share(sum(opened.values()), sum(legs.values())),
        "scenes_per_run": round(sum(opened.values()) / len(rows), 2) if rows else 0.0,
        "by_band": by(0),
        "by_tier": by(1),
        "ids": dict(sorted(ids.items())),
    }


# ---------------------------------------------------------------------------
# Conditions read from the story
# ---------------------------------------------------------------------------


#: A condition that never holds (the grammar's empty ``any`` holds, as its empty ``all`` does).
_NEVER = {"max_day": -1}


def _strip(node: Any, keys: tuple[str, ...], positive: bool = True) -> Any:
    """``node`` with every clause keyed by one of ``keys`` set aside: read as true where it stands in a
    positive position (an empty ``all``), as false under a ``none``, the grammar's one negation (``_NEVER``), so a
    set-aside clause never constrains the condition either way."""
    if isinstance(node, list):
        return [_strip(item, keys, positive) for item in node]
    if not isinstance(node, dict):
        return node
    if any(k in node for k in keys) and not any(k in node for k in ("all", "any", "none", "not")):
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


def _place_of(when: Any) -> str:
    for clause in _top_clauses(when):
        if isinstance(clause, dict) and clause.get("at_location"):
            return str(clause["at_location"])
    return ""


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
    """Every deck not yet spent whose ``when:`` holds once its place, person and hour clauses are set
    aside (spec §10.1), with the deck's ``at_location`` (or ``""``)."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for _card_id, (deck_id, deck) in sorted(_decks().items()):
        if deck_id in seen or deck is None or deck.when is None:
            continue
        seen.add(deck_id)
        if _spent(state, deck_id):
            continue
        if _holds(state, _strip(deck.when, PLACE_KEYS)):
            out.append((deck_id, _place_of(deck.when)))
    return sorted(out)


def objectives(state: Any) -> list[tuple[str, str]]:
    """The quest objectives that ask only to stand somewhere (``<quest>.<stage>``, place): an active
    stage whose ``complete_when`` fails now and holds once its ``at_location`` and ``visited`` clauses
    are set aside, its place their value. A card carries every other stage."""
    from engine.game.quests import QuestEngine

    out: list[tuple[str, str]] = []
    for quest, progress in QuestEngine.active_quests(state):
        stages = quest.get("stages") or []
        if not 0 <= progress.stage_index < len(stages):
            continue
        stage = stages[progress.stage_index]
        when = stage.get("complete_when")
        if when is None or _holds(state, when):
            continue
        if not _holds(state, _strip(when, ("at_location", "visited"))):
            continue
        place = _first_place(when)
        if place:
            out.append((f"{quest.get('id')}.{stage.get('id')}", place))
    return sorted(out)


def _first_place(node: Any) -> str:
    if isinstance(node, list):
        for item in node:
            got = _first_place(item)
            if got:
                return got
        return ""
    if not isinstance(node, dict):
        return ""
    for key in ("at_location", "visited"):
        if node.get(key):
            return str(node[key])
    for key in ("all", "any"):
        if key in node:
            got = _first_place(node[key])
            if got:
                return got
    return ""


_NEEDED: set[str] = set()


def needed_items() -> set[str]:
    """Every item a deck, a stage, an arc or an ending reads (never sold by the living routine)."""
    from engine.game import endings
    from engine.game.quests import load_arcs, load_quests

    if not _NEEDED:
        def walk(node: Any) -> None:
            if isinstance(node, list):
                for item in node:
                    walk(item)
            elif isinstance(node, dict):
                got = node.get("has_item")
                if isinstance(got, str):
                    _NEEDED.add(got)
                elif isinstance(got, dict) and got.get("id"):
                    _NEEDED.add(str(got["id"]))
                for value in node.values():
                    walk(value)
        for _card, (_deck_id, deck) in _decks().items():
            walk(deck.when)
            for card in deck.cards:
                walk(card.beats)
        walk(load_quests())
        walk(load_arcs())
        walk(endings.declared())
        _NEEDED.add("")
    return _NEEDED


_SOURCES: dict[str, list[str]] = {}


def forage_places(item_id: str) -> list[str]:
    """Where ``item_id`` can be scavenged (the forage tables a place's tags apply), by name."""
    from engine.game import foraging

    if not _SOURCES:
        for place in foraging._all_forageable_places():
            for table in foraging._applicable_tables(place):
                for row in [*(table.get("common") or []), *(table.get("uncommon") or [])]:
                    if isinstance(row, dict) and row.get("item_id"):
                        _SOURCES.setdefault(str(row["item_id"]), [])
                        if place not in _SOURCES[str(row["item_id"])]:
                            _SOURCES[str(row["item_id"])].append(place)
        _SOURCES.setdefault("", [])
    return sorted(_SOURCES.get(item_id, []))


def sellers(item_id: str) -> list[str]:
    """The vendors who stock ``item_id`` (their ``sells`` list in the economy), by id."""
    from engine.game import trade

    return sorted(v for v in trade.vendors() if item_id in (trade.vendor(v).get("sells") or {}))


def _items_in(node: Any) -> set[str]:
    out: set[str] = set()
    if isinstance(node, list):
        for item in node:
            out |= _items_in(item)
    elif isinstance(node, dict):
        got = node.get("has_item")
        if isinstance(got, str):
            out.add(got)
        elif isinstance(got, dict) and got.get("id"):
            out.add(str(got["id"]))
        for key in ("all", "any"):
            if key in node:
                out |= _items_in(node[key])
    return out


def _in_kind(job_id: str) -> set[str]:
    from engine.game import economy

    return {str(r.get("item_id")) for r in (economy.get_job(job_id) or {}).get("in_kind") or []
            if isinstance(r, dict)}


_JOBS_OF: dict[str, list[str]] = {}


def jobs_of(faction: str) -> list[str]:
    """The labour postings whose standing row pays ``faction`` (spec §4.6's ladders)."""
    from engine.game import economy

    if not _JOBS_OF:
        for job_id, job in sorted(economy.jobs().items()):
            for row in job.get("reputation") or []:
                if isinstance(row, dict) and int(row.get("delta", 0) or 0) > 0:
                    _JOBS_OF.setdefault(str(row.get("faction")), []).append(job_id)
        _JOBS_OF.setdefault("", [])
    return list(_JOBS_OF.get(faction, []))


# ---------------------------------------------------------------------------
# What helps an ending: its clauses, read from the story (the Garden's `aims`, v0.27.0 T10)
# ---------------------------------------------------------------------------


@dataclass
class Aims:
    values: dict[str, float] = field(default_factory=dict)       # value name -> direction weight
    reps: dict[str, float] = field(default_factory=dict)         # faction -> direction weight
    flags: dict[str, float] = field(default_factory=dict)        # flag -> +wanted / -not
    items: dict[str, float] = field(default_factory=dict)
    templates: dict[str, float] = field(default_factory=dict)    # thread template -> +wanted / -not
    tags: dict[str, float] = field(default_factory=dict)         # thread tag -> -not (no_thread)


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
    if "not" in node:
        _walk_clause(node["not"], -sign, aims)
    value = node.get("value")
    if isinstance(value, dict) and value.get("name"):
        name = str(value["name"])
        if "min" in value:
            aims.values[name] = aims.values.get(name, 0.0) + sign / max(abs(float(value["min"])), 1.0)
        elif "max" in value:
            aims.values[name] = aims.values.get(name, 0.0) - sign / max(100.0 - float(value["max"]), 10.0)
    rep = node.get("reputation")
    if isinstance(rep, dict) and rep.get("faction"):
        faction = str(rep["faction"])
        if "min" in rep:
            aims.reps[faction] = aims.reps.get(faction, 0.0) + sign / max(abs(float(rep["min"])), 1.0)
    if node.get("flag"):
        aims.flags[str(node["flag"])] = aims.flags.get(str(node["flag"]), 0.0) + sign
    if node.get("not_flag"):
        aims.flags[str(node["not_flag"])] = aims.flags.get(str(node["not_flag"]), 0.0) - sign
    got = node.get("has_item")
    if got:
        item = str(got.get("id")) if isinstance(got, dict) else str(got)
        aims.items[item] = aims.items.get(item, 0.0) + sign
    thread = node.get("thread")
    if isinstance(thread, dict) and thread.get("template"):
        aims.templates[str(thread["template"])] = aims.templates.get(str(thread["template"]), 0.0) + sign
    none = node.get("no_thread")
    if isinstance(none, dict):
        if none.get("tag"):
            aims.tags[str(none["tag"])] = aims.tags.get(str(none["tag"]), 0.0) - sign
        if none.get("template"):
            aims.templates[str(none["template"])] = aims.templates.get(str(none["template"]), 0.0) - sign


_AIMS: dict[str, Aims] = {}


def aims(ending_id: str) -> Aims:
    """``ending_id``'s clauses (class and variant, requires and completable) as directions, with its named
    writers' own gates (the v0.27.0 ruling). Cached."""
    from engine.game import endings

    if ending_id not in _AIMS:
        body = endings.declared().get(ending_id) or {}
        found = Aims()
        _walk_clause(body.get("requires"), 1, found)
        _walk_clause(body.get("completable"), 1, found)
        for card_id, beat_id in WRITERS.get(ending_id, {}).items():
            beat = _beat(card_id, beat_id)
            if beat.get("when") is not None:
                _walk_clause(beat["when"], 1, found)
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
        elif kind == "reputation" and str(effect.get("faction")) in want.reps:
            score += float(effect.get("delta") or 0) * want.reps[str(effect["faction"])]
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
            for tag in body.get("tags") or []:
                score += FLAG_WEIGHT * want.tags.get(str(tag), 0.0)
            score += help_score([e for e in body.get("on_seal") or [] if isinstance(e, dict)], want)
    return score


def _card_pays_heat(card_id: str) -> bool:
    deck = _decks().get(card_id, ("", None))[1]
    return bool(deck is not None and any(heat_paid(b) > 0 for c in deck.cards if c.id == card_id
                                         for b in c.beats if isinstance(b, dict)))


def heat_paid(beat: dict[str, Any]) -> float:
    """The heat a beat pays, passed or failed (the ``hunted`` and fail-forward preference)."""
    return sum(float(e.get("delta") or 0) for e in _effects_of(beat, fail=True)
               if e.get("type") == "value" and e.get("name") == "heat" and float(e.get("delta") or 0) > 0)


# ---------------------------------------------------------------------------
# The policies
# ---------------------------------------------------------------------------


@dataclass
class Goal:
    """One step of an ending's path (spec §4.6): ``kind`` and its ``arg``, done when ``done`` holds."""

    kind: str          # card | visit | labour | forage | buy | cool | settle
    arg: Any
    done: Any
    barrier: bool = False   # acted on only once every goal before it is done (the crossing, the descent)


@dataclass
class Policy:
    name: str
    target: str                                               # an ending id, or "" (drifter, hunted, wanderer)
    prefer: dict[str, list[str]] = field(default_factory=dict)   # card id -> beat ids, best first
    targets: Optional[Callable[[Any], list[Goal]]] = None     # the goals it pursues, in path order
    heatwork: bool = True                                     # presses `use` for heat-work when a heat clause needs it


def _q(quest: str, stage: int) -> dict[str, Any]:
    return {"quest_state": {"quest": quest, "stage_at_least": stage}}


def card(card_id: str, done: Any) -> Goal:
    return Goal("card", card_id, done)


#: The spine's writers (spec §4.6), every ending policy's: the beat that carries each spine card's step.
SPINE_WRITERS: dict[str, str] = {
    "F1_forty_seconds": "watch_it", "F2_lyra_reads_it": "let_her_read_it", "H1_the_registry": "buy_it",
    "H2_read_it": "read_the_registry", "R1_the_angle_nobody_stood_at": "watch_her_prove_it",
    "Y1_the_crane_shift": "work_the_shift", "Y2_haul_the_chassis": "haul_it",
    "Y3_choose_the_buyer": "sell_to_the_yard", "S1_drink_where_he_drinks": "drink_with_him",
    "S2_the_mast_reads_faces": "learn_the_mast", "T1_say_the_number": "fifteen",
    "T2_the_rehearsal": "rehearse_it", "T3_the_window": "mark_it", "A1_ask_the_yard": "ask_the_yard",
    "A2_the_north_face": "find_him", "A3_tell_ines": "tell_her", "X1_plan_it_in_a_bar": "plan_it",
    "X2_hands_on_the_winch": "hands_on", "AP1_the_minute": "keep_it", "AP2_wherever_you_stand": "keep_it",
}
INTAKE = {"Z1_the_errand": "run_the_errand", "Z2_paid_in_a_door": "the_door", "Z3_the_intake_office": "take_the_codes"}
ACCOUNT = {"W1_on_account": "on_account"}

#: ending id -> its own writers beyond the spine (spec §4.6's per-ending table), and its door's beat.
ENDING_WRITERS: dict[str, dict[str, str]] = {
    "quiet_floor": {**INTAKE, "O1_the_quiet_floor_commission": "take_it", "C9_the_pen": "sign_for_the_towers"},
    "beta_city": {**INTAKE, "B2_the_trial": "take_the_trial", "B3_the_second_protocol": "take_the_protocol",
                  "O2_the_beta_commission": "take_it", "C9_the_pen": "hand_it_to_the_trial"},
    "standing_order": {**INTAKE, "C1_his_last_route": "walk_his_route", "C2_the_dead_drop": "crack_it",
                       "C3_who_gets_the_manifest": "to_synthsec", "B1_the_review_desk": "give_a_statement",
                       "O3_the_standing_order_commission": "take_it", "C9_the_pen": "hand_it_to_the_desk"},
    "house_rules": {**INTAKE, "P1_authenticate": "trace_it", "P2_return_or_resell": "resell_it",
                    "M3_the_favour_named": "settle_it", "O4_the_house_commission": "take_it",
                    "C9_the_pen": "price_it_by_the_query"},
    "open_signal": {**INTAKE, "C1_his_last_route": "walk_his_route", "C2_the_dead_drop": "crack_it",
                    "C3_who_gets_the_manifest": "to_the_wire", "D1_deliver_to_the_line": "deliver_them",
                    "P1_authenticate": "trace_it", "P2_return_or_resell": "return_it",
                    "O5_the_wire_commission": "take_it", "C9_the_pen": "publish_it"},
    "long_quiet": {**ACCOUNT, "O6_the_long_quiet_commission": "take_it", "C9_the_pen": "shelf_it"},
    "blackout": {**INTAKE, "C9_the_pen": "cut_it"},
    "walk_away": {**INTAKE, "AP1_the_minute": "break_the_pattern", "AP2_wherever_you_stand": "break_the_pattern",
                  "L1_the_doors": "walk_away"},
}

#: ending id -> {card id: beat}: every writer an ending's policy prefers (the spine's and its own).
WRITERS: dict[str, dict[str, str]] = {e: {**SPINE_WRITERS, **w} for e, w in ENDING_WRITERS.items()}

#: The heat each ending's path must stand under at its door (its clauses and its roads, spec §4.2, §3.4).
CEILINGS: dict[str, int] = {"quiet_floor": 44, "beta_city": 44, "standing_order": 44, "long_quiet": 40,
                            "blackout": 69, "house_rules": 69, "open_signal": 69, "walk_away": 69}
#: The pens' ladders: ending -> (faction, the offer's floor, the gate) (spec §4.6).
LADDERS: dict[str, tuple[str, int, int]] = {
    "quiet_floor": ("omnicorp", 25, 40), "beta_city": ("neotech", 25, 40),
    "standing_order": ("synthsec", 25, 40), "house_rules": ("blackmarket", 25, 40),
    "open_signal": ("ghost_net", 25, 40), "long_quiet": ("deepstate", 20, 30),
}
#: The commission card each pen's patron deals.
PATRONS = {"quiet_floor": "O1_the_quiet_floor_commission", "beta_city": "O2_the_beta_commission",
           "standing_order": "O3_the_standing_order_commission", "house_rules": "O4_the_house_commission",
           "open_signal": "O5_the_wire_commission", "long_quiet": "O6_the_long_quiet_commission"}

FOOD = {"any": [{"has_item": "sealed_ration"}, {"has_item": "synth_food"}, {"has_item": "protein_paste"}]}
CREW = {"any": [{"all": [{"flag": a}, {"flag": b}]} for a, b in (
    ("dita_crewed", "danes_arrangement"), ("dita_crewed", "anchor_family"), ("dita_crewed", "lyra_crewed"),
    ("danes_arrangement", "anchor_family"), ("danes_arrangement", "lyra_crewed"), ("anchor_family", "lyra_crewed"))]}


def _spine_act_one() -> list[Goal]:
    return [
        card("F1_forty_seconds", _q("forty_seconds", 1)),
        card("F2_lyra_reads_it", {"flag": "shard_read"}),
        card("H1_the_registry", _q("the_header_stamp", 1)),
        card("H2_read_it", {"flag": "floor87_named"}),
        Goal("forage", ("camera_capture", 3), {"any": [{"has_item": {"id": "camera_capture", "qty": 3}},
                                                        {"flag": "render_proven"}]}),
        card("R1_the_angle_nobody_stood_at", {"flag": "render_proven"}),
    ]


def _spine_gate() -> list[Goal]:
    return [
        Goal("visit", "synthsec_gridpoint", {"visited": "synthsec_gridpoint"}),
        card("Y1_the_crane_shift", {"any": [_q("yard_shift", 1), {"arc_unlocked": "the_gate"}]}),
        card("Y2_haul_the_chassis", {"any": [_q("yard_shift", 2), {"arc_unlocked": "the_gate"}]}),
        card("Y3_choose_the_buyer", {"any": [{"quest_completed": "yard_shift"}, {"arc_unlocked": "the_gate"}]}),
        card("S1_drink_where_he_drinks", {"any": [_q("six_years_standing", 1), {"flag": "gate_intel"}]}),
        card("S2_the_mast_reads_faces", {"flag": "gate_intel"}),
    ]


def _spine_crew_and_window() -> list[Goal]:
    return [
        card("T1_say_the_number", {"flag": "dita_crewed"}),
        card("A1_ask_the_yard", {"any": [_q("the_anchor_ledger", 1), {"flag": "anchor_family"}, CREW]}),
        card("A2_the_north_face", {"any": [_q("the_anchor_ledger", 2), {"flag": "anchor_family"}, CREW]}),
        card("A3_tell_ines", {"any": [{"flag": "anchor_family"}, CREW]}),
        card("T2_the_rehearsal", {"any": [_q("the_tunnels", 2), {"flag": "undercroft_mapped"}]}),
        card("T3_the_window", {"flag": "undercroft_mapped"}),
    ]


def _codes(via: str) -> list[Goal]:
    codes = {"has_item": "access_codes"}
    if via == "account":
        return [Goal("cool", 40, {"any": [codes, {"value": {"name": "heat", "max": 40}}]}),
                card("W1_on_account", codes)]
    return [card("Z1_the_errand", {"any": [codes, _q("plaza_wages", 1)]}),
            card("Z2_paid_in_a_door", {"any": [codes, {"has_item": "floor87_pass"}, _q("plaza_wages", 2)]}),
            card("Z3_the_intake_office", codes)]


HEATWORK = {"any": [{"has_item": i} for i in ("id_scrub", "cooldown_spoof", "burner_face", "ghost_protocol")]}


def _carry_over(ceiling: int) -> Goal:
    """Heat at the ceiling before the crossing, and, for a pen that must stand under Wanted at the core,
    one piece of heat-work carried over the wire (the far side has no counter; tests/neon_walks.py's
    ``cool(r, 44, carry=1)``)."""
    under = {"value": {"name": "heat", "max": ceiling}}
    ready = {"all": [under, HEATWORK]} if ceiling <= 44 else under
    return Goal("cool", (ceiling, ceiling <= 44), {"any": [ready, {"flag": "lift_reached"}]})


def _provision() -> list[Goal]:
    crossed = {"any": [_q("the_shadow_crossing", 1), {"flag": "lift_reached"}]}
    return [Goal("buy", ("ines_barbosa", "synth_food"), {"any": [FOOD, crossed]}),
            card("X1_plan_it_in_a_bar", crossed)]


def ladder_values(ending: str) -> tuple[str, int, int]:
    """(faction, the patron's offer, the pen's gate) read from the story: the patron card's
    ``reputation`` floor and the ending's ``rated`` clause (spec §4.6; ``LADDERS`` names the faction)."""
    from engine.game import endings

    faction = LADDERS[ending][0]
    deck = _decks()[PATRONS[ending]][1]
    offer = next((int(c["reputation"]["min"]) for c in _top_clauses(deck.when)
                  if isinstance(c, dict) and isinstance(c.get("reputation"), dict)), LADDERS[ending][1])
    body = endings.declared().get(ending) or {}
    gate = LADDERS[ending][2]
    for clause in endings._clause_list(body.get("requires")):
        if isinstance(clause, dict) and isinstance(clause.get("reputation"), dict)                 and clause["reputation"].get("faction") == faction:
            gate = int(clause["reputation"]["min"])
    return faction, offer, gate


def _ladder(ending: str) -> list[Goal]:
    faction, offer, gate = ladder_values(ending)
    patron = PATRONS[ending]
    commissioned = {"thread": {"template": f"commission_{faction}"}}
    return [Goal("labour", (faction, offer), {"any": [{"reputation": {"faction": faction, "min": offer}}, commissioned]}),
            card(patron, commissioned),
            Goal("labour", (faction, gate), {"reputation": {"faction": faction, "min": gate}})]


def _cross_and_descend(ending: str, ceiling: int, *, descend: bool = True) -> list[Goal]:
    goals = [Goal("visit", "the_lift", {"flag": "lift_reached"}, barrier=True),
             card("X2_hands_on_the_winch", {"flag": "crew_committed"}),
             card("AP1_the_minute", {"flag": "appointment_resolved"})]
    if ending == "house_rules":
        goals.append(Goal("settle", "ditas_cut", {"none": [{"thread": {"template": "ditas_cut"}}]}))
    if descend:
        goals.append(Goal("cool", ceiling, {"value": {"name": "heat", "max": ceiling}}))
        goals.append(Goal("visit", "core_hall", {"visited": "core_hall"}, barrier=True))
    else:
        goals.append(Goal("card", "L1_the_doors", {"flag": "nf_walk_away"}, barrier=True))
    return goals


def _path(ending: str) -> Callable[[Any], list[Goal]]:
    """``ending``'s goals, built when a run starts (the thresholds are read from the story then)."""
    return lambda _state: _goals(ending)


def _goals(ending: str) -> list[Goal]:
    """``ending``'s goals in §4.6's order: act one, the toll, the gate, its own, the crew and the
    window, the codes, a ration and X1, the crossing, the lift, the door."""
    ceiling = CEILINGS[ending]
    own: list[Goal] = []
    via = "account" if ending == "long_quiet" else "intake"
    if ending == "quiet_floor":
        own = [*_codes("intake"), *_ladder(ending)]
    elif ending == "beta_city":
        own = [card("B2_the_trial", {"flag": "neotech_trial_one"}),
               card("B3_the_second_protocol", {"flag": "neotech_trial_two"}), *_ladder(ending)]
    elif ending == "standing_order":
        own = [card("C1_his_last_route", _q("the_dead_courier", 1)), card("C2_the_dead_drop", _q("the_dead_courier", 2)),
               card("C3_who_gets_the_manifest", {"quest_completed": "the_dead_courier"}),
               card("B1_the_review_desk", {"flag": "synthsec_statement"}), *_ladder(ending)]
    elif ending == "house_rules":
        _faction, house_offer, house_gate = ladder_values(ending)
        settled = {"none": [{"thread": {"template": "grid_marker", "status": "active"}}]}
        own = [Goal("work", "courier_run", {"any": [{"has_item": "grid_errand_slip"}, settled]}),
               card("M3_the_favour_named", settled),
               card("P1_authenticate", _q("rho_settles_a_provenance", 1)),
               card("P2_return_or_resell", {"quest_completed": "rho_settles_a_provenance"}),
               Goal("labour", ("blackmarket", house_offer), {"any": [{"reputation": {"faction": "blackmarket", "min": house_offer}},
                                                            {"thread": {"template": "commission_blackmarket"}}]}),
               card(PATRONS[ending], {"thread": {"template": "commission_blackmarket"}}),
               Goal("labour", ("blackmarket", house_gate - 6),
                    {"reputation": {"faction": "blackmarket", "min": house_gate - 6}})]
    elif ending == "open_signal":
        own = [card("C1_his_last_route", _q("the_dead_courier", 1)), card("C2_the_dead_drop", _q("the_dead_courier", 2)),
               card("C3_who_gets_the_manifest", {"quest_completed": "the_dead_courier"}),
               Goal("forage", ("dead_drop_shard", 2), {"any": [_q("dead_drops", 1), {"quest_completed": "dead_drops"}]}),
               card("D1_deliver_to_the_line", {"quest_completed": "dead_drops"}),
               card("P1_authenticate", _q("rho_settles_a_provenance", 1)),
               card("P2_return_or_resell", {"quest_completed": "rho_settles_a_provenance"}), *_ladder(ending)]
    elif ending == "long_quiet":
        _faction, offer, gate = ladder_values(ending)
        own = [*_codes("account"), Goal("visit", "deepstate_bunker", {"flag": "bunker_entered"}),
               Goal("labour", ("deepstate", offer), {"any": [{"reputation": {"faction": "deepstate", "min": offer}},
                                                             {"thread": {"template": "commission_deepstate"}}]}),
               card(PATRONS[ending], {"thread": {"template": "commission_deepstate"}}),
               Goal("settle", "wrens_price", {"any": [{"none": [{"thread": {"template": "wrens_price"}}]},
                                                      {"reputation": {"faction": "deepstate", "min": gate}}]}),
               Goal("labour", ("deepstate", gate), {"reputation": {"faction": "deepstate", "min": gate}})]
    tail = [*_spine_crew_and_window(),
            *([] if ending in ("quiet_floor", "long_quiet") else _codes(via)),
            _carry_over(ceiling),
            *_provision(),
            *_cross_and_descend(ending, ceiling, descend=ending != "walk_away")]
    return [*_spine_act_one(), *_spine_gate(), *own, *tail]


DRIFTER, HUNTED_POLICY, WANDERER = "drifter", "hunted", "wanderer"
UNIFORM = (DRIFTER, HUNTED_POLICY, WANDERER)


def _policies() -> dict[str, Policy]:
    out: dict[str, Policy] = {}
    for ending in ("quiet_floor", "beta_city", "standing_order", "house_rules", "open_signal", "long_quiet",
                   "blackout", "walk_away"):
        prefer = {c: [b] for c, b in WRITERS[ending].items()}
        out[ending] = Policy(ending, ending, prefer, _path(ending), True)
    out[FAIL_FORWARD] = Policy(FAIL_FORWARD, FAIL_FORWARD, {}, None, False)
    out[DRIFTER] = Policy(DRIFTER, "", {}, None, True)
    out[HUNTED_POLICY] = Policy(HUNTED_POLICY, "", {}, None, False)
    out[WANDERER] = Policy(WANDERER, "", {}, None, False)
    return out


POLICIES: dict[str, Policy] = _policies()


# ---------------------------------------------------------------------------
# One run
# ---------------------------------------------------------------------------


@dataclass
class RunReport:
    policy: str
    seed: int
    ending: str = ""
    door: str = ""                                            # "<deck>/<beat>" or "death"
    turns: int = 0
    days: int = 0
    waits: list[tuple[str, float]] = field(default_factory=list)       # (card id, hours) per pursuit
    gave_up: list[str] = field(default_factory=list)                    # cards waited on past 24 h
    heat_tier_by_day: list[str] = field(default_factory=list)
    heat_peak: int = 0
    refusals: dict[str, int] = field(default_factory=dict)              # "<from>><to>:<clause>" -> count
    weather_days: dict[str, int] = field(default_factory=dict)
    storm_waits: int = 0
    storm_wait_hours: list[float] = field(default_factory=list)
    storm_blocked_day: int = 0                                          # the last day a storm alone held the crossing
    knockouts: int = 0
    terminal: bool = False
    threads: dict[str, dict[str, int]] = field(default_factory=dict)    # "<template>/<variant>" -> {sealed, settled, cut, broken}
    commissions_at_lock: list[str] = field(default_factory=list)
    standings_at_lock: dict[str, int] = field(default_factory=dict)
    appointment: tuple[str, int] = ("", 0)
    labour_days: dict[str, int] = field(default_factory=dict)            # days a shift of the job PAID
    shift_days: dict[str, int] = field(default_factory=dict)             # days a shift of the job was worked
    lift_day: int = 0
    crossings: dict[str, int] = field(default_factory=dict)              # "wire" / "undercroft"
    cards: list[str] = field(default_factory=list)
    counterfactual_lines: int = 0
    side_flags: list[str] = field(default_factory=list)                 # the_wrong_tray's flags raised as simulate.py does
    no_pen_at_lift: bool = False                                        # m6 (a): stood at the lift with no pen open
    hunted_reached: bool = False
    burned_reached: bool = False
    debts_broken: int = 0
    knockout_log: list[tuple[int, str, str]] = field(default_factory=list)  # (day, where it began, the last move)
    legs: dict[str, int] = field(default_factory=dict)                  # "<danger band>/<heat tier>" -> legs walked
    encounters: dict[str, int] = field(default_factory=dict)            # "<danger band>/<heat tier>" -> scenes opened
    encounter_ids: dict[str, int] = field(default_factory=dict)         # encounter id -> scenes opened

    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


PENS = ("quiet_floor", "beta_city", "standing_order", "house_rules", "open_signal", "long_quiet", "blackout")


class _Run:
    """One run of one policy on one seed."""

    def __init__(self, policy: Policy, seed: int, cap: int, echoes: bool) -> None:
        from engine.game.procgen import new_game_state
        from engine.games import registry
        from engine.memory.ledger import StoryLedger

        self.policy, self.cap, self.echoes = policy, cap, echoes
        self.state = new_game_state(seed=seed, location_id=registry.get(SLUG).entry_location)
        self.ledger = StoryLedger()
        self.rep = RunReport(policy=policy.name, seed=seed)
        self.stream = f"crossing.policy.{policy.name}"
        self.goals = policy.targets(self.state) if policy.targets else []
        # the pursuit
        self.target: Optional[tuple[str, str]] = None      # (card id or "@<objective>", place)
        self.arrived_at: Optional[float] = None            # clock hours when the runner stood at the target's place
        self.blocked: dict[str, float] = {}                # target -> clock hours it may be pursued again
        self.storm_since: Optional[float] = None
        self.day = int(self.state.world_day)
        self.labour: dict[str, set[int]] = {}
        self.shifts: dict[str, set[int]] = {}
        self.last_place = self.state.location_id
        self.waited_out: str = ""                          # a card answered not_yet here: step out and back
        self.knocked = 0
        self.last_move = ""

    # -- reading ------------------------------------------------------------------------------------

    def rng(self) -> Any:
        from engine.game.rng import world_rng

        return world_rng(self.state, self.stream)

    def holds(self, condition: Any) -> bool:
        return _holds(self.state, condition, self.ledger)

    def heat(self) -> float:
        from engine.state.active import store_for

        return float(store_for(self.state).get("heat"))

    def gold(self) -> int:
        return int(self.state.stats.gold)

    def hours(self) -> float:
        return float(self.state.world_clock_hours)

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
        self.last_move = f"{intent.get('action')}:{intent.get('target')}"
        leg = self._leg_key(str(intent.get("target") or "")) if intent.get("action") == "travel" else ""
        with active_engine(engine):
            receipts = execute_intent(intent, engine, overlay=overlay)
        if leg:
            self._count_leg(leg)
        return receipts[0] if receipts else {}

    def _leg_key(self, there: str) -> str:
        """``"<danger band>/<heat tier>"`` for the leg from here to ``there``, read before the walk; "" for no
        road (and for a scene already open, which a walk does not replace)."""
        from engine.game import encounter
        from engine.game.locations import get_edge

        edge = get_edge(self.state.location_id, there)
        if edge is None or encounter.active(self.state):
            return ""
        return f"{danger_band(int(edge.get('danger_dc', 0) or 0))}/{tier_of(self.heat())}|{self.state.location_id}"

    def _count_leg(self, key: str) -> None:
        """A leg walked (the runner stands somewhere else), and the scene it opened, if any."""
        from engine.game import encounter

        key, _, origin = key.partition("|")
        if self.state.location_id == origin:
            return
        self.rep.legs[key] = self.rep.legs.get(key, 0) + 1
        if encounter.active(self.state):
            self.rep.encounters[key] = self.rep.encounters.get(key, 0) + 1
            scene = str(self.state.encounter.get("id") or "")
            self.rep.encounter_ids[scene] = self.rep.encounter_ids.get(scene, 0) + 1

    def offered(self, action: str) -> list[str]:
        """The narrator's targets for ``action`` now (``legal_intents``' own builder for the free verbs,
        read alone: the catalogue's other verbs cost a counter's quotes each)."""
        from engine.game import intents

        builder = {"travel": intents._travel, "work": intents._work, "forage": intents._forage}.get(action)
        if builder is not None and not intents._card_open(self.state) and not intents._scene_open(self.state):
            verb = builder(self.state)
        else:
            verb = next((v for v in intents.legal_intents(self.state) if v.action == action), None)
        return [t for t, _ in verb.options] if verb is not None else []

    def overlay_rows(self, action: str) -> list[str]:
        """The overlay's rows for ``action`` (``overlay_targets``' builder for that verb alone); none for a
        counter's verbs where nobody keeps a counter."""
        from engine.game import intents, trade

        if action in ("buy", "sell") and not trade.vendors_at(self.state.location_id, state=self.state):
            return []
        try:
            return [str(row[0]) for row in intents._OVERLAY_ROWS[action](self.state)]
        except Exception:  # noqa: BLE001 -- as overlay_targets: one verb's rows never cost the turn
            return []

    def tick(self) -> None:
        """One turn spent: the day-end records and the peak."""
        from engine.game import endings

        self.rep.turns += 1
        from engine.state.active import store_for

        knocked = int(store_for(self.state).get("knockouts") or 0)
        if knocked > self.knocked or (self.state.ended and len(self.rep.knockout_log) <= knocked):
            self.rep.knockout_log.append((int(self.state.world_day), self.last_place, self.last_move))
        self.knocked = knocked
        self.last_place = self.state.location_id
        heat = self.heat()
        self.rep.heat_peak = max(self.rep.heat_peak, int(heat))
        self.rep.hunted_reached = self.rep.hunted_reached or heat >= HUNTED
        self.rep.burned_reached = self.rep.burned_reached or heat >= BURNED
        while self.day < int(self.state.world_day):
            self.day += 1
            self.rep.heat_tier_by_day.append(tier_of(heat))
            for event in WEATHER:
                if self.holds({"event_active": event}):
                    self.rep.weather_days[event] = self.rep.weather_days.get(event, 0) + 1
        if not self.rep.lift_day and self.state.flags.get("lift_reached"):
            self.rep.lift_day = int(self.state.world_day)
            report = endings.eligible(self.state, ledger=self.ledger)
            self.rep.no_pen_at_lift = not any(p in report.eligible for p in PENS)
        if not self.rep.appointment[0] and self.state.flags.get("appointment_resolved"):
            answer = next((a for a in ("kept", "broken", "proxy", "missed")
                           if self.state.flags.get(f"appointment_{a}")), "resolved")
            self.rep.appointment = (answer, int(self.state.world_day))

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
        if self.target and self.target[0] == current.id:
            self.rep.waits.append((current.id, round(self.hours() - (self.arrived_at or self.hours()), 2)))
            self.target, self.arrived_at = None, None
        if chosen == "not_yet":
            self.waited_out = current.id
            self.blocked[current.id] = self.hours() + 6.0
        if not locked_before and self.locked():
            self.rep.door = f"{_decks()[current.id][0]}/{chosen}"
        self.tick()
        if pre is not None and counterfactuals.run_pass(shim, pre, intent, [], receipts=None) is not None:
            self.rep.counterfactual_lines += 1

    def choose(self, card_id: str, offered: list[str]) -> str:
        """The beat: a writer by name, else the best for the ending's clauses, else uniform among ties."""
        if len(offered) == 1:
            return offered[0]
        name = self.policy.name
        if name in (DRIFTER, WANDERER):
            return offered[self.rng().randrange(len(offered))]
        for beat in self.policy.prefer.get(card_id, []):
            if beat in offered:
                return beat
        if name in (HUNTED_POLICY, FAIL_FORWARD):
            scores = [heat_paid(_beat(card_id, b)) for b in offered]
        else:
            want = aims(self.policy.target)
            scores = [help_score(_effects_of(_beat(card_id, b)), want) for b in offered]
        best = max(scores)
        top = [b for b, s in zip(offered, scores) if s >= best - 1e-9]
        return top[self.rng().randrange(len(top))]

    def answer_encounter(self) -> None:
        offered = self.offered("encounter")
        if not offered:
            return
        if self.policy.name in UNIFORM or self.policy.name == FAIL_FORWARD:
            pick = offered[self.rng().randrange(len(offered))]
        else:
            pick = offered[0]
        self.intent({"action": "encounter", "target": pick})
        self.tick()

    # -- moving ---------------------------------------------------------------------------------------

    def _edge_hours(self, a: str, b: str) -> float:
        from engine.game.locations import get_edge

        edge = get_edge(a, b) or {}
        return float(edge.get("hours", 1) or 0) + float(edge.get("minutes", 0) or 0) / 60.0 or 1.0

    def route(self, goal: str, *, gated: bool = True) -> Optional[list[str]]:
        """The fewest hours from here to ``goal`` over known places, through open roads (``gated``) or
        any road; ``hunted`` takes the undercroft's road out when it is open."""
        from engine.game.locations import get_edge, is_known, neighbours, road_refusal

        start = self.state.location_id
        if start == goal:
            return []
        avoid_wire = self.policy.name == HUNTED_POLICY and self.holds({"flag": "undercroft_mapped"})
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
                if there != goal and not is_known(self.state, there):
                    continue
                if there == goal and not is_known(self.state, there) and gated:
                    continue
                if gated and road_refusal(self.state, here, there):
                    continue
                if avoid_wire and (here, there) == ("synthsec_gridpoint", "shadow_crossing"):
                    continue
                heapq.heappush(frontier, (cost + self._edge_hours(here, there), there, path + [there]))
        return None

    def failing_clauses(self, a: str, b: str) -> list[str]:
        from engine.game.locations import get_edge

        requires = (get_edge(a, b) or {}).get("requires")
        clauses = requires.get("all") if isinstance(requires, dict) and "all" in requires else [requires]
        return [str(c.get("id") or "default") for c in clauses or []
                if isinstance(c, dict) and not self.holds(c)]

    def toward(self, goal: str) -> bool:
        """One leg toward ``goal``. False when no open road leads there (a refusal met is counted, and a
        storm that alone closes the next leg is waited out here, which also returns True)."""
        steps = self.route(goal)
        if steps is None:
            ideal = self.route(goal, gated=False)
            if not ideal:
                return False
            here = self.state.location_id
            failing = self.failing_clauses(here, ideal[0])
            for clause in failing:
                key = f"{here}>{ideal[0]}:{clause}"
                self.rep.refusals[key] = self.rep.refusals.get(key, 0) + 1
            if failing == ["sky"]:
                if self.storm_since is None:
                    self.storm_since = self.hours()
                    self.rep.storm_waits += 1
                self.rep.storm_blocked_day = int(self.state.world_day)
                self.rest("rest_short")
                return True
            return False
        if not steps:
            return True
        self.step(steps[0])
        return True

    def step(self, there: str) -> None:
        here = self.state.location_id
        receipt = self.intent({"action": "travel", "target": there})
        if self.storm_since is not None and not self.holds({"event_active": "storm"}):
            self.rep.storm_wait_hours.append(round(self.hours() - self.storm_since, 2))
            self.storm_since = None
        if receipt.get("success") and there == "shadow_crossing" and here in CROSSING_ROADS:
            road = CROSSING_ROADS[here]
            self.rep.crossings[road] = self.rep.crossings.get(road, 0) + 1
        self.waited_out = ""
        self.tick()

    def rest(self, kind: str = "rest_short") -> None:
        self.intent({"action": "rest", "target": kind})
        if self.storm_since is not None and not self.holds({"event_active": "storm"}):
            self.rep.storm_wait_hours.append(round(self.hours() - self.storm_since, 2))
            self.storm_since = None
        self.tick()

    def step_out(self) -> None:
        """Out to the nearest open neighbour and back ("once a visit")."""
        roads = self.offered("travel")
        if roads:
            self.step(sorted(roads)[0])
        else:
            self.rest()

    # -- the living routine ---------------------------------------------------------------------------

    def _food(self) -> str:
        from engine.game import inventory

        best = ""
        for item in self.state.inventory:
            if inventory.is_edible(item.id) and item.id not in ("sump_coffee", "synth_beer"):
                if not best or inventory.value_of(item.id) > inventory.value_of(best):
                    best = item.id
        return best

    def _meals(self) -> int:
        from engine.game import inventory

        return sum(i.qty for i in self.state.inventory
                   if inventory.is_edible(i.id) and i.id not in ("sump_coffee", "synth_beer"))

    def living(self) -> bool:
        """The shared upkeep (spec §10.1). True when it spent the turn."""
        from engine.game import inventory, threads, trade

        state = self.state
        if state.hunger >= HUNGRY and self._food():
            self.intent({"action": "eat", "target": self._food()})
            self.tick()
            return True
        if state.stats.stamina < TIRED:
            self.rest("sleep_bed")
            return True
        if state.stats.hp * 3 <= state.stats.max_hp and inventory.holds(state, "medkit"):
            self.intent({"action": "use", "target": "medkit"}, overlay=True)
            self.tick()
            return True
        # A Debt settled on the paper as soon as its terms can be met.
        for thread in threads.active(state):
            if "Debt" in (thread.get("tags") or []) and threads.can_discharge(state, thread) \
                    and str(thread.get("id")) in self.overlay_rows("discharge"):
                self.intent({"action": "discharge", "target": str(thread["id"])}, overlay=True)
                self.tick()
                return True
        # A Debt whose terms want an item a shift posted here pays in kind: that shift.
        for thread in threads.active(state):
            if "Debt" not in (thread.get("tags") or []):
                continue
            wanted = _items_in(thread.get("discharge_requires"))
            for job_id in self.offered("work"):
                if wanted & _in_kind(job_id) and not any(inventory.holds(state, i) for i in wanted):
                    self.work(job_id)
                    return True
        # Sell the pack where a buyer stands (the whole pack, one turn).
        rows = [r for r in self.overlay_rows("sell") if r.partition("/")[2] not in needed_items()
                and not inventory.has_tag(r.partition("/")[2], "heatwork")
                and not inventory.is_edible(r.partition("/")[2]) and r.partition("/")[2] != "medkit"]
        if rows:
            sold = 0
            for _ in range(40):
                rows = [r for r in self.overlay_rows("sell") if r.partition("/")[2] not in needed_items()
                        and not inventory.has_tag(r.partition("/")[2], "heatwork")
                        and not inventory.is_edible(r.partition("/")[2]) and r.partition("/")[2] != "medkit"]
                if not rows:
                    break
                if not self.intent({"action": "sell", "target": rows[0]}, overlay=True).get("success"):
                    break
                sold += 1
            if sold:
                self.tick()
                return True
        # Food where food is sold, when fewer than two meals are carried: stocked to three (the far side
        # of the wire has no counter).
        if self._meals() < 2:
            buys = self.overlay_rows("buy")
            for item in ("synth_food", "sealed_ration", "protein_paste"):
                row = next((r for r in buys if r.endswith(f"/{item}")), "")
                if row:
                    price = int(trade.quote(state, row.partition("/")[0], item).get("total") or 0)
                    if price and self.gold() >= price + 50:
                        for _ in range(3 - self._meals()):
                            if self.gold() < price + 50:
                                break
                            self.intent({"action": "buy", "target": row}, overlay=True)
                        self.tick()
                        return True
        # Nothing to eat and getting hungry: to the nearest counter that sells food.
        if self._meals() == 0 and state.hunger >= 40 and self.gold() >= 60 and self.restock():
            return True
        if state.stats.hp * 2 <= state.stats.max_hp and not inventory.holds(state, "medkit"):
            row = next((r for r in self.overlay_rows("buy") if r.endswith("/medkit")), "")
            if row and self.gold() >= 400:
                self.intent({"action": "buy", "target": row}, overlay=True)
                self.tick()
                return True
        if self.gold() < POOR:
            jobs = self.offered("work")
            if jobs:
                self.work(jobs[0])
                return True
        if self.policy.heatwork and self.heat() >= HUNTED and self.cool_here(HUNTED - 1, cheapest=self.policy.name == DRIFTER):
            return True
        return False

    def restock(self) -> bool:
        """A leg toward the nearest food counter, or a wait at it for its keeper. False when none is
        reachable (the far side of the wire)."""
        from engine.game import trade

        places = sorted({trade.vendor_location(v) for v in sellers("synth_food")})
        reachable = [(sum(self._edge_hours(a, b) for a, b in zip([self.state.location_id, *r], r)), p)
                     for p in places for r in [self.route(p)] if r is not None]
        if not reachable:
            return False
        _hours, place = min(reachable)
        if self.state.location_id == place:
            self.rest()                    # the keeper is not behind the counter yet
            return True
        return self.toward(place)

    def work(self, job_id: str) -> None:
        from engine.game import economy

        before = self.gold()
        receipt = self.intent({"action": "work", "target": job_id})
        self.shifts.setdefault(job_id, set()).add(int(self.state.world_day))
        if receipt.get("success") is not False and self.gold() > before:
            self.labour.setdefault(job_id, set()).add(int(self.state.world_day))
        _ = economy
        self.tick()

    # -- heat-work ------------------------------------------------------------------------------------

    def _heatwork(self) -> list[tuple[int, str]]:
        """(price, item) for each heat-work row on offer here, cheapest first."""
        from engine.game import inventory, trade

        out = []
        for row in self.overlay_rows("buy"):
            npc, _, item = row.partition("/")
            if inventory.has_tag(item, "heatwork"):
                quote = trade.quote(self.state, npc, item)
                if quote.get("ok", True) and quote.get("total"):
                    out.append((int(quote["total"]), row))
        return sorted(out)

    def cool_here(self, ceiling: float, *, cheapest: bool = False) -> bool:
        """Heat-work from the kit: a carried item used, or one bought here and used. True when it spent
        the turn."""
        from engine.game import inventory

        if self.heat() <= ceiling:
            return False
        carried = sorted((inventory.value_of(i.id), i.id) for i in self.state.inventory
                         if inventory.has_tag(i.id, "heatwork"))
        if carried:
            item = carried[0][1] if cheapest else carried[-1][1]
            self.intent({"action": "use", "target": item}, overlay=True)
            self.tick()
            return True
        rows = [(p, r) for p, r in self._heatwork() if p <= self.gold()]
        if not rows:
            return False
        if not cheapest:
            need = self.heat() - ceiling
            fits = [(p, r) for p, r in rows if self._cools(r) >= need]
            rows = fits[:1] or rows[-1:]
        self.intent({"action": "buy", "target": rows[0][1]}, overlay=True)
        item = rows[0][1].partition("/")[2]
        if inventory.holds(self.state, item):
            self.intent({"action": "use", "target": item}, overlay=True)
        self.tick()
        return True

    def _cools(self, row: str) -> float:
        from engine.game import inventory

        spec = inventory.use_spec(row.partition("/")[2]) or {}
        return -sum(float(e.get("delta") or 0) for e in spec.get("effects") or []
                    if e.get("type") == "value" and e.get("name") == "heat")

    def can_afford_heatwork(self) -> bool:
        from engine.game import inventory, trade

        cheapest = min((int(inventory.value_of(i)) for i in ("id_scrub",)), default=0)
        _ = trade
        return self.gold() >= int(cheapest * 1.15 * 1.5) + 1

    # -- the pursuit ----------------------------------------------------------------------------------

    def pursue(self, key: str, place: str, deck_id: str = "") -> bool:
        """One action toward ``key`` at ``place``: a leg, or a wait there. False when it cannot be reached."""
        here = self.state.location_id
        if place and here != place:
            self.arrived_at = None
            if self.waited_out and self.waited_out == key:
                self.waited_out = ""
            return self.toward(place)
        if self.target is None or self.target[0] != key:
            self.target = (key, place)
            self.arrived_at = self.hours()
        if self.arrived_at is None:
            self.arrived_at = self.hours()
        if deck_id and _spent(self.state, deck_id):
            # Answered not_yet (or a sequence card answered) on this visit: out and back in.
            self.step_out()
            return True
        if self.hours() - self.arrived_at >= WAIT_GIVE_UP_HOURS:
            self.rep.gave_up.append(key)
            self.blocked[key] = self.hours() + WAIT_GIVE_UP_HOURS
            self.target, self.arrived_at = None, None
            return False
        self.rest("rest_short")
        return True

    def free_action(self) -> None:
        """Nothing pending: a uniform choice of work, forage, sell or rest (the drifter's rule). Uniform over
        the VERBS, each with its first offered target (the controller's ruling, v0.28.0 T9 review): a
        posting rarely offers two jobs, a place one forage ground."""
        options: list[tuple[str, str]] = [("rest", "rest_short")]
        options += [("work", j) for j in self.offered("work")[:1]]
        options += [("forage", f) for f in self.offered("forage")[:1]]
        sells = [r for r in self.overlay_rows("sell") if r.partition("/")[2] not in needed_items()]
        options += [("sell", s) for s in sells[:1]]
        action, target = options[self.rng().randrange(len(options))]
        if action == "work":
            self.work(target)
            return
        if action == "sell":
            self.intent({"action": "sell", "target": target}, overlay=True)
            self.tick()
            return
        if action == "forage":
            self.intent({"action": "forage", "target": target})
            self.tick()
            return
        self.rest(target)

    def uniform_pursuit(self) -> None:
        """The drifter's, hunted's and the fail-forward's: a target drawn from the pending cards and
        objectives, pursued until dealt, given up or no longer pending."""
        if self.policy.name == FAIL_FORWARD and (self.heat() >= BURNED or self.holds(
                {"thread": {"tag": "Debt", "status": "broken", "min_count": 2}})):
            if self.pursue("Z0_the_closed_counter", "the_grid", "z0_the_closed_counter"):
                return
        if self.policy.name == DRIFTER and self.heat() >= HUNTED and self.gold() >= 260 \
                and self.state.location_id != "the_grid" and not self.holds({"value": {"name": "heat", "min": BURNED}}):
            if self.toward("the_grid"):
                return
        pool = self.pool()
        if self.target is not None and self.target[0] not in {k for k, _p, _d in pool}:
            self.target, self.arrived_at = None, None
        if self.target is None and pool:
            preferred: list[tuple[str, str, str]] = []
            if self.policy.name in (HUNTED_POLICY, FAIL_FORWARD):
                # Running hot on purpose: the cards that pay heat first (and, for hunted, the tunnels).
                preferred = [row for row in pool if _card_pays_heat(row[0])
                             or (self.policy.name == HUNTED_POLICY and row[0] in TUNNELS)]
            choices = preferred or pool
            key, place, _deck = choices[self.rng().randrange(len(choices))]
            self.target = (key, place)
            self.arrived_at = self.hours() if self.state.location_id == place or not place else None
        if self.target is not None:
            key, place = self.target
            deck_id = next((d for k, _p, d in pool if k == key), "")
            if self.pursue(key, place, deck_id):
                return
            self.blocked[key] = self.hours() + WAIT_GIVE_UP_HOURS
            self.target, self.arrived_at = None, None
        self.free_action()

    def pool(self) -> list[tuple[str, str, str]]:
        """(card id or "@<objective>", place, deck id) over pending decks and objectives not blocked."""
        now = self.hours()
        rows = [(card_of(d), p, d) for d, p in pending(self.state)]
        rows += [(f"@{k}", p, "") for k, p in objectives(self.state)]
        return [r for r in rows if r[0] and self.blocked.get(r[0], -1.0) <= now]

    def idle(self) -> None:
        """An ending policy with no goal it can act on now (a ladder's shift spent for the day, a person
        not due): a night's sleep after dark, else two hours off its feet, where it stands."""
        hour = int(self.state.world_hour)
        self.rest("sleep_bed" if hour >= 20 or hour < 5 else "rest_short")

    def wander(self) -> None:
        roads = self.offered("travel")
        if roads:
            self.step(roads[self.rng().randrange(len(roads))])
        else:
            self.rest()

    # -- the goals (an ending's path) -------------------------------------------------------------------

    def goal_action(self) -> bool:
        """The first goal not done that can be acted on now, acted on. False when none can."""
        open_before = False
        for goal in self.goals:
            if self.holds(goal.done):
                continue
            if goal.barrier and open_before:
                return False
            open_before = True
            if self.act(goal):
                return True
        return False

    def act(self, goal: Goal) -> bool:
        kind, arg = goal.kind, goal.arg
        now = self.hours()
        if kind == "card":
            deck_id = _decks().get(arg, ("", None))[0]
            if self.blocked.get(arg, -1.0) > now:
                return False
            if any(d == deck_id for d, _p in pending(self.state)) or (self.waited_out == arg):
                deck = _decks()[arg][1]
                if self.pursue(arg, _place_of(deck.when), deck_id):
                    return True
                return False
            return self.meet(_decks()[arg][1].when)
        if kind == "visit":
            if self.state.location_id == arg:
                return False
            return self.toward(arg)
        if kind == "labour":
            faction, _floor = arg
            return self.labour_for(faction)
        if kind == "work":
            return self.work_at(str(arg))
        if kind == "forage":
            item, qty = arg
            return self.forage_for(item, qty)
        if kind == "buy":
            vendor, item = arg
            return self.buy_from(vendor, item)
        if kind == "cool":
            if not self.policy.heatwork:
                return False
            ceiling, carry = arg if isinstance(arg, tuple) else (arg, False)
            if self.cool_to(float(ceiling)):
                return True
            if carry and not self.holds(HEATWORK):
                return self.buy_from("mira_vex", "cooldown_spoof") if self.heat() < BURNED else False
            return False
        if kind == "settle":
            return self.settle(str(arg))
        return False

    def meet(self, when: Any) -> bool:
        """Meet one clause of a card's ``when:`` a verb can meet (set aside: place, person, hour)."""
        for clause in _top_clauses(_strip(when, PLACE_KEYS)):
            if not isinstance(clause, dict) or self.holds(clause):
                continue
            got = clause.get("has_item")
            if got:
                item = str(got.get("id")) if isinstance(got, dict) else str(got)
                qty = int(got.get("qty", 1)) if isinstance(got, dict) else 1
                if self.forage_for(item, qty) or self.buy_any(item):
                    return True
                continue
            if "any" in clause:
                for option in clause["any"]:
                    got = option.get("has_item") if isinstance(option, dict) else None
                    if got and self.buy_any(str(got)):
                        return True
                continue
            value = clause.get("value")
            if isinstance(value, dict) and value.get("name") == "credits" and "min" in value:
                if self.earn():
                    return True
                continue
            if isinstance(value, dict) and value.get("name") == "heat" and "max" in value:
                if self.policy.heatwork and self.cool_to(float(value["max"])):
                    return True
                continue
            rep = clause.get("reputation")
            if isinstance(rep, dict) and "min" in rep:
                if self.labour_for(str(rep.get("faction"))):
                    return True
        return False

    def labour_for(self, faction: str) -> bool:
        from engine.game import economy

        for job_id in jobs_of(faction):
            if economy.shifts_worked(self.state, job_id) >= 1 or economy.shifts_worked(self.state) >= 2:
                continue
            place = str((economy.get_job(job_id) or {}).get("location_id") or "")
            if self.state.location_id != place:
                if self.route(place) is None:
                    continue
                return self.toward(place)
            if job_id in self.offered("work"):
                self.work(job_id)
                return True
            # Posted here but not open at this hour: wait for it (bounded by the day's end).
            if self.blocked.get(f"job:{job_id}", -1.0) > self.hours():
                continue
            if self.target is None or self.target[0] != f"job:{job_id}":
                self.target, self.arrived_at = (f"job:{job_id}", place), self.hours()
            if self.hours() - (self.arrived_at or self.hours()) >= WAIT_GIVE_UP_HOURS:
                self.blocked[f"job:{job_id}"] = self.hours() + WAIT_GIVE_UP_HOURS
                self.target = None
                continue
            self.rest()
            return True
        return False

    def work_at(self, job_id: str) -> bool:
        """A shift of ``job_id`` at its posting, once a day (waiting there for its hours)."""
        from engine.game import economy

        if economy.shifts_worked(self.state, job_id) >= 1 or economy.shifts_worked(self.state) >= 2:
            return False
        place = str((economy.get_job(job_id) or {}).get("location_id") or "")
        if self.state.location_id != place:
            return self.toward(place) if self.route(place) is not None else False
        if job_id in self.offered("work"):
            self.work(job_id)
            return True
        return self.pursue(f"job:{job_id}", place)

    def earn(self) -> bool:
        jobs = self.offered("work")
        if jobs:
            self.work(jobs[0])
            return True
        return False

    def forage_for(self, item: str, qty: int) -> bool:
        from engine.game import inventory

        if inventory.quantity(self.state, item) >= qty:
            return False
        places = [p for p in forage_places(item) if self.route(p) is not None]
        if not places:
            return False
        if self.state.location_id not in places:
            best = min(places, key=lambda p: (len(self.route(p) or []), p))
            return self.toward(best)
        grounds = self.offered("forage")
        if not grounds:
            self.rest()           # stamina: the forage verb wants legs under it
            return True
        self.intent({"action": "forage", "target": grounds[0]})
        self.tick()
        return True

    def buy_any(self, item: str) -> bool:
        return any(self.buy_from(v, item) for v in sellers(item)[:1]) if item else False

    def buy_from(self, vendor: str, item: str) -> bool:
        from engine.game import trade

        place = trade.vendor_location(vendor)
        if self.state.location_id != place:
            if self.route(place) is None:
                return False
            return self.toward(place)
        row = f"{vendor}/{item}"
        if row in self.overlay_rows("buy"):
            price = int(trade.quote(self.state, vendor, item).get("total") or 0)
            if price > self.gold():
                return self.earn()
            self.intent({"action": "buy", "target": row}, overlay=True)
            self.tick()
            return True
        return self.pursue(f"vendor:{vendor}", place)

    def cool_to(self, ceiling: float) -> bool:
        if self.heat() <= ceiling:
            return False
        if self.cool_here(ceiling):
            return True
        if self.heat() >= BURNED:
            return False                  # Mira shows a burned runner the door: no heat-work for them
        if self.state.location_id != "the_grid":
            return self.toward("the_grid") if self.gold() >= 300 else self.earn()
        return self.pursue("vendor:mira_vex", "the_grid") if self.gold() >= 300 else self.earn()

    def settle(self, template: str) -> bool:
        from engine.game import threads

        live = [t for t in threads.active(self.state) if t.get("template") == template]
        if not live:
            return False
        thread = live[-1]
        if threads.can_discharge(self.state, thread) and str(thread["id"]) in self.overlay_rows("discharge"):
            self.intent({"action": "discharge", "target": str(thread["id"])}, overlay=True)
            self.tick()
            return True
        return self.earn() if self.gold() < 1600 else False

    # -- the side quest ----------------------------------------------------------------------------------

    def side_flag(self) -> bool:
        from engine.game.clock import advance_time
        from engine.game.quests import QuestEngine, load_quests

        quest = load_quests().get(SIDE_QUEST) or {}
        flags = [f for s in quest.get("stages") or [] for f in s.get("narrative_flags") or []]
        allowed = sorted(set(flags) & set(QuestEngine.allowed_narrative_flags(self.state)))
        allowed = [f for f in allowed if not self.state.flags.get(f)]
        if not allowed:
            return False
        flag = allowed[self.rng().randrange(len(allowed))]
        QuestEngine.set_narrative_flag(self.state, flag)
        advance_time(self.state, 0.5)
        self.rep.side_flags.append(flag)
        self.tick()
        return True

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
            if self.side_flag():
                continue
            name = self.policy.name
            if name == WANDERER:
                self.wander()
            elif self.goals:
                if not self.goal_action():
                    self.idle()
            else:
                self.uniform_pursuit()


def run(policy: Policy, seed: int, *, cap: int = CAP, echoes: Optional[bool] = None) -> RunReport:
    """One run: a new game at the entry, then turns until a lock, a terminal death or the cap."""
    from engine.game import endings, reputation, threads
    from engine.state.active import store_for

    _ensure_active()
    with _steady_items():
        one = _Run(policy, seed, cap, True if echoes is None else echoes)
        one.play()
    state, rep = one.state, one.rep
    locked = endings.locked(state)
    rep.ending = "" if locked == endings.NONE_ID else locked
    rep.days = int(state.world_day)
    rep.knockouts = int(store_for(state).get("knockouts") or 0)
    rep.terminal = bool(state.ended) and not rep.door
    if rep.ending and not rep.door:
        rep.door = "death" if rep.terminal or state.ended else ""
    rep.labour_days = {job: len(days) for job, days in sorted(one.labour.items())}
    rep.shift_days = {job: len(days) for job, days in sorted(one.shifts.items())}
    rep.commissions_at_lock = sorted(str(t.get("template")) for t in threads.active(state)
                                     if str(t.get("template", "")).startswith("commission_"))
    rep.standings_at_lock = {f: int(reputation.get(state, f)) for f in FACTIONS}
    for thread in state.threads:
        negotiated = list(thread.get("negotiated") or [])
        key = f"{thread.get('template')}/{negotiated[-1] if negotiated else ''}"
        row = rep.threads.setdefault(key, {})
        row["sealed"] = row.get("sealed", 0) + 1
        status = str(thread.get("status") or "")
        detail = " ".join(str(h.get("detail") or "") for h in thread.get("history") or []
                          if h.get("event") == status)
        if status == threads.STATUS_DISCHARGED:
            status = "settled"
        elif status == threads.STATUS_BROKEN and detail.startswith("cut with "):
            status = "cut"
        elif status == threads.STATUS_BROKEN:
            status = "broken_unpaid" if "came due" in detail else "broken"
            if "Debt" in (thread.get("tags") or []):
                rep.debts_broken += 1
        row[status] = row.get(status, 0) + 1
    return rep


def _ensure_active() -> None:
    from engine.games import registry

    try:
        if registry.active_slug() == SLUG:
            return
    except Exception:  # noqa: BLE001 -- nothing active yet
        pass
    registry.activate(SLUG)


@contextmanager
def _steady_items() -> Iterator[None]:
    """For the length of a run (or a report): the item files' fingerprint read once per directory. A
    measurement edits no content, and ``inventory._fingerprint`` stats every item file on every item read
    (half a run's time in ``nt.stat``); the key, and so every cached read, is the one the engine would
    compute. The engine's own function is put back in ``finally``, so nothing outlives the call (a later
    caller in the same process sees an item edit). Re-entrant: an inner use inside an outer one is a no-op."""
    from engine.game import inventory

    if getattr(inventory._fingerprint, "_crossing_steady", False):
        yield
        return
    original = inventory._fingerprint
    memo: dict[str, Any] = {}

    def steady(directory: Path) -> Any:
        key = str(directory)
        if key not in memo:
            memo[key] = original(directory)
        return memo[key]

    steady._crossing_steady = True  # type: ignore[attr-defined]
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


def _summary(policy: Policy, rows: list[RunReport]) -> dict[str, Any]:
    from engine.game import economy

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
        for card_id in row.gave_up:
            gave_up[card_id] = gave_up.get(card_id, 0) + 1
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
    tiers: dict[str, int] = {}
    days_total = 0
    for row in rows:
        for tier in row.heat_tier_by_day:
            tiers[tier] = tiers.get(tier, 0) + 1
            days_total += 1
    weather: dict[str, int] = {}
    for row in rows:
        for event, days in row.weather_days.items():
            weather[event] = weather.get(event, 0) + days
    crossings: dict[str, int] = {}
    for row in rows:
        for road, count in row.crossings.items():
            crossings[road] = crossings.get(road, 0) + count
    doors: dict[str, int] = {}
    for row in rows:
        if row.ending == FAIL_FORWARD:
            card_id = next((c for c in FF_DOORS if row.door.startswith(c.lower())), "")
            name = FF_DOORS.get(card_id, "knockout" if row.door == "death" else row.door or "?")
            doors[name] = doors.get(name, 0) + 1
    appointment: dict[str, int] = {}
    for row in rows:
        answer = row.appointment[0] or "none"
        appointment[answer] = appointment.get(answer, 0) + 1
    labour: dict[str, list[int]] = {}
    for row in rows:
        for job in economy.jobs():
            labour.setdefault(job, []).append(int(row.labour_days.get(job, 0)))
    commissions: dict[str, int] = {}
    for row in rows:
        for template in row.commissions_at_lock:
            commissions[template] = commissions.get(template, 0) + 1
    standings = {f: _median([r.standings_at_lock.get(f, 0) for r in rows]) for f in FACTIONS}
    marker = sum(1 for r in rows if any(k.startswith("collections_marker/") for k in r.threads))
    marker_broken = sum(1 for r in rows if any(k.startswith("collections_marker/") and
                                                (v.get("broken_unpaid") or v.get("broken")) for k, v in r.threads.items()))
    def broken_runs(template: str) -> int:
        return sum(1 for r in rows if any(k.startswith(f"{template}/") and v.get("broken_unpaid")
                                          for k, v in r.threads.items()))
    cards_dealt: dict[str, int] = {}
    for row in rows:
        for card_id in row.cards:
            cards_dealt[card_id] = cards_dealt.get(card_id, 0) + 1
    storm_hours = [h for r in rows for h in r.storm_wait_hours]
    out: dict[str, Any] = {
        "target": policy.target,
        "runs": n,
        "own": _share(own, n),
        "other": _share(n - own - none, n),
        "none": _share(none, n),
        "endings": dict(sorted(endings_seen.items())),
        "turns": {"median": _median([r.turns for r in locked]), "p10": _pct([r.turns for r in locked], 0.1),
                  "p90": _pct([r.turns for r in locked], 0.9)},
        "days": {"median": _median([r.days for r in locked]), "p10": _pct([r.days for r in locked], 0.1),
                 "p90": _pct([r.days for r in locked], 0.9)},
        "waits": {c: {"count": len(h), "median_hours": _median(h)} for c, h in sorted(waits.items())},
        "person_wait_median_hours": _median(person_waits),
        "gave_up": dict(sorted(gave_up.items())),
        "gave_up_share": _share(sum(gave_up.values()), pursuits),
        "heat_days": {t: _share(c, days_total) for t, c in sorted(tiers.items())},
        "hunted_days_share": _share(tiers.get("hunted", 0) + tiers.get("burned", 0), days_total),
        "heat_peak_median": _median([r.heat_peak for r in rows]),
        "hunted_runs": _share(sum(1 for r in rows if r.hunted_reached), n),
        "burned_runs": _share(sum(1 for r in rows if r.burned_reached), n),
        "refusals": dict(sorted(refusals.items())),
        "weather_days": dict(sorted(weather.items())),
        "storm_runs": _share(sum(1 for r in rows if r.weather_days.get("storm")), n),
        "storm_waits": sum(r.storm_waits for r in rows),
        "storm_wait_median_hours": _median(storm_hours),
        "storm_blocked_after_day_25": sum(1 for r in rows if r.storm_blocked_day >= 25 and not r.lift_day),
        "knockouts_mean": round(statistics.fmean([r.knockouts for r in rows]), 2) if rows else 0.0,
        "terminal": _share(sum(1 for r in rows if r.terminal), n),
        "threads": dict(sorted(threads_rows.items())),
        "marker_sealed": _share(marker, n),
        "marker_broken_of_sealed": _share(marker_broken, marker),
        "broken_unpaid_runs": {t: _share(broken_runs(t), n) for t in ("ditas_cut", "danes_arrangement", "grid_marker",
                                                                       "collections_marker", "wrens_price")},
        "commissions_at_lock": dict(sorted(commissions.items())),
        "standings_at_lock_median": standings,
        "appointment": dict(sorted(appointment.items())),
        "appointment_day_median": _median([r.appointment[1] for r in rows if r.appointment[1]]),
        "labour_days_median": {j: _median(d) for j, d in sorted(labour.items()) if any(d)},
        "paying_labour_days_median": _median([sum(r.labour_days.values()) for r in rows]),
        "paying_share_of_shift_days": _share(sum(sum(r.labour_days.values()) for r in rows),
                                             sum(sum(r.shift_days.values()) for r in rows)),
        "lift_day_median": _median([r.lift_day for r in rows if r.lift_day]),
        "lift_by_day_21": _share(sum(1 for r in rows if r.lift_day and r.lift_day <= 21), n),
        "lift_reached": _share(sum(1 for r in rows if r.lift_day), n),
        "no_pen_at_lift": _share(sum(1 for r in rows if r.no_pen_at_lift), n),
        "crossings": dict(sorted(crossings.items())),
        "fail_forward_doors": dict(sorted(doors.items())),
        "cards_dealt": dict(sorted(cards_dealt.items())),
        "echo_runs": _share(sum(1 for r in rows if r.counterfactual_lines), n),
        "side_flags_runs": _share(sum(1 for r in rows if r.side_flags), n),
        "deepstate_30": _share(sum(1 for r in rows if r.standings_at_lock.get("deepstate", 0) >= 30), n),
        "encounters": encounter_rows(rows),
    }
    return out


def _pooled(by_policy: dict[str, list[RunReport]]) -> dict[str, Any]:
    """The rows spec §10.2 reads over several policies at once: "all banded policies" (every one but
    ``wanderer``), "all policies", and the eight non-fail ending policies."""
    banded = [r for n, rows in by_policy.items() if n != WANDERER for r in rows]
    every = [r for rows in by_policy.values() for r in rows]
    eight = [r for n, rows in by_policy.items() if POLICIES[n].target and POLICIES[n].target != FAIL_FORWARD
             for r in rows]
    person = [h for r in banded for c, h in r.waits if _person_keyed(c)]
    pursuits = sum(len(r.waits) + len(r.gave_up) for r in banded)
    storms = [h for r in every for h in r.storm_wait_hours]

    def broken(template: str) -> int:
        return sum(1 for r in every if any(k.startswith(f"{template}/") and v.get("broken_unpaid")
                                           for k, v in r.threads.items()))
    return {
        "banded_person_wait_median_hours": _median(person),
        "banded_person_waits": len(person),
        "banded_gave_up_share": _share(sum(len(r.gave_up) for r in banded), pursuits),
        "storm_runs": _share(sum(1 for r in every if r.weather_days.get("storm")), len(every)),
        "storm_wait_median_hours": _median(storms),
        "storm_blocked_after_day_25": sum(1 for r in every if r.storm_blocked_day >= 25 and not r.lift_day),
        "broken_unpaid_runs": {t: _share(broken(t), len(every)) for t in
                               ("ditas_cut", "danes_arrangement", "grid_marker", "collections_marker", "wrens_price")},
        "lift_by_day_21_of_the_eight": _share(sum(1 for r in eight if r.lift_day and r.lift_day <= 21), len(eight)),
        "encounters": encounter_rows(every),
    }


def _one_run(name: str, seed: int, cap: int) -> dict[str, Any]:
    """One run as plain data (a worker process hands it back)."""
    return run(POLICIES[name], seed, cap=cap).to_dict()


def report(names: list[str], seeds: list[int], *, cap: int = CAP, jobs: int = 1) -> dict[str, Any]:
    """Every named policy over every seed, summarised; plus card coverage and the endings' union.

    ``jobs`` > 1 plays the runs in that many worker processes. A run shares nothing with another (each is
    a new game on its own seed), so the report is the same either way."""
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
        row["appointment"] = tuple(row["appointment"])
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
    return out


def render(rep: dict[str, Any]) -> str:
    """The report as prose: one line a policy, then the union and the coverage."""
    cfg = rep["config"]
    seeds = cfg["seeds"]
    lines = [f"{cfg['game']}: seeds {seeds[0]}-{seeds[-1]}, cap {cfg['cap']} turns" if seeds
             else f"{cfg['game']}: no seeds"]
    for name, row in rep["policies"].items():
        # A policy with no ending of its own (drifter, hunted, wanderer) has no own or other share.
        shares = (f"own {row['own']:.0%}  other {row['other']:.0%}  none {row['none']:.0%}" if row["target"]
                  else f"none {row['none']:.0%}")
        lines.append(f"  {name:<28} {shares}"
                     f"  turns {row['turns']['median']}  days {row['days']['median']}"
                     f"  lift {row['lift_reached']:.0%}  {row['endings']}")
    lines.append(f"union: {rep['union']}")
    scenes = (rep.get("pooled") or {}).get("encounters")
    if scenes:
        bands = "  ".join(f"{b} {c['per_leg']:.1%}" for b, c in scenes["by_band"].items())
        lines.append(f"scenes: {scenes['scenes']} on {scenes['legs']} legs ({scenes['per_leg']:.1%}); by band {bands}")
    cov = rep["coverage"]
    lines.append(f"cards dealt: {cov['dealt']} of {cov['cards']}; never: {', '.join(cov['never']) or 'none'}")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="NEON CITY's doors harness (v0.28.0 T9).")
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
    """The CLI's body, shared with ``scripts/simulate.py --game neon-city``."""
    names = list(POLICIES) if policy == "all" else [policy]
    unknown = [n for n in names if n not in POLICIES]
    if unknown:
        error(f"argument --policy: no {SLUG} policy {unknown[0]!r} (one of: all, {', '.join(POLICIES)})")
    rep = report(names, list(range(seed, seed + seeds)), cap=cap, jobs=jobs)
    print(json.dumps(rep, indent=2) if as_json else render(rep))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
