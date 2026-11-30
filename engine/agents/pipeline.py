"""
The Multi-Agent Turn
====================

plan → negotiate → govern → commit, in front of narration.

WHAT RAN BEFORE. Two agents, strictly sequential and one-directional: the
narrator ran to completion and committed, then the second agent was handed the
finished prose and allowed to react to it. Neither produced a proposal, neither
could object to the other, and the only shared artifact was already-written
``GameState``. ``plan.py``, ``negotiate.py``, ``knowledge.py`` and ``roster.py``
were all built and tested against that gap and nothing called them.

WHAT RUNS NOW, for a story that declares two or more agents:

    1. PLAN      each agent proposes, from the same pre-commit state and the
                 same player action, seeing only what its scopes allow
    2. NEGOTIATE the story's rule table decides whose intent leads, which
                 choices reach the player, and what each side gives up
    3. GOVERN    the PHASE_COMMIT chain reviews the reconciled proposals while
                 they are still proposals, and a hook may veto the
                 turn's effects outright
    4. COMMIT    the accepted effects are applied ONCE, atomically, through the
                 single writer, with the proposing agent recorded
    5. NARRATE   downstream and unchanged, except that it now knows the answer

The ordering is the point. An agent that has already written cannot be argued
with, so nothing is written until the argument is over.

ONE COMMIT, NOT TWO. Every accepted effect lands inside one
``StateTransaction``. A negotiation that half-applied -- the character's regard
moved, the world's consequence did not -- would leave a state neither agent
proposed and no rule produced.

INERT WITHOUT TWO NEGOTIATORS. A story declaring fewer than two PIPELINE
participants gets ``ran=False`` and the caller keeps the path it had. All four
shipped games ship an ``agents.yaml`` now, and the count is of participants
rather than of declared agents on purpose: the flagship's roster names its
narrator and its companion, but the companion is ``pipeline: false`` -- it
speaks after narration through the assistant director -- so the flagship
keeps the single-agent turn it always had, one participant against a threshold
of two. The Wicked Garden (gm + sophia), dev-story (world + sophia) and NEON
CITY (gm + ghost) each declare two participants and a rule table, so this
pipeline is the turn for three of the four.

Version: v0.2.0 [2026-08-13]
"""

from __future__ import annotations

import logging
import re
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from engine.agents.negotiate import NegotiatedTurn, Negotiator
from engine.agents.plan import AgentPlan
from engine.agents.planner import plan_for

logger = logging.getLogger(__name__)

#: Below this, there is nobody to negotiate with. A single PARTICIPANT is a
#: narrator, and running a negotiation against itself would spend a model call
#: to reach the conclusion it started from. Counted over the roster's
#: ``pipeline_agents()``, not its whole cast: a ``pipeline: false`` agent is
#: declared identity, not a negotiator.
MIN_AGENTS = 2


@dataclass
class PipelineResult:
    """Everything the turn needs to know about what the agents agreed."""

    ran: bool = False
    turn: NegotiatedTurn = field(default_factory=NegotiatedTurn)
    plans: dict[str, AgentPlan] = field(default_factory=dict)
    #: Receipts from the one writer, in application order.
    receipts: list[dict[str, Any]] = field(default_factory=list)
    #: Writes an agent asked for and did not get, from either the plan filter or
    #: the store's own ACL.
    refused: list[dict[str, Any]] = field(default_factory=list)
    #: Non-empty when a PHASE_COMMIT governor vetoed the turn: nothing was
    #: applied, every proposed write is in ``refused``, and the negotiated turn
    #: is marked blocked so the narrator declines in fiction.
    veto: str = ""

    @property
    def lead(self) -> str:
        return self.turn.lead

    def speaker(self) -> Optional[AgentPlan]:
        """
        The plan carrying a spoken line, if any.

        There is at most one: a turn with two characters talking over each other
        is a turn the negotiator was supposed to resolve.
        """
        for plan in self.turn.accepted.values():
            if plan.line:
                return plan
        return None

    def to_dict(self) -> dict[str, Any]:
        """
        The turn journal's view.

        ``include_private`` is deliberately not passed: this dict is logged,
        shipped in the turn payload and sent to telemetry, and a private motive
        that reaches any of those is one the other agent can eventually read.
        """
        return {
            "ran": self.ran,
            **self.turn.to_dict(),
            "plans": [p.to_dict() for p in self.plans.values()],
            "receipts": list(self.receipts),
            "refused": list(self.refused),
            "veto": self.veto,
        }


def _gather(
    roster: Any,
    state: Any,
    player_action: str,
    llm_fn: Optional[Callable[..., Any]],
) -> dict[str, AgentPlan]:
    """
    Every agent's proposal, planned concurrently.

    Concurrent because the plans are independent by construction -- each sees
    the same pre-commit state and neither sees the other, which is what makes
    negotiation meaningful. Running them in series would add a full model wait
    to every turn for no ordering benefit.

    A thread pool rather than the media queue: these are blocking HTTP calls to
    LM Studio, and the lane config (`llm.lanes`) is what actually bounds
    concurrency against the model server.

    Only pipeline participants plan. A ``pipeline: false`` agent (the
    flagship's companion) gets its turn elsewhere, after narration, and asking
    it for a proposal here would be a model call the negotiator ignores.
    """
    specs = list(roster.pipeline_agents())
    policy = roster.knowledge()

    def _one(spec: Any) -> tuple[str, AgentPlan]:
        return spec.id, plan_for(spec, state, player_action, policy=policy, llm_fn=llm_fn)

    # Every plan's model call is recorded as the `planner`'s (v0.26.0 item 6,
    # spec §7.1, I9), under the turn's story, number and session: carried
    # into a pool thread the way the held lane is, since it copies no
    # ContextVar. Metadata only; the plan itself is untouched.
    from engine.telemetry import compliance

    if len(specs) == 1:
        return dict([compliance.carrying(_one)(specs[0])])

    # A hosted turn holds its narration ticket from admission on (spec §5.3),
    # and a pool thread copies no ContextVar: carried, a planner on the
    # narration lane shares the turn's ticket instead of queueing behind it
    # for the whole queue wait. Local mode holds nothing: `_one` unchanged.
    from engine.llm.gate import carrying_held_lane

    with ThreadPoolExecutor(max_workers=len(specs)) as pool:
        return dict(pool.map(carrying_held_lane(compliance.carrying(_one)), specs))


def _govern_commit(
    state: Any,
    turn: NegotiatedTurn,
    plans: dict[str, AgentPlan],
    governance: Any = None,
) -> str:
    """
    Run the PHASE_COMMIT governance chain over the reconciled turn.

    This is the call that did not exist: ``GovernancePipeline.run_commit`` and
    the ``governance.commit`` config key were both shipped, and nothing invoked
    the one phase with veto authority. It runs here, BEFORE the transaction, so
    a hook reviews proposals while they are still proposals -- a redirect
    clears the offending plans' effects (which is why ``proposed`` is gathered
    after this call), and a veto stops the commit entirely.

    Args:
        governance: Explicit pipeline, overriding the configured one. Tests use
            this to exercise one hook in isolation.

    Returns:
        The veto reason, or "" when the turn may commit. Never raises: the
        chain already skips a hook that throws, so an exception here means the
        pipeline could not be BUILT at all, and an unbuildable governance
        config must not cost the player the turn.
    """
    try:
        from engine.agents.governance import TurnContext, get_governance

        pipeline = governance if governance is not None else get_governance()
        ctx = TurnContext(state=state, plans=dict(plans), negotiated=turn)
        ctx = pipeline.run_commit(ctx)
        return str(ctx.veto or "")
    except Exception as exc:  # noqa: BLE001 -- see docstring
        logger.warning(
            "[pipeline] Commit governance unavailable, proceeding "
            "(operation=_govern_commit): %s",
            exc,
        )
        return ""


def _commit(
    state: Any,
    turn: NegotiatedTurn,
    *,
    plans: Optional[dict[str, AgentPlan]] = None,
    ledger: Any = None,
    governance: Any = None,
) -> tuple[list, list, str]:
    """
    Apply every accepted plan's effects, atomically, through the one writer.

    The PHASE_COMMIT governance chain runs first, before the transaction opens:
    it is the one chain with authority over whether these proposals are applied
    at all (engine/agents/governance.py::run_commit). A veto marks the turn
    blocked and refuses every proposed write; nothing is applied, so there is
    nothing to roll back.

    ``by=`` carries the proposing agent into the state store, so its per-value
    ``owners`` ACL sees who asked and the receipt records it. An effect the store
    refuses comes back as a receipt with ``ok: False`` and is collected as a
    refusal rather than discarded -- the plan filter catches most of these
    first, and the two together are belt and braces on the one permission that
    can quietly close an ending.
    """
    from engine.game import effects as effects_module
    from engine.game.transaction import StateTransaction

    receipts: list[dict[str, Any]] = []
    refused: list[dict[str, Any]] = []

    veto = _govern_commit(state, turn, plans or {}, governance)

    # A turn a governor BLOCKED writes nothing, same as a veto. `negotiate`
    # can mark a turn blocked without returning early -- the caller still needs
    # choices and a lead so it can decline in fiction rather than show an
    # out-of-character refusal -- and that used to leave every plan's `effects`
    # sitting on `turn.accepted` for the loop below to apply.
    if veto or turn.blocked:
        why = f"vetoed: {veto}" if veto else "blocked"
        turn.blocked = True
        turn.block_reason = turn.block_reason or veto
        for agent, plan in turn.accepted.items():
            for effect in plan.effects:
                refused.append({"agent": agent, **effect.to_effect(), "why": why})
        logger.warning(
            "[pipeline] Turn blocked, nothing applied (operation=_commit, "
            "reason=%s, refused=%d)",
            turn.block_reason or why,
            len(refused),
        )
        return receipts, refused, veto

    # Gathered AFTER governance: a redirected plan's effects were cleared by
    # the chain, and applying a list snapshotted before it would re-apply the
    # exact writes the redirect dropped.
    proposed = [
        (agent, effect)
        for agent, plan in turn.accepted.items()
        for effect in plan.effects
    ]
    if not proposed:
        return receipts, refused, ""

    tx = StateTransaction(state)
    try:
        for agent, effect in proposed:
            payload = effect.to_effect()
            if effect.reason:
                payload["why"] = effect.reason
            receipt = effects_module.apply_effect(
                state, payload, ledger=ledger, by=agent, turn=state.turn_number
            )
            receipt["agent"] = agent
            receipts.append(receipt)
            if not receipt.get("ok", True):
                refused.append({"agent": agent, **payload, "why": receipt.get("text", "")})
        tx.commit()
    except Exception:
        # A commit that raised halfway leaves state neither agent proposed.
        tx.rollback()
        logger.exception("[pipeline] Commit failed, rolled back (operation=_commit)")
        raise

    logger.info(
        "[pipeline] Committed (operation=_commit, effects=%d, refused=%d)",
        len(receipts),
        len(refused),
    )
    return receipts, refused, ""


def run_pipeline(
    state: Any,
    player_action: str,
    *,
    ledger: Any = None,
    llm_fn: Optional[Callable[..., Any]] = None,
    roster: Any = None,
    governance: Any = None,
) -> PipelineResult:
    """
    Plan, negotiate, govern and commit, ahead of narration.

    Args:
        state: The live game state. Written only in the commit phase.
        player_action: What the player did, which both agents plan against.

    Returns:
        ``ran=False`` for a story with fewer than two pipeline participants,
        with everything else empty. Never raises for an agent-side failure: a model
        outage produces silent plans and a turn that still happens.
    """
    if roster is None:
        try:
            from engine.state.active import active_roster

            roster = active_roster()
        except Exception as exc:  # noqa: BLE001 -- never block a turn on the roster
            logger.debug("[pipeline] No roster available: %s", exc)
            roster = None

    participants = roster.pipeline_agents() if roster else []
    if len(participants) < MIN_AGENTS:
        return PipelineResult(ran=False)

    plans = _gather(roster, state, player_action, llm_fn)
    negotiator = Negotiator(roster.rules, owned_voices=roster.owned_voices())
    turn = negotiator.negotiate(plans)

    receipts, refused, veto = _commit(
        state, turn, plans=plans, ledger=ledger, governance=governance
    )
    # Writes the plan filter refused before they ever reached the store.
    for plan in plans.values():
        for row in plan.refused:
            refused.append({"agent": plan.agent, **row})

    logger.info(
        "[pipeline] Turn negotiated (operation=run_pipeline, lead=%s, agents=%d, "
        "resolutions=%d, blocked=%s, veto=%s)",
        turn.lead,
        len(plans),
        len(turn.resolutions),
        turn.blocked,
        bool(veto),
    )
    return PipelineResult(
        ran=True, turn=turn, plans=plans, receipts=receipts, refused=refused, veto=veto
    )


def _committed(receipt: dict[str, Any]) -> str:
    """
    One committed value, as the narrator may see it.

    Honours the receipt's ``visibility``, which exists for exactly this and was
    ignored: every committed value printed ``name after``, so a VEILED meter
    reached the narrator as an integer. Veiled renders its band word; hidden
    renders nothing at all.
    """
    if not receipt.get("ok", True) or not receipt.get("name"):
        return ""
    name = str(receipt["name"])
    visibility = str(receipt.get("visibility") or "public")
    if visibility == "hidden":
        return ""
    if visibility == "veiled":
        try:
            from engine.state.active import active_schema

            spec = active_schema().get(name)
            label = spec.display_label.lower() if spec is not None else name
            band = spec.band(float(receipt.get("after") or 0)) if spec is not None else ""
        except Exception as exc:  # noqa: BLE001 -- a band is not worth a turn
            logger.debug("[pipeline] No band for %s: %s", name, exc)
            return ""
        return f"{label} now {band}" if band else ""
    return f"{name} {receipt.get('after', '?')}"


def narration_block(result: PipelineResult) -> str:
    """
    What the negotiation decided, as a prompt block for the narrator.

    This is the seam that makes the pipeline worth having: the narrator writes
    ONCE, knowing what the other agent decided and what it gave up, rather than
    writing first and having a second agent comment afterwards.

    Deliberately carries beats and lines, never ``private``. A narrator that
    could read the character's real motive would narrate it, and the knowledge
    partition would be decorative.
    """
    if not result.ran or not result.turn.accepted:
        return ""

    lines: list[str] = ["THIS TURN HAS ALREADY BEEN AGREED. Narrate it; do not re-decide it."]
    if result.turn.lead:
        lines.append(f"Leading: {result.turn.lead}.")
    for beat in result.turn.beats:
        lines.append(f"- {beat}")

    speaker = result.speaker()
    if speaker is not None and speaker.line:
        lines.append(
            f"{speaker.agent} speaks. Use these words exactly as they are; do "
            f"not paraphrase them:\n\"{speaker.line}\""
        )

    if result.receipts:
        moved = [line for line in (_committed(r) for r in result.receipts) if line]
        if moved:
            lines.append("Already applied, narrate as done: " + ", ".join(moved))

    # WHAT THE OTHER SIDE GAVE UP. `Resolution` was recorded and never read by
    # anything the narrator could see: it carries the rule that decided the
    # turn, who won, who yielded, and the DETAIL THE AUTHOR WROTE for that rule
    # ("her scene completes; the world's event becomes its aftermath"). Its own
    # docstring says that without it "the only evidence is prose that reads
    # slightly differently" -- which the prose could not do, having never been
    # told. This is the line that makes a negotiated turn legible as fiction
    # rather than as a turn that merely came out a particular way.
    #
    # Only resolutions with a LOSER. The confidence fallback records a winner
    # and nobody yielding, and dressing that as a concession would have the
    # narrator dramatise a sacrifice that did not happen.
    #
    # `rule.detail` is authored in the story's negotiation table, not derived
    # from any agent's `private` -- checked before this was written, because a
    # block that leaks a motive makes the knowledge partition decorative.
    yielded = [r for r in result.turn.resolutions if r.loser]
    if yielded:
        lines.append(
            "WHAT GAVE WAY, and it must be SHOWN, not said -- a gesture, a "
            "half-started sentence, a look held too long. Do not report it, and "
            "never name the rule:"
        )
        for res in yielded:
            detail = str(res.detail or "").strip()
            lines.append(f"- {res.loser} yielded to {res.winner}" + (f": {detail}" if detail else ""))

    if result.turn.blocked:
        lines.append(
            "The direction the player asked for is refused. Decline IN FICTION -- "
            "something in the world gets in the way. Never break frame."
        )

    return "\n".join(lines)


def _words(text: Any) -> tuple[str, ...]:
    """A choice's text as casefolded words, punctuation and spacing ignored."""
    return tuple(re.findall(r"[^\W_]+", str(text or "").casefold()))


def _contains(outer: tuple[str, ...], inner: tuple[str, ...]) -> bool:
    """Whether ``inner``'s words appear whole and in order inside ``outer``."""
    if not inner or len(inner) > len(outer):
        return False
    return any(outer[i:i + len(inner)] == inner for i in range(len(outer) - len(inner) + 1))


def _shadows_narrated(agent_row: dict[str, Any], narrated: list[dict[str, Any]]) -> bool:
    """
    Whether an agent's (intent-less) choice duplicates a narrator choice.

    Any narrator choice with the same words; an INTENT-BEARING one whose words
    contain the agent's whole, whose words the agent's contain with at most
    one word added, or whose intent target is exactly the agent's words.
    ``merge_choices`` states the rule.
    """
    mine = _words(agent_row.get("text"))
    if not mine:
        return False
    for row in narrated:
        theirs = _words(row.get("text"))
        if mine == theirs:
            return True
        intent = row.get("intent")
        if not isinstance(intent, dict) or not intent:
            continue
        if _contains(theirs, mine):
            return True
        if len(mine) - len(theirs) <= 1 and _contains(mine, theirs):
            return True
        if mine == _words(intent.get("target")):
            return True
    return False


def merge_choices(
    result: PipelineResult,
    narrated: list[dict[str, Any]],
    *,
    limit: int = 4,
) -> list[dict[str, Any]]:
    """
    One option list from the narrator's and the agents' proposals.

    The narrator's come first: they follow from the paragraph the player is
    about to read, and an option that does not follow from the prose reads as a
    bug however good it is. The agents' surviving choices are appended -- this
    is what lets a character who just warned you about a door put "not that
    door" on the table, which she could not do when choices were written solely
    by the narrator and she never saw them.

    Ids are reassigned positionally over the FINAL list. They are keyboard
    shortcuts, so two sources numbering independently would collide, and a gap
    would leave a shortcut pointing at nothing.

    THE RULE (rule 1): AN AGENT'S CHOICE NEVER DISPLACES ONE THAT CARRIES AN
    INTENT. An agent's choice has no ``intent`` (``ProposedChoice`` cannot
    hold one), so pressing it runs no mechanic. Two parts:

    - An agent choice is DROPPED when its text duplicates a narrator choice's
      (casefolded, punctuation and spacing ignored), or near-duplicates an
      intent-bearing one: its words appear whole, in order, inside that
      choice's ("Draw your knife" beside "Draw your knife and fight"); that
      choice's words appear whole inside its own with AT MOST ONE word added
      ("... and fight him"); or its words ARE the intent target's ("Fight"
      beside ``encounter -> fight``). Otherwise a chip that looks like the
      approach would sit beside it and run nothing. A companion's warning
      names the action it warns against, so anything longer survives: "Not
      that door." beside ``card -> door``, "Talk to the guard" beside
      "Talk", "Avoid the Lantern House tonight" beside a road there.
    - When the narrator filled every slot, the reserved slot is taken from
      the LAST narrator choice WITHOUT an intent. A list in which every
      narrator choice carries an intent takes no agent choice at all.

    Measured in a live check: an agent offered the "fight" approach's own
    words with no intent, and the old reserved slot (always the last) pushed
    out the narrator's intent-bearing "fight" -- the chip stayed on screen and
    pressing it ran no approach.
    """
    rows = [dict(row) for row in narrated or []]
    agent_rows = (
        [choice.to_dict() for choice in result.turn.choices] if result.ran else []
    )
    agent_rows = [row for row in agent_rows if not _shadows_narrated(row, rows)]
    # A SLOT IS RESERVED. The schema lets the narrator write four and the limit
    # is four, so appending the agents' choices after the narrator's meant a
    # full narrated list dropped every one of them -- the companion who just
    # warned you about a door could never put "not that door" on the table.
    # The narrator keeps first place and all but one slot -- and the slot given
    # up is an intent-less one, never a choice that runs a mechanic.
    if agent_rows and len(rows) >= limit:
        keep = max(1, limit - len(agent_rows[:1]))
        while len(rows) > keep:
            spare = next(
                (i for i in range(len(rows) - 1, -1, -1) if not rows[i].get("intent")),
                None,
            )
            if spare is None:
                break
            del rows[spare]
        if len(rows) >= limit:
            agent_rows = []
    rows.extend(agent_rows)

    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    for row in rows:
        key = str(row.get("text") or "").strip().casefold()
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(row)
        if len(merged) >= limit:
            break

    for index, row in enumerate(merged):
        row["id"] = chr(ord("a") + index)
    return merged


__all__ = [
    "MIN_AGENTS",
    "PipelineResult",
    "merge_choices",
    "narration_block",
    "run_pipeline",
]
