/**
 * THE KIT — what the runner can use, eat, buy and sell, every press an intent.
 *
 * WHAT FEEDS THIS
 * ---------------
 * `GET /api/intents/overlay` through core's `useOverlayIntents` lists the `use`, `eat`, `buy` and `sell`
 * pairs the engine would take now; `GET /api/trade` names the counter (a vendor's stock and what it will
 * buy), and a `sells` row carries `markup: {factor, label}` only when the heat tier marked its price up
 * (`WANTED +16%`). A row the server does not list is drawn and not pressable.
 *
 * EVERY PRESS IS AN INTENT (v0.28.0 spec section 7, rule 1): `{action, target, label}` handed to `onAct`;
 * the engine re-checks it under the turn lock and runs its skill before the narrator speaks. While a card,
 * an encounter or a set-piece owns the turn nothing here is pressable and the engine's own refusal
 * sentence says so.
 *
 * Money is `₵`, gold, mono, always. A vendor the runner has not met is named by role and an opaque token
 * (`/api/trade`), which is also the token the overlay route's `buy` and `sell` rows carry.
 */
import React, { useEffect, useState } from "react";

import Modal from "@core/parts/Modal.jsx";
import { fetchTrade } from "@core/api.js";
import { offerRow, overlayTurnKey, useOverlayIntents } from "@core/hooks/useOverlayIntents.js";

/** The engine's refusal while a card, an encounter, a set-piece or a job owns the turn (`OVERLAY_SCENE_REFUSAL`). */
export const HELD = "That will have to wait: what is in front of you comes first.";
const WAITING = "Waiting for the turn to finish.";

/** One pressable row: `verb` is the button's own word, `children` what sits beside it. */
function Press({ offer, busy, action, target, verb, name, why, onAct, onClose, children }) {
  const row = offerRow(offer, action, target);
  const live = Boolean(row) && !offer?.scene_owns_turn && !busy;
  return (
    <li className="nc-kit__row" data-live={live ? "true" : "false"}>
      <button
        type="button"
        className="btn btn--sm nc-kit__press"
        aria-disabled={live ? undefined : "true"}
        title={!live && why ? why : undefined}
        onClick={() => {
          if (!live) return;
          onAct?.({ action, target, label: `${verb}: ${row.label}` });
          onClose?.();
        }}
      >
        <span className="nc-kit__verb">{verb}</span> <span className="nc-kit__name">{name}</span>
      </button>
      {children}
    </li>
  );
}

const Credits = ({ amount }) => (
  <span className="nc-kit__price nc-credits__amount">
    <span className="nc-credits__sign" aria-hidden="true">₵</span>
    {Math.round(Number(amount) || 0).toLocaleString("en-US")}
  </span>
);

function Section({ title, children }) {
  return (
    <section className="nc-kit__section" aria-label={title}>
      <h3 className="nc-kit__title">{title}</h3>
      <ul className="nc-kit__list">{children}</ul>
    </section>
  );
}

function Counter({ vendor, offer, busy, onAct, onClose, why }) {
  return (
    <>
      <p className="nc-kit__vendor">
        {vendor.name}
        {vendor.role ? ` · ${vendor.role}` : ""}
      </p>
      <Section title="Buy">
        {vendor.sells.length === 0 && <li className="nc-kit__empty">Their stock is bare.</li>}
        {vendor.sells.map((item) => (
          <Press key={item.id} offer={offer} busy={busy} action="buy" target={`${vendor.npc_id}/${item.id}`}
            verb="Buy" name={item.name} why={why || "Not affordable, or not on offer."} onAct={onAct} onClose={onClose}>
            <Credits amount={item.price} />
            {item.markup?.label && <span className="nc-kit__markup">{item.markup.label}</span>}
          </Press>
        ))}
      </Section>
      <Section title="Sell">
        {vendor.buys.length === 0 && <li className="nc-kit__empty">Nothing you carry interests them.</li>}
        {vendor.buys.map((item) => (
          <Press key={item.id} offer={offer} busy={busy} action="sell" target={`${vendor.npc_id}/${item.id}`}
            verb="Sell" name={item.qty > 1 ? `${item.name} ×${item.qty}` : item.name}
            why={why || "They will not take it."} onAct={onAct} onClose={onClose}>
            <Credits amount={item.price} />
          </Press>
        ))}
      </Section>
    </>
  );
}

export default function KitOverlay({ state, sessionId, busy, onAct, onClose }) {
  const { offer } = useOverlayIntents(sessionId, overlayTurnKey(state));
  const [trade, setTrade] = useState(null);
  const [vendorIndex, setVendorIndex] = useState(0);
  const turn = state?.world?.turn_number;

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
  const why = offer?.scene_owns_turn ? HELD : busy || !loaded ? WAITING : "";
  const uses = offer?.actions?.use || [];
  const eats = offer?.actions?.eat || [];
  const vendors = trade?.vendors || [];
  // A vendor who leaves on schedule shrinks the list under a chosen tab: clamp rather than show none.
  const vendor = vendors[Math.min(vendorIndex, vendors.length - 1)] || null;
  const row = (action, verb) => (r) => (
    <Press key={r.target} offer={offer} busy={busy} action={action} target={r.target} verb={verb} name={r.label}
      why={why || "Not now."} onAct={onAct} onClose={onClose} />
  );

  return (
    <Modal title="The kit" onClose={onClose} wide>
      <div className="nc-kit">
        {offer?.scene_owns_turn && <p className="overlay__hold">{HELD}</p>}
        <Section title="Use">
          {uses.length === 0 && <li className="nc-kit__empty">Nothing in the kit can be used now.</li>}
          {uses.map(row("use", "Use"))}
        </Section>
        <Section title="Eat">
          {eats.length === 0 && <li className="nc-kit__empty">Nothing to eat.</li>}
          {eats.map(row("eat", "Eat"))}
        </Section>
        {vendor && (
          <section className="nc-kit__counter" aria-label="Counter">
            <h3 className="nc-kit__title">Counter</h3>
            {vendors.length > 1 && (
              <div className="nc-kit__tabs" role="group" aria-label="Traders">
                {vendors.map((v, index) => (
                  <button key={v.npc_id} type="button" aria-pressed={v === vendor}
                    className="btn btn--sm" onClick={() => setVendorIndex(index)}>
                    {v.name}
                  </button>
                ))}
              </div>
            )}
            <Counter vendor={vendor} offer={offer} busy={busy} onAct={onAct} onClose={onClose} why={why} />
          </section>
        )}
      </div>
    </Modal>
  );
}
