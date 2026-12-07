// @vitest-environment jsdom
/**
 * THE LONG CON's book (v0.29.0 spec section 7, rule 1): pockets, the counter and what is owed, each button an
 * {action, target, label} the server lists (GET /api/intents/overlay); a pair not listed is drawn and not
 * pressable, with its reason; while a card or an encounter owns the turn every button is held with the
 * server's refusal sentence. App-mounted: `b` opens the book, and `k` and `m` stay core's.
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

let appSocket = null;
vi.mock("socket.io-client", () => ({ io: () => appSocket }));
vi.mock("../src/core/parts/MicButton.jsx", () => ({ default: () => null }));

import App from "../src/core/App.jsx";
import { button, click, mount } from "./helpers/dom.js";
import BookOverlay from "../src/stories/the-long-con/parts/BookOverlay.jsx";
import plugin from "../src/stories/the-long-con/index.jsx";

const THREADS = [
  { id: "the_retainer_1", source: "npc_delphine", tags: ["Debt"], terms: "Fifty dollars, and a name for her husband.", due_day: 7, can_cut_with: [], sealed_by: "a card" },
  { id: "farrows_folder_2", source: "npc_farrow", tags: ["Favour"], terms: "A folder, traded for a favour.", due_day: null, can_cut_with: [], sealed_by: "a card" },
  { id: "sarns_marker_3", source: "npc_sarn", tags: ["Debt"], terms: "Forty dollars, paid at his table.", due_day: 12, can_cut_with: [], sealed_by: "a card" },
  { id: "sonias_tab_4", source: "npc_sonia", tags: ["Favour"], terms: "A tab at the Cadenza.", due_day: null, can_cut_with: [], sealed_by: "a card" },
];

const HELD = "That will have to wait: what is in front of you comes first.";

const OFFER = {
  scene_owns_turn: false,
  actions: {
    use: [
      { target: "cartons", label: "Cartons of cigarettes" },
      { target: "rye", label: "Rye" },
      { target: "the_pass", label: "The pass" },
    ],
    buy: [{ target: "v0/hand_lamp", label: "Hand lamp" }],
    sell: [{ target: "v0/rye", label: "Rye" }],
    discharge: [{ target: "the_retainer_1", label: "Fifty dollars, and a name for her husband." }],
  },
};

const TRADE = {
  location: "cadenza_bar", gold: 80,
  vendors: [{
    npc_id: "v0", name: "Georgie", known: true, role: "vendor",
    sells: [{ id: "hand_lamp", name: "Hand lamp", price: 6, image: "" }, { id: "the_dry_coat", name: "The dry coat", price: 20, image: "" }],
    buys: [{ id: "rye", name: "Rye", price: 3, qty: 2, image: "" }],
  }],
};

function serve({ offer = OFFER, trade = TRADE } = {}) {
  globalThis.fetch = vi.fn(async (url) => ({
    ok: true, status: 200, json: async () => (String(url).includes("/api/trade") ? trade : offer),
  }));
}

let view;
beforeEach(() => {
  view = mount();
});
afterEach(() => view.unmount());

const props = (onAct, extra = {}) => ({
  sessionId: "s1", busy: false, onClose: () => {}, onAct,
  state: { world: { turn_number: 3, threads: THREADS, inventory: [] } }, ...extra,
});
const settle = async (node) => {
  await view.renderAsync(node);
  await view.renderAsync(node);
};
const live = (el) => Boolean(el) && !el.disabled && el.getAttribute("aria-disabled") !== "true";

describe("the book", () => {
  it("draws Pockets with a Use per listed row, and the counter priced in dollars", async () => {
    serve();
    await settle(<BookOverlay {...props(vi.fn())} />);
    const text = view.host.textContent;
    expect(text).toContain("Pockets");
    for (const name of ["Cartons of cigarettes", "Rye", "The pass"]) expect(text).toContain(name);
    expect(text).toContain("The counter");
    expect(text).toContain("$6");
    expect(text).toContain("$3");
    expect(text).not.toContain("₵");
    expect(text).toContain("Owed");
  });

  it("presses Use, Buy, Sell and Settle as intent objects", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<BookOverlay {...props(onAct)} />);
    click(button(view.host, /Use.*The pass/));
    click(button(view.host, /Buy.*Hand lamp/));
    click(button(view.host, /Sell.*Rye/));
    click(button(view.host, /^Settle/));
    const acts = onAct.mock.calls.map((c) => c[0]);
    expect(acts.map((a) => [a.action, a.target])).toEqual([
      ["use", "the_pass"], ["buy", "v0/hand_lamp"], ["sell", "v0/rye"], ["discharge", "the_retainer_1"],
    ]);
    for (const a of acts) {
      expect(typeof a).toBe("object");
      expect(a.label.length).toBeGreaterThan(0);
    }
  });

  it("shows no counter without a vendor", async () => {
    serve({ trade: { location: "the_office", gold: 5, vendors: [] } });
    await settle(<BookOverlay {...props(vi.fn())} />);
    expect(view.host.textContent).not.toContain("The counter");
  });

  it("shows each owed thread's terms and due day, with Settle only where it can be paid from the book", async () => {
    serve();
    await settle(<BookOverlay {...props(vi.fn())} />);
    const debts = [...view.host.querySelectorAll(".lc-book__debt")];
    expect(debts).toHaveLength(4);
    expect(debts[0].textContent).toContain("Fifty dollars");
    expect(debts[0].textContent).toContain("Due day 7");
    // Settle is listed for the retainer; Sonia's tab is drawn disabled with the engine's reason.
    expect(live(button(debts[0], /Settle/))).toBe(true);
    expect(live(button(debts[3], /Settle/))).toBe(false);
    expect(debts[3].textContent).toContain("The terms of that bargain cannot be met yet.");
    // Farrow's folder and Sarn's marker are paid at their doors: no button at all.
    expect(button(debts[1], /Settle/)).toBeFalsy();
    expect(button(debts[2], /Settle/)).toBeFalsy();
    expect(debts[1].querySelector("button")).toBeNull();
    expect(debts[2].querySelector("button")).toBeNull();
  });

  it("draws a pair the server does not list disabled, with its reason, and does not press it", async () => {
    serve({ offer: { scene_owns_turn: false, actions: { use: [{ target: "rye", label: "Rye" }] } } });
    const onAct = vi.fn();
    await settle(<BookOverlay {...props(onAct)} />);
    const buy = button(view.host, /Buy.*Hand lamp/);
    expect(live(buy)).toBe(false);
    click(buy);
    expect(onAct).not.toHaveBeenCalled();
  });

  it("names each holder as the cast is named, never an id fragment", async () => {
    serve();
    await settle(<BookOverlay {...props(vi.fn())} />);
    const heads = [...view.host.querySelectorAll(".lc-book__debt-head")];
    expect(heads).toHaveLength(4);
    expect(view.host.textContent).toContain("Delphine Ruse-Bellamy");
    expect(view.host.textContent).toContain("Bette Farrow");
    expect(view.host.textContent).toContain("Vittorio Sarn");
    expect(view.host.textContent).toContain("Sonia Kell");
    // Every header, not the first alone (v0.29.0 T14: the parked T11 minor).
    for (const head of heads) expect(head.textContent).not.toMatch(/npc_|delphine$|farrow$|sarn$|sonia$/);
  });

  it("draws a debt paid at its holder's door as an instrument whatever its id (v0.29.0 T14, M9)", async () => {
    serve({ offer: { ...OFFER, actions: { ...OFFER.actions, discharge: [] } } });
    const threads = [
      { id: "marker_7", source: "npc_sarn", tags: ["Debt"], terms: "Forty dollars.", due_day: 9, can_cut_with: [], sealed_by: "a card" },
      { id: "sarns_marker_tab", source: "npc_sonia", tags: ["Favour"], terms: "A tab.", due_day: null, can_cut_with: [], sealed_by: "a card" },
    ];
    await settle(<BookOverlay {...props(vi.fn(), { state: { world: { turn_number: 3, threads, inventory: [] } } })} />);
    const [marker, tab] = view.host.querySelectorAll(".lc-book__debt");
    expect(marker.getAttribute("data-kind")).toBe("door");
    expect(marker.querySelector("button")).toBeNull();
    expect(tab.getAttribute("data-kind")).toBe("settle");
    expect(button(tab, /Settle/)).toBeTruthy();
  });

  it("says the turn is being waited on in Pockets when the overlay read has failed", async () => {
    globalThis.fetch = vi.fn(async () => { throw new Error("down"); });
    await settle(<BookOverlay {...props(vi.fn())} />);
    const pockets = view.host.querySelector("[aria-label='Pockets']");
    expect(pockets.textContent).toContain("Waiting for the turn to finish.");
    expect(pockets.textContent).not.toContain("Nothing in your pockets");
  });

  it("says nothing is usable once the read has loaded and lists no use row", async () => {
    serve({ offer: { scene_owns_turn: false, actions: { buy: OFFER.actions.buy } } });
    await settle(<BookOverlay {...props(vi.fn())} />);
    const pockets = view.host.querySelector("[aria-label='Pockets']");
    expect(pockets.textContent).toContain("Nothing in your pockets can be used now.");
  });

  it("holds every button while a card owns the turn, and says why", async () => {
    serve({ offer: { ...OFFER, scene_owns_turn: true } });
    const onAct = vi.fn();
    await settle(<BookOverlay {...props(onAct)} />);
    expect(view.host.textContent).toContain(HELD);
    const presses = [...view.host.querySelectorAll(".lc-book button.lc-book__press")];
    expect(presses.length).toBeGreaterThan(5);
    for (const b of presses) {
      expect(live(b)).toBe(false);
      click(b);
    }
    expect(onAct).not.toHaveBeenCalled();
  });
});

function fakeSocket() {
  const handlers = {};
  const socket = {
    connected: false, active: true, emitted: [],
    on(name, fn) { (handlers[name] ||= []).push(fn); return socket; },
    onAny() { return socket; },
    emit(name, payload) { socket.emitted.push([name, payload]); },
    connect() {}, disconnect() {},
    close() { socket.connected = false; },
    io: { _reconnecting: false, on() {}, off() {} },
    fire(name, ...args) { for (const fn of handlers[name] || []) fn(...args); },
  };
  return socket;
}

describe("the real App", () => {
  const fire = (name, ...args) => React.act(() => appSocket.fire(name, ...args));
  const keydown = (key) => React.act(() => {
    window.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, cancelable: true }));
  });
  const startRun = (state) => {
    appSocket.connected = true;
    fire("connect");
    fire("game_started", {
      session_id: "s1", save_id: "v1", state,
      opening: { narration: "Here.", choices: [{ id: "a", text: "Go on" }] },
    });
  };
  const STATE = { location_id: "the_office", threads: [], endings: {}, inventory: [] };

  beforeEach(() => {
    window.localStorage.clear();
    globalThis.fetch = vi.fn(() => Promise.reject(new Error("no server in this test")));
    appSocket = fakeSocket();
  });

  it("opens the book on b", () => {
    view.render(<App story={plugin} />);
    startRun(STATE);
    keydown("b");
    expect(document.body.textContent).toContain("The book");
  });

  it("keeps k for core's clue board", () => {
    view.render(<App story={plugin} />);
    startRun(STATE);
    keydown("k");
    expect(document.body.textContent).not.toContain("The book");
    expect(document.body.textContent).toContain("What you know");
  });

  it("keeps m for core's map", () => {
    view.render(<App story={plugin} />);
    startRun(STATE);
    keydown("m");
    expect(document.body.textContent).not.toContain("The book");
    expect(document.body.textContent).toContain("The map");
  });
});
