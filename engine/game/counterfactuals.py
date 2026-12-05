"""
Counterfactual echoes (v0.26.0 item 4, spec §5.3-§5.6): at a pivotal turn, the road not taken and
the road taken are projected N in-game days with no model, and the difference is kept as engine
data, worded at the end by the story's authored templates and the engine's own labels.

A story opts in with a `counterfactuals:` block in its epilogue index; with none, nothing here
runs: no capture, no fork, no `state.counterfactuals`, no epilogue key (byte-identical, spec §9.2).
Labels are the engine's chip wording (`phrase`: "Set out for <place>", a verb's fixed words, else
`intents.describe_intent`), never the narrator's (I2).

Version: v0.1.0 [2026-11-30]
"""

from __future__ import annotations

import logging
from typing import Any, Iterator, Optional

from engine.game import fork as fork_module

logger = logging.getLogger(__name__)

#: Receipts a run keeps (spec §5.4 step 4).
KEEP = 2
#: The loader's clamps (spec §5.5); the validator reports an authored value outside them.
HORIZON = (1, 14)
ALTS = (1, 2)
SHOWN = (1, 2)
#: The fields a template may name (spec §5.6); anything else is a validator error.
TEMPLATE_FIELDS = frozenset({"not_taken", "ending", "phase", "faction", "band", "text", "day_end"})


def spec() -> dict[str, Any]:
    """The story's `counterfactuals:` block from its epilogue index, clamped; {} when absent."""
    from engine.game import epilogue

    raw = dict((epilogue.load_index() or {}).get("counterfactuals") or {})
    if not raw:
        return {}
    raw["horizon_days"] = _clamp(raw.get("horizon_days", 7), HORIZON, 7)
    raw["max_alternatives"] = _clamp(raw.get("max_alternatives", 2), ALTS, 2)
    raw["max_shown"] = _clamp(raw.get("max_shown", 2), SHOWN, 2)
    return raw


def _clamp(value: Any, bounds: tuple[int, int], default: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    return max(bounds[0], min(bounds[1], number))


def _pair(intent: dict[str, Any]) -> tuple[str, str]:
    return str(intent.get("action")), str(intent.get("target") or "")


def _offered(session: Any) -> list[dict[str, Any]]:
    """The previous payload's intent-carrying choices (read before `run_turn` replaces it)."""
    return [c for c in ((getattr(session, "last_turn", None) or {}).get("choices") or [])
            if isinstance(c, dict) and isinstance(c.get("intent"), dict)]


def wanted(session: Any, intent: Optional[dict[str, Any]]) -> bool:
    """Capture only when an opted-in story's turn has the candidate shape (spec §5.4 step 0)."""
    if not isinstance(intent, dict) or not intent.get("action"):
        return False
    chosen = _pair(intent)
    # The cheap check first, so a story that has not opted in rarely reads its index at all.
    return any(_pair(c["intent"]) != chosen for c in _offered(session)) and bool(spec())


def capture_if_needed(session: Any, intent: Optional[dict[str, Any]]) -> Optional[fork_module.PreTurn]:
    """The pre-intent capture, or None when nothing will read it (spec §5.4 step 0)."""
    if not wanted(session, intent):
        return None
    # engine.social.saves.keeps_nothing, inlined so no story's turn imports engine.social (v0.28.0 C1).
    if getattr(getattr(session, "saves", None), "keeps_nothing", False):
        return None
    return fork_module.capture(session.engine.state, session.ledger)


def may_compute(marks: dict[str, Any], *, day: int, cls: str) -> bool:
    """Doors always; otherwise one per day, (a) outranking (c) (spec §5.4 step 2)."""
    if cls == "b":
        return True
    if int(marks.get("day", -1)) != day:
        return True
    return cls == "a" and marks.get("class") == "c"


def keep(kept: list[dict[str, Any]], receipt: dict[str, Any]) -> list[dict[str, Any]]:
    """The top `KEEP` by score; a newcomer replaces the lowest only if strictly higher."""
    rows = list(kept)
    if len(rows) < KEEP:
        rows.append(receipt)
    else:
        low = min(range(len(rows)), key=lambda i: (rows[i]["score"], -rows[i]["turn"]))
        if receipt["score"] > rows[low]["score"]:
            rows[low] = receipt
    return sorted(rows, key=lambda r: (-r["score"], r["turn"]))


def phrase(state: Any, action: str, target: str) -> str:
    """The engine's own chip wording for an option (spec §5.4, I2; T6 fix round 1), never a narrator's.

    A road is "Set out for <place>" (the floor rows' words, no hours); a verb with no target its fixed
    words (`intents.ENGINE_CHOICE_WORDS`: "Pay the fine", "Serve your time"); anything else
    `intents.describe_intent` (a card beat's or a rest entry's player label, else the catalogue's).
    "" when there is nothing better than the raw id (a forage node, "forage_4"): such an option is
    never a counterfactual's road not taken, because the line could not name it.
    """
    from engine.game import intents

    if action == "travel":
        from engine.game.locations import LOCATIONS

        words = str((LOCATIONS.get(target) or {}).get("name") or "")
        words = f"Set out for {words}" if words else ""
    elif not target:
        words = intents.ENGINE_CHOICE_WORDS.get(action, "")
    else:
        words = intents.describe_intent(state, {"action": action, "target": target})
    words = " ".join(str(words or "").split())
    return "" if not words or words == target else words


def _walk_effects(node: Any) -> Iterator[dict[str, Any]]:
    """Every effect row anywhere in a bound beat (a gate's outcomes, a band's awards)."""
    if isinstance(node, dict):
        if "type" in node:
            yield node
        for value in node.values():
            yield from _walk_effects(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk_effects(value)


def _chosen_beats(state: Any, intent: dict[str, Any]) -> list[dict[str, Any]]:
    """The bound beats a `card` intent would resolve, read on the pre-intent fork; [] otherwise.

    A menu card resolves the chosen beat; a sequence card ("resolve") all of them (`deck.chosen_beats`).
    """
    if str(intent.get("action")) != "card":
        return []
    from engine.content import deck, director

    card = director.current_card(state)
    if card is None:
        return []
    return deck.chosen_beats(card, str(intent.get("target") or "") or None)


def _beat_flag(state: Any, intent: dict[str, Any], key: str) -> bool:
    beats = _chosen_beats(state, intent)
    if key == "pivotal":
        return any(bool(b.get("pivotal")) for b in beats)
    return any(e.get("type") == "ending_lock" for e in _walk_effects(beats))


def _pivotal_stage_completed(pre_state: Any, post_state: Any) -> bool:
    """A quest stage completed between the capture and now carries `pivotal: true` (spec §5.4 (a)).

    Read from the progress records (every index below `stage_index` is complete), so it needs no
    stage id on the turn's quest events (whose payload shape the goldens pin).
    """
    from engine.game.quests import load_quests, progress_records

    before = progress_records(pre_state)
    table = load_quests()
    for quest_id, record in progress_records(post_state).items():
        start = before[quest_id].stage_index if quest_id in before else 0
        stages = (table.get(quest_id) or {}).get("stages") or []
        for index in range(int(start), min(int(record.stage_index), len(stages))):
            stage = stages[index]
            if isinstance(stage, dict) and stage.get("pivotal") is True:
                return True
    return False


def classify(pre_state: Any, post_state: Any, intent: dict[str, Any],
             quest_events: list[dict[str, Any]], *, pre_ledger: Any = None,
             post_ledger: Any = None) -> str:
    """"b" a door, "a" authored pivotal, "c" a structural move, "" not a candidate (§5.4 step 1)."""
    from engine.game import endings, reputation

    if _beat_flag(pre_state, intent, "ending_lock") or (
            set(endings.eligible(pre_state, ledger=pre_ledger).eligible)
            != set(endings.eligible(post_state, ledger=post_ledger).eligible)):
        return "b"
    if _beat_flag(pre_state, intent, "pivotal") or _pivotal_stage_completed(pre_state, post_state):
        return "a"
    # (c) compares the capture with the live state after the whole turn, so a thread expiring or a
    # phase crossing during the intent's own hours counts too: "this turn's receipts" (spec §5.4),
    # read as the turn's net change.
    pre_threads = {t.get("id"): t.get("status") for t in pre_state.threads}
    moved_thread = any(pre_threads.get(t.get("id")) != t.get("status") for t in post_state.threads)
    moved_band = any(reputation.standing_id(pre_state, f) != reputation.standing_id(post_state, f)
                     for f in reputation.faction_ids())
    if (moved_thread or moved_band or set(post_state.arcs_unlocked) != set(pre_state.arcs_unlocked)
            or post_state.evil_phase != pre_state.evil_phase):
        return "c"
    return ""


def _legal(state: Any, action: str, target: str) -> bool:
    from engine.game import intents

    verb = intents.find_verb(intents.legal_intents(state), action)
    return verb is not None and (not verb.targets or target in verb.targets)


def run_pass(session: Any, pre: Optional[fork_module.PreTurn], intent: dict[str, Any],
             quest_events: list[dict[str, Any]],
             receipts: Optional[list[dict[str, Any]]] = None) -> Optional[dict[str, Any]]:
    """After `_evaluate_quests`, before the payload (spec §5.5). At most one per turn.

    `receipts` are the chosen intent's own: a candidate's intent resolved (every receipt a
    success, spec §5.4 step 1). None skips that check (a caller with no turn behind it).
    """
    from engine.game.effects import apply_effect

    if pre is None or not intent:
        return None
    if receipts is not None and not (receipts and all(r.get("success") for r in receipts)):
        return None
    sp = spec()
    if not sp:
        return None
    state = session.engine.state
    base = fork_module.fork(pre)
    cls = classify(base.state, state, intent, quest_events, pre_ledger=base.ledger,
                   post_ledger=session.ledger)
    marks = dict(state.counterfactuals or {})
    if not cls or not may_compute(marks, day=int(state.world_day), cls=cls):
        return None
    chosen = _pair(intent)
    alts: list[tuple[str, str]] = []
    for choice in _offered(session):
        pair = _pair(choice["intent"])
        if pair != chosen and pair not in alts and _legal(base.state, *pair) and phrase(base.state, *pair):
            alts.append(pair)
    alts = alts[: sp["max_alternatives"]]
    if not alts:
        return None
    taken = fork_module.fork(pre)
    fork_module.apply_intent(taken, {"action": chosen[0], "target": chosen[1]})
    fork_module.step(taken, sp["horizon_days"])
    best: Optional[dict[str, Any]] = None
    for action, target in alts:
        other = fork_module.fork(pre)
        fork_module.apply_intent(other, {"action": action, "target": target})
        fork_module.step(other, sp["horizon_days"])
        deltas = fork_module.diff(taken, other)
        points = fork_module.score(deltas)
        if points and (best is None or points > best["score"]):
            best = {"turn": int(state.turn_number), "day": int(state.world_day),
                    "horizon_days": sp["horizon_days"], "projection": "engine", "score": points,
                    "taken": {"action": chosen[0], "target": chosen[1], "label": phrase(base.state, *chosen)},
                    "not_taken": {"action": action, "target": target, "label": phrase(base.state, action, target)},
                    "deltas": [d.to_dict() for d in deltas]}
    apply_effect(state, {"type": "counterfactual", "op": "mark_day", "day": int(state.world_day), "class": cls})
    if best is not None:
        apply_effect(state, {"type": "counterfactual", "op": "keep", "receipt": best})
    return best


def render_lines(state: Any, sp: dict[str, Any]) -> list[str]:
    """The kept receipts, highest score first, at most `max_shown`, each worded by the template of its
    strongest delta: the story's words, the engine's labels, the receipt's facts (spec §5.6)."""
    from engine.game import reputation

    if not sp:
        return []
    order = list(fork_module.SIGNALS)
    templates = sp.get("text") or {}
    lines: list[str] = []
    for receipt in sorted((state.counterfactuals or {}).get("kept") or [],
                          key=lambda r: (-r["score"], r["turn"]))[: sp["max_shown"]]:
        deltas = sorted((d for d in receipt.get("deltas") or [] if d.get("signal") in fork_module.SIGNALS),
                        key=lambda d: (-fork_module.SIGNALS[d["signal"]], order.index(d["signal"])))
        if not deltas or deltas[0]["signal"] not in templates:
            continue
        top = deltas[0]
        fields = {"not_taken": receipt["not_taken"]["label"], "ending": top.get("text", ""),
                  "phase": str(top.get("not_taken") or ""),
                  "faction": reputation.faction_name(str(top.get("id") or "")) if top["signal"] == "standing" else "",
                  "band": top.get("text", ""),
                  "text": top.get("text", ""), "day_end": int(receipt["day"]) + int(receipt["horizon_days"])}
        lines.append(str(templates[top["signal"]]).format_map(fields))
    return lines


__all__ = [
    "ALTS",
    "HORIZON",
    "KEEP",
    "SHOWN",
    "TEMPLATE_FIELDS",
    "capture_if_needed",
    "classify",
    "keep",
    "may_compute",
    "phrase",
    "render_lines",
    "run_pass",
    "spec",
    "wanted",
]
