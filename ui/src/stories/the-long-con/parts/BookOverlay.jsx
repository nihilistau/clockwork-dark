/**
 * THE BOOK — what the detective carries, what the counter will take, and who is owed. Every press is an intent.
 *
 * WHAT FEEDS THIS (payload paths read from the code, v0.29.0 T11 step 1): `state.world.threads`
 * (`GameState._structural_block`, present only for a story that declares `paths.threads`),
 * `GET /api/intents/overlay` through core's `useOverlayIntents` (the `use`, `buy`, `sell` and `discharge`
 * pairs the engine would take now) and `GET /api/trade` (a vendor's stock; this story schedules its own
 * vendors, `trade.scheduled_vendors`).
 *
 * EVERY PRESS IS AN INTENT (rule 1): `{action, target, label}` handed to `onAct`; the engine re-checks it
 * under the turn lock and runs its skill before the narrator speaks. A pair the server does not list is drawn
 * and not pressable, with its reason. While a card, an encounter or a set-piece owns the turn nothing is
 * pressable and the engine's own refusal sentence says so. No Strike, Renegotiate or Cut: nothing in this
 * city can be struck, reopened or cut from a book.
 *
 * Money is `$`, always.
 */
import React, { useEffect, useState } from "react";

import Modal from "@core/parts/Modal.jsx";
import { fetchTrade } from "@core/api.js";
import { offerRow, overlayTurnKey, useOverlayIntents } from "@core/hooks/useOverlayIntents.js";

/** The engine's refusal while a card, an encounter, a set-piece or a job owns the turn (`OVERLAY_SCENE_REFUSAL`). */
export const HELD = "That will have to wait: what is in front of you comes first.";
const WAITING = "Waiting for the turn to finish.";
/** `threads.discharge`'s own words when `discharge_requires` does not hold. */
const UNMET = "The terms of that bargain cannot be met yet.";

/**
 * Debts that are paid at somebody's door, never from the book: drawn as instruments with no button. Read by the
 * thread's holder (`source`, which `threads.summary` ships), never by its id: an id is not a contract, and the
 * payload carries no template (v0.29.0 T14 review M9). Farrow's folder and Sarn's marker are the only threads
 * those two hold (`data/rules/threads.yaml`).
 */
const AT_THE_DOOR = ["npc_farrow", "npc_sarn"];
/** The four holders, by the names the cast is given (`data/world/npc_schedules.yaml`); the payload carries only the id. */
const HOLDERS = {
  npc_delphine: "Delphine Ruse-Bellamy",
  npc_farrow: "Bette Farrow",
  npc_sarn: "Vittorio Sarn",
  npc_sonia: "Sonia Kell",
};
const holderName = (source) => HOLDERS[source] || "";
const paidAtTheDoor = (thread) => AT_THE_DOOR.includes(String(thread.source || ""));

function Press({ offer, busy, action, target, verb, name, why, onAct, onClose, children }) {
  const row = offerRow(offer, action, target);
  const live = Boolean(row) && !offer?.scene_owns_turn && !busy;
  return (
    <li className="lc-book__row" data-live={live ? "true" : "false"}>
      <button
        type="button"
        className="btn btn--sm lc-book__press"
        aria-disabled={live ? undefined : "true"}
        title={!live && why ? why : undefined}
        onClick={() => {
          if (!live) return;
          onAct?.({ action, target, label: `${verb}: ${row.label}` });
          onClose?.();
        }}
      >
        <span className="lc-book__verb">{verb}</span> <span className="lc-book__name">{name}</span>
      </button>
      {children}
      {!live && why && <span className="lc-book__why">{why}</span>}
    </li>
  );
}

const Dollars = ({ amount }) => (
  <span className="lc-book__price">
    <span aria-hidden="true">$</span>
    {Math.round(Number(amount) || 0).toLocaleString("en-US")}
  </span>
);

function Section({ title, children }) {
  return (
    <section className="lc-book__section" aria-label={title}>
      <h3 className="lc-book__title">{title}</h3>
      <ul className="lc-book__list">{children}</ul>
    </section>
  );
}

function Counter({ vendor, offer, busy, onAct, onClose, why }) {
  return (
    <>
      <p className="lc-book__vendor">
        {vendor.name}
        {vendor.role ? ` · ${vendor.role}` : ""}
      </p>
      <Section title="Buy">
        {vendor.sells.length === 0 && <li className="lc-book__empty">Their shelves are bare.</li>}
        {vendor.sells.map((item) => (
          <Press key={item.id} offer={offer} busy={busy} action="buy" target={`${vendor.npc_id}/${item.id}`}
            verb="Buy" name={item.name} why={why} onAct={onAct} onClose={onClose}>
            <Dollars amount={item.price} />
            {item.markup?.label && <span className="lc-book__markup">{item.markup.label}</span>}
          </Press>
        ))}
      </Section>
      <Section title="Sell">
        {vendor.buys.length === 0 && <li className="lc-book__empty">Nothing you carry interests them.</li>}
        {vendor.buys.map((item) => (
          <Press key={item.id} offer={offer} busy={busy} action="sell" target={`${vendor.npc_id}/${item.id}`}
            verb="Sell" name={item.qty > 1 ? `${item.name} ×${item.qty}` : item.name} why={why} onAct={onAct} onClose={onClose}>
            <Dollars amount={item.price} />
          </Press>
        ))}
      </Section>
    </>
  );
}

function Debt({ thread, offer, busy, onAct, onClose, why }) {
  const door = paidAtTheDoor(thread);
  const row = offerRow(offer, "discharge", thread.id);
  const live = Boolean(row) && !offer?.scene_owns_turn && !busy;
  const reason = why || UNMET;
  return (
    <li className="lc-book__debt" data-kind={door ? "door" : "settle"} data-live={live ? "true" : "false"}>
      <header className="lc-book__debt-head">
        <span className="lc-book__tags">{(thread.tags || []).join(" · ") || "Owed"}</span>
        <span className="lc-book__holder">{holderName(thread.source) || "unsigned"}</span>
      </header>
      {thread.terms && <p className="lc-book__terms">{thread.terms}</p>}
      <p className="lc-book__due">{thread.due_day ? `Due day ${thread.due_day}` : "No day named"}</p>
      {door ? (
        <p className="lc-book__instrument">Paid at their door, not from the book.</p>
      ) : (
        <div className="lc-book__settle">
          <button
            type="button"
            className="btn btn--sm lc-book__press"
            aria-disabled={live ? undefined : "true"}
            title={!live ? reason : undefined}
            onClick={() => {
              if (!live) return;
              onAct?.({ action: "discharge", target: thread.id, label: `Settle: ${row.label || thread.terms || thread.id}` });
              onClose?.();
            }}
          >
            Settle
          </button>
          {!live && <span className="lc-book__why">{reason}</span>}
        </div>
      )}
    </li>
  );
}

export default function BookOverlay({ state, sessionId, busy, onAct, onClose }) {
  const { offer } = useOverlayIntents(sessionId, overlayTurnKey(state));
  const [trade, setTrade] = useState(null);
  const [vendorIndex, setVendorIndex] = useState(0);
  const turn = state?.world?.turn_number;
  const threads = state?.world?.threads || [];

  useEffect(() => {
    let live = true;
    fetchTrade(sessionId)
      .then((next) => live && setTrade(next))
      .catch(() => live && setTrade(null));
    return () => {
      live = false;
    };
  }, [sessionId, turn]);

  const loaded = Object.keys(offer?.actions || {}).length > 0;
  const held = offer?.scene_owns_turn ? HELD : busy || !loaded ? WAITING : "";
  const uses = offer?.actions?.use || [];
  const vendors = trade?.vendors || [];
  const vendor = vendors[Math.min(vendorIndex, vendors.length - 1)] || null;

  return (
    <Modal title="The book" onClose={onClose} wide>
      <div className="lc-book">
        {offer?.scene_owns_turn && <p className="overlay__hold">{HELD}</p>}
        <Section title="Pockets">
          {uses.length === 0 && (
            <li className="lc-book__empty">{loaded ? "Nothing in your pockets can be used now." : WAITING}</li>
          )}
          {uses.map((r) => (
            <Press key={r.target} offer={offer} busy={busy} action="use" target={r.target} verb="Use" name={r.label}
              why={held || "Not now."} onAct={onAct} onClose={onClose} />
          ))}
        </Section>
        {vendor && (
          <section className="lc-book__counter" aria-label="The counter">
            <h3 className="lc-book__title">The counter</h3>
            {vendors.length > 1 && (
              <div className="lc-book__tabs" role="group" aria-label="Traders">
                {vendors.map((v, index) => (
                  <button key={v.npc_id} type="button" aria-pressed={v === vendor} className="btn btn--sm"
                    onClick={() => setVendorIndex(index)}>
                    {v.name}
                  </button>
                ))}
              </div>
            )}
            <Counter vendor={vendor} offer={offer} busy={busy} onAct={onAct} onClose={onClose}
              why={held || "Not on offer, or not affordable."} />
          </section>
        )}
        <Section title="Owed">
          {threads.length === 0 && <li className="lc-book__empty">Nobody is owed anything, which is a thing worth checking.</li>}
          {threads.map((thread) => (
            <Debt key={thread.id} thread={thread} offer={offer} busy={busy} onAct={onAct} onClose={onClose} why={held} />
          ))}
        </Section>
      </div>
    </Modal>
  );
}
