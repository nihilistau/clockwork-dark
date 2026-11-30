"""
The Wicked Garden's authored content: ten day chapters, 23 endings, 47 cards.

WHAT THIS SUITE IS FOR. A beat that names a value, item, location or flag which
does not exist does not raise. ``effects.apply_effect`` returns an ``_unknown``
receipt, ``evaluate_condition`` logs an unknown predicate and returns False, and
the scene plays -- silently wrong, at the exact moment a player reaches it, on
one branch in fifty. That is the failure mode this file exists to make
impossible, and it is why "a beat naming something that does not exist is worse
than a missing beat".

So every assertion here is a resolution assertion. The day files are driven
through the REAL deck loader against the REAL schema, and every id they mention
is checked against the file that owns it:

    value / clock  ->  games/wicked-garden/state.yaml
    item           ->  games/wicked-garden/data/items/garden.yaml
    location       ->  games/wicked-garden/data/world/locations.yaml
    flag           ->  the design state dictionary, or something that reads it

The flag rule is bidirectional on purpose. A flag a scene WRITES must be either
canon or read by something; a flag a scene READS must be either canon or written
by something. A one-directional check would pass a typo on whichever side it did
not look at, and both sides are equally easy to mistype.

Version: v0.1.0 [2026-08-08]
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterator

import pytest
import yaml

from engine.config import set_overlay
from engine.content import deck as deck_module  # noqa: F401  -- also the fixture's loader

# The reference scanners live in the shared validator now, because they ARE the
# generalised check: engine/games/validation.py runs them over every story's
# structural files, and this suite runs them with the Garden's own bespoke
# framing. One set of scanners, or the two would drift about what counts as a
# reference.
from engine.games.validation import (
    canon_flags as _shared_canon_flags,
)
from engine.games.validation import (
    engine_owned_flag as _engine_owned,
)
from engine.games.validation import (
    flags_read as _flags_read,
)
from engine.games.validation import (
    flags_written as _flags_written,
)
from engine.games.validation import (
    item_refs as _item_refs,
)
from engine.games.validation import (
    location_refs as _location_refs,
)
from engine.games.validation import (
    value_refs as _value_refs,
)
from engine.games.validation import (
    walk as _walk,
)

# The state layer registers `value`, `clock` and `track`; threads and endings
# register theirs. Imported for the side effect, so a condition in a scene file
# is evaluated against the full grammar rather than a partial one.
from engine.game import clocks as _clocks  # noqa: F401
from engine.game import effects
from engine.game import endings as endings_module
from engine.game import epilogue as epilogue_module
from engine.game import threads as _threads  # noqa: F401
from engine.game.state import GameState
from engine.state import active as active_state
from engine.state.schema import load_schema

_ROOT = Path(__file__).resolve().parents[1]

GARDEN = _ROOT / "games" / "wicked-garden"
SCENES = GARDEN / "data" / "scenes"
RULES = GARDEN / "data" / "rules"
EPILOGUES = GARDEN / "data" / "epilogues"
#: The story's declared vocabulary, vendored into the game tree. It was read
#: from `Design_files/` until that directory became local-only, at which point
#: every scan below passed on one machine and errored on a fresh checkout.
CANON = GARDEN / "data" / "canon"

#: The material the Garden was AUTHORED from, which a public checkout does not
#: carry -- see the note in .gitignore. Only the transcription-provenance test
#: below reads it, and that test skips when it is absent rather than pretending
#: to have run.
DESIGN = _ROOT / "Design_files" / "Wicked-Garden" / "docs" / "design"
HAVE_DESIGN = DESIGN.is_dir()

#: The ten day chapters, in order (day 5 is two files since v0.27.0 T5). Named rather than globbed: a suite that
#: globs cannot fail when a day goes missing, and "Day 6 is not authored" is
#: precisely the kind of thing this has to be able to say.
DAY_FILES = [
    "day_00_prologue",
    "day_01_guest",
    "day_02_laws",
    "day_03_heat",
    "day_04_ashen",
    "day_05_labyrinth",
    # v0.27.0 T5: day 5 split around the interior deck; the second half (the heart
    # trial's variants, the exit, the aftermath, the toll and the day's pool) is its own file.
    "day_05_heart",
    "day_06_roots",
    "day_07_reckoning",
    "day_08_mirrors",
    "day_09_finale",
]



# ---------------------------------------------------------------------------
# Fixtures and loading
# ---------------------------------------------------------------------------


@pytest.fixture
def garden() -> Iterator[GameState]:
    """
    The real story, with `paths.decks` pointed at the day chapters.

    Same shape as tests/test_structural_systems.py's fixture, and deliberately
    so: this drives the shipped loaders over the shipped files. `data/scenes`
    is now what game.yaml itself declares -- it briefly was not, and these
    tests went on passing over content the running game could not see.
    """
    set_overlay(
        {
            "paths": {
                "clocks": "games/wicked-garden/data/rules/clocks.yaml",
                "threads": "games/wicked-garden/data/rules/threads.yaml",
                "endings": "games/wicked-garden/data/rules/endings.yaml",
                "decks": "games/wicked-garden/data/scenes",
                "epilogues": "games/wicked-garden/data/epilogues",
            }
        }
    )
    active_state._schema = load_schema(GARDEN / "state.yaml", slug="wicked-garden")
    state = GameState(rng_seed=42)
    try:
        yield state
    finally:
        active_state.reset_schema()
        set_overlay(None)


def _read(path: Path) -> Any:
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def _scene_docs() -> dict[str, Any]:
    return {name: _read(SCENES / f"{name}.yaml") for name in DAY_FILES}


def _authored_docs() -> dict[str, Any]:
    """Everything this content owns: the ten days plus the ending modules."""
    docs = _scene_docs()
    docs["endings"] = _read(RULES / "endings.yaml")
    return docs


def _side_deck_paths() -> list[Path]:
    """
    Every deck in `paths.decks` that is not one of the ten days -- today, the
    labyrinth's chambers.

    Globbed rather than named because these are optional: a story may ship none.
    That is the opposite of DAY_FILES, where a missing file must be a failure.
    The two flag scans below read these for writes and reads, and a
    `Path.glob` over a directory that does not exist yields nothing without
    complaint -- so this is derived from the directory the loader actually uses
    rather than a second literal that can quietly go stale and take the scan
    with it.
    """
    days = {f"{name}.yaml" for name in DAY_FILES}
    return [path for path in sorted(SCENES.glob("*.yaml")) if path.name not in days]


# ---------------------------------------------------------------------------
# Declared vocabularies
# ---------------------------------------------------------------------------


def _declared_values() -> set[str]:
    """Every meter and clock `state.yaml` declares. Nothing else may be moved."""
    schema = _read(GARDEN / "state.yaml")
    return set(schema.get("meters") or {}) | set(schema.get("clocks") or {})


def _declared_items() -> set[str]:
    out: set[str] = set()
    for path in sorted((GARDEN / "data" / "items").glob("*.yaml")):
        for row in _read(path).get("items") or []:
            if isinstance(row, dict) and row.get("id"):
                out.add(str(row["id"]))
    return out


def _declared_locations() -> set[str]:
    return set(_read(GARDEN / "data" / "world" / "locations.yaml").get("locations") or {})


def _dictionary() -> dict[str, Any]:
    with (CANON / "state-dictionary.json").open(encoding="utf-8") as handle:
        return json.load(handle)


def _canon_flags() -> set[str]:
    """
    Flags the DESIGN declares, plus the ones the shipped rules declare.

    The expansion itself (booleans, enum spellings, clock ``set_flags``) is
    ``engine.games.validation.canon_flags`` -- the generalised check runs the
    same expansion for any story with a canon dictionary, and this suite must
    agree with it about what counts as declared.
    """
    return _shared_canon_flags(_dictionary(), _read(RULES / "clocks.yaml"))


# ---------------------------------------------------------------------------
# 1. The ten days exist and load through the real loader
# ---------------------------------------------------------------------------


def test_all_ten_day_chapters_exist() -> None:
    """Named, not globbed. A missing day has to be able to fail this."""
    missing = [name for name in DAY_FILES if not (SCENES / f"{name}.yaml").is_file()]
    assert missing == []


def test_every_day_loads_through_the_deck_loader(garden: GameState) -> None:
    """
    The shipped parser, not a private one.

    `deck_ids()` reading the scenes directory is also what proves the day files
    are in the one format the engine already has a loader for, rather than a
    second grammar that happens to look similar.
    """
    # The days plus the labyrinth's chamber deck, which moved in beside them:
    # `paths.decks` is one flat directory, and to this engine a day chapter and
    # a chamber deck are the same kind of thing. Asserted exactly rather than as
    # a superset so a stray file in here is a failure and not a shrug. v0.27.0
    # T6: the ground decks (GROUND_DECKS, below) and the backstop joined them;
    # T7: the other five grounds and the four court visits (VISIT_DECKS).
    assert deck_module.deck_ids() == sorted(
        [*DAY_FILES, "thorn_labyrinth", *GROUND_DECKS, "the_garden_keeps_you", *VISIT_DECKS])
    for name in DAY_FILES:
        loaded = deck_module.load_deck(name)
        assert loaded is not None, name
        assert loaded.id == name
        assert loaded.required, f"{name} has no spine"


def test_no_beat_survives_the_bounder_changed(garden: GameState) -> None:
    """
    Nothing authored is clamped, retargeted or dropped on load.

    `bound_beats` records every adjustment it makes. An authored beat that
    produces one is an authored beat whose numbers are not the numbers that will
    run -- a `track` effect silently removed, a band over the story's per-scene
    ceiling, a difficulty band that is not canon. All of those are content bugs
    and all of them are invisible at runtime.
    """
    offenders: list[str] = []
    for name in DAY_FILES:
        loaded = deck_module.load_deck(name)
        assert loaded is not None
        for card in loaded.cards:
            for beat in card.beats:
                if beat.get("adjustments"):
                    offenders.append(f"{name}/{card.id}/{beat['id']}: {beat['adjustments']}")
    assert offenders == []


def test_effects_survive_the_bounder_intact(garden: GameState) -> None:
    """
    Every authored effect is still there after loading.

    A dropped effect leaves no adjustment when the whole outcome block was
    within bounds but one row named a disallowed type, so this counts them
    rather than trusting the adjustment list alone.
    """
    losses: list[str] = []
    for name in DAY_FILES:
        raw = _read(SCENES / f"{name}.yaml")
        loaded = deck_module.load_deck(name)
        assert loaded is not None
        parsed = {card.id: card for card in loaded.cards}
        for raw_card in raw["cards"]:
            card = parsed[str(raw_card["id"])]
            raw_beats = raw_card.get("beats") or []
            assert len(card.beats) == len(raw_beats), f"{name}/{card.id}"
            for index, raw_beat in enumerate(raw_beats):
                for branch in ("on_pass", "on_fail"):
                    authored = (raw_beat.get("gate") or {}).get(branch) or {}
                    kept = (card.beats[index].get("gate") or {}).get(branch) or {}
                    if len(authored.get("effects") or []) != len(kept.get("effects") or []):
                        losses.append(f"{name}/{card.id}/{raw_beat['id']}/{branch}")
    assert losses == []


def test_every_card_declares_its_resolution_contract() -> None:
    """
    Exactly one of `menu` or `sequence`, on every card.

    The engine cannot tell a decision from a sequence of steps, and
    `resolve_card` runs every beat in order. On a menu card that would apply all
    four branches of a choice. The tag is the contract with whatever calls it
    and a card without one is a card that will eventually be resolved wrongly.
    """
    bad: list[str] = []
    for name, doc in _scene_docs().items():
        for card in doc["cards"]:
            tags = set(card.get("tags") or [])
            if len({"menu", "sequence"} & tags) != 1:
                bad.append(f"{name}/{card['id']}: {sorted(tags)}")
    assert bad == []


def test_no_beat_declares_both_a_gate_and_a_band() -> None:
    """
    One beat is one question.

    `deck.py` keeps the gate and drops the band with a warning, so this would
    never crash -- it would quietly discard an authored award.
    """
    bad: list[str] = []
    for name, doc in _authored_docs().items():
        for node in _walk(doc):
            if "gate" in node and "band" in node:
                bad.append(f"{name}/{node.get('id')}")
    assert bad == []


def test_every_day_charges_its_toll() -> None:
    """
    Ten mortal days, once per day, on every chapter.

    The toll is the thesis (00-WORLD-CONCEPT.md:48) and a day that forgets to
    charge it is a day the player got for free. Day 5 charges a second shard
    inside the Clearing of the Lost, which is why this asserts "at least one".
    """
    for name, doc in _scene_docs().items():
        if name == "day_05_labyrinth":
            continue        # v0.27.0 T5: day 5's frame; its toll is `day_05_heart`'s `day5_toll`
        tolls = [
            node
            for node in _walk(doc)
            if node.get("type") == "value"
            and node.get("name") == "time_debt_mortal_days"
            and float(node.get("delta", 0)) >= 10
        ]
        assert tolls, f"{name} never charges a full day toll"


# ---------------------------------------------------------------------------
# 2. Every id resolves
# ---------------------------------------------------------------------------


def test_every_value_named_by_a_scene_is_declared() -> None:
    """A meter the schema does not declare is a write the store refuses."""
    declared = _declared_values()
    unresolved: dict[str, set[str]] = {}
    for name, doc in _authored_docs().items():
        missing = _value_refs(doc) - declared
        if missing:
            unresolved[name] = missing
    assert unresolved == {}


def test_every_item_named_by_a_scene_exists() -> None:
    """
    Both directions: an `item` effect that grants it and a `has_item` that
    gates on it. A gate on an item id that does not exist is a gate that can
    never open, and it fails silently.
    """
    declared = _declared_items()
    unresolved: dict[str, set[str]] = {}
    for name, doc in _authored_docs().items():
        missing = _item_refs(doc) - declared
        if missing:
            unresolved[name] = missing
    assert unresolved == {}


def test_every_location_named_by_a_scene_exists() -> None:
    declared = _declared_locations()
    unresolved: dict[str, set[str]] = {}
    for name, doc in _authored_docs().items():
        missing = _location_refs(doc) - declared
        if missing:
            unresolved[name] = missing
    assert unresolved == {}


def test_every_flag_a_scene_reads_is_written_or_canon() -> None:
    """
    A gate on a flag nobody sets can never open.

    This is the read side. The write side is the next test and both are needed:
    a typo only ever appears on one of them.
    """
    canon = _canon_flags()
    docs = _authored_docs()
    written: set[str] = set()
    for doc in docs.values():
        written |= _flags_written(doc)
    for doc in (_read(RULES / "clocks.yaml"), _read(RULES / "threads.yaml")):
        written |= _flags_written(doc)
    for path in _side_deck_paths():
        written |= _flags_written(_read(path))

    unresolved: dict[str, set[str]] = {}
    for name, doc in docs.items():
        missing = {
            flag
            for flag in _flags_read(doc)
            if flag not in canon and flag not in written and not _engine_owned(flag)
        }
        if missing:
            unresolved[name] = missing
    assert unresolved == {}


def test_every_flag_a_scene_writes_is_canon_or_read() -> None:
    """
    A write-only flag outside the design's vocabulary is a typo or dead weight.

    Canon covers the design's own list and the enum spellings. Anything else has
    to be READ by something -- an ending gate, a clock, a thread cutter, a
    later day -- or it is a fact nobody will ever ask about.
    """
    canon = _canon_flags()
    docs = _authored_docs()
    read: set[str] = set()
    for doc in docs.values():
        read |= _flags_read(doc)
    for path in [RULES / "clocks.yaml", RULES / "threads.yaml", *_side_deck_paths()]:
        read |= _flags_read(_read(path))

    orphans: dict[str, set[str]] = {}
    for name, doc in docs.items():
        missing = {
            flag
            for flag in _flags_written(doc)
            if flag not in canon and flag not in read and not _engine_owned(flag)
        }
        if missing:
            orphans[name] = missing
    assert orphans == {}


def test_every_condition_in_every_scene_evaluates(garden: GameState) -> None:
    """
    No unknown predicates.

    `evaluate_condition` treats an unknown predicate as unmet and logs it, so a
    misspelled `has_iteem:` produces a gate that is shut forever and no error.
    Running every authored condition against a blank state proves only that the
    grammar recognises them -- which is the whole failure mode.
    """
    from engine.game import quests

    known = set(quests.predicate_names())
    groups = {"all", "any", "none"}
    annotations = {"id"}
    unknown: set[str] = set()

    def scan(node: Any) -> None:
        """
        Walk CLAUSES, not arguments.

        `{value: {name: favor, min: 70}}` is one clause whose predicate is
        `value`; `name` and `min` belong to that predicate's own vocabulary and
        are not predicate names. Recursing into them would report every
        argument key as unknown, which is how a check like this ends up being
        deleted for being noisy.
        """
        if isinstance(node, list):
            for entry in node:
                scan(entry)
            return
        if not isinstance(node, dict):
            return
        for key, value in node.items():
            if key in groups:
                scan(value)
            elif key not in annotations and key not in known:
                unknown.add(key)

    for doc in _authored_docs().values():
        for node in _walk(doc):
            if isinstance(node.get("when"), (dict, list)):
                scan(node["when"])
    assert unknown == set()


# ---------------------------------------------------------------------------
# 2b. Every pressure clock keeps its promise
# ---------------------------------------------------------------------------


def _pressure_clock_ids(schema_doc: Any, docs: list[Any]) -> set[str]:
    """
    Every id a story treats as a pressure clock, derived from its own files.

    Two sources, and the union is the point:

      1. the `clocks:` block of its state.yaml -- declaring a value there IS
         the claim that it forces a scene at its ceiling;
      2. every `{clock: {name: ...}}` predicate anywhere in its content -- a
         gate written in the clock grammar is content asserting the same claim.

    A helper over parsed documents rather than over this story's paths, so the
    check can be lifted verbatim when every story grows one.
    """
    out = set(schema_doc.get("clocks") or {})
    for doc in docs:
        for node in _walk(doc):
            clock = node.get("clock")
            if isinstance(clock, dict):
                name = clock.get("name") or clock.get("clock")
                if name:
                    out.add(str(name))
    return out


def _every_garden_doc() -> list[Any]:
    """The ten days, the rules, the roster, the tables, the side decks."""
    return [
        *_authored_docs().values(),
        _read(RULES / "clocks.yaml"),
        _read(RULES / "threads.yaml"),
        _read(GARDEN / "agents.yaml"),
        *(_read(path) for path in _side_deck_paths()),
        *(_read(path) for path in sorted((GARDEN / "data" / "tables").glob("*.yaml"))),
    ]


def test_every_pressure_clock_has_a_beat_table() -> None:
    """
    state.yaml's clocks block promises "At 5 the story stops asking and takes a
    scene -- see clocks.yaml". A clock declared or gated but absent from
    clocks.yaml keeps that promise nowhere: the store accepts every write, every
    `{clock: ...}` gate answers, and the ceiling is mute -- which is exactly how
    `sophia_break` shipped, wound in seven decks and never firing a scene.
    """
    used = _pressure_clock_ids(_read(GARDEN / "state.yaml"), _every_garden_doc())
    table = set(_read(RULES / "clocks.yaml").get("clocks") or {})
    assert used <= table, f"clocks with no beat table: {sorted(used - table)}"


def test_the_beat_table_only_names_declared_clocks() -> None:
    """
    The reverse direction. `clocks.value_of` reads an undeclared name as 0.0
    forever, so a beat table over one is a setpiece that can never fire, with
    no error anywhere -- the same silence, from the other side.
    """
    declared = set(_read(GARDEN / "state.yaml").get("clocks") or {})
    table = set(_read(RULES / "clocks.yaml").get("clocks") or {})
    assert table <= declared, f"beat tables over undeclared clocks: {sorted(table - declared)}"


def test_her_patience_filling_forces_the_unmasking(garden: GameState) -> None:
    """
    The `sophia_break` promise, kept through the real resolver: at its ceiling
    the clock owes `sophia_unmasked`, sets the durable flag, and the Day 8 card
    that answers the scene actually opens on it.
    """
    from engine.game import clocks

    effects.apply_effect(garden, {"type": "value", "name": "sophia_break", "set": 5})
    clocks.resolve(garden)

    assert "D8_06b_sophia_unmasked" in clocks.forced_scenes(garden)
    assert garden.flags.get("sophia_mask_slipped") is True

    card = next(
        c
        for c in deck_module.load_deck("day_08_mirrors").cards
        if c.id == "D8_06b_sophia_unmasked"
    )
    result = deck_module.resolve_beat(garden, card.beats[0], by="test")
    assert result.passed is True

    # Soothing her afterwards eases the clock but cannot un-force the scene:
    # the card gates on the flag, not the number, and that is deliberate.
    clocks.advance(garden, "sophia_break", -1, why="soothed")
    assert "D8_06b_sophia_unmasked" in clocks.forced_scenes(garden)


# ---------------------------------------------------------------------------
# 2c. A dealt hand is dealt BEFORE the spine resolves
# ---------------------------------------------------------------------------


def _spine_writes(doc: Any) -> tuple[set[str], set[str]]:
    """Flags set and items granted by a deck's REQUIRED cards."""
    flags: set[str] = set()
    items: set[str] = set()
    for card in doc.get("cards") or []:
        if not card.get("required"):
            continue
        for node in _walk(card):
            if node.get("type") == "flag" and node.get("flag"):
                flags.add(str(node["flag"]))
            if node.get("type") == "item" and node.get("item_id"):
                items.add(str(node["item_id"]))
    return flags, items


def _pool_gate_refs(card: Any) -> tuple[set[str], set[str]]:
    """
    Every flag and item a pool card's own `when:` reads, in either direction.

    Both directions are bugs and they are different bugs, which is why this no
    longer skips `none:` subtrees the way it did while two cards were still
    carrying the negative form:

      positive (`{flag: x}`)          the card can NEVER be dealt -- at deal
                                      time the fact does not exist yet
      negative (`{none: [{flag: x}]}`) the card is ALWAYS dealt -- the gate is
                                      open at deal time whatever happens later,
                                      so its intent is never enforced

    Neither is visible to any other check in this suite: the flag is written,
    the flag is read, and every id resolves.
    """
    when = card.get("when")
    if not isinstance(when, (dict, list)):
        return set(), set()
    return _flags_read({"when": when}), _item_refs({"when": when})


def test_no_pool_card_is_gated_on_its_own_decks_spine() -> None:
    """
    THE DEAL-TIME PARADOX. `deck.draw` evaluates every pool card's `when:` once,
    at the top of the chapter, and only then are the required cards resolved. A
    pool card whose `when:` reads a flag or item its OWN deck's spine writes is
    therefore reading a state that does not exist yet -- and by the time it
    does, the hand is already fixed.

    Six cards shipped that way, in both directions.

    FOUR POSITIVE, which made them undealable, and the walker found all four as
    orphans: `PX_cold_moth_at_the_window` (day 0, on `resisted_call`),
    `DX_labyrinth_edge_chase` (day 3), `DX_ashen_follow_up_moth` (day 4, on the
    passport) and `DX_use_the_mortalslip` (day 6, on the thread her night card
    gives). Each moved one day later, where the gate reads a fact that is
    already true.

    TWO NEGATIVE, which made them unconditional, and no orphan report could
    show it because they were dealt constantly: `DX_wine_from_a_minor_lord`
    (day 1, `none: gift_accepted`) offered the court's test of a refusal to
    players wearing the collar, and `DX_lior_puddle` (day 2, `none: met_lior`)
    offered "someone you have not met yet" to players who spent the day with
    Lior. Moving those a day would have been wrong -- they belong to their own
    day's fiction -- so the condition moved DOWN onto their beats, where it is
    read at resolve time.

    Deliberately NOT a check that the flag is written somewhere -- it is, which
    is exactly why the two-direction flag check passed over all six.
    """
    offenders: list[str] = []
    for name, doc in _scene_docs().items():
        spine_flags, spine_items = _spine_writes(doc)
        for card in doc.get("cards") or []:
            if card.get("required"):
                continue
            gate_flags, gate_items = _pool_gate_refs(card)
            clash = (gate_flags & spine_flags) | (gate_items & spine_items)
            if clash:
                offenders.append(f"{name}/{card['id']}: {sorted(clash)}")
    assert offenders == [], (
        "pool cards gated on their own deck's spine can never be dealt: "
        f"{offenders}"
    )


def test_the_two_conditional_pool_cards_stay_silent_once_the_spine_has_run(
    garden: GameState,
) -> None:
    """
    The behavioural half of the fix above, and the half the walker cannot see.

    Moving a condition from a card's `when:` onto its beats does NOT stop the
    card being dealt -- it is dealt exactly as often as before (the walker
    still reports 54 and 35 deals across 200 runs). What changes is that its
    beats now answer the question. A collared guest is dealt the wine card and
    nothing happens; a player who spent the day with Lior is dealt the puddle
    and nothing happens. That is the same "deals and stays silent" shape
    `D8_06b_sophia_unmasked` established.

    Asserted through the real resolver, because "the gate is written" and "the
    gate holds shut" are different claims and only the second is what a player
    experiences.
    """
    for deck_name, card_id, flag in (
        ("day_01_guest", "DX_wine_from_a_minor_lord", "gift_accepted"),
        ("day_02_laws", "DX_lior_puddle", "met_lior"),
    ):
        card = next(
            c for c in deck_module.load_deck(deck_name).cards if c.id == card_id
        )
        state = GameState(rng_seed=5)

        # Before the spine sets it, every beat is live -- the scene is real for
        # the player it was written for.
        assert any(
            deck_module.resolve_beat(state, beat, by="test").passed for beat in card.beats
        ), f"{card_id} is dead even for the player it is written for"

        # After, every beat is shut and writes nothing.
        effects.apply_effect(state, {"type": "flag", "flag": flag, "value": True})
        for beat in card.beats:
            result = deck_module.resolve_beat(state, beat, by="test")
            assert result.passed is False, f"{card_id}/{beat['id']} fired after {flag}"
            assert result.effects == [], f"{card_id}/{beat['id']} wrote after {flag}"


# ---------------------------------------------------------------------------
# 2d. A forced setpiece has a card that answers it
# ---------------------------------------------------------------------------

#: forced scene -> (the card that answers it, the flag that card gates on).
#:
#: The clock declares `forces_scene:` and `clocks.forced_scenes()` reports it
#: as owed. What discharges the debt is a REQUIRED card that is silent unless
#: the scene is actually owed -- the D8_06b pattern. Two of these four had no
#: answering card at all: `ashen_collects` (raised in ~8% of runs) and
#: `empty_rooms` (raised in 100% of them, because the ten-day toll is exactly
#: the hundred mortal days that fill the clock).
#: KEYED ON THE CARD ID, because that is now what `forces_scene` says.
#:
#: These four used to be label-shaped fragments -- `briar_threshold` rather
#: than `D8_06_briar_threshold` -- and this table was the only place the two
#: were connected. `engine/content/director.py` resolves `forces_scene` against
#: real deck and card ids, so the labels named nothing it could deal and the
#: coupling lived entirely in the flag convention below plus this dict.
#: `engine/games/validation.py::_check_forced_scenes` checks it now, on every
#: story, so the connection is machine-verified rather than conventional.
ANSWERED_SCENES = {
    "D8_06_briar_threshold": ("day_08_mirrors", ""),
    "D8_06b_sophia_unmasked": ("day_08_mirrors", "sophia_mask_slipped"),
    "D8_06c_ashen_collects": ("day_08_mirrors", "ashen_collection_due"),
    "F5b_the_empty_rooms": ("day_09_finale", "mortal_life_unrecoverable"),
}


def test_every_forced_scene_has_an_answering_card() -> None:
    """
    A clock that forces a scene nothing plays is a promise kept nowhere.

    `clocks.yaml` names four setpieces. Each needs a card that is dealt on
    every run (so the deal cannot miss it) and stays silent unless the scene is
    owed (so a run that never filled the clock is not handed a scene about a
    thing that did not happen). That is `required: true` plus a gate on the
    durable flag the clock beat sets -- the flag rather than the clock number,
    because three of the four clocks can be eased back down afterwards and
    being soothed cannot un-happen a scene.
    """
    declared = {
        str(beat.get("forces_scene"))
        for clock in (_read(RULES / "clocks.yaml").get("clocks") or {}).values()
        for beat in (clock or {}).get("beats") or []
        if beat.get("forces_scene")
    }
    assert declared == set(ANSWERED_SCENES), (
        f"forced scenes without a row in this table: {sorted(declared - set(ANSWERED_SCENES))}"
    )

    docs = _scene_docs()
    for card_id, (deck_name, flag) in ANSWERED_SCENES.items():
        cards = {str(c["id"]): c for c in docs[deck_name]["cards"]}
        assert card_id in cards, f"no card {card_id} in {deck_name}"
        card = cards[card_id]
        assert card.get("required"), f"{card_id} is not on the spine"
        if flag:
            assert flag in _flags_read(card), (
                f"{card_id} does not gate on {flag}, so it would play "
                "on runs that never owed the scene"
            )


def test_the_two_new_setpieces_stay_silent_when_nothing_is_owed(
    garden: GameState,
) -> None:
    """
    The other half of `required` + flag-gated: on a run that never filled the
    clock, every beat of the answering card fails its gate and applies nothing.

    Asserted through the real resolver rather than by reading the YAML, because
    "the gate is written" and "the gate holds shut" are different claims and
    only the second one is what the player experiences.
    """
    for deck_name, card_id in (
        ("day_08_mirrors", "D8_06c_ashen_collects"),
        ("day_09_finale", "F5b_the_empty_rooms"),
    ):
        card = next(
            c for c in deck_module.load_deck(deck_name).cards if c.id == card_id
        )
        for beat in card.beats:
            result = deck_module.resolve_beat(garden, beat, by="test")
            assert result.passed is False, f"{card_id}/{beat['id']} fired unowed"
            assert result.effects == [], f"{card_id}/{beat['id']} wrote something"


def test_winter_collecting_opens_its_own_card(garden: GameState) -> None:
    """
    `ashen_pressure` at its ceiling over a live Vale debt owes `ashen_collects`,
    and the card that answers it opens -- through the real clock resolver and
    the real thread lifecycle, because the clock beat's `when:` reads the thread.

    The flag matters more here than on any other clock: `ashen_pressure` is the
    one clock that RESETS on firing and starts filling again, so a card gated on
    the number would close the moment winter was paid down.
    """
    from engine.game import clocks, threads

    proposal = threads.offer(garden, "ashen_service_owed")
    assert proposal is not None, "the Vale's own template did not load"
    threads.seal(garden, proposal)

    effects.apply_effect(garden, {"type": "value", "name": "ashen_pressure", "set": 5})
    clocks.resolve(garden)

    assert "D8_06c_ashen_collects" in clocks.forced_scenes(garden)
    assert garden.flags.get("ashen_collection_due") is True

    card = next(
        c
        for c in deck_module.load_deck("day_08_mirrors").cards
        if c.id == "D8_06c_ashen_collects"
    )
    assert deck_module.resolve_beat(garden, card.beats[0], by="test").passed is True

    # The clock reset to 0 on firing. The card must still open, because the
    # collection happened and being paid down afterwards cannot un-call it.
    assert clocks.value_of(garden, "ashen_pressure") == 0
    assert deck_module.resolve_beat(garden, card.beats[0], by="test").passed is True


def test_the_mortal_debt_always_comes_due_and_is_answered(garden: GameState) -> None:
    """
    `mortal_collapse` fills in every complete run and that is the design, not a
    bug: ten days at ten mortal days each is exactly the hundred that trips the
    advance rule. The walker measures the fire rate at 1.0.

    What the design owes in exchange is an ANSWER, and this asserts the whole
    chain -- the debt trips the clock, the clock forces the scene and sets the
    durable flag, and the finale's own card opens on it.
    """
    from engine.game import clocks

    effects.apply_effect(
        garden, {"type": "value", "name": "time_debt_mortal_days", "set": 100}
    )
    clocks.resolve(garden)

    assert clocks.value_of(garden, "mortal_collapse") == 5
    assert "F5b_the_empty_rooms" in clocks.forced_scenes(garden)
    assert garden.flags.get("mortal_life_unrecoverable") is True

    card = next(
        c
        for c in deck_module.load_deck("day_09_finale").cards
        if c.id == "F5b_the_empty_rooms"
    )
    assert deck_module.resolve_beat(garden, card.beats[0], by="test").passed is True


# ---------------------------------------------------------------------------
# 3. Ending modules
# ---------------------------------------------------------------------------


def test_the_table_declares_all_twenty_three_endings(garden: GameState) -> None:
    """08-ENDINGS-AND-PROGRESSION.md declares 23 variants across six classes."""
    declared = endings_module.declared()
    assert len(declared) == 23
    expected = {
        "E1a", "E1b", "E1c", "E1d",
        "E2a", "E2b", "E2c",
        "E3a", "E3b", "E3c",
        "E4a", "E4b", "E4c", "E4d", "E4e",
        "E5a", "E5b", "E5c",
        "E6a", "E6b", "E6c", "E6d", "E6e",
    }
    assert set(declared) == expected


def test_every_ending_has_speak_act_and_seal(garden: GameState) -> None:
    """
    DAY-09-FINALE.md:102 -- each module is three beats, in that order.

    Read from the raw table, because `declared()` builds its flattened view from
    a fixed key list and drops `beats:`. That is the NOT WIRED note at the top
    of endings.yaml, asserted rather than trusted.
    """
    rules = endings_module.load_rules()
    missing: list[str] = []
    for body in (rules.get("classes") or {}).values():
        for variant_id, variant in (body.get("variants") or {}).items():
            beats = variant.get("beats") or []
            if len(beats) != 3:
                missing.append(f"{variant_id}: {len(beats)} beats")
                continue
            suffixes = [str(b.get("id", "")).rsplit("_", 1)[-1] for b in beats]
            if suffixes != ["speak", "act", "seal"]:
                missing.append(f"{variant_id}: {suffixes}")
    assert missing == []


def test_every_ending_beat_resolves_through_the_deck_engine(garden: GameState) -> None:
    """
    The ending modules are ordinary beats in the shared grammar.

    Resolving all 69 of them against one state is not a playthrough -- it is a
    proof that none of them raises, and that every effect they carry is a kind
    the dispatcher implements against a value this story declares.
    """
    rules = endings_module.load_rules()
    for body in (rules.get("classes") or {}).values():
        for variant_id, variant in (body.get("variants") or {}).items():
            for beat in variant.get("beats") or []:
                result = deck_module.resolve_beat(garden, beat, by="test")
                assert result.beat_id, variant_id
                for receipt in result.effects:
                    assert not str(receipt.get("type", "")).startswith("unknown"), (
                        f"{variant_id}/{beat.get('id')}: {receipt}"
                    )


def test_the_existing_gates_still_answer_the_way_they_did(garden: GameState) -> None:
    """
    Adding beats and three E6 variants changed no gate.

    The blank-state answer is the one tests/test_structural_systems.py asserts,
    and it is the property most easily broken by adding an ending with a gate
    that accidentally passes on an empty save.
    """
    report = endings_module.eligible(garden)
    assert report.eligible == ["E4e"]
    assert report.forced is True
    assert len(report.scores) == 23


def _cards_writing(flag: str) -> set[tuple[str, str]]:
    """(deck, card id) for every card whose beats set ``flag``."""
    out: set[tuple[str, str]] = set()
    for name, doc in _scene_docs().items():
        for card in doc["cards"]:
            for node in _walk(card):
                if node.get("type") == "flag" and str(node.get("flag")) == flag:
                    out.add((name, str(card["id"])))
    return out


def test_two_gates_of_one_ending_are_never_beats_of_one_menu_card() -> None:
    """
    A `menu` card resolves EXACTLY ONE beat. So two flags an ending requires
    together must not be the sole property of the same menu card -- if they
    are, the ending is not rare, it is dead, and nothing else in this suite can
    see it: both flags are written, both are read, and every id resolves.

    E3b (Display thrall) shipped that way. `thrall_consent` had one author,
    `the_almost_thrall_conversation`, and `public_seal` had one author,
    `plan_public_leverage` -- both beats of `D8_05_war_table`. The player could
    have either and never both, and the walker reported E3b as simply
    unreachable with no way to tell dead from unlucky.

    `thrall_consent` now has a second author on the night card
    (`the_asking_night`), so the war table can be spent on leverage.
    """
    consent = _cards_writing("thrall_consent")
    seal = _cards_writing("public_seal")
    assert consent, "nothing writes thrall_consent"
    assert seal, "nothing writes public_seal"
    assert consent - seal, (
        "every author of thrall_consent is also an author of public_seal; "
        "E3b requires both and one menu card resolves one beat"
    )


def test_the_thrall_endings_are_reachable_by_a_surrender_line(
    garden: GameState,
) -> None:
    """
    E3 was PROVABLY UNREACHABLE, and the walker is what proved it: across 200
    seeded runs the minimum autonomy ever seen was 47 against a gate of <= 40,
    with an end mean of 94. The content simply had no autonomy-draining beats
    worth the name -- surrender was narrated and never charged for.

    The register is consent-forward, so the fix is texture
    rather than a lowered gate: chosen surrender beats across days 1-8, each
    one a decision the player makes out loud, each one paying real autonomy for
    real favour and heat. Menace and surrender, never non-choice -- which is
    also why a uniform-random walker still cannot reach E3 and should not be
    able to: `thrall_consent` is an explicit yes, and an ending reachable by
    accident would be the one thing this content must not ship.

    So this drives the line of play the register is FOR, and asserts the class
    opens. It is the reachability claim the walker cannot make.
    """
    state = GameState(rng_seed=11)

    def put(name: str, value: float) -> None:
        # Through the one validated writer: `StateStore.set` refuses a writer
        # that does not own the value, and `favor`/`desire` are agent-owned.
        effects.apply_effect(state, {"type": "value", "name": name, "set": value})

    # Where a surrender-leaning Act II lands: she is fond, the heat is real,
    # and there is not much of the player left holding the line.
    put("favor", 80)
    put("desire", 70)
    put("autonomy", 35)
    effects.apply_effect(state, {"type": "flag", "flag": "thrall_consent"})

    eligible = endings_module.eligible(state).eligible
    assert "E3a" in eligible, f"E3a still closed at the surrender line: {eligible}"

    # E3c is the deep end of the same road and needs the drop to continue.
    put("autonomy", 20)
    assert "E3c" in endings_module.eligible(state).eligible

    # E3b is the public one: the same yes, sealed in front of the court.
    effects.apply_effect(state, {"type": "flag", "flag": "public_seal"})
    assert "E3b" in endings_module.eligible(state).eligible


def test_the_surrender_beats_actually_charge_autonomy() -> None:
    """
    The gate is <= 40 from a default of 70, so the register has to be able to
    move thirty points across a run. Counted from the authored files rather
    than asserted in prose: a future edit that softens these beats back into
    free devotion would put E3 out of reach again exactly as before, and the
    walker only notices two hundred runs later.
    """
    drains: list[float] = []
    for doc in _scene_docs().values():
        for node in _walk(doc):
            if (
                node.get("type") == "value"
                and node.get("name") == "autonomy"
                and float(node.get("delta", 0)) <= -8
            ):
                drains.append(float(node["delta"]))
    assert len(drains) >= 12, f"only {len(drains)} real autonomy costs in the whole story"
    assert sum(drains) <= -120, f"the surrender register totals only {sum(drains)}"


def test_the_new_e6_variants_are_reachable(garden: GameState) -> None:
    """
    An ending nothing can reach is worse than one that is not declared.

    E6b, E6d and E6e were added with this content; each is gated on a flag one
    of the day chapters actually writes.
    """
    from engine.game import effects

    for flags, ending_id in (
        ({"met_lior": True, "false_self_kissed": True}, "E6b"),
        ({"market_true_debt": True}, "E6d"),
        ({"mara_pact": True}, "E6e"),
    ):
        state = GameState(rng_seed=7)
        for flag, value in flags.items():
            effects.apply_effect(state, {"type": "flag", "flag": flag, "value": value})
        assert ending_id in endings_module.eligible(state).eligible


# ---------------------------------------------------------------------------
# 4. Epilogues
# ---------------------------------------------------------------------------


@pytest.mark.skipif(not HAVE_DESIGN, reason="Design_files/ is local-only; see .gitignore")
def test_the_epilogue_index_matches_the_design_json() -> None:
    """
    The transcription lost nothing.

    Same ids in the same order, same titles, same gallery keys. The gallery key
    is checked specifically because it is not the ending id and the finale
    unlocks art by it -- DAY-09-FINALE.md:351.

    THE ONLY SKIPPABLE TEST IN THIS FILE, and it is skippable because it checks
    PROVENANCE rather than correctness: it compares the shipped YAML to the
    authored JSON it was transcribed from, and that JSON is deliberately not in
    the repository. On a checkout without it there is nothing to compare to, and
    a check with no second opinion is not a check.

    What it guards is covered without the source by tests that read only shipped
    files -- `test_every_declared_ending_has_an_epilogue` holds the index, the
    prose and `endings.declared()` to the same twenty-three ids, and
    `test_epilogue_echo_speakers_are_people_this_story_has` holds the speakers to
    the canon roster. What is lost here is only the ability to say the
    transcription is faithful to a document nobody else has.
    """
    index = _read(EPILOGUES / "epilogue_index.yaml")
    with (DESIGN / "epilogues" / "epilogue-index.json").open(encoding="utf-8") as handle:
        source = json.load(handle)

    mine = {row["id"]: row for row in index["endings"]}
    theirs = {row["id"]: row for row in source["endings"]}
    assert [r["id"] for r in index["endings"]] == [r["id"] for r in source["endings"]]
    for ending_id, row in theirs.items():
        assert mine[ending_id]["title"] == row["title"], ending_id
        assert mine[ending_id]["gallery_key"] == row["gallery_key"], ending_id
        assert mine[ending_id]["class"] == row["class"], ending_id


def test_forty_six_epilogue_cards_landed() -> None:
    """Twenty-three endings, a mortal card and a Garden card each."""
    cards = _read(EPILOGUES / "epilogue_cards.yaml")["cards"]
    assert len(cards) == 23
    mortal = [k for k, v in cards.items() if (v.get("card_m") or "").strip()]
    garden = [k for k, v in cards.items() if (v.get("card_g") or "").strip()]
    assert len(mortal) == 23
    assert len(garden) == 23
    assert len(mortal) + len(garden) == 46


def test_every_declared_ending_has_an_epilogue(garden: GameState) -> None:
    """
    The set the engine can resolve to and the set the renderer can render are
    the same set. An ending with no card is a finale that ends on a blank page.
    """
    cards = _read(EPILOGUES / "epilogue_cards.yaml")["cards"]
    index = {row["id"] for row in _read(EPILOGUES / "epilogue_index.yaml")["endings"]}
    declared = set(endings_module.declared())
    assert declared == set(cards)
    assert declared == index


def test_epilogue_echo_speakers_are_people_this_story_has() -> None:
    """
    An echo attributed to somebody who does not exist is a voice the agents
    cannot cast. The nine names are the state dictionary's relationship roster.
    """
    roster = set((_dictionary().get("relationships") or {}).get("npcs") or [])
    cards = _read(EPILOGUES / "epilogue_cards.yaml")["cards"]
    index = {row["id"]: row for row in _read(EPILOGUES / "epilogue_index.yaml")["endings"]}

    for ending_id, card in cards.items():
        speakers = [str(e["speaker"]) for e in (card.get("echoes") or [])]
        for speaker in speakers:
            assert speaker in roster, f"{ending_id}: {speaker}"
        # The index and the prose agree about who speaks, including the two
        # endings with two echoes and the one with none.
        assert speakers == [str(s) for s in index[ending_id]["echo_speaker"]], ending_id


# ---------------------------------------------------------------------------
# The epilogue loader
#
# The tests above read the files directly, which is right for asserting what was
# authored -- but for a year these files were authored and loaded by nothing.
# These drive engine/game/epilogue.py instead, so "23 cards exist" and "23 cards
# are reachable" stop being the same claim.
# ---------------------------------------------------------------------------


def test_the_loader_reaches_every_authored_card(garden: GameState) -> None:
    """Both files, joined, through `paths.epilogues`."""
    rows = epilogue_module.declared()
    assert set(rows) == set(endings_module.declared())
    for ending_id, row in rows.items():
        # Structure from the index, prose from the cards file -- the join is the
        # whole point of `declared()`, so assert both halves landed.
        assert row.get("gallery_key"), ending_id
        assert (row.get("card_m") or "").strip(), ending_id
        assert (row.get("card_g") or "").strip(), ending_id


def test_the_time_line_reports_the_debt_the_state_holds(garden: GameState) -> None:
    """
    Not `days * 10`.

    A run that lost the labyrinth owes extra shards, and recomputing the toll
    from the day index would quietly forgive them. The declared value is
    authoritative and the sentence has to say what it says.
    """
    effects.apply_effect(garden, {"type": "value", "name": "time_debt_mortal_days", "set": 137})
    assert "137" in epilogue_module.time_line(garden)


def test_the_hollow_clause_lands_on_a_winning_ending(garden: GameState) -> None:
    """
    E1a is the good ending. Past the threshold it still says what it cost.

    "Cost is the thesis" -- the clause is gated on the debt and NOT on the
    ending class, so the one place it would be tempting to suppress is exactly
    the place this asserts it appears.
    """
    index = _read(EPILOGUES / "epilogue_index.yaml")
    threshold = index["hollow_clause_if_time_debt_gte"]
    clause = index["hollow_clause_text"].strip()

    effects.apply_effect(
        garden, {"type": "value", "name": "time_debt_mortal_days", "set": threshold - 1}
    )
    assert clause not in epilogue_module.render(garden, "E1a").card_m

    effects.apply_effect(
        garden, {"type": "value", "name": "time_debt_mortal_days", "set": threshold}
    )
    assert clause in epilogue_module.render(garden, "E1a").card_m


def test_an_undeclared_ending_renders_nothing(garden: GameState) -> None:
    """None, not a blank card -- a caller has to be able to tell them apart."""
    assert epilogue_module.render(garden, "E9z") is None


def test_the_epilogue_waits_for_the_lock_and_then_for_the_module(
    garden: GameState,
) -> None:
    """
    Two gates, and both matter.

    NOT `resolve()`: it always answers, because it falls forward rather than
    softlock a finale, so a turn loop asking it "is there an ending yet?" is
    told yes on turn one.

    NOT the lock alone either: the lock is the DECISION and the module is the
    SCENE. Returning the cards on the locking turn swaps the screen out from
    under Speak, Act and Seal -- the last three beats of the story, and the ones
    that write the gallery key and the New Game+ seed.
    """
    ending_id = endings_module.fail_forward_id()

    assert endings_module.resolve(garden), "resolve always answers; that is why it is not a gate"
    assert epilogue_module.for_state(garden) is None

    endings_module.lock(garden, ending_id)
    assert epilogue_module.for_state(garden) is None, "shown before the module played"

    endings_module.run_module(garden)
    rendered = epilogue_module.for_state(garden)
    assert rendered is not None
    assert rendered.ending_id == ending_id
    assert rendered.card_m and rendered.card_g and rendered.time_line


def test_a_doors_own_beat_ends_the_run(garden: GameState) -> None:
    """
    The whole chain, driven from an authored door rather than from a call.

    Since v0.27.0 T6 every ending is locked BY NAME on a door beat, and the
    module plays on the same beat (the finale's id-less lock and its module
    card are gone). The backstop's one beat, E4e, is eligible from a blank
    state: the lock, Speak · Act · Seal, and the two epilogue cards, in one
    resolve. `epilogue.for_state` turns the locked id into the cards.
    """
    card = next(
        c
        for c in deck_module.load_deck("the_garden_keeps_you").cards
        if c.id == "K1_the_garden_keeps_you"
    )
    assert epilogue_module.for_state(garden) is None

    deck_module.resolve_card(garden, card)

    locked_id = endings_module.locked(garden)
    assert locked_id == endings_module.fail_forward_id(), locked_id
    assert endings_module.module_ran(garden) == locked_id
    rendered = epilogue_module.for_state(garden)
    assert rendered is not None, "the module played and the epilogue still did not arrive"
    assert rendered.ending_id == locked_id
    assert rendered.card_m and rendered.card_g
    assert garden.flags.get("ending_gallery_unlocked") and garden.flags.get("ng_plus_seed_written")

    # A replay refuses both, so a reconnect or a re-resolved turn cannot
    # rewrite the ending or award Seal's flags twice.
    replay = deck_module.resolve_card(garden, card)
    refused = [e for b in replay for e in b.effects]
    assert refused and all(e.get("ok") is False for e in refused), refused
    assert endings_module.locked(garden) == locked_id
    assert endings_module.module_ran(garden) == locked_id


def test_the_module_plays_the_endings_own_three_beats(garden: GameState) -> None:
    """
    Speak, then Act, then Seal -- the authored beats, in authored order.

    Sixty-nine beats across twenty-three endings were reachable and never run:
    the finale's module card described the call in prose and no effect invoked
    it, so a finale went from the point of no return straight to the cards. Seal is
    where `ending_gallery_unlocked` and `ng_plus_seed_written` are set, so
    skipping it silently cost the gallery and the New Game+ seed too.
    """
    # The fail-forward, because it is the one ending eligible from a blank
    # state -- `lock` refuses anything that cannot complete, which is the point
    # of it, so naming a richer ending here would test the refusal instead.
    ending_id = endings_module.fail_forward_id()
    endings_module.lock(garden, ending_id)
    assert endings_module.module_ran(garden) == endings_module.NONE_ID

    receipt = endings_module.run_module(garden)
    assert receipt["ok"] is True
    assert receipt["beats"] == [f"{ending_id}_speak", f"{ending_id}_act", f"{ending_id}_seal"]
    # Seal's writes landed, which is the half a skipped module was costing.
    assert garden.flags.get("ending_gallery_unlocked") is True
    assert garden.flags.get("ng_plus_seed_written") is True

    replay = endings_module.run_module(garden)
    assert replay["ok"] is False


def test_the_module_refuses_to_run_before_an_ending_is_locked(garden: GameState) -> None:
    """
    Which three beats these are is decided by the lock.

    Running off `intent` would play a finale the player has not committed to,
    and Day 8 exists precisely so an intent can be sworn and then changed.
    """
    endings_module.set_intent(garden, endings_module.fail_forward_id())
    receipt = endings_module.run_module(garden)
    assert receipt["ok"] is False
    assert endings_module.module_ran(garden) == endings_module.NONE_ID


def test_every_ending_module_is_speak_act_seal(garden: GameState) -> None:
    """
    All twenty-three, through the bounder, with nothing dropped.

    Three beats each in that order is the design's own contract
    (`DAY-09-FINALE.md:102`), and a module that loses one is a finale missing
    its middle with no error anywhere.
    """
    wrong: list[str] = []
    for ending_id in endings_module.declared():
        beats = endings_module.module_beats(ending_id)
        suffixes = [str(b["id"]).rsplit("_", 1)[-1] for b in beats]
        if suffixes != ["speak", "act", "seal"]:
            wrong.append(f"{ending_id}: {suffixes}")
    assert wrong == []


def test_a_locked_ending_always_has_a_card_to_show(garden: GameState) -> None:
    """
    Every ending the engine can lock renders.

    The finale commits before this is asked, so an ending with no authored card
    is a run that reaches its last screen and is shown nothing. Checked over all
    twenty-three rather than the reachable ones, because "reachable" is the
    thing most likely to be wrong.
    """
    blank = [
        ending_id
        for ending_id in endings_module.declared()
        if epilogue_module.render(garden, ending_id) is None
    ]
    assert blank == []


def test_epilogues_are_inert_for_a_story_that_declares_none(
    story_declaring_nothing: str,
) -> None:
    """
    An undeclared `paths.epilogues` is a module that does not run.

    This used to read the claim off The Clockwork Dark, which shipped no
    epilogues -- but "the flagship happens to declare none" and "an undeclared
    path is inert" are different statements, and only the second is about the
    engine. The flagship ships eight epilogues now, so the absence is built
    (`story_declaring_nothing` in conftest) rather than borrowed from a
    manifest that was free to change under it. Same contract as clocks,
    threads and decks.
    """
    assert epilogue_module.load_index() == {}
    assert epilogue_module.declared() == {}
    assert epilogue_module.render(GameState(), "E1a") is None
    # And the turn payload never grows an `ending` key for it, on any turn.
    assert epilogue_module.for_state(GameState()) is None


def test_the_longest_card_reaches_the_prompt_whole_and_within_budget(garden: GameState) -> None:
    """v0.17 T8 fix round 3: deck text is AUTHORED, so it takes the authored
    cap (`spec.MAX_AUTHORED_TEXT`), and the Garden's longest cards -- cut at
    600 characters, unseen, until then -- reach the narrator whole. The
    longest (`D8_06b_sophia_unmasked`, 899 characters; `D8_06c` was longer
    until the v0.17 final review moved its RUNTIME note to a comment) as the
    card in play:
    the scene block carries all of it, its MENU line included, and the
    assembled storyteller prompt still fits the default budget it was
    built against."""
    from engine.agents import prompts
    from engine.content import director
    from engine.memory.budget import estimate_messages
    from engine.memory.context import build_storyteller_messages, default_budget
    from engine.memory.ledger import StoryLedger

    raw = _read(SCENES / "day_08_mirrors.yaml")
    authored = next(c for c in raw["cards"] if c["id"] == "D8_06b_sophia_unmasked")
    whole = " ".join(str(authored["text"]).split())
    assert len(whole) > 600
    receipt = director.begin(garden, "day_08_mirrors", forced_card="D8_06b_sophia_unmasked")
    assert receipt.get("ok"), receipt
    while director.current_card(garden).id != "D8_06b_sophia_unmasked":
        director.resolve(garden, chosen=director.options(garden)[0]["id"])
    block = " ".join(prompts._scene_block(garden).split())
    assert whole in block
    budget = default_budget()
    messages = build_storyteller_messages(garden, StoryLedger(), "I listen.", budget=budget)
    assert estimate_messages(messages) <= budget.available
    assert whole in " ".join(" ".join(m["content"].split()) for m in messages)


# ---------------------------------------------------------------------------
# v0.27.0 T5: the labyrinth in its place (spec 5.4) and the world's events (5.6).
#
# These states are BUILT, not played from the prologue: the chapters before the
# one under test are marked played through the one writer (`apply_effect`), a
# stated test bridge. The calendar-wide cases are test_wicked_garden_doors.py's
# (T9).
# ---------------------------------------------------------------------------

_CHAPTERS = ["day_00_prologue", "day_01_guest", "day_02_laws", "day_03_heat", "day_04_ashen",
             "day_05_labyrinth", "day_06_roots", "day_07_reckoning", "day_08_mirrors",
             "day_09_finale"]
_GROUNDS = {"thornwake": "gate_of_briars", "mara_quill": "gate_of_briars",
            "ashen_vale": "winter_spindle", "lior": "mirror_pools", "mother_briar": "briar_deep"}


def _garden_through(last_played: str) -> GameState:
    """The real story, activated; every chapter up to and including ``last_played`` marked played."""
    from engine.game.procgen import new_game_state
    from engine.games import registry

    registry.activate("wicked-garden")
    state = new_game_state(seed=7, location_id=registry.get("wicked-garden").entry_location)
    for deck_id in _CHAPTERS[: _CHAPTERS.index(last_played) + 1]:
        effects.apply_effect(state, {"type": "flag", "flag": f"deck_played_{deck_id}", "value": True})
    return state


@pytest.fixture
def garden_at_day_five() -> Iterator[GameState]:
    from engine.games import registry

    try:
        yield _garden_through("day_04_ashen")
    finally:
        registry.deactivate()


@pytest.fixture
def garden_after_day_seven() -> Iterator[GameState]:
    """Day 7 dealt (on day 8) and played; day 8 not yet."""
    from engine.game.clock import set_clock
    from engine.games import registry

    try:
        state = _garden_through("day_07_reckoning")
        set_clock(state, day=8, hour=20)
        yield state
    finally:
        registry.deactivate()


@pytest.fixture
def garden_after_day_eight() -> Iterator[GameState]:
    """Day 8 dealt (on day 9) and played; the clock at 20:00 on day 9, the night about to roll into day 10."""
    from engine.game.clock import set_clock
    from engine.games import registry

    try:
        state = _garden_through("day_08_mirrors")
        set_clock(state, day=9, hour=20)
        yield state
    finally:
        registry.deactivate()


def _receipt_decks(receipts: list[dict[str, Any]]) -> list[str]:
    return [r["args"]["deck_id"] for r in receipts]


def _answer_the_hand(state: GameState) -> None:
    from engine.content import director

    guard = 0
    while director.active(state) and guard < 64:
        director.resolve(state, chosen=director.options(state)[0]["id"])
        guard += 1
    assert not director.active(state)


def test_the_labyrinth_is_dealt_between_d5_01_and_d5_03(garden_at_day_five: GameState) -> None:
    from engine.content import director

    state = garden_at_day_five
    dealt = _receipt_decks(director.ensure_scene(state))
    assert dealt == ["day_05_labyrinth"]
    order: list[str] = []
    for _ in range(3):
        _answer_the_hand(state)
        order += _receipt_decks(director.ensure_scene(state))
    assert order[:2] == ["thorn_labyrinth", "day_05_heart"], order
    assert "labyrinth_threshold_crossed" in state.flags


def test_the_threshold_flag_is_written_by_d5_01_and_not_before(garden_at_day_five: GameState) -> None:
    from engine.content import director

    state = garden_at_day_five
    director.ensure_scene(state)
    assert not state.flags.get("labyrinth_threshold_crossed")
    assert state.scene["card_ids"] == ["D5_00_entry_bias", "D5_01_deal_the_interior"]
    director.resolve(state, chosen=director.options(state)[0]["id"])  # D5_00
    assert not state.flags.get("labyrinth_threshold_crossed")
    assert director.current_card(state).id == "D5_01_deal_the_interior"
    director.resolve(state, chosen=director.options(state)[0]["id"])  # D5_01
    assert state.flags.get("labyrinth_threshold_crossed")


def test_a_finished_old_day_five_goes_to_day_six(garden_at_day_five: GameState) -> None:
    from engine.content import director

    state = garden_at_day_five
    effects.apply_effect(state, {"type": "flag", "flag": "deck_played_day_05_labyrinth", "value": True})
    assert director.due(state)[0] == "day_06_roots"


def test_a_run_between_the_threshold_and_its_answer_is_dealt_nothing_early(
        garden_at_day_five: GameState) -> None:
    """day_06_roots' second branch is true while D5_01 waits; the open hand owns the turn."""
    from engine.content import director

    state = garden_at_day_five
    director.ensure_scene(state)
    assert director.active(state)
    assert director.ensure_scene(state) == []


def test_the_door_people_keep_to_their_grounds_on_days_ten_and_eleven(
        garden_after_day_eight: GameState) -> None:
    from engine.game.clock import advance_time
    from engine.world import npc_sim

    state = garden_after_day_eight
    advance_time(state, 5)
    assert state.world_day == 10, state.world_day
    seen_hours = 0
    for _ in range(48):
        if state.world_day > 11:
            break
        state.hunger = 0.0
        for npc_id, place in _GROUNDS.items():
            presence = npc_sim.resolve_npc(state, npc_id)
            assert presence is not None and presence.location_id == place and presence.available, (
                state.world_day, state.world_hour, npc_id, presence)
        seen_hours += 1
        advance_time(state, 1)
    assert seen_hours >= 40
    assert state.world_day == 12


def _force_every_draw(monkeypatch: pytest.MonkeyPatch) -> None:
    """The worst case: every probabilistic event draws on every eligible day."""
    import copy

    from engine.world import schedules

    real = schedules.load_schedules

    def loaded(*a: Any, **k: Any) -> Any:
        doc = copy.deepcopy(real(*a, **k))
        for spec in (doc.get("events") or {}).values():
            if isinstance(spec, dict) and "probability_per_day" in spec:
                spec["probability_per_day"] = 1.0
        return doc

    monkeypatch.setattr(schedules, "load_schedules", loaded)


def test_no_caravan_can_hold_lior_at_the_market_on_his_doors_days(
        garden_after_day_seven: GameState, monkeypatch: pytest.MonkeyPatch) -> None:
    """The caravan stops at day 7's deal: one forced at the roll into day 9 draws nothing."""
    from engine.game.clock import advance_time
    from engine.world import npc_sim

    _force_every_draw(monkeypatch)
    state = garden_after_day_seven                       # day 8, 20:00, day_07_reckoning played
    advance_time(state, 5)                               # the roll into day 9
    assert state.world_day == 9
    assert "caravan_arrival" not in [e.get("event_id") for e in state.world_events]
    effects.apply_effect(state, {"type": "flag", "flag": "deck_played_day_08_mirrors", "value": True})
    advance_time(state, 23)                              # the roll into day 10
    assert state.world_day == 10
    for _ in range(48):
        if state.world_day > 11:
            break
        state.hunger = 0.0
        assert "caravan_arrival" not in [e.get("event_id") for e in state.world_events]
        presence = npc_sim.resolve_npc(state, "lior")
        assert presence.location_id == "mirror_pools" and presence.available, (
            state.world_day, state.world_hour, presence)
        advance_time(state, 1)


def test_on_days_ten_and_eleven_every_event_naming_a_door_person_places_them_at_their_ground(
        garden_after_day_eight: GameState, monkeypatch: pytest.MonkeyPatch) -> None:
    from engine.game.clock import advance_time
    from engine.world import npc_sim

    _force_every_draw(monkeypatch)
    state = garden_after_day_eight
    state.awareness = 80                                  # the militia press's gate holds
    advance_time(state, 5)
    named = set()
    for _ in range(48):
        if state.world_day > 11:
            break
        state.hunger = 0.0
        for event in state.world_events:
            for npc_id in event.get("npc_ids", []):
                if npc_id in _GROUNDS:
                    named.add(event["event_id"])
                    assert event["location_id"] == _GROUNDS[npc_id], (event, npc_id)
        for npc_id, place in _GROUNDS.items():
            presence = npc_sim.resolve_npc(state, npc_id)
            assert presence.location_id == place and presence.available, (state.world_day, npc_id, presence)
        advance_time(state, 1)
    assert {"the_gate_keeps_its_watch", "winter_waits_at_the_spindle", "the_water_holds_still",
            "the_deep_comes_up", "militia_press"} <= named, named


def test_the_declared_events_are_clean_and_the_legacy_slots_are_gone() -> None:
    from engine.world.schedules import declared_event_problem

    doc = _read(GARDEN / "data" / "world" / "schedules.yaml")
    assert not {"caravan_arrival", "tinker_camp", "militia_press"} & set(doc), "legacy top-level slots remain"
    assert set(doc["events"]) == {"caravan_arrival", "tinker_camp", "militia_press",
                                  "the_gate_keeps_its_watch", "winter_waits_at_the_spindle",
                                  "the_water_holds_still", "the_deep_comes_up"}
    for event_id, spec in doc["events"].items():
        assert declared_event_problem(event_id, spec) is None, (event_id, declared_event_problem(event_id, spec))
        assert "goods" not in spec and "npc_id" not in spec


# ---------------------------------------------------------------------------
# v0.27.0 T6: the doors at their grounds (spec §4). T9 moves these to
# tests/test_wicked_garden_doors.py; T7 extended GROUND_DECKS with its five.
# ---------------------------------------------------------------------------

REPO = _ROOT

#: The eight ground decks (spec §4.2): one repeatable `priority: 1` deck a ground.
GROUND_DECKS = ["the_gate_at_dawn", "the_throne", "the_soft_hours",
                "the_deep", "the_spindle", "the_pools", "the_glade", "the_ledger"]

#: The four court visits (spec §5.5): one repeatable `priority: 1` deck each.
VISIT_DECKS = ["the_night_market", "the_aviary", "lior_at_the_water", "the_gate_watch"]


def _effects(beat: dict[str, Any]) -> list[dict[str, Any]]:
    return list(((beat.get("gate") or {}).get("on_pass") or {}).get("effects") or [])


def _clauses(when: Any) -> list[Any]:
    """A condition's top-level clauses: an `all:`'s members, or the condition itself."""
    if isinstance(when, dict) and set(when) == {"all"}:
        return list(when["all"])
    return [when]


def test_no_garden_lock_is_id_less() -> None:
    import yaml

    root = REPO / "games" / "wicked-garden" / "data"

    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "ending_lock":
                assert node.get("ending"), node
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    for path in root.rglob("*.yaml"):
        walk(yaml.safe_load(path.read_text(encoding="utf-8")))


def test_every_door_beat_reads_its_own_eligibility() -> None:
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for deck_id in GROUND_DECKS:
            deck = deck_module.load_deck(deck_id)
            assert deck.priority == 1 and deck.repeatable, deck_id
            (card,) = deck.cards
            assert len(card.beats) <= 8, deck_id
            for beat in card.beats:
                locks = [e for e in _effects(beat) if e.get("type") == "ending_lock"]
                if locks and beat["id"] != "let_it_have_you":
                    assert {"ending": {"eligible": locks[0]["ending"]}} in _clauses(beat["when"]), beat["id"]


def test_every_gate_clause_has_an_id_and_its_own_reason_and_every_variant_a_tease() -> None:
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        table = endings_module.declared()
        assert len(table) == 23
        for ending_id, body in table.items():
            assert body["tease"], ending_id
            assert not any(ch.isdigit() for ch in body["tease"]), ending_id
            for clause in (endings_module._clause_list(body.get("requires"))
                           + endings_module._clause_list(body.get("completable"))):
                assert isinstance(clause, dict) and clause.get("id"), (ending_id, clause)
                reason = body["lock_reasons"].get(clause["id"])
                assert reason and not any(ch.isdigit() for ch in reason), (ending_id, clause["id"])


def test_every_seal_writes_the_gallery_and_the_seed() -> None:
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for ending_id in endings_module.declared():
            seal = endings_module.module_beats(ending_id)[-1]
            flags = {e.get("flag") for e in _effects(seal) if e.get("type") == "flag"}
            assert {"ending_gallery_unlocked", "ng_plus_seed_written"} <= flags, ending_id
            assert len(_effects(seal)) <= 4, ending_id


def test_the_finale_hand_ends_at_the_threshold() -> None:
    """Spec §4.6: F0, F1, F2, F2b, F5, F5b, F3; F4 and F6 gone; F3 the omen with no
    effect; F5 the toll alone; F1 eight grounds; F2's dual-standing beat offered only
    after the peer attempt."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        finale = deck_module.load_deck("day_09_finale")
        assert [c.id for c in finale.required] == [
            "F0_dawn", "F1_approach_vector", "F2_climax_collision", "F2b_declarations",
            "F5_epilogue_dual", "F5b_the_empty_rooms", "F3_point_of_no_return"]
        cards = {c.id: c for c in finale.cards}
        assert not {"F4_ending_module", "F6_gallery_and_ng_plus"} & set(cards)
        (omen,) = cards["F3_point_of_no_return"].beats
        assert _effects(omen) == []
        assert "go to the ground" in cards["F3_point_of_no_return"].text.lower()
        assert [b["id"] for b in cards["F5_epilogue_dual"].beats] == ["the_toll_is_charged_first"]
        approach = [b["id"] for b in cards["F1_approach_vector"].beats]
        assert len(approach) == 8 and {"go_to_the_soft_hours", "go_to_the_market"} <= set(approach)
        dual = next(b for b in cards["F2_climax_collision"].beats
                    if b["id"] == "the_court_rules_on_dual_standing")
        assert dual["when"] == {"flag": "labyrinth_result_peer_attempt"}


def _garden_after_the_finale(day: int, hour: int, where: str) -> GameState:
    """Every chapter played through the finale, the clock walked (fed) to ``day``/``hour``
    through `advance_time` so the presence events fire, the player at ``where``."""
    from engine.game.clock import advance_time

    state = _garden_through("day_09_finale")
    for deck_id in ("thorn_labyrinth", "day_05_heart"):
        effects.apply_effect(state, {"type": "flag", "flag": f"deck_played_{deck_id}", "value": True})
    target = float((day - 1) * 24 + hour)
    while state.world_clock_hours < target:
        state.hunger = 0.0
        advance_time(state, min(6.0, target - state.world_clock_hours))
    state.location_id = where
    return state


def test_the_finale_hand_locks_nothing() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_through("day_08_mirrors")
        dealt = _receipt_decks(director.ensure_scene(state))
        assert dealt == ["day_09_finale"], dealt
        _answer_the_hand(state)
        assert endings_module.locked(state) == endings_module.NONE_ID
        assert state.flags.get("deck_played_day_09_finale")
    finally:
        registry.deactivate()


def test_the_door_is_dealt_at_its_ground_and_outranks_the_backstop() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(12, 9, "gate_of_briars")
        assert director.due(state)[0] == "the_gate_at_dawn"
        state.location_id = "path_first_petals"
        assert director.due(state)[0] == "the_garden_keeps_you"
    finally:
        registry.deactivate()


def test_the_backstop_waits_for_day_twelve_and_locks_the_fail_forward() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(11, 20, "path_first_petals")
        assert director.due(state)[0] != "the_garden_keeps_you"
        registry.deactivate()
        state = _garden_after_the_finale(12, 8, "path_first_petals")
        assert _receipt_decks(director.ensure_scene(state)) == ["the_garden_keeps_you"]
        director.resolve(state, chosen="resolve")
        assert endings_module.locked(state) == "E4e"
        assert endings_module.module_ran(state) == "E4e"
    finally:
        registry.deactivate()


def test_a_ground_with_nothing_open_offers_the_fail_forward_and_not_yet() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(10, 9, "guest_house")
        assert _receipt_decks(director.ensure_scene(state)) == ["the_soft_hours"]
        assert [o["id"] for o in director.options(state)] == ["let_it_have_you", "not_yet"]
        director.resolve(state, chosen="not_yet")
        assert endings_module.locked(state) == endings_module.NONE_ID
        assert not director.active(state)
    finally:
        registry.deactivate()


def test_a_person_bound_door_is_shut_while_its_person_is_away() -> None:
    """E6c is open but Thornwake is not at the Gate (day 9 at noon, before the presence
    events): neither his door nor the fail-forward is offered, only `not_yet`, and a
    press of his door is refused in words."""
    from engine.content import director
    from engine.game.clock import set_clock
    from engine.game.quests import evaluate_condition
    from engine.games import registry

    try:
        state = _garden_through("day_09_finale")
        effects.apply_effect(state, {"type": "flag", "flag": "thornwake_squire_offered", "value": True})
        state.location_id = "gate_of_briars"
        set_clock(state, day=9, hour=12)
        assert not evaluate_condition(state, {"npc_here": "thornwake"})
        assert "E6c" in endings_module.eligible(state).eligible
        assert _receipt_decks(director.ensure_scene(state)) == ["the_gate_at_dawn"]
        assert [o["id"] for o in director.options(state)] == ["not_yet"]
        refused = director.resolve(state, chosen="the_squires_oath")
        assert refused.get("ok") is False and "not on this card" in refused["error"], refused
        assert endings_module.locked(state) == endings_module.NONE_ID
    finally:
        registry.deactivate()


@pytest.mark.parametrize("beat_id,favor", [
    ("inspect_without_swearing", 0), ("swear_the_reflection", 0),
    ("she_is_at_the_edge_of_the_pool", 0), ("she_is_at_the_edge_of_the_pool", 90)])
def test_every_way_through_the_mirror_opens_the_oath(beat_id: str, favor: int) -> None:
    """D8_03's three beats each write `mirror_shown`; the gated one on its fail too
    (plan review Minor 9)."""
    from engine.content import deck as deck_module
    from engine.games import registry

    try:
        state = _garden_through("day_07_reckoning")
        effects.apply_effect(state, {"type": "value", "name": "favor", "set": favor, "why": "test"})
        card = next(c for c in deck_module.load_deck("day_08_mirrors").cards
                    if c.id == "D8_03_mirror_of_endings")
        assert not endings_module.swear_open(state)
        (result,) = deck_module.resolve_card(state, card, chosen=beat_id)
        assert result.passed is (favor >= 65 or beat_id != "she_is_at_the_edge_of_the_pool")
        assert state.flags.get("mirror_shown") is True
        assert endings_module.swear_open(state)
    finally:
        registry.deactivate()


def test_swearing_the_door_home_shuts_the_kept_doors() -> None:
    """Spec §4.4: E1a's `closes:` writes `ending_closed_E3a`..`E3c`, which each variant's
    `completable:` reads, so the soft hours offer only the fail-forward afterwards."""
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(10, 9, "guest_house")
        for name, value in (("favor", 80), ("desire", 70), ("knowledge", 50)):
            effects.apply_effect(state, {"type": "value", "name": name, "set": value, "why": "test"})
        effects.apply_effect(state, {"type": "flag", "flag": "thrall_consent", "value": True})
        # E1a first, to swear: her word and the way out, autonomy enough to walk.
        effects.apply_effect(state, {"type": "flag", "flag": "sophia_will_discuss_leave", "value": True})
        effects.apply_effect(state, {"type": "value", "name": "autonomy", "set": 60, "why": "test"})
        assert "E1a" in endings_module.eligible(state).eligible
        assert effects.apply_effect(state, {"type": "ending_intent", "ending": "E1a"})["ok"]
        # Then down to a kept player's autonomy, where E3a and E3c would be open.
        effects.apply_effect(state, {"type": "value", "name": "autonomy", "set": 20, "why": "test"})
        report = endings_module.eligible(state)
        assert not {"E3a", "E3b", "E3c"} & set(report.eligible), report.eligible
        assert report.locked["E3a"] == [
            "cannot complete: You swore yourself to another way out at the water, and this room heard."]
        assert _receipt_decks(director.ensure_scene(state)) == ["the_soft_hours"]
        assert [o["id"] for o in director.options(state)] == ["let_it_have_you", "not_yet"]
    finally:
        registry.deactivate()


def test_without_the_oath_the_kept_doors_open() -> None:
    """The control for the test above: the same player, unsworn, is offered both."""
    from engine.content import director
    from engine.games import registry

    try:
        state = _garden_after_the_finale(10, 9, "guest_house")
        for name, value in (("favor", 80), ("desire", 70), ("autonomy", 20)):
            effects.apply_effect(state, {"type": "value", "name": name, "set": value, "why": "test"})
        effects.apply_effect(state, {"type": "flag", "flag": "thrall_consent", "value": True})
        assert _receipt_decks(director.ensure_scene(state)) == ["the_soft_hours"]
        assert [o["id"] for o in director.options(state)] == ["soft_paradise", "dreaming", "not_yet"]
        director.resolve(state, chosen="dreaming")
        assert endings_module.locked(state) == "E3c"
        assert endings_module.module_ran(state) == "E3c"
    finally:
        registry.deactivate()


#: Spec §4.2's person-bound doors: beat id -> the person it needs.
PERSON_DOORS = {"the_squires_oath": "thornwake", "marras_hand": "mara_quill",
                "rooted": "mother_briar", "the_gardens_mouth": "mother_briar",
                "winter_consort": "ashen_vale", "the_mirrored_legion": "lior"}


def test_the_fail_forward_beat_reads_every_other_door_on_its_card() -> None:
    """E4e's `let_it_have_you` is offered exactly while none of its ground's endings is open
    (spec §4.2): its `none:` list is the card's other locks, no more and no fewer."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for deck_id in GROUND_DECKS:
            (card,) = deck_module.load_deck(deck_id).cards
            beats = {b["id"]: b for b in card.beats}
            others = [
                {"ending": {"eligible": lock["ending"]}}
                for b in card.beats if b["id"] != "let_it_have_you"
                for lock in _effects(b) if lock.get("type") == "ending_lock"
            ]
            fallback = beats["let_it_have_you"]
            assert _effects(fallback)[0] == {"type": "ending_lock", "ending": "E4e"}, deck_id
            assert sorted(map(str, fallback["when"]["none"])) == sorted(map(str, others)), deck_id


def test_each_person_bound_door_reads_its_person() -> None:
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        found = {}
        for deck_id in GROUND_DECKS:
            (card,) = deck_module.load_deck(deck_id).cards
            for beat in card.beats:
                people = [c["npc_here"] for c in _clauses(beat.get("when")) if isinstance(c, dict) and "npc_here" in c]
                if people:
                    found[beat["id"]] = people[0]
        assert found == PERSON_DOORS


def test_the_gates_text_gives_its_people_hours_not_presence() -> None:
    """Spec §4.2 (T6 review I1): the narrator is told when Thornwake and Mara keep the Gate, and
    that outside those hours neither is here."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        (card,) = deck_module.load_deck("the_gate_at_dawn").cards
        text = " ".join(card.text.split())
        assert "two days after the last day" in text
        assert "Outside those hours neither is here" in text


# ---------------------------------------------------------------------------
# v0.27.0 T7: the other five grounds' doors, and the four court visits (spec §4.2, §5.5).
# ---------------------------------------------------------------------------


def _doors_after_the_finale(day: int, hour: int, where: str) -> GameState:
    from engine.game.clock import set_clock

    state = _garden_through("day_09_finale")
    state.location_id = where
    set_clock(state, day=day, hour=hour)
    return state


def test_the_pools_door_waits_for_lior_and_then_locks_the_legion() -> None:
    """E6b open, Lior at court (day 9, 19:00): only `not_yet`; at noon he keeps the water and
    the legion's beat is offered and locks E6b by name."""
    from engine.content import director
    from engine.game.quests import evaluate_condition
    from engine.games import registry

    try:
        state = _doors_after_the_finale(9, 19, "mirror_pools")
        for flag in ("met_lior", "false_self_kissed"):
            effects.apply_effect(state, {"type": "flag", "flag": flag, "value": True})
        assert "E6b" in endings_module.eligible(state).eligible
        assert not evaluate_condition(state, {"npc_here": "lior"})
        assert _receipt_decks(director.ensure_scene(state)) == ["the_pools"]
        assert [o["id"] for o in director.options(state)] == ["not_yet"]
        director.resolve(state, chosen="not_yet")
        registry.deactivate()

        state = _doors_after_the_finale(9, 12, "mirror_pools")
        for flag in ("met_lior", "false_self_kissed"):
            effects.apply_effect(state, {"type": "flag", "flag": flag, "value": True})
        assert _receipt_decks(director.ensure_scene(state)) == ["the_pools"]
        assert [o["id"] for o in director.options(state)] == ["the_mirrored_legion", "not_yet"]
        director.resolve(state, chosen="the_mirrored_legion")
        assert endings_module.locked(state) == "E6b"
        assert endings_module.module_ran(state) == "E6b"
    finally:
        registry.deactivate()


@pytest.mark.parametrize("place,deck_id,flag,beat_id,ending", [
    ("night_market", "the_ledger", "market_true_debt", "true_debt", "E6d"),
    ("winter_spindle", "the_spindle", "ashen_victory", "winter_kill", "E4c"),
    ("feasting_glade", "the_glade", "public_feast_humiliation", "the_feast_table", "E4d"),
])
def test_a_ground_with_no_person_offers_its_door_at_any_hour(
        place: str, deck_id: str, flag: str, beat_id: str, ending: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _doors_after_the_finale(9, 4, place)
        effects.apply_effect(state, {"type": "flag", "flag": flag, "value": True})
        assert ending in endings_module.eligible(state).eligible
        assert _receipt_decks(director.ensure_scene(state)) == [deck_id]
        assert beat_id in [o["id"] for o in director.options(state)]
        assert "let_it_have_you" not in [o["id"] for o in director.options(state)]
        director.resolve(state, chosen=beat_id)
        assert endings_module.locked(state) == ending
        assert endings_module.module_ran(state) == ending
    finally:
        registry.deactivate()


def test_every_person_bound_ground_gives_its_people_hours_not_presence() -> None:
    """Spec §4.2 (T6 review I1, carried): each door card whose beats need a person says when
    that person keeps the ground, and that outside those hours they are not here."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for deck_id in ("the_deep", "the_spindle", "the_pools"):
            (card,) = deck_module.load_deck(deck_id).cards
            text = " ".join(card.text.split())
            assert "two days after the last day" in text, deck_id
            assert "Outside those hours" in text and "the narration does not put" in text, deck_id


#: Spec §5.5's visits: deck -> (place, person or None, last chapter played, flags its gate
#: needs, values its gate needs, an hour its person is there, an hour they are away (None:
#: no person), the writer beat, its until-flag, the chapter due beside it).
VISITS: dict[str, tuple] = {
    "the_night_market": ("night_market", None, "day_02_laws", (), {"knowledge": 30}, 22, None,
                         "buy_on_credit", "market_true_debt", "day_03_heat"),
    "the_aviary": ("aviary_unsent", "mara_quill", "day_03_heat", ("gift_refused", "looked_home_d1"),
                   {}, 10, 15, "agree_to_it", "mara_pact", "day_04_ashen"),
    "lior_at_the_water": ("mirror_pools", "lior", "day_02_laws", (), {}, 10, 19,
                          "pay_a_memory", "met_lior", "day_03_heat"),
    "the_gate_watch": ("gate_of_briars", "thornwake", "day_02_laws", (), {}, 7, 12,
                       "ask_it_honestly", "met_thornwake", "day_03_heat"),
}


def _visit_state(deck_id: str, *, hour: int | None = None, at: str | None = None) -> GameState:
    from engine.game.clock import set_clock

    place, _person, last, flags, values, present, _away, _beat, _until, _chapter = VISITS[deck_id]
    state = _garden_through(last)
    for flag in flags:
        effects.apply_effect(state, {"type": "flag", "flag": flag, "value": True})
    for name, value in values.items():
        effects.apply_effect(state, {"type": "value", "name": name, "set": value, "why": "test"})
    state.location_id = at or place
    set_clock(state, day=4, hour=present if hour is None else hour)
    return state


def _unmet(deck_id: str, state: GameState) -> None:
    """The visit's person away (or, for the Market, its knowledge gate unmet)."""
    from engine.game.clock import set_clock

    away = VISITS[deck_id][6]
    if away is None:
        effects.apply_effect(state, {"type": "value", "name": "knowledge", "set": 10, "why": "test"})
    else:
        set_clock(state, day=4, hour=away)


def _met(deck_id: str, state: GameState) -> None:
    from engine.game.clock import set_clock

    if VISITS[deck_id][6] is None:
        effects.apply_effect(state, {"type": "value", "name": "knowledge", "set": 30, "why": "test"})
    else:
        set_clock(state, day=4, hour=VISITS[deck_id][5])


def test_every_visit_is_one_required_menu_card_gated_only_by_its_deck() -> None:
    """Plan review C1: a required card's own `when:` is never read, so no visit card carries one,
    and the deck's `when:` holds the place, the person and the until-flag."""
    from engine.content import deck as deck_module
    from tests.flagship_overhaul_recorder import active

    with active("wicked-garden"):
        for deck_id, row in VISITS.items():
            place, person, until = row[0], row[1], row[8]
            raw = _read(GARDEN / "data" / "scenes" / f"{deck_id}.yaml")
            deck = deck_module.load_deck(deck_id)
            assert deck.priority == 1 and deck.repeatable and deck.draw == 0, deck_id
            (card,) = deck.cards
            assert card.required and "menu" in card.tags, deck_id
            assert all("when" not in c for c in raw["cards"]), deck_id
            clauses = _clauses(deck.when)
            assert {"at_location": place} in clauses, deck_id
            if person:
                assert {"npc_here": person} in clauses, deck_id
            nones = [c["none"] for c in clauses if isinstance(c, dict) and "none" in c]
            assert nones and {"flag": until} in nones[0], deck_id
            assert all(len(_effects(b)) <= 4 for b in card.beats), deck_id


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_not_due_away_from_its_place(deck_id: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id, at="path_first_petals")
        assert director.due(state)[0] == VISITS[deck_id][9]
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_dealt_ahead_of_a_due_chapter(deck_id: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        assert director.due(state) == (deck_id, "", "scheduled")
        assert _receipt_decks(director.ensure_scene(state)) == [deck_id]
        writer = VISITS[deck_id][7]
        assert writer in [o["id"] for o in director.options(state)]
        director.resolve(state, chosen=writer)
        assert state.flags.get(VISITS[deck_id][8]) is True
        assert not director.active(state)
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_not_due_while_its_person_is_away_and_spends_no_deal(deck_id: str) -> None:
    """Plan review C1: the person (or the gate) unmet, the director deals the chapter instead,
    the visit's played flag stays unset and its until-flag unwritten."""
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        _unmet(deck_id, state)
        assert director.due(state)[0] == VISITS[deck_id][9]
        assert _receipt_decks(director.ensure_scene(state)) == [VISITS[deck_id][9]]
        assert not state.flags.get(f"deck_played_{deck_id}")
        assert not state.flags.get(VISITS[deck_id][8])
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_comes_back_with_its_person_and_re_arms_on_leaving(deck_id: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        _unmet(deck_id, state)
        assert director.due(state)[0] != deck_id
        _met(deck_id, state)
        assert director.due(state)[0] == deck_id
        assert _receipt_decks(director.ensure_scene(state)) == [deck_id]
        decline = "refuse_her" if deck_id == "the_aviary" else "not_yet"
        assert director.resolve(state, chosen=decline).get("ok") is not False
        assert not director.active(state)
        assert not state.flags.get(VISITS[deck_id][8])   # declining writes nothing
        assert director.due(state)[0] != deck_id          # spent while its trigger holds
        state.location_id = "path_first_petals"
        assert deck_id in director.rearm(state)
        state.location_id = VISITS[deck_id][0]
        assert director.due(state)[0] == deck_id
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_not_due_once_its_flag_is_written(deck_id: str) -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        effects.apply_effect(state, {"type": "flag", "flag": VISITS[deck_id][8], "value": True})
        assert director.due(state)[0] == VISITS[deck_id][9]
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", sorted(VISITS))
def test_a_visit_is_not_due_after_the_finale(deck_id: str) -> None:
    from engine.content import deck as deck_module
    from engine.content import director
    from engine.game.quests import evaluate_condition
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        for chapter in _CHAPTERS:
            effects.apply_effect(state, {"type": "flag", "flag": f"deck_played_{chapter}", "value": True})
        assert not evaluate_condition(state, deck_module.load_deck(deck_id).when)
        assert director.due(state)[0] != deck_id
    finally:
        registry.deactivate()


@pytest.mark.parametrize("deck_id", ["lior_at_the_water", "the_gate_watch"])
def test_lior_and_thornwakes_visits_close_once_day_eight_is_played(deck_id: str) -> None:
    """Spec §5.5: these two windows end at `deck_played_day_08_mirrors`, not at the finale
    (T7 review M3): their person there, their flag unwritten, day 8 played, the finale not."""
    from engine.content import deck as deck_module
    from engine.content import director
    from engine.game.quests import evaluate_condition
    from engine.games import registry

    try:
        state = _visit_state(deck_id)
        assert director.due(state)[0] == deck_id         # the control: open on day 4
        for chapter in _CHAPTERS[: _CHAPTERS.index("day_08_mirrors") + 1]:
            effects.apply_effect(state, {"type": "flag", "flag": f"deck_played_{chapter}", "value": True})
        assert not state.flags.get("deck_played_day_09_finale")
        assert not evaluate_condition(state, deck_module.load_deck(deck_id).when)
        assert director.due(state)[0] == "day_09_finale"
    finally:
        registry.deactivate()


def test_the_aviary_waits_for_both_of_maras_gates() -> None:
    from engine.content import director
    from engine.games import registry

    try:
        state = _visit_state("the_aviary")
        effects.apply_effect(state, {"type": "flag", "flag": "looked_home_d1", "value": False})
        assert director.due(state)[0] == "day_04_ashen"
    finally:
        registry.deactivate()


def test_the_prompt_names_the_eight_grounds_and_the_night() -> None:
    """Spec §3.4: two lines under WHAT IS TRUE HERE, nothing else."""
    text = (GARDEN / "prompts" / "storyteller.md").read_text(encoding="utf-8")
    section = text.split("## WHAT IS TRUE HERE", 1)[1].split("\n## ", 1)[0]
    flat = " ".join(section.split())
    for place in ("Gate of Briars", "Heart Grove", "Guest House of Soft Hours", "Mother Briar's Deep",
                  "Winter Spindle", "Mirror Pools", "Feasting Glade", "Night Market"):
        assert place in flat, place
    assert "A day ends with a night, and the toll is charged before morning." in flat
