"""
Forks of a captured pre-intent state, stepped headless with no model (v0.26.0 item 4, spec §5.1).

A fork is `GameState.from_dict(capture)` with its own ledger copy and a new session id, so it can
never reach the live run: every session-reached side effect raises `ForkEscaped` under `forking()`.
Survival is held and the cut is fixed, so two forks stepped alike are comparable. A fork deals no
card, runs no patrol, no authored consequence and no negotiation (NOT WIRED, docs/GOVERNANCE.md).
`FORKING` is a ContextVar, so the guards hold on the forking thread only: a thread or pool started
inside `forking()` gets a fresh context and reads it false (a fork starts none: it runs no model).

Version: v0.1.0 [2026-11-16]
"""

from __future__ import annotations

import copy
import uuid
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any, Iterator, Optional

from engine.game.forkstate import FORKING

#: Signals a 24-hour and a 1-hour cut may disagree on (spec §5.2's two recorded cut-dependent paths:
#: a fire-once `when:` declared event inside a multi-day step, journalled into `moved` once per day
#: crossed, and the rumour tier read at a step's end, which reaches `moved` too). `clock` is the
#: brief's: a beat whose condition reads a value sampled at a step's end can fire in one cut only.
#: The flagship's seven days showed neither. The cut is fixed per story, never tuned (§5.2).
CUT_DEPENDENT: frozenset[str] = frozenset({"moved", "clock"})
#: The closed set of signals `diff` reads (spec §5.3), with their weights.
SIGNALS: dict[str, int] = {"ending_closer": 5, "ending_further": 5, "phase": 4, "thread": 3, "stage": 3,
                           "standing": 2, "clock": 2, "law": 2, "moved": 1}
MOVED_CAP = 3


@dataclass(frozen=True)
class PreTurn:
    """The captured pre-intent state (`to_save_dict()`) and ledger (`to_dict()`), spec §5.4 step 0."""

    state: dict[str, Any]
    memory: dict[str, Any]


@dataclass
class Fork:
    """One headless projection: its own state, its own ledger, never a session's."""

    state: Any
    ledger: Any
    steps: int = 0
    receipts: list[dict[str, Any]] = field(default_factory=list)


@dataclass(frozen=True)
class Delta:
    """One signal that differs between fork A (taken) and fork B (not taken)."""

    signal: str
    id: str
    taken: Any
    not_taken: Any
    text: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {"signal": self.signal, "id": self.id, "taken": self.taken, "not_taken": self.not_taken,
                **({"text": self.text} if self.text else {})}


def capture(state: Any, ledger: Any) -> PreTurn:
    """The pre-intent state and ledger, serialised (spec §5.4 step 0). Reads only."""
    return PreTurn(state.to_save_dict(), ledger.to_dict())


def fork(pre: PreTurn) -> Fork:
    """A new state and ledger from a capture, under a new session id (`fork-<hex>`)."""
    from engine.game.state import GameState
    from engine.memory.ledger import StoryLedger

    state = GameState.from_dict(copy.deepcopy(pre.state))
    state.session_id = f"fork-{uuid.uuid4().hex[:12]}"
    return Fork(state=state, ledger=StoryLedger.from_dict(copy.deepcopy(pre.memory)))


@contextmanager
def forking() -> Iterator[None]:
    """The fork's scope: every guarded side effect raises, survival is held, dice must be seeded."""
    token = FORKING.set(True)
    try:
        yield
    finally:
        FORKING.reset(token)


def cut_hours() -> float:
    """`world.tick_hours` clamped to [1, 24]; 1 when the story ticks nothing (spec §5.1, M5)."""
    from engine.scenes.default_state import nominal_tick_hours

    hours = float(nominal_tick_hours() or 0.0)
    return 1.0 if hours <= 0 else max(1.0, min(24.0, hours))


def apply_intent(fk: Fork, intent: dict[str, Any]) -> list[dict[str, Any]]:
    """The intent alone, headless (spec §5.1, I4): no authored consequence, patrol, deck or narration."""
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game.engine import GameEngine

    with forking():
        receipts = [dict(r, projection="engine") for r in execute_intent(intent, GameEngine(fk.state))]
    fk.receipts.extend(receipts)
    return receipts


def step(fk: Fork, days: int, *, cut: Optional[float] = None) -> int:
    """Advance `days` in fixed cuts; evaluate quests once per in-game midnight crossed. Returns steps.

    Never calls `WorldSim.on_tick` (spec §5.2 trap 2), deals no card and runs no patrol.
    """
    from engine.game.clock import advance_time
    from engine.game.quests import QuestEngine

    size = float(cut or cut_hours())
    remaining, steps = float(days) * 24.0, 0
    with forking():
        while remaining > 1e-9:
            hours = min(size, remaining)
            day = fk.state.world_day
            advance_time(fk.state, hours)
            remaining -= hours
            steps += 1
            if fk.state.world_day != day:
                QuestEngine.evaluate(fk.state, fk.ledger)
    fk.steps += steps
    return steps


def _shown_endings(fk: Fork) -> tuple[dict[str, float], set[str]]:
    """Scores, and the endings a fork shows as open: `eligible`, the fail-forward left out (§5.3)."""
    from engine.game import endings

    report = endings.eligible(fk.state, ledger=fk.ledger)
    return dict(report.scores), {e for e in report.eligible if e != report.fail_forward}


def diff(a: Fork, b: Fork) -> list[Delta]:
    """What differs between fork A (taken) and fork B (not taken), over the closed signal set.

    Names no ending fork A does not already show as open (spec §5.3). Not read-only:
    `endings.eligible` can create each fork's empty `quests._meta` block (the quest predicates'
    get-or-create, CLAUDE.md's deferred row), so never call it on a state meant to stay pristine.
    """
    from engine.game import endings, reputation

    out: list[Delta] = []
    scores_a, shown = _shown_endings(a)
    scores_b, _ = _shown_endings(b)
    table = endings.declared() or {}
    for ending_id in sorted(shown):
        sa, sb = scores_a.get(ending_id, 0.0), scores_b.get(ending_id, 0.0)
        if sa != sb:
            label = str((table.get(ending_id) or {}).get("label") or ending_id)
            out.append(Delta("ending_closer" if sb > sa else "ending_further", ending_id, sa, sb, label))
    if a.state.evil_phase != b.state.evil_phase:
        out.append(Delta("phase", "", a.state.evil_phase.value, b.state.evil_phase.value))
    for faction in reputation.faction_ids():
        ba, bb = reputation.standing_id(a.state, faction), reputation.standing_id(b.state, faction)
        if ba != bb:
            out.append(Delta("standing", faction, ba, bb, reputation.standing(b.state, faction)))
    status_a = {t.get("id"): t.get("status") for t in a.state.threads}
    status_b = {t.get("id"): t.get("status") for t in b.state.threads}
    for tid in sorted(set(status_a) | set(status_b), key=str):
        if status_a.get(tid) != status_b.get(tid):
            out.append(Delta("thread", str(tid), status_a.get(tid), status_b.get(tid)))
    out += _flag_deltas(a, b, _beat_prefix(), "clock")
    out += _stage_deltas(a, b)
    held_a, held_b = bool((a.state.law or {}).get("custody")), bool((b.state.law or {}).get("custody"))
    if held_a != held_b:
        out.append(Delta("law", "custody", held_a, held_b))
    out += _wanted_deltas(a, b)
    moved_a = {str(m.get("text") or "") for m in getattr(a.state, "moved", []) or []}
    moved_b = [str(m.get("text") or "") for m in getattr(b.state, "moved", []) or []]
    for text in [t for t in moved_b if t and t not in moved_a][:MOVED_CAP]:
        out.append(Delta("moved", "", False, True, text))
    return out


def _wanted_deltas(a: Fork, b: Fork) -> list[Delta]:
    """The `law` signal's other half (spec §5.3, v0.26.0 T13 review M2): the face worn's wanted band,
    per jurisdiction, in one fork only -- the poster's own reading (`GameState._law_block`). Nothing for a
    story with no Law, so a Law-less story's deltas are unchanged."""
    from engine.world import law as law_module

    if not law_module.declared():
        return []
    out: list[Delta] = []
    for name in sorted(law_module.load_spec().get("jurisdictions") or {}):
        band_a = law_module.wanted_band(a.state, law_module.current_guise(a.state), name)
        band_b = law_module.wanted_band(b.state, law_module.current_guise(b.state), name)
        if band_a != band_b:
            out.append(Delta("law", f"wanted:{name}", band_a, band_b, band_b))
    return out


def _beat_prefix() -> str:
    from engine.game.clocks import BEAT_FLAG_PREFIX

    return BEAT_FLAG_PREFIX


def _flag_deltas(a: Fork, b: Fork, prefix: str, signal: str) -> list[Delta]:
    fa = {k for k, v in a.state.flags.items() if v and k.startswith(prefix)}
    fb = {k for k, v in b.state.flags.items() if v and k.startswith(prefix)}
    return [Delta(signal, k, k in fa, k in fb) for k in sorted(fa ^ fb)]


def _stage_deltas(a: Fork, b: Fork) -> list[Delta]:
    """A stage completed in one fork only. `stage_index` is the stage in play, so every index below
    it is complete (`QuestEngine` bumps it past the last stage on completion, `quests.py`)."""
    from engine.game.quests import progress_records

    def done(fk: Fork) -> set[tuple[str, int]]:
        return {(qid, i) for qid, rec in progress_records(fk.state).items() for i in range(int(rec.stage_index))}

    da, db = done(a), done(b)
    return [Delta("stage", f"{q}:{i}", (q, i) in da, (q, i) in db) for q, i in sorted(da ^ db)]


def score(deltas: list[Delta]) -> int:
    """The divergence score: a weighted count, `moved` capped at three (spec §5.3). An int sum."""
    moved = min(MOVED_CAP, sum(1 for d in deltas if d.signal == "moved"))
    return moved + sum(SIGNALS[d.signal] for d in deltas if d.signal != "moved")


__all__ = [
    "CUT_DEPENDENT",
    "Delta",
    "Fork",
    "MOVED_CAP",
    "PreTurn",
    "SIGNALS",
    "apply_intent",
    "capture",
    "cut_hours",
    "diff",
    "fork",
    "forking",
    "score",
    "step",
]
