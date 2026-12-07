"""
What v0.24.0 looked like, for v0.25.0's byte-identity and save tests
(spec §11.3, §12.4, §12.5; plan T0).

Recorded ONCE, by plan T0, from a git worktree at 3c6882f (the v0.24.0
commit): ``tests/test_flagship_overhaul_isolation.py`` writes ``FIXTURE``
when ``CLOCKWORK_FLAGSHIP_RECORD=1``. Every reader here is a pure function
of a fresh state, so the SAME code reads the v0.25.0 tree and a comparison
is exact. Digests, not payloads: a sha256 of canonical JSON.

Version: v0.1.0 [2026-10-27]
"""

from __future__ import annotations

import hashlib
import json
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

import pytest

FIXTURE = Path(__file__).parent / "fixtures" / "flagship_overhaul" / "v0240.json"
FLAGSHIP = "clockwork-dark"
OTHER_SIX = ("hue-and-cry", "neon-city", "wicked-garden", "the-long-con", "dev-story", "read-receipts")
SEVEN = (FLAGSHIP, *OTHER_SIX)
#: The flagship's LM Studio golden builds its states at these seeds (tests/llm_golden.py).
FLAGSHIP_GOLDEN_SEEDS = (5, 7)
OPENING_SEED = 1234
RUN_SEED = 7
RUN_TURNS = 20
#: The stories whose 20-turn stub run is recorded. READ RECEIPTS keeps its own
#: turn-cost and digest pins (spec §11.3).
RUN_STORIES = (FLAGSHIP, "hue-and-cry", "neon-city", "wicked-garden", "the-long-con", "dev-story")
#: The stories that still declare the three legacy wall-clock slots (spec §6.1). v0.27.0 T5: the
#: Garden's slots became declared events (spec §5.6), so only Dev Story keeps them.
LEGACY_SLOT_STORIES = ("dev-story",)
LEGACY_STREAMS = ("schedule.caravan", "schedule.tinker", "schedule.militia")
LEGACY_SLOT_IDS = ("caravan_arrival", "tinker_camp", "militia_press")
LEGACY_TICKS = 120
#: The trees a recording reads: a change in either makes the recording not v0.24.0's.
RECORDED_TREES = ("engine", "games")
_REPO = Path(__file__).resolve().parents[1]


def dirty_recorded_paths(porcelain: str) -> list[str]:
    """The paths under ``RECORDED_TREES`` a ``git status --porcelain`` listing names."""
    out: list[str] = []
    for line in porcelain.splitlines():
        path = line[3:].strip().strip('"').replace("\\", "/")
        if " -> " in path:
            path = path.split(" -> ", 1)[1]
        if path.split("/", 1)[0] in RECORDED_TREES:
            out.append(path)
    return out


def refuse_a_dirty_tree(status: Any = None) -> None:
    """
    ``CLOCKWORK_FLAGSHIP_RECORD=1`` re-records from whatever tree it runs in, and every
    byte-identity test then passes against that tree (T14 review, d6). So it refuses a tree whose
    ``engine/`` or ``games/`` carries uncommitted changes: the recording is meaningful only from a
    clean v0.24.0 worktree (3c6882f, plan T0). ``status`` returns the porcelain text (a test's fake).
    """
    if status is None:
        import subprocess

        def status() -> str:
            return subprocess.run(
                ["git", "status", "--porcelain", "--", *RECORDED_TREES],
                cwd=_REPO, capture_output=True, text=True, check=True,
            ).stdout

    dirty = dirty_recorded_paths(status())
    if dirty:
        pytest.fail(
            "CLOCKWORK_FLAGSHIP_RECORD=1 refuses to record from a dirty tree: "
            f"{', '.join(dirty[:8])}{' ...' if len(dirty) > 8 else ''} carry uncommitted changes. "
            "Record from a clean git worktree at 3c6882f (v0.24.0, plan T0).",
            pytrace=False,
        )
#: Save keys that differ between two runs of one seed (wall clock, minted ids).
#: Step 4 records twice and adds any key that differed, with a comment saying why.
#: Plan T0's two recordings differed in exactly these two (the saves' fixtures
#: drop them too, tests/test_clockwork_dark_saves.py); nothing else moved.
VOLATILE = frozenset({"session_id", "last_sim_tick_at"})

#: Long enough for the turn schema's narration minimum, and story-neutral
#: (the same words tests/test_social_seam.py stubs every story with).
NARRATION = (
    "The moment holds. Nothing in the room moves that you did not move yourself, and the air "
    "carries the small sounds of a place going on without you: a door somewhere, a voice "
    "further off, the light changing by a degree. You take it in and decide what comes next."
)


def sha(value: Any) -> str:
    """sha256 of canonical JSON (sorted keys; anything else by ``str``)."""
    blob = json.dumps(value, sort_keys=True, default=str, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


@contextmanager
def active(slug: str) -> Iterator[None]:
    """
    Activate a story for the duration; READ RECEIPTS quietened as its own tests do.

    The lore index is held EMPTY throughout (``_no_lore``), for every story and
    every reader here: T0 recorded in a fresh worktree, which has no gitignored
    ``lore.db``, and a checkout that has one adds a LORE CONTEXT block to every
    storyteller prompt, so a digest would follow the checkout, not the code.
    """
    from engine.games import registry

    with _no_lore():
        registry.activate(slug)
        try:
            if slug == "read-receipts":
                from engine import social
                from tests.social_fixtures import _quieted, _stop_dirty_saver

                with _quieted():
                    social.boot()
                    try:
                        yield
                    finally:
                        _stop_dirty_saver()
            else:
                yield
        finally:
            registry.deactivate()


@contextmanager
def _no_lore() -> Iterator[None]:
    """
    Every lore reader sees an empty in-memory index. Patched at the source
    (``engine.lore.manager._default_db_path``), so the storyteller's
    ``_lore_block`` and ``engine/lore/interceptors.py``'s interceptors, which
    both build through ``get_lore_manager()``, are covered alike; the singleton
    is dropped on the way in and out, so neither a file-backed manager built
    before nor the empty one built here outlives the hold.
    """
    from engine.lore import manager

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(manager, "_default_db_path", lambda: manager.MEMORY_DB)
        manager._manager = None
        try:
            yield
        finally:
            manager._manager = None


def catalogue(state: Any) -> dict[str, str]:
    """``legal_intents`` and the rendered turn schema, digested."""
    from engine.game import intents
    from engine.llm.schemas import storyteller_turn_schema

    verbs = intents.legal_intents(state)
    return {"intents": sha(repr(verbs)), "schema": sha(storyteller_turn_schema(intents=verbs))}


def openings(slug: str, seeds: tuple[int, ...]) -> dict[str, dict[str, str]]:
    """The catalogue at a new game's opening, per seed."""
    from engine.game import procgen

    with active(slug):
        return {
            str(seed): catalogue(procgen.new_game_state(player_name="Ash", seed=seed))
            for seed in seeds
        }


def bound_beats(slug: str) -> dict[str, str]:
    """Every shipped card's bound beats (``deck.bound_beats`` via ``load_deck``), digested."""
    from engine.content import deck as deck_module

    out: dict[str, str] = {}
    with active(slug):
        for deck_id in deck_module.deck_ids():
            deck = deck_module.load_deck(deck_id)
            for card in (deck.cards if deck is not None else []):
                out[f"{deck_id}/{card.id}"] = sha(card.beats)
    return out


def _stub() -> Any:
    """An ``llm_fn`` for any story's storyteller; records each storyteller request's digest."""
    from engine.agents.prompts import storyteller_persona

    prompts: list[str] = []

    def fake(messages: list[dict[str, Any]], **_: Any) -> str:
        persona = storyteller_persona().strip().splitlines()[0]
        if not any(persona in str(m.get("content", "")) for m in messages):
            return "Nothing is said, at length."
        prompts.append(sha(messages))
        return json.dumps({"narration": NARRATION, "choices": [
            {"id": "a", "text": "Go on"}, {"id": "b", "text": "Stand a while and look"}]})

    fake.prompts = prompts  # type: ignore[attr-defined]
    return fake


def stub_run(slug: str) -> dict[str, Any]:
    """
    Twenty narrated turns through ``/api/game/choice`` with a stub narrator,
    the background tick held at zero (it is wall-clock, R-03): each turn's
    catalogue, each storyteller prompt's digest, and the final save's digest.
    """
    from engine.scenes import default_scene, default_state

    fake = _stub()
    catalogues: list[dict[str, str]] = []
    with pytest.MonkeyPatch.context() as patch, active(slug):
        patch.setattr(default_state, "_background_tick", lambda state: 0.0)
        scene, app = default_scene.create_app(testing=True, llm_fn=fake)
        http = app.test_client()
        body = http.post("/api/game/new", json={"seed": RUN_SEED}).get_json()
        session_id = body["session_id"]
        session = scene.store.require(session_id)
        choice = body["opening"]["choices"][0]["id"]
        for _ in range(RUN_TURNS):
            catalogues.append(catalogue(session.engine.state))
            turn = http.post("/api/game/choice",
                             json={"session_id": session_id, "choice_id": choice}).get_json()
            choice = ((turn or {}).get("choices") or [{"id": "a"}])[0]["id"]
        save = {k: v for k, v in session.engine.state.to_save_dict().items() if k not in VOLATILE}
    return {"catalogues": catalogues, "prompts": list(fake.prompts), "save": sha(save)}


def legacy_rolls(slug: str) -> dict[str, Any]:
    """The three legacy slots, unforced over 120 two-hour ticks and forced once."""
    from engine.game.procgen import new_game_state
    from engine.world.world_sim import WorldSim

    with active(slug):
        state = new_game_state(seed=3)
        emitted: list[list[Any]] = []
        for _ in range(LEGACY_TICKS):
            emitted += [[e.event_id, e.day, e.expires_day] for e in WorldSim.on_tick(state, hours=2.0)]
        counters = {s: int(state.rng_counters.get(s, 0)) for s in LEGACY_STREAMS}
        forced_state = new_game_state(seed=3)
        forced = [[e.event_id, e.day, e.expires_day]
                  for e in WorldSim.on_tick(forced_state, hours=2.0, force=list(LEGACY_SLOT_IDS))]
    return {"emitted": emitted, "counters": counters, "forced": forced}


def hue_endings() -> str:
    """HUE & CRY's endings payload block at a new game (spec §11.3, its {when, ending} terminal)."""
    from engine.game import endings
    from engine.game.procgen import new_game_state

    with active("hue-and-cry"):
        return sha(endings.to_client(new_game_state(seed=11, location_id="tallow_docks")))


def record_all() -> dict[str, Any]:
    """Everything above, for every story it applies to."""
    return {
        "openings": {slug: openings(slug, (OPENING_SEED,)) for slug in SEVEN},
        "flagship_golden": openings(FLAGSHIP, FLAGSHIP_GOLDEN_SEEDS),
        "beats": {slug: bound_beats(slug) for slug in OTHER_SIX},
        "runs": {slug: stub_run(slug) for slug in RUN_STORIES},
        "legacy": {slug: legacy_rolls(slug) for slug in LEGACY_SLOT_STORIES},
        "hue_endings": hue_endings(),
    }


FIXTURE_V0250 = Path(__file__).parent / "fixtures" / "flagship_overhaul" / "v0250.json"

#: The capped verbs whose uncapped size this reader counts (spec §4.4). Counted from the data each
#: builder reads, so the same reader runs on v0.25.0 (five row functions) and on v0.26.0.
COUNTED_VERBS = ("eat", "buy", "sell", "work", "craft", "check", "flag", "set_piece", "forage",
                 "case", "burgle", "lift", "guise", "bargain", "discharge", "card",
                 "challenge", "job", "flashback")


def _count(fn: Any) -> int:
    """A story without the system counts nothing; a reader that BREAKS raises (plan review M1).

    Mirrors ``intents._absent``: a TypeError or AttributeError is a programming error every time, so
    it is re-raised rather than read as "never over the cap", which would silently weaken ``_same``.
    """
    try:
        return int(fn())
    except (TypeError, AttributeError):
        raise
    except Exception:  # noqa: BLE001 -- a story without the system counts nothing
        return 0


def uncapped_counts(state: Any) -> dict[str, int]:
    """How many rows each capped verb would build before the cap of eight."""
    from engine.game import intents

    def _skills() -> int:
        from engine.game.checks import load_skill_rules

        return len((load_skill_rules() or {}).get("skills") or {})

    def _flags() -> int:
        from engine.game.quests import QuestEngine

        return len([f for f in QuestEngine.allowed_narrative_flags(state) if not state.flags.get(f)])

    def _pieces() -> int:
        from engine.challenges import set_pieces

        return len([p for p in set_pieces.available(state) if p.get("id")])

    def _nodes() -> int:
        from engine.game import foraging

        if not foraging.forageable(state.location_id):
            return 0
        return len([n for n in foraging.nodes_at(state, state.location_id) or [] if n.get("id")])

    def _houses(kind: str) -> int:
        from engine.world import jobs, law, premises

        if law.in_custody(state):
            return 0
        here = premises.at(state, state.location_id) if premises.declared() else []
        if kind == "case":
            return len([p for p in here if premises.unknown_ids(state, str(p["id"]))])
        taken = set(jobs.robbed(state)) if jobs.declared() else set()
        return len([p for p in here if str(p["id"]) not in taken]) if jobs.declared() else 0

    def _marks() -> int:
        from engine.world import thievery

        return len(list(thievery.marks(state))) if thievery.declared() else 0

    def _threads(kind: str) -> int:
        from engine.game import threads

        if kind == "bargain":
            return len([t for t in threads.offerable(state) or [] if t.get("id")])
        return len([t for t in threads.active(state) or [] if t.get("id") and threads.can_discharge(state, t)])

    def _beats() -> int:
        from engine.content import director

        return len(director.options(state) or [])

    def _guises() -> int:
        verb = intents._guise(state)
        return len(verb.options) if verb else 0

    def _challenge_steps() -> int:
        from engine.challenges import runner

        step = runner.present(state)
        return len([o for o in (step.options or []) if o.get("id")]) if step is not None else 0

    def _job_approaches() -> int:
        from engine.world import jobs

        if not jobs.declared() or jobs.active(state) is None:
            return 0
        return len(tuple(jobs.approaches(state)))

    def _flashbacks() -> int:
        from engine.world import jobs

        if not jobs.declared() or jobs.active(state) is None:
            return 0
        return len(jobs.legal_flashbacks(state))

    return {
        "eat": _count(lambda: len(intents._eat_rows(state))),
        "buy": _count(lambda: len(intents._buy_rows(state))),
        "sell": _count(lambda: len(intents._sell_rows(state))),
        "work": _count(lambda: len(intents._work_rows(state))),
        "craft": _count(lambda: len(intents._craft_rows(state))),
        "check": _count(_skills),
        "flag": _count(_flags),
        "set_piece": _count(_pieces),
        "forage": _count(_nodes),
        "case": _count(lambda: _houses("case")),
        "burgle": _count(lambda: _houses("burgle")),
        "lift": _count(_marks),
        "guise": _count(_guises),
        "bargain": _count(lambda: _threads("bargain")),
        "discharge": _count(lambda: _threads("discharge")),
        "card": _count(_beats),
        "challenge": _count(_challenge_steps),
        "job": _count(_job_approaches),
        "flashback": _count(_flashbacks),
    }


def over_cap_lists(state: Any) -> dict[str, list[list[str]]]:
    """For each verb over the cap: the eight targets ``legal_intents`` offers now (the unranked eight
    on v0.25.0, the ranked eight on v0.26.0), so a moved digest can name its before and after."""
    from engine.game import intents

    counts = uncapped_counts(state)
    verbs = {v.action: [str(t) for t, _ in v.options] for v in intents.legal_intents(state)}
    return {verb: [verbs.get(verb, [])] for verb, n in counts.items() if n > intents._MAX_OPTIONS}


def _with_counts(state: Any) -> dict[str, Any]:
    return {**catalogue(state), "counts": uncapped_counts(state), "over": over_cap_lists(state)}


def openings_v0250(slug: str, seeds: tuple[int, ...]) -> dict[str, dict[str, Any]]:
    from engine.game import procgen

    with active(slug):
        return {str(seed): _with_counts(procgen.new_game_state(player_name="Ash", seed=seed)) for seed in seeds}


def stub_run_v0250(slug: str) -> dict[str, Any]:
    """``stub_run`` with each turn's counts and over-cap lists beside its catalogue."""
    from engine.scenes import default_scene, default_state

    fake = _stub()
    catalogues: list[dict[str, Any]] = []
    with pytest.MonkeyPatch.context() as patch, active(slug):
        patch.setattr(default_state, "_background_tick", lambda state: 0.0)
        scene, app = default_scene.create_app(testing=True, llm_fn=fake)
        http = app.test_client()
        body = http.post("/api/game/new", json={"seed": RUN_SEED}).get_json()
        session_id = body["session_id"]
        session = scene.store.require(session_id)
        choice = body["opening"]["choices"][0]["id"]
        for _ in range(RUN_TURNS):
            catalogues.append(_with_counts(session.engine.state))
            turn = http.post("/api/game/choice", json={"session_id": session_id, "choice_id": choice}).get_json()
            choice = ((turn or {}).get("choices") or [{"id": "a"}])[0]["id"]
        save = {k: v for k, v in session.engine.state.to_save_dict().items() if k not in VOLATILE}
    return {"catalogues": catalogues, "prompts": list(fake.prompts), "save": sha(save)}


def record_all_v0250() -> dict[str, Any]:
    """Everything ``record_all`` records, with counts, from the v0.25.0 tree (spec §4.4, §9.3)."""
    return {
        "openings": {slug: openings_v0250(slug, (OPENING_SEED,)) for slug in SEVEN},
        "flagship_golden": openings_v0250(FLAGSHIP, FLAGSHIP_GOLDEN_SEEDS),
        "beats": {slug: bound_beats(slug) for slug in OTHER_SIX},
        "runs": {slug: stub_run_v0250(slug) for slug in RUN_STORIES if slug != FLAGSHIP},
        "legacy": {slug: legacy_rolls(slug) for slug in LEGACY_SLOT_STORIES},
        "hue_endings": hue_endings(),
    }


FIXTURE_V0260 = Path(__file__).parent / "fixtures" / "flagship_overhaul" / "v0260.json"
#: The story under change in v0.29.0: recorded, never compared here (its own tests hold it).
UNDER_CHANGE = ("the-long-con",)


def overlay_dict(slug: str) -> dict[str, list[list[str]]]:
    """``intents.overlay_targets`` at the opening seed: every verb's uncapped (target, label) rows."""
    from engine.game import intents, procgen

    with active(slug):
        state = procgen.new_game_state(player_name="Ash", seed=OPENING_SEED)
        return {verb: [list(row) for row in rows] for verb, rows in intents.overlay_targets(state).items()}


def deck_keys(slug: str) -> dict[str, list[str]]:
    """Each shipped deck file's top-level keys, so a key added to another story's deck shows."""
    import yaml

    from engine.content import deck as deck_module

    with active(slug):
        directory = deck_module._decks_dir()
        if directory is None or not directory.is_dir():
            return {}
        return {
            path.stem: sorted((yaml.safe_load(path.read_text(encoding="utf-8")) or {}).keys())
            for path in sorted(directory.glob("*.yaml"))
        }


def record_all_v0260() -> dict[str, Any]:
    """Everything ``record_all_v0250`` records, plus the overlay lists and deck keys, from 20daffd."""
    out = record_all_v0250()
    out["overlay"] = {slug: overlay_dict(slug) for slug in SEVEN}
    out["deck_keys"] = {slug: deck_keys(slug) for slug in SEVEN}
    return out


FIXTURE_V0270 = Path(__file__).parent / "fixtures" / "flagship_overhaul" / "v0270.json"


def map_roads(slug: str) -> dict[str, str]:
    """`default_api._roads` for every place, at the opening seed and with no session (E1, spec §11.3)."""
    from engine.game import procgen
    from engine.game.locations import LOCATIONS
    from engine.scenes.default_api import _roads

    with active(slug):
        state = procgen.new_game_state(player_name="Ash", seed=OPENING_SEED)
        out: dict[str, str] = {}
        for place, row in sorted(LOCATIONS.items()):
            out[f"{place}@state"] = sha(_roads(state, place, row))
            out[f"{place}@none"] = sha(_roads(None, place, row))
        return out


def encounter_eligibility(slug: str) -> dict[str, list]:
    """Every raw edge's eligible encounter ids and leg chance at the opening seed (E2, spec §11.3).
    Reads state and draws nothing, so recording it moves no stream."""
    from engine.game import encounter, procgen
    from engine.game.locations import LOCATIONS

    with active(slug):
        state = procgen.new_game_state(player_name="Ash", seed=OPENING_SEED)
        out: dict[str, list] = {}
        for src, row in sorted(LOCATIONS.items()):
            for dst in sorted(row.get("connections") or {}):
                ids = sorted(str(r.get("id")) for r in encounter.eligible(state, src, dst))
                out[f"{src}>{dst}"] = [ids, round(float(encounter.leg_chance(state, src, dst)), 9)]
        return out


def buy_quotes(slug: str) -> dict[str, str]:
    """Every vendor's buy quotes for what it sells, at the opening seed (E3, spec §11.3).
    A story with no trade table records {}."""
    from engine.game import procgen, trade

    with active(slug):
        state = procgen.new_game_state(player_name="Ash", seed=OPENING_SEED)
        try:
            vendors = sorted(trade.vendors())
        except Exception:  # noqa: BLE001 -- a story with no economy has no quotes
            return {}
        out: dict[str, str] = {}
        for npc_id in vendors:
            listing = trade.browse(state, npc_id)
            items = sorted(str(r["item_id"]) for r in (listing.get("sells") or [])) if listing.get("ok") else []
            out[npc_id] = sha([trade.quote(state, npc_id, item) for item in items])
        return out


def record_all_v0270() -> dict[str, Any]:
    """Everything ``record_all_v0260`` records, plus the three seam captures, from b8f0cfb."""
    out = record_all_v0260()
    out["map_roads"] = {slug: map_roads(slug) for slug in SEVEN}
    out["encounters"] = {slug: encounter_eligibility(slug) for slug in SEVEN}
    out["quotes"] = {slug: buy_quotes(slug) for slug in SEVEN}
    return out


FIXTURE_V0280 = Path(__file__).parent / "fixtures" / "flagship_overhaul" / "v0280.json"


def start_hour(slug: str) -> float:
    """A new game's world clock at the opening seed (E1, v0.29.0 spec §11.3): no other story's moves."""
    from engine.game import procgen

    with active(slug):
        return float(procgen.new_game_state(player_name="Ash", seed=OPENING_SEED).world_clock_hours)


def record_all_v0280() -> dict[str, Any]:
    """Everything ``record_all_v0270`` records, plus each story's new-game hour, from a39569e."""
    out = record_all_v0270()
    out["start_hours"] = {slug: start_hour(slug) for slug in SEVEN}
    return out
