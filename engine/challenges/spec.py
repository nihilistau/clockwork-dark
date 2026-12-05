"""
Challenge Specs — validate and bound what the model proposes
============================================================

The model composes; the engine bounds. This module is the bounding.

WHY BOUNDS ARE THE WHOLE POINT. A challenge is the one place a language model
gets to author structure the engine will then execute -- steps, branches, an
answer, a reward. That is genuinely useful (combat and a single skill check are
otherwise the entire vocabulary of the game) and it is exactly the shape of
feature that hands out 900 gold the first time a model gets excited. So nothing
here trusts a number:

  * **Difficulty is a band, never a raw DC.** The model picks from the seven
    canon bands and ``engine/game/checks.py`` maps the band to a number. There
    is no integer for it to inflate, and the mapping stays in one place where a
    balance pass can find it.
  * **Rewards are clamped per effect and capped in count.** A reward is a list
    of ordinary engine effects, so it goes through the one validated writer;
    the ceilings here sit in front of that.
  * **Size is capped.** Steps, nodes, options, outcomes and text length all
    have limits, because an oversized spec lands in ``GameState`` and is then
    paid for in every save write and every turn payload forever.

Clamping is preferred to rejection. A challenge with an over-generous reward is
still a good scene; refusing it hands narration of the outcome back to the
model unrolled, which is the failure the two-phase turn loop exists to prevent.
Rejection is reserved for specs that are structurally unusable.

WHY THE CEILINGS ARE DERIVED NOW. ``EFFECT_CEILINGS`` and
``ALLOWED_EFFECT_TYPES`` used to be literal lists of one story's stat names --
gold, hp, stamina, focus, craft, awareness, hunger, reputation. That is a
perfectly good bound for The Clockwork Dark and a total wall for anything else:
a model-composed challenge in a story built on favor, autonomy, corruption and
knowledge could not touch a single one of its meters, because every one of them
would be dropped as a disallowed type before it reached the dispatcher. The
bounding layer was doing its job and enforcing the wrong story.

So the ceilings are now READ OFF THE SCHEMA the running story declared. A value
with bounds gets a ceiling proportional to its range -- a scene may move a
0-100 meter by about a sixth of it, and a 0-5 progress clock by one -- because
the thing being bounded is "how much of this value may one scene be worth", and
that question is answered by the value's own scale, not by a name. A story that
disagrees says so in ``data/rules/challenge_bounds.yaml``; nothing is
hardcoded and nothing is unbounded.

The engine's own base table survives underneath as the floor. It still names
the flagship's stats, because those are ``backing: field`` values whose real
ceilings were chosen against ``data/economy.yaml`` and are not derivable from
a min/max pair: 25 gold is a balance decision, not a sixth of a range.

Version: v0.2.0 [2026-08-08]
"""

from __future__ import annotations

import logging
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterator, Optional

import yaml

from engine import yamlio

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parents[2]

KINDS: tuple[str, ...] = ("skill_gauntlet", "decision_tree", "puzzle", "dice_table")

#: The seven canon skills of The Clockwork Dark -- the FALLBACK, used only when
#: the running story ships no skill table. A challenge naming anything else is
#: retargeted rather than refused; see AGENTS.md "Canon IDs".
SKILLS: tuple[str, ...] = (
    "persuasion",
    "stealth",
    "sympathy",
    "lore",
    "craft",
    "survival",
    "nerve",
)
DEFAULT_SKILL = "nerve"


def story_skills() -> tuple[str, ...]:
    """
    The skills the RUNNING story's check rules declare.

    ``engine/game/checks.py`` already resolves every check against
    ``data/rules/skills.yaml``, so that file is the authority on what a skill
    is; this module was keeping a second copy of the list, which meant a story
    with its own skills would have had every step of every gauntlet retargeted
    to ``nerve``. Falls back to the canon seven when the table is unreadable --
    a story whose rules file is broken should get the flagship's vocabulary,
    not an empty one that rejects everything.
    """
    try:
        from engine.game.checks import load_skill_rules

        declared = (load_skill_rules() or {}).get("skills") or {}
        names = tuple(str(k) for k in declared)
        return names or SKILLS
    except Exception as exc:  # noqa: BLE001 -- never block a turn on introspection
        logger.debug("[challenges] No story skill table, using canon seven: %s", exc)
        return SKILLS


def default_skill() -> str:
    """The skill an unrecognised one is retargeted to. First declared, else nerve."""
    names = story_skills()
    return DEFAULT_SKILL if DEFAULT_SKILL in names else (names[0] if names else DEFAULT_SKILL)

#: The canon difficulty bands, in order. Bands are the ONLY way a spec can
#: express difficulty, which is what keeps DCs inside the engine's table.
DIFFICULTIES: tuple[str, ...] = (
    "trivial",
    "easy",
    "standard",
    "hard",
    "severe",
    "legendary",
)
DEFAULT_DIFFICULTY = "standard"

# -- structural bounds ------------------------------------------------------
MAX_STEPS = 6
MAX_NODES = 24
MAX_OPTIONS = 6
MAX_OUTCOMES = 12
MAX_ATTEMPTS = 5
#: A line of MODEL-composed text: bounded, because a model mid-turn can write
#: at any length and every character lands in a payload and a save.
MAX_TEXT = 400
#: A line of AUTHORED text -- a story's own file, on the ``authored=True``
#: bounder path (deck cards and beats, ending modules, set-pieces). Set above
#: the longest shipped authored line (1097 characters at v0.17 T8 fix round
#: 3, 899 since the final review moved author's notes to comments; measured
#: across all six stories) with room to spare: the cap bounds model
#: output, and authored text past it was being cut, unseen, before the
#: narrator read it. Past it, the validator says so (``TEXT_CUT``).
MAX_AUTHORED_TEXT = 1500
MAX_ID = 64

#: Sides a dice_table may roll. Bounded so a "d1000000" table cannot be used to
#: express a probability the designer never reviewed.
ALLOWED_DICE: tuple[int, ...] = (4, 6, 8, 10, 12, 20)
DEFAULT_DIE = 6

# -- reward ceilings --------------------------------------------------------
#: Maximum number of effects one outcome may apply.
MAX_EFFECTS = 4

#: Per-effect magnitude ceilings for the engine's own kinds, as absolute values.
#: These are deliberately mean: a challenge is a scene, not a treasure room, and
#: the economy is tuned against day-scale earnings (see data/economy.yaml).
#:
#: This is the BASE table, not the whole table -- see ``effect_ceilings()``. It
#: stays hand-written because these numbers are balance decisions taken against
#: the flagship's economy and cannot be derived from a min/max pair.
EFFECT_CEILINGS: dict[str, int] = {
    "gold": 25,
    "hp": 10,
    "stamina": 40,
    "focus": 5,
    "craft": 3,
    "awareness": 10,
    "hunger": 25,
    "reputation": 10,
    # One scene's worth of pushback against the doom clock (R-06). Sized
    # against the quest grants: a set-piece victory is worth about one
    # whisper-arc quest, never a march arc's whole reward.
    "doom_resistance": 15,
}

#: Item quantity ceiling for an `item` effect.
MAX_ITEM_QTY = 3

#: Effect types a model-composed challenge may use REGARDLESS of story.
#: Everything else is dropped unless the running story declared it as a value.
#: Notably absent: `wound` and `check_penalty` with unbounded expiry;
#: `ledger_fact`, which would let a challenge write itself into memory as
#: established truth; and `track`, which writes the enum-valued spine -- an
#: ending intent set by a dice table is not a scene, it is a hijack.
ALLOWED_EFFECT_TYPES: frozenset[str] = frozenset(
    {"gold", "hp", "stamina", "focus", "craft", "awareness", "hunger",
     "reputation", "item", "remove_item", "flag", "doom_resistance"}
)

#: Effect types AUTHORED content may use and a model-composed spec may not.
#:
#: These are structural rather than large. Nothing here can be clamped into
#: safety, because the risk is not magnitude -- `ending_lock` is the point of no
#: return whatever number you attach to it, and the note above about `track` is
#: the same argument: "an ending intent set by a dice table is not a scene, it
#: is a hijack."
#:
#: The distinction this draws is between a human writing a finale into a YAML
#: file on disk and a model composing a challenge mid-turn. The bounder used to
#: make no such distinction, and its docstring defended that ("the ceiling
#: exists because of what a scene IS, not because of who wrote it") -- which is
#: correct about SIZE and wrong about CAPABILITY. Day 9's own point-of-no-return
#: beat could not end the game, so the finale was a document describing a
#: mechanism it had no way to invoke.
#:
#: ``quash_reports`` is the same kind of thing for the Law: a bribed
#: sergeant's thread discharges through it (HUE & CRY's ``brask_bribe``), and
#: it has no magnitude to clamp -- it makes a file go missing. A model-composed
#: challenge that could erase the watch's reports would be a dice table
#: pardoning the player.
#:
#: ``report`` is its other half (v0.15): the victim of a squeeze left
#: uncollected goes to the watch (HUE & CRY's blackmail threads, ``on_break``).
#: It has no magnitude either -- the deed's severity is read from the law
#: file, never from the effect -- and it files a deed the law file names, on
#: a guise and a jurisdiction it knows, or is refused. A model-composed
#: challenge that could file reports would be a dice table framing the
#: player, so it stays authored-only like the rest of this set.
#:
#: ``law_discharge`` and ``law_unlink`` (v0.16) are the alibi's two halves:
#: an authored card that presents a night in the cells as proof closes the
#: robberies it covers (``law_discharge``, by ``deed_ids`` or by ``alibi:
#: true``, resolved when the card is played) and breaks the watch's belief
#: that the player is the Magpie (``law_unlink``). Neither has a magnitude;
#: from a model-composed challenge either would be a dice table pardoning
#: the player, so both are authored-only.
#:
#: ``ledger_fact`` (v0.16 T7) is what the story now KNOWS: HUE & CRY's
#: accusation, named rightly, remembers that the captain believed you and who
#: the Magpie is. It has no magnitude -- the ledger clips its text -- and it
#: is one of the kinds ``ALLOWED_EFFECT_TYPES``' note keeps from a model-composed
#: challenge on purpose (a dice table writing itself into memory as
#: established truth), so authored content gets it here and a model never.
#:
#: ``thread`` (v0.27.0 E3) is an authored card keeping a bargain: sealing a
#: template (through a renegotiation, or as a gift's auto-thread), discharging
#: or cutting the live thread of one. It has no magnitude -- the template's own
#: hooks carry the price -- and a dice table sealing the player into a contract
#: is a hijack, so it is authored-only. This set also admits it in a thread's
#: own hooks (``threads._bound_effects``); the validator refuses it there
#: (``thread_effect_in_thread_hook``), so a break cannot seal another bargain
#: from inside ``expire_due``.
STRUCTURAL_EFFECT_TYPES: frozenset[str] = frozenset(
    {"ending_intent", "ending_lock", "ending_module", "quash_reports", "report",
     "law_discharge", "law_unlink", "ledger_fact", "thread"}
)

#: Effect types an AUTHORED CHALLENGE -- a set-piece from the story's own
#: files -- may use on top of the structural ones, and nothing else may.
#:
#: ``release`` frees the player from the watch's custody. A story's break-out
#: scene (a set-piece gated ``requires: {in_custody: true}``) is the one
#: authored place that should be able to do that; the two engine ways out,
#: ``law.pay_fine`` and ``law.serve_sentence``, call it directly. It is NOT in
#: ``STRUCTURAL_EFFECT_TYPES`` because threads and deck gates bound through
#: that set: a sealed bargain or a dealt card that opened the cell door would
#: be a pardon with no scene behind it. A model-composed spec gets neither
#: set -- a dice table springing the player is the hijack the note on
#: ``track`` above describes.
AUTHORED_CHALLENGE_EFFECT_TYPES: frozenset[str] = frozenset({"release"})

#: Effect types an AUTHORED CHOICE -- an option a story's manifest declares,
#: today only ``entry.opening`` (``engine/game/authored_choice.py``) -- may
#: use on top of the structural ones, and nothing else may.
#:
#: ``arrest`` is how "hold out your wrists and go quietly" is an arrest and
#: not a walk: HUE & CRY's opening, where the Lantern takes the stranger in on
#: the quay. Not structural, for ``release``'s reason turned round: a dealt
#: card or a sealed bargain that could lock the player up would be a sentence
#: with no stop behind it. A model-composed spec, a card, a thread and a
#: set-piece get none of it; the watch's own stop (an encounter outcome) and
#: a quest hook were already unbounded authored content.
AUTHORED_CHOICE_EFFECT_TYPES: frozenset[str] = frozenset({"arrest"})

#: How much of a bounded value's RANGE one scene may be worth.
#:
#: A sixth. The number is set by what the authored content actually asks for:
#: the largest single-beat meter swing in the Wicked Garden day scripts is
#: Favor +15 on a 0-100 scale, and the intent is that a challenge can express
#: the biggest authored beat and nothing larger. It also lands correctly at the
#: small end -- a 0-5 progress clock rounds to 1, so a scene may tick a clock
#: once and never slam it to its setpiece from a single dice row.
SCHEMA_CEILING_FRACTION = 1.0 / 6.0

#: Ceiling for a declared value with no bounds to take a fraction of. A story
#: may declare an open-ended accumulator (Wicked Garden's time debt has a floor
#: and no ceiling); "unbounded" must not mean "unbounded per scene".
DEFAULT_UNBOUNDED_CEILING = 10


def _bounds_path() -> Optional[Path]:
    """The bounds file, or None when the story declares none."""
    from engine.config import get_config

    rel = str(get_config().get("paths.challenge_bounds", "") or "").strip()
    return (_ROOT / rel) if rel else None


@lru_cache(maxsize=8)
def _read_bounds(path_str: str, _mtime: float) -> dict[str, Any]:
    """
    Parse the per-story ceiling overrides, memoized on (path, mtime).

    Keyed on mtime as well as path so the cache invalidates on a file edit or a
    repointed ``paths.challenge_bounds`` without this module having to be
    registered in engine/games/caches.py, which it does not own.
    """
    try:
        with Path(path_str).open(encoding="utf-8") as handle:
            return yamlio.safe_load(handle) or {}
    except (OSError, yaml.YAMLError) as exc:
        logger.warning("[challenges] Unreadable challenge bounds: %s", exc)
        return {}


def load_bounds() -> dict[str, Any]:
    """Story-declared ceiling overrides. Absent file means "derive everything"."""
    path = _bounds_path()
    if path is None:
        return {}
    try:
        mtime = path.stat().st_mtime
    except OSError:
        return {}
    return _read_bounds(str(path), mtime)


def _derived_ceiling(spec: Any) -> int:
    """One declared value's per-scene ceiling, from its own scale."""
    if spec.minimum is None or spec.maximum is None:
        return DEFAULT_UNBOUNDED_CEILING
    span = float(spec.maximum) - float(spec.minimum)
    # Floor of 1: a value a challenge may touch but never move is worse than a
    # value it may not touch, because the effect still produces a receipt
    # claiming something happened.
    return max(1, int(round(span * SCHEMA_CEILING_FRACTION)))


def _schema_values() -> dict[str, Any]:
    """The running story's declared values, or {} when it declares none."""
    try:
        from engine.state.active import active_schema

        return dict(active_schema().values)
    except Exception as exc:  # noqa: BLE001 -- never block a turn on introspection
        logger.debug("[challenges] No active state schema: %s", exc)
        return {}


def ceilings_for(values: dict[str, Any], bounds: dict[str, Any]) -> dict[str, int]:
    """
    Per-effect magnitude ceilings for a story with these declared ``values``
    and this bounds file (``effect_ceilings``' precedence, made pure).

    Precedence, weakest first:

      1. derived from each declared value's own bounds,
      2. the engine's base table (balance numbers that are not derivable),
      3. ``data/rules/challenge_bounds.yaml`` (the story's explicit word).
    """
    ceilings: dict[str, int] = {
        name: _derived_ceiling(spec) for name, spec in values.items()
    }
    ceilings.update(EFFECT_CEILINGS)
    for name, raw in ((bounds or {}).get("ceilings") or {}).items():
        ceilings[str(name)] = max(0, _int(raw))
    return ceilings


def allowed_for(values: dict[str, Any], bounds: dict[str, Any]) -> frozenset[str]:
    """
    Effect types a model-composed challenge may use in a story with these
    declared ``values`` and this bounds file (``allowed_effect_types``' rule,
    made pure): the engine's base set plus every declared value, less the
    bounds file's ``denied:`` list.
    """
    allowed = set(ALLOWED_EFFECT_TYPES) | set(values)
    for name in (bounds or {}).get("denied") or []:
        allowed.discard(str(name))
    return frozenset(allowed)


#: V1 (v0.28.0): the ceilings and allowed types of the story being VALIDATED, which need not be the
#: running one (``validation.validate_story`` never activates). None -- every turn -- reads the running story.
_VALIDATING: ContextVar[Optional[tuple[dict[str, int], frozenset[str]]]] = ContextVar(
    "spec_validating", default=None
)


@contextmanager
def bounds_of(ceilings: dict[str, int], allowed: frozenset[str]) -> Iterator[None]:
    """Bound authored effects as the named story would (the validator's scope; never set by a turn)."""
    token = _VALIDATING.set((dict(ceilings), frozenset(allowed)))
    try:
        yield
    finally:
        _VALIDATING.reset(token)


def effect_ceilings() -> dict[str, int]:
    """
    Per-effect magnitude ceilings for the RUNNING story.

    Precedence, weakest first:

      1. derived from each declared value's own bounds,
      2. the engine's base table (balance numbers that are not derivable),
      3. ``data/rules/challenge_bounds.yaml`` (the story's explicit word).

    Rebuilt per call rather than cached: it is a dict comprehension over a few
    dozen entries, and a cache here would be a fourth thing to invalidate on a
    game swap for no measurable gain. Inside ``bounds_of`` (the validator's
    scope, v0.28.0 V1) it answers for the story being validated instead.
    """
    scoped = _VALIDATING.get()
    if scoped is not None:
        return dict(scoped[0])
    return ceilings_for(_schema_values(), load_bounds())


def allowed_effect_types() -> frozenset[str]:
    """
    Effect types a model-composed challenge may use in the RUNNING story.

    The engine's base set, plus every value the story declared -- which is what
    lets a challenge in another story award its own meters instead of having
    every one of them silently dropped. A story may subtract with a
    ``denied:`` list; it may not add a type the dispatcher does not implement,
    because the drop would then happen one layer later and without a receipt.
    Inside ``bounds_of`` (v0.28.0 V1) it answers for the story being validated.
    """
    scoped = _VALIDATING.get()
    if scoped is not None:
        return scoped[1]
    return allowed_for(_schema_values(), load_bounds())


@dataclass
class SpecResult:
    """A validated spec, or the reason there isn't one."""

    ok: bool
    spec: dict[str, Any] = field(default_factory=dict)
    error: str = ""
    #: Human-readable record of every clamp applied. Surfaced in the receipt so
    #: a designer can see the engine disagreeing with the model.
    adjustments: list[str] = field(default_factory=list)


#: How a text cut is recorded in an adjustment list: the validator
#: (``validation.check_truncated_content``) reads the phrase back.
TEXT_CUT = "characters, cut to"
#: How an outcome's effect cut is recorded (``clamp_outcome``).
EFFECTS_CUT = "kept first"


def text_cap(authored: bool) -> int:
    """The text cap for this bounder path: authored lines get the room a
    story's own file needs, model-composed ones stay bounded."""
    return MAX_AUTHORED_TEXT if authored else MAX_TEXT


def _text(value: Any, *, limit: int = MAX_TEXT, adjustments: Optional[list[str]] = None,
          what: str = "text") -> str:
    """Coerce to a bounded single string.

    A cut is RECORDED in ``adjustments`` when one is passed (v0.17 T8 fix
    round 2): an authored line that loses its end loses it silently at play
    time, so the validator reads the record back and names it.
    """
    text = str(value or "").strip()
    if len(text) > limit:
        if adjustments is not None:
            adjustments.append(f"{what} was {len(text)} {TEXT_CUT} {limit}")
        text = text[:limit]
    return text


def _ident(value: Any, fallback: str = "") -> str:
    """Coerce to a bounded identifier."""
    return str(value or fallback).strip()[:MAX_ID]


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _clamp_effect(
    effect: Any,
    adjustments: list[str],
    *,
    authored: bool = False,
    extra_types: frozenset[str] = frozenset(),
) -> Optional[dict[str, Any]]:
    """
    Bound one effect, or drop it.

    Returns None when the effect is unusable or of a type the caller is not
    allowed to apply.

    Args:
        authored: True for effects read from a story's own YAML on disk, False
            for a model-composed spec. It widens the type allowlist by
            ``STRUCTURAL_EFFECT_TYPES`` and changes nothing else -- every
            magnitude clamp still applies, because a beat's size is bounded by
            what a scene IS and not by who wrote it.
        extra_types: Further types this caller admits. Only an authored
            challenge passes any (``AUTHORED_CHALLENGE_EFFECT_TYPES``).
    """
    if not isinstance(effect, dict):
        return None
    kind = str(effect.get("type", "")).strip().lower()

    # `{type: value, name: favor}` is the explicit form of `{type: favor}`.
    # Bounded under the NAME either way, because the ceiling belongs to the
    # value, not to the spelling the author chose.
    bounded_name = kind
    if kind == "value":
        bounded_name = str(
            effect.get("name") or effect.get("id") or ""
        ).strip().lower()
        if not bounded_name:
            adjustments.append("dropped value effect with no name")
            return None

    allowed = allowed_effect_types()
    if authored:
        allowed = allowed | STRUCTURAL_EFFECT_TYPES
    allowed = allowed | extra_types
    if bounded_name not in allowed:
        adjustments.append(f"dropped disallowed effect type {bounded_name!r}")
        return None

    bounded = dict(effect)
    bounded["type"] = kind
    if kind == "value":
        bounded["name"] = bounded_name

    ceiling = effect_ceilings().get(bounded_name)
    if ceiling is not None:
        delta = _int(effect.get("delta"))
        if abs(delta) > ceiling:
            capped = ceiling if delta > 0 else -ceiling
            adjustments.append(f"{bounded_name} delta {delta:+d} clamped to {capped:+d}")
            delta = capped
        bounded["delta"] = delta
        # `set:` bypasses the delta ceiling entirely -- a challenge that may
        # move favor by 16 must not be able to write favor = 100 instead. A
        # model-composed spec expresses change, never absolute state.
        if "set" in bounded:
            adjustments.append(f"{bounded_name} 'set' dropped; a challenge may only adjust")
            bounded.pop("set", None)

    if kind in ("item", "remove_item"):
        item_id = _ident(effect.get("item_id") or effect.get("id"))
        if not item_id:
            adjustments.append("dropped item effect with no id")
            return None
        bounded["item_id"] = item_id
        quantity = max(1, _int(effect.get("qty"), 1))
        if quantity > MAX_ITEM_QTY:
            adjustments.append(f"item qty {quantity} clamped to {MAX_ITEM_QTY}")
            quantity = MAX_ITEM_QTY
        bounded["qty"] = quantity
        bounded["name"] = _text(effect.get("name") or item_id.replace("_", " "), limit=80,
                                adjustments=adjustments, what="item name")

    if kind == "flag":
        name = _ident(effect.get("flag") or effect.get("name"))
        if not name:
            adjustments.append("dropped flag effect with no name")
            return None
        bounded["flag"] = name

    if kind == "reputation":
        faction = _ident(effect.get("faction") or effect.get("id"))
        if not faction:
            adjustments.append("dropped reputation effect with no faction")
            return None
        bounded["faction"] = faction

    return bounded


def clamp_outcome(
    raw: Any,
    adjustments: list[str],
    *,
    authored: bool = False,
    extra_types: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """
    Bound one outcome block (``reward`` or ``fail``).

    Shape: ``{"text": str, "effects": [effect, ...]}``.

    Args:
        authored: True when the block came from a story's own file rather than
            from a model. Defaults to False so the strict path stays the one a
            caller gets by not thinking about it.
        extra_types: Passed to ``_clamp_effect``; see
            ``AUTHORED_CHALLENGE_EFFECT_TYPES``.
    """
    if not isinstance(raw, dict):
        return {"text": "", "effects": []}

    effects_in = raw.get("effects")
    effects_in = effects_in if isinstance(effects_in, list) else []
    if len(effects_in) > MAX_EFFECTS:
        adjustments.append(
            f"outcome had {len(effects_in)} effects, {EFFECTS_CUT} {MAX_EFFECTS}"
        )
        effects_in = effects_in[:MAX_EFFECTS]

    bounded: list[dict[str, Any]] = []
    for entry in effects_in:
        clamped = _clamp_effect(
            entry, adjustments, authored=authored, extra_types=extra_types
        )
        if clamped is not None:
            bounded.append(clamped)

    return {"text": _text(raw.get("text"), limit=text_cap(authored), adjustments=adjustments,
                          what="outcome text"),
            "effects": bounded}


def _clamp_options(raw: Any, adjustments: list[str], *, node: str) -> list[dict[str, str]]:
    """Bound a decision-tree node's options."""
    options_in = raw if isinstance(raw, list) else []
    if len(options_in) > MAX_OPTIONS:
        adjustments.append(f"node {node!r} had {len(options_in)} options, kept {MAX_OPTIONS}")
        options_in = options_in[:MAX_OPTIONS]
    options: list[dict[str, str]] = []
    for entry in options_in:
        if not isinstance(entry, dict):
            continue
        option_id = _ident(entry.get("id"))
        if not option_id:
            continue
        options.append(
            {
                "id": option_id,
                "text": _text(entry.get("text"), limit=160, adjustments=adjustments,
                              what=f"node {node!r} option text"),
                "goto": _ident(entry.get("goto")),
            }
        )
    return options


def _challenge_outcome(raw: Any, adjustments: list[str], authored: bool) -> dict[str, Any]:
    """
    Bound one outcome of a CHALLENGE: ``clamp_outcome``, plus
    ``AUTHORED_CHALLENGE_EFFECT_TYPES`` when the challenge is a set-piece from
    the story's own files. Threads and deck gates call ``clamp_outcome``
    directly and never get those.
    """
    extra = AUTHORED_CHALLENGE_EFFECT_TYPES if authored else frozenset()
    return clamp_outcome(raw, adjustments, authored=authored, extra_types=extra)


def _validate_gauntlet(
    spec: dict[str, Any], out: dict[str, Any], adj: list[str], authored: bool = False
) -> Optional[str]:
    raw_steps = spec.get("steps")
    if not isinstance(raw_steps, list) or not raw_steps:
        return "skill_gauntlet needs a non-empty 'steps' list"
    if len(raw_steps) > MAX_STEPS:
        adj.append(f"steps trimmed from {len(raw_steps)} to {MAX_STEPS}")
        raw_steps = raw_steps[:MAX_STEPS]

    known_skills = story_skills()
    fallback = default_skill()
    steps: list[dict[str, Any]] = []
    for index, raw in enumerate(raw_steps):
        raw = raw if isinstance(raw, dict) else {}
        skill = str(raw.get("skill", "")).strip().lower()
        if skill not in known_skills:
            adj.append(f"step {index}: skill {skill!r} is not canon, using {fallback}")
            skill = fallback
        difficulty = str(raw.get("difficulty", "")).strip().lower()
        if difficulty not in DIFFICULTIES:
            # No raw DC is accepted at all, so there is nothing to clamp -- an
            # unrecognised band simply falls back to the middle of the table.
            if difficulty:
                adj.append(
                    f"step {index}: difficulty {difficulty!r} unknown, "
                    f"using {DEFAULT_DIFFICULTY}"
                )
            difficulty = DEFAULT_DIFFICULTY
        steps.append(
            {
                "skill": skill,
                "difficulty": difficulty,
                "text": _text(raw.get("text"), limit=text_cap(authored), adjustments=adj,
                              what=f"step {index} text"),
                "on_fail_text": _text(raw.get("on_fail_text"), limit=200, adjustments=adj,
                                      what=f"step {index} on_fail_text"),
            }
        )

    out["steps"] = steps
    out["step"] = 0
    out["reward"] = _challenge_outcome(spec.get("reward"), adj, authored)
    out["fail"] = _challenge_outcome(spec.get("fail"), adj, authored)
    return None


def _validate_tree(
    spec: dict[str, Any], out: dict[str, Any], adj: list[str], authored: bool = False
) -> Optional[str]:
    raw_nodes = spec.get("nodes")
    start = _ident(spec.get("start"), "start")
    if not isinstance(raw_nodes, dict) or start not in raw_nodes:
        return "decision_tree needs a 'nodes' mapping and a 'start' that exists in it"
    if len(raw_nodes) > MAX_NODES:
        return f"decision_tree has {len(raw_nodes)} nodes, over the limit of {MAX_NODES}"

    nodes: dict[str, Any] = {}
    for node_id, raw in raw_nodes.items():
        raw = raw if isinstance(raw, dict) else {}
        key = _ident(node_id)
        if not key:
            continue
        terminal = bool(raw.get("terminal"))
        node: dict[str, Any] = {
            "text": _text(raw.get("text"), limit=text_cap(authored), adjustments=adj,
                          what=f"node {key!r} text"),
            "terminal": terminal,
        }
        if terminal:
            outcome = str(raw.get("outcome", "success")).strip().lower()
            node["outcome"] = outcome if outcome in ("success", "failure") else "success"
            node["reward"] = _challenge_outcome(raw.get("reward"), adj, authored)
            node["fail"] = _challenge_outcome(raw.get("fail"), adj, authored)
        else:
            node["options"] = _clamp_options(raw.get("options"), adj, node=key)
        nodes[key] = node

    # A non-terminal node whose options all point nowhere is a dead end the
    # player can walk into and never leave -- the same failure the location
    # graph validates for. Repair by marking it terminal rather than refusing.
    for key, node in nodes.items():
        if node.get("terminal"):
            continue
        reachable = [o for o in node.get("options", []) if o.get("goto") in nodes]
        if not reachable:
            adj.append(f"node {key!r} had no reachable options, made terminal")
            node["terminal"] = True
            node["outcome"] = "failure"
            node["reward"] = {"text": "", "effects": []}
            node["fail"] = {"text": "", "effects": []}
            node.pop("options", None)
        else:
            node["options"] = reachable

    out["nodes"] = nodes
    out["current"] = start
    return None


def _validate_puzzle(
    spec: dict[str, Any], out: dict[str, Any], adj: list[str], authored: bool = False
) -> Optional[str]:
    if "answer" not in spec or not str(spec.get("answer", "")).strip():
        return "puzzle needs a non-empty 'answer'"
    attempts = _int(spec.get("attempts"), 3)
    if attempts < 1 or attempts > MAX_ATTEMPTS:
        clamped = max(1, min(MAX_ATTEMPTS, attempts))
        adj.append(f"attempts {attempts} clamped to {clamped}")
        attempts = clamped
    out["answer"] = normalise_answer(spec["answer"])
    out["attempts_left"] = attempts
    out["prompt"] = _text(spec.get("prompt"), limit=text_cap(authored), adjustments=adj,
                          what="prompt")
    out["reward"] = _challenge_outcome(spec.get("reward"), adj, authored)
    out["fail"] = _challenge_outcome(spec.get("fail"), adj, authored)
    return None


def _validate_dice_table(
    spec: dict[str, Any], out: dict[str, Any], adj: list[str], authored: bool = False
) -> Optional[str]:
    raw_outcomes = spec.get("outcomes")
    if not isinstance(raw_outcomes, list) or not raw_outcomes:
        return "dice_table needs a non-empty 'outcomes' list"
    if len(raw_outcomes) > MAX_OUTCOMES:
        adj.append(f"outcomes trimmed from {len(raw_outcomes)} to {MAX_OUTCOMES}")
        raw_outcomes = raw_outcomes[:MAX_OUTCOMES]

    die = _int(spec.get("die"), DEFAULT_DIE)
    if die not in ALLOWED_DICE:
        adj.append(f"die d{die} is not a standard die, using d{DEFAULT_DIE}")
        die = DEFAULT_DIE

    outcomes: list[dict[str, Any]] = []
    for raw in raw_outcomes:
        raw = raw if isinstance(raw, dict) else {}
        low = max(1, _int(raw.get("min"), 1))
        high = min(die, _int(raw.get("max"), die))
        if high < low:
            low, high = high, low
        outcomes.append(
            {
                "min": low,
                "max": high,
                "text": _text(raw.get("text"), limit=text_cap(authored), adjustments=adj,
                              what="dice row text"),
                "effects": _challenge_outcome(raw, adj, authored)["effects"],
            }
        )

    out["die"] = die
    out["outcomes"] = outcomes
    out["prompt"] = _text(spec.get("prompt"), limit=text_cap(authored), adjustments=adj,
                          what="prompt")
    return None


def normalise_answer(value: Any) -> str:
    """Case- and punctuation-insensitive form used to compare puzzle answers."""
    return "".join(ch.lower() for ch in str(value) if ch.isalnum())


def validate(spec: Any, *, authored: bool = False) -> SpecResult:
    """
    Validate and bound a proposed challenge spec.

    Args:
        spec: Raw spec, typically straight from a model tool call or a YAML
            set-piece file.
        authored: True for a set-piece read from the story's own files
            (``set_pieces.start``). Widens the reward types by
            ``STRUCTURAL_EFFECT_TYPES`` and ``AUTHORED_CHALLENGE_EFFECT_TYPES``
            and changes no magnitude clamp. Defaults to the strict path.

    Returns:
        SpecResult. On success ``spec`` is the normalised, bounded form ready to
        store on ``GameState.challenge``; ``adjustments`` lists every clamp.
    """
    if not isinstance(spec, dict):
        return SpecResult(ok=False, error="challenge spec must be a mapping")

    kind = str(spec.get("kind", "")).strip().lower()
    if kind not in KINDS:
        return SpecResult(
            ok=False,
            error=f"unknown challenge kind {kind!r}; expected one of {', '.join(KINDS)}",
        )

    adjustments: list[str] = []
    challenge_id = _ident(spec.get("id"), kind)
    out: dict[str, Any] = {
        "id": challenge_id,
        "kind": kind,
        "title": _text(spec.get("title") or challenge_id, limit=120,
                       adjustments=adjustments, what="title"),
    }

    validators = {
        "skill_gauntlet": _validate_gauntlet,
        "decision_tree": _validate_tree,
        "puzzle": _validate_puzzle,
        "dice_table": _validate_dice_table,
    }
    error = validators[kind](spec, out, adjustments, authored)
    if error:
        logger.warning(
            "[challenges] Rejected spec (operation=validate, kind=%s, reason=%s)",
            kind,
            error,
        )
        return SpecResult(ok=False, error=error, adjustments=adjustments)

    if adjustments:
        logger.info(
            "[challenges] Spec bounded (operation=validate, id=%s, kind=%s, clamps=%d)",
            challenge_id,
            kind,
            len(adjustments),
        )
    return SpecResult(ok=True, spec=out, adjustments=adjustments)


__all__ = [
    "ALLOWED_DICE",
    "ALLOWED_EFFECT_TYPES",
    "AUTHORED_CHALLENGE_EFFECT_TYPES",
    "AUTHORED_CHOICE_EFFECT_TYPES",
    "DEFAULT_UNBOUNDED_CEILING",
    "DIFFICULTIES",
    "EFFECT_CEILINGS",
    "KINDS",
    "MAX_EFFECTS",
    "MAX_ITEM_QTY",
    "MAX_STEPS",
    "SCHEMA_CEILING_FRACTION",
    "SKILLS",
    "STRUCTURAL_EFFECT_TYPES",
    "SpecResult",
    "allowed_effect_types",
    "clamp_outcome",
    "default_skill",
    "effect_ceilings",
    "load_bounds",
    "normalise_answer",
    "story_skills",
    "validate",
]
