/**
 * ContractScroll -- a live bargain and the moves the engine will let you make on it.
 *
 * "Contracts appear as illuminated manuscripts with living ink." The bargain flow is Offer -> Terms ->
 * Seal -> Thread, and a Thread persists "until discharged, broken (costly), or transformed".
 *
 * EVERY BUTTON IS AN INTENT (v0.27.0 §7, rule 1)
 * ----------------------------------------------
 * The scroll draws what the story says a thread can do (`terms`, the severances it admits), and the
 * CALLER says which of those the server lists right now (`GET /api/intents/overlay`). A move the server
 * does not list is drawn and not pressable, with its reason beside it; a press reaches the caller as
 * the move object (its `act` is the `{action, target, label}` to press) and never as a sentence.
 * "Accept" is gone: keeping a contract is not an action.
 *
 *   Settle       `discharge`    pay the bargain's term, when its own moment has come
 *   Renegotiate  `renegotiate`  one button per variant the server lists: a DIFFERENT contract
 *   Cut          `cut`          one button per severance the thread admits (the knife is spent)
 *
 * Renegotiate is a first-class action and is drawn like one: the same seal, size and weight as Settle.
 * Cut carries the danger palette (cold silver) without changing its hit geometry.
 *
 * `ink` is per-faction: gold is the Garden's own hand, silver is Ashen Vale's.
 */
import React from "react";

import { WaxSealButton } from "./Buttons.jsx";

const SEAL = { discharge: "accept", renegotiate: "renegotiate", cut: "refuse" };

/** One pressable-or-not move: `{key, kind, label, verb, note, live, why}`. */
function Move({ move, onPress }) {
  return (
    <li className="scroll__move" data-live={move.live ? "true" : "false"}>
      <WaxSealButton
        action={SEAL[move.kind] || "accept"}
        label={move.verb}
        disabled={!move.live}
        title={!move.live && move.why ? move.why : undefined}
        onClick={() => move.live && onPress?.(move)}
      />
      <span className="scroll__move-text">
        <span className="scroll__move-label">{move.label}</span>
        {move.note && <span className="scroll__move-note">{move.note}</span>}
        {!move.live && move.why && <span className="scroll__why">{move.why}</span>}
      </span>
    </li>
  );
}

export default function ContractScroll({
  title = "A Bargain",
  offeredBy,
  preamble,
  terms = [],
  seal = "a word",
  ink = "gold",
  moves = [],
  onPress,
}) {
  return (
    <section className="scroll" data-ink={ink} aria-label={title}>
      <header className="scroll__head">
        <h2 className="scroll__title">{title}</h2>
        {offeredBy && <p className="scroll__by">offered by {offeredBy}</p>}
      </header>

      {preamble && <p className="scroll__preamble">{preamble}</p>}

      <ol className="scroll__terms">
        {terms.map((term) => (
          <li key={term.id} className="term">
            <span className="term__pick">
              <span className="term__tag">{term.tag}</span>
              <span className="term__text">{term.text}</span>
              {term.cost && <span className="term__cost">{term.cost}</span>}
            </span>
          </li>
        ))}
      </ol>

      <p className="scroll__seal-note">
        Sealed with <b>{seal}</b>. A thread holds until it is discharged, broken at cost, or turned into
        something else.
      </p>

      <ul className="scroll__actions" aria-label="What can be done with this bargain">
        {moves.map((move) => (
          <Move key={move.key} move={move} onPress={onPress} />
        ))}
      </ul>
    </section>
  );
}
