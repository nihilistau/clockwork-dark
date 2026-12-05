/**
 * THE PAPER — every instrument the Sprawl is currently holding against you, and what the runner may do
 * with each.
 *
 * WHAT FEEDS THIS: `state.world.threads` (`threads.summary()`; the key exists only for a story that
 * declares `paths.threads`, which is what the plugin's `when` gate tests) and `GET /api/intents/overlay`
 * through core's `useOverlayIntents`.
 *
 * WHY THIS STORY HAS THIS SCREEN AT ALL. "Money is the moral system. Every kindness has a cost shown or
 * implied; every cruelty has an invoice" (BIBLE section 7.3). A thread here is the invoice: the marker
 * Collections holds, Dita's fifteen percent, Dane's four seconds, Wren's bill. And the endings read them,
 * so settling and cutting are not two flavours of "close it", they are the last act's actual fork.
 *
 * EVERY PRESS IS AN INTENT (v0.28.0 spec section 7, rule 1). Settle (`discharge`, a thread id),
 * Renegotiate (`renegotiate`, `thread_id/variant_id`), Cut (`cut`, `thread_id/cutter`) and, under On the
 * table, Strike (`bargain`, a template id) are `{action, target, label}` handed to `onAct`; the engine
 * re-checks each under the turn lock and runs its skill before the narrator speaks. No sentence is typed
 * here: a typed line declares no intent, so the prose could tell of a cut the save never made. A pair
 * the server does not list is drawn and not pressable, with its reason; while a card, an encounter or a
 * set-piece owns the turn nothing is pressable and the engine's refusal sentence says so.
 *
 * A `Patron` commission is an instrument, not a bargain: it is held, never settled, lapsed or cut, so it
 * is drawn with no buttons.
 *
 * THE VEILED RULE IS NOT IN PLAY HERE. Nothing on this screen is a meter. The one number is `due_day`, a
 * calendar date the story states out loud when the paper is signed.
 */
import React from "react";

import Modal from "@core/parts/Modal.jsx";
import { offerRow, overlayTurnKey, useOverlayIntents } from "@core/hooks/useOverlayIntents.js";

/** The engine's refusal while a card, an encounter, a set-piece or a job owns the turn (`OVERLAY_SCENE_REFUSAL`). */
export const HELD = "That will have to wait: what is in front of you comes first.";
const WAITING = "Waiting for the turn to finish.";
/** `threads.discharge`'s own words when `discharge_requires` does not hold. */
const UNMET = "The terms of that bargain cannot be met yet.";

/**
 * What each declared cutter is, in the Sprawl's words (`games/neon-city/data/rules/threads.yaml`'s
 * `cutters:` block). A cutter with no line still shows, spelled out of its id.
 */
const CUTTERS = {
  forged_id: "the paper: a forged identity, spent in the closing",
};

const say = (id) => CUTTERS[id] || String(id).replace(/_/g, " ");

/** The Grid's own marker is sealed by the shard, so cutting it takes the shard with it. */
const isGrid = (thread) => /^grid_marker_\d+$/.test(String(thread.id || ""));

const DEAD_WHY = {
  discharge: UNMET,
  renegotiate: "Nothing in it can be reopened now.",
  cut: "Not in reach now: you lack what cutting it would take.",
};

/** The reason a pair is not pressable: the held sentence first, then waiting, then the pair's own. */
function whyNot(kind, offer, busy) {
  const loaded = Object.keys(offer?.actions || {}).length > 0;
  return offer?.scene_owns_turn ? HELD : busy || !loaded ? WAITING : DEAD_WHY[kind];
}

function Move({ move, onPress }) {
  return (
    <li className="nc-paper__move" data-live={move.live ? "true" : "false"}>
      <button
        type="button"
        className={`btn btn--ghost${move.kind === "cut" ? " nc-paper__break" : ""}`}
        aria-disabled={move.live ? undefined : "true"}
        title={!move.live && move.why ? move.why : undefined}
        onClick={() => move.live && onPress(move)}
      >
        {move.verb}
      </button>
      <span className="nc-paper__move-text">
        <span className="nc-paper__move-label">{move.label}</span>
        {!move.live && move.why && <span className="nc-paper__why">{move.why}</span>}
      </span>
    </li>
  );
}

/** The moves one thread draws, each live only when the server lists the pair and nothing owns the turn. */
function movesFor(thread, offer, busy) {
  const held = Boolean(offer?.scene_owns_turn) || busy;
  const moves = [];

  const settle = offerRow(offer, "discharge", thread.id);
  moves.push({
    key: "discharge", kind: "discharge", verb: "Settle", label: "Pay what it asks, and be done.",
    live: Boolean(settle) && !held, why: settle && !held ? "" : whyNot("discharge", offer, busy),
    act: { action: "discharge", target: thread.id, label: `Settle: ${settle?.label || thread.terms || thread.id}` },
  });

  const variants = (offer?.actions?.renegotiate || []).filter((row) => row.target.startsWith(`${thread.id}/`));
  if (variants.length === 0) {
    moves.push({
      key: "renegotiate", kind: "renegotiate", verb: "Renegotiate", label: "Reopen it as a different contract.",
      live: false, why: whyNot("renegotiate", offer, busy),
    });
  }
  for (const row of variants) {
    moves.push({
      key: `renegotiate:${row.target}`, kind: "renegotiate", verb: "Renegotiate", label: row.label,
      live: !held, why: held ? whyNot("renegotiate", offer, busy) : "",
      act: { action: "renegotiate", target: row.target, label: `Renegotiate: ${row.label}` },
    });
  }

  // Cutters come from the server's `cut` rows; a cutter the thread admits and the server did not list is
  // drawn held, so the way out is visible before it is in reach.
  const listed = (offer?.actions?.cut || [])
    .filter((row) => row.target.startsWith(`${thread.id}/`))
    .map((row) => row.target.slice(thread.id.length + 1));
  const cutters = [...new Set([...(thread.can_cut_with || []), ...listed])];
  for (const cutter of cutters) {
    const target = `${thread.id}/${cutter}`;
    const row = offerRow(offer, "cut", target);
    moves.push({
      key: `cut:${cutter}`, kind: "cut", verb: "Cut",
      label: `with ${say(cutter)}${isGrid(thread) ? ". The shard goes with it." : "."}`,
      live: Boolean(row) && !held, why: row && !held ? "" : whyNot("cut", offer, busy),
      act: { action: "cut", target, label: `Cut with: ${say(cutter)}` },
    });
  }
  return moves;
}

function Record({ thread, offer, busy, onAct, onClose }) {
  const who = thread.source || "an unsigned holder";
  const tags = thread.tags || [];
  const patron = tags.includes("Patron");
  const moves = patron ? [] : movesFor(thread, offer, busy);

  /** Press it, then close: the answer is the turn, and the paper has been read. */
  const press = (move) => {
    if (!move.act) return;
    onAct?.(move.act);
    onClose?.();
  };

  return (
    <article className="nc-paper" data-kind={patron ? "patron" : "bargain"}>
      <header className="nc-paper__head">
        <span className="nc-paper__tags">{tags.length ? tags.join(" · ").toUpperCase() : "UNCLASSIFIED"}</span>
        <span className="nc-paper__holder">{who}</span>
      </header>

      {thread.terms && <p className="nc-paper__terms">{thread.terms}</p>}

      <dl className="nc-paper__rows">
        <div className="nc-paper__row">
          <dt>DUE</dt>
          <dd>{thread.due_day ? `DAY ${String(thread.due_day).padStart(2, "0")}` : "OPEN"}</dd>
        </div>
        <div className="nc-paper__row">
          <dt>SEAL</dt>
          <dd>{thread.sealed_by || "unrecorded"}</dd>
        </div>
      </dl>

      {patron && <p className="nc-paper__instrument">A commission: held while you stand with the house, never settled, never cut.</p>}

      {moves.length > 0 && (
        <ul className="nc-paper__moves">
          {moves.map((move) => (
            <Move key={move.key} move={move} onPress={press} />
          ))}
        </ul>
      )}
    </article>
  );
}

/** The templates the server says could be struck now. */
function OnTheTable({ offer, busy, onAct, onClose }) {
  const rows = offer?.actions?.bargain || [];
  if (rows.length === 0) return null;
  const held = Boolean(offer?.scene_owns_turn) || busy;
  return (
    <section className="nc-paper__table" aria-label="On the table">
      <h3 className="nc-paper__table-title">On the table</h3>
      <ul className="nc-paper__moves">
        {rows.map((row) => (
          <li key={row.target} className="nc-paper__move" data-live={held ? "false" : "true"}>
            <button
              type="button"
              className="btn btn--ghost"
              aria-disabled={held ? "true" : undefined}
              title={held && offer?.scene_owns_turn ? HELD : undefined}
              onClick={() => {
                if (held) return;
                onAct?.({ action: "bargain", target: row.target, label: `Strike: ${row.label}` });
                onClose?.();
              }}
            >
              Strike
            </button>
            <span className="nc-paper__move-text">
              <span className="nc-paper__move-label">{row.label}</span>
              {offer?.scene_owns_turn && <span className="nc-paper__why">{HELD}</span>}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}

export default function PaperOverlay({ state, sessionId, busy, onAct, onClose }) {
  const threads = state?.world?.threads || [];
  const { offer } = useOverlayIntents(sessionId, overlayTurnKey(state));

  return (
    <Modal title="The paper" onClose={onClose} wide>
      {offer?.scene_owns_turn && <p className="overlay__hold">{HELD}</p>}
      {threads.length === 0 ? (
        <p className="overlay__empty">
          Nothing outstanding. Nobody in the Sprawl is currently holding a
          reason to come and find you, which is a thing worth noticing rather
          than assuming.
        </p>
      ) : (
        <div className="nc-papers">
          {threads.map((thread) => (
            <Record key={thread.id} thread={thread} offer={offer} busy={busy} onAct={onAct} onClose={onClose} />
          ))}
        </div>
      )}
      <OnTheTable offer={offer} busy={busy} onAct={onAct} onClose={onClose} />
    </Modal>
  );
}
