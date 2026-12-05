"""
Turn Intents
============

What the engine will accept from a choice THIS TURN, and how each one maps to
the skill that resolves it.

THE DEFECT THIS CLOSES
----------------------
A narration turn could not change the world. A player picked "Follow the smoke
toward Edgewood", the model wrote them walking into the village, and the save
afterwards read ``turn 1 | forest_clearing | 10.0h | stamina 100``. Nothing had
moved, because the only channel that could move anything was unreachable:

  1. ``engine/llm/schemas.py::storyteller_turn_schema`` sets
     ``additionalProperties: False`` and declares no ``tool_calls`` property,
     so with the grammar on a tool call is literally unsamplable.
  2. Nothing sent a tool manifest -- ``engine/llm/tools.py::build_manifest``
     lost its last production caller when ``turn_loop.py`` was retired.
  3. No prompt mentioned tool calls, and the flagship persona forbids the
     concept outright.

So ``move_to``, ``resolve_skill_check``, ``rest``, ``eat`` and ``trade`` were
dead in real play. ``scripts/simulate.py`` never noticed because it calls engine
methods directly, and every mock LLM in the suite emitted a ``tool_calls`` key
the live grammar forbids -- which is precisely how the bug survived for months.

THE FIX: PUT THE MECHANIC IN THE CHOICE
---------------------------------------
The turn schema already proves that a per-turn enum works: ``npc_id`` is an
enum of the NPCs actually present, so voicing somebody who is not in the room
is unsamplable rather than merely wrong. This module applies the same trick to
ACTIONS. Each choice may carry a structured ``intent``; the legal verbs and the
legal targets for each are built fresh every turn from what the engine will
actually accept, so an unreachable destination cannot be sampled at all. There
is no post-hoc validation step to forget.

The model still never resolves anything. It declares "this option is a walk to
``edgewood_square``"; the ENGINE walks, spends the stamina, moves the clock and
hands the receipt back as narration input on the following turn.

WHY VERBS COME AND GO
---------------------
A verb appears only where the engine can honour it. A story with no travel
graph gets no ``travel``. A story that ships no skill rules (The Wicked Garden
declares no dice at all) gets no ``check``. A player carrying no food gets no
``eat``. An open encounter suppresses everything except ``encounter``, because
``engine/game/encounter.py`` already owns the option list while a scene is
running. A story that can honour none of them gets no ``intent`` property in
its schema at all and its payload is byte-for-byte what it was.

WHY THE CATALOGUE IS REBUILT AT EXECUTION TIME
----------------------------------------------
An intent is declared on turn N and executed when the player picks it on turn
N+1, and the world moves in between -- the background tick spends hunger, an
edge can close, stamina can fall below what the leg costs. So legality is
re-checked against the live state at execution, and a intent that has gone
illegal becomes an engine-authored REFUSAL that is fed to the narrator. It is
never a silent no-op: the one thing the player must never read is that they
walked somewhere they did not.

Version: v0.1.0 [2026-08-14]
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, NamedTuple, Optional, Sequence

from engine.game.state import GameState

logger = logging.getLogger(__name__)

#: Verbs whose target list is capped before it reaches the grammar. A vendor
#: with forty lines of stock would otherwise put forty tokens of enum into every
#: prompt for the rest of the run. Travel is deliberately absent: a location
#: graph's out-degree is small by construction, and silently hiding a road is
#: the same defect as never having had one.
_MAX_OPTIONS = 8


class OptionRow(NamedTuple):
    """One uncapped option before the cap (spec 4.1). ``rank`` is a tuple (lower first), or a
    zero-argument callable returning one when the key costs a lookup: it is called only when the
    list is over the cap, so a list that fits pays nothing new. ``()`` means "walk position only"."""

    target: str
    label: str
    rank: Any = ()


def _rank_of(row: OptionRow) -> tuple:
    rank = row.rank
    return tuple(rank()) if callable(rank) else tuple(rank)


def _capped(rows: Sequence[OptionRow]) -> tuple[tuple[str, str], ...]:
    """At most ``_MAX_OPTIONS`` rows, as plain ``(target, label)`` pairs. At or under the cap: every
    row, in order, unranked. Over it: the best ``_MAX_OPTIONS`` by ``(rank, walk position)``, in their
    ORIGINAL order -- the cap chooses which survive and never reorders them."""
    pairs = [(str(r[0]), str(r[1])) for r in rows]
    if len(pairs) <= _MAX_OPTIONS:
        return tuple(pairs)
    keys = [(_rank_of(r), i) for i, r in enumerate(rows)]
    keep = sorted(range(len(rows)), key=lambda i: keys[i])[:_MAX_OPTIONS]
    return tuple(pairs[i] for i in sorted(keep))

#: Difficulty bands a ``check`` intent may name. The model picks the band; the
#: engine derives the DC and itemises every modifier (engine/game/checks.py).
DIFFICULTY_BANDS = ("trivial", "easy", "standard", "hard", "severe", "legendary")

#: The engine's own words for a player-facing choice that no story data words:
#: the resumed frame's two intent-less choices (``look``, ``wait``; built by
#: ``engine.scenes.default_state.resume_opening``) and every verb that takes
#: no target, which ``describe_intent`` words from here. One table, so no raw
#: id ("pay_fine") ever reaches a choice, and plain and story-neutral, so they
#: read in any story's register. A verb with a target is worded by its
#: catalogue label (the story's data) instead.
ENGINE_CHOICE_WORDS: dict[str, str] = {
    "look": "Take stock of where you are",
    "wait": "Wait, and listen",
    "abort": "Abandon the job",
    "pay_fine": "Pay the fine",
    "serve": "Serve your time",
}


@dataclass(frozen=True)
class IntentVerb:
    """
    One action the engine will accept this turn, with its legal targets.

    Attributes:
        action: The verb, as it appears in the grammar's ``action`` enum.
        options: ``(target_id, human label)`` pairs. Empty for a verb that
            takes no target at all.
        extra: Further constrained fields this verb alone carries, as
            ``field name -> legal values``. Only ``check`` uses one today (its
            difficulty band), and it is the reason the schema branches per verb
            rather than crossing one action enum with one target enum: a flat
            pair of enums would make ``{"action": "travel", "target":
            "persuasion"}`` samplable.
    """

    action: str
    options: tuple[tuple[str, str], ...] = ()
    extra: dict[str, tuple[str, ...]] = field(default_factory=dict)

    @property
    def targets(self) -> tuple[str, ...]:
        """Just the ids, in declaration order. This is what the grammar sees."""
        return tuple(target for target, _ in self.options)

    def label_for(self, target: str) -> str:
        for candidate, label in self.options:
            if candidate == target:
                return label
        return target


# ---------------------------------------------------------------------------
# building the catalogue
# ---------------------------------------------------------------------------


def _travel(state: GameState) -> Optional[IntentVerb]:
    """
    Every place directly reachable from where the player is standing.

    Sourced from the SAME graph ``GameEngine.move_to`` validates against, plus
    any hidden path foraging has discovered -- so the enum and the executor
    cannot disagree about what a road is. A story that declares no graph has no
    neighbours and gets no verb.

    None while the watch holds the player: the cell door is the one road the
    graph does not know is locked. ``GameEngine.move_to`` refuses the same
    walk for any other caller. Rest is NOT withdrawn with it (``_rest``).

    A ``secret: true`` place is left out until ``locations.is_known`` says the
    player has found it -- the SAME predicate the map payload draws from. It
    used to be withheld from the map and offered here by name, so the model
    was handed "The Undercroft, 1h" on turn one.

    A gated road (v0.28.0 E1) whose ``locations.road_refusal`` speaks is left
    out too: unsamplable, so the model cannot offer a walk the engine would
    refuse (rule 1); ``move_to`` refuses it with the same sentence for any
    other caller. A discovered hidden path to its far end is a way round, and
    is offered whatever the road's gate says.
    """
    from engine.game.locations import LOCATIONS, get_edge, is_known, neighbours, road_refusal
    from engine.world import law

    if law.in_custody(state):
        return None

    reachable = list(neighbours(state.location_id))

    # A discovered hidden path is a way through the wood the graph does not
    # hold. It can open a leg the graph lacks, so it belongs in the enum --
    # otherwise the player could find a shortcut and never be offered it. The
    # map draws the same legs (`foraging.shortcut_targets`, one reading).
    shortcuts: set[str] = set()
    try:
        from engine.game import foraging

        shortcuts = set(foraging.shortcut_targets(state, state.location_id))
        for target in sorted(shortcuts):
            if target in LOCATIONS and target not in reachable:
                reachable.append(target)
    except Exception as exc:  # noqa: BLE001 -- a missing shortcut is not an error
        logger.debug("[intents] No hidden paths: %s", exc)

    options: list[tuple[str, str]] = []
    for target in sorted(reachable):
        if not is_known(state, target):
            continue
        if target not in shortcuts and road_refusal(state, state.location_id, target):
            continue
        name = str((LOCATIONS.get(target) or {}).get("name") or target)
        edge = get_edge(state.location_id, target) or {}
        hours = edge.get("hours")
        # The label states what `move_to` will charge: the shorter of the road
        # and a found path, exactly as the executor takes it.
        shortcut = _shortcut_hours(state, target)
        if shortcut is not None:
            hours = shortcut if hours is None else min(int(hours), shortcut)
        minutes = int(edge.get("minutes", 0) or 0)
        if minutes and shortcut is None and not int(hours or 0):
            label = f"{name}, {minutes} min"
        elif minutes and shortcut is None:
            label = f"{name}, {hours}h {minutes} min"
        else:
            label = f"{name}, {hours}h" if hours is not None else name
        options.append((target, label))
    return IntentVerb("travel", tuple(options)) if options else None


def closed_road_refusal(state: GameState, intent: dict[str, Any]) -> str:
    """
    The gate's own sentence for a ``travel`` intent to a road that is closed now, else "".

    ``_travel`` leaves a refused road out of the enum, so a choice declared while the road was
    open (a stale chip, a resume or floor road from an earlier frame) reaches
    ``tool_dispatcher.execute_intent`` as an illegal target. This lets it be refused in the
    gate's words (``locations.road_refusal``, v0.28.0 E1) rather than the dispatcher's generic
    line. "" -- the generic line stands -- for any other action, a held player (custody speaks
    first, as in ``move_to``), a turn a card, encounter, set-piece or job owns
    (``scene_owns_turn``: that is why travel is not on offer, and the prose is told so, v0.28.0
    T14 review m1), a place the player does not know of (a gate must not name a secret), a found
    hidden path there (a way round), or a road that does not exist or is open.
    """
    if str(intent.get("action") or "") != "travel":
        return ""
    target = str(intent.get("target") or "")
    if not target:
        return ""
    from engine.game.locations import get_edge, is_known, road_refusal
    from engine.world import law

    if law.in_custody(state) or scene_owns_turn(state):
        return ""
    if get_edge(state.location_id, target) is None or not is_known(state, target):
        return ""
    try:
        from engine.game import foraging

        if target in foraging.shortcut_targets(state, state.location_id):
            return ""
    except Exception as exc:  # noqa: BLE001 -- no paths is not an error
        logger.debug("[intents] No hidden paths: %s", exc)
    return road_refusal(state, state.location_id, target)


def _shortcut_hours(state: GameState, target: str) -> Optional[int]:
    """A found path's cost from here to ``target``, or None."""
    try:
        from engine.game import foraging

        return foraging.shortcut_hours(state, state.location_id, target)
    except Exception as exc:  # noqa: BLE001 -- a missing shortcut is not an error
        logger.debug("[intents] No shortcut: %s", exc)
        return None


def _rest(state: GameState) -> Optional[IntentVerb]:
    """
    Every configured way of stopping.

    Never conditioned on where the player is standing (AGENTS.md rule 6):
    ``survival.rest`` downgrades a bed it cannot reach to sleeping rough rather
    than refusing, and a location gate here would rebuild the stamina soft-lock
    one layer higher up.
    """
    from engine.game import survival

    kinds = [str(k) for k in survival.rest_kinds() if str(k)]
    return (
        IntentVerb("rest", tuple((k, k.replace("_", " ")) for k in kinds))
        if kinds
        else None
    )


def _eat_rows(state: GameState) -> list[OptionRow]:
    """Whatever in the pack the survival rules count as food, uncapped."""
    from engine.game import survival

    rules = survival.load_rules()
    options: list[OptionRow] = []
    for entry in state.inventory:
        if entry.qty <= 0:
            continue
        food = survival.food_value(entry.id, list(entry.tags), rules)
        if food:
            # Hunger is negative, so the most filling sorts first. A sort key only: it never reaches state.
            options.append(OptionRow(
                entry.id, str(getattr(entry, "name", "") or entry.id),
                rank=(float(food.get("hunger") or 0),)))
    return options


def _eat(state: GameState) -> Optional[IntentVerb]:
    """The narrator's ``eat``: the best eight of ``_eat_rows`` (the most filling)."""
    options = _eat_rows(state)
    return IntentVerb("eat", _capped(options)) if options else None


def _check(state: GameState) -> Optional[IntentVerb]:
    """
    The story's declared skills.

    Absent for a story that ships no skill rules -- The Wicked Garden declares
    no HP, no stamina and no checks, and offering its narrator a dice verb would
    be the engine inventing a mechanic the story does not have.
    """
    from engine.game.checks import load_skill_rules

    rules = load_skill_rules() or {}
    skills = [str(s) for s in sorted((rules.get("skills") or {})) if str(s)]
    if not skills:
        return None
    return IntentVerb(
        "check",
        _capped([OptionRow(s, s) for s in skills]),
        extra={"difficulty": DIFFICULTY_BANDS},
    )


def _buy_rows(state: GameState, vendor_name: Any = None) -> list[OptionRow]:
    """
    What a vendor standing here will sell, that the player can afford, uncapped.

    The target is composite -- ``npc_id/item_id`` -- because a purchase needs
    both and a flat pair of enums would let the grammar cross a baker with a
    tinker's stock. The engine splits it back apart; the model only ever picks
    a token the engine wrote.
    """
    try:
        from engine.game import trade
    except Exception as exc:  # noqa: BLE001 -- a story with no economy
        logger.debug("[intents] No trade module: %s", exc)
        return []

    from engine.game import inventory

    options: list[OptionRow] = []
    for npc_id in trade.vendors_at(state.location_id, state=state):
        listing = trade.browse(state, npc_id)
        if not listing.get("ok"):
            continue
        vendor_name_text = str(listing.get("vendor") or npc_id)
        if vendor_name is not None:
            vendor_name_text = vendor_name(npc_id, vendor_name_text)
        nth = 0
        for row in listing.get("sells") or []:
            if not row.get("affordable"):
                continue
            item_id, price = str(row["item_id"]), int(row.get("price") or 0)
            options.append(OptionRow(
                f"{npc_id}/{item_id}",
                f"{row.get('name') or item_id} from {vendor_name_text}, " + trade.currency_label(price),
                # Not already carried first, then each vendor's own order, then the cheaper.
                rank=lambda item_id=item_id, nth=nth, price=price: (
                    1 if inventory.holds(state, item_id) else 0, nth, price),
            ))
            nth += 1
    return options


def _buy(state: GameState) -> Optional[IntentVerb]:
    """The narrator's ``buy``: the best eight of ``_buy_rows``."""
    options = _buy_rows(state)
    return IntentVerb("buy", _capped(options)) if options else None


def _flag(state: GameState) -> Optional[IntentVerb]:
    """
    Quest beats the fiction is currently allowed to reach.

    Scoped by ``QuestEngine.allowed_narrative_flags`` to the current stage, so
    a later stage's flag stays unsamplable and the intervening fiction cannot
    be skipped. Flags already raised are dropped: re-raising one is a no-op and
    an option that does nothing is worse than no option.
    """
    try:
        from engine.game.quests import QuestEngine

        allowed = sorted(QuestEngine.allowed_narrative_flags(state))
    except Exception as exc:  # noqa: BLE001 -- a story with no quests
        logger.debug("[intents] No narrative flags: %s", exc)
        return None

    pending = [f for f in allowed if not state.flags.get(f)]
    return (
        IntentVerb("flag", _capped([OptionRow(f, f) for f in pending]))
        if pending
        else None
    )


def _scene_open(state: GameState) -> bool:
    """Whether an unresolved encounter owns this turn."""
    try:
        from engine.game import encounter

        return bool(encounter.active(state))
    except Exception as exc:  # noqa: BLE001 -- a story with no encounters
        logger.debug("[intents] No encounter system: %s", exc)
        return False


def _absent(label: str, exc: Exception) -> None:
    """
    Log a verb builder's failure at the right volume.

    Every builder here swallows exceptions, and it must: a story that ships no
    forage table, no vendors or no threads has to yield no verb rather than
    lose the turn. But that same catch will happily swallow a BUG, and it did
    -- ``foraging.nodes_at`` takes ``(state, location_id)`` and was called with
    one argument, so the resulting TypeError was logged at DEBUG and the
    ``forage`` verb simply never appeared. Silent, and indistinguishable from
    "this story does not forage".

    A TypeError or AttributeError from an engine module is a programming error
    every time. Those are WARNINGs with a traceback; a genuinely absent system
    stays at DEBUG.
    """
    if isinstance(exc, (TypeError, AttributeError)):
        logger.warning(
            "[intents] Verb builder failed (operation=%s) -- this is a bug, "
            "not a story without the system: %s",
            label,
            exc,
            exc_info=True,
        )
    else:
        logger.debug("[intents] No %s: %s", label, exc)


def _challenge_open(state: GameState) -> bool:
    """Whether a running set-piece owns this turn."""
    return bool(getattr(state, "challenge", None))


def _challenge(state: GameState) -> Optional[IntentVerb]:
    """
    The next step of the running challenge.

    A PUZZLE IS THE ONE VERB WHOSE TARGET CANNOT BE AN ENUM: its input is the
    player's own words. ``intent_schema`` already omits the target enum when a
    verb declares no options, so the schema handles this without a special
    case -- the verb simply carries an empty options tuple and the model writes
    free text.
    """
    try:
        from engine.challenges import runner

        step = runner.present(state)
    except Exception as exc:  # noqa: BLE001 -- a story with no challenges
        _absent("challenge", exc)
        return None
    if step is None:
        return None
    targets = tuple(
        (str(o.get("id")), str(o.get("text") or o.get("id")))
        for o in (step.options or [])
        if o.get("id")
    )
    return IntentVerb("challenge", _capped([OptionRow(*t) for t in targets]))


def _set_piece(state: GameState) -> Optional[IntentVerb]:
    """
    Set-pieces whose gates are open here and now.

    ``set_pieces.available`` already filters on location and flags, so every id
    it returns will start.
    """
    try:
        from engine.challenges import set_pieces

        rows = set_pieces.available(state)
    except Exception as exc:  # noqa: BLE001 -- a story with no challenges
        _absent("set-pieces", exc)
        return None
    # The title is authored on the piece's `challenge:` (data/challenges/*.yaml);
    # a piece-level `title` wins if a story writes one. Reading only the
    # piece level labelled every set-piece with its raw id.
    targets = tuple(
        (
            str(p.get("id")),
            str(p.get("title") or (p.get("challenge") or {}).get("title") or p.get("id")),
        )
        for p in rows
        if p.get("id")
    )
    return IntentVerb("set_piece", _capped([OptionRow(*t) for t in targets])) if targets else None


def _work_rows(state: GameState) -> list[OptionRow]:
    """
    Shifts that can be worked here, now, uncapped.

    ``economy.available`` already filters on requirements, the job's hours
    (its ``when:`` condition) and today's cap, so an offered job is a job that
    will run.
    """
    try:
        from engine.game import economy

        rows = economy.available(state, state.location_id)
    except Exception as exc:  # noqa: BLE001 -- a story with no labour table
        _absent("labour", exc)
        return []
    return [
        OptionRow(str(j.get("id")), str(j.get("name") or j.get("id")),
                  rank=(-int(j.get("expected_wage") or 0),))
        for j in rows
        if j.get("id")
    ]


def _work(state: GameState) -> Optional[IntentVerb]:
    """The narrator's ``work``: the best eight of ``_work_rows`` (the better wage)."""
    rows = _work_rows(state)
    return IntentVerb("work", _capped(rows)) if rows else None


def _forage(state: GameState) -> Optional[IntentVerb]:
    """Forageable ground at this location, if the story ships any."""
    try:
        from engine.game import foraging

        if not foraging.forageable(state.location_id):
            return None
        nodes = foraging.nodes_at(state, state.location_id)
    except Exception as exc:  # noqa: BLE001 -- a story with no forage table
        _absent("foraging", exc)
        return None
    targets = [
        OptionRow(str(n.get("id")), str(n.get("name") or n.get("id")),
                  rank=lambda nid=str(n.get("id")): (foraging.node_uses(state, nid),))
        for n in (nodes or [])
        if n.get("id")
    ]
    # NO NODES MEANS NO VERB, even though the location's TAGS admit foraging.
    # `forageable()` answers from tags alone, and the node pool is dealt out
    # per save -- so a tag-only check offers a verb whose skill can only ever
    # answer "you find no ground here worth working". A verb that is guaranteed
    # to refuse is worse than an absent one: it spends an option slot, an enum
    # token in every prompt, and a turn.
    return IntentVerb("forage", _capped(targets)) if targets else None


def _craft_rows(state: GameState) -> list[OptionRow]:
    """
    Recipes the player could attempt right here, right now, uncapped.

    ``mechanics.craftable_here`` asks ``craft_item``'s own refusal rule of
    every recipe -- station here (or none), tools held, inputs carried -- so
    an offered recipe is one the skill will attempt, and an unaffordable one
    is unsamplable. Nothing craftable means no verb at all (the ``forage``
    lesson above), which is what keeps a story without ``paths.recipes``, and
    the flagship away from a station with nothing to work, byte-identical.
    """
    try:
        from engine.skills.builtin import mechanics

        rows = mechanics.craftable_here(state)
    except Exception as exc:  # noqa: BLE001 -- a story with no recipes
        _absent("crafting", exc)
        return []

    def carried(recipe_id: str) -> tuple:
        # Called only over the cap (`_capped`), so a list that fits pays no new lookup.
        from engine.game import inventory

        output = (mechanics._load_recipes().get(recipe_id) or {}).get("output") or {}
        return (1 if output.get("id") and inventory.holds(state, str(output["id"])) else 0,)

    return [OptionRow(recipe_id, name, rank=lambda r=recipe_id: carried(r))
            for recipe_id, name in rows if recipe_id]


def _craft(state: GameState) -> Optional[IntentVerb]:
    """The narrator's ``craft``: the best eight of ``_craft_rows`` (what is not yet carried)."""
    rows = _craft_rows(state)
    return IntentVerb("craft", _capped(rows)) if rows else None


def _case(state: GameState) -> Optional[IntentVerb]:
    """
    Houses in this district that watching can still tell the player about.

    A house whose every line is already known is dropped rather than offered:
    a watch there can only refuse, and a verb guaranteed to refuse spends an
    option slot and a turn (the `forage` lesson above). Undeclared premises
    return before any lookup, so a story without them never pays for the check.

    None while the watch holds the player: a cell looks out on no house, and
    the gaol's own district is not a street the prisoner is walking.
    """
    try:
        from engine.world import law, premises

        if not premises.declared() or law.in_custody(state):
            return None
        here = premises.at(state, state.location_id)
        targets = []
        for p in here:
            unknown = premises.unknown_ids(state, str(p["id"]))
            if unknown:
                targets.append(OptionRow(
                    str(p["id"]), f"watch {p.get('name') or 'the house'}", rank=(-len(unknown),)))
    except Exception as exc:  # noqa: BLE001 -- a broken premises tree must not kill the turn
        _absent("premises", exc)
        return None
    return IntentVerb("case", _capped(targets)) if targets else None


def _burgle(state: GameState) -> Optional[IntentVerb]:
    """
    Houses in this district a job could still be opened on.

    A robbed house is dropped: ``jobs.begin`` refuses it, and a verb
    guaranteed to refuse spends an option slot and a turn (the `forage`
    lesson). Undeclared jobs return before any lookup, so a story without them
    never pays for the check. None while the watch holds the player, for the
    ``_case`` reason.
    """
    try:
        from engine.world import jobs, law, premises

        if not jobs.declared() or law.in_custody(state):
            return None
        taken = set(jobs.robbed(state))
        targets = [
            OptionRow(str(p["id"]), f"burgle {p.get('name') or 'the house'}",
                      rank=lambda pid=str(p["id"]): (len(premises.unknown_ids(state, pid)),))
            for p in premises.at(state, state.location_id)
            if str(p["id"]) not in taken
        ]
    except Exception as exc:  # noqa: BLE001 -- a broken jobs file must not kill the turn
        _absent("jobs", exc)
        return None
    return IntentVerb("burgle", _capped(targets)) if targets else None


def _job_open(state: GameState) -> bool:
    """Whether an open burglary owns this turn. Cheap: no jobs reads ``{}``."""
    from engine.world import jobs

    return jobs.active(state) is not None


def _flashback(state: GameState) -> Optional[IntentVerb]:
    """
    Flashbacks the open job's current stage allows right now.

    Options are ``jobs.legal_flashbacks`` -- unused this job, affordable, and
    whose ``requires`` this playthrough's own history meets -- each labelled
    as authored, never by its kind id. None when nothing is legal to call on,
    so a player is never offered a flashback guaranteed to refuse.
    """
    try:
        from engine.world import jobs

        kinds = jobs.legal_flashbacks(state)
        labels = jobs.spec()["flashbacks"] if kinds else {}
        options = tuple((k, labels[k]["label"]) for k in kinds)
    except Exception as exc:  # noqa: BLE001 -- a broken jobs file must not kill the turn
        _absent("jobs", exc)
        options = ()
    return IntentVerb("flashback", _capped([OptionRow(*o) for o in options])) if options else None


def _job_verbs(state: GameState) -> tuple[IntentVerb, ...]:
    """
    What a player in the middle of a job may do: the job's own verbs only.

    ``job`` offers the current stage's approaches -- at the entry, the
    story's ways in; at every other stage its single approach, labelled with
    what it is (the obstacle in the way, inside). ``flashback`` offers what
    :func:`_flashback` allows right now, when anything does. ``abort`` is
    always there: a job the player could not walk away from would be a
    soft-lock. Nothing OUTSIDE the job is offered.
    """
    try:
        from engine.world import jobs

        options = tuple(jobs.approaches(state))
    except Exception as exc:  # noqa: BLE001 -- a broken jobs file must not kill the turn
        _absent("jobs", exc)
        options = ()
    verbs = [IntentVerb("job", _capped([OptionRow(*o) for o in options]))] if options else []
    flashback = _flashback(state)
    if flashback is not None:
        verbs.append(flashback)
    verbs.append(IntentVerb("abort"))
    return tuple(verbs)


def _lift(state: GameState) -> Optional[IntentVerb]:
    """
    People here, awake, whose purse the player could try for.

    ``thievery.marks`` already drops sleepers, the absent and anybody inside a
    house, so every offered target is one the skill will roll against rather
    than refuse. Undeclared thievery returns before any presence lookup.
    """
    try:
        from engine.world import npc_sim, thievery

        if not thievery.declared():
            return None
        targets = tuple(
            (p.npc_id, f"lift {npc_sim.display_name(p.npc_id, state)}'s purse")
            for p in thievery.marks(state)
        )
    except Exception as exc:  # noqa: BLE001 -- a broken thievery file must not kill the turn
        _absent("thievery", exc)
        return None
    return IntentVerb("lift", _capped([OptionRow(*t) for t in targets])) if targets else None


def _guise(state: GameState) -> Optional[IntentVerb]:
    """
    Every face the player could put on right now: their own, plus any guise
    whose costume is actually in the pack -- never the one already worn.

    A guise whose item is not carried is left off for the same reason
    ``_forage`` gives above: offering a change the skill can only refuse
    spends an option slot and a turn on a guaranteed no. Undeclared law
    returns before any of this is even loaded.
    """
    try:
        from engine.game import inventory
        from engine.world import law

        if not law.declared():
            return None
        spec = law.load_spec()
        current = law.current_guise(state)
        targets: list[tuple[str, str]] = []
        for gid, body in spec["guises"].items():
            if gid == current:
                continue
            item = str(body.get("item") or "")
            if gid != law.SELF_GUISE and (not item or not inventory.holds(state, item)):
                continue
            label = (
                "go as yourself" if gid == law.SELF_GUISE else f"change into {body['label']}"
            )
            targets.append((gid, label))
    except Exception as exc:  # noqa: BLE001 -- a broken law file must not kill the turn
        _absent("law", exc)
        return None
    return IntentVerb("guise", _capped([OptionRow(*t) for t in targets])) if targets else None


def _pay_fine(state: GameState) -> Optional[IntentVerb]:
    """
    Buying the way out of a cell. Offered only while held AND with the coin
    in hand: a fine the player cannot pay is a guaranteed refusal, and the
    option slot is better spent on ``serve``, which always works.
    """
    from engine.world import law

    held = law.custody(state)
    if not held or state.stats.gold < int(held.get("fine") or 0):
        return None
    return IntentVerb("pay_fine")


def _serve(state: GameState) -> Optional[IntentVerb]:
    """Waiting out the sentence. Offered whenever held: a sentence always ends."""
    from engine.world import law

    return IntentVerb("serve") if law.in_custody(state) else None


def _sell_rows(state: GameState) -> list[OptionRow]:
    """
    What the player is carrying that someone here will actually buy, uncapped:
    every vendor, every carried thing, in the order the narrator's eight are cut from.

    THE ECONOMY'S MISSING HALF. ``buy`` has been reachable since intents
    shipped and ``sell`` has not, so gold had a sink and no faucet -- while
    ``scripts/simulate.py``, which set every balance constant, drove selling
    directly.
    """
    try:
        from engine.game import trade

        vendors = trade.vendors_at(state.location_id, state=state)
    except Exception as exc:  # noqa: BLE001 -- a story with no vendors
        _absent("vendors", exc)
        return []

    targets: list[OptionRow] = []
    for npc_id in vendors:
        try:
            if trade.refusal_to_buy(state, npc_id):
                # She buys nothing from you (a trade profile's
                # `refuses_to_buy`): a sale she would refuse is not a choice.
                continue
        except Exception:  # noqa: BLE001 -- one bad row must not kill the verb
            continue
        for item in state.inventory:
            try:
                if not trade.deals_in(npc_id, item.id):
                    continue
                # This composite target always sells exactly one unit (see
                # `to_tool_call`), so the unit `quote` says would move FIRST
                # is the one this specific target means -- `unit_kind` names
                # it whether the quote succeeds or is refused, which is what
                # lets a mixed stack show "(hot)" on the vendor who would
                # refuse it and not on one who would not.
                quote = trade.quote(state, npc_id, item.id, side="sell")
                hot = isinstance(quote, dict) and quote.get("unit_kind") == "hot"
            except Exception:  # noqa: BLE001 -- one bad row must not kill the verb
                continue
            price = quote.get("unit_price") if isinstance(quote, dict) else None
            label = f"{item.name or item.id}" + (
                f" for {trade.currency_label(int(price))}" if price else ""
            )
            if hot:
                label += " (hot)"
            ok = isinstance(quote, dict) and bool(quote.get("ok"))
            # A fence's hot goods first, then what a vendor will take, then what it will refuse;
            # within a tier the higher price.
            tier = 0 if (ok and hot and quote.get("fence")) else 1 if ok else 2
            targets.append(OptionRow(f"{npc_id}/{item.id}", label, rank=(tier, -int(price or 0))))
    return targets


def _sell(state: GameState) -> Optional[IntentVerb]:
    """The narrator's ``sell``: the best eight of ``_sell_rows`` (tier, then the higher price)."""
    targets = _sell_rows(state)
    return IntentVerb("sell", _capped(targets)) if targets else None


def _bargain(state: GameState) -> Optional[IntentVerb]:
    """Thread templates this story declares that can be struck now."""
    try:
        from engine.game import threads

        rows = threads.offerable(state)
    except Exception as exc:  # noqa: BLE001 -- a story with no threads
        _absent("threads", exc)
        return None
    targets = [
        OptionRow(str(t.get("id")), str(t.get("title") or t.get("id")))
        for t in (rows or [])
        if t.get("id")
    ]
    return IntentVerb("bargain", _capped(targets)) if targets else None


def _discharge(state: GameState) -> Optional[IntentVerb]:
    """
    Live threads the player can settle.

    The one the player actually needs: a debt you cannot pay is not a bargain,
    it is a trap.
    """
    try:
        from engine.game import threads

        rows = threads.active(state)
    except Exception as exc:  # noqa: BLE001 -- a story with no threads
        _absent("active threads", exc)
        return None
    targets = tuple(
        OptionRow(str(t.get("id")), str(t.get("title") or t.get("id")),
                  rank=(t.get("due_day") is None, int(t.get("due_day") or 0)))
        for t in (rows or [])
        # A contract whose terms cannot be met now (a bribe with an empty
        # purse) is not offered as settleable: the refusal would be certain.
        if isinstance(t, dict) and t.get("id") and threads.can_discharge(state, t)
    )
    return IntentVerb("discharge", _capped(targets)) if targets else None


def _card_open(state: GameState) -> bool:
    """Whether a dealt authored scene owns this turn."""
    try:
        from engine.content import director

        return bool(director.active(state))
    except Exception as exc:  # noqa: BLE001 -- a story with no decks
        _absent("scene director", exc)
        return False


def _card(state: GameState) -> Optional[IntentVerb]:
    """
    The answers the dealt card allows.

    ``director.options`` calls ``deck.chosen_beats`` for the menu/sequence
    distinction rather than reimplementing the tag check, so a beat offered here
    is a beat ``resolve`` will accept.
    """
    try:
        from engine.content import director

        rows = director.options(state)
    except Exception as exc:  # noqa: BLE001 -- a story with no decks
        _absent("scene options", exc)
        return None
    if not rows:
        return None
    targets = _capped([OptionRow(str(r["id"]), str(r.get("text") or r["id"])) for r in rows])
    return IntentVerb("card", targets) if targets else None


def _encounter(state: GameState) -> Optional[IntentVerb]:
    """
    The approaches the open scene allows, engine-authored.

    ``available_approaches`` already excludes anything the player cannot pay
    for, reach at this hour, or lacks the item for, so every id it returns
    resolves.
    """
    try:
        from engine.game import encounter

        rows = encounter.available_approaches(state)
    except Exception as exc:  # noqa: BLE001 -- a story with no encounters
        logger.debug("[intents] No encounter approaches: %s", exc)
        return None

    options = [
        (str(row.get("id")), str(row.get("text") or row.get("id")))
        for row in rows
        if row.get("id")
    ]
    return IntentVerb("encounter", tuple(options)) if options else None


def _social_scene_open(state: GameState) -> bool:
    """A phone story's in-person scene (spec §10.1): asked only of a state that carries a social slice,
    through the package's config-only check, so no other story imports a social submodule."""
    if not getattr(state, "social", None):
        return False
    from engine import social

    return social.scene_open(state)


def scene_owns_turn(state: GameState) -> bool:
    """
    Whether a running set-piece, a dealt card, an open encounter, an open
    job or (READ RECEIPTS, v0.23.0) an in-person scene owns the turn -- the
    gates ``legal_intents`` checks before offering any ordinary verb, in one
    place so nothing that must respect them (the Law's patrol) keeps a copy
    that can drift from them. The social check reads one attribute for every
    other story (``state.social`` is ``{}``) and imports nothing.
    """
    return bool(
        _challenge_open(state) or _card_open(state) or _scene_open(state) or _job_open(state)
        or _social_scene_open(state)
    )


def card_alone_owns_turn(state: GameState) -> bool:
    """Whether a dealt card owns the turn and nothing else does (v0.27.0 E4): the one case an
    ``OVERLAY_DURING_CARD`` verb is let through."""
    return bool(
        _card_open(state)
        and not (_challenge_open(state) or _scene_open(state) or _job_open(state) or _social_scene_open(state))
    )


# ---------------------------------------------------------------------------
# the overlay's list (v0.25.0 E2, spec §7)
# ---------------------------------------------------------------------------

#: The verbs an overlay may press. Closed: anything else is refused before a turn runs.
OVERLAY_ACTIONS: frozenset[str] = frozenset(
    {"buy", "sell", "eat", "use", "equip", "unequip", "craft", "work",
     "bargain", "discharge", "renegotiate", "cut", "swear"}
)
#: Overlay-only: never in ``legal_intents``, so no story's turn schema moves
#: (docs/GOVERNANCE.md, NOT WIRED: the narrator cannot offer them).
OVERLAY_ONLY_ACTIONS: frozenset[str] = frozenset({"use", "equip", "unequip", "renegotiate", "cut", "swear"})
#: An overlay verb a dealt CARD does not refuse (v0.27.0 E4, spec 4.4): swearing writes only the
#: ending-intent track and its ``ending_closed_*`` flags, nothing a card is resolving.
OVERLAY_DURING_CARD: frozenset[str] = frozenset({"swear"})
#: The engine's verb for each overlay action, in the sentence the narrator is handed.
OVERLAY_WORDS: dict[str, str] = {
    "buy": "Buy", "sell": "Sell", "eat": "Eat", "use": "Use", "equip": "Put on",
    "unequip": "Take off", "craft": "Make", "work": "Work",
    "bargain": "Strike", "discharge": "Settle", "renegotiate": "Renegotiate", "cut": "Cut with", "swear": "Swear",
}
#: A press while a dealt card, an encounter, a set-piece or a job owns the turn.
OVERLAY_SCENE_REFUSAL = "That will have to wait: what is in front of you comes first."
#: A pair not on offer, with no skill reason of its own.
OVERLAY_STALE = "That is not on offer here and now."


def _use_rows(state: GameState) -> list[tuple[str, str]]:
    """Carried things with a ``use:`` block that ``inventory.use`` would not refuse now."""
    from engine.game import inventory

    out: list[tuple[str, str]] = []
    for entry in state.inventory:
        if entry.qty > 0 and inventory.use_spec(entry.id) and not inventory.use_refusal(state, entry.id):
            out.append((entry.id, inventory.name_of(entry.id)))
    return out


def _equip_rows(state: GameState) -> list[tuple[str, str]]:
    """Carried things with an ``equip:`` block, not already worn."""
    from engine.game import inventory

    worn = set(inventory.equipped(state).values())
    return [
        (entry.id, inventory.name_of(entry.id))
        for entry in state.inventory
        if entry.qty > 0 and entry.id not in worn and inventory.equip_spec(entry.id)
    ]


def _unequip_rows(state: GameState) -> list[tuple[str, str]]:
    """What is worn, slot by slot."""
    from engine.game import inventory

    return [
        (item_id, inventory.name_of(item_id))
        for _slot, item_id in sorted(inventory.equipped(state).items())
        if item_id
    ]


def _bargain_rows(state: GameState) -> list[tuple[str, str]]:
    """The templates the narrator's ``bargain`` could strike, uncapped; only where the story opts in."""
    from engine.game import threads

    if not threads.overlay_verbs_open():      # the opt-in (spec 6.4)
        return []
    return [(str(t["id"]), str(t.get("title") or t["id"])) for t in threads.offerable(state) if t.get("id")]


def _discharge_rows(state: GameState) -> list[tuple[str, str]]:
    """The live threads whose terms can be met now; only where the story opts in."""
    from engine.game import threads

    if not threads.overlay_verbs_open():
        return []
    return [(str(t["id"]), str(t.get("terms") or t["id"])) for t in threads.active(state)
            if t.get("id") and threads.can_discharge(state, t)]


def _renegotiate_rows(state: GameState) -> list[tuple[str, str]]:
    """``thread_id/variant_id`` for each variant a live thread may be turned into now."""
    from engine.game import threads
    from engine.game.quests import evaluate_condition

    if not threads.overlay_verbs_open():
        return []
    out: list[tuple[str, str]] = []
    for thread in threads.active(state):
        raw = threads.templates().get(str(thread.get("template"))) or {}
        for variant_id, body in ((raw.get("renegotiations") or {}) if isinstance(raw, dict) else {}).items():
            if not isinstance(body, dict) or str(variant_id) in (thread.get("negotiated") or []):
                continue
            if str(body.get("outcome") or "thread").strip().lower() == threads.OUTCOME_NONE:
                continue   # ending a sealed contract is a cut, not a renegotiation
            if evaluate_condition(state, body.get("requires")):
                out.append((f"{thread['id']}/{variant_id}", str(body.get("label") or variant_id)))
    return out


def _cut_rows(state: GameState) -> list[tuple[str, str]]:
    """``thread_id/cutter`` for each cutter that would work on a live thread now (death is an event)."""
    from engine.game import threads

    if not threads.overlay_verbs_open():
        return []
    out: list[tuple[str, str]] = []
    for thread in threads.active(state):
        for using in thread.get("can_cut_with") or []:
            if using == "death" or not threads.can_cut(state, str(thread["id"]), str(using))[0]:
                continue
            out.append((f"{thread['id']}/{using}",
                        f"the {str(using).replace('_', ' ')}: {thread.get('terms') or thread['id']}"))
    return out


def _swear_rows(state: GameState) -> list[tuple[str, str]]:
    """The endings that can be sworn now: ``swear_when:`` holds, nothing is locked, the ending is
    eligible and is not the fail-forward."""
    from engine.game import endings

    if not endings.swear_open(state) or endings.locked(state) != endings.NONE_ID:
        return []
    declared = endings.declared()
    fail = endings.fail_forward_id()
    sworn = endings.intent(state)     # an ending already sworn is shown as sworn, not offered again
    return [(eid, str((declared.get(eid) or {}).get("label") or eid))
            for eid in endings.eligible(state).eligible if eid not in (fail, sworn)]


_OVERLAY_ROWS = {
    "buy": _buy_rows, "sell": _sell_rows, "eat": _eat_rows, "craft": _craft_rows, "work": _work_rows,
    "use": _use_rows, "equip": _equip_rows, "unequip": _unequip_rows,
    "bargain": _bargain_rows, "discharge": _discharge_rows, "renegotiate": _renegotiate_rows,
    "cut": _cut_rows, "swear": _swear_rows,
}


def overlay_targets(state: GameState, *, vendor_name: Any = None) -> dict[str, list[tuple[str, str]]]:
    """
    What an overlay may press now: every ``OVERLAY_ACTIONS`` verb, its legal
    ``(target, label)`` rows UNCAPPED. Built BESIDE ``legal_intents``, never into
    it: the narrator's catalogue keeps its eight. Read only. A verb whose rows
    cannot be built (a story with no economy) is an empty list, never an error.
    """
    out: dict[str, list[tuple[str, str]]] = {}
    for action in sorted(OVERLAY_ACTIONS):
        try:
            rows = (_buy_rows(state, vendor_name) if action == "buy" and vendor_name is not None
                    else _OVERLAY_ROWS[action](state))
            out[action] = [(str(row[0]), str(row[1])) for row in rows]
        except Exception as exc:  # noqa: BLE001 -- one verb must not cost the list
            logger.debug("[intents] No overlay rows for %s: %s", action, exc)
            out[action] = []
    return out


def describe_overlay_intent(state: GameState, intent: Any, *, vendor_name: Any = None) -> str:
    """
    The engine's sentence for an overlay press -- ``"Use: Poultice bandage"`` --
    from ``overlay_targets``' label, never a raw id. ``describe_intent`` cannot
    serve: it reads ``legal_intents``, which never holds the overlay-only verbs
    or a target past the eighth. "" when the pair is not on offer now.
    """
    row = normalise(intent)
    action, target = str(row.get("action") or ""), str(row.get("target") or "")
    if action not in OVERLAY_ACTIONS or not target:
        return ""
    for candidate, label in overlay_targets(state, vendor_name=vendor_name).get(action, []):
        if candidate == target:
            # "Cut with the law: <terms>" reads as one phrase; every other verb takes a colon.
            return f"{OVERLAY_WORDS[action]} {label}" if action == "cut" else f"{OVERLAY_WORDS[action]}: {label}"
    return ""


def overlay_refusal(state: GameState, intent: Any) -> str:
    """Why an overlay pair is not on offer: the skill's own reason where it has one, else ``OVERLAY_STALE``."""
    row = normalise(intent)
    action, target = str(row.get("action") or ""), str(row.get("target") or "")
    try:
        if action == "sell":
            from engine.game import trade

            reason = trade.refusal_to_buy(state, target.partition("/")[0])
            if reason:
                return str(reason)
        if action == "craft":
            from engine.skills.builtin import mechanics

            reason = mechanics._craft_refusal(state, target, mechanics._load_recipes().get(target))
            if reason:
                return str(reason)
        if action == "use":
            from engine.game import inventory

            reason = inventory.use_refusal(state, target)
            if reason:
                return reason
        if action == "discharge":
            from engine.game import threads

            thread = threads.get(state, target)
            if thread is not None and thread.get("status") == threads.STATUS_ACTIVE                     and not threads.can_discharge(state, thread):
                return "The terms of that bargain cannot be met yet."
        if action == "renegotiate":
            from engine.game import threads
            from engine.game.quests import evaluate_condition

            thread_id, _, variant_id = target.partition("/")
            thread = threads.get(state, thread_id)
            if thread is None or thread.get("status") != threads.STATUS_ACTIVE:
                return "There is no live bargain there."
            raw = threads.templates().get(str(thread.get("template"))) or {}
            body = ((raw.get("renegotiations") or {}) if isinstance(raw, dict) else {}).get(variant_id)
            if not isinstance(body, dict):
                return "That bargain has no such terms."
            if str(body.get("outcome") or "thread").strip().lower() == threads.OUTCOME_NONE:
                return "Ending a sealed bargain is a cut, not a renegotiation."
            if variant_id in (thread.get("negotiated") or []):
                return "Those terms have been tried already."
            if not evaluate_condition(state, body.get("requires")):
                return "Those terms are not on the table yet."
        if action == "cut":
            from engine.game import threads

            thread_id, _, using = target.partition("/")
            reason = threads.cut_refusal(state, thread_id, using)     # in words, no id (v0.27.0 T14)
            if reason:
                return reason
        if action == "swear":
            from engine.game import endings

            if not endings.swear_open(state):
                return "The water will not take an oath yet."
            if target and target == endings.intent(state):
                return "Already sworn."
            if target in endings.declared():
                lock_reasons = endings.eligible(state).locked.get(target) or []
                if lock_reasons:
                    return str(lock_reasons[0]).split(". ")[0].rstrip(".") + "."
    except Exception as exc:  # noqa: BLE001 -- a reason must never cost the refusal
        logger.debug("[intents] No overlay reason for %s/%s: %s", action, target, exc)
    return OVERLAY_STALE


def legal_intents(state: GameState) -> tuple[IntentVerb, ...]:
    """
    Everything the engine will accept from a choice, given this exact state.

    Args:
        state: Live game state. Read only -- building the catalogue must never
            move the world, because it runs while a prompt is being assembled.

    Returns:
        The legal verbs, each with its legal targets. Empty for a story the
        engine can honour nothing for, which is what keeps the ``intent``
        property out of that story's grammar entirely.
    """
    if _job_open(state):
        # A burglary under way owns the turn the way a scene does: its stages
        # are the only legal moves. Offering travel would walk the player out
        # of a house the job believes they are still inside, and the Law's
        # patrol (which asks `scene_owns_turn`) must not stop them mid-job.
        #
        # FIRST, ahead of the card and encounter branches: nothing may take
        # the turn from a job while it is open. The director deals no card
        # over one (`director.ensure_scene`), and the watch's scene opens
        # only as the job CLOSES (`jobs.tick`), so this order never strands
        # an open scene -- it only stops one pre-empting the job's verbs.
        return _job_verbs(state)

    if _challenge_open(state):
        # A running set-piece owns the turn for the same reason an encounter
        # does: its steps are the only legal moves, and offering travel would
        # let the narrator walk the player out of a gauntlet the runner still
        # believes is open.
        step = _challenge(state)
        return (step,) if step is not None else ()

    if _card_open(state):
        # A dealt card is the turn, and answering it is the only thing on
        # offer. Same rule as the encounter branch below and for the same
        # reason: the engine owns the option list while a scene is open, so the
        # narrator cannot walk the player out of a scene the director believes
        # is still running. Checked FIRST because a card can open an encounter
        # but never the reverse.
        card = _card(state)
        return (card,) if card is not None else ()

    if _scene_open(state):
        # A scene is running and the engine owns the option list. Offering
        # travel here would let the narrator walk the player out of a
        # confrontation the encounter system believes is still open.
        #
        # The suppression is keyed on the scene being OPEN, not on approaches
        # being found. An encounter whose definition has gone missing yields no
        # approaches, and falling through to the ordinary verbs would then hand
        # the narrator a road out of a fight it cannot see -- the failure mode
        # would be a content bug quietly becoming an escape hatch.
        scene = _encounter(state)
        return (scene,) if scene is not None else ()

    if _social_world(state):
        from engine.social import world as social_world

        if _social_scene_open(state):
            # READ RECEIPTS in person (v0.23.0 spec §10.1): `scene`, `close`, and `do` for scenes.yaml's
            # shared activities; `go` only through a closer. Ahead of the shift: a scene is never at work.
            return social_world.scene_verbs(state)
        if state.social.get("at_work"):
            # READ RECEIPTS at work (v0.23.0 spec §8.4, m11): carry on or leave early, nothing else; the
            # phone stays usable.
            return social_world.work_verbs(state)

    verbs = [
        builder(state)
        for builder in (
            _travel,
            _rest,
            _eat,
            _check,
            _buy,
            # The economy's other half. `sell`, `work` and `forage` were
            # implemented, data-complete and unreachable: 17 jobs, a forage
            # table and a whole trade module that no choice could ever invoke,
            # while scripts/simulate.py drove all three directly and set every
            # balance constant against them.
            _sell,
            _work,
            _forage,
            # Making something. Offered only where a recipe is craftable now.
            _craft,
            # Watching a house. Offered only where a story declares premises.
            _case,
            # Opening a job. Offered only where a story declares jobs.
            _burgle,
            # Picking a pocket. Offered only where a story declares thievery.
            _lift,
            # Changing face. Offered only where a story declares a Law.
            _guise,
            # The two ways out of a cell. Offered only while the watch holds
            # the player -- which only a story with a Law can arrange.
            _pay_fine,
            _serve,
            _set_piece,
            _bargain,
            _discharge,
            _flag,
        )
    ]
    if _social_world(state):
        # READ RECEIPTS' world verbs (v0.23.0 spec §8.4-§8.5): `do {activity}` and `go {to}`. Gated on
        # `paths.social`, so no other story imports the module or sees a verb (seam pin 3).
        from engine.social import world as social_world

        verbs.extend(social_world.world_verbs(state))
    return tuple(verb for verb in verbs if verb is not None)


def _social_world(state: GameState) -> bool:
    """Whether the world verbs of a phone story apply (v0.23.0 T11): a social slice and `paths.social`.
    `state.social` is {} for every other story, so this is one attribute read there."""
    if not getattr(state, "social", None):
        return False
    from engine import social

    return social.declared()


def describe_intent(state: GameState, intent: Any) -> str:
    """
    A short player-facing label for what a choice will make the engine do.

    WHY THIS EXISTS. A choice's ``intent`` is executed before the next beat is
    written, and the narrator decides which choices carry one. It is told not to
    put an intent on a choice that is only talk (``engine/agents/prompts.py``),
    but nothing can enforce that -- no schema can read a sentence and tell
    movement from conversation. Measured once in a since-removed test story:
    "Ask what is
    required of you today" carried ``travel -> afterdeck``, the narration
    described sitting still at the table, and the save moved the player.

    Since it cannot be made unsamplable, it is made VISIBLE: the client renders
    this beside the choice, so a player who is about to be moved can see it
    before they commit rather than infer it from a location header afterwards.

    The label is taken from ``legal_intents`` rather than recomputed, so it is
    the SAME string the grammar's enum was built from -- one notion of what a
    target is called, including the travel verb's "somewhere, 2h" hours.

    Args:
        state: Live game state. Read only.
        intent: A choice's declared intent, in any shape ``normalise``
            accepts. Anything unrecognised yields "".

    Returns:
        A label like ``"The Afterdeck, 0h"``, or the engine's words for a verb
        that takes no target (``"Serve your time"``), or "" when there is nothing honest
        to say -- an absent intent, or one this state would refuse anyway.
    """
    row = normalise(intent)
    action = str(row.get("action") or "")
    if not action:
        return ""

    try:
        verb = find_verb(legal_intents(state), action)
    except Exception as exc:  # noqa: BLE001 -- a label must never cost a turn
        logger.debug("[intents] No catalogue to describe %r: %s", action, exc)
        return ""
    if verb is None:
        # Legal when the narrator wrote it, illegal now. Saying nothing is
        # right: `execute_intent` will refuse it and the refusal reaches the
        # prose, which is a better place for the news than a chip.
        return ""

    target = str(row.get("target") or "")
    if not target:
        # A verb that takes no target at all is worded by the engine's own
        # table (`ENGINE_CHOICE_WORDS`), never by its id: "pay_fine" on a chip
        # is a raw id in front of the player. A verb with no words there gets
        # nothing. A verb that DOES take one, with none declared, is malformed
        # and gets nothing rather than a half-sentence.
        return ENGINE_CHOICE_WORDS.get(action, "") if not verb.options else ""
    # Membership first: `label_for` falls back to the raw id, and an id is
    # exactly what this is meant to keep off the screen. A target that is not
    # in the catalogue will be refused at execution anyway.
    if target not in verb.targets:
        return ""
    label = player_label(state, action, target) or verb.label_for(target)

    # `check` labels its options with the bare skill name, because that is what
    # the catalogue is for -- the prompt block renders these too, so the labels
    # themselves are left alone and the READING is shaped here. "lore" on a chip
    # is cryptic; "lore check (standard)" is the sentence the engine is about to
    # act on.
    if action == "check":
        band = str(row.get("difficulty") or "")
        return f"{label} check ({band})" if band else f"{label} check"
    return label


def player_label(state: GameState, action: str, target: str) -> str:
    """
    The PLAYER's words for a target, where they differ from the catalogue's.

    A verb's option labels feed the narrator's prompt and the grammar's enum,
    and two of them were never written for the player:

    - ``card``: a beat's ``text`` is the narrator's direction and may carry
      author notes ("Sets `resisted_call`, which..."), so the chip reads
      ``director.player_label`` (the beat's ``label``, else its first sentence
      with code spans removed);
    - ``rest``: the catalogue names a rest entry by its de-underscored id
      ("sleep flophouse"), so the chip reads the entry's authored ``label``
      ("a pallet at Old Nance's") from the story's survival rules.

    "" for every other verb, and whenever there is nothing better to say: the
    caller falls back to ``IntentVerb.label_for``. Display only -- the prompt
    and the enum are untouched. Never raises.
    """
    try:
        if action == "card":
            from engine.content import director

            return director.player_options(state).get(target, "")
        if action == "rest":
            from engine.game import survival

            entry = (survival.load_rules().get("rest") or {}).get(target) or {}
            return " ".join(str(entry.get("label") or "").split()) if isinstance(entry, dict) else ""
    except Exception as exc:  # noqa: BLE001 -- a label must never cost a turn
        logger.debug("[intents] No player label for %s/%s: %s", action, target, exc)
    return ""


def find_verb(
    verbs: tuple[IntentVerb, ...], action: str
) -> Optional[IntentVerb]:
    """The verb with this name, or None."""
    for verb in verbs:
        if verb.action == action:
            return verb
    return None


# ---------------------------------------------------------------------------
# mapping an intent onto the skill that resolves it
# ---------------------------------------------------------------------------

#: Verb -> the registered skill that does the work. Every one of these is an
#: existing production entry point: nothing here reimplements a mechanic, so
#: the single writers (``effects.apply_effect``, ``clock.advance_time``) stay
#: the only things that touch state.
SKILL_FOR_ACTION: dict[str, str] = {
    "travel": "move_to",
    "rest": "rest",
    "eat": "eat",
    "check": "resolve_skill_check",
    "buy": "trade",
    "flag": "set_narrative_flag",
    "encounter": "encounter_approach",
    "card": "resolve_scene_card",
    "sell": "trade_sell",
    "work": "work",
    "forage": "forage",
    "craft": "craft_item",
    "set_piece": "start_set_piece",
    "challenge": "resolve_challenge",
    "bargain": "strike_bargain",
    "discharge": "discharge_thread",
    "case": "case_premise",
    "lift": "lift_purse",
    "guise": "change_guise",
    "pay_fine": "pay_fine",
    "serve": "serve_sentence",
    "burgle": "begin_job",
    "job": "job_stage",
    "flashback": "call_flashback",
    "abort": "abort_job",
    # READ RECEIPTS' world (v0.23.0 T11): system-only skills, reached through SOCIAL_WORLD_ACTIONS.
    "do": "social_do",
    "go": "social_go",
    # READ RECEIPTS in person (v0.23.0 T13): a scene's moves and its closers.
    "scene": "social_scene",
    "close": "social_close",
    # The overlay-only verbs (v0.25.0 E2): reached through `overlay_targets`, never `legal_intents`.
    "use": "use_item",
    "equip": "equip_item",
    "unequip": "unequip_item",
    # The contracts overlay and the oath (v0.27.0 E4).
    "renegotiate": "renegotiate_thread",
    "cut": "cut_thread",
    "swear": "swear_ending",
}

#: The world verbs of a phone story (v0.23.0 Plan decision 4): their skills are system-only, so
#: ``execute_intent`` resolves them as the system. Legal only where ``paths.social`` is declared.
SOCIAL_WORLD_ACTIONS: frozenset[str] = frozenset({"do", "go", "scene", "close"})

#: Which key in a skill's result means IT DID NOT HAPPEN, per verb. ``None``
#: means the verb has no refusal at all.
#:
#: This has to be declared rather than sniffed, and the reason is
#: ``resolve_skill_check``: its result carries ``success: false`` for a roll
#: that FAILED, which is an outcome the story is built out of, not a refusal.
#: A blanket scan for a false ``success`` marks every failed check as "this did
#: not happen", and the narrator is then told to write the attempt coming to
#: nothing when the engine has just applied a complication.
#:
#: ``move_to`` is the opposite case and the one that matters most: MoveResult
#: reports ``success: false`` with a ``message`` and no ``error`` key, so
#: ``execute_tool`` scored a refused walk as a SUCCESSFUL receipt --
#: ``receipts_block`` then handed the narrator "travelled to millhaven_gate
#: (4h, 20 stamina)" for a leg that was never walked. That is the exact
#: sentence a player must never read.
#:
#: ``rest`` is deliberately ``None``: it never refuses (AGENTS.md rule 6), and
#: a refusal path here would be a stamina soft-lock rebuilt one layer up.
REFUSAL_KEY_FOR_ACTION: dict[str, Optional[str]] = {
    "travel": "success",
    "rest": None,
    "eat": "success",
    "check": None,
    # `trade.buy` reports a refusal under `success` (can't afford it, not
    # stocked) and has never had an `ok` key -- the same class of bug as the
    # v0.8 `work` mistake, found here alongside the identical one on `sell`
    # (fixed the same way, below). A refused purchase reached the narrator as
    # a successful one until this read the key the skill actually returns.
    "buy": "success",
    "flag": "success",
    "encounter": "ok",
    # A beat the card does not carry, or a resolve against a scene that has
    # already closed, is a genuine refusal and the narrator must be told --
    # otherwise the card silently applies nothing and the prose describes a
    # consequence the engine never produced.
    "card": "ok",
    # `trade.sell` reports a refusal under `success`, same as `trade.buy` --
    # neither ever had an `ok` key, so the entry that said `"ok"` here never
    # matched what the skill actually returned and no refused sale was ever
    # caught (a vendor saying "you are not carrying that" reached the
    # narrator as a successful receipt). Task 6 is what noticed, wiring the
    # fence refusal through this same path.
    "sell": "success",
    # `work` answers "did it happen" under its own key, `worked`, because its
    # `success` is how the shift WENT -- reading that here marked every shift
    # worked badly as refused. `forage` reports a search that happened under
    # `success` whatever it found, so it is unaffected.
    "work": "worked",
    "forage": "success",
    # `ok` means the attempt was made (inputs and hours spent, a roll made);
    # how it went is `success`/`degree` -- a spoiled batch HAPPENED and must
    # be narrated as one (the `work` lesson). `ok: False` is only the engine
    # declining: unknown recipe, wrong station, a tool or an input missing.
    "craft": "ok",
    "set_piece": "ok",
    "challenge": "ok",
    "bargain": "ok",
    "discharge": "ok",
    # A watch that happened always learned something; `ok: False` is only the
    # engine declining (wrong district, nothing left to learn).
    "case": "ok",
    # `ok` means the hand went in. A caught hand HAPPENED and must be narrated
    # as one; reporting it under the refusal key is the v0.8 `work` mistake.
    # How it went is `success`/`noticed`; `ok: False` is only the engine
    # declining (nobody here by that name, asleep, inside a house).
    "lift": "ok",
    # `ok` means the guise changed. `seen` is how it went (whether the change
    # was noticed), not whether it happened -- the `work`/`lift` distinction
    # again: `ok: False` is only the engine declining (unknown guise, or its
    # item not carried).
    "guise": "ok",
    # `ok: False` is the engine declining: not held, or short of the fine.
    # Both are refusals -- nothing was paid and nobody was let out.
    "pay_fine": "ok",
    # A sentence served always happened; `ok: False` is only "not held".
    "serve": "ok",
    # `ok` means the job opened. `ok: False` is the engine declining: robbed,
    # wrong district, a job already open, held, or a scene owning the turn.
    "burgle": "ok",
    # `ok` means the stage was attempted (hours spent, a roll made, or the
    # watch arriving first); how it went is `outcome` -- a noisy failure
    # HAPPENED and must be narrated as one (the v0.8 `work` lesson). `ok:
    # False` is only the engine declining: no job open, or not an approach
    # of the stage the job is at.
    "job": "ok",
    # `ok` means the flashback was called on. `ok: False` is the engine
    # declining: no job open, an unknown kind, or one no longer legal (wrong
    # stage, already used, unaffordable, or its `requires` unmet).
    "flashback": "ok",
    # `ok: False` only when no job is open to walk away from.
    "abort": "ok",
    # `ok: False` is the engine declining: an activity not here, a place not reachable from here.
    # An activity a buzz cut short HAPPENED (`stopped`), and is narrated as one.
    "do": "ok",
    "go": "ok",
    # A move always HAPPENS: a misstep or a question they steer away from is an outcome (its `band`), never
    # a refusal (spec §19.6). `ok: False` is only the engine declining: no scene open, no such move.
    "scene": "ok",
    # `ok: False` is the engine declining: no scene open, or a closer not on offer now.
    "close": "ok",
    # The overlay-only verbs (v0.25.0 E2): each skill answers `ok: False` only when the engine declined.
    "use": "ok",
    "equip": "ok",
    "unequip": "ok",
    "renegotiate": "ok",
    "cut": "ok",
    "swear": "ok",
}


def declined_reason(action: str, result: Any) -> str:
    """
    The skill's own refusal, or "" if it did what it was asked.

    Args:
        action: The intent verb, which decides which key is even consulted.
        result: The decoded skill result.

    Returns:
        A player-independent reason string for the narrator, or "".
    """
    key = REFUSAL_KEY_FOR_ACTION.get(action)
    if key is None or not isinstance(result, dict):
        return ""
    if result.get(key) is not False:
        return ""
    return str(
        result.get("message")
        or result.get("reason")
        or result.get("error")
        or "the engine declined"
    )


def normalise(intent: Any) -> dict[str, str]:
    """
    Coerce whatever came off the wire into a plain ``{action, target, ...}``.

    Returns an empty dict for anything that is not a usable intent, which is
    what makes a model that emits none -- or an old save that carries none --
    degrade to the behaviour the game had before this module existed.
    """
    if not isinstance(intent, dict):
        return {}
    action = str(intent.get("action") or "").strip()
    if not action:
        return {}
    out = {"action": action}
    target = str(intent.get("target") or "").strip()
    if target:
        out["target"] = target
    difficulty = str(intent.get("difficulty") or "").strip()
    if difficulty:
        out["difficulty"] = difficulty
    return out


def refusal(intent: dict[str, str], reason: str) -> dict[str, Any]:
    """
    The engine declining an intent, in the shape a receipt takes.

    ``success`` is False and ``refused`` marks it as the engine's own decision
    rather than a skill that errored, which is what
    ``prompts.receipts_block`` renders as an explicit "this did not happen".
    """
    return {
        "type": "intent",
        "skill": str(intent.get("action") or "intent"),
        "args": dict(intent),
        "result": {"error": reason},
        "success": False,
        "refused": True,
        "intent": dict(intent),
    }


def to_tool_call(
    state: GameState, intent: dict[str, str]
) -> tuple[str, dict[str, Any]]:
    """
    Translate a legal intent into the skill call that resolves it.

    Args:
        state: Live state, for the verbs whose arguments are derived rather
            than named (``buy`` splits its composite target).
        intent: An intent already checked against :func:`legal_intents`.

    Returns:
        ``(skill name, kwargs)``.

    Raises:
        KeyError: If the action has no registered skill. Callers check
            legality first, so this is a programming error rather than a
            model error.
    """
    action = intent["action"]
    name = SKILL_FOR_ACTION[action]
    target = intent.get("target", "")

    if action == "travel":
        return name, {"location_id": target}
    if action == "rest":
        return name, {"kind": target}
    if action == "eat":
        return name, {"item_id": target}
    if action == "check":
        return name, {
            "skill": target,
            "difficulty": intent.get("difficulty") or "standard",
            "reason": f"the player's chosen {target} attempt",
        }
    if action == "buy":
        npc_id, _, item_id = target.partition("/")
        return name, {
            "action": "buy",
            "npc_id": npc_id,
            "item_id": item_id,
            "qty": 1,
        }
    if action == "flag":
        return name, {"flag_id": target}
    if action == "encounter":
        return name, {"approach": target}
    if action == "card":
        return name, {"chosen": target}
    if action == "sell":
        # Same composite shape as `buy`: one enum entry has to name both the
        # vendor and the goods, because a flat pair of enums would make
        # "sell the baker's oven to the baker" samplable.
        npc_id, _, item_id = target.partition("/")
        return name, {"npc_id": npc_id, "item_id": item_id, "qty": 1}
    if action == "work":
        return name, {"job_id": target}
    if action == "forage":
        return name, {"node_id": target}
    if action == "craft":
        return name, {"recipe_id": target}
    if action == "set_piece":
        return name, {"piece_id": target}
    if action == "challenge":
        # A puzzle's answer is free text and a gauntlet's choice is an enum
        # entry; the skill takes both and uses whichever it was given.
        return name, {"choice": target, "answer": target}
    if action == "bargain":
        return name, {"template_id": target}
    if action == "discharge":
        return name, {"thread_id": target}
    if action in ("renegotiate", "cut"):
        return name, {"target": target}
    if action == "swear":
        return name, {"ending_id": target}
    if action == "case":
        return name, {"premise_id": target}
    if action == "lift":
        return name, {"npc_id": target}
    if action == "guise":
        return name, {"guise_id": target}
    if action == "burgle":
        return name, {"premise_id": target}
    if action == "job":
        return name, {"approach": target}
    if action == "flashback":
        return name, {"kind": target}
    if action == "abort":
        return name, {}
    if action == "do":
        return name, {"activity": target}
    if action == "go":
        return name, {"to": target}
    if action in ("scene", "close"):
        # A composite target (`ask_about:<topic>`, `call_it_a_night:promise:morning`): the skill splits it
        # at the first `:` (Plan decision 5).
        return name, {"target": target}
    if action in ("use", "equip"):
        return name, {"item_id": target}
    if action == "unequip":
        return name, {"slot": "", "item_id": target}
    if action in ("pay_fine", "serve"):
        # No target: the custody record already says what is owed.
        return name, {}
    raise KeyError(action)


__all__ = [
    "DIFFICULTY_BANDS",
    "ENGINE_CHOICE_WORDS",
    "IntentVerb",
    "OVERLAY_ACTIONS",
    "OVERLAY_DURING_CARD",
    "OVERLAY_ONLY_ACTIONS",
    "OVERLAY_SCENE_REFUSAL",
    "OVERLAY_STALE",
    "OVERLAY_WORDS",
    "REFUSAL_KEY_FOR_ACTION",
    "SKILL_FOR_ACTION",
    "SOCIAL_WORLD_ACTIONS",
    "declined_reason",
    "describe_overlay_intent",
    "find_verb",
    "legal_intents",
    "normalise",
    "overlay_refusal",
    "overlay_targets",
    "refusal",
    "card_alone_owns_turn",
    "scene_owns_turn",
    "to_tool_call",
]
