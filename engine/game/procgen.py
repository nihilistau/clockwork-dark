"""
Procgen — seeded village and margin for whichever story is running.

The flagship's answers used to be welded in here and all of them are gone:

    the entry location   ``location_id="forest_clearing"`` was a Python default,
                         so ``entry.location_id`` in every game.yaml was
                         validated, published over /api/games and consumed by
                         nothing. A new run in any other story began on a
                         location id its map does not contain -- today that
                         would be mortal_threshold, the_grid and test_bedroom,
                         none of which is forest_clearing.

    the template path    ``data/procgen_templates/edgewood.yaml`` was the
                         string-literal fallback for ``paths.procgen_templates``,
                         so a story whose config lost that key silently
                         generated Edgewood.

    the placement ids    procedural villagers stood in ``edgewood_square``,
                         forage nodes and the barrow in ``forest_clearing``,
                         and hidden paths led to three ids of the flagship's
                         margin -- all Python literals, so a story with no
                         templates still generated a small invisible Edgewood
                         (six forage nodes, two hidden paths and a barrow, on
                         ids its own map does not contain).

Everything now comes from the active manifest and its declared template file.
A story with no ``paths.procgen_templates`` generates NOTHING, which is an
answer, and the last-resort entry location is the first id in the loaded
graph rather than any story's name.

Version: v0.3.0 [2026-08-13]
"""

from __future__ import annotations

import logging
import random
import secrets
from pathlib import Path
from typing import Any, Optional

from engine import yamlio
from engine.config import get_config
from engine.game.rng import PROCGEN, stable_rng
from engine.game.state import GameState, InventoryItem, ProcgenResult
from engine.world import premises as premises_module

logger = logging.getLogger(__name__)

_ROOT = Path(__file__).resolve().parents[2]
_TEMPLATE_CACHE: Optional[dict[str, Any]] = None


def _templates_path() -> Optional[Path]:
    """
    The running story's procgen templates, or None when it declares none.

    ``get_config()`` resolves ``paths.*`` through the active manifest itself
    now, so the manifest read this function used to do by hand is gone -- and
    so is ``_FALLBACK_TEMPLATES``, which named Edgewood's file and meant a story
    with no templates of its own generated an Edgewood.
    """
    rel = str(get_config().get("paths.procgen_templates", "") or "").strip()
    return (_ROOT / rel) if rel else None


def load_templates() -> dict[str, Any]:
    """
    Load and cache the running story's procgen templates.

    The cache is read once and the answer returned from a local: a config
    reset nulls ``_TEMPLATE_CACHE`` without a lock, so a second read could
    see None (``tests/test_cache_reset_race.py``).
    """
    global _TEMPLATE_CACHE
    cached = _TEMPLATE_CACHE
    if cached is not None:
        return cached

    path = _templates_path()
    if path is None:
        logger.debug("[procgen] Story declares no templates (operation=load_templates)")
        templates: dict[str, Any] = {}
    elif not path.exists():
        logger.warning(
            "[procgen] Templates missing (operation=load_templates, path=%s)", path
        )
        templates = {}
    else:
        with path.open(encoding="utf-8") as fh:
            templates = yamlio.safe_load(fh) or {}
    _TEMPLATE_CACHE = templates
    return templates


def _pick_unique(rng: random.Random, pool: list[Any], count: int) -> list[Any]:
    """Sample up to count unique items from pool."""
    if count <= 0 or not pool:
        return []
    count = min(count, len(pool))
    return rng.sample(pool, count)


def _build_procedural_npcs(
    rng: random.Random,
    templates: dict[str, Any],
    count: int,
) -> list[dict[str, Any]]:
    """Generate procedural villagers with deterministic ids."""
    given = templates.get("name_given", [])
    family = templates.get("name_family", [])
    roles = templates.get("villager_roles", ["villager"])
    traits = templates.get("trait_pool", [])

    if not given or not family:
        # The graceful-degradation path for a missing template used to walk
        # straight into rng.choice([]) -> IndexError.
        #
        # DEBUG, not WARNING. A story with no `procgen_templates` has no
        # procedural villagers BY DESIGN -- The Wicked Garden's fourteen
        # locations are authored and its cast is nine named fae -- so this fired
        # on every new run of every story but the flagship, reporting an
        # authoring decision as a fault. Once the engine stopped defaulting the
        # path to Edgewood's templates, "no name pools" became the ordinary
        # answer rather than a broken install.
        logger.debug(
            "[procgen] Story declares no name pools (operation=_build_procedural_npcs); "
            "no procedural villagers"
        )
        return []

    npcs: list[dict[str, Any]] = []
    used_names: set[str] = set()
    for idx in range(count):
        for attempt in range(20):
            name = f"{rng.choice(given)} {rng.choice(family)}"
            if name not in used_names:
                used_names.add(name)
                break
        else:
            # 20 consecutive collisions: fall back to a guaranteed-unique name
            # rather than silently emitting a duplicate, which the old loop did
            # because it had no else clause.
            name = f"{rng.choice(given)} {rng.choice(family)} the {idx + 1}"
            used_names.add(name)
        role = rng.choice(roles)
        npc_traits = _pick_unique(rng, traits, 2)
        npcs.append(
            {
                "id": f"npc_villager_{idx + 1}",
                "name": name,
                "role": role,
                # Where the story's template says villagers stand. This was
                # the literal "edgewood_square" -- the engine placing every
                # story's crowd in the flagship's village.
                "location_id": str(templates.get("village_location", "")),
                "traits": npc_traits,
                "canon": False,
            }
        )
    return npcs


def _build_procedural_buildings(
    rng: random.Random,
    templates: dict[str, Any],
    count: int,
) -> list[dict[str, Any]]:
    """Generate procedural village buildings."""
    types = templates.get("building_types", [])
    picked = _pick_unique(rng, types, count)
    buildings: list[dict[str, Any]] = []
    for idx, entry in enumerate(picked):
        prefix = str(entry.get("prefix", "")).strip()
        suffix = str(entry.get("suffix", "Building"))
        name = f"{prefix} {suffix}".strip() if prefix else suffix
        btype = str(entry.get("type", "civic"))
        buildings.append(
            {
                "id": f"building_proc_{idx + 1}",
                "name": name,
                "type": btype,
                "location_id": str(templates.get("village_location", "")),
                "canon": False,
            }
        )
    return buildings


def _build_forest(rng: random.Random, templates: dict[str, Any]) -> dict[str, Any]:
    """
    Generate margin features -- forage nodes, hidden paths, an optional barrow.

    Every id and placement here is TEMPLATE content. The old body carried the
    flagship's answers as code defaults ("forest_clearing", three margin ids,
    "barrow_dungeon", "Hollow Hill"), so a story with no template still grew a
    small invisible Edgewood at ids its own map does not contain. A template
    that omits a pool now generates none of that feature.
    """
    counts = templates.get("counts", {})
    margin = str(templates.get("margin_location", ""))
    resources = templates.get("forage_resources", [])
    path_labels = templates.get("hidden_path_labels", [])
    path_targets = templates.get("hidden_path_targets", [])
    barrow_id = str(templates.get("barrow_id", ""))
    barrow_names = templates.get("barrow_names", [])

    forage_nodes = []
    if resources:
        for idx in range(int(counts.get("forage_nodes", 0))):
            forage_nodes.append(
                {
                    "id": f"forage_{idx + 1}",
                    "resource": rng.choice(resources),
                    "dc": rng.randint(6, 14),
                    "location_id": margin,
                }
            )

    # PLACEMENTS: path N may be pinned by the Nth row of
    # `hidden_path_placements` -- `{from, leads_to, labels}`, each optional --
    # instead of drawn from the pools. A city's secret way in starts in a
    # particular street (a drainpipe in Wickmarket, a grating in the Snuffs),
    # where the round-robin deal in engine/game/foraging.py::path_home would
    # put it wherever the alphabet fell. A pinned row replaces WHICH pool a
    # draw is taken from, never how many draws there are, and `from_id` is
    # written only when pinned, so a template that declares no placements
    # (the flagship's) generates exactly the paths it always did.
    placements = templates.get("hidden_path_placements") or []
    hidden_paths = []
    for idx in range(int(counts.get("hidden_paths", 0))):
        pin = placements[idx] if idx < len(placements) and isinstance(placements[idx], dict) else {}
        labels = [str(x) for x in (pin.get("labels") or [])] or path_labels
        targets = [str(pin["leads_to"])] if pin.get("leads_to") else path_targets
        if not labels or not targets:
            continue
        path = {
            "id": f"hidden_path_{idx + 1}",
            "label": rng.choice(labels),
            "leads_to": rng.choice(targets),
            "dc": rng.randint(10, 16),
        }
        if pin.get("from"):
            path["from_id"] = str(pin["from"])
        hidden_paths.append(path)

    barrow: dict[str, Any] = {}
    if barrow_id and barrow_names:
        barrow = {
            "id": barrow_id,
            "name": rng.choice(barrow_names),
            "optional": True,
            "dc": rng.randint(12, 16),
            "location_id": margin,
        }

    return {
        "forage_nodes": forage_nodes,
        "hidden_paths": hidden_paths,
        "barrow_dungeon": barrow,
    }


def _build_festival(rng: random.Random, templates: dict[str, Any]) -> dict[str, Any]:
    """Pick one seasonal festival. Empty when the story declares no pool."""
    names = templates.get("festival_names", [])
    seasons = templates.get("festival_seasons", [])
    if not names or not seasons:
        return {}
    return {
        "name": rng.choice(names),
        "season": rng.choice(seasons),
        "day_offset": rng.randint(14, 56),
    }


def generate_world(seed: int) -> ProcgenResult:
    """
    Generate a full procgen snapshot for the given seed.

    Args:
        seed: Deterministic RNG seed.

    Returns:
        ProcgenResult with NPCs, buildings, forest, and festival data.
    """
    templates = load_templates()
    # The named-stream discipline (AGENTS.md rule 4), in its pre-state form.
    # World generation runs BEFORE a GameState exists, so there is no
    # ``world_rng(state, ...)`` to draw on; ``stable_rng`` is the sanctioned
    # seed-only construction, and naming the PROCGEN stream means a draw added
    # to any other system cannot reshuffle every village ever generated from a
    # recorded seed. A bare ``random.Random(seed)`` sat here before -- the one
    # generator in the engine outside rng.py's discipline.
    rng = stable_rng(seed, PROCGEN)
    counts = templates.get("counts", {})

    canon_npcs = [
        {**npc, "canon": True}
        for npc in templates.get("canon_npcs", [])
    ]
    proc_npc_count = int(counts.get("procedural_npcs", 0))
    procedural_npcs = _build_procedural_npcs(rng, templates, proc_npc_count)
    npcs = canon_npcs + procedural_npcs

    canon_buildings = [
        {**b, "canon": True}
        for b in templates.get("canon_buildings", [])
    ]
    # Vary the count so village size differs by seed too, not just contents.
    target_buildings = int(counts.get("buildings", 0)) + rng.randint(-2, 4)
    proc_building_count = max(0, target_buildings - len(canon_buildings))
    procedural_buildings = _build_procedural_buildings(
        rng,
        templates,
        proc_building_count,
    )
    buildings = canon_buildings + procedural_buildings

    murals = templates.get("mural_fragments", [])
    shrine_mural = rng.choice(murals) if murals else ""
    bakery_job_day = int(templates.get("bakery_job_day", 3))

    # AFTER every PROCGEN draw and on its own stream, so a story that declares
    # premises still generates the village it did without them, and one that
    # does not (the flagship) draws nothing extra at all.
    premises, household = premises_module.generate(seed)
    npcs = npcs + household

    result = ProcgenResult(
        seed=seed,
        npcs=npcs,
        buildings=buildings,
        forest=_build_forest(rng, templates),
        festival=_build_festival(rng, templates),
        shrine_mural=shrine_mural,
        bakery_job_day=bakery_job_day,
        premises=premises,
    )

    logger.info(
        "[procgen] World generated (operation=generate_world, seed=%s, npcs=%s, buildings=%s)",
        seed,
        len(npcs),
        len(buildings),
    )
    return result


def npcs_at_location(procgen: ProcgenResult, location_id: str) -> list[dict[str, Any]]:
    """Return NPCs assigned to a location."""
    return [n for n in procgen.npcs if n.get("location_id") == location_id]


def npc_by_id(procgen: ProcgenResult, npc_id: str) -> Optional[dict[str, Any]]:
    """Lookup NPC by canonical id."""
    for npc in procgen.npcs:
        if npc.get("id") == npc_id:
            return npc
    return None


def populate_state(state: GameState, seed: Optional[int] = None) -> ProcgenResult:
    """
    Attach procgen data to an existing GameState.

    Args:
        state: Mutable game state.
        seed: Optional seed; random if omitted.

    Returns:
        Generated ProcgenResult attached to state.
    """
    effective_seed = seed if seed is not None else secrets.randbelow(2**31 - 1)
    procgen = generate_world(effective_seed)
    state.procgen = procgen
    # Seed every runtime RNG stream from the same number that built the world.
    # Without this, rng_seed stayed at its 0 default, so schedules, dice and
    # encounters drew an identical sequence in every session ever played --
    # regardless of the seed the player chose.
    state.rng_seed = effective_seed
    return procgen


def entry_location_id() -> str:
    """
    Where a new run starts, taken from the active story's manifest.

    A build with no readable manifest falls back to the FIRST location in the
    loaded graph (file order -- the author put it first for a reason), then to
    an empty id. The engine used to answer ``forest_clearing`` here, which was
    one story's forest handed to every story that could not say otherwise.
    """
    declared = ""
    try:
        from engine.games.registry import entry_location

        declared = entry_location("")
    except Exception as exc:  # noqa: BLE001 -- never block a new game on this
        logger.debug(
            "[procgen] Manifest entry unavailable (operation=entry_location_id): %s", exc
        )
    if declared:
        return declared
    try:
        from engine.game.locations import LOCATIONS

        if LOCATIONS:
            return next(iter(LOCATIONS))
    except Exception as exc:  # noqa: BLE001 -- same rule as above
        logger.debug(
            "[procgen] Location graph unavailable (operation=entry_location_id): %s",
            exc,
        )
    return ""


def new_game_state(
    *,
    player_name: str = "Traveler",
    archetype: Optional[str] = None,
    seed: Optional[int] = None,
    location_id: Optional[str] = None,
    creation: Optional[dict[str, Any]] = None,
) -> GameState:
    """
    Create a new session with procgen-populated world.

    Args:
        player_name: Player display name.
        archetype: Starting archetype id. None means "ask the active manifest",
            which may legitimately answer "this story has none" -- the old
            ``"wayfarer"`` default was the third and last place the flagship's
            answer was hardcoded into the new-game path.
        seed: Optional deterministic seed.
        location_id: Starting location. None means "ask the active manifest",
            which is now the only correct answer -- the old ``forest_clearing``
            default started every story in Edgewood.
        creation: The player-creation payload (v0.22.0 spec §3.2), for a
            story declaring ``paths.social``; None there means every default.
            A story without the key takes none.

    Returns:
        Fresh GameState ready for play.

    Raises:
        ValueError: ``creation`` given to a story with no creation form, or
            refused by it (``engine.social.creation.CreationError``).
    """
    from engine.session import default_archetype
    from engine import social

    chosen = default_archetype() if archetype is None else archetype
    if social.declared():
        # One identity (v0.22.0 T27): the creation form's `name` is the
        # player's, seeded from `player_name` when the payload names none.
        social.boot()
        from engine.social import creation as social_creation

        creation = social_creation.seeded_name(creation or {}, player_name)
        player_name = social_creation.name_of(creation) or player_name
    state = GameState(
        player_name=player_name,
        archetype=chosen,
        location_id=location_id or entry_location_id(),
        **_story_start(),
    )
    # The story's own opening arc(s), not the flagship's `quiet_life`.
    from engine.game.quests import seed_default_arcs

    seed_default_arcs(state)
    apply_archetype(state, chosen)
    populate_state(state, seed=seed)
    # READ RECEIPTS (v0.22.0, spec §3.2): the player's profile, after the
    # seed is set (its seeded defaults read it). `engine.social` itself reads
    # only config; its submodules load only for a story declaring the key.
    if social.declared():
        social.boot()
        from engine.social import creation as social_creation

        social_creation.apply(state, creation or {})
    elif creation is not None:
        raise ValueError("this story has no creation form")
    return state


def _story_start() -> dict[str, Any]:
    """
    The world clock a story's new run is born at, as GameState's keyword:
    READ RECEIPTS' 19:00 on day 1 (v0.22.0 spec §15.4, its `creation.yaml`
    `start_hour`), and a story's declared `entry.start_hour` (v0.29.0 E1),
    likewise a birth. A birth, not a passage of time -- no hour is advanced,
    so nothing ticks. Empty for every story that declares neither, which
    keep the dataclass default (08:00) and stay byte-identical.
    """
    from engine import social

    if not social.declared():
        from engine.games.registry import entry_start_hour

        hour = entry_start_hour()
        return {} if hour is None else {"world_clock_hours": float(hour)}
    social.boot()
    from engine.social import creation as social_creation

    hours = social_creation.start_hours()
    return {} if hours is None else {"world_clock_hours": hours}


def apply_archetype(state: GameState, archetype: str) -> dict[str, Any]:
    """
    Stamp an archetype's stats and starting kit onto a fresh character.

    Until this ran, ``archetype`` was generated, serialized and read by nothing
    but a display line in the prompt -- every character in the game was
    mechanically identical, and the start screen was a cosmetic choice.

    Args:
        state: Fresh game state.
        archetype: Archetype id; unknown ids fall back to the configured default.

    Returns:
        The archetype entry that was applied.
    """
    from engine.game.checks import load_archetypes

    # No archetype is a legitimate answer, not a missing one.
    #
    # A story where the player is simply a person who walked in declares
    # `archetypes: []`, and creation offers a name rather than a build. Falling
    # back here would stamp that run with another story's noun -- and it did:
    # the manifest and the session store both honoured the empty list, and this
    # function quietly reinstated "wayfarer" at the end of the chain. A default
    # with three homes only has to be missed in one of them.
    if not archetype:
        return {}

    spec = load_archetypes()
    entries = spec.get("archetypes", {}) or {}
    entry = entries.get(archetype)
    if entry is None:
        # The story's own rules file names its default; the engine no longer
        # supplies one (the literal here was "wayfarer" -- the flagship's).
        fallback = str(spec.get("default", ""))
        entry = entries.get(fallback, {})
        if entry:
            logger.info(
                "[procgen] Unknown archetype, using default "
                "(operation=apply_archetype, wanted=%s, used=%s)",
                archetype,
                fallback,
            )
            state.archetype = fallback

    # DELIBERATELY DIRECT, not routed through effects.apply_effect: these lines
    # BUILD a new character's starting state before any turn exists. There is
    # no live state to protect, no receipt anyone could read, and the deltas
    # the effect writer applies would be clamped against defaults this very
    # code is in the middle of replacing. The single-writer rule governs
    # mutation of a running game; construction is the one sanctioned exception,
    # and the guard test whitelists this file for exactly that reason.
    for stat, value in (entry.get("stats") or {}).items():
        if hasattr(state.stats, stat):
            setattr(state.stats, stat, int(value))

    if "start_gold" in entry:
        state.stats.gold = int(entry["start_gold"])

    for raw in entry.get("starting_items") or []:
        if not isinstance(raw, dict) or not raw.get("id"):
            continue
        state.inventory.append(
            InventoryItem(
                id=str(raw["id"]),
                name=str(raw.get("name", raw["id"])),
                qty=int(raw.get("qty", 1)),
                tags=list(raw.get("tags", [])),
            )
        )

    return entry