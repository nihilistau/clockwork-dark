/**
 * The scrolls the player is actually holding, and what the engine will let them do with each.
 *
 * WHAT FEEDS THIS
 * ---------------
 * `state.world.threads` (`threads.summary()`: a live contract trimmed to the six things a reader needs; the
 * key exists only for a story that declares `paths.threads`, which gates this overlay out of a plugin
 * borrowed by a story with no bargains) and `GET /api/intents/overlay` through core's `useOverlayIntents`.
 *
 * EVERY PRESS IS AN INTENT (v0.27.0 section 7, rule 1)
 * ----------------------------------------------------
 * Settle (`discharge`, a thread id), Renegotiate (`renegotiate`, `thread_id/variant_id`), Cut (`cut`,
 * `thread_id/cutter`) and, under On offer, Strike (`bargain`, a template id) are `{action, target, label}`
 * handed to `onAct`; the engine re-checks each under the turn lock and runs its skill before the narrator
 * speaks. No sentence is typed here any more: a typed line declares no intent, so the prose could tell of a
 * cut the save never made. "Accept" is gone: keeping a contract is not an action.
 *
 * A move the server does not list is drawn and not pressable, with its reason. While a dealt card (or any
 * scene) owns the turn nothing here is pressable, and the server's own refusal sentence says so.
 *
 * THE VEILED RULE IS NOT TOUCHED HERE. Nothing on this screen is a meter. The only number is `due_day`, a
 * calendar date the story tells the player out loud when the bargain is struck.
 */
import React from "react";

import Modal from "@core/parts/Modal.jsx";
import { offerRow, overlayTurnKey, useOverlayIntents } from "@core/hooks/useOverlayIntents.js";
import ContractScroll from "./ContractScroll.jsx";
import { WaxSealButton } from "./Buttons.jsx";

/** The engine's refusal while a card, an encounter, a set-piece or a job owns the turn (`OVERLAY_SCENE_REFUSAL`). */
export const HELD = "That will have to wait: what is in front of you comes first.";
/** Shown in place of a reason while a turn runs or the list has not answered: no guess at why. */
const WAITING = "Waiting for the turn to finish.";

/**
 * What each declared cutter is, in words.
 *
 * Keyed off `data/rules/threads.yaml`'s `cutters:` block -- the story's own
 * vocabulary, not the engine's. A cutter this table has no line for still
 * appears, spelled out of its id, because a thread that says it can be severed
 * by something must show the player what that something is even when nobody
 * has written the sentence yet.
 */
const CUTTER_WORDS = {
  mirror_glass_knife: "a knife of mirror-glass, which is spent in the cutting",
  law: "the law, if you have read enough of it to say the words",
  death: "death, which is not a plan",
  sovereign_word: "a sovereign's word, if you have a seat to speak it from",
};

const say = (id) => CUTTER_WORDS[id] || String(id).replace(/_/g, " ");

/** Gold is the Garden's own hand; silver is Ashen Vale's. */
function inkFor(source) {
  return /ashen|vale|frost/i.test(String(source || "")) ? "silver" : "gold";
}

/**
 * The clauses of a live contract, as rows a player can read: what it binds, when it comes due, and each
 * way out it admits. They are read, not picked: what can be DONE about them is the moves below.
 */
function termsOf(thread) {
  const rows = [];

  for (const tag of thread.tags || []) {
    rows.push({
      id: `tag:${tag}`,
      tag,
      text: `This thread binds you in ${tag.toLowerCase()}.`,
    });
  }

  rows.push(
    thread.due_day
      ? {
          id: "due",
          tag: "Due",
          text: `It comes due on day ${thread.due_day}.`,
          cost: "unpaid, it breaks",
        }
      : {
          id: "due",
          tag: "Open",
          text: "No day is named. It simply holds.",
        }
  );

  for (const cutter of thread.can_cut_with || []) {
    rows.push({
      id: `cut:${cutter}`,
      tag: "Severance",
      text: `It can be cut with ${say(cutter)}.`,
      cost: "cutting costs",
    });
  }

  return rows;
}

const DEAD_WHY = {
  discharge: "Not yet: this bargain falls due at its own moment.",
  renegotiate: "Nothing in it can be reopened now.",
  cut: "Not in reach now: you lack what cutting it would take.",
};

/** The moves a scroll draws for one thread, each live only when the server lists the pair. */
function movesFor(thread, offer, busy) {
  const held = Boolean(offer?.scene_owns_turn) || busy;
  const loaded = Object.keys(offer?.actions || {}).length > 0;
  const why = (kind) => (offer?.scene_owns_turn ? HELD : busy || !loaded ? WAITING : DEAD_WHY[kind]);
  const moves = [];

  const settle = offerRow(offer, "discharge", thread.id);
  moves.push({
    key: "discharge",
    kind: "discharge",
    verb: "Settle",
    label: "Pay what it asks, and be done.",
    live: Boolean(settle) && !held,
    why: settle && !held ? "" : why("discharge"),
    act: { action: "discharge", target: thread.id, label: `Settle: ${settle?.label || thread.terms || thread.id}` },
  });

  const variants = (offer?.actions?.renegotiate || []).filter((row) => row.target.startsWith(`${thread.id}/`));
  if (variants.length === 0) {
    moves.push({
      key: "renegotiate",
      kind: "renegotiate",
      verb: "Renegotiate",
      label: "Reopen it as a different contract.",
      live: false,
      why: why("renegotiate"),
    });
  }
  for (const row of variants) {
    moves.push({
      key: `renegotiate:${row.target}`,
      kind: "renegotiate",
      verb: "Renegotiate",
      label: row.label,
      live: !held,
      why: held ? why("renegotiate") : "",
      act: { action: "renegotiate", target: row.target, label: `Renegotiate: ${row.label}` },
    });
  }

  for (const cutter of thread.can_cut_with || []) {
    if (cutter === "death") continue; // an event, never a button
    const target = `${thread.id}/${cutter}`;
    const row = offerRow(offer, "cut", target);
    moves.push({
      key: `cut:${cutter}`,
      kind: "cut",
      verb: "Cut",
      label: `with ${say(cutter)}`,
      live: Boolean(row) && !held,
      why: row && !held ? "" : why("cut"),
      act: { action: "cut", target, label: `Cut with: ${say(cutter)}` },
    });
  }
  return moves;
}

function Scroll({ thread, offer, busy, onAct, onClose }) {
  const who = thread.source || "someone who did not sign their name";
  const moves = movesFor(thread, offer, busy);

  /** Press it, then close: the answer is the turn, and the scroll is read. */
  const press = (move) => {
    if (!move.act) return;
    onAct?.(move.act);
    onClose?.();
  };

  return (
    <ContractScroll
      // The tags ARE the contract's nature, in the story's own declared vocabulary.
      title={(thread.tags || []).join(" · ") || "A bargain"}
      offeredBy={who}
      preamble={thread.terms}
      terms={termsOf(thread)}
      seal={thread.sealed_by || "a word"}
      ink={inkFor(who)}
      moves={moves}
      onPress={press}
    />
  );
}

/** The templates the server says could be struck now. */
function OnOffer({ offer, busy, onAct, onClose }) {
  const rows = offer?.actions?.bargain || [];
  if (rows.length === 0) return null;
  const held = Boolean(offer?.scene_owns_turn) || busy;
  return (
    <section className="scroll__on-offer" aria-label="On offer">
      <h3 className="scroll__title">On offer</h3>
      <ul className="scroll__offers">
        {rows.map((row) => (
          <li key={row.target} className="scroll__move" data-live={held ? "false" : "true"}>
            <WaxSealButton
              action="accept"
              label="Strike"
              disabled={held}
              title={held && offer?.scene_owns_turn ? HELD : undefined}
              onClick={() => {
                if (held) return;
                onAct?.({ action: "bargain", target: row.target, label: `Strike: ${row.label}` });
                onClose?.();
              }}
            />
            <span className="scroll__move-text">
              <span className="scroll__move-label">{row.label}</span>
              {offer?.scene_owns_turn && <span className="scroll__why">{HELD}</span>}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function ContractsOverlay({ state, sessionId, busy, onAct, onClose }) {
  const threads = state?.world?.threads || [];
  const { offer } = useOverlayIntents(sessionId, overlayTurnKey(state));
  const offered = (offer?.actions?.bargain || []).length > 0;

  return (
    <Modal title="What you have signed" onClose={onClose} wide>
      {offer?.scene_owns_turn && <p className="overlay__hold">{HELD}</p>}
      {threads.length === 0 ? (
        <p className="overlay__empty">
          Nothing yet. You have not agreed to anything you cannot walk away
          from {"—"} which, here, is a thing worth noticing rather than assuming.
        </p>
      ) : (
        <div className="scrolls">
          {threads.map((thread) => (
            <Scroll
              key={thread.id}
              thread={thread}
              offer={offer}
              busy={busy}
              onAct={onAct}
              onClose={onClose}
            />
          ))}
        </div>
      )}
      {offered && <OnOffer offer={offer} busy={busy} onAct={onAct} onClose={onClose} />}
    </Modal>
  );
}
