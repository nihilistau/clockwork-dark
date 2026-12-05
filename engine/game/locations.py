"""
Location Graph
==============

Travel edges, evil multipliers, awareness deltas -- loaded and validated from
``data/world/locations.yaml``.

THE GAP THIS MODULE CLOSES: the graph used to be a literal Python dict of five
places. It was the last world noun not expressed as content, which meant the
map could not be edited by anything but a Python programmer, and it meant the
ids ``engine/game/procgen.py`` generates content for -- ``deeper_forest``,
``old_barrows``, ``herb_glen`` -- were not in the graph at all, so ``move_to``
rejected them and every forage node, hidden path and barrow the generator has
ever produced was unreachable. The graph now comes from YAML, the generator's
targets are in it, and the file is checked on load.

WHY VALIDATE ON LOAD RATHER THAN TRUST THE FILE: a location graph fails
silently. A typo in an edge target does not raise; it produces a place you can
walk into and never leave, and nobody notices until a playtest. So the loader
checks every edge target, every numeric range, and edge symmetry, and it
*repairs or drops* rather than raising -- a malformed entry must never take a
running session down mid-turn.

Every public name predates this rewrite and keeps its signature:
``LOCATIONS``, ``CANONICAL_LOCATION_IDS``, ``get_location``, ``get_edge``,
``can_travel``, ``evil_multiplier_for``.

Note on ``CANONICAL_LOCATION_IDS``: it is the ids the ACTIVE story pins as
canon (the top-level ``canon:`` list of its graph file), NOT the whole graph
-- and no longer the engine's opinion: the tuple of five flagship ids that
used to sit here belongs to ``games/clockwork-dark/data/world/locations.yaml``
now, and a story that pins nothing gets an empty tuple. Use ``LOCATION_IDS``
for "every place that exists".

Version: v0.2.2 [2026-08-13]
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Optional

import yaml

from engine import yamlio
from engine.config import get_config

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parents[2]

# Validation bounds. Deliberately generous -- these catch a transposed digit or
# a missing key, not a designer's judgement about how bad a road is.
_RING_RANGE = (0, 4)
_EVIL_MULTIPLIER_RANGE = (0.1, 3.0)
_HOURS_RANGE = (0, 48)
_DANGER_DC_RANGE = (0, 30)
_AWARENESS_DELTA_RANGE = (-10, 10)

_EDGE_DEFAULTS: dict[str, int] = {"hours": 1, "danger_dc": 0, "awareness_delta": 0}


def _locations_path() -> Optional[Path]:
    """
    Path to the graph file, declared by the story as ``paths.locations``.

    None when the story declares none. There is no engine answer to fall back
    on: a location graph is the most story-specific file there is, and reading
    another story's would put the player in a village that does not exist in
    the world they are playing.
    """
    rel = str(get_config().get("paths.locations", "") or "").strip()
    return (_ROOT / rel) if rel else None


def _in_range(value: float, bounds: tuple[float, float]) -> bool:
    return bounds[0] <= value <= bounds[1]


def _canon_ids_from(data: Any) -> tuple[str, ...]:
    """
    The graph document's top-level ``canon:`` list, cleaned.

    A story pins the ids its other content depends on -- renaming one
    invalidates that story's quests, encounters, schedules and saves -- and it
    does so IN ITS OWN FILE. The engine used to hold one story's five here as a
    Python tuple, which made the flagship's canon every story's; absent now
    simply means "this story pins none".
    """
    if not isinstance(data, dict):
        return ()
    raw = data.get("canon") or []
    if not isinstance(raw, (list, tuple)):
        logger.error(
            "[locations] `canon` is not a list, ignoring (operation=_canon_ids_from)"
        )
        return ()
    return tuple(str(cid).strip() for cid in raw if str(cid).strip())


def _clean_edge(
    src: str, dst: str, raw: Any, known_ids: set[str]
) -> Optional[dict[str, Any]]:
    """
    Validate one outbound edge.

    Args:
        src: Origin location id, for logging.
        dst: Destination location id.
        raw: The edge mapping as written in YAML.
        known_ids: Every location id declared in the file.

    Returns:
        A normalised edge dict, or None if the edge must be dropped.
    """
    if dst not in known_ids:
        logger.error(
            "[locations] Edge target does not exist, dropping edge "
            "(operation=_clean_edge, src=%s, dst=%s)",
            src,
            dst,
        )
        return None
    if not isinstance(raw, dict):
        logger.error(
            "[locations] Edge is not a mapping, dropping edge "
            "(operation=_clean_edge, edge=%s>%s)",
            src,
            dst,
        )
        return None

    edge: dict[str, Any] = dict(raw)
    if "minutes" in edge:
        # A minutes edge (v0.23.0 I3): `hours` defaults to 0, not _EDGE_DEFAULTS' 1; checked here only,
        # so an edge with no `minutes` (every other story's) is untouched (§19.5 pin 1).
        try:
            minutes = int(edge["minutes"])
        except (TypeError, ValueError):
            raise ValueError(f"locations: {src}>{dst}: minutes must be a whole number")
        edge.setdefault("hours", 0)
        if not 0 <= minutes <= 59:
            raise ValueError(f"locations: {src}>{dst}: minutes {minutes} is outside 0-59")
        if int(edge["hours"]) == 0 and minutes == 0:
            raise ValueError(f"locations: {src}>{dst}: hours and minutes are both 0")
        edge["minutes"] = minutes
    for key, fallback in _EDGE_DEFAULTS.items():
        try:
            edge[key] = int(edge.get(key, fallback))
        except (TypeError, ValueError):
            logger.error(
                "[locations] Non-numeric %s, using default "
                "(operation=_clean_edge, edge=%s>%s, value=%s)",
                key,
                src,
                dst,
                edge.get(key),
            )
            edge[key] = fallback

    for key, bounds in (
        ("hours", _HOURS_RANGE),
        ("danger_dc", _DANGER_DC_RANGE),
        ("awareness_delta", _AWARENESS_DELTA_RANGE),
    ):
        if not _in_range(edge[key], bounds):
            logger.error(
                "[locations] %s out of range, clamping "
                "(operation=_clean_edge, edge=%s>%s, value=%s)",
                key,
                src,
                dst,
                edge[key],
            )
            edge[key] = int(max(bounds[0], min(bounds[1], edge[key])))

    edge["one_way"] = bool(edge.get("one_way", False))
    return edge


def _clean_location(loc_id: str, raw: Any) -> Optional[dict[str, Any]]:
    """
    Validate one location entry, ignoring its edges.

    Returns:
        A normalised location dict without ``connections``, or None if the
        entry is unusable and must be skipped.
    """
    if not isinstance(raw, dict):
        logger.error(
            "[locations] Entry is not a mapping, skipping "
            "(operation=_clean_location, id=%s)",
            loc_id,
        )
        return None

    name = str(raw.get("name") or "").strip()
    if not name:
        logger.error(
            "[locations] Entry has no name, skipping "
            "(operation=_clean_location, id=%s)",
            loc_id,
        )
        return None

    try:
        ring = int(raw.get("ring"))
    except (TypeError, ValueError):
        logger.error(
            "[locations] Missing or non-numeric ring, skipping "
            "(operation=_clean_location, id=%s)",
            loc_id,
        )
        return None
    if not _in_range(ring, _RING_RANGE):
        logger.error(
            "[locations] Ring out of range, skipping "
            "(operation=_clean_location, id=%s, ring=%s)",
            loc_id,
            ring,
        )
        return None

    try:
        multiplier = float(raw.get("evil_multiplier", 1.0))
    except (TypeError, ValueError):
        multiplier = 1.0
    if not _in_range(multiplier, _EVIL_MULTIPLIER_RANGE):
        logger.error(
            "[locations] evil_multiplier out of range, clamping "
            "(operation=_clean_location, id=%s, value=%s)",
            loc_id,
            multiplier,
        )
        multiplier = max(
            _EVIL_MULTIPLIER_RANGE[0], min(_EVIL_MULTIPLIER_RANGE[1], multiplier)
        )

    cleaned = dict(raw)
    cleaned["name"] = name
    cleaned["ring"] = ring
    cleaned["evil_multiplier"] = multiplier
    cleaned["tags"] = [str(t) for t in (raw.get("tags") or [])]
    cleaned["connections"] = {}
    if "known_when" in raw:
        problem = known_when_problem(raw)
        if problem:
            # Dropped, not raised (this loader never takes a session down):
            # the place stays secret until another reveal. The validator
            # reports the same problem as an error naming the file.
            logger.error(
                "[locations] Bad known_when, ignoring it "
                "(operation=_clean_location, id=%s): %s",
                loc_id,
                problem,
            )
            cleaned.pop("known_when", None)
    return cleaned


def known_when_problem(raw: Any) -> Optional[str]:
    """
    What is wrong with a location's ``known_when:``, or None.

    Shared by the loader (logged, and the key dropped) and the validator (an
    error naming the file), so the two cannot disagree. ``is_known`` evaluates
    it with no ledger and no quest record, so the predicates needing either
    are refused along with the grammar's own faults
    (``quests.condition_problem``).
    """
    if not isinstance(raw, dict) or "known_when" not in raw:
        return None
    if not raw.get("secret"):
        return "`known_when` on a place that is not `secret: true` reveals nothing"
    node = raw.get("known_when")
    if node is None or node == {} or node == []:
        return "`known_when` is empty -- it would reveal the place from the start"
    from engine.game import quests

    return quests.condition_problem(
        node, where="`known_when`", forbid=quests.CONTEXT_FREE_FORBIDS
    )


def _mirror_missing_returns(graph: dict[str, dict[str, Any]]) -> None:
    """
    Enforce bidirectionality.

    A one-directional edge is almost always a typo, and the failure mode is a
    room the player walks into and cannot leave. Rather than drop the forward
    edge (losing authored content) the return leg is synthesised with the same
    travel cost and no awareness gain, and the omission is logged so it gets
    written properly in the file.
    """
    for src, spec in graph.items():
        for dst, edge in list(spec["connections"].items()):
            if edge.get("one_way"):
                continue
            if src in graph[dst]["connections"]:
                continue
            logger.warning(
                "[locations] Missing return edge, mirroring "
                "(operation=_mirror_missing_returns, edge=%s>%s)",
                src,
                dst,
            )
            mirror = {
                "hours": edge["hours"],
                "danger_dc": edge["danger_dc"],
                "awareness_delta": 0,
                "one_way": False,
                "mirrored": True,
            }
            if "minutes" in edge:
                # A minutes edge's return costs the same minutes (v0.23.0 I1); only then, so every
                # other story's mirror is byte-identical.
                mirror["minutes"] = edge["minutes"]
            graph[dst]["connections"][src] = mirror


def load_locations(path: Optional[Path] = None) -> dict[str, dict[str, Any]]:
    """
    Read and validate the location graph.

    Args:
        path: Optional override for the YAML file, used by tests and tools.

    Returns:
        Mapping of location id to validated location spec. Empty only if the
        file is missing or unreadable, which is logged rather than raised --
        an unreadable map must not abort a turn mid-travel.
    """
    source = path or _locations_path()
    if source is None:
        logger.debug(
            "[locations] Story declares no location graph (operation=load_locations)"
        )
        return {}
    try:
        with source.open(encoding="utf-8") as fh:
            data = yamlio.safe_load(fh) or {}
    except (OSError, yaml.YAMLError) as exc:
        logger.error(
            "[locations] Unreadable location graph "
            "(operation=load_locations, path=%s): %s",
            source,
            exc,
        )
        return {}

    raw_locations = data.get("locations")
    if not isinstance(raw_locations, dict):
        logger.error(
            "[locations] No `locations` mapping in file "
            "(operation=load_locations, path=%s)",
            source,
        )
        return {}

    # Pass 1: entries. Edges are resolved afterwards so that a forward
    # reference to a place defined later in the file is legal.
    graph: dict[str, dict[str, Any]] = {}
    for loc_id, raw in raw_locations.items():
        cleaned = _clean_location(str(loc_id), raw)
        if cleaned is not None:
            graph[str(loc_id)] = cleaned

    # Pass 2: edges, now that the full id set is known.
    known_ids = set(graph)
    for loc_id, raw in raw_locations.items():
        if str(loc_id) not in graph:
            continue
        connections = (raw or {}).get("connections") or {}
        if not isinstance(connections, dict):
            logger.error(
                "[locations] `connections` is not a mapping, treating as empty "
                "(operation=load_locations, id=%s)",
                loc_id,
            )
            continue
        for dst, edge_raw in connections.items():
            try:
                edge = _clean_edge(str(loc_id), str(dst), edge_raw, known_ids)
            except ValueError as exc:
                # A malformed `minutes` edge is refused (v0.23.0 §8.1): logged as an error, dropped,
                # and never a raise (this loader never takes a session down).
                logger.error(
                    "[locations] Malformed minutes edge, dropping edge "
                    "(operation=load_locations, edge=%s>%s): %s", loc_id, dst, exc,
                )
                continue
            if edge is not None:
                graph[str(loc_id)]["connections"][str(dst)] = edge

    _mirror_missing_returns(graph)

    # Canon ids come from the SAME document as the graph now, so a missing one
    # is always an error: the story pinned an id its own map does not contain,
    # which is exactly the quest/encounter/schedule breakage the check was
    # written for. (When the engine owned the list, "all five absent" had to be
    # forgiven as "different story"; that ambiguity is gone.)
    missing_canon = [cid for cid in _canon_ids_from(data) if cid not in graph]
    if missing_canon:
        logger.error(
            "[locations] Canon ids absent from the graph "
            "(operation=load_locations, missing=%s)",
            missing_canon,
        )

    edge_count = sum(len(s["connections"]) for s in graph.values())
    logger.info(
        "[locations] Loaded location graph "
        "(operation=load_locations, places=%s, edges=%d)",
        len(graph),
        edge_count,
    )
    return graph


def load_canon_ids(path: Optional[Path] = None) -> tuple[str, ...]:
    """
    Read the ids the active story pins as canon.

    Args:
        path: Optional override for the YAML file, used by tests and tools.

    Returns:
        The graph file's top-level ``canon:`` list. Empty when the story
        declares no graph, the file is unreadable, or it pins none -- the
        engine itself pins no location ids.
    """
    source = path or _locations_path()
    if source is None:
        return ()
    try:
        with source.open(encoding="utf-8") as fh:
            data = yamlio.safe_load(fh) or {}
    except (OSError, yaml.YAMLError) as exc:
        logger.error(
            "[locations] Unreadable location graph "
            "(operation=load_canon_ids, path=%s): %s",
            source,
            exc,
        )
        return ()
    return _canon_ids_from(data)


LOCATIONS: dict[str, dict[str, Any]] = load_locations()

# The ids the active story pins as canon -- see the module docstring. Empty
# for a story that pins none; the engine keeps no id literals of its own.
CANON_IDS: tuple[str, ...] = load_canon_ids()
CANONICAL_LOCATION_IDS = frozenset(CANON_IDS)

# Every place that exists, as opposed to the pinned canon ids above.
LOCATION_IDS = frozenset(LOCATIONS)


def reload_locations(path: Optional[Path] = None) -> dict[str, dict[str, Any]]:
    """
    Re-read the graph in place, keeping the module-level ``LOCATIONS`` object.

    Mutating the existing dict rather than rebinding it matters: several
    modules do ``from engine.game.locations import LOCATIONS`` at import time
    and would otherwise keep a stale reference forever. ``LOCATION_IDS``,
    ``CANON_IDS`` and ``CANONICAL_LOCATION_IDS`` are immutable and REBOUND
    instead; anything holding one across a game swap goes through the module
    attribute (or the RE_EXPORTS table in ``engine/games/caches.py``).

    Args:
        path: Optional override for the YAML file.

    Returns:
        The refreshed ``LOCATIONS`` mapping.
    """
    global CANON_IDS, CANONICAL_LOCATION_IDS, LOCATION_IDS
    fresh = load_locations(path)
    LOCATIONS.clear()
    LOCATIONS.update(fresh)
    CANON_IDS = load_canon_ids(path)
    CANONICAL_LOCATION_IDS = frozenset(CANON_IDS)
    LOCATION_IDS = frozenset(LOCATIONS)
    return LOCATIONS


def get_location(location_id: str) -> Optional[dict[str, Any]]:
    """Return location metadata or None."""
    return LOCATIONS.get(location_id)


def get_edge(from_id: str, to_id: str) -> Optional[dict[str, Any]]:
    """Return travel edge metadata if valid."""
    loc = LOCATIONS.get(from_id)
    if not loc:
        return None
    connections = loc.get("connections", {})
    return connections.get(to_id)


def can_travel(from_id: str, to_id: str) -> bool:
    """Return True if direct edge exists."""
    return get_edge(from_id, to_id) is not None


def evil_multiplier_for(location_id: str) -> float:
    """Return evil tick multiplier for location."""
    loc = LOCATIONS.get(location_id, {})
    return float(loc.get("evil_multiplier", 1.0))


def ring_of(location_id: str) -> int:
    """
    Return the concentric ring a place sits in (0 = deep forest).

    Args:
        location_id: Location id.

    Returns:
        Ring number, or 1 for an unknown id -- the neutral middle of the map
        is a safer guess than either extreme.
    """
    loc = LOCATIONS.get(location_id)
    if loc is None:
        return 1
    return int(loc.get("ring", 1))


def locations_in_ring(ring: int) -> list[str]:
    """Return every location id in a ring, sorted for determinism."""
    return sorted(lid for lid, spec in LOCATIONS.items() if int(spec.get("ring", -1)) == ring)


def neighbours(location_id: str) -> list[str]:
    """Return every id directly reachable from a location, sorted."""
    loc = LOCATIONS.get(location_id)
    if loc is None:
        return []
    return sorted(loc.get("connections", {}))


# ---------------------------------------------------------------------------
# Secret places: the one rule for "does the player know this place exists"
# ---------------------------------------------------------------------------

#: The flag that reveals a ``secret: true`` place without walking there:
#: ``location_known:<id>``, written by the ordinary ``flag`` effect kind from
#: any content that runs effects (a quest hook, a card, a set piece). A flag
#: rather than a new effect kind: it round-trips a save with no schema change,
#: a stage can hand it to the narrator through ``narrative_flags``, and the
#: validator reads its suffix as a location reference
#: (``engine/games/validation.py::location_refs``), so a typo'd id is caught
#: at load exactly as a bad ``at_location`` is. Same shape as foraging's
#: ``hidden_path_found:<id>``.
KNOWN_FLAG_PREFIX = "location_known:"


def is_known(state: Any, location_id: str) -> bool:
    """
    Whether the player may know that a place EXISTS.

    THE ONE PREDICATE. ``secret: true`` used to be a promise only the map
    kept: ``codex_places`` withheld the place and its roads while
    ``intents._travel`` offered it by name from the raw graph. Every consumer
    that names a place to the player or the model -- the travel enum, the map
    payload, the resume choices -- asks this, so they cannot disagree again.

    Known is any of: the place is not secret (or not in the graph -- an id the
    graph does not hold is nobody's secret); the player is standing in it; the
    quest engine's visited ledger has it; ``location_known:<id>`` is set; its
    ``known_when:`` condition holds; or a discovered hidden path ends there.
    Known is NOT "discovered": a revealed place the player has not walked to
    is drawn greyed, like any other.

    ``known_when`` is DERIVED, never stored: asked afresh each time, so a save
    made before the content that reveals the place (a v0.12 save already on
    THE LONG CON's cold-room stage, which never ran a v0.13 ``on_enter``)
    knows it the moment the condition holds.

    ``state`` None (a codex opened with no session) knows no secret place:
    nobody has found it, and a sessionless map is the first thing a new player
    sees (v0.26.0, spec §16.3).

    Args:
        state: Game state, or None.
        location_id: Location id.

    Returns:
        True when the place may be offered, drawn or named.
    """
    row = LOCATIONS.get(str(location_id))
    if not row or not row.get("secret"):
        return True
    if state is None:
        return False
    loc = str(location_id)
    if str(getattr(state, "location_id", "") or "") == loc:
        return True
    flags = getattr(state, "flags", None) or {}
    if flags.get(f"{KNOWN_FLAG_PREFIX}{loc}"):
        return True
    # Read, never create: quests.py::_meta would write the block, and asking
    # what the player knows must not move state.
    meta = (getattr(state, "quests", None) or {}).get("_meta") or {}
    if loc in {str(v) for v in (meta.get("visited") or [])}:
        return True
    known_when = row.get("known_when")
    if known_when is not None:
        from engine.game.quests import evaluate_condition

        if evaluate_condition(state, known_when):
            return True
    try:
        from engine.game import foraging

        for path in foraging.discovered_paths(state):
            if loc in (str(path.get("from_id") or ""), str(path.get("leads_to") or "")):
                return True
    except Exception as exc:  # noqa: BLE001 -- no paths is not an error
        logger.debug("[locations] No hidden paths for is_known: %s", exc)
    return False


# ---------------------------------------------------------------------------
# Gated roads: the one rule for "may this player take this road now"
# ---------------------------------------------------------------------------

#: The engine's words for a gated road whose failing clause names no sentence and whose edge gives
#: no ``refusal:`` (v0.28.0 E1).
ROAD_CLOSED = "That road is closed to you."


def road_refusal(state: Any, from_id: str, to_id: str) -> str:
    """
    Why the road ``from_id`` -> ``to_id`` is closed to this player, or "" when it is open.

    THE ONE READER for a gated road (v0.28.0 E1): the travel enum, ``GameEngine.move_to``, the map
    and the resume roads all ask it, so they cannot disagree. ``""`` when the edge declares no
    ``requires:``, when ``state`` is None (a sessionless map shows no closures, as it shows no
    secrets), or when the condition holds. Otherwise the ``refusals:`` sentence of the first failing
    ``id``'d top-level clause in authored order (the reading ``endings`` gives ``lock_reasons``),
    else the edge's ``refusal:``, else ``ROAD_CLOSED``. Pure: reads state and draws nothing; it writes
    nothing but the empty ``_meta`` block ``quests._meta`` creates when a gate reads ``event_seen``,
    ``days_since_event`` or ``visited`` (the recorded rule-3 row in CLAUDE.md's deferred list).

    A gate is a ROAD's; a secret is a PLACE's (``is_known``). It gates that direction only: the
    reverse edge is its own row, and a return the loader mirrors (``_mirror_missing_returns``)
    carries no ``requires``. A discovered hidden path (``foraging.shortcut_targets``) is not an edge
    and is a way round: the callers offer and walk it whatever this says.
    """
    if state is None:
        return ""
    edge = get_edge(str(from_id), str(to_id)) or {}
    requires = edge.get("requires")
    if requires is None:
        return ""
    from engine.game.quests import evaluate_condition

    if evaluate_condition(state, requires):
        return ""
    if isinstance(requires, list):
        clauses = requires
    elif isinstance(requires, dict) and "all" in requires:
        clauses = requires.get("all")
    else:
        clauses = [requires]
    if not isinstance(clauses, list):
        clauses = [clauses]
    refusals = edge.get("refusals") or {}
    for clause in clauses:
        if isinstance(clause, dict) and clause.get("id") and not evaluate_condition(state, clause):
            text = str(refusals.get(str(clause["id"])) or "").strip()
            if text:
                return text
            break
    return str(edge.get("refusal") or "").strip() or ROAD_CLOSED
