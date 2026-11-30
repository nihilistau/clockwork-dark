"""
Scene Skills
============

Answering a dealt card -- the one entry point the ``card`` intent verb resolves
through.

WHY THIS IS A SKILL AND NOT PROSE. A card's beats move meters, set flags, lock
endings and run the ending module; The Wicked Garden's whole finale is beats on
a card. AGENTS.md's first rule is that the engine resolves mechanics and the
model narrates them, so the card is resolved BEFORE a word is written and the
receipt is handed to the narrator to render.

Thin by design, exactly like its siblings in this package: bind the active
engine, call the module that owns the work (``engine/content/director.py``), and
return its receipt verbatim so a test can assert the engine did not quietly add
a number it did not show.

Version: v0.1.1 [2026-09-27]
"""

from __future__ import annotations

import json

from engine.game.engine import get_active_engine
from engine.skills.registry import AGENT_STORYTELLER, skill


@skill(
    pack="core",
    description=(
        "Answer the authored card currently in front of the player: apply the "
        "beat they chose and move to the next card in the hand. A menu card "
        "takes the id of ONE beat -- its beats are branches of a single "
        "question, and resolving them all would take every branch at once. A "
        "sequence card takes no choice. MUST call before narrating what the "
        "card's outcome was."
    ),
    category="GAME",
    trigger="optional",
    agents=[AGENT_STORYTELLER],
)
def resolve_scene_card(chosen: str = "") -> str:
    """
    Apply the chosen beat of the open scene's current card.

    Args:
        chosen: The beat id the player picked on a menu card. Empty, or the
            sentinel ``"resolve"``, for a sequence card.

    Returns:
        The director's receipt as JSON. ``ok: false`` for a beat the card does
        not carry or a resolve against a closed scene -- a refusal that reaches
        the prose through the intent machinery rather than a silent no-op.
    """
    from engine.content import director

    engine = get_active_engine()
    # The session's ledger (SessionStore sets it on the engine), as the job
    # skill passes it: a card's `ledger_fact` needs somewhere to land, and a
    # gate on `disposition` a ledger to read. None on a bare engine.
    return json.dumps(
        director.resolve(engine.state, chosen=chosen, ledger=getattr(engine, "ledger", None))
    )


@skill(
    pack="core",
    description=(
        "Begin an authored set-piece at this location: a skill gauntlet, a "
        "decision tree, a puzzle or a dice table. Only pieces whose gates are "
        "open here and now can be started. MUST call before narrating the "
        "player entering one."
    ),
    category="GAME",
    trigger="optional",
    agents=[AGENT_STORYTELLER],
)
def start_set_piece(piece_id: str = "") -> str:
    """
    Open a set-piece as the current challenge.

    Args:
        piece_id: Catalogue id, from ``set_pieces.available``.

    Returns:
        The challenge's first step as JSON, or an error result for an unknown
        or gated-shut piece.
    """
    from engine.challenges import set_pieces

    engine = get_active_engine()
    result = set_pieces.start(engine.state, piece_id)
    payload = result.to_dict()
    # `ok` is what REFUSAL_KEY_FOR_ACTION reads. ChallengeResult reports its own
    # failure as a status, and the intent layer must not have to know that.
    payload["ok"] = result.status != "error"
    if not payload["ok"]:
        payload["error"] = result.message or "the set-piece could not be started"
    return json.dumps(payload)


@skill(
    pack="core",
    description=(
        "Advance the running challenge by one step: pick an option on a "
        "gauntlet or decision tree, or answer a puzzle. MUST call before "
        "narrating the outcome of a step."
    ),
    category="GAME",
    trigger="optional",
    agents=[AGENT_STORYTELLER],
)
def resolve_challenge(choice: str = "", answer: str = "") -> str:
    """
    Advance the active challenge.

    Args:
        choice: The option id, for a gauntlet or decision tree.
        answer: Free text, for a puzzle. A puzzle is the one challenge whose
            input cannot be an enum, which is why the ``challenge`` intent verb
            carries no target list for it.

    Returns:
        The next step as JSON, with ``ok`` for the intent layer's refusal check.

    Routed through ``set_pieces.resolve`` rather than ``runner.resolve``: only
    the former grants the set-piece's terminal flag on success, and a gauntlet
    won without its flag is a gauntlet the player gets to win again.
    """
    from engine.challenges import set_pieces

    engine = get_active_engine()
    result = set_pieces.resolve(engine.state, choice=choice, answer=answer)
    payload = result.to_dict()
    payload["ok"] = result.status != "error"
    if not payload["ok"]:
        payload["error"] = result.message or "that is not a step this challenge has"
    return json.dumps(payload)


@skill(
    pack="core",
    description=(
        "Strike a bargain: offer a declared contract and seal it, making it a "
        "thread the world remembers. MUST call before narrating a deal being "
        "struck -- a promise the engine does not hold is a promise the story "
        "can quietly stop honouring three turns later."
    ),
    category="GAME",
    trigger="optional",
    agents=[AGENT_STORYTELLER],
)
def strike_bargain(template_id: str = "", sealed_by: str = "word") -> str:
    """
    Offer and seal a thread template in one call.

    Offer and seal are separate in ``engine/game/threads.py`` because
    renegotiation happens between them -- and renegotiation belongs to the
    agent pipeline, where two parties can actually argue, rather than to a
    choice chip. The player-facing verb is the simple case: this contract, as
    offered, agreed.

    Args:
        template_id: Key in the story's ``threads.yaml`` templates.
        sealed_by: The act that bound it -- word, kiss, blood, gift.

    Returns:
        The seal receipt as JSON, or ``ok: false`` for an undeclared template.
    """
    from engine.game import threads

    engine = get_active_engine()
    proposal = threads.offer(engine.state, template_id)
    if proposal is None:
        return json.dumps(
            {"ok": False, "error": f"no thread template named {template_id!r}"}
        )
    refusal = threads.strike_refusal(engine.state, template_id)
    if refusal:
        # Already struck (and, for a repeatable one, still open), or its own
        # `requires:` (a place, a price, a standing) does not hold: refused,
        # nothing sealed, and the reason says which.
        return json.dumps({"ok": False, "error": refusal})
    receipt = threads.seal(engine.state, proposal, sealed_by=sealed_by)
    receipt.setdefault("ok", True)
    return json.dumps(receipt)


@skill(
    pack="core",
    description=(
        "Renegotiate a live thread into one of its declared variants: the old contract ends "
        "as transformed and a new one is sealed in its place. The target is "
        "`thread_id/variant_id`. MUST call before narrating a bargain being reworked."
    ),
    category="GAME",
    trigger="optional",
    agents=[AGENT_STORYTELLER],
)
def renegotiate_thread(target: str = "") -> str:
    """
    Turn a sealed thread into a variant of itself (``threads.transform``).

    A variant that declares ``outcome: none`` ends a contract with no contract in its place: that
    is a cut, not a renegotiation, and it is refused BEFORE ``transform`` runs, which marks the old
    thread ``transformed`` before it seals anything.

    Args:
        target: ``thread_id/variant_id``.
    """
    from engine.game import threads

    engine = get_active_engine()
    thread_id, _, variant_id = str(target).partition("/")
    thread = threads.get(engine.state, thread_id)
    raw = (threads.templates().get(str((thread or {}).get("template"))) or {}) if thread else {}
    variant = ((raw.get("renegotiations") or {}) if isinstance(raw, dict) else {}).get(variant_id)
    if isinstance(variant, dict) and str(variant.get("outcome") or "thread").strip().lower() == threads.OUTCOME_NONE:
        return json.dumps({"ok": False, "error": "ending a sealed bargain is a cut, not a renegotiation"})
    receipt = threads.transform(
        engine.state, thread_id, variant_id, ledger=getattr(engine, "ledger", None)
    )
    if not receipt.get("ok"):
        # In words, never the receipt's ids (v0.27.0 T14): the error is the REFUSED line's reason.
        live = isinstance(receipt.get("thread"), dict) and receipt["thread"].get("status") == threads.STATUS_ACTIVE
        receipt["error"] = ("Those terms are not on the table." if live
                            else "There is no live bargain there.")
    return json.dumps(receipt)


@skill(
    pack="core",
    description=(
        "Cut a live thread with something that can sever it (an item, a law, a word): the "
        "bargain is broken and its price paid. The target is `thread_id/cutter`. MUST call "
        "before narrating a bargain being cut."
    ),
    category="GAME",
    trigger="optional",
    agents=[AGENT_STORYTELLER],
)
def cut_thread(target: str = "") -> str:
    """
    Sever a sealed thread (``threads.cut``).

    Args:
        target: ``thread_id/cutter``.
    """
    from engine.game import threads

    engine = get_active_engine()
    thread_id, _, using = str(target).partition("/")
    receipt = threads.cut(engine.state, thread_id, using=using, ledger=getattr(engine, "ledger", None))
    if not receipt.get("ok"):
        # In words, never the cutter's or the thread's id (v0.27.0 T14, `threads.cut_refusal`).
        receipt["error"] = (threads.cut_refusal(engine.state, thread_id, using)
                            or "That will not cut it.")
    return json.dumps(receipt)


@skill(
    pack="core",
    description=(
        "Swear an ending: mark it as the one the player is heading for. Soft until locked, and "
        "swearing one shuts the ones it closes. MUST call before narrating an oath being taken."
    ),
    category="GAME",
    trigger="optional",
    agents=[AGENT_STORYTELLER],
)
def swear_ending(ending_id: str = "") -> str:
    """
    Mark an ending as sworn (the ``ending_intent`` effect; the engine writes it).

    Args:
        ending_id: An eligible ending's id.
    """
    from engine.game.effects import apply_effect

    engine = get_active_engine()
    receipt = apply_effect(
        engine.state, {"type": "ending_intent", "ending": str(ending_id)},
        ledger=getattr(engine, "ledger", None),
    )
    if not receipt.get("ok", True):
        # The ending's first lock reason, as the overlay words it (`intents.overlay_refusal`), never
        # the receipt's "<id> is not eligible" (v0.27.0 T14).
        reasons = [str(r) for r in (receipt.get("reasons") or []) if str(r).strip()]
        receipt["error"] = (reasons[0].split(". ")[0].rstrip(".") + "." if reasons
                            else "That oath cannot be sworn now.")
    receipt.setdefault("ok", True)
    return json.dumps(receipt)


@skill(
    pack="core",
    description=(
        "Discharge a live thread: the contract is satisfied and stops being "
        "owed. MUST call before narrating a debt being settled."
    ),
    category="GAME",
    trigger="optional",
    agents=[AGENT_STORYTELLER],
)
def discharge_thread(thread_id: str = "", why: str = "paid") -> str:
    """
    Settle an active thread.

    The verb the player actually needs: a debt that cannot be paid is not a
    bargain, it is a trap.

    Args:
        thread_id: Id from ``threads.active``.
        why: Short reason, recorded on the thread.
    """
    from engine.game import threads

    engine = get_active_engine()
    receipt = threads.discharge(engine.state, thread_id, why=why)
    if isinstance(receipt, dict):
        receipt.setdefault("ok", True)
        return json.dumps(receipt)
    return json.dumps({"ok": bool(receipt)})
