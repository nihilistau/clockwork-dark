"""
Per-Model Compliance Records
============================

v0.26.0 item 6 (spec §7): results the engine ALREADY computes -- a call's
transport, rung, tokens and finish, a turn's evaluator scores and retries, a
voiced reply's agreement failures, a scene's prose checks -- joined to the
role, profile and model that produced them, one JSON line each, so
``scripts/compliance_report.py`` can say how well each model keeps the engine's
contract. No new evaluator, check or heuristic: "compliance" here is
MECHANICAL agreement (an intent declared, a receipt honoured, a grammar kept),
never a judgement of content (rule 12).

METADATA ONLY. Names from closed sets, codes and numbers -- never narration, a
message, a label, a name, a choice's words, a save id or a model-chosen key
(``tests/test_compliance_no_play_text.py``). The strings a model or a server
can choose are reduced (I8): ``model_name`` keeps a server id's last path
component (a llama-server file path never writes a home directory),
``finish`` maps a finish reason into ``FINISH`` or ``other``, and
``conformed_away`` names a dropped key only when it is in
``schemas.KNOWN_TURN_KEYS``. The session is ``session_hash``: twelve hex digits
of a salted SHA-256, the salt a per-storage-root file
(``<root>/telemetry/compliance.salt``, 32 random bytes made on first use).

THE CONTEXT. ``compliance_context`` sets a ``ContextVar`` with the role (one of
``ROLES``; ``unknown`` for a call made outside any), the story, the turn and
the session hash; the backend's ``call`` records read it. A pool thread copies
no ``ContextVar``, so ``carrying`` wraps a worker callable with the caller's
context under role ``planner``, as ``gate.carrying_held_lane`` carries the
lane (I9). A ``call`` record also leaves its provider, model and profile on the
live context, so the turn, reply and scene records written under it name the
model that produced them.

THE FILE. ``<root>/telemetry/compliance.jsonl``; in hosted mode one per
process, ``compliance-<story slug>.jsonl`` (or ``compliance-frontdoor.jsonl``),
so no two processes append to one file. It rotates by size
(``telemetry.compliance.max_bytes``, ``keep``; ``engine/persistence/jsonl.py``).
``telemetry.compliance.enabled: false`` writes nothing; ``switched_off`` turns
it off for one context (``scripts/simulate_social.py``'s runs, I13).

TWO LEAF LOCKS (``engine/locks.py``): ``_WRITE_LOCK`` across one append (file
I/O only: the config, the path and the line are read before it is taken) and
``_SALT_LOCK`` across the salt's first read or creation. Never raises:
a measurement must not cost a turn.

Version: v0.1.0 [2026-11-30]
"""

from __future__ import annotations

import hashlib
import logging
import os
import re
import threading
import time
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator, Optional

from engine.locks import renew_after_fork

logger = logging.getLogger(__name__)

#: Who made a model call (spec §7.1).
ROLES: frozenset[str] = frozenset(
    {
        "storyteller",
        "assistant",
        "character",
        "planner",
        "texter",
        "scene",
        "world",
        "summarizer",
        "draft",
        "probe",
        "unknown",
    }
)
#: The record kinds (spec §7.2).
KINDS: frozenset[str] = frozenset({"call", "turn", "reply", "scene"})
#: The finish reasons a record names; any other is ``other``.
FINISH: frozenset[str] = frozenset({"stop", "length", "tool_calls", "content_filter", "none"})
#: The retry nets a ``call`` record names (``""``: none fired).
NETS: frozenset[str] = frozenset({"", "reasoning_off", "measured_room", "think_false"})
#: A ``call`` record's outcome.
OUTCOMES: frozenset[str] = frozenset({"ok", "starved", "unparsed", "error", "unavailable"})

#: The record format's version.
VERSION = 1
#: The file's name in local mode, and the salt's.
FILE_NAME = "compliance.jsonl"
SALT_NAME = "compliance.salt"
#: Defaults when the config gives none (``config/default.yaml``).
DEFAULT_MAX_BYTES = 16 * 1024 * 1024
DEFAULT_KEEP = 4

_EMPTY: dict[str, Any] = {"role": "unknown", "story": "", "turn": 0, "session": ""}

#: The live context: a dict a ``call`` record updates in place (its provider,
#: model and profile), so later records under the same context name them.
_CONTEXT: ContextVar[Optional[dict[str, Any]]] = ContextVar("compliance_context", default=None)
#: The retry net a backend call is made under (``net``).
_NET: ContextVar[str] = ContextVar("compliance_net", default="")
#: True inside ``switched_off``.
_OFF: ContextVar[bool] = ContextVar("compliance_off", default=False)

_WRITE_LOCK = threading.Lock()  # leaf: engine/locks.py
_SALT_LOCK = threading.Lock()  # leaf: engine/locks.py
#: ``(storage root, salt)``: the salt of the root it was read from, re-read
#: when the root moves (a test's own root, a re-pointed ``storage.root``).
_SALT: Optional[tuple[str, bytes]] = None


# -- configuration -----------------------------------------------------------


def _cfg() -> dict[str, Any]:
    from engine.config import get_config

    raw = get_config().get("telemetry.compliance")
    return dict(raw) if isinstance(raw, dict) else {}


def enabled() -> bool:
    """Whether records are written: ``telemetry.compliance.enabled``, and not ``switched_off``."""
    if _OFF.get():
        return False
    try:
        return bool(_cfg().get("enabled", True))
    except Exception:  # noqa: BLE001 -- no config, no records
        return False


@contextmanager
def switched_off() -> Iterator[None]:
    """No record is written in this context (``scripts/simulate_social.py``, I13)."""
    token = _OFF.set(True)
    try:
        yield
    finally:
        _OFF.reset(token)


def _root() -> Path:
    """``<storage root>/telemetry`` (``engine/persistence/storage.py::data_root``)."""
    from engine.persistence.storage import data_root

    return Path(data_root()) / "telemetry"


_PROCESS_RE = re.compile(r"[^A-Za-z0-9_-]+")


def _file_name() -> str:
    """``compliance.jsonl``, or in hosted mode ``compliance-<process>.jsonl``."""
    from engine.config import hosting_enabled

    if not hosting_enabled():
        return FILE_NAME
    # The supervisor sets both per child (engine/hosting/supervisor/process.py):
    # a worker's story slug, else the child's role (`frontdoor`). Hosted only,
    # so the bus's constant may be imported here.
    from engine.games.registry import GAME_ENV_VAR
    from engine.hosting.bus import BUS_ROLE_ENV

    process = os.environ.get(GAME_ENV_VAR, "").strip() or os.environ.get(BUS_ROLE_ENV, "").strip()
    process = _PROCESS_RE.sub("", process)[:64] or "main"
    return f"compliance-{process}.jsonl"


# -- the context ---------------------------------------------------------------


def story_slug() -> str:
    """The active story's slug, or "" (never activates anything)."""
    try:
        from engine.games import registry

        manifest = registry.peek()
        return str(manifest.slug) if manifest is not None else str(registry.active_slug() or "")
    except Exception:  # noqa: BLE001 -- no story, no slug
        return ""


@contextmanager
def compliance_context(
    role: str,
    *,
    story: Optional[str] = None,
    turn: Optional[int] = None,
    session: Optional[str] = None,
) -> Iterator[dict[str, Any]]:
    """
    Run the block under ``role``; ``story``, ``turn`` and ``session`` (a raw
    session id) are the enclosing context's when None. Yields the live context
    dict, which ``record_in`` can write under after the block.

    Entering costs no I/O: the session id is hashed (and the salt read or made)
    only when a record is written (``_hashed``), so a context around a voicing
    pass or a turn moves nothing in its timing, and an "off" one never touches
    the salt (spec §7.2).
    """
    outer = _CONTEXT.get() or _EMPTY
    if session is None:
        sid, hashed = str(outer.get("sid", "")), outer.get("session")
    else:
        sid, hashed = str(session or ""), None
    ctx: dict[str, Any] = {
        "role": role if role in ROLES else "unknown",
        "story": str(outer.get("story", "") if story is None else story),
        "turn": int(outer.get("turn", 0) if turn is None else (turn or 0)),
        "sid": sid,
        "session": hashed if sid else "",
    }
    token = _CONTEXT.set(ctx)
    try:
        yield ctx
    finally:
        _CONTEXT.reset(token)


def _hashed(ctx: dict[str, Any]) -> str:
    """``ctx``'s session hash, computed on first need and kept on ``ctx``."""
    value = ctx.get("session")
    if value is None:
        value = session_hash(ctx.get("sid", "")) if enabled() else ""
        if ctx is not _EMPTY:
            ctx["session"] = value
    return str(value or "")


def current() -> dict[str, Any]:
    """The context's role, story, turn and session hash (a copy)."""
    ctx = _CONTEXT.get() or _EMPTY
    out = {key: ctx.get(key, _EMPTY[key]) for key in _EMPTY}
    out["session"] = _hashed(ctx)
    return out


def carrying(fn: Callable[..., Any], role: str = "planner") -> Callable[..., Any]:
    """``fn``, run under the caller's context with ``role`` in whatever thread runs it (spec §7.1, I9)."""
    outer = dict(_CONTEXT.get() or _EMPTY)
    outer["role"] = role if role in ROLES else "unknown"

    def run(*args: Any, **kwargs: Any) -> Any:
        token = _CONTEXT.set(dict(outer))
        try:
            return fn(*args, **kwargs)
        finally:
            _CONTEXT.reset(token)

    return run


@contextmanager
def net(name: str) -> Iterator[None]:
    """The backend calls in this block are a retry net's (``NETS``)."""
    token = _NET.set(name if name in NETS else "")
    try:
        yield
    finally:
        _NET.reset(token)


def current_net() -> str:
    return _NET.get()


# -- reducers (I8) -------------------------------------------------------------


def model_name(raw: Any) -> str:
    """The final path component of a server's model id, at most 80 characters (I8)."""
    text = str(raw or "").replace("\\", "/").rstrip("/")
    return text.rsplit("/", 1)[-1][:80]


def finish(raw: Any) -> str:
    """A finish reason in ``FINISH``, else ``other``."""
    text = str(raw or "none").strip().lower()
    return text if text in FINISH else "other"


def conformed_away(keys: Any) -> dict[str, Any]:
    """A count, the dropped keys in the closed set, and how many were not (their names never written)."""
    from engine.llm.schemas import KNOWN_TURN_KEYS

    names = [str(k) for k in (keys or [])]
    known = sorted(k for k in names if k in KNOWN_TURN_KEYS)
    return {"count": len(names), "known": known, "other": len(names) - len(known)}


def codes(values: Iterable[Any], allowed: Iterable[str]) -> list[str]:
    """``values`` held to the closed ``allowed`` set, each other one as ``other``."""
    known = set(allowed)
    return [str(v) if str(v) in known else "other" for v in (values or [])]


#: How long a reader waits for another process's salt to be written whole (tries x seconds).
_SALT_TRIES, _SALT_WAIT = 50, 0.01


def _read_or_make_salt(root: Path, path: Path) -> bytes:
    """
    The root's salt: read, or made ONCE across every process on the root (review M1): created with
    ``O_CREAT | O_EXCL`` (mode 0600), so of two workers racing to make it one writes and the other, on
    ``FileExistsError``, reads what the first wrote, waiting briefly while it is shorter than 32 bytes.
    """
    for _ in range(_SALT_TRIES):
        try:
            salt = path.read_bytes()
        except FileNotFoundError:
            salt = None
        if salt is not None and len(salt) >= 32:
            return salt
        if salt is None:
            root.mkdir(parents=True, exist_ok=True)
            fresh = os.urandom(32)
            try:
                # O_BINARY (Windows only; 0 elsewhere): without it a 0x0A byte of the salt is written
                # as CR LF, so the file's salt is not the one this process hashes with (v0.26.0 T13).
                fd = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600)
            except FileExistsError:
                continue  # another process made it: read theirs
            try:
                os.write(fd, fresh)
            finally:
                os.close(fd)
            return fresh
        time.sleep(_SALT_WAIT)  # another process is writing it
    raise OSError("the compliance salt stayed short")


def _salt() -> bytes:
    """The storage root's salt, made on first use (a double-checked lazy getter)."""
    global _SALT
    root = _root()
    key = str(root)
    held = _SALT
    if held is not None and held[0] == key:
        return held[1]
    path = root / SALT_NAME
    with _SALT_LOCK:
        held = _SALT
        if held is not None and held[0] == key:
            return held[1]
        try:
            salt = _read_or_make_salt(root, path)
        except OSError:
            # No file can be kept: a salt for this process only, so the hash
            # still names no session (it changes across a restart).
            salt = os.urandom(32)
        _SALT = (key, salt)
        return salt


def session_hash(session_id: Any) -> str:
    """Twelve hex digits of the session id under the root's salt; "" for none."""
    text = str(session_id or "")
    if not text:
        return ""
    try:
        return hashlib.sha256(_salt() + text.encode("utf-8")).hexdigest()[:12]
    except Exception:  # noqa: BLE001 -- see the module docstring
        return ""


# -- the writer ----------------------------------------------------------------

#: A ``call`` record's transports (``LMSResponse.transport`` and the route's own word).
TRANSPORTS: frozenset[str] = frozenset({"native", "openai", "ollama", "compat", ""})
#: A ``reply`` record's outcomes (spec §7.2), and a ``scene`` record's.
REPLY_OUTCOMES: frozenset[str] = frozenset({"first_pass", "corrected", "dropped_bubble", "fallback"})
SCENE_OUTCOMES: frozenset[str] = frozenset({"first_pass", "corrected", "fallback", "no_model"})
#: A ``turn`` record's retry reasons and fallbacks.
RETRY_REASONS: frozenset[str] = frozenset({"cut_short", "evaluator", "prose_check"})
FALLBACKS: frozenset[str] = frozenset({"", "llm_unavailable", "scene_receipts"})
#: The evaluator's subscores a ``turn`` record keeps (``EvaluationResult.to_dict``).
SUBSCORES: tuple[str, ...] = (
    "overall", "tone", "lore", "no_hallucinated_mechanics", "length", "valid_json", "choices", "cast", "continuity",
)
_RULE_ID = re.compile(r"^R\d{3}$")
_NAME = re.compile(r"^[a-z][a-z0-9_]{0,39}$")
_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{0,63}$")


def _closed(value: Any, allowed: frozenset[str]) -> str:
    text = str(value if value is not None else "")
    return text if text in allowed else "other"


def _name(value: Any) -> str:
    """A config-chosen name (a provider row, a profile): a short identifier, else ``other``."""
    text = str(value or "")
    return text if not text or _NAME.match(text) else "other"


def _evaluation(raw: Any) -> dict[str, Any]:
    """The subscores and ``passed``/``flag`` of ``EvaluationResult.to_dict()``, each note as its rule code."""
    from engine.agents.evaluator import note_code

    data = raw if isinstance(raw, dict) else {}
    out: dict[str, Any] = {}
    for key in SUBSCORES:
        value = data.get(key)
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            out[key] = value
    out["passed"] = bool(data.get("passed"))
    if "flag" in data:
        out["flag"] = bool(data.get("flag"))
    out["notes"] = [note_code(n) for n in (data.get("notes") or [])]
    return out


def _governance(raw: Any) -> list[str]:
    """Rule ids (``R001`` ...) from governance violations or ids; any other is ``other``."""
    out = []
    for item in raw or []:
        rule = item.get("rule") or item.get("rule_id") or item.get("id") if isinstance(item, dict) else item
        text = str(rule or "")
        out.append(text if _RULE_ID.match(text) else "other")
    return out


def _conformed(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        from engine.llm.schemas import KNOWN_TURN_KEYS

        known = sorted(str(k) for k in (raw.get("known") or []) if str(k) in KNOWN_TURN_KEYS)
        count = int(raw.get("count") or 0)
        return {"count": count, "known": known, "other": max(0, count - len(known))}
    return conformed_away(raw)


def _failure_names(raw: Any) -> list[str]:
    """Check names from the engine's own tables (``agreement.CHECKS``, the voicer's two); else ``other``."""
    known: set[str] = {"unparsed", "empty"}
    try:
        from engine.social import agreement

        known |= set(agreement.CHECKS)
    except Exception:  # noqa: BLE001 -- no social package: the voicer's two only
        pass
    return [str(v) if str(v) in known else "other" for v in (raw or [])]


def _clean(kind: str, fields: dict[str, Any]) -> dict[str, Any]:
    """Every string a model or a server could choose, reduced (I8)."""
    out = dict(fields)
    if "model" in out:
        out["model"] = model_name(out["model"])
    for key in ("provider", "profile"):
        if key in out:
            out[key] = _name(out[key])
    if "finish_reason" in out:
        out["finish_reason"] = finish(out["finish_reason"])
    if "transport" in out:
        out["transport"] = _closed(out["transport"], TRANSPORTS)
    if "net" in out:
        out["net"] = _closed(out["net"], NETS)
    if "conformed_away" in out:
        out["conformed_away"] = _conformed(out["conformed_away"])
    if "outcome" in out:
        allowed = {"call": OUTCOMES, "reply": REPLY_OUTCOMES, "scene": SCENE_OUTCOMES}.get(kind, frozenset())
        out["outcome"] = _closed(out["outcome"], allowed)
    if "evaluation" in out:
        out["evaluation"] = _evaluation(out["evaluation"])
    if "retry_reasons" in out:
        out["retry_reasons"] = codes(out["retry_reasons"], RETRY_REASONS)
    if "fallback" in out:
        out["fallback"] = _closed(out["fallback"], FALLBACKS)
    if "governance" in out:
        out["governance"] = _governance(out["governance"])
    if "failures" in out:
        out["failures"] = _failure_names(out["failures"])
    for key in ("role",):
        if key in out:
            out[key] = _closed(out[key], ROLES)
    if "session" in out:
        session = str(out["session"] or "")
        out["session"] = session if re.fullmatch(r"[0-9a-f]{12}", session) else ""
    return out


def _write(ctx: dict[str, Any], kind: str, fields: dict[str, Any]) -> None:
    if kind not in KINDS or not enabled():
        return
    try:
        row: dict[str, Any] = {
            "v": VERSION,
            "ts": round(time.time(), 3),
            "kind": kind,
            "role": ctx.get("role", "unknown"),
            "story": ctx.get("story", ""),
            "session": _hashed(ctx),
            "turn": int(ctx.get("turn", 0) or 0),
            "provider": ctx.get("provider", ""),
            "model": ctx.get("model", ""),
            "profile": ctx.get("profile", ""),
        }
        row.update(fields)
        row = _clean(kind, row)
        story = str(row.get("story") or "")
        row["story"] = story if not story or _SLUG.match(story) else "other"
        cfg = _cfg()
        max_bytes = int(cfg.get("max_bytes", DEFAULT_MAX_BYTES) or DEFAULT_MAX_BYTES)
        keep = int(cfg.get("keep", DEFAULT_KEEP) or DEFAULT_KEEP)
        directory, name = _root(), _file_name()
        from engine.persistence.jsonl import append_rotating

        with _WRITE_LOCK:
            written = append_rotating(directory, name, row, max_bytes=max_bytes, keep=keep)
        if not written:
            logger.debug("[compliance] A record was not written (operation=record, kind=%s)", kind)
    except Exception as exc:  # noqa: BLE001 -- see the module docstring
        logger.debug("[compliance] A record was not written (operation=record, kind=%s): %s", kind, exc)


def record(kind: str, **fields: Any) -> None:
    """
    One record under the current context. Never raises; does nothing when
    disabled. A ``call`` record leaves its ``provider``, ``model`` and
    ``profile`` on the live context for the records after it.
    """
    # The live dict is updated in place (the session hash, a call's model). That assumes no
    # `contextvars.copy_context().run` shares it with a parent (none in the engine; `carrying` copies).
    live = _CONTEXT.get()
    if live is not None and kind in KINDS and enabled():
        _hashed(live)  # kept on the live context, so the session is hashed once per context
    if kind == "call" and live is not None:
        for key in ("provider", "model", "profile"):
            if fields.get(key):
                live[key] = fields[key]
    _write(dict(live or _EMPTY), kind, fields)


def record_in(ctx: dict[str, Any], kind: str, **fields: Any) -> None:
    """One record under ``ctx`` (a context ``compliance_context`` yielded), after its block."""
    if ctx and kind in KINDS and enabled():
        _hashed(ctx)
    _write(dict(ctx or _EMPTY), kind, fields)


renew_after_fork(globals(), _WRITE_LOCK=threading.Lock, _SALT_LOCK=threading.Lock)


__all__ = [
    "FINISH",
    "KINDS",
    "NETS",
    "OUTCOMES",
    "ROLES",
    "carrying",
    "codes",
    "compliance_context",
    "conformed_away",
    "current",
    "current_net",
    "enabled",
    "finish",
    "model_name",
    "net",
    "record",
    "record_in",
    "session_hash",
    "story_slug",
    "switched_off",
]
