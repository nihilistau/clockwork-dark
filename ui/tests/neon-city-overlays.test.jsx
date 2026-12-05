// @vitest-environment jsdom
/**
 * NEON CITY's paper and kit overlays press intents (v0.28.0 spec section 7, rule 1): each button is an
 * {action, target, label} the server lists (GET /api/intents/overlay); a pair not listed is drawn and not
 * pressable, with its reason; no typed sentence remains. While a card or an encounter owns the turn every
 * button but the reading is held, with the server's refusal sentence.
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { button, click, mount } from "./helpers/dom.js";
import PaperOverlay from "../src/stories/neon-city/parts/PaperOverlay.jsx";
import KitOverlay from "../src/stories/neon-city/parts/KitOverlay.jsx";
import plugin from "../src/stories/neon-city/index.jsx";

const THREADS = [
  {
    id: "collections_marker_1", source: "collections", tags: ["Debt"], terms: "What you owe, plus the cost of the visit.",
    due_day: 4, can_cut_with: ["forged_id"], sealed_by: "a handshake",
  },
  {
    id: "grid_marker_2", source: "the_grid", tags: ["Debt"], terms: "One favour back, named later.",
    due_day: 7, can_cut_with: ["forged_id"], sealed_by: "the shard",
  },
  {
    id: "commission_omnicorp", source: "omnicorp", tags: ["Patron"], terms: "A commission, held.",
    due_day: null, can_cut_with: [], sealed_by: "a card",
  },
];

const HELD = "That will have to wait: what is in front of you comes first.";

const OFFER = {
  scene_owns_turn: false,
  actions: {
    discharge: [{ target: "collections_marker_1", label: "What you owe, plus the cost of the visit." }],
    renegotiate: [{ target: "collections_marker_1/pay_half_now", label: "Pay half now" }],
    cut: [{ target: "collections_marker_1/forged_id", label: "a forged id: What you owe" }],
    bargain: [{ target: "twenty_for_silence", label: "Twenty for silence" }],
    use: [{ target: "medkit", label: "Medkit" }, { target: "cooldown_spoof", label: "Cooldown spoof" }],
    eat: [{ target: "noodles", label: "Noodle cup" }],
    buy: [{ target: "v0/cooldown_spoof", label: "Cooldown spoof" }],
    sell: [{ target: "v0/salvage_tech", label: "Salvage tech" }],
  },
};

const TRADE = {
  location: "the_grid", gold: 800,
  vendors: [{
    npc_id: "v0", name: "the vendor", known: false, role: "vendor",
    sells: [{ id: "cooldown_spoof", name: "Cooldown spoof", price: 232, image: "", markup: { factor: 1.16, label: "WANTED +16%" } },
            { id: "synth_beer", name: "Synth beer", price: 12, image: "" }],
    buys: [{ id: "salvage_tech", name: "Salvage tech", price: 40, qty: 2, image: "" }],
  }],
};

function serve({ offer = OFFER, trade = TRADE } = {}) {
  globalThis.fetch = vi.fn(async (url) => ({
    ok: true, status: 200,
    json: async () => (String(url).includes("/api/trade") ? trade : offer),
  }));
}

let view;
beforeEach(() => {
  view = mount();
});
afterEach(() => view.unmount());

const props = (onAct, world = {}, extra = {}) => ({
  sessionId: "s1", busy: false, onAct, onClose: () => {}, state: { world: { turn_number: 3, ...world }, inventory: [] }, ...extra,
});
const settle = async (node) => {
  await view.renderAsync(node);
  await view.renderAsync(node);
};
const live = (el) => Boolean(el) && !el.disabled && el.getAttribute("aria-disabled") !== "true";

describe("the paper", () => {
  it("presses Settle, Renegotiate and Cut as intent objects", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<PaperOverlay {...props(onAct, { threads: THREADS })} />);
    click(button(view.host, /Settle/));
    click(button(view.host, /Renegotiate/));
    click(button(view.host, /^Cut/));
    const acts = onAct.mock.calls.map((c) => c[0]);
    expect(acts.map((a) => [a.action, a.target])).toEqual([
      ["discharge", "collections_marker_1"],
      ["renegotiate", "collections_marker_1/pay_half_now"],
      ["cut", "collections_marker_1/forged_id"],
    ]);
    for (const a of acts) {
      expect(typeof a).toBe("object");
      expect(a.label.length).toBeGreaterThan(0);
    }
  });

  it("says a cut with the paper is spent, and that the shard goes with the Grid's marker", async () => {
    serve();
    await settle(<PaperOverlay {...props(vi.fn(), { threads: THREADS })} />);
    const text = view.host.textContent;
    expect(text).toMatch(/with the paper/i);
    expect(text).toMatch(/spent/i);
    expect(text).toMatch(/shard goes with it/i);
    const records = [...view.host.querySelectorAll(".nc-paper")];
    expect(records[0].textContent).not.toMatch(/shard goes with it/i);
    expect(records[1].textContent).toMatch(/shard goes with it/i);
  });

  it("lists On the table and presses a bargain", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<PaperOverlay {...props(onAct, { threads: THREADS })} />);
    expect(view.host.textContent).toContain("On the table");
    click(button(view.host, /Strike/));
    expect(onAct.mock.calls[0][0]).toMatchObject({ action: "bargain", target: "twenty_for_silence" });
  });

  it("draws a pair the server does not list disabled, with the engine's reason", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<PaperOverlay {...props(onAct, { threads: THREADS })} />);
    const record = [...view.host.querySelectorAll(".nc-paper")][1];
    const settleBtn = button(record, /Settle/);
    expect(live(settleBtn)).toBe(false);
    expect(record.textContent).toContain("The terms of that bargain cannot be met yet.");
    click(settleBtn);
    expect(onAct).not.toHaveBeenCalled();
  });

  it("holds every button while a card owns the turn, and says why", async () => {
    serve({ offer: { ...OFFER, scene_owns_turn: true } });
    const onAct = vi.fn();
    await settle(<PaperOverlay {...props(onAct, { threads: THREADS })} />);
    expect(view.host.textContent).toContain(HELD);
    const presses = [...view.host.querySelectorAll(".nc-paper__moves button, .nc-paper__table button")];
    expect(presses.length).toBeGreaterThan(0);
    for (const b of presses) {
      expect(live(b)).toBe(false);
      click(b);
    }
    expect(onAct).not.toHaveBeenCalled();
  });

  it("draws a Patron thread as an instrument with no buttons", async () => {
    serve();
    await settle(<PaperOverlay {...props(vi.fn(), { threads: THREADS })} />);
    const patron = [...view.host.querySelectorAll(".nc-paper")][2];
    expect(patron.textContent).toContain("A commission, held.");
    expect(patron.querySelectorAll("button").length).toBe(0);
  });

  it("sends no typed text and has no hand-written moves", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<PaperOverlay {...props(onAct, { threads: THREADS })} />);
    expect(button(view.host, /LET IT STAND|REOPEN|BREAK IT/)).toBeNull();
    for (const b of view.host.querySelectorAll("button")) click(b);
    for (const [act] of onAct.mock.calls) expect(typeof act).not.toBe("string");
    expect(view.host.textContent).not.toMatch(/Mira's word|paid in full/i);
  });

  it("holds the buttons while a turn runs", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<PaperOverlay {...props(onAct, { threads: THREADS }, { busy: true })} />);
    click(button(view.host, /Settle/));
    expect(onAct).not.toHaveBeenCalled();
  });
});

describe("the kit", () => {
  it("is registered as an overlay on the k key, gated on the pack", () => {
    const kit = plugin.overlays.find((o) => o.id === "kit");
    expect(kit).toMatchObject({ key: "k", label: "The kit", Component: KitOverlay });
    expect(kit.when({ world: { inventory: [] } })).toBe(true);
    expect(kit.when({})).toBe(false);
  });

  it("presses Use and Eat rows from the overlay route as intent objects", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<KitOverlay {...props(onAct)} />);
    click(button(view.host, /Medkit/));
    click(button(view.host, /Noodle cup/));
    const acts = onAct.mock.calls.map((c) => c[0]);
    expect(acts.map((a) => [a.action, a.target])).toEqual([["use", "medkit"], ["eat", "noodles"]]);
    for (const a of acts) expect(typeof a.label).toBe("string");
  });

  it("prices Buy rows in gold mono with the markup label, and presses Buy and Sell", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<KitOverlay {...props(onAct)} />);
    const price = view.host.querySelector(".nc-kit__price");
    expect(price.textContent).toContain("₵232");
    expect(view.host.textContent).toContain("WANTED +16%");
    click(button(view.host, /Buy.*Cooldown spoof/));
    click(button(view.host, /Sell.*Salvage tech/));
    const acts = onAct.mock.calls.map((c) => c[0]);
    expect(acts.map((a) => [a.action, a.target])).toEqual([["buy", "v0/cooldown_spoof"], ["sell", "v0/salvage_tech"]]);
    // a row with no markup shows none
    expect(view.host.textContent.match(/\+\d+%/g)).toEqual(["+16%"]);
  });

  it("draws an unlisted Buy not pressable", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<KitOverlay {...props(onAct)} />);
    const beer = button(view.host, /Buy.*Synth beer/);
    expect(live(beer)).toBe(false);
    click(beer);
    expect(onAct).not.toHaveBeenCalled();
  });

  it("shows no counter section with no vendor present", async () => {
    serve({ trade: { location: "the_grid", gold: 5, vendors: [] } });
    await settle(<KitOverlay {...props(vi.fn())} />);
    expect(view.host.textContent).not.toMatch(/Counter/i);
    expect(button(view.host, /Buy/)).toBeNull();
    expect(button(view.host, /Medkit/)).not.toBeNull();
  });

  it("holds every press while a card owns the turn", async () => {
    serve({ offer: { ...OFFER, scene_owns_turn: true } });
    const onAct = vi.fn();
    await settle(<KitOverlay {...props(onAct)} />);
    expect(view.host.textContent).toContain(HELD);
    for (const b of view.host.querySelectorAll(".nc-kit button")) {
      expect(live(b)).toBe(false);
      click(b);
    }
    expect(onAct).not.toHaveBeenCalled();
  });
});

describe("the kit's counter tabs", () => {
  it("clamps the chosen vendor when the list shrinks", async () => {
    const two = { ...TRADE, vendors: [TRADE.vendors[0], { ...TRADE.vendors[0], npc_id: "v1", name: "the broker", sells: [], buys: [] }] };
    serve({ trade: two });
    await settle(<KitOverlay {...props(vi.fn())} />);
    click(button(view.host, /the broker/));
    expect(view.host.textContent).toContain("the broker · vendor");
    serve({ trade: TRADE });
    const next = props(vi.fn());
    next.state = { ...next.state, world: { turn_number: 4 } };
    await settle(<KitOverlay {...next} />);
    expect(view.host.textContent).toContain("the vendor · vendor");
    expect(button(view.host, /Buy.*Cooldown spoof/)).not.toBeNull();
  });
});
