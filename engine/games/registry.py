"""
Game Registry
=============

Discover the games on disk, validate one, activate it.

    discover()          scan games/*/game.yaml
    validate(manifest)  every declared path must exist -- returns problems
    activate(slug)      merge paths and settings over config, invalidate caches
    active()            the manifest currently in force
    entry_location()    where a new run starts, without activating anything
    entry_start_hour()  the hour it starts at, when the story declares one (v0.29.0 E1)
    reset_all_caches()  re-exported; the public form of "reload everything"

WHY VALIDATION IS A HARD GATE AT ACTIVATION: every content loader in this
engine is deliberately forgiving. A missing quest directory logs a warning and
yields no quests; an unreadable location graph logs and yields an empty map.
That is right for a running turn and wrong for a launch -- a manifest with a
typo in ``paths.locations`` would boot into a game with no world at all and no
error anywhere near the cause. So the paths are checked once, up front, and a
game with a broken manifest refuses to activate.

WHY THE DEFAULT GAME CHANGES NOTHING: ``games/clockwork-dark/game.yaml``
declares exactly the paths the engine used to hardcode, and nothing else does.
``config/default.yaml`` ships its ``paths:`` block empty of story content now,
and ``engine/config.py`` resolves an empty ``paths.*`` through the manifest of
whatever story ``resolve_slug()`` names -- so a process that has activated
nothing already reads the default game's paths, and activating it changes
nothing. That is the point: the flagship shipping as a game must not move a
single content file, and no story may read another's.

Selection precedence, first hit wins:

    explicit argument       registry.activate("tide-and-bell")
    CLOCKWORK_GAME          environment variable
    config game.default     config/default.yaml

Version: v0.2.0 [2026-08-08]
"""

from __future__ import annotations

import logging
import os
import threading
from pathlib import Path
from typing import Any, Optional

from engine.config import get_config, project_root, set_overlay
from engine.games import ENGINE_VERSION
from engine.games.caches import registered_caches, reset_all_caches
from engine.games.manifest import (
    MANIFEST_FILENAME,
    OUTPUT_PATH_KEYS,
    GameManifest,
    ManifestError,
    is_valid_slug,
    satisfies,
    ui_panel_problems,
)
from engine.locks import renew_after_fork

logger = logging.getLogger(__name__)

GAMES_DIRNAME = "games"
DEFAULT_SLUG = "clockwork-dark"
GAME_ENV_VAR = "CLOCKWORK_GAME"

# Activation mutates process-global config and a dozen module caches. The scene
# server is threaded, so a second activation racing the first would interleave
# "config repointed" with "caches still warm" -- exactly the stale-content bug
# this package exists to prevent. Second in the engine's lock order
# (engine/locks.py): activation holds it across set_overlay and the whole
# cache-reset walk, whose locks all come after it.
_lock = threading.RLock()
renew_after_fork(globals(), _lock=threading.RLock)

_active: Optional[GameManifest] = None


class ActivationError(RuntimeError):
    """A game exists but cannot be activated. Carries every reason at once."""

    def __init__(self, slug: str, problems: list[str]) -> None:
        self.slug = slug
        self.problems = list(problems)
        detail = "; ".join(self.problems) or "unknown"
        super().__init__(f"Cannot activate game {slug!r}: {detail}")


def games_root() -> Path:
    """Directory holding one subdirectory per game."""
    return project_root() / GAMES_DIRNAME


# ---------------------------------------------------------------------------
# discovery
# ---------------------------------------------------------------------------


def discover() -> dict[str, GameManifest]:
    """
    Find every game on disk.

    Returns:
        Mapping of slug to manifest, sorted by slug. A directory whose
        manifest will not parse is logged and skipped rather than raising --
        one broken game must not hide the working ones from the picker.
    """
    from engine.games import manifest as manifest_module

    root = games_root()
    found: dict[str, GameManifest] = {}
    if not root.is_dir():
        logger.warning("[games] No games directory (operation=discover, path=%s)", root)
        return found

    for child in sorted(root.iterdir()):
        if not child.is_dir():
            continue
        path = child / MANIFEST_FILENAME
        if not path.is_file():
            continue
        if not is_valid_slug(child.name):
            logger.warning(
                "[games] Skipping game with an unusable slug "
                "(operation=discover, slug=%s)",
                child.name,
            )
            continue
        try:
            found[child.name] = manifest_module.load(path)
        except ManifestError as exc:
            logger.warning("[games] Skipping unloadable game (operation=discover): %s", exc)

    logger.info(
        "[games] Discovered games (operation=discover, count=%d, slugs=%s)",
        len(found),
        sorted(found),
    )
    return found


def get(slug: str) -> Optional[GameManifest]:
    """
    Load one manifest by slug, or None if there is no such game.

    A slug that is not one (``is_valid_slug``) is no game: on Windows
    ``C:\\...\\games\\x`` joined as an absolute path, so ``/api/games/<slug>``
    read any directory's ``game.yaml`` (v0.20.0 T2, review finding 4).
    """
    if not is_valid_slug(slug):
        return None
    path = games_root() / str(slug) / MANIFEST_FILENAME
    if not path.is_file():
        return None
    from engine.games import manifest as manifest_module

    try:
        return manifest_module.load(path)
    except ManifestError as exc:
        logger.warning("[games] Manifest will not load (operation=get, slug=%s): %s", slug, exc)
        return None


# ---------------------------------------------------------------------------
# validation
# ---------------------------------------------------------------------------


def validate(manifest: GameManifest) -> list[str]:
    """
    Check a manifest against this engine and this filesystem.

    Args:
        manifest: The manifest to check.

    Returns:
        A list of human-readable problems, empty when the game is sound.
        Every problem is collected -- a manifest with four missing files
        should say so once, not across four launch attempts.
    """
    problems: list[str] = []

    if not is_valid_slug(manifest.slug):
        problems.append(f"slug {manifest.slug!r} is not a usable directory name")

    if not manifest.title.strip():
        problems.append("title is empty")

    if not satisfies(ENGINE_VERSION, manifest.engine_requires):
        problems.append(
            f"engine {ENGINE_VERSION} does not satisfy "
            f"engine_requires {manifest.engine_requires!r}"
        )

    if not manifest.paths:
        problems.append("declares no paths, so it cannot differ from the engine defaults")

    # A retired key (`saves`, v0.20.0) is not checked at all: the engine reads
    # nothing from it, and refusing it here would make a story that still
    # declares it unplayable. It gets an advisory instead
    # (`engine/games/validation.py`, the doctor).
    for key, value in sorted(manifest.live_paths().items()):
        if not str(value).strip():
            problems.append(f"paths.{key} is empty")
            continue
        resolved = manifest.resolve(value)
        if key in OUTPUT_PATH_KEYS:
            if not resolved.parent.is_dir():
                problems.append(
                    f"paths.{key} -> {value} lives in a directory that does not exist"
                )
        elif not resolved.exists():
            problems.append(f"paths.{key} -> {value} does not exist")

    if not manifest.entry_location:
        problems.append("entry.location_id is missing, so a new run has nowhere to start")

    # Archetypes: a story may legitimately have none.
    #
    # Character classes are ONE story's idea. A story where the player is simply
    # a person who walked in has nothing to pick from, and creation offers a
    # name rather than a build. Demanding a non-empty list would force such a
    # story to invent a class it does not use -- which is the flagship's shape
    # asserted as a rule, exactly what this layer exists to stop.
    #
    # The distinction is DECLARED-EMPTY versus ABSENT. Writing `archetypes: []`
    # is an author saying "none"; omitting the key is an author who has not said,
    # and that still falls back to the engine default, which for a story that
    # meant to offer classes is a bug worth reporting.
    entry = manifest.entry or {}
    if "archetypes" not in entry:
        problems.append(
            "entry.archetypes is not declared; say `archetypes: []` if this "
            "story has no character classes, or list the ids it offers"
        )

    # A settings key outside the allowlist is a HARD problem, not a silent
    # drop. A story author who believes they moved the clock and did not would
    # debug the clock; a refusal at activation points at the manifest line.
    for key, reason in manifest.refused_settings().items():
        problems.append(f"settings.{key} is not honoured: {reason}")

    # Death rules (v0.17). The loader reads death.yaml only when the player
    # first reaches hp 0, and raises there on a malformed `terminal` -- on the
    # turn they die. The same check runs here, so a story whose death rules
    # would raise is refused at activation instead.
    problems.extend(_death_rules_problems(manifest))

    raw_summary = manifest.extras.get("save_summary")
    if raw_summary is not None and not isinstance(raw_summary, (list, tuple, str)):
        problems.append("save_summary must be a list of declared value names")

    problems.extend(ui_panel_problems(manifest)[0])

    if problems:
        logger.warning(
            "[games] Manifest failed validation (operation=validate, slug=%s, problems=%d)",
            manifest.slug,
            len(problems),
        )
    return problems


def _death_rules_problems(manifest: GameManifest) -> list[str]:
    """``death.yaml`` inside ``paths.rules``, checked as its loader checks it."""
    rules = str(manifest.paths.get("rules") or "").strip()
    if not rules:
        return []
    path = manifest.resolve(rules) / "death.yaml"
    if not path.is_file():
        return []
    from engine.game.encounter import death_file_problem

    endings = str(manifest.paths.get("endings") or "").strip()
    problem = death_file_problem(path, manifest.resolve(endings) if endings else None)
    return [f"paths.rules -> death.yaml: {problem}"] if problem else []


# ---------------------------------------------------------------------------
# activation
# ---------------------------------------------------------------------------


def resolve_slug(explicit: Optional[str] = None) -> str:
    """
    Decide which game to run.

    Args:
        explicit: A slug from the command line, or None.

    Returns:
        The chosen slug: the argument, else ``CLOCKWORK_GAME``, else
        ``game.default`` from config, else ``clockwork-dark``.
    """
    if explicit and str(explicit).strip():
        return str(explicit).strip()
    from_env = os.environ.get(GAME_ENV_VAR, "").strip()
    if from_env:
        return from_env
    return str(get_config().get("game.default", DEFAULT_SLUG) or DEFAULT_SLUG)


def activate(slug: Optional[str] = None) -> GameManifest:
    """
    Make a game the active one.

    Installs the manifest's ``paths`` as the top config layer, then invalidates
    every content cache built from the previous paths. Activation is atomic
    from a caller's point of view: a manifest that fails validation raises
    before anything is repointed, so a failed swap leaves the previous game
    running rather than a half-loaded hybrid of the two.

    Args:
        slug: Game to activate, or None to use ``resolve_slug()``.

    Returns:
        The activated manifest.

    Raises:
        ActivationError: No such game, or the manifest failed validation.
    """
    global _active

    with _lock:
        chosen = resolve_slug(slug)
        manifest = get(chosen)
        if manifest is None:
            available = sorted(discover())
            raise ActivationError(
                chosen, [f"no games/{chosen}/{MANIFEST_FILENAME}; available: {available}"]
            )

        problems = validate(manifest)
        if problems:
            raise ActivationError(chosen, problems)

        # set_overlay() calls reset_config(), which calls reset_all_caches().
        # One call site, so there is no ordering to get wrong.
        set_overlay(manifest.config_overlay())
        _active = manifest

        logger.info(
            "[games] Game activated (operation=activate, slug=%s, title=%s, "
            "version=%s, paths=%d, settings=%d, caches=%d)",
            manifest.slug,
            manifest.title,
            manifest.version,
            len(manifest.paths),
            len(manifest.allowed_settings()),
            len(registered_caches()),
        )
        return manifest


def deactivate() -> None:
    """
    Drop the active game and its config overlay.

    Leaves the engine on ``config/default.yaml``, whose ``paths:`` block names
    no story's content -- so content then resolves through the manifest of the
    story ``resolve_slug()`` picks, which is the default game. Tests use this to
    get back to the baseline.
    """
    global _active
    with _lock:
        _active = None
        set_overlay(None)
        logger.info("[games] Game deactivated (operation=deactivate)")


def active() -> GameManifest:
    """
    The manifest currently in force, activating the default game if needed.

    Callers that must not trigger activation as a side effect should use
    ``active_slug()`` or ``peek()`` instead.

    Returns:
        The active manifest.

    Raises:
        ActivationError: Nothing is active and the default game will not load.
    """
    manifest = _active
    if manifest is not None:
        return manifest
    # Double-checked (v0.20.0): two first callers used to activate twice, the
    # second re-running the whole cache reset under the first's feet.
    with _lock:
        return _active if _active is not None else activate()


def peek() -> Optional[GameManifest]:
    """The active manifest, or None. Never activates anything."""
    return _active


def active_slug() -> str:
    """
    Slug of the active game, without forcing activation.

    This is what the save namespace is built from, and ``saves_root()`` is
    called on paths where an implicit YAML load and a dozen cache resets would
    be a genuinely surprising side effect. So it answers from the resolution
    rules instead: an unactivated process is, by definition, running whatever
    ``resolve_slug()`` would pick.
    """
    if _active is not None:
        return _active.slug
    return resolve_slug()


def entry_manifest() -> Optional[GameManifest]:
    """
    The manifest a new run should be built from, WITHOUT activating anything.

    ``active()`` would activate the default game as a side effect, which means
    repointing config and clearing a dozen caches -- far too much to happen
    because somebody asked where a character starts. So: the activated manifest
    if there is one, else the one ``resolve_slug()`` names, read straight off
    disk. Returns None when that manifest will not load, and every caller is
    expected to have a default for that case.
    """
    manifest = peek()
    if manifest is not None:
        return manifest
    return get(resolve_slug())


def entry_location(default: str = "") -> str:
    """
    Location id a new run starts in.

    Fixes the third copy of the flagship's answer: ``engine/game/procgen.py``
    carried ``location_id="forest_clearing"`` as a Python default, so
    ``entry.location_id`` was validated and published over ``/api/games`` and
    then consumed by nothing -- a new run in any story began in Edgewood's
    forest clearing, an id that no other story's map contains (the Garden
    starts at mortal_threshold, NEON CITY at the_grid, dev-story at
    test_bedroom).

    Args:
        default: Returned when no manifest is readable or it declares none.
    """
    manifest = entry_manifest()
    if manifest is None:
        return default
    return manifest.entry_location or default


def entry_start_hour() -> Optional[int]:
    """The hour a new run starts at (`entry.start_hour`, v0.29.0 E1), or None: the dataclass default stands."""
    manifest = entry_manifest()
    return None if manifest is None else manifest.start_hour


def entry_archetypes(default: tuple[str, ...] = ()) -> list[str]:
    """
    Archetype ids a new run may choose from, without activating anything.

    The engine-side companion to ``entry_location``. Character creation still
    has two other copies of this list -- see the report in
    ``engine/scenes/default_scene.py`` and ``ui/src/screens/Start.jsx``.
    """
    manifest = entry_manifest()
    if manifest is None:
        return list(default)
    return manifest.archetypes or list(default)


def catalog_key(row: dict[str, Any]) -> tuple[bool, str]:
    """
    The catalogue's sort key: playable games first, then by title, case folded.

    A module function rather than an inline lambda so the local-mode golden's
    sanction that inserts a row (``tests/test_local_mode_golden.py``) sorts
    exactly as ``GET /api/games`` does.
    """
    return (not row["playable"], str(row["title"]).lower())


def catalog() -> list[dict[str, Any]]:
    """
    Every discovered game as picker-ready dicts, newest problems included.

    Returns:
        One dict per game with the manifest fields plus ``playable`` and
        ``problems``, sorted with playable games first and then by title. This
        is the payload behind ``GET /api/games``.
    """
    current = active_slug()
    rows: list[dict[str, Any]] = []
    for slug, manifest in discover().items():
        problems = validate(manifest)
        row = manifest.to_dict()
        row["playable"] = not problems
        row["problems"] = problems
        row["active"] = slug == current
        rows.append(row)
    rows.sort(key=catalog_key)
    return rows


__all__ = [
    "DEFAULT_SLUG",
    "GAME_ENV_VAR",
    "ActivationError",
    "activate",
    "active",
    "active_slug",
    "catalog",
    "catalog_key",
    "deactivate",
    "discover",
    "entry_archetypes",
    "entry_location",
    "entry_manifest",
    "entry_start_hour",
    "games_root",
    "get",
    "peek",
    "reset_all_caches",
    "resolve_slug",
    "validate",
]
