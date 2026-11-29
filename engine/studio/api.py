"""
Studio API
==========

Authoring a story from the browser: read it, edit it, generate into it, review
what the model wrote, and validate the result — without a terminal.

    GET    /api/studio/stories                 every story, with its health
    GET    /api/studio/story/<slug>            one story: its files, its paths
    GET    /api/studio/file?slug=&path=        one content file, verbatim
    PUT    /api/studio/file                    write it back, validated first
    GET    /api/studio/validate/<slug>         errors and advisories
    GET    /api/studio/drafts/<slug>           what the model has written
    POST   /api/studio/draft/accept            promote ONE draft entry
    POST   /api/studio/draft/reject            delete ONE draft entry
    POST   /api/studio/scaffold                a new story from a template
    GET    /api/studio/runs/<slug>             a story's saves (v0.26.0, the Runs tab)
    GET    /api/studio/runs/<slug>/<id>/turns[?from=&to=]    journal rows, summarised, 200 a page
    GET    /api/studio/runs/<slug>/<id>/turns/<n>            one full row and its narration
    POST   /api/studio/runs/<slug>/<id>/branch              a new save from a turn's checkpoint
    POST   /api/studio/runs/<slug>/<id>/whatif              the road not taken, projected

WHY A REVIEW QUEUE IS THE POINT. `scripts/author.py --promote` is all-or-
nothing and blind: it validates, then moves every draft into the live tree at
once. A drafting model produces content that loads, validates and plays while
doing nothing -- four such shapes were found in one nine-day draft and are now
ungrammatical -- and the ones that remain are matters of TASTE, which no
validator will ever catch. "Accept this location, rewrite that one, throw the
third away" is the missing verb.

THE TWO RAILS THIS FILE IS BUILT ON, because it writes to disk on request:

  1. **Every path is resolved inside the story's own directory** and rejected
     otherwise (`_safe_path`). A studio that can be talked into writing
     `../../engine/game/state.py` is a remote code execution bug with a nice
     front end.
  2. **Nothing is written that the engine would refuse to load.** A write is
     parsed as YAML first, and the story is validated after; a write that adds
     an error is reported rather than hidden. The editor cannot save what the
     game cannot read.

Version: v0.1.0 [2026-08-15]
"""

from __future__ import annotations

import importlib
import logging
import re
import shutil
import sys
from pathlib import Path
from typing import Any

import yaml
from flask import Blueprint, jsonify, request

from engine import yamlio
from engine.games.manifest import is_valid_slug
from engine.names import is_portable_name

logger = logging.getLogger(__name__)

BLUEPRINT_NAME = "studio"

#: Repo root. The studio only ever touches `games/` beneath it.
ROOT = Path(__file__).resolve().parents[2]
GAMES = ROOT / "games"

#: A drive-lettered path (`C:`, `c:x`, `C:/...`), refused on every platform.
_DRIVE_RE = re.compile(r"^[A-Za-z]:")

#: Extensions the editor will open. A studio that will hand back any file is a
#: file browser for the whole machine; these are the ones a story is made of.
EDITABLE = {".yaml", ".yml", ".md", ".json"}

#: Draft trees are invisible to the validator and to every loader until they are
#: promoted -- `engine/games/validation.py::DRAFTS_DIRNAME`.
DRAFTS = "drafts"


def _script_module(name: str) -> Any:
    """
    Import one of the `scripts/` CLIs, so the studio and the terminal agree.

    `scripts/` is a directory of CLIs rather than a package, so it is not on the
    import path. The insert is idempotent because this used to live inside the
    request handlers: every scaffold and every accept pushed another copy of the
    same string onto a process-wide `sys.path` that nothing ever popped.
    """
    scripts = str(ROOT / "scripts")
    if scripts not in sys.path:
        sys.path.insert(0, scripts)
    return importlib.import_module(name)


def _safe_path(slug: str, relative: str) -> Path:
    """
    Resolve ``relative`` inside ``games/<slug>/``, or raise.

    THE ONE SECURITY-SHAPED FUNCTION IN THIS FILE. `..` in a path, an absolute
    path, or a symlink pointing out of the tree all resolve to somewhere the
    studio must not write, and the check is `resolve()` then `is_relative_to`
    rather than string matching, because `games/x/../../engine` is not a
    substring anyone greps for.
    """
    # The engine's one slug allowlist, not a blocklist of separators: `D:`
    # passed `/`, `\` and a leading `.`, and resolved onto another drive
    # (v0.20.0 T2, review finding 2).
    if not is_valid_slug(slug):
        raise ValueError(f"bad slug: {slug!r}")
    base = (GAMES / slug).resolve()
    if not base.is_dir():
        raise ValueError(f"no such story: {slug!r}")
    # By spelling, on EVERY platform (v0.20.0, spec §3.4): on POSIX
    # `C:/Windows/system.ini` is a relative path inside the story and `a\b` a
    # file name, and on Windows `C:x` is drive-relative and `a\b` nested, so
    # `resolve()` let each through somewhere. A story file named like that is
    # one the other platform cannot check out.
    if "\\" in (relative or "") or _DRIVE_RE.match(relative or ""):
        raise ValueError("path uses a backslash or a drive letter")
    # Every component a portable name, the slug's own rule (`engine.names`;
    # v0.20.0 T2 re-review, N2): Windows strips a trailing dot or space, so
    # `game.yaml.` WROTE game.yaml, and a device name (`con.yaml`) opens the
    # console. `..` and `.` end in a dot, so they are refused here too.
    for part in (relative or "").split("/"):
        if part and not is_portable_name(part):
            raise ValueError(f"not a portable file name: {part!r}")
    target = (base / (relative or "")).resolve()
    if not target.is_relative_to(base):
        raise ValueError("path escapes the story directory")
    return target


def _story_files(slug: str) -> list[dict[str, Any]]:
    """Every editable file in a story, with drafts marked."""
    base = (GAMES / slug).resolve()
    rows: list[dict[str, Any]] = []
    for path in sorted(base.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in EDITABLE:
            continue
        relative = path.relative_to(base).as_posix()
        rows.append(
            {
                "path": relative,
                "bytes": path.stat().st_size,
                "draft": f"/{DRAFTS}/" in f"/{relative}",
            }
        )
    return rows


def _health(slug: str) -> dict[str, Any]:
    """Validation counts for one story. Never raises: a broken story must list."""
    try:
        from engine.games import registry, validation

        manifest = registry.get(slug)
        if manifest is None:
            return {"errors": 1, "advisories": 0, "note": "no game.yaml"}
        issues = validation.validate_story(manifest)
        return {
            "errors": len(validation.errors_only(issues)),
            "advisories": len(validation.warnings_only(issues)),
        }
    except Exception as exc:  # noqa: BLE001 -- the list must render regardless
        logger.debug("[studio] Health failed for %s: %s", slug, exc)
        return {"errors": -1, "advisories": -1, "note": str(exc)[:200]}


#: A page of the turns route (spec §6.5).
TURNS_PAGE = 200


def _store_for(slug: str) -> Any:
    """The local player's save store for ``slug`` (the one place the Runs routes find a save folder)."""
    from engine.persistence.saves import save_store_for

    return save_store_for("", slug)


def _runs_story(slug: str) -> Any:
    """The manifest of ``slug``, or None: an unknown or malformed slug is a 404 for every Runs route."""
    from engine.games import registry

    if not is_valid_slug(slug) or slug not in registry.discover():
        return None
    return registry.get(slug)


def _run_folder(store: Any, save_id: str) -> Path:
    """The save's folder through the store's own id rules (``InvalidSaveId``, a ValueError: 400), or
    FileNotFoundError when no such save is there (404)."""
    folder = Path(store.path_for(save_id))
    if not (folder / "save.json").is_file():
        raise FileNotFoundError(save_id)
    return folder


def _has_checkpoint(folder: Path, turn: Any) -> bool:
    """Whether the checkpoint file is still there (the journal's flag is as of the write; thinning
    may have dropped it since)."""
    from engine.persistence import replay

    try:
        return bool(replay.has_checkpoint(folder, int(turn)))
    except (TypeError, ValueError):
        return False


def _markers(row: dict[str, Any], folder: Path) -> list[str]:
    out: list[str] = []
    receipts = [r for r in (row.get("tool_receipts") or []) if isinstance(r, dict)]
    if any(r.get("success") is False for r in receipts):
        out.append("refused")
    evaluation = row.get("evaluation") if isinstance(row.get("evaluation"), dict) else {}
    if evaluation.get("flag") or evaluation.get("passed") is False:
        out.append("flag")
    if _int_arg(row.get("retries"), 0) > 0:
        out.append("retry")
    if row.get("llm_unavailable"):
        out.append("fallback")
    if row.get("pivotal"):
        out.append("pivotal")
    if _has_checkpoint(folder, row.get("turn")):
        out.append("checkpoint")
    return out


def _summary(row: dict[str, Any], folder: Path) -> dict[str, Any]:
    """A journal row without its heavy keys (receipts, negotiation, evaluation)."""
    chosen = row.get("chosen") if isinstance(row.get("chosen"), dict) else {}
    return {
        "turn": row.get("turn"),
        "day": row.get("day"),
        "hour": row.get("hour"),
        "location_id": row.get("location_id"),
        "label": str(chosen.get("label") or ""),
        "markers": _markers(row, folder),
        "checkpoint": _has_checkpoint(folder, row.get("turn")),
        "pivotal": bool(row.get("pivotal")),
        "receipts": len([r for r in (row.get("tool_receipts") or []) if isinstance(r, dict)]),
    }


def _journal_rows(folder: Path) -> dict[int, dict[str, Any]]:
    """Every journal row by turn (the last, if a turn was journalled twice), read-only."""
    import json

    from engine.persistence import replay

    rows: dict[int, dict[str, Any]] = {}
    for path in replay.journal_files(folder):
        with open(path, "r", encoding="utf-8") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    parsed = json.loads(line)
                    rows[int(parsed["turn"])] = parsed
                except (ValueError, KeyError, TypeError):
                    continue
    return rows


def _narration(folder: Path, turn: int) -> str:
    """The transcript's narration for ``turn`` (the last such line), or ""."""
    import json

    path = folder / "transcript.jsonl"
    found = ""
    if not path.is_file():
        return found
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            try:
                parsed = json.loads(line)
            except ValueError:
                continue
            if isinstance(parsed, dict) and parsed.get("turn") == turn:
                found = str(parsed.get("narration") or "")
    return found


def _receipt_lines(row: dict[str, Any]) -> list[str]:
    from engine.agents.prompts import summarise_receipt

    lines: list[str] = []
    for receipt in row.get("tool_receipts") or []:
        if not isinstance(receipt, dict):
            continue
        try:
            line = summarise_receipt(receipt)
        except Exception:  # noqa: BLE001 -- a summary line must never cost the panel
            line = ""
        if not line:
            ok = receipt.get("success") is not False
            line = f"{receipt.get('skill', '?')}: {'done' if ok else 'refused'}"
        lines.append(line)
    return lines


def _int_arg(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def studio_blueprint() -> Blueprint:
    """The studio's routes. Mounted only when the studio is asked for."""
    blueprint = Blueprint(BLUEPRINT_NAME, __name__)

    @blueprint.get("/api/studio/stories")
    def api_stories() -> Any:
        from engine.games import registry

        rows = []
        for slug in sorted(registry.discover()):
            manifest = registry.get(slug)
            rows.append(
                {
                    "slug": slug,
                    "title": str(getattr(manifest, "title", "") or slug),
                    "blurb": str(getattr(manifest, "blurb", "") or "").strip(),
                    "health": _health(slug),
                    "drafts": len(
                        [f for f in _story_files(slug) if f["draft"]]
                    ),
                }
            )
        return jsonify({"stories": rows})

    @blueprint.get("/api/studio/story/<slug>")
    def api_story(slug: str) -> Any:
        try:
            _safe_path(slug, "")
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 404
        from engine.games import registry

        manifest = registry.get(slug)
        return jsonify(
            {
                "slug": slug,
                "title": str(getattr(manifest, "title", "") or slug),
                "paths": dict(getattr(manifest, "paths", {}) or {}),
                "files": _story_files(slug),
                "health": _health(slug),
            }
        )

    @blueprint.get("/api/studio/file")
    def api_read() -> Any:
        try:
            path = _safe_path(request.args.get("slug", ""), request.args.get("path", ""))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        if not path.is_file() or path.suffix.lower() not in EDITABLE:
            return jsonify({"error": "not an editable file"}), 404
        return jsonify({"path": request.args.get("path", ""), "text": path.read_text(encoding="utf-8")})

    @blueprint.put("/api/studio/file")
    def api_write() -> Any:
        """
        Write a content file back, after proving the engine could read it.

        The order matters. YAML is parsed BEFORE anything touches disk, so a
        syntax error is a 400 and not a broken story. Validation runs AFTER,
        and its result is reported rather than enforced: a story mid-edit is
        allowed to be briefly wrong, but the author has to be told it is.
        """
        body = request.get_json(silent=True) or {}
        slug = str(body.get("slug") or "")
        try:
            path = _safe_path(slug, str(body.get("path") or ""))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        if path.suffix.lower() not in EDITABLE:
            return jsonify({"error": "not an editable file"}), 400

        text = str(body.get("text") or "")
        if path.suffix.lower() in {".yaml", ".yml"}:
            try:
                yamlio.safe_load(text)
            except yaml.YAMLError as exc:
                return jsonify({"error": f"not valid YAML: {exc}"}), 400
        if path.suffix.lower() == ".json":
            import json

            try:
                json.loads(text)
            except ValueError as exc:
                return jsonify({"error": f"not valid JSON: {exc}"}), 400

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

        from engine.games import caches

        # The story's content is cached per activation; an edit the author
        # cannot see the effect of is an edit they will make twice.
        try:
            caches.reset_all_caches()
        except Exception as exc:  # noqa: BLE001
            logger.debug("[studio] Cache reset failed: %s", exc)

        return jsonify({"ok": True, "health": _health(slug)})

    @blueprint.get("/api/studio/validate/<slug>")
    def api_validate(slug: str) -> Any:
        try:
            _safe_path(slug, "")
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 404
        from engine.games import registry, validation

        manifest = registry.get(slug)
        if manifest is None:
            return jsonify({"error": "no game.yaml"}), 404
        issues = validation.validate_story(manifest)
        return jsonify(
            {
                "issues": [
                    {
                        "source": i.source,
                        "ref_id": i.ref_id,
                        "message": i.message,
                        "severity": i.severity,
                    }
                    for i in issues
                ]
            }
        )

    @blueprint.get("/api/studio/drafts/<slug>")
    def api_drafts(slug: str) -> Any:
        """
        What the model has written and nobody has looked at yet.

        Each row carries its TEXT, because the whole point is to read it before
        it becomes part of the story. A list of filenames would be a worse
        version of `ls`.
        """
        try:
            base = _safe_path(slug, "")
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 404

        rows: list[dict[str, Any]] = []
        for path in sorted(base.rglob(f"{DRAFTS}/*/*")):
            if not path.is_file() or path.suffix.lower() not in EDITABLE:
                continue
            rows.append(
                {
                    "path": path.relative_to(base).as_posix(),
                    "kind": path.parent.name,
                    "text": path.read_text(encoding="utf-8"),
                }
            )
        return jsonify({"drafts": rows})

    @blueprint.post("/api/studio/draft/accept")
    def api_accept() -> Any:
        """
        Promote one draft into the live tree. The other half of a review.

        Placement is the same as ``scripts/author.py --promote`` for that
        kind — directory kinds copy the file, file kinds merge — so the
        studio and the terminal cannot disagree about where a draft lands.
        Sibling drafts are ignored: that is the point of accepting one at
        a time. Health is reported after, not enforced, matching PUT.
        """
        body = request.get_json(silent=True) or {}
        slug = str(body.get("slug") or "")
        relative = str(body.get("path") or "")
        try:
            path = _safe_path(slug, relative)
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        if f"/{DRAFTS}/" not in f"/{path.as_posix()}":
            return jsonify({"error": "only a draft may be accepted"}), 400
        if not path.is_file():
            return jsonify({"error": "no such draft"}), 404
        try:
            written = _script_module("author").Author(slug).promote_one(relative)
        except Exception as exc:  # noqa: BLE001 -- a refusal is an answer
            return jsonify({"error": str(exc)}), 400

        from engine.games import caches

        try:
            caches.reset_all_caches()
        except Exception as exc:  # noqa: BLE001
            logger.debug("[studio] Cache reset failed: %s", exc)

        live = written.relative_to(_safe_path(slug, "")).as_posix()
        return jsonify({"ok": True, "live": live, "health": _health(slug)})

    @blueprint.post("/api/studio/draft/reject")
    def api_reject() -> Any:
        """Throw one draft away. The other half of a review."""
        body = request.get_json(silent=True) or {}
        try:
            path = _safe_path(str(body.get("slug") or ""), str(body.get("path") or ""))
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        if f"/{DRAFTS}/" not in f"/{path.as_posix()}":
            return jsonify({"error": "only a draft may be rejected"}), 400
        if path.is_file():
            path.unlink()
        return jsonify({"ok": True})

    @blueprint.post("/api/studio/scaffold")
    def api_scaffold() -> Any:
        """A new story, from the same scaffolder the terminal uses."""
        body = request.get_json(silent=True) or {}
        slug = str(body.get("slug") or "").strip()
        template = str(body.get("template") or "minimal")
        title = str(body.get("title") or "").strip()
        try:
            _script_module("new_story").scaffold(slug, template=template, title=title)
        except Exception as exc:  # noqa: BLE001 -- a refusal is an answer
            return jsonify({"error": str(exc)}), 400
        return jsonify({"ok": True, "slug": slug, "health": _health(slug)})

    # -- Runs (v0.26.0 item 5): the turn journal, read-only but branch ---------------------------

    def _resolve(slug: str, save_id: str) -> tuple[Any, Any]:
        """``(store, folder)``, or ``(None, response)`` for a bad slug, a bad id or a missing save."""
        if _runs_story(slug) is None:
            return None, (jsonify({"error": f"no such story: {slug!r}"}), 404)
        store = _store_for(slug)
        try:
            return store, _run_folder(store, save_id)
        except FileNotFoundError:
            return None, (jsonify({"error": "no such save"}), 404)
        except ValueError as exc:
            return None, (jsonify({"error": str(exc)}), 400)

    @blueprint.get("/api/studio/runs/<slug>")
    def api_runs(slug: str) -> Any:
        manifest = _runs_story(slug)
        if manifest is None:
            return jsonify({"error": f"no such story: {slug!r}"}), 404
        from engine.persistence import replay

        store = _store_for(slug)
        rows = []
        for save in store.list_saves():
            try:
                origin = replay.read_branched_from(store.path_for(save.save_id))
            except ValueError:
                continue
            rows.append({
                "save_id": save.save_id,
                "name": save.player_name,
                "turns": save.turn_number,
                "updated_at": save.updated_at,
                "world_day": save.world_day,
                "branched_from": origin,
            })
        phone = bool((getattr(manifest, "paths", {}) or {}).get("social"))
        return jsonify({"slug": slug, "phone": phone, "saves": rows})

    @blueprint.get("/api/studio/runs/<slug>/<save_id>/turns")
    def api_run_turns(slug: str, save_id: str) -> Any:
        store, folder = _resolve(slug, save_id)
        if store is None:
            return folder
        by_turn = _journal_rows(folder)
        low = _int_arg(request.args.get("from"), 0)
        high = _int_arg(request.args.get("to"), 10**9)
        wanted = [n for n in sorted(by_turn) if low <= n <= high]
        page, rest = wanted[:TURNS_PAGE], wanted[TURNS_PAGE:]
        return jsonify({
            "rows": [_summary(by_turn[n], folder) for n in page],
            "total": len(wanted),
            "more": bool(rest),
            "next": rest[0] if rest else None,
        })

    @blueprint.get("/api/studio/runs/<slug>/<save_id>/turns/<int:turn>")
    def api_run_turn(slug: str, save_id: str, turn: int) -> Any:
        store, folder = _resolve(slug, save_id)
        if store is None:
            return folder
        row = _journal_rows(folder).get(turn)
        if row is None:
            return jsonify({"error": f"no journal row for turn {turn}"}), 404
        return jsonify({
            "row": row,
            "narration": _narration(folder, turn),
            "receipt_lines": _receipt_lines(row),
            "checkpoint": _has_checkpoint(folder, turn),
        })

    @blueprint.post("/api/studio/runs/<slug>/<save_id>/branch")
    def api_run_branch(slug: str, save_id: str) -> Any:
        store, folder = _resolve(slug, save_id)
        if store is None:
            return folder
        from engine.persistence import replay

        body = request.get_json(silent=True) or {}
        try:
            return jsonify({"save_id": replay.branch(store, save_id, _int_arg(body.get("turn"), -1))})
        except FileNotFoundError:
            return jsonify({"error": "no such save"}), 404
        except ValueError as exc:     # ReplayRefused: the engine's own reason, shown as it is
            return jsonify({"error": str(exc)}), 400
        except Exception as exc:  # noqa: BLE001 -- a fork that met a guard, a malformed checkpoint
            return _replay_failed("branch", exc)

    @blueprint.post("/api/studio/runs/<slug>/<save_id>/whatif")
    def api_run_whatif(slug: str, save_id: str) -> Any:
        store, folder = _resolve(slug, save_id)
        if store is None:
            return folder
        from engine.persistence import replay

        body = request.get_json(silent=True) or {}
        try:
            return jsonify(replay.whatif(store, save_id, _int_arg(body.get("turn"), -1),
                                         body.get("choice_index"), body.get("horizon_days") or 3))
        except FileNotFoundError:
            return jsonify({"error": "no such save"}), 404
        except ValueError as exc:
            return jsonify({"error": str(exc)}), 400
        except Exception as exc:  # noqa: BLE001 -- a fork that met a guard, a malformed checkpoint
            return _replay_failed("whatif", exc)

    return blueprint


def _replay_failed(operation: str, exc: Exception) -> Any:
    """
    A branch or what-if that failed past the engine's own refusals (a fork that reached a guard,
    ``ForkEscaped``; a malformed checkpoint's ``KeyError`` or gzip/JSON error): logged under a
    reference and answered as JSON, never Flask's HTML 500 page, so the Runs panel can show why
    (v0.26.0 T13, review M4). Studio is local only, so the exception's type is shown.
    """
    import secrets

    ref = secrets.token_hex(4)
    logger.exception("[studio] Replay failed (operation=%s, ref=%s)", operation, ref)
    return jsonify({"error": f"{operation} failed: {type(exc).__name__} (ref {ref})", "ref": ref}), 500


__all__ = ["BLUEPRINT_NAME", "studio_blueprint"]
