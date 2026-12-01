// @vitest-environment jsdom
/**
 * The Garden's contracts and mirror overlays press intents (v0.27.0 section 7, rule 1): each button is an
 * {action, target, label} the server lists (GET /api/intents/overlay, T4's five verbs); a pair not listed
 * is drawn and not pressable, with its reason; no typed sentence remains and "Accept" is gone. While a
 * dealt card owns the turn every contract button is held, but the mirror's Swear stays pressable (the
 * engine lets swear through a card). Looking at an ending stays local.
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { button, click, mount } from "./helpers/dom.js";
import ContractsOverlay from "../src/stories/wicked-garden/parts/ContractsOverlay.jsx";
import GalleryOverlay from "../src/stories/wicked-garden/parts/GalleryOverlay.jsx";

const THREADS = [
  {
    id: "t_1", source: "Sophia", tags: ["Protection"], terms: "No lesser thing may touch you.",
    due_day: 4, can_cut_with: ["mirror_glass_knife", "law"], sealed_by: "a word", status: "active",
  },
];

const OFFER = {
  scene_owns_turn: false,
  actions: {
    discharge: [{ target: "t_1", label: "No lesser thing may touch you." }],
    renegotiate: [{ target: "t_1/costly_gift", label: "Pay in kind" }],
    cut: [{ target: "t_1/mirror_glass_knife", label: "the mirror glass knife: No lesser thing may touch you." }],
    bargain: [{ target: "guest_right", label: "Guest-right" }],
    swear: [{ target: "E3a", label: "The Kept Heart" }],
  },
};

const ENDINGS = {
  fail_forward: "E4e", forced: false, intent: "none", locked: "none", settled: false,
  gallery: [
    { id: "E3a", title: "The Kept Heart", tier: "locked", closeness: "some", tease: "", lock_reason: "", gate: "" },
    { id: "E1a", title: "The Door Home", tier: "locked", closeness: "faint", tease: "", lock_reason: "Not yet taught.", gate: "" },
    { id: "E4e", title: "The Keeping", tier: "unlocked", closeness: "none", tease: "", lock_reason: "", gate: "" },
  ],
};

function serve(offer = OFFER) {
  globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => offer }));
}

let view;
beforeEach(() => {
  view = mount();
});
afterEach(() => view.unmount());

const props = (onAct, world = {}, extra = {}) => ({
  sessionId: "s1", busy: false, onAct, onClose: () => {}, state: { world: { turn_number: 3, ...world } }, ...extra,
});

const settle = async (node) => {
  await view.renderAsync(node);
  await view.renderAsync(node);
};

const live = (el) => Boolean(el) && !el.disabled && el.getAttribute("aria-disabled") !== "true";

describe("the contracts overlay", () => {
  it("presses Settle, Renegotiate and Cut as intent objects", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<ContractsOverlay {...props(onAct, { threads: THREADS })} />);

    click(button(view.host, /Settle/));
    click(button(view.host, /Renegotiate/));
    click(button(view.host, /^Cut/));
    const acts = onAct.mock.calls.map((c) => c[0]);
    expect(acts.map((a) => [a.action, a.target])).toEqual([
      ["discharge", "t_1"],
      ["renegotiate", "t_1/costly_gift"],
      ["cut", "t_1/mirror_glass_knife"],
    ]);
    for (const a of acts) {
      expect(typeof a).toBe("object");
      expect(typeof a.label).toBe("string");
      expect(a.label.length).toBeGreaterThan(0);
    }
  });

  it("lists the offered bargains under On offer and presses a bargain", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<ContractsOverlay {...props(onAct, { threads: THREADS })} />);
    expect(view.host.textContent).toContain("On offer");
    click(button(view.host, /Strike/));
    expect(onAct).toHaveBeenCalledTimes(1);
    expect(onAct.mock.calls[0][0]).toMatchObject({ action: "bargain", target: "guest_right" });
  });

  it("draws a pair the server does not list disabled, with its reason, and presses nothing", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<ContractsOverlay {...props(onAct, { threads: THREADS })} />);
    // the law is a severance the thread admits and the server did not list
    const row = [...view.host.querySelectorAll(".scroll__move")].find((li) => /law/i.test(li.textContent));
    expect(row).toBeTruthy();
    const cut = row.querySelector("button");
    expect(live(cut)).toBe(false);
    expect(row.querySelector(".scroll__why").textContent.length).toBeGreaterThan(5);
    click(cut);
    expect(onAct).not.toHaveBeenCalled();
  });

  it("says the knife is spent in the cutting", async () => {
    serve();
    await settle(<ContractsOverlay {...props(vi.fn(), { threads: THREADS })} />);
    expect(view.host.textContent).toMatch(/spent in the cutting/);
  });

  it("has no Accept and sends no typed sentence", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<ContractsOverlay {...props(onAct, { threads: THREADS })} />);
    expect(button(view.host, /Accept/)).toBeNull();
    for (const b of view.host.querySelectorAll("button")) click(b);
    for (const [act] of onAct.mock.calls) expect(typeof act).not.toBe("string");
  });

  it("holds every button while a card owns the turn, and says why", async () => {
    serve({ ...OFFER, scene_owns_turn: true });
    const onAct = vi.fn();
    await settle(<ContractsOverlay {...props(onAct, { threads: THREADS })} />);
    expect(view.host.textContent).toContain("That will have to wait: what is in front of you comes first.");
    const seals = [...view.host.querySelectorAll(".scroll__move button, .scroll__offers button")];
    expect(seals.length).toBeGreaterThan(0);
    for (const b of seals) {
      expect(live(b)).toBe(false);
      click(b);
    }
    expect(onAct).not.toHaveBeenCalled();
  });

  it("holds the buttons while a turn runs", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<ContractsOverlay {...props(onAct, { threads: THREADS }, { busy: true })} />);
    click(button(view.host, /Settle/));
    expect(onAct).not.toHaveBeenCalled();
  });
});

describe("the mirror pool", () => {
  it("presses Swear as {action: swear, target} for a listed ending", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<GalleryOverlay {...props(onAct, { endings: ENDINGS })} />);
    click(button(view.host, /E3a/));
    click(button(view.host, /Swear toward this/));
    expect(onAct).toHaveBeenCalledTimes(1);
    expect(onAct.mock.calls[0][0]).toMatchObject({ action: "swear", target: "E3a" });
    expect(typeof onAct.mock.calls[0][0].label).toBe("string");
  });

  it("keeps Swear pressable while a card owns the turn", async () => {
    serve({ ...OFFER, scene_owns_turn: true });
    const onAct = vi.fn();
    await settle(<GalleryOverlay {...props(onAct, { endings: ENDINGS })} />);
    click(button(view.host, /E3a/));
    click(button(view.host, /Swear toward this/));
    expect(onAct.mock.calls[0][0]).toMatchObject({ action: "swear", target: "E3a" });
  });

  it("draws an unlisted ending's Swear disabled and gives its lock reason", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<GalleryOverlay {...props(onAct, { endings: ENDINGS })} />);
    click(button(view.host, /E1a/));
    const swear = button(view.host, /Swear toward this/);
    expect(live(swear)).toBe(false);
    click(swear);
    expect(onAct).not.toHaveBeenCalled();
    expect(view.host.textContent).toContain("Not yet taught.");
  });

  it("says the water will not take an oath yet when nothing is listed", async () => {
    serve({ scene_owns_turn: false, actions: { swear: [] } });
    await settle(<GalleryOverlay {...props(vi.fn(), { endings: ENDINGS })} />);
    expect(view.host.textContent).toContain("the water will not take an oath yet");
    click(button(view.host, /E3a/));
    expect(live(button(view.host, /Swear toward this/))).toBe(false);
  });

  it("says an ending is already sworn", async () => {
    serve({ scene_owns_turn: false, actions: { swear: [{ target: "E1a", label: "x" }] } });
    const world = { endings: { ...ENDINGS, intent: "E3a" } };
    await settle(<GalleryOverlay {...props(vi.fn(), world)} />);
    click(button(view.host, /E3a/));
    expect(view.host.textContent).toMatch(/already sworn/i);
    expect(live(button(view.host, /Swear toward this/))).toBe(false);
  });

  it("looking stays local: no intent, no text", async () => {
    serve();
    const onAct = vi.fn();
    await settle(<GalleryOverlay {...props(onAct, { endings: ENDINGS })} />);
    click(button(view.host, /E3a/));
    click(button(view.host, /Look only/));
    expect(onAct).not.toHaveBeenCalled();
  });
});

describe("no false reason while waiting", () => {
  it("gives a listed Settle a neutral reason, not a dead one, while a turn runs", async () => {
    serve();
    await settle(<ContractsOverlay {...props(vi.fn(), { threads: THREADS }, { busy: true })} />);
    const text = view.host.textContent;
    expect(text).toContain("Waiting for the turn to finish.");
    expect(text).not.toContain("falls due at its own moment");
    expect(text).not.toContain("you lack what cutting it would take");
  });

  it("gives no dead reason before the first answer", async () => {
    globalThis.fetch = vi.fn(() => new Promise(() => {}));
    await settle(<ContractsOverlay {...props(vi.fn(), { threads: THREADS })} />);
    expect(view.host.textContent).not.toContain("falls due at its own moment");
    expect(view.host.textContent).toContain("Waiting for the turn to finish.");
  });

  it("the mirror says nothing false while a turn runs or before the answer", async () => {
    serve();
    await settle(<GalleryOverlay {...props(vi.fn(), { endings: ENDINGS }, { busy: true })} />);
    click(button(view.host, /E3a/));
    expect(view.host.textContent).not.toContain("will not take an oath yet");
    expect(view.host.textContent).toContain("Waiting for the turn to finish.");
  });

  it("when only the fail-forward is eligible the oath line is not the reason", async () => {
    serve({ scene_owns_turn: false, actions: { swear: [] } });
    const world = { endings: { ...ENDINGS, forced: true } };
    await settle(<GalleryOverlay {...props(vi.fn(), world)} />);
    click(button(view.host, /E3a/));
    expect(view.host.textContent).not.toContain("will not take an oath yet");
    expect(view.host.textContent).toContain("Nothing can be sworn toward now.");
  });
});
