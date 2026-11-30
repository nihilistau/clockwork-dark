// @vitest-environment jsdom
/**
 * The Garden's last mile (v0.27.0 section 8.2-8.5, T12): the ending's plate above the two cards, drawn
 * from the `gallery` art kind with the frame's own fallback and never printing its key; the night line
 * on the turn whose card receipt carries a `night`; and the mirror's unlocked rows naming their ground.
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { button, click, mount } from "./helpers/dom.js";
import EpilogueCard from "../src/stories/wicked-garden/parts/EpilogueCard.jsx";
import GalleryOverlay from "../src/stories/wicked-garden/parts/GalleryOverlay.jsx";
import garden from "../src/stories/wicked-garden/index.jsx";
import { GROUNDS, groundWords } from "../src/stories/wicked-garden/grounds.js";

let view;
beforeEach(() => {
  view = mount();
});
afterEach(() => view.unmount());

const ENDING = {
  ending_id: "E1a", title: "The Door Home", card_m: "The waking world.", card_g: "The Garden.",
  echoes: [], time_line: "You spent 10 days.", gallery_key: "gate_tender_release",
};

const settle = async (node) => {
  await view.renderAsync(node);
  await view.renderAsync(node);
};

describe("the ending's plate", () => {
  it("draws the gallery plate above both cards and never prints the key", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ url: "/static/art/gallery/gate-tender-release.jpg" }) }));
    await settle(<EpilogueCard {...ENDING} />);
    const img = view.host.querySelector("img[src='/static/art/gallery/gate-tender-release.jpg']");
    expect(img).not.toBeNull();
    const plate = view.host.querySelector(".epilogue__plate");
    const firstCard = view.host.querySelector(".epilogue__card");
    expect(plate).not.toBeNull();
    // the plate comes before the first card in the document
    expect(plate.compareDocumentPosition(firstCard) & window.Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(view.host.textContent).not.toContain("gate_tender_release");
    expect(globalThis.fetch.mock.calls[0][0]).toContain("kind=gallery");
  });

  it("falls back to the frame's own plate when the pack has none, still printing no key", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({}) }));
    await settle(<EpilogueCard {...ENDING} />);
    expect(view.host.querySelector(".epilogue__plate")).not.toBeNull();
    expect(view.host.querySelector(".epilogue__plate img")).toBeNull();
    expect(view.host.textContent).not.toContain("gate_tender_release");
  });

  it("draws no plate for an ending that names no gallery key", async () => {
    globalThis.fetch = vi.fn();
    await settle(<EpilogueCard {...ENDING} gallery_key="" />);
    expect(view.host.querySelector(".epilogue__plate")).toBeNull();
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });
});

const NIGHT = { from_day: 3, to_day: 4, hours: 12 };
const turn = (receipts) => ({ type: "SOCKET", event: "turn_update", payload: { tool_receipts: receipts } });
const core = { meters: {} };

describe("the night line", () => {
  it("is set by a turn whose card receipt carries a night, and cleared by the next turn", () => {
    const seen = garden.reduce(garden.initialState, turn([]), core);
    const night = garden.reduce(seen, turn([{ skill: "resolve_scene_card", result: { ok: true, night: NIGHT } }]), core);
    expect(night.night).toEqual(NIGHT);
    expect(garden.reduce(night, turn([]), core).night).toBeNull();
  });

  it("reads a receipt whose result is still JSON text", () => {
    const night = garden.reduce(
      garden.initialState,
      turn([{ skill: "resolve_scene_card", result: JSON.stringify({ ok: true, night: NIGHT }) }]),
      core,
    );
    expect(night.night).toEqual(NIGHT);
  });

  it("is not set by another skill's night key, nor by a streamed delta", () => {
    const other = garden.reduce(garden.initialState, turn([{ skill: "strike_bargain", result: { night: NIGHT } }]), core);
    expect(other.night).toBeNull();
    const night = garden.reduce(garden.initialState, turn([{ skill: "resolve_scene_card", result: { night: NIGHT } }]), core);
    const delta = garden.reduce(night, { type: "SOCKET", event: "narration_delta", payload: { text: "x" } }, core);
    expect(delta.night).toEqual(NIGHT);
  });

  it("is drawn under the log (core's think area) in the plugin's own words, with no number", async () => {
    const Toast = garden.Toast;
    const area = document.createElement("div");
    area.className = "think-area";
    document.body.appendChild(area);
    try {
      const state = { world: {}, story: { ...garden.initialState, night: NIGHT } };
      await settle(<Toast state={state} />);
      const line = area.querySelector(".night-line");
      expect(line).not.toBeNull();
      expect(line.textContent).toBe("The Garden goes dark; ten days pass at home.");
      expect(line.textContent).not.toMatch(/\d/);
      // never on the stage plate, which core hides on a short screen
      const Stage = garden.Stage;
      await settle(<Stage state={state} />);
      expect(view.host.querySelector(".night-line")).toBeNull();
      const quiet = { ...state, story: { ...garden.initialState, night: null } };
      await settle(<Toast state={quiet} />);
      expect(area.querySelector(".night-line")).toBeNull();
    } finally {
      area.remove();
    }
  });
});

describe("the ground labels", () => {
  const ENDINGS = {
    fail_forward: "E4e", forced: false, intent: "none", locked: "none", settled: false,
    gallery: [
      { id: "E1a", title: "The Door Home", tier: "unlocked", closeness: "none", tease: "", lock_reason: "", gate: "" },
      { id: "E3a", title: "The Kept Heart", tier: "locked", closeness: "some", tease: "", lock_reason: "Not yet.", gate: "" },
    ],
  };
  const props = {
    sessionId: "s1", busy: false, onAct: () => {}, onClose: () => {},
    state: { world: { turn_number: 3, endings: ENDINGS } },
  };

  it("names the ground of an unlocked row, and only of an unlocked row", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ scene_owns_turn: false, actions: {} }) }));
    await settle(<GalleryOverlay {...props} />);
    click(button(view.host, /E1a/));
    expect(view.host.textContent).toMatch(/taken at the Gate of Briars/);
    click(button(view.host, /E3a/));
    expect(view.host.textContent).not.toMatch(/taken at the Guest House/);
  });

  it("has words for every one of the 23 endings", () => {
    expect(Object.keys(GROUNDS)).toHaveLength(23);
    expect(groundWords("E1a")).toBe("the Gate of Briars");
    expect(groundWords("nope")).toBe("");
  });
});
