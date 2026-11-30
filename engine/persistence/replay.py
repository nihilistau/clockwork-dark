"""
The turn journal and checkpoints beside a save (v0.26.0 item 5, spec §6.2-§6.4). Local only: forced
off in hosted mode. Flat files in the save's own folder, so `SaveStore.delete`, `reindex` and the
hosted purge need no change.

- ``turns.jsonl`` (rotated to ``turns.jsonl.1`` ... by ``engine/persistence/jsonl.py``): one row per
  narrated turn, written by ``default_state._autosave`` from a ``TurnRecord``. No narration: the
  transcript holds it.
- ``checkpoint-<turn>.json.gz``: the pre-intent capture of turn ``<turn>`` (``fork.capture``),
  ``{"v": 1, "turn", "state", "memory"}``, gzipped with mtime 0 so equal content is equal bytes,
  thinned at write time (``kept_turns``).
- ``branch`` writes a NEW save from a checkpoint and opens nothing in the original folder for
  writing; ``whatif`` projects two forks of a checkpoint headless and saves nothing.

Version: v0.1.0 [2026-11-30]
"""

from __future__ import annotations

import copy
import gzip
import io
import json
import time
import uuid
from pathlib import Path
from typing import Any, Iterator, Optional

from engine.game.fork import PreTurn

RECENT = 50
TENS_BACK = 500
#: The what-if horizon's clamp, in days (spec §6.4: "1-14 days").
HORIZON_DAYS = (1, 14)
CHECKPOINT_PREFIX = "checkpoint-"
CHECKPOINT_SUFFIX = ".json.gz"
JOURNAL = "turns.jsonl"
TRANSCRIPT = "transcript.jsonl"
#: The save's pivotal turns, a sorted JSON list of ints (spec §6.3: "plus every pivotal turn").
PIVOTAL = "pivotal.json"
#: A branch's origin, ``{"save_id", "turn"}``, beside its save so ``reindex`` can restore the index row's.
BRANCHED_FROM = "branched_from.json"

PHONE_REFUSAL = "Branching a phone story is not wired"
HOSTED_REFUSAL = "Branching and what-if are local only"
NOTE_EVERY_STORY = "decks, the patrol and NPC plans are not projected"
NOTE_LEGACY_SLOTS = "the caravan, tinker and press slots are not projected (wall-clock)"
NOTE_PHONE = "the phone is silent in a projection"


class ReplayRefused(ValueError):
    """A branch or what-if the engine will not run; the message is the player-facing reason."""


def enabled() -> bool:
    """The journal and checkpoints: on by ``replay.journal.enabled``, never in hosted mode."""
    from engine.config import get_config, hosting_enabled

    return (not hosting_enabled()) and bool(get_config().get("replay.journal.enabled", True))


def every_phone() -> int:
    """A phone story checkpoints every N-th world turn (``replay.checkpoints.every_phone``, at least 1)."""
    from engine.config import get_config

    try:
        return max(1, int(get_config().get("replay.checkpoints.every_phone", 1)))
    except (TypeError, ValueError):
        return 1


def max_files() -> int:
    from engine.config import get_config

    try:
        return max(1, int(get_config().get("replay.checkpoints.max_files", 200)))
    except (TypeError, ValueError):
        return 200


def checkpoint_path(folder: Path, turn: int) -> Path:
    return Path(folder) / f"{CHECKPOINT_PREFIX}{int(turn)}{CHECKPOINT_SUFFIX}"


def _checkpoint_turn(name: str) -> Optional[int]:
    if not (name.startswith(CHECKPOINT_PREFIX) and name.endswith(CHECKPOINT_SUFFIX)):
        return None
    middle = name[len(CHECKPOINT_PREFIX):-len(CHECKPOINT_SUFFIX)]
    return int(middle) if middle.isdigit() else None


def write_checkpoint(folder: Path, turn: int, pre: PreTurn) -> Path:
    """`{"v": 1, "turn", "state", "memory"}`, gzipped with mtime 0 so equal content is equal bytes."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    blob = json.dumps({"v": 1, "turn": int(turn), "state": pre.state, "memory": pre.memory},
                      sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", fileobj=buffer, mode="wb", mtime=0) as gz:
        gz.write(blob)
    path = checkpoint_path(folder, turn)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(buffer.getvalue())
    tmp.replace(path)
    return path


def has_checkpoint(folder: Path, turn: int) -> bool:
    return checkpoint_path(folder, turn).is_file()


def read_checkpoint(folder: Path, turn: int) -> PreTurn:
    data = json.loads(gzip.decompress(checkpoint_path(folder, turn).read_bytes()).decode("utf-8"))
    return PreTurn(data["state"], data["memory"])


def kept_turns(turns: set[int], *, now: int, pivotal: set[int], max_files: int) -> set[int]:
    """The thinning policy (spec §6.3): every turn of the last 50, every 10th back to n-500, every
    50th before that, turn 1 and every pivotal turn; capped, the oldest thinned turns dropped first."""
    def wanted(t: int) -> bool:
        return (t > now - RECENT or (t > now - TENS_BACK and t % 10 == 0) or t % 50 == 0
                or t == 1 or t in pivotal)

    keep = sorted(t for t in turns if wanted(t))
    protected = {t for t in keep if t > now - RECENT or t == 1 or t in pivotal}
    thinned = [t for t in keep if t not in protected]
    while len(keep) > max_files and thinned:
        keep.remove(thinned.pop(0))
    return set(keep)


def thin(folder: Path, *, now: int, pivotal: set[int], max_files: int) -> None:
    """Delete, one exact path at a time, each checkpoint the policy no longer keeps. Never globs for
    deletion and never removes the folder."""
    folder = Path(folder)
    present = {t for t in (_checkpoint_turn(p.name) for p in folder.iterdir() if p.is_file()) if t is not None}
    for turn in sorted(present - kept_turns(present, now=now, pivotal=pivotal, max_files=max_files)):
        checkpoint_path(folder, turn).unlink(missing_ok=True)


def read_pivotal(folder: Path) -> set[int]:
    """The turns recorded pivotal in ``pivotal.json`` (empty when there is none or it does not parse)."""
    from engine.persistence.atomic import read_json

    path = Path(folder) / PIVOTAL
    if not path.is_file():
        return set()
    raw = read_json(path, fallback_to_backup=False)
    out: set[int] = set()
    for value in raw if isinstance(raw, list) else []:
        try:
            out.add(int(value))
        except (TypeError, ValueError):
            continue
    return out


def record_pivotal(folder: Path, turn: int) -> set[int]:
    """Add ``turn`` to ``pivotal.json`` (written atomically, flat beside the save) and return the set."""
    from engine.persistence.atomic import write_json_atomic

    turns = read_pivotal(folder)
    if int(turn) not in turns:
        turns.add(int(turn))
        write_json_atomic(Path(folder) / PIVOTAL, sorted(turns), keep_backup=False, compact=True)
    return turns


def read_branched_from(folder: Path) -> Optional[dict[str, Any]]:
    """A branch's origin from ``branched_from.json``, or None."""
    from engine.persistence.atomic import read_json

    path = Path(folder) / BRANCHED_FROM
    raw = read_json(path, fallback_to_backup=False) if path.is_file() else None
    if not isinstance(raw, dict) or not raw.get("save_id"):
        return None
    try:
        return {"save_id": str(raw["save_id"]), "turn": int(raw.get("turn") or 0)}
    except (TypeError, ValueError):
        return None


def append_turn(folder: Path, row: dict[str, Any]) -> bool:
    """One journal row, rotated at ``replay.journal.max_bytes`` keeping ``replay.journal.keep`` files.
    Never raises (``jsonl.append_rotating``); whether it was written."""
    from engine.config import get_config
    from engine.persistence.jsonl import append_rotating

    cfg = get_config()
    return append_rotating(Path(folder), JOURNAL, row,
                           max_bytes=int(cfg.get("replay.journal.max_bytes", 8 * 2**20)),
                           keep=int(cfg.get("replay.journal.keep", 2)))


def journal_files(folder: Path) -> list[Path]:
    """The journal's files, oldest first: ``turns.jsonl.<k>`` down to ``.1``, then ``turns.jsonl``."""
    folder = Path(folder)
    rotated = []
    for p in folder.iterdir():
        suffix = p.name[len(JOURNAL) + 1:] if p.name.startswith(JOURNAL + ".") else ""
        if p.is_file() and suffix.isdigit():
            rotated.append((int(suffix), p))
    out = [p for _k, p in sorted(rotated, reverse=True)]
    current = folder / JOURNAL
    if current.is_file():
        out.append(current)
    return out


def _rows(paths: list[Path]) -> Iterator[tuple[str, dict[str, Any]]]:
    """Each JSON line of ``paths`` in order, as ``(raw line, parsed)``; unparseable lines skipped."""
    for path in paths:
        with open(path, "r", encoding="utf-8") as handle:     # read-only: the original is never written
            for line in handle:
                if not line.strip():
                    continue
                try:
                    parsed = json.loads(line)
                except ValueError:
                    continue
                if isinstance(parsed, dict):
                    yield line if line.endswith("\n") else line + "\n", parsed


def journal_row(folder: Path, turn: int) -> Optional[dict[str, Any]]:
    """The journal's row for ``turn`` (the last, if a turn was journalled twice), or None."""
    found = None
    for _line, row in _rows(journal_files(folder)):
        if row.get("turn") == int(turn):
            found = row
    return found


# -- branch and what-if (spec §6.4) ------------------------------------------------------------------


def _refuse_another_story(store: Any) -> None:
    """Hosted mode, then another story's save, refused before any read: the journal and checkpoints
    are local only, and activation is process-global (spec §6.4)."""
    from engine.config import hosting_enabled
    from engine.games.registry import active_slug

    if hosting_enabled():
        raise ReplayRefused(HOSTED_REFUSAL)
    slug = str(getattr(store, "slug", "") or "")
    if slug and slug != active_slug():
        raise ReplayRefused(f"Activate {slug} first")


def _checkpoint(store: Any, save_id: str, turn: int) -> tuple[Path, PreTurn]:
    folder = Path(store.path_for(save_id))
    if not (folder / "save.json").is_file():
        from engine.persistence.saves import missing_save_message

        raise FileNotFoundError(missing_save_message(save_id))
    try:
        return folder, read_checkpoint(folder, turn)
    except FileNotFoundError:
        # Absent, or thinned between a check and the read (a turn's thinning, local play).
        raise ReplayRefused(_no_checkpoint(turn)) from None


def _no_checkpoint(turn: int) -> str:
    from engine import social

    text = f"Turn {int(turn)} has no checkpoint"
    if social.declared() and every_phone() > 1:
        text += f" (a phone story keeps one every {every_phone()}th world turn)"
    return text


def _copy_rows_before(sources: list[Path], target: Path, turn: int) -> None:
    """One streamed pass over ``sources``: every row with ``turn < turn`` into ``target``."""
    if not sources:
        return
    with open(target, "a", encoding="utf-8", newline="") as out:
        for line, row in _rows(sources):
            try:
                if int(row.get("turn")) < int(turn):
                    out.write(line)
            except (TypeError, ValueError):
                continue


def branch(store: Any, save_id: str, turn: int) -> str:
    """
    A NEW save from ``save_id``'s checkpoint of ``turn`` (spec §6.4): its state (a new session id)
    and its ledger as they stood before that turn's intent, its transcript and journal rows before
    that turn, and ``branched_from`` in its index row. The original folder is only read. Returns the
    new save id.
    """
    from engine import social
    from engine.game.state import GameState

    _refuse_another_story(store)
    if social.declared():
        # Its state names archived thread history by spill offset in `phone_archive.jsonl`, and its
        # media live in the phone media folder (NOT WIRED, docs/GOVERNANCE.md).
        raise ReplayRefused(PHONE_REFUSAL)
    folder, pre = _checkpoint(store, save_id, turn)
    state = GameState.from_dict(copy.deepcopy(pre.state))
    state.session_id = uuid.uuid4().hex[:12]
    new_id = store.save(state, memory=copy.deepcopy(pre.memory))
    target = Path(store.path_for(new_id))
    transcript = folder / TRANSCRIPT
    _copy_rows_before([transcript] if transcript.is_file() else [], target / TRANSCRIPT, turn)
    _copy_rows_before(journal_files(folder), target / JOURNAL, turn)
    origin = {"save_id": str(save_id), "turn": int(turn)}
    from engine.persistence.atomic import write_json_atomic

    write_json_atomic(target / BRANCHED_FROM, origin, keep_backup=False)
    store.mark_branched(new_id, origin)
    return new_id


def _notes() -> list[str]:
    from engine import social
    from engine.world.schedules import load_schedules

    notes = [NOTE_EVERY_STORY]
    try:
        schedules = load_schedules() or {}
    except Exception:  # noqa: BLE001 -- a banner must never cost the projection
        schedules = {}
    if isinstance(schedules, dict) and any(k in schedules for k in ("caravan_arrival", "tinker_camp",
                                                                     "militia_press")):
        notes.append(NOTE_LEGACY_SLOTS)
    if social.declared():
        notes.append(NOTE_PHONE)
    return notes


def _intent(choice: Any) -> Optional[dict[str, Any]]:
    intent = choice.get("intent") if isinstance(choice, dict) else None
    return dict(intent) if isinstance(intent, dict) and intent.get("action") else None


def whatif(store: Any, save_id: str, turn: int, choice_index: int, horizon_days: int) -> dict[str, Any]:
    """
    The road not taken at ``turn`` (spec §6.4): two forks of its checkpoint, one given the intent the
    player took and one the offered choice at ``choice_index``, each stepped ``horizon_days``
    (clamped to 1-14) with no model, and ``fork.diff`` between them. Saves nothing; every guarded
    side effect raises inside (``fork.forking``). Works for any story, a phone story included (its
    banner says the phone is silent in a projection); another story's save is refused.
    """
    from engine.game import fork as fork_module

    _refuse_another_story(store)
    folder, pre = _checkpoint(store, save_id, turn)
    row = journal_row(folder, turn) or {}
    offered = [c for c in (row.get("offered") or []) if isinstance(c, dict)]
    try:
        index = int(choice_index)
    except (TypeError, ValueError):
        index = -1
    if not 0 <= index < len(offered) or _intent(offered[index]) is None:
        raise ReplayRefused(f"Turn {int(turn)} has no offered choice {choice_index!r} with an intent")
    try:
        days = max(HORIZON_DAYS[0], min(HORIZON_DAYS[1], int(horizon_days or 0)))
    except (TypeError, ValueError):
        raise ReplayRefused(f"The horizon must be a number of days from {HORIZON_DAYS[0]} to "
                            f"{HORIZON_DAYS[1]}") from None
    chosen = row.get("chosen") if isinstance(row.get("chosen"), dict) else {}
    started = time.perf_counter()
    taken, other = fork_module.fork(pre), fork_module.fork(pre)
    taken_intent, other_intent = _intent(chosen), _intent(offered[index])
    if taken_intent is not None:
        fork_module.apply_intent(taken, taken_intent)
    fork_module.apply_intent(other, other_intent or {})
    steps = fork_module.step(taken, days)
    fork_module.step(other, days)
    with fork_module.forking():
        deltas = fork_module.diff(taken, other)
    ms = (time.perf_counter() - started) * 1000.0
    return {
        "taken": {"label": str(chosen.get("label") or ""), "intent": taken_intent},
        "not_taken": {"label": str(offered[index].get("label") or ""), "intent": other_intent},
        "deltas": [d.to_dict() for d in deltas],
        "steps": int(steps),
        "ms": round(ms, 3),
        "notes": _notes(),
    }


__all__ = [
    "BRANCHED_FROM",
    "HORIZON_DAYS",
    "HOSTED_REFUSAL",
    "NOTE_EVERY_STORY",
    "NOTE_LEGACY_SLOTS",
    "NOTE_PHONE",
    "PHONE_REFUSAL",
    "PIVOTAL",
    "ReplayRefused",
    "append_turn",
    "branch",
    "checkpoint_path",
    "enabled",
    "every_phone",
    "has_checkpoint",
    "journal_files",
    "journal_row",
    "kept_turns",
    "max_files",
    "read_branched_from",
    "read_checkpoint",
    "read_pivotal",
    "record_pivotal",
    "thin",
    "whatif",
    "write_checkpoint",
]
