"""
Default Turn State
==================

The engine's default turn, and the two frames every run opens on.

MOVED FROM ``content/scenes/clockwork/clockwork_state.py`` in v0.3.0, by
copy rather than rewrite: this module was already the turn handler for EVERY
story -- the flagship, The Wicked Garden, and any story that declares no
``scene:`` block -- and nothing left in it was Clockwork's. The opening frame
is read from the active manifest's ``entry.opening``; the
plan->negotiate->commit pipeline, quest evaluation, telemetry, memory and
autosave all resolve through the active game. What made it "Clockwork's" was
only its address, and one story owning the file every story runs on is the
defect the engine/story seam exists to remove. The old module remains as a
compatibility shim re-exporting everything here.

``GameSession`` and ``SessionStore`` live in ``engine/session/`` (since
v0.2.0): a session is engine machinery (engine, agents, ledger, save id, turn
lock). ``DefaultSessionStore`` below binds the manifest-declared opening
frames into that generic store.

ON ``run_turn``'S SHAPE. It is a single straight-line function whose steps --
background tick, narration stream, reasoning stream, quest
evaluation, telemetry, memory fold, autosave, then the socket emissions -- are
deliberately not split into a pipeline of extension points nobody has asked
for. Both shipped stories run it as-is; the pipeline seam it already carries
(``run_pipeline``/``agreed``) is where a story's own agents change the turn.

Version: v0.1.0 [2026-08-13]
"""

from __future__ import annotations

import logging
import re
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from engine.agents.character import CharacterTurn
from engine.agents.pipeline import merge_choices, narration_block, run_pipeline
from engine.game import epilogue as epilogue_module
from engine.game import forkstate
from engine.game.engine import active_engine
from engine.game.state import GameState
from engine.game.fork import PreTurn
from engine.memory import StoryLedger, present_npc_ids, summarize
from engine.memory import TurnRecord as LedgerTurn
from engine.persistence import get_save_store
from engine.session import GameSession
from engine.session import SessionStore as EngineSessionStore
from engine.session import default_archetype
from engine.world import npc_sim
from engine.world.world_sim import WorldSim

logger = logging.getLogger(__name__)

#: What the player of a turn that ran but was not saved is told (hosted:
#: their account was closed during it; v0.20.0 T15 fix round 2, N4).
TURN_NOT_SAVED = "This turn was not saved: your account was closed by the server's operator."


@dataclass
class TurnRecord:
    """
    One narrated turn, for the turn journal and its checkpoint (v0.26.0 item 5, spec §6.2).

    Built by ``run_turn`` BESIDE the payload, never in it, and handed to ``_autosave(turn=...)``,
    which writes it as one ``turns.jsonl`` row (``journal_row``) and, when ``pre`` is set, the
    checkpoint of this turn. No narration: the transcript holds it. Not the ledger's
    ``engine.memory.TurnRecord`` (imported here as ``LedgerTurn``).
    """

    offered: list[dict[str, Any]] = field(default_factory=list)
    chosen: dict[str, Any] = field(default_factory=dict)
    intent_resolved: Optional[bool] = None
    tool_receipts: list[Any] = field(default_factory=list)
    evaluation: dict[str, Any] = field(default_factory=dict)
    negotiation: Optional[dict[str, Any]] = None
    governance: list[Any] = field(default_factory=list)
    quest_events: list[Any] = field(default_factory=list)
    finish_reason: str = ""
    llm_unavailable: bool = False
    retries: int = 0
    model: str = ""
    profile: str = ""
    tick_hours: float = 0.0
    rng_counters_before: dict[str, int] = field(default_factory=dict)
    pre: Optional[PreTurn] = None
    pivotal: bool = False
    counterfactual: Optional[dict[str, Any]] = None

    def journal_row(self, state: Any) -> dict[str, Any]:
        """The row, spec §6.2's keys in its order; ``checkpoint`` is whether ``pre`` was captured."""
        return {
            "turn": int(state.turn_number),
            "day": int(state.world_day),
            "hour": int(state.world_hour),
            "location_id": str(state.location_id or ""),
            "offered": list(self.offered),
            "chosen": dict(self.chosen),
            "intent_resolved": self.intent_resolved,
            "tool_receipts": list(self.tool_receipts),
            "evaluation": dict(self.evaluation),
            "negotiation": self.negotiation,
            "governance": list(self.governance),
            "quest_events": list(self.quest_events),
            "finish_reason": str(self.finish_reason or ""),
            "llm_unavailable": bool(self.llm_unavailable),
            "retries": int(self.retries),
            "model": str(self.model or ""),
            "profile": str(self.profile or ""),
            "tick_hours": float(self.tick_hours),
            "rng_counters_before": dict(self.rng_counters_before),
            "checkpoint": self.pre is not None,
            "pivotal": bool(self.pivotal),
            "counterfactual": self.counterfactual,
        }


#: The words ``resolve_player_choice`` and the overlays put before a chosen option's text.
_CHOSEN_PREFIX = "The player chooses: "


def _chosen_label(player_action: str) -> str:
    """The journal's chosen label: the option's own words, without the engine's "The player chooses: "."""
    text = str(player_action or "")
    return text[len(_CHOSEN_PREFIX):] if text.startswith(_CHOSEN_PREFIX) else text


def _journals(session: GameSession) -> bool:
    """Whether this session's turns are journalled (spec §6.2, I13): the journal on (never hosted),
    and a store that keeps files -- a harness store (``keeps_nothing``) and any non-``SaveStore``
    write none and take no capture for them."""
    from engine.persistence import replay
    from engine.persistence.saves import SaveStore

    # engine.social.saves.keeps_nothing, inlined: importing it put engine.social into every
    # story's turn (v0.28.0 C1; tests/test_social_seam.py pin 9).
    if getattr(getattr(session, "saves", None), "keeps_nothing", False) or not replay.enabled():
        return False
    store = session.saves if session.saves is not None else get_save_store()
    return isinstance(store, SaveStore)


def _checkpoint_turn(session: GameSession) -> bool:
    """Whether the turn about to run takes a checkpoint: every narrated turn, or a phone story's every
    ``replay.checkpoints.every_phone``-th world turn (spec §6.3)."""
    from engine import social
    from engine.persistence import replay

    if not social.declared():
        return True
    return (int(session.engine.state.turn_number) + 1) % replay.every_phone() == 0


def _pivotal_turns(state: Any) -> set[int]:
    """Each kept counterfactual's turn (``state.counterfactuals``): pivotal turns too, kept with the
    save's ``pivotal.json`` record (a save journalled before that file existed has only these)."""
    kept = (getattr(state, "counterfactuals", None) or {}).get("kept") or []
    out: set[int] = set()
    for row in kept:
        try:
            out.add(int(row.get("turn")))
        except (AttributeError, TypeError, ValueError):
            continue
    return out


def _write_journal(store: Any, save_id: str, state: Any, turn: TurnRecord) -> None:
    """The journal row and, with a capture, the checkpoint and its thinning (spec §6.2-§6.3)."""
    from engine.persistence import replay

    folder = store.path_for(save_id)
    now = int(state.turn_number)
    if not replay.append_turn(folder, turn.journal_row(state)):
        # `append_rotating` logs nothing itself (its callers may hold a leaf lock; this one holds none).
        logger.warning("[default_state] Turn journal row not written (operation=_write_journal, turn=%d)", now)
    # Every pivotal turn, recorded flat beside the save (`pivotal.json`), so every later thinning keeps
    # its checkpoint (spec §6.3) without reading the journal back.
    pivotal = replay.record_pivotal(folder, now) if turn.pivotal else replay.read_pivotal(folder)
    if turn.pre is not None:
        replay.write_checkpoint(folder, now, turn.pre)
        replay.thin(folder, now=now, pivotal=pivotal | _pivotal_turns(state), max_files=replay.max_files())

def _character_agent(session: GameSession) -> Any:
    """
    The active story's character agent, built once per session.

    Cached on the session rather than per turn: constructing it reads the
    roster and the persona file, and doing that on every turn would put two
    file reads inside the hot path for no benefit.
    """
    if not hasattr(session, "_character"):
        try:
            from engine.agents.character import character_for

            session._character = character_for(
                session.engine, llm_fn=session.storyteller.llm_fn
            )
        except Exception as exc:  # noqa: BLE001 -- fall back to the companion
            logger.debug("[default_state] No character agent: %s", exc)
            session._character = None
    return session._character


def nominal_tick_hours() -> float:
    """
    In-game hours one background tick is worth, from config.

    Was a module constant of 6.0, which made it the single largest term in the
    game's clock and impossible to tune without an edit (issue R-03). It reads
    ``world.tick_hours`` now, so the pace slider on the pause menu and
    ``scripts/simulate.py`` cannot disagree with the running game.
    """
    from engine.config import get_config

    return float(get_config().get("world.tick_hours", 2.0))


def scene_image_url(state: GameState) -> str:
    """
    The still for wherever the player currently is.

    Resolves instantly from the shipped art pack; never generates.
    """
    from engine.media.providers import ImageRequest, peek

    try:
        return peek(
            ImageRequest(
                subject_id=state.location_id,
                kind="location",
                time_of_day=state.time_of_day,
                evil_phase=state.evil_phase.value,
            )
        ).url
    except Exception as exc:  # noqa: BLE001 — a missing picture must not block play
        logger.debug("[default_state] No scene image: %s", exc)
        return ""

def portrait_url(subject: str) -> str:
    """
    The painted portrait for a subject id, or "" when the story ships none.

    data/art/manifest.yaml has carried `assistant_forms:` -> five real files in
    static/art/souls/ since the art pack shipped, and the companion column
    rendered the emoji "🐈". Only the shipped provider is consulted: a missing
    picture must never start a generation job inside a turn.

    TAKES A SUBJECT, NOT A FORM, and the rename is the bug fix. It used to be
    `assistant_portrait_url(form)` and its only caller passed the Assistant
    MIND's current face -- one of The Clockwork Dark's five, defaulting to
    "cat". A story whose companion is a CHARACTER keys her portrait on her own
    id, so the Garden asked for a cat, got "", and fell back to the wash while
    `portraits/sophia.jpg` sat on disk unshown since the story shipped.

    Empty is a legal answer here, which is exactly why nothing ever failed.
    """
    if not subject:
        return ""
    try:
        from engine.media.providers.base import ImageRequest
        from engine.media.providers.shipped import ShippedArtProvider

        result = ShippedArtProvider().generate(
            ImageRequest(subject_id=str(subject), kind="portrait")
        )
        return result.url or ""
    except Exception as exc:  # noqa: BLE001 — a missing face is not an error
        logger.debug("[default_state] No portrait for %s: %s", subject, exc)
        return ""


#: Old name. The flagship's scene module re-exports it.
assistant_portrait_url = portrait_url


def _character_agent_id() -> str:
    """
    The running story's CHARACTER, if it declares one. "" otherwise.

    The flagship declares no roster at all and runs the built-in narrator and
    companion, so this is "" there and the portrait falls back to `form` --
    which is the behaviour that was always correct for a five-faced companion
    and always wrong for a named one.
    """
    try:
        from engine.agents.roster import ROLE_CHARACTER
        from engine.state.active import active_roster

        found = active_roster().of_role(ROLE_CHARACTER)
        return str(found[0].id) if found else ""
    except Exception as exc:  # noqa: BLE001 -- a missing face is not an error
        logger.debug("[default_state] No character in the roster: %s", exc)
        return ""


def assistant_presence(state: GameState, result: Any = None) -> dict[str, Any]:
    """
    What the companion column renders, beyond the line it just spoke.

    Awareness itself is a HIDDEN stat -- state.to_client_dict() withholds it on
    purpose, because DESIGN.md says the player meets it as fiction and never as
    a number. So the two awareness gates ship as booleans: the player learns
    that something has opened, not how many points opened it. Trust is the
    Assistant's own regard and ships as a number, exactly as the Codex already
    prints NPC regard.
    """
    from engine.config import get_config

    cfg = get_config()
    mind = state.assistant_mind
    form = str(getattr(result, "form", "") or mind.current_form)
    # result is None for an opening or a resume: there has been no turn yet,
    # but the companion is already standing there and the column must be able
    # to draw it before the player's first move.
    spoken = result.to_dict() if result is not None else {
        "text": "",
        "voice_style": "",
        "spoke": False,
        "hint_tier": 0,
        "tool_receipts": [],
        "transcript": "",
        "decision": {},
    }

    # The director's choices, flattened out of `decision`. Two consumers need
    # them at the top level: engine/telemetry reads `intent`/`reliable`/`gift`
    # from exactly here, and the companion column can say WHY it turned up.
    # `reliable` is deliberately shipped -- the player is not told, but the
    # column can colour a warning it does not vouch for, and without it the
    # "low trust can mislead you" mechanic is invisible in the metrics too.
    decision = spoken.get("decision") or {}
    return {
        **spoken,
        "intent": str(decision.get("intent", "silent")),
        "reliable": bool(decision.get("reliable", True)),
        "gift": decision.get("gift_item") or None,
        "form": form,
        # HER OWN FACE, WHEN THE STORY HAS ONE. `form` is the Assistant Mind's
        # current face -- one of The Clockwork Dark's five, defaulting to "cat"
        # -- and a story whose companion is a named CHARACTER keys her portrait
        # on her own id. The Garden therefore asked for a cat, got "", and drew
        # its fallback wash while `portraits/sophia.jpg` sat on disk, unshown
        # since the story shipped. Empty is a legal answer here, which is
        # exactly why nothing ever failed.
        #
        # Resolved here rather than only on the turn payload because the
        # OPENING and a RESUME both build presence with no turn result, and
        # those are the first frames a player sees.
        "portrait": portrait_url(_character_agent_id()) or portrait_url(form),
        "trust": round(float(mind.trust_level), 1),
        "patience": round(float(mind.patience), 1),
        "help_probability": round(float(mind.help_probability), 2),
        "unveiled": bool(
            state.awareness >= float(cfg.get("awareness.reveal_threshold", 20))
        ),
        "reflection_unlocked": bool(
            state.awareness >= float(cfg.get("awareness.reflection_form_min", 40))
        ),
    }


# The opening frame is DECLARED, not written here.
#
# It lives in games/clockwork-dark/game.yaml under `entry.opening`, and these
# two names read it back so nothing that imported them has to change. The move
# matters because this file is the scene EVERY story runs on until it ships its
# own: while these were module constants, a second story's player woke beneath
# Edgewood's birch trees, which is the same defect as the archetype default --
# one story's answer reachable from a place another story cannot override
# without writing code.
def _declared_entry_opening() -> dict[str, Any]:
    from engine.games.registry import entry_manifest

    try:
        manifest = entry_manifest()
        declared = (manifest.entry or {}).get("opening") if manifest else None
        return declared if isinstance(declared, dict) else {}
    except Exception as exc:  # noqa: BLE001 — a missing opening is not fatal
        logger.debug("[default_state] No declared opening: %s", exc)
        return {}


def opening_narration() -> str:
    return str(_declared_entry_opening().get("narration") or "")


def opening_choices() -> list[dict[str, Any]]:
    """
    The options the very first frame offers, as the manifest declares them.

    An opening choice may declare an ``intent`` exactly as a narrated one does,
    and the flagship's first option -- "Follow the smoke toward Edgewood" --
    is the reason. It was the choice in the original bug report: the model
    narrated the walk, the engine was never asked, and the save read
    ``forest_clearing`` afterwards. The opening is written by an author rather
    than sampled from a grammar, so nothing constrains it here; `execute_intent`
    re-checks it against the live graph like any other, and an author who
    mistypes a destination gets a refusal in the log rather than a phantom walk.
    """
    rows = _declared_entry_opening().get("choices") or []
    out: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict) or not row.get("text"):
            continue
        choice: dict[str, Any] = {
            "id": str(row.get("id") or ""),
            "text": str(row.get("text") or ""),
        }
        if isinstance(row.get("intent"), dict):
            choice["intent"] = dict(row["intent"])
        out.append(choice)
    return out


def _label_intents(
    state: GameState, choices: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    Annotate each option with what its intent will actually do.

    THE PROBLEM THIS MAKES VISIBLE. The narrator decides which options carry an
    ``intent``, and it is told that a choice which is only talk carries none
    (``engine/agents/prompts.py``). Nothing can enforce that -- no grammar reads
    a sentence and tells conversation from movement. Measured once in The Slow
    Water: "Ask what is required of you today" carried ``travel -> afterdeck``,
    the prose described sitting still at the table, and the player was moved.

    So the consequence is shown before it is taken. ``describe_intent`` reuses
    the same labels ``legal_intents`` built the grammar's enum from, which means
    the chip and the sampler cannot disagree about what a destination is called.

    Adds nothing to an option with no intent, and nothing where the label comes
    back empty -- an intent that has already gone illegal is refused at
    execution and the refusal reaches the prose, which is where that news
    belongs. Never allowed to cost a turn.
    """
    if not choices:
        return choices
    try:
        from engine.game import intents as intents_module
    except Exception as exc:  # noqa: BLE001
        logger.debug("[default_state] No intents module to label with: %s", exc)
        return choices

    for choice in choices:
        intent = choice.get("intent")
        if not isinstance(intent, dict):
            continue
        try:
            label = intents_module.describe_intent(state, intent)
        except Exception as exc:  # noqa: BLE001 -- a label must never lose a turn
            logger.debug("[default_state] Could not describe %r: %s", intent, exc)
            continue
        text = str(choice.get("text") or "")
        # THE BUTTON SAYS WHAT THE AUTHOR WROTE, NOT WHAT THE ENUM IS CALLED.
        # Measured in a live Garden turn on a 3B model: the choices rendered as
        # `follow_the_scent`, `name_it_aloud`, `turn_away_hard` -- the model had
        # echoed the intent enum's target ids into the display text. The beats
        # carry authored prose, and the engine had it the whole time:
        # `legal_intents` builds the enum from `(id, label)` pairs and the label
        # IS that prose. Showing the model's copy of an id while holding the
        # author's sentence is the wrong way round for an engine whose whole
        # premise is that it resolves and the model narrates.
        #
        # Only an EXACT id match, never a sentence. A model that writes its own
        # prose keeps it; nothing here second-guesses real writing.
        if label and _is_id_echo(text, intent):
            choice["text"] = label
            continue
        label = _trim_echo(label, text)
        if label:
            choice["intent_label"] = label
    return choices


def _label_authored(choices: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """
    Chip an opening choice whose consequence is AUTHORED rather than an intent.

    Rule 1 says a choice that moves or risks anything declares it before it is
    taken. An arrest cannot be an intent -- it is not a verb the grammar
    offers, and only an authored choice may carry it -- so HUE & CRY's "go
    quietly" had no chip and still took the player to the cells. The label is
    read from the choice's authored ``on_pass`` effects on the opening frame
    (``authored_choice.opening_consequences``), the same row that will run.

    Display only: it widens nothing, runs nothing, and leaves alone any choice
    that already carries an intent or a label -- so a story whose opening
    authors no arrest gets its choices back unchanged.
    """
    from engine.game.authored_choice import opening_consequences

    for choice in choices:
        if isinstance(choice.get("intent"), dict) or choice.get("intent_label"):
            continue
        try:
            effects = (opening_consequences(str(choice.get("id") or "")).get("on_pass")
                       or {}).get("effects") or []
            if not any((e or {}).get("type") == "arrest" for e in effects):
                continue
            from engine.game.locations import LOCATIONS
            from engine.world import law

            gaol = str((law.load_spec().get("arrest") or {}).get("gaol") or "")
            where = str((LOCATIONS.get(gaol) or {}).get("name") or "").strip()
        except Exception as exc:  # noqa: BLE001 -- a label must never lose a turn
            logger.debug("[default_state] Could not label authored %r: %s", choice, exc)
            continue
        choice["intent_label"] = f"arrest · {where}" if where else "arrest"
    return choices


def _is_id_echo(text: str, intent: dict[str, Any]) -> bool:
    """Whether a choice's text is the machine id rather than a written line."""
    bare = text.strip().lower()
    if not bare:
        return True
    target = str(intent.get("target") or "").strip().lower()
    action = str(intent.get("action") or "").strip().lower()
    return bare == target or bare == f"{action} {target}".strip()


def _trim_echo(label: str, text: str) -> str:
    """
    Drop the half of a label the choice already said, keep the half it did not.

    "Set out for The Saloon" with "The Saloon, 0h" beside it reads as a stutter,
    and a chip that mostly repeats its own button teaches the player to stop
    reading it -- which defeats the point, since the whole reason the label
    exists is to be believed on the turn it says something surprising.

    So the NAME is dropped when the text already carries it and the COST is
    kept, because the cost is the part no choice text states. A label with no
    cost half disappears entirely; a label whose name the text does not mention
    survives whole.

    The NAME is the longest comma-bounded head the text says, not the part
    before the first comma: a place may hold a comma of its own (THE LONG
    CON's "Vance & Vance, Investigations, 1h" was read as "Vance & Vance" and
    left the chip saying "Investigations, 1h"). So the whole label is tried
    first, then each head from the last comma back.

    Left alone (T6 re-review D, final review 37): a choice that names the
    place by a shorter form is matched only on comma-bounded heads. "Set out
    for Vance & Vance" beside "Vance & Vance, Investigations, 1h" matches the
    head "Vance & Vance" and leaves "Investigations, 1h"; "Go to the Gate"
    beside "The Gate of Briars, 1h" matches no head and keeps the label
    whole. Harmless either way -- the chip still shows the hours.
    """
    label = label.strip()
    if not label or not text:
        return label
    said = text.casefold()
    if label.casefold() in said:
        return ""
    cut = len(label)
    while (cut := label.rfind(",", 0, cut)) > 0:
        if label[:cut].strip().casefold() in said:
            return label[cut + 1:].strip()
    return label


def _engine_words() -> dict[str, str]:
    """The engine's one table of choice words (``intents.ENGINE_CHOICE_WORDS``)."""
    from engine.game.intents import ENGINE_CHOICE_WORDS

    return ENGINE_CHOICE_WORDS


def _recap(state: GameState, ledger: StoryLedger, *, shown: str = "") -> str:
    """
    "Previously..." — what a player returning after a week needs to be told.

    NO MODEL CALL. The running summary is already in the ledger: the summarizer
    built it during play, every time the turn buffer evicted. Spending an
    inference at resume to re-say what has been written down since turn six
    would be slow, non-deterministic, and would make loading a save depend on
    LM Studio being up -- which is the property the test suite spent tonight
    getting rid of.

    Deliberately short, and deliberately not a scene. It is scaffolding above
    the last thing that happened, not a replacement for it: the last narration
    still follows, because what the player actually wants is usually the
    sentence they stopped reading.

    Empty for a run with nothing behind it. A brand-new save has no previously.

    The summary is shown through ``summarizer.tidy_summary``: its deterministic
    entries name places, say each sentence once and keep the newest few, so a
    save written before v0.21.0 (one "On day 1 at tallow_docks, ..." per turn)
    reads cleanly too. The heading carries its own colon because the client
    sets narration as one paragraph: the newline after it collapses to a space.
    ``shown`` is the narration printed under the recap: an entry repeating it
    is left out (``tidy_summary``), so the last line is not said twice.
    """
    from engine.memory.summarizer import tidy_summary

    lines: list[str] = []

    summary = tidy_summary(str(getattr(ledger, "summary", "") or ""), shown=shown).strip()
    if summary:
        lines.append(summary)

    try:
        promises = [p for p in ledger.open_promises()][:2]
    except Exception as exc:  # noqa: BLE001 -- a recap must not cost the load
        logger.debug("[default_state] No promises for the recap: %s", exc)
        promises = []
    for promise in promises:
        due = f" by day {promise.due_day}" if promise.due_day else ""
        lines.append(f"Owed: {promise.text}{due}.")

    if not lines:
        return ""

    where = state.location_name or str(state.location_id or "").replace("_", " ")
    lines.append(f"You left off on day {state.world_day}, at {where}.")
    return "PREVIOUSLY:\n" + "\n".join(lines)


def resume_opening(state: GameState, ledger: StoryLedger) -> dict[str, Any]:
    """
    The scene a reloading player lands in.

    BUG THIS FIXES: resume() built `last_turn` with an empty narration and an
    EMPTY CHOICE LIST, and that dict is what both the `game_resumed` socket
    event and the join_session `game_started` event ship as the opening. On
    every reload the run came back correctly -- right day, right inventory --
    into a screen with no narration and no choices at all, just the compose
    box, until the player typed something to force a turn.

    Choices cannot be restored, because they are never persisted: they are the
    Storyteller's output for a turn that has already been consumed. So they are
    rebuilt from the engine instead -- take stock, the roads actually leaving
    this location, and waiting -- which is grounded in real world state rather
    than invented, and each one runs as an ordinary turn. While a scene owns
    the turn (an open encounter, a dealt card, a set-piece, a job), or the
    watch holds the player, the roads give way to the legal intents
    (``_scene_resume_choices``).

    A phone story (v0.22.0 spec §15.3) resumes on its lock screen instead:
    no narration, no choices, and what arrived while the player was away
    (``engine.social.away.resume_frame``).
    """
    from engine import social

    if social.declared():
        from engine.social import away

        return away.resume_frame(state)
    narration = ""
    buffer = list(getattr(ledger, "turn_buffer", []) or [])
    if buffer:
        narration = str(getattr(buffer[-1], "narration", "") or "").strip()
    if not narration:
        narration = (
            "You pick up the thread where you left it. The hour has not moved "
            "while you were away, and neither has anything else."
        )

    recap = _recap(state, ledger, shown=narration)
    if recap:
        narration = f"{recap}\n\n{narration}"

    choices: list[dict[str, Any]] = [
        {"id": "resume_look", "text": _engine_words()["look"]},
    ]
    scene_choices = _scene_resume_choices(state)
    if scene_choices is not None:
        choices.extend(scene_choices)
        choices.append({"id": "resume_wait", "text": _engine_words()["wait"]})
        return _resume_payload(state, narration, choices)
    try:
        from engine.game.locations import LOCATIONS, is_known, road_refusal

        row = LOCATIONS.get(state.location_id) or {}
        # Only roads the player knows lead somewhere: a secret place is not
        # offered here any more than in the travel enum (`locations.is_known`),
        # nor a gated road that refuses this player (`locations.road_refusal`,
        # v0.28.0 E1), which `move_to` would only refuse -- unless a found hidden
        # path leads there, a way round `_travel` and the map also offer.
        shortcuts: set[str] = set()
        try:
            from engine.game import foraging

            shortcuts = set(foraging.shortcut_targets(state, state.location_id))
        except Exception as exc:  # noqa: BLE001 -- no paths is not an error
            logger.debug("[default_state] No hidden paths for resume roads: %s", exc)
        roads = [
            o for o in (row.get("connections") or {})
            if is_known(state, str(o))
            and (str(o) in shortcuts or not road_refusal(state, state.location_id, str(o)))
        ]
        for other in roads[:2]:
            name = str((LOCATIONS.get(str(other)) or {}).get("name") or other)
            choices.append(
                {
                    "id": f"resume_go_{other}",
                    "text": f"Set out for {name}",
                    # The intent is what makes this option a road rather than a
                    # sentence. Without it a reloaded run offered "Set out for
                    # Edgewood Square" and going nowhere was the only thing it
                    # could do -- the same defect the whole mechanism exists to
                    # close, rebuilt on the resume path where nobody would look.
                    "intent": {"action": "travel", "target": str(other)},
                }
            )
    except Exception as exc:  # noqa: BLE001 — a missing road must not cost the resume
        logger.debug("[default_state] No roads for resume choices: %s", exc)
    choices.append({"id": "resume_wait", "text": _engine_words()["wait"]})
    return _resume_payload(state, narration, choices)


def _scene_resume_choices(state: GameState) -> Optional[list[dict[str, Any]]]:
    """
    The resumed frame's intent-bearing choices while a scene owns the turn,
    or while the watch holds the player.

    ``None`` otherwise (the ordinary resume: its roads). Otherwise exactly the
    verbs ``intents.legal_intents`` offers -- the SAME source the turn builder
    hands the narrator -- so an open encounter's approaches come back as
    ``encounter`` intents, a job keeps its ``abort``, a cell offers
    ``pay_fine`` and ``serve``, and nothing the engine would refuse (a road
    out of the scene, or out of the cell) is offered.

    BUGS THIS FIXES: a save resumed mid-encounter was offered take stock, two
    roads and wait. The roads were refused while the scene was open and none
    was an approach, so every approach on the encounter panel read "not
    offered this turn" until an ordinary turn had passed. A save resumed in a
    cell took the same road branch (custody is not a scene: ``_travel``
    simply offers nothing while held), so it offered two refused roads and
    neither way out.

    Each target is one choice in its catalogue label (the story's data). A
    verb that takes no target (``abort``, ``pay_fine``, ``serve``) is one
    choice, worded by ``intents.describe_intent`` -- the label every chip
    reads, from the engine's one table ``intents.ENGINE_CHOICE_WORDS`` --
    and never by its raw id; one with no words there is left out. Two kinds are
    left out, neither able to strand the player: a ``challenge`` with no
    options is a puzzle whose target is the player's typed answer (there is
    no enum to offer, and the compose box stays), and a verb with ``extra``
    fields (``check``'s band) needs a value the resume cannot choose -- only
    the ordinary branch builds ``check``, so it is reachable here only in a
    cell, where ``serve`` always is.

    Take stock and wait carry no intent: they run as an ordinary narrated
    turn, nothing is refused, and the scene or the cell stays as it was.
    """
    try:
        from engine.game import intents as intents_module
        from engine.world import law

        if not (intents_module.scene_owns_turn(state) or law.in_custody(state)):
            return None
        verbs = intents_module.legal_intents(state)
    except Exception as exc:  # noqa: BLE001 -- a resume must never be lost
        logger.debug("[default_state] No scene verbs for resume choices: %s", exc)
        return None
    out: list[dict[str, Any]] = []
    for verb in verbs:
        if verb.extra:
            continue
        if not verb.options:
            if verb.action == "challenge":
                continue
            words = intents_module.describe_intent(state, {"action": verb.action})
            if not words:
                # Never the raw id: a no-target verb the engine has no words
                # for is left to the narrator, as a puzzle is.
                logger.warning(
                    "[default_state] No words for a no-target verb (operation=resume, action=%s)",
                    verb.action,
                )
                continue
            out.append(
                {
                    "id": f"resume_{verb.action}",
                    "text": words,
                    "intent": {"action": verb.action},
                }
            )
            continue
        for target, label in verb.options:
            # The player's words, not the catalogue's: a card beat's text is
            # the narrator's direction and may carry author notes, and a rest
            # entry's catalogue label is its id (``intents.player_label``).
            words = intents_module.player_label(state, verb.action, str(target))
            # A chip opens like a sentence: "A pallet at Old Nance's".
            words = words[:1].upper() + words[1:]
            out.append(
                {
                    "id": f"resume_{verb.action}_{target}",
                    "text": str(words or label or target),
                    "intent": {"action": verb.action, "target": str(target)},
                }
            )
    return out


def _with_scene_choices(
    state: GameState, choices: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """
    A narrated turn's row, with the engine's floor after it: the scene's own
    choices, a cell's ways out, or the roads.

    BUG THIS FIXES (v0.25.0 T16, measured live on LM Studio with
    ``gemma4-26b-a4b-qat-uncensored-hauhaucs-balanced``): ``intent`` is
    optional in the turn grammar, and that model left it out of every choice
    it wrote. A road that started an encounter came back with "Seek work at
    the smithy", "Find food at the oven" and no approach, so every approach on
    the encounter panel read "not offered this turn" and nothing on screen
    could end the scene: the player was stranded until a reload rebuilt the
    frame (``_scene_resume_choices``). Outside a scene no road was ever
    offered, so the square was as far as the player got. Three floors, one
    for each hold on the player, mirroring READ RECEIPTS'
    ``away.with_world_choices``:

    - a scene owns the turn (an encounter, a dealt card, a set-piece, a job):
      when the row carries NO intent the scene accepts, the scene's choices
      are appended, the same rows a resume offers; a row that carries one is
      left as written;
    - the watch holds the player (and no scene is open): each way out
      (``pay_fine``, ``serve``, a set-piece that requires custody) the row
      does not already hold is appended, row by row (fix round 1, I1: the
      floor was the whole catalogue, rests and a purse to lift included, and
      one held rest withheld every way out);
    - otherwise: when the row carries no ``travel`` intent, every legal road
      (``intents._travel``, the grammar's own enum) is appended, as
      "Set out for <place>" (fix round 1).

    A model that declares its intents sees no change. Never raises: a fault
    keeps the narrator's row.
    """
    try:
        floor = _floor_rows(state)
        if not floor:
            return choices
        kind, scene = floor
        rows = [dict(c) for c in choices or ()]
        if kind != "scene":
            held = {
                (str(i.get("action")), str(i.get("target") or ""))
                for i in (c.get("intent") for c in rows)
                if isinstance(i, dict)
            }
            if kind == "roads" and any(action == "travel" for action, _ in held):
                return choices
            added = [
                dict(row)
                for row in scene
                if (str(row["intent"].get("action")), str(row["intent"].get("target") or "")) not in held
            ]
            return rows + _label_intents(state, added) if added else choices
        # A scene: all or nothing, as T16 shipped it (the controller's ruling).
        offered = {
            (str(r["intent"].get("action")), str(r["intent"].get("target") or ""))
            for r in scene
        }
        held = {
            (str(i.get("action")), str(i.get("target") or ""))
            for i in (c.get("intent") for c in rows)
            if isinstance(i, dict)
        }
        if held & offered:
            return choices
        return rows + _label_intents(state, [dict(row) for row in scene])
    except Exception:  # noqa: BLE001 -- the scene's rows are a floor under the turn, never a reason to lose it
        logger.exception("[default_state] No scene choices for a narrated turn (operation=with_scene_choices)")
        return choices


def _floor_rows(state: GameState) -> Optional[tuple[str, list[dict[str, Any]]]]:
    """
    ``(kind, rows)`` for ``_with_scene_choices``: ``scene`` (the resume's scene
    rows), ``cell`` (the ways out alone) or ``roads`` (every legal road), each
    row intent-bearing under its own id. None when there is nothing to add.
    """
    from engine.game import intents as intents_module
    from engine.world import law

    if intents_module.scene_owns_turn(state):
        rows = [
            {**row, "id": "scene_" + str(row.get("id") or "").removeprefix("resume_")}
            for row in (_scene_resume_choices(state) or [])
        ]
        return ("scene", rows) if rows else None
    if law.in_custody(state):
        rows = [
            {**row, "id": "cell_" + str(row.get("id") or "").removeprefix("resume_")}
            for row in (_scene_resume_choices(state) or [])
            if _is_way_out(row["intent"])
        ]
        return ("cell", rows) if rows else None
    verb = intents_module.find_verb(intents_module.legal_intents(state), "travel")
    if verb is None or not verb.options:
        return None
    from engine.game.locations import LOCATIONS

    rows = [
        {
            "id": f"road_{target}",
            "text": f"Set out for {(LOCATIONS.get(str(target)) or {}).get('name') or target}",
            "intent": {"action": "travel", "target": str(target)},
        }
        for target, _label in verb.options
    ]
    return ("roads", rows)


def _is_way_out(intent: dict[str, Any]) -> bool:
    """A cell's way out: the fine, the sentence, or a set-piece that requires custody (a break-out)."""
    action = str(intent.get("action") or "")
    if action in ("pay_fine", "serve"):
        return True
    if action != "set_piece":
        return False
    try:
        from engine.challenges import set_pieces

        piece = set_pieces.load_set_pieces().get(str(intent.get("target") or "")) or {}
        return bool((piece.get("requires") or {}).get("in_custody"))
    except Exception as exc:  # noqa: BLE001 -- an unreadable piece is not a way out
        logger.debug("[default_state] No set-piece to judge %r: %s", intent, exc)
        return False


def _resume_payload(
    state: GameState, narration: str, choices: list[dict[str, Any]]
) -> dict[str, Any]:
    """The resumed frame around its narration and choices."""
    return {
        "narration": narration,
        # Every path that hands the client options labels them; a resumed run
        # is where a road is MOST likely to be picked blind, because the player
        # has been away and the header is the only thing telling them where
        # they are.
        "choices": _label_intents(state, choices),
        "state": state.to_client_dict(),
        "scene_image": scene_image_url(state),
        "assistant": assistant_presence(state),
        "resumed": True,
    }


def opening(state: GameState) -> dict[str, Any]:
    """
    The frame a brand-new Clockwork run opens on.

    One of the two story seams ``engine.session.SessionStore`` takes; see that
    module's docstring for the other.
    """
    from engine.game.authored_choice import OPENING_FRAME

    return {
        # Which frame this is. `resolve_authored_choice` reads a choice's
        # authored consequences (deed, on_pass, on_fail) from the manifest
        # only while the player is choosing from THIS frame; no turn payload
        # carries the key, so a narrated choice can never borrow them.
        "frame": OPENING_FRAME,
        "narration": opening_narration(),
        # Labelled like any other turn's: an opening choice declares an intent
        # exactly as a narrated one does, and the flagship's "Follow the smoke
        # toward Edgewood" is a walk with hours on it.
        "choices": _label_authored(_label_intents(state, opening_choices())),
        "state": state.to_client_dict(),
        # The opening is a scene like any other and needs its picture.
        # image_ready only fires from run_turn, so without this the very
        # first thing a player sees is an empty frame.
        "scene_image": scene_image_url(state),
        # The companion is present from the first frame. Without this the
        # column had nothing to draw until the first turn completed.
        "assistant": assistant_presence(state),
    }


class DefaultSessionStore(EngineSessionStore):
    """
    The engine's session store with the manifest-declared frames bound in.

    ``save_store`` is passed as a lambda over this module's own
    ``get_save_store`` rather than the function object, on purpose: the name is
    resolved at call time, so the process-wide store is looked up late -- and a
    test that redirects saves by patching this module's attribute keeps working
    across the move to ``engine/session/``.

    ``save_store`` replaces that store for this instance alone: the balance
    harnesses (``scripts/simulate_law.py``'s ``Thief``) pass one that keeps
    nothing, because a measurement is not a run anybody will load.
    """

    def __init__(self, *, save_store: Optional[Callable[[], Any]] = None) -> None:
        super().__init__(
            opening=opening,
            resume_opening=resume_opening,
            save_store=save_store or (lambda: get_save_store()),
        )


# The name every caller and test already imports from the scene package. Kept
# so the move into the engine costs no import site anywhere else in the repo.
SessionStore = DefaultSessionStore


def _chosen(session: GameSession, choice_id: str) -> dict[str, Any]:
    """The option the player picked, out of the turn they picked it from."""
    for choice in session.last_turn.get("choices", []) or []:
        if isinstance(choice, dict) and choice.get("id") == choice_id:
            return choice
    return {}


#: What a pressed choice that the current frame no longer offers is told.
STALE_CHOICE = "That choice is no longer on offer. Choose again."


def stale_choice(
    session: GameSession,
    choice_id: str,
    custom_text: Optional[str] = None,
) -> str:
    """
    The refusal for a choice id this session's frame does not hold, or "".

    BUG THIS CLOSES (v0.21.0): after a server restart the client's "Try
    again" re-sent the dropped turn's chip id into a RESUMED frame whose
    choices are ``resume_*``. Nothing matched it, so no intent ran and the
    narrator was handed "The player chooses option 3" -- a move nobody made,
    narrated over a mechanic that never ran (rule 1, the third audit
    question). An id that is not on offer is now refused before any turn
    runs, as a ``turn_error`` (HTTP 409), and the frame stays as it was.

    Typed text is never stale (it carries no id the frame must hold), and
    neither is ``custom``, the id a typed line rides on.

    A press while a turn holds the session lock is not judged here: the
    running turn may already have swapped in its new frame (``run_turn``)
    before its ``turn_update`` reaches the page, so an old-frame press would
    read as stale and re-enable the controls mid-turn. The turn guard answers
    it ``busy`` instead, as before (v0.21.0 final fix-wave re-review, N1).
    """
    if session.lock.locked():
        return ""
    if custom_text and str(custom_text).strip():
        return ""
    if choice_id in ("", "custom"):
        return ""
    return "" if _chosen(session, choice_id) else STALE_CHOICE


def resolve_player_action(
    session: GameSession,
    choice_id: str,
    custom_text: Optional[str] = None,
) -> str:
    """Map choice id or custom text to Storyteller user message."""
    if custom_text and custom_text.strip():
        return custom_text.strip()

    choice = _chosen(session, choice_id)
    if choice:
        return f"The player chooses: {choice.get('text', choice_id)}"
    return f"The player chooses option {choice_id}"


def resolve_player_intent(
    session: GameSession,
    choice_id: str,
    custom_text: Optional[str] = None,
) -> dict[str, Any]:
    """
    The mechanic the chosen option declared, if it declared one.

    THIS IS THE MISSING HALF OF ``resolve_player_action``. That function turns a
    choice into a SENTENCE, and for the whole life of the project a sentence was
    all a choice ever became -- ``f"The player chooses: {text}"`` went to the
    narrator and nothing went to the engine. The model then wrote the player
    walking into Edgewood while the save still said ``forest_clearing``, because
    the only channel that could have moved them (a ``tool_calls`` array) is
    forbidden by the turn grammar and has been since structured output landed.

    A choice now carries an ``intent`` (see ``engine/game/intents.py``), and
    ``run_turn`` executes it through the ordinary skills before a word of the
    next beat is written.

    Args:
        session: Active session, whose ``last_turn`` holds the options the
            player was actually shown.
        choice_id: The option they picked.
        custom_text: Free text, if they typed instead of picking. Typed input
            declares no intent by definition -- nobody wrote an option for it,
            so there is nothing pre-authorised to run. (A phone story reads
            the line LATER, on the server, under the turn lock, against what
            the engine offers at that moment: ``default_scene._run_world_turn``
            and ``engine/social/typed.py``, v0.23.0 addendum 4 §3. This
            function still returns ``{}`` for it, for every story.)

    Returns:
        The intent object, or ``{}``. Empty is the ordinary case: an option
        that is pure conversation stays pure, and a model or a save that
        carries no intent at all degrades to exactly the old behaviour.
    """
    if custom_text and custom_text.strip():
        return {}
    intent = _chosen(session, choice_id).get("intent")
    return intent if isinstance(intent, dict) else {}


def resolve_authored_choice(
    session: GameSession,
    choice_id: str,
    custom_text: Optional[str] = None,
) -> dict[str, Any]:
    """
    What the chosen option does beyond its intent, when an AUTHOR wrote it.

    The third half of a choice, beside ``resolve_player_action``'s sentence
    and ``resolve_player_intent``'s mechanic: an opening choice's ``deed``,
    ``on_pass`` and ``on_fail`` (``engine/game/authored_choice.py``), bounded,
    for ``run_turn`` to apply after the intent.

    Read from the MANIFEST, never from the choice dict the player picked: a
    narrated choice's extra keys ride through to ``last_turn``, and a model
    that wrote ``deed:`` onto one must get nothing. So it answers only while
    ``last_turn`` is the opening frame, and only for a choice that frame
    actually offered.

    Returns:
        The bounded consequences, or ``{}`` -- typed text, any other frame, a
        choice not on offer, or an opening that declares none (every story's
        but HUE & CRY's, whose turns are therefore unchanged).
    """
    from engine.game import authored_choice

    if custom_text and custom_text.strip():
        return {}
    if (session.last_turn or {}).get("frame") != authored_choice.OPENING_FRAME:
        return {}
    if not _chosen(session, choice_id):
        return {}
    return authored_choice.opening_consequences(choice_id)


def resolve_overlay_intent(session: GameSession, raw: Any) -> tuple[dict[str, Any], str, str]:
    """
    An overlay's press, checked before any turn runs (v0.25.0 E2, spec §7.1).

    Returns ``(intent, sentence, refusal)``. A refusal here means NOTHING RAN:
    an action outside ``OVERLAY_ACTIONS``, a story whose world turn is read
    under a narration turnstile (READ RECEIPTS' phone owns its own path), or a
    pair not in ``overlay_targets`` now. It does NOT refuse on a scene owning
    the turn: that refusal belongs in the prose, so it is left to the lock
    (``execute_intent(..., overlay=True)``). Read off the lock, cheap: the
    lock re-checks.
    """
    from engine.game import intents

    row = intents.normalise(raw)
    action = str(row.get("action") or "")
    if action not in intents.OVERLAY_ACTIONS or getattr(session, "narration_turnstile", None) is not None:
        return {}, "", intents.OVERLAY_STALE
    state = session.engine.state
    target = str(row.get("target") or "")
    head, sep, item_id = target.partition("/")
    vendor_name = None
    if action in ("buy", "sell"):
        from engine.scenes.default_api import vendor_tokens

        tokens = vendor_tokens(state, session.ledger)
        if sep and re.fullmatch(r"v\d+", head):
            real = {tok: npc for npc, (tok, _label, _met) in tokens.items()}
            positional = {f"v{i}": npc for i, npc in enumerate(tokens)}
            npc_id = real.get(head) or positional.get(head)
            if not npc_id:
                return {}, "", intents.OVERLAY_STALE
            row = {**row, "target": f"{npc_id}/{item_id}"}
        strangers = {npc: label for npc, (_tok, label, met) in tokens.items() if not met}
        if strangers:
            def vendor_name(npc_id: str, listed: str) -> str:
                return strangers.get(npc_id, listed)
    sentence = intents.describe_overlay_intent(state, row, vendor_name=vendor_name)
    if not sentence:
        return {}, "", intents.overlay_refusal(state, row)
    return {"action": action, "target": str(row.get("target") or "")}, sentence, ""


def _evaluate_quests(session: GameSession) -> list[dict[str, Any]]:
    """
    Advance quest state after a turn.

    Runs here rather than inside the agent because quest progress is an engine
    fact: it must not depend on the narrator having noticed. Idempotent and
    cheap, so calling it every turn is safe.
    """
    try:
        from engine.game.quests import QuestEngine

        events = QuestEngine.evaluate(session.engine.state, session.ledger)
        for event in events:
            # Completions are engine-sourced facts and do not decay -- the
            # Storyteller should still know about them fifty turns later.
            session.ledger.add_fact(
                event.text,
                kind="event",
                turn=session.engine.state.turn_number,
                day=session.engine.state.world_day,
                source="engine",
            )
        return [
            {"kind": e.kind, "quest_id": e.quest_id, "text": e.text} for e in events
        ]
    except Exception as exc:  # noqa: BLE001 — a quest bug must not lose the turn
        logger.warning(
            "[default_state] Quest evaluation failed (operation=_evaluate_quests): %s",
            exc,
        )
        return []


def _summarizer_fn() -> Optional[Callable[[list[dict[str, Any]]], str]]:
    """
    Dedicated summarization call on the "small" (reasoning-off) profile.

    THIS WAS THE CALL IN THE USER'S SERVER LOG. It asked for 400 tokens from a
    reasoning model, the model spent all 400 thinking, and ``.content`` was the
    empty string. Narrowing the LMSResponse to ``str`` right there made
    ``finish_reason`` unreachable, so the summarizer upstream could not tell a
    truncated generation from a model that had nothing to say -- it just fell
    back to deterministic compression in silence.

    Three things changed. It routes through ``engine.llm.backend``, which
    sends ``reasoning: "off"`` on the native transport so the cap buys answer
    rather than deliberation. The cap comes from the profile instead of a
    hardcoded 400. And a starved response is logged and reported as empty on
    purpose, so the summarizer's own loud fallback fires.

    Returns None when the model server is unreachable, which makes the
    summarizer fall back to deterministic compression rather than freezing
    the memory. "Reachable" is the configured provider's own health probe
    (``LMStudioBackend.server_available``, v0.19.0): until then it was LM
    Studio's route whatever the provider, so every other server read as down.
    """
    try:
        from engine.llm.backend import get_backend

        backend = get_backend()
        if not backend.server_available():
            return None

        def _call(messages: list[dict[str, Any]]) -> str:
            response = backend.chat(
                messages,
                profile="small",
                temperature=0.2,
                label="summarize",
            )
            if response.starved_by_reasoning:
                logger.error(
                    "[default_state] Summarizer starved by reasoning "
                    "(operation=_summarizer_fn, model=%s, reasoning_tokens=%s, "
                    "output_tokens=%s) — the summary will be deterministic",
                    response.model,
                    response.reasoning_tokens,
                    response.output_tokens,
                )
                return ""
            if response.truncated:
                logger.warning(
                    "[default_state] Summary truncated at the token cap "
                    "(operation=_summarizer_fn, model=%s, chars=%s)",
                    response.model,
                    len(response.content),
                )
            return response.content

        return _call
    except Exception as exc:  # noqa: BLE001 — memory is best-effort
        logger.debug("[default_state] No summarizer available: %s", exc)
        return None


def _record_memory(
    session: GameSession,
    player_action: str,
    result: Any,
) -> None:
    """
    Fold the completed turn into narrative memory.

    Without this the Storyteller starts every turn with no idea what it said
    last turn, which choice the player took, or who they have met.
    """
    state = session.engine.state
    ledger = session.ledger

    outcomes = [
        str(r.get("result", {}).get("summary", ""))
        for r in getattr(result, "tool_receipts", [])
        if r.get("type") == "dice" and r.get("success")
    ]

    # The model's proposed memory -- facts it noticed, names it learned,
    # promises it made, how an NPC now regards the player.
    #
    # THIS HAD NEVER RUN. `ledger_delta` is in the turn schema, the model fills
    # it in every turn, `parse_storyteller_response` defaults it, and then it
    # was dropped on the floor: `apply_ledger_delta`'s only caller was
    # `turn_loop.commit_ledger`, in a module nothing imported (retired since, to
    # `turn_loop.py.bak`). So the Storyteller could observe "Maris does not
    # trust you now" and the ledger would never hear about it.
    #
    # It is applied here rather than inside the agent because the ledger belongs
    # to the session, and because `apply_ledger_delta` is the validating layer:
    # it caps facts per turn, truncates them, drops any whose subject is not a
    # known NPC, and clamps disposition steps. The model proposes; the engine
    # decides what is admitted.
    delta = getattr(result, "parsed", {}).get("ledger_delta") or {}
    if delta:
        from engine.memory.ledger import apply_ledger_delta

        accepted = apply_ledger_delta(
            ledger,
            delta,
            turn=state.turn_number,
            day=state.world_day,
            # The schedules' cast, not procgen's. Built from `procgen.npcs`,
            # this was empty for every story but the flagship, so every fact
            # the model filed against a person in four stories lost its
            # subject -- and with it every dossier and every piece of gossip.
            known_npc_ids=set(npc_sim.known_npc_ids(state)),
        )
        logger.debug(
            "[default_state] Ledger delta applied (operation=_record_memory, "
            "accepted=%s)",
            accepted,
        )

    evicted = ledger.record_turn(
        LedgerTurn(
            turn=state.turn_number,
            day=state.world_day,
            location_id=state.location_id,
            player_action=player_action,
            narration=result.narration,
            outcomes=[o for o in outcomes if o],
        )
    )

    # Anyone present has now been met.
    for npc_id in present_npc_ids(state):
        ledger.meet(npc_id, day=state.world_day, location_id=state.location_id)

    ledger.decay(days=nominal_tick_hours() / 24.0)
    # A promise let lapse is an answer, and it used to be one nobody heard:
    # the broken list came back from here to no one.
    from engine.game import moved

    for promise in ledger.expire_promises(state.world_day):
        owed_to = npc_sim.display_name(promise.to_id, state) if promise.to_id else ""
        if owed_to and promise.from_id == "player":
            moved.note(state, "promise", f"you promised {owed_to} {promise.text}, and did not deliver")
        elif owed_to:
            moved.note(state, "promise", f"a promise to {owed_to} lapsed: {promise.text}")

    if evicted is not None:
        # Runs after the turn and behind the inference gate; summarizing during
        # a narration stream visibly stalls the text on screen.
        #
        # NOT the Storyteller's llm_fn: that one is prompted to produce game
        # turns and answers a summarization request with narration JSON, which
        # then becomes the summary verbatim.
        summarize(ledger, [evicted], llm_fn=_summarizer_fn())


def _autosave(
    session: GameSession,
    player_action: str,
    narration: str,
    *,
    record: bool = True,
    entry: Optional[dict[str, Any]] = None,
    turn: Optional[TurnRecord] = None,
) -> bool:
    """
    Persist after every completed turn.

    Never raises: a disk problem must cost the player the save, not the turn
    they just played.

    Into the SESSION's store (``GameSession.saves``, v0.20.0 spec §4.4): the
    one it was created or resumed from, which is its owner's. A session built
    by hand, outside ``SessionStore``, has none and gets the local player's.

    ``record`` and ``entry`` (v0.22.0 Plan decision 5): a phone save made by
    its dirty timer or a flush passes ``record=False`` (no transcript line
    per save); a phone action passes its own ``entry`` as the transcript
    line. A turn passes neither and writes exactly what it always did.

    ``turn`` (v0.26.0 item 5): only ``run_turn``'s narrated path passes it, and then, after the
    transcript line, the turn journal's row and (when it carries a capture) the turn's checkpoint
    are written beside the save -- only while the journal is on (never hosted) and the store is a
    ``SaveStore`` that keeps files (``_journals``).

    Returns whether the save was written (False: ending, or the write
    failed); a turn ignores it, the phone's ``save_now`` retries on False.
    """
    forkstate.guard("default_state._autosave")
    state = session.engine.state
    if getattr(session, "ending", False):
        # Hosted (v0.20.0 T15 fix round 1, I1): the account was disabled or
        # deleted during this turn. Nothing is written for it, so a purge of
        # its folder is not undone by the turn that was still running.
        logger.info(
            "[default_state] Not saved: the session is ending (operation=_autosave, id=%s)",
            getattr(session, "session_id", ""),
        )
        return False
    try:
        store = session.saves if session.saves is not None else get_save_store()
        session.save_id = store.save(
            state,
            save_id=session.save_id or None,
            memory=session.ledger.to_dict(),
        )
        if record:
            store.append_transcript(
                session.save_id,
                entry
                if entry is not None
                else {
                    "turn": state.turn_number,
                    "day": state.world_day,
                    "hour": state.world_hour,
                    "location": state.location_id,
                    "action": player_action,
                    "narration": narration,
                },
            )
        if turn is not None and isinstance(session.save_id, str) and session.save_id and _journals(session):
            try:
                _write_journal(store, session.save_id, state, turn)
            except Exception as exc:  # noqa: BLE001 -- the save is written; a record must not cost the turn
                # The save is written; a journal or checkpoint lost costs Studio one row, never the turn.
                logger.warning("[default_state] Turn journal not written (operation=_autosave, id=%s): %s",
                               session.session_id, exc)
    except (OSError, ValueError) as exc:
        logger.warning(
            "[default_state] Autosave failed (operation=_autosave, id=%s): %s",
            session.session_id,
            exc,
        )
        return False
    return True


def _negotiate(state: GameState, player_action: str, **kwargs: Any) -> Any:
    """
    Run the multi-agent pipeline; a failure costs the negotiation, not the turn.

    Everything else in a turn degrades -- a model outage narrates a fallback, a
    bad receipt is refused -- but `run_pipeline` re-raises a commit failure
    (after rolling it back) and nothing here caught it, so one bad effect from
    one agent's plan killed the whole turn. The commit is already rolled back
    by then; what is lost is only the agents' contribution to this one turn.
    """
    from engine.agents.pipeline import PipelineResult

    try:
        return run_pipeline(state, player_action, **kwargs)
    except Exception as exc:  # noqa: BLE001 -- see docstring
        logger.warning(
            "[default_state] Pipeline failed, turn continues without it "
            "(operation=_negotiate, error=%s)",
            exc,
        )
        return PipelineResult(ran=False)


def _job_holds_the_clock(state: Any) -> bool:
    """
    Whether an open burglary pauses the wall-clock world tick this turn.

    A job's clock is its stages: each spends its own in-game hours through
    ``advance_time``, and the watch (``jobs.tick``) comes after that many of
    THEM. The background tick is wall-clock by design (issue R-03), so left
    running it brought the watch to a thief who was only reading the prose
    slowly, and moved the household the "empty hour" was chosen against. While
    a job is open the tick does not run, and ``last_sim_tick_at`` is re-stamped
    every such turn so the paused minutes never arrive as a burst of hours the
    turn after the job closes. A story that declares no jobs never enters it.
    """
    try:
        from engine.world import jobs
    except ImportError:
        return False
    if not jobs.declared() or jobs.active(state) is None:
        return False
    state.last_sim_tick_at = time.time()
    return True


def _night_fell(receipts: list[Any]) -> bool:
    """Whether one of this turn's own receipts is a card that ended its hand with a night (E1).
    Only the card skill's receipts are read, so no other skill's key can stand for a night."""
    return any(
        isinstance(r, dict) and r.get("skill") == "resolve_scene_card"
        and isinstance(r.get("result"), dict) and bool(r["result"].get("night"))
        for r in receipts
    )


def _background_tick(state: Any) -> float:
    """
    Run the wall-clock world tick this turn has earned; return its hours.

    Paused (0.0, nothing run) while a job holds the clock
    (``_job_holds_the_clock``). Split out of ``run_turn`` so the jobs replay
    test drives this same gate rather than a copy of it.
    """
    tick_hours = WorldSim.realtime_tick_hours(state.last_sim_tick_at)
    if tick_hours > 0 and _job_holds_the_clock(state):
        tick_hours = 0.0
    if tick_hours > 0:
        WorldSim.on_tick(state, hours=tick_hours)
    return tick_hours


def _record_turn_compliance(
    ctx: dict[str, Any],
    result: Any,
    intent: Optional[dict[str, Any]],
    payload: dict[str, Any],
    prose_check: Any,
) -> None:
    """
    One ``turn`` record (and a scene turn's ``scene`` record) under the narrator's context (spec §7.2).

    Counts, codes and scores only: the narration, the choices' words, the player's action and any key
    the model chose are never written (``engine/telemetry/compliance.py``). ``choices`` and
    ``choices_without_intent`` count the NARRATOR's own choices (after ``conform``), not the engine's
    floor rows, so a model that never declares an intent is seen as one.
    """
    try:
        from engine.llm.schemas import CONFORMED_AWAY
        from engine.telemetry import compliance

        parsed = result.parsed if isinstance(getattr(result, "parsed", None), dict) else {}
        offered = [c for c in (result.choices or []) if isinstance(c, dict)]
        away = parsed.get(CONFORMED_AWAY)
        if getattr(result, "llm_unavailable", False):
            fallback = "llm_unavailable"
        elif getattr(result, "prose_fallback", False):
            fallback = "scene_receipts"
        else:
            fallback = ""
        compliance.record_in(
            ctx,
            "turn",
            evaluation=result.evaluation.to_dict(),
            retries=int(result.retries),
            retry_reasons=list(getattr(result, "retry_reasons", []) or []),
            fallback=fallback,
            governance=list(result.governance or []),
            intent_declared=bool(intent),
            intent_resolved=bool(payload.get("intent_resolved")) if intent else None,
            choices=len(offered),
            choices_without_intent=sum(1 for c in offered if not c.get("intent")),
            schema_valid=not bool(parsed.get("parse_failed")),
            conformed_away=list(away) if isinstance(away, dict) else [],
        )
        if prose_check is not None:
            prose_check.record(ctx, fell_back=bool(getattr(result, "prose_fallback", False)))
    except Exception as exc:  # noqa: BLE001 -- a measurement must never cost a turn
        logger.debug("[default_state] No compliance record (operation=run_turn): %s", exc)


def run_turn(
    session: GameSession,
    player_action: str,
    *,
    intent: Optional[dict[str, Any]] = None,
    authored: Optional[dict[str, Any]] = None,
    emit_callback: Optional[Callable[[str, dict[str, Any]], None]] = None,
    overlay: bool = False,
) -> dict[str, Any]:
    """
    Execute Storyteller + Assistant turn and build turn_update payload.

    Args:
        session: Active game session.
        player_action: Resolved player action text.
        intent: The mechanic the chosen option declared, from
            ``resolve_player_intent``. Executed by the ENGINE below, before
            anything plans or narrates. Optional throughout: a caller that
            passes none, a model that declares none and a save written before
            intents existed all take the path the turn took before.
        authored: The chosen option's authored consequences, from
            ``resolve_authored_choice`` -- a deed and a pass/fail branch,
            applied right after the intent. ``{}``/None for every choice but
            an authored opening's, which is every turn of every story that
            declares none.
        emit_callback: Optional (event_name, payload) emitter for Socket.IO.
        overlay: The press came from an overlay (``resolve_overlay_intent``):
            ``execute_intent`` checks it against the overlay's list under this
            lock. False for every other caller.

    Returns:
        turn_update dict.
    """
    state = session.engine.state
    started_at = time.perf_counter()

    with active_engine(session.engine):
        # Ask the world how much time it has actually earned rather than
        # granting a flat block. This was the R-03 bug: a fixed 6 hours per
        # turn, which was 60% of every hour the clock ever advanced and, at 2.0
        # hunger per hour, put 12 hunger on the player before they had done
        # anything. It is proportional to real elapsed time now, and capped.
        tick_hours = _background_tick(state)
        if tick_hours > 0:
            # What people said to each other while the clock moved. Here rather
            # than inside `on_tick` because gossip writes to the LEDGER, and
            # `WorldSim` is handed state alone -- passing it a ledger would put
            # narrative memory inside the world simulator, which is the seam
            # this codebase keeps carefully apart.
            try:
                from engine.world.gossip import spread

                for line in spread(state, session.ledger):
                    logger.debug("[default_state] %s", line)
            except Exception as exc:  # noqa: BLE001 -- talk must not cost a turn
                logger.debug("[default_state] Gossip skipped: %s", exc)

        # THE PLAYER'S CHOICE, RESOLVED BY THE ENGINE.
        #
        # This is the line the game did not have. A choice was a sentence handed
        # to a narrator; the world it described was never asked to change, and
        # the only channel that could have changed it -- a `tool_calls` array --
        # is unsamplable under the turn grammar.
        #
        # It runs HERE, after the background tick and before anything plans or
        # writes, for three reasons. The agents must negotiate against the state
        # the player's action produced rather than the one it replaced. The
        # narrator must be told the outcome instead of inventing it. And it must
        # be outside the narration transaction, so a draft the evaluator rejects
        # cannot un-walk a walk that was really taken.
        #
        # Legality is re-checked inside `execute_intent` against the live state,
        # so an intent that has gone illegal since it was written comes back as
        # an engine-authored refusal -- which is narration input, never silence.
        from engine.world import law

        # Whether a scene owned the turn BEFORE the choice ran. Read only for
        # a story with a Law; see the patrol below.
        scene_at_start = False
        if law.declared():
            from engine.game.intents import scene_owns_turn

            scene_at_start = scene_owns_turn(state)

        # READ RECEIPTS (v0.23.0 T15, spec §10.6): who the player was with in person as the turn BEGAN --
        # a closer may end the scene, and its prose is checked all the same. "" for every other story
        # (`paths.social` undeclared: nothing imported, nothing read).
        from engine import social

        scene_pid = ""
        scene_lines = ""
        began_in_scene = False
        if social.declared():
            from engine.social import scene as social_scene

            began_in_scene = social.scene_open(state)
            # The scene's person, or (T18, spec §12.3) the household partner at home and free: either is
            # with the player in person, voiced from the companion block and fact-checked the same way.
            scene_pid = social_scene.present_pid(state)
            if scene_pid:
                # The scene line and companion block as the turn began (review I1): a closer ends the scene
                # before the prompt is built, and its goodbye is narrated -- and checked -- against these.
                scene_lines = social_scene.narrator_lines(state)

        # THE COMPLIANCE CONTEXT (v0.26.0 item 6, spec §7.1): every model call this turn makes is recorded
        # under its role -- the narrator's (`scene` in a phone story's in-person scene, `world` for its world
        # narration, else `storyteller`), the planners' (carried into `_gather`'s threads), the character's
        # and the companion's. Metadata only; the turn's own bytes are untouched.
        from engine.telemetry import compliance

        compliance_turn = {
            "story": compliance.story_slug(),
            "turn": int(state.turn_number) + 1,
            "session": str(state.session_id or ""),
        }
        narrator_role = "scene" if scene_pid else ("world" if social.declared() else "storyteller")

        # COUNTERFACTUALS (v0.26.0 item 4, spec §5.4 step 0): the pre-intent capture, taken after the
        # background tick and gossip and before the choice runs -- only for a story with a
        # `counterfactuals:` block whose previous payload offered another intent. None otherwise,
        # and then nothing in this turn moves. `session.last_turn` is still the previous payload here.
        from engine.game import counterfactuals

        try:
            pre_turn = counterfactuals.capture_if_needed(session, intent)
        except Exception as exc:  # noqa: BLE001 -- a projection must never cost a turn
            logger.warning("[default_state] Counterfactual capture skipped (operation=run_turn): %s", exc)
            pre_turn = None

        # THE TURN JOURNAL (v0.26.0 item 5, spec §6.2-§6.3): on a store that keeps files, never hosted,
        # the choices the player chose from (the previous payload's), the counters before the choice,
        # and -- on a checkpoint turn -- the same pre-intent capture, taken once: the counterfactual
        # pass's when it took one, else here. Nothing else in the turn reads any of it.
        journal_pre: Optional[PreTurn] = None
        journal_offered: list[dict[str, Any]] = []
        rng_before: dict[str, int] = {}
        try:
            journalling = _journals(session)
            if journalling:
                rng_before = {str(k): int(v) for k, v in (state.rng_counters or {}).items()}
                journal_offered = [
                    {"label": str(c.get("text") or ""),
                     "intent": dict(c["intent"]) if isinstance(c.get("intent"), dict) else None}
                    for c in ((session.last_turn or {}).get("choices") or []) if isinstance(c, dict)]
                if _checkpoint_turn(session):
                    from engine.game import fork as fork_module

                    journal_pre = pre_turn if pre_turn is not None else fork_module.capture(state, session.ledger)
        except Exception as exc:  # noqa: BLE001 -- a record must never cost a turn
            logger.warning("[default_state] Turn journal capture skipped (operation=run_turn): %s", exc)
            journalling, journal_pre = False, None

        intent_receipts: list[dict[str, Any]] = []
        if intent:
            from engine.agents.tool_dispatcher import execute_intent

            intent_receipts = execute_intent(intent, session.engine, overlay=overlay)
            if social.declared() and isinstance(intent, dict) and intent.get("typed"):
                # A phone story's typed line, read under the lock (v0.23.0 addendum 4 §3): its receipt says so,
                # and the narrator is told what the engine read it as. Only `engine/social/typed.py` sets `typed`.
                from engine.social import typed as social_typed

                social_typed.mark(intent, intent_receipts)

        # WHAT THE AUTHOR SAID THE CHOICE DOES BEYOND ITS INTENT. After the
        # intent, so the deed is witnessed where the choice left the player and
        # the branch knows whether the roll passed; before the patrol, so a
        # scene it opens (the Lantern's stop) or a cell it closes stands the
        # patrol down this turn, as any open scene does.
        if authored:
            from engine.game import authored_choice

            intent_receipts = intent_receipts + authored_choice.resolve(
                state, authored, intent, intent_receipts
            )

        # THE WATCH'S TURN. Once a turn, after the choice has landed -- so a
        # walk into a watchman's street is seen in that street -- and before
        # anything narrates, so the stop is an input to the prose. On a hit
        # it opens the story's arrest scene and hands the narrator who knew
        # which face. `law.declared()` first: a story with no Law rolls
        # nothing and keeps its turn exactly as it was.
        #
        # NOT on a turn that began inside a scene. The choice may have just
        # ANSWERED it -- won the run from the watch_stop, closed a card -- and
        # the patrol would otherwise find the scene gone and have the same
        # watchman stop the player again in the same breath. The next turn
        # may.
        if law.declared() and not scene_at_start:
            stop = law.patrol(state)
            if stop is not None:
                intent_receipts = intent_receipts + [stop]

        # THE AUTHORED SCENE, DEALT BY THE ENGINE.
        #
        # A story that declares `paths.decks` gets its hand dealt here. Nothing
        # did this before: `deck.draw` was called only by
        # scripts/simulate_decks.py and by tests, so The Wicked Garden's 11
        # decks and 386 beats -- the largest body of authored prose in the repo
        # -- were unreachable by playing, and its only `ending_lock` sits on a
        # card in a deck nothing dealt. The game could not be finished.
        #
        # Placed HERE for the same three reasons the intent above is: after the
        # background tick so a deck's `when:` sees the state the tick produced;
        # after the intent so a travel that fills a clock can force its scene on
        # the same turn; before the pipeline so the agents negotiate against the
        # hand that was dealt; and before narration so the narrator is TOLD the
        # card rather than inventing one.
        #
        # Returns [] on its first line for a story that declares no decks --
        # which is The Clockwork Dark and NEON CITY, whose turns are unchanged
        # by construction rather than by a flag anyone has to set.
        #
        # THE MORNING (v0.27.0 E1): a turn whose own card receipt carries a
        # `night` (a chapter's hand finished and the clock moved to its morning)
        # deals nothing more, so the next turn is the player's own; nothing is
        # saved for it, and a story with no `on_finish` deck never sees a night.
        from engine.content import director

        intent_receipts = intent_receipts + director.ensure_scene(
            state, ledger=session.ledger, deal=not _night_fell(intent_receipts)
        )

        # Push narration to the browser as it is generated. Without this the
        # player watches a frozen screen for the whole completion, then the
        # paragraph appears at once.
        stream_to_client = None
        if emit_callback is not None:
            turn_index = state.turn_number + 1

            def stream_to_client(text: str) -> None:
                emit_callback(
                    "narration_delta",
                    {
                        "session_id": state.session_id,
                        "turn": turn_index,
                        "text": text,
                    },
                )

            # The reasoning channel, on its own event.
            #
            # The backend already separates reasoning from narration and
            # StorytellerAgent already accepts an on_reasoning sink -- nothing
            # consumed it, so on this hardware the player watched a blank
            # screen for the 10-14 seconds before the first narration token
            # while the model was, in fact, saying interesting things about
            # their game the whole time.
            #
            # Deliberately NOT merged into narration_delta: reasoning must
            # never reach the narration decoder or the tag buffer, or a model
            # musing "maybe [IMAGE:forest]" fires a real image generation.
            def stream_reasoning(text: str) -> None:
                emit_callback(
                    "reasoning_delta",
                    {
                        "session_id": state.session_id,
                        "turn": turn_index,
                        "text": text,
                    },
                )

            session.storyteller.on_reasoning = stream_reasoning

        # PLAN -> NEGOTIATE -> COMMIT, ahead of narration.
        #
        # Every declared agent proposes against the SAME pre-commit state and
        # the same player action, seeing only what its knowledge scopes allow;
        # the story's rule table decides whose intent leads and which choices
        # survive; the accepted effects land in one atomic commit through the
        # single writer, with the proposing agent recorded.
        #
        # The ordering is the whole point. Until now the narrator ran to
        # completion and committed, and the second agent was handed the finished
        # prose -- an agent that has already written cannot be argued with. So
        # nothing is written until the argument is over, and the narrator then
        # writes ONCE, knowing the answer.
        #
        # `ran=False` for a story declaring fewer than two agents -- the
        # flagship, which declares no roster: `agreed` is empty, the block is
        # empty, and the turn below is byte-for-byte the turn it had. The
        # Wicked Garden declares two agents and takes the pipeline path.
        with compliance.compliance_context(narrator_role, **compliance_turn):
            agreed = _negotiate(
                state,
                player_action,
                ledger=session.ledger,
                # THE SESSION'S MODEL, NOT THE PIPELINE'S OWN DEFAULT.
                #
                # `SessionStore._build` hands `llm_fn` to the Storyteller and the
                # Assistant and to nothing else, so before this line there was NO
                # WAY FOR A CALLER TO STUB THE PIPELINE'S AGENTS -- `_gather` fell
                # through to the real backend and made what its docstring calls
                # "blocking HTTP calls to LM Studio", several per turn.
                #
                # That made every test of a multi-agent story quietly non-hermetic
                # and non-deterministic, and it was 69% of the suite's wall clock:
                # measured at 171s for NEON CITY (three agents), 90s for the Garden
                # and 82s for dev-story, against 8.4s for the flagship (fewer than
                # two PIPELINE participants, so the pipeline never ran) and 7.8s for
                # a rosterless story. The shape of that spread is the
                # tell: it tracks roster size, not test difficulty.
                #
                # Production behaviour is unchanged. `StorytellerAgent.__init__`
                # stores `llm_fn` exactly as given, so a real run passes None here
                # and `run_pipeline` resolves its backend as it always did.
                llm_fn=session.storyteller.llm_fn,
            )

        # The scene's fact checks on the prose (v0.23.0 T15): passed only on a turn that began in a scene,
        # so every other turn's call is exactly the one it was.
        checks: dict[str, Any] = {}
        agreed_text = narration_block(agreed)
        if scene_pid:
            from engine.scenes.default_scene import report_scene_prose_fallback
            from engine.social import scene as social_scene

            checks["prose_check"] = social_scene.prose_check(
                state, scene_pid, intent_receipts,
                on_fallback=lambda: report_scene_prose_fallback(
                    session, (time.perf_counter() - started_at) * 1000.0),
                context=scene_lines,
                at_home=not began_in_scene,     # the household partner, no scene: the home checks (T18 fix I3)
            )
            if began_in_scene and not social.scene_open(state):
                # The scene ended inside the intent: the world block no longer carries it, so the lines read
                # before the intent go to this turn's prompt as a system block. A turn begun at home with no
                # scene appends nothing: a partner who went out is told by the world block's household line.
                agreed_text = "\n\n".join(filter(None, [agreed_text, scene_lines]))

        try:
            with compliance.compliance_context(narrator_role, **compliance_turn) as narrator_ctx:
                storyteller_result = session.storyteller.run_turn(
                    player_action,
                    on_delta=stream_to_client,
                    agreed_block=agreed_text,
                    intent_receipts=intent_receipts,
                    **checks,
                )
        finally:
            # What the prompt rendered from the moved journal has now been
            # narrated (or the turn failed trying; either way it was offered).
            from engine.game import moved
            from engine.world import agendas

            moved.clear_shown(state)
            # The signs that prompt showed, recorded seen through
            # `agenda_trace_seen` (a no-op without paths.agendas).
            agendas.clear_shown(state)
            # The agent outlives the turn. Leaving the sink attached would have
            # a later non-socket turn (the HTTP route, a test) emit into a
            # callback closed over a dead request context.
            session.storyteller.on_reasoning = None

        # The second voice.
        #
        # When the pipeline ran, she has ALREADY SPOKEN -- her words came out of
        # her plan, before the narrator wrote, and the narrator was handed them
        # verbatim. So there is nothing left to ask her: calling her again here
        # would be a second model call producing a second line for a turn that
        # already has hers, and the two would disagree.
        #
        # A story with no roster falls through to exactly what it had: its own
        # character agent reacting to finished prose, or the companion.
        speaker = agreed.speaker() if agreed.ran else None
        if speaker is not None:
            character_result = CharacterTurn(
                agent=speaker.agent, text=speaker.line, spoke=True
            )
            assistant_result = None
        elif agreed.ran:
            # The pipeline ran and nobody chose to speak. Silence is a real
            # outcome and the companion must not be summoned to fill it.
            character_result = CharacterTurn(agent=agreed.lead)
            assistant_result = None
        else:
            character = _character_agent(session)
            if character is not None:
                with compliance.compliance_context("character", **compliance_turn):
                    character_result = character.run_turn(storyteller_result.narration)
                assistant_result = None
            else:
                character_result = None
                with compliance.compliance_context("assistant", **compliance_turn):
                    assistant_result = session.assistant.run_turn(storyteller_result.narration)

    # Quest evaluation APPLIES effects -- reward gold, items, boons, and the
    # `ending_lock`/`ending_module` pair a finale quest carries. So it has to
    # run BEFORE the payload snapshots `state`, or the screen shows the purse
    # from before the reward while the autosave below writes the one after it,
    # and a quest-fired ending is reported a full turn late.
    #
    # Not any earlier than this, though: the ledger facts it writes would then
    # enter THIS turn's prompt instead of the next one's, which changes what the
    # narrator was told after it has already written.
    quest_events = _evaluate_quests(session)

    # The counterfactual pass (spec §5.5): after the quests, before the payload, so a door's own
    # counterfactual is in the epilogue this turn renders and in the autosave. Never a reason to
    # lose the turn. A no-op without a capture.
    counterfactual: Optional[dict[str, Any]] = None
    pivotal = False
    if pre_turn is not None:
        marks_before = state.counterfactuals
        try:
            with active_engine(session.engine):
                counterfactual = counterfactuals.run_pass(session, pre_turn, intent or {}, quest_events,
                                                          intent_receipts)
        except Exception as exc:  # noqa: BLE001 -- a projection must never cost a turn
            logger.warning("[default_state] Counterfactual pass skipped (operation=run_turn): %s", exc)
        # A candidate was classed and computed: `mark_day` replaced the block (the effect assigns a new
        # dict on every op), so the journal calls the turn pivotal and the thinning keeps its checkpoint.
        pivotal = state.counterfactuals is not marks_before

    choices = _label_intents(state, merge_choices(agreed, storyteller_result.choices))
    if social.declared():
        # READ RECEIPTS: the world's own choices follow the narrator's, so a turn whose choices carry no
        # intent never leaves the player with nothing that passes time. Every other story's row is unchanged.
        from engine.social import away

        choices = away.with_world_choices(state, choices)
    else:
        choices = _with_scene_choices(state, choices)

    turn_payload = {
        "session_id": state.session_id,
        "save_id": session.save_id,
        "narration": storyteller_result.narration,
        # The narrator's options plus whatever the agents' plans put on the
        # table, deduped and renumbered. Identical to the narrator's own list
        # when no pipeline ran.
        #
        # `_label_intents` adds the player-facing consequence to any option
        # that declared one, so a choice that will move or spend says so on
        # the chip instead of only in the save file afterwards.
        "choices": choices,
        "state": state.to_client_dict(),
        "tool_receipts": storyteller_result.tool_receipts,
        "evaluation": storyteller_result.evaluation.to_dict(),
        "media": storyteller_result.media,
        # Presence, not just the line: portrait, form, trust and the two
        # awareness gates, so the companion column has something to be even on
        # a turn the Assistant chooses to stay silent for.
        # The companion column. For a story running a CHARACTER instead, the
        # same slot carries her line -- the column is "the other voice", and
        # giving her a second one would mean the client had to learn which
        # stories have which. `character` marks who it is.
        "assistant": (
            assistant_presence(state, assistant_result)
            if character_result is None
            else {
                **assistant_presence(state),
                "character": character_result.agent,
                # Her portrait is resolved inside `assistant_presence` from the
                # roster's declared CHARACTER, so it is already correct here and
                # on the opening and resume frames too. One source of truth.
                "text": character_result.text,
                "spoke": character_result.spoke,
            }
        ),
        "llm_unavailable": storyteller_result.llm_unavailable,
        # False when the accepted narration survived a cut-short generation and
        # had its unfinished tail trimmed off. The client uses it to decide
        # nothing visual; it exists so a truncation is visible in the payload
        # and the logs rather than only as a sentence that stops dead.
        "narration_complete": storyteller_result.narration_complete,
        "finish_reason": storyteller_result.finish_reason,
        # Rule breaches from the governance chain (R001-R005). Almost always
        # empty; carried so the client can surface a failing turn instead of
        # the player noticing something is wrong three turns later.
        "governance": storyteller_result.governance,
    }
    # What the engine was asked to do and what it decided. Present only on a
    # turn that actually carried a mechanic -- a pure
    # conversation turn ships the payload it always shipped.
    #
    # `resolved` is the honest half: an intent can be declared, re-checked
    # against a world that has moved, and REFUSED, and a client or a transcript
    # that only saw `intent` would have no way to tell the two apart.
    if intent:
        turn_payload["intent"] = dict(intent)
        turn_payload["intent_resolved"] = bool(
            intent_receipts and all(r.get("success") for r in intent_receipts)
        )


    # The turn journal: who proposed what, which rule fired, what it cost the
    # loser, and every effect the commit applied or refused. Added only when a
    # negotiation actually happened -- a turn where one agent
    # narrated has nothing to report and should not carry an empty block.
    #
    # `to_dict()` never includes a plan's `private`. A character's real motive
    # reaching the payload is a motive the browser has, the logs have, and
    # telemetry has.
    if agreed.ran:
        turn_payload["negotiation"] = agreed.to_dict()

    # The run is over, and here is what it reads like.
    #
    # Rides on turn_update rather than a new socket event: the client's INBOUND
    # table is asserted against every server emit (tests/test_ui_contract.py),
    # and an ending is a property of the turn that ended the story rather than
    # a thing that happens on its own schedule. Absent while a run is running
    # and absent forever for a story that declares no endings -- which is no
    # shipped game any more. All four declare `paths.endings`, so every one of
    # them can send this key, and the client must handle it rather than treat
    # it as a Garden-only extra.
    ending = epilogue_module.for_state(state)
    if ending is not None:
        turn_payload["ending"] = ending.to_dict()

    # A phone story's world layer (READ RECEIPTS) draws its plate from the frame, so its world turn carries the
    # plate for the room or venue it ended in, and `last_turn` (a refresh) with it. Every other story's payload
    # is unchanged (its plate rides on `image_ready`; the turn goldens pin it). `engine.social` is config-only.
    from engine import social

    if social.declared():
        turn_payload["scene_image"] = scene_image_url(state)

    session.last_turn = turn_payload

    if quest_events:
        turn_payload["quest_events"] = quest_events

    # Fold the finished turn into the process-wide aggregates behind
    # /api/metrics. Never allowed to fail a turn: a telemetry collector that
    # can break the game it is measuring is worse than no telemetry.
    try:
        from engine.telemetry import get_oracle

        get_oracle().record_turn(
            turn_payload,
            latency_ms=(time.perf_counter() - started_at) * 1000.0,
            evil_progress=float(state.evil_progress),
        )
    except Exception as exc:  # noqa: BLE001 -- measurement must not break play
        logger.warning(
            "[default_state] Telemetry failed, continuing "
            "(operation=run_turn): %s",
            exc,
        )

    # The compliance record's `turn` row (v0.26.0 item 6, spec §7.2), and a scene turn's `scene` row: the
    # evaluator's scores (each note as its rule code), the retries and their reasons, whether the narrator
    # declared an intent and the engine honoured it, how many of the narrator's own choices carried none.
    # `retries`, `model` and `profile` travel here, beside the payload, never in it. Never fails a turn.
    _record_turn_compliance(narrator_ctx, storyteller_result, intent, turn_payload, checks.get("prose_check"))

    # The turn journal's record (v0.26.0 item 5, spec §6.2): beside the payload, never in it; `_autosave`
    # writes it after the transcript line. `model` and `profile` are the narrator's call's (item 6's context).
    turn_record: Optional[TurnRecord] = None
    if journalling:
        from engine.telemetry import compliance

        turn_record = TurnRecord(
            offered=journal_offered,
            chosen={"label": _chosen_label(player_action), "intent": dict(intent) if intent else None},
            intent_resolved=turn_payload.get("intent_resolved") if intent else None,
            tool_receipts=list(storyteller_result.tool_receipts or []),
            evaluation=dict(turn_payload.get("evaluation") or {}),
            negotiation=turn_payload.get("negotiation"),
            governance=list(storyteller_result.governance or []),
            quest_events=list(quest_events or []),
            finish_reason=str(storyteller_result.finish_reason or ""),
            llm_unavailable=bool(storyteller_result.llm_unavailable),
            retries=int(storyteller_result.retries),
            model=compliance.model_name(narrator_ctx.get("model", "")) if narrator_ctx.get("model") else "",
            profile=str(narrator_ctx.get("profile") or ""),
            tick_hours=float(tick_hours or 0.0),
            rng_counters_before=rng_before,
            pre=journal_pre,
            pivotal=pivotal,
            counterfactual={"score": int(counterfactual["score"])} if counterfactual else None,
        )

    # READ RECEIPTS (v0.23.0 T13, pre-flight F30): a scene turn's narration goes to the run's archive as a
    # `scene` row, never into state or memory (spec §7.1). Before the autosave, which keeps the row's number.
    # `engine.social` itself is config-only (v0.22 Plan decision 2): for every other story this reads
    # `paths.social`, finds none, and imports and runs nothing.
    from engine import social

    if social.declared():
        from engine.social import scene as social_scene

        social_scene.archive_turn(session, storyteller_result.narration)

    # The summarizer's model call runs here, after every role's context above has closed: it is entered
    # again so its compliance record names the turn's story, turn and session (v0.26.0 T13, review M1).
    with compliance.compliance_context("summarizer", **compliance_turn):
        _record_memory(session, player_action, storyteller_result)
    _autosave(session, player_action, storyteller_result.narration, turn=turn_record)
    if getattr(session, "ending", False):
        # Hosted (v0.20.0 T15 fix round 2, N4; rule 1): the turn ran but was
        # not saved, because the account was closed during it. The player is
        # told, in the engine's words, inside the narration the client shows
        # (no client change this release) and as ``notice``.
        turn_payload["notice"] = TURN_NOT_SAVED
        turn_payload["narration"] = f"{turn_payload.get('narration') or ''}\n\n{TURN_NOT_SAVED}".strip()

    if emit_callback:
        # streamed=True tells the client the narration text already arrived via
        # narration_delta, so it finalizes the live entry instead of appending
        # the whole paragraph a second time.
        #
        # `narration` in this payload is AUTHORITATIVE and the client replaces
        # the streamed entry's text with it. That is not belt-and-braces: the
        # evaluator retry deliberately does not stream, so on a retried turn
        # the text the player watched appear is a REJECTED draft, and until now
        # it was the only thing they ever saw. It is also the point at which a
        # narration trimmed back to its last complete sentence lands.
        emit_callback("turn_update", {**turn_payload, "streamed": stream_to_client is not None})
        for receipt in storyteller_result.tool_receipts:
            if receipt.get("type") == "dice":
                emit_callback("dice_result", receipt.get("result", {}))
        # portrait_ready was in the client's INBOUND table with nothing emitting
        # it and no reducer case, so it was dead in both directions -- and its
        # presence in INBOUND suppressed the socket.onAny drift warning built
        # to catch exactly that. It carries the companion's painted face now.
        portrait = turn_payload["assistant"].get("portrait", "")
        if portrait:
            emit_callback(
                "portrait_ready",
                {
                    "kind": "assistant",
                    "form": turn_payload["assistant"].get("form", ""),
                    "url": portrait,
                },
            )
        # Three of the four branches above leave `assistant_result` None, and
        # BOTH of the ones a pipeline story takes are among them -- so every
        # Wicked Garden turn raised here, after the payload was already built
        # and the player had already watched the narration stream in.
        #
        # A character's line needs no event of its own: it rides in the turn
        # payload's `assistant` block, which the client's turn_update reducer
        # renders. This event exists for the companion, who speaks on an agency
        # roll the payload alone does not announce.
        if assistant_result is not None and assistant_result.spoke:
            emit_callback(
                "assistant_speak",
                {
                    "text": assistant_result.text,
                    "form": assistant_result.form,
                    "voice_style": assistant_result.voice_style,
                    # The column re-renders on this event alone when the turn
                    # payload has not landed yet; without the portrait here the
                    # face would blink out for the duration of a spoken line.
                    "portrait": portrait,
                    "trust": turn_payload["assistant"].get("trust", 0),
                    "hint_tier": assistant_result.hint_tier,
                },
            )
        for img in storyteller_result.media.get("images", []):
            emit_callback(
                "image_ready",
                {
                    "url": img.get("url", ""),
                    "location_id": img.get("payload", {}).get("location_id", ""),
                },
            )
        for cut in storyteller_result.media.get("cutscenes", []):
            emit_callback(
                "cutscene_start",
                {
                    "id": cut.get("payload", {}).get("cutscene_id", ""),
                    "video_url": cut.get("url", ""),
                    "captions": cut.get("payload", {}).get("captions", []),
                },
            )

    return turn_payload


__all__ = [
    "DefaultSessionStore",
    "opening_choices",
    "opening_narration",
    # Re-exported from engine.session, which is now their home. Anything that
    # imported them from here keeps working.
    "GameSession",
    "SessionStore",
    "assistant_portrait_url",
    "assistant_presence",
    "default_archetype",
    "nominal_tick_hours",
    "opening",
    "resolve_player_action",
    "stale_choice",
    "resolve_authored_choice",
    "resolve_player_intent",
    "resume_opening",
    "run_turn",
    "scene_image_url",
]
