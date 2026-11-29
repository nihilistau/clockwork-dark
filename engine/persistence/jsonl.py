"""
Rotating JSON Lines
===================

One JSON object per line, in a file that rotates by size: ``<name>`` (the
current file), then ``<name>.1`` (the newest rotated) up to ``<name>.<keep>``
(the oldest kept). Moved here from the hosted audit log in v0.26.0 (T7), which
imports ``rotated_path`` and ``rotate`` from here, so the per-model compliance
record (``engine/telemetry/compliance.py``) rotates the same way.

``rotate`` keeps the audit log's order (v0.20.0 T14 fix round 2, N2): each
``.n`` becomes ``.n+1`` oldest first, then the current file becomes ``.1``,
and only once every move has gone is the overflow (``.keep+1``) deleted. A
move a reader blocks (Windows) undoes the moves already made, newest first,
so the chain is left as it was. It logs nothing itself: it returns what
happened, and the caller says it in its own words, after any lock of its own
is released.

``append_rotating`` is the telemetry writer: one line, the rotation first when
the line would take the file past ``max_bytes``, and it never raises (a
measurement must not cost a turn). The audit log keeps its own append
(``engine/hosting/audit.py::_write_line``: an operating-system lock and an
``fsync``), because its rows are an operator's record and these are not.

Version: v0.1.0 [2026-11-30]
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Callable, Optional

#: How many times a rename blocked by a reader (Windows) is retried.
RENAME_ATTEMPTS = 20


def rotated_path(directory: Path, index: int, name: str) -> Path:
    """``<directory>/<name>`` (index 0) or its ``index``-th rotated file, ``<name>.<index>``."""
    return Path(directory) / (name if index == 0 else f"{name}.{index}")


def replace(source: Path, target: Path) -> bool:
    """``os.replace``, retried while a reader holds a file (Windows); whether it went."""
    for _ in range(RENAME_ATTEMPTS):
        try:
            os.replace(source, target)
            return True
        except FileNotFoundError:
            return True
        except PermissionError:
            time.sleep(0.01)
    return False


def _replace_once(source: Path, target: Path) -> bool:
    """``os.replace`` once; whether it went (a missing source counts as gone)."""
    try:
        os.replace(source, target)
        return True
    except FileNotFoundError:
        return True
    except PermissionError:
        return False


def rotate(
    directory: Path,
    name: str,
    keep: int,
    *,
    replace_fn: Optional[Callable[[Path, Path], bool]] = None,
) -> list[tuple[str, Any]]:
    """
    Shift ``<name>`` to ``<name>.1`` and each ``.n`` up one, keeping ``keep``.

    Returns what happened, in order, for the caller to log: ``("blocked",
    index)`` when the move of that index was refused and the moves made were
    undone (the rotation then stops: the append goes on into the current file
    and the next one tries again), ``("undo_failed", file_name)`` for each undo
    that failed, ``("overflow_kept", None)`` when the oldest could not be
    deleted yet, and ``("rotated", keep)`` when the rotation went.
    """
    move = replace_fn or replace
    events: list[tuple[str, Any]] = []
    done: list[tuple[Path, Path]] = []
    for index in range(keep, -1, -1):
        source = rotated_path(directory, index, name)
        if not source.exists():
            continue
        target = rotated_path(directory, index + 1, name)
        if not move(source, target):
            events.append(("blocked", index))
            for moved_from, moved_to in reversed(done):
                if not move(moved_to, moved_from):
                    events.append(("undo_failed", moved_to.name))
            return events
        done.append((source, target))
    overflow = rotated_path(directory, keep + 1, name)
    try:
        overflow.unlink(missing_ok=True)
    except OSError:
        events.append(("overflow_kept", None))
    events.append(("rotated", keep))
    return events


def append_rotating(directory: Path, name: str, record: Any, *, max_bytes: int, keep: int) -> bool:
    """
    Append one JSON line to ``<directory>/<name>``, rotating to ``<name>.1`` ...
    ``<name>.<keep>`` first when the line would take it past ``max_bytes``.
    Never raises (a telemetry write must not cost a turn); whether it was
    written. Logs nothing: its caller may hold a leaf lock.
    """
    try:
        line = (json.dumps(record, ensure_ascii=False, sort_keys=False, separators=(",", ":")) + "\n").encode(
            "utf-8"
        )
        folder = Path(directory)
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / name
        try:
            size = path.stat().st_size
        except FileNotFoundError:
            size = 0
        if size and size + len(line) > max(1, int(max_bytes)):
            # One try per move (review M8): a reader holding a file only defers the rotation to the next
            # append, never holds the caller's lock through `replace`'s retries.
            rotate(folder, name, max(1, int(keep)), replace_fn=_replace_once)
        with open(path, "ab") as handle:
            handle.write(line)
        return True
    except Exception:  # noqa: BLE001 -- see docstring
        return False


__all__ = ["RENAME_ATTEMPTS", "append_rotating", "replace", "rotate", "rotated_path"]
