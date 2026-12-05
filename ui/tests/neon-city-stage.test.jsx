// @vitest-environment jsdom
/**
 * NEON CITY's contact strip and core's closed roads (v0.28.0 spec section 8.2, 8.4): an approach the narrator
 * did not offer is drawn unlit (dashed, muted, no number, "not offered this turn") and not pressable; the
 * offered ones are numbered and keys 1-9 press them while the choice row is empty; a road carrying `closed`
 * is drawn dimmed on core's map with `Toward <place>: <sentence>` on focus and presses nothing.
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { click, key, mount } from "./helpers/dom.js";
import MapScreen from "../src/core/screens/Map.jsx";
import plugin from "../src/stories/neon-city/index.jsx";

const ENCOUNTER = {
  id: "dane_at_the_gate", round: 0, resolved: false, intro: "A checkpoint.",
  approaches: [
    { id: "pay", text: "Pay the toll", cost_gold: 40 },
    { id: "talk", text: "Talk to Dane", skill: "persuasion" },
    { id: "slip", text: "Slip past", skill: "stealth" },
  ],
};
const choice = (id) => ({ id: `c-${id}`, text: `Do ${id}`, intent: { action: "encounter", target: id } });
const LOOK = { id: "c-look", text: "Look about" };
const state = (choices) => ({
  screen: "scene", world: { location_id: "the_grid", encounter: ENCOUNTER }, choices, story: {},
});
const Stage = plugin.Stage;

let view;
beforeEach(() => {
  view = mount();
});
afterEach(() => view.unmount());

const draw = (choices, props = {}, onChoose = vi.fn()) => {
  view.render(<Stage state={state(choices)} onChoose={onChoose} controlsOff={false} blocked={false} {...props} />);
  return onChoose;
};

describe("the contact strip", () => {
  it("numbers the offered approaches and binds 1-9 to them while the choice row is empty", () => {
    const onChoose = draw([choice("pay"), choice("slip")]);
    expect(view.host.querySelectorAll(".nc-approach__key").length).toBe(2);
    key("2");
    expect(onChoose).toHaveBeenCalledWith(choice("slip"));
  });

  it("draws an unmatched approach unlit, unnumbered and not pressable", () => {
    const onChoose = draw([choice("pay"), choice("slip")]);
    const unlit = view.host.querySelectorAll(".nc-approach.is-unlit");
    expect(unlit.length).toBe(1);
    expect(unlit[0].getAttribute("aria-disabled")).toBe("true");
    expect(unlit[0].querySelector(".nc-approach__key")).toBeNull();
    expect(unlit[0].textContent).toContain("not offered this turn");
    click(unlit[0]);
    expect(onChoose).not.toHaveBeenCalled();
  });

  it("gives the digits back while another choice is on screen", () => {
    const onChoose = draw([choice("pay"), LOOK]);
    expect(view.host.querySelectorAll(".nc-approach__key").length).toBe(0);
    key("1");
    expect(onChoose).not.toHaveBeenCalled();
  });

  it("binds nothing while a turn runs or a dialog is up", () => {
    const onChoose = draw([choice("pay")], { controlsOff: true });
    key("1");
    draw([choice("pay")], { blocked: true }, onChoose);
    key("1");
    expect(onChoose).not.toHaveBeenCalled();
  });
});

const PLACES = [
  {
    id: "the_grid", name: "The Grid", ring: 0, here: true, discovered: true, points: [],
    roads: [
      { to: "synthsec_gridpoint", name: "Synthsec Gridpoint", hours: 2, closed: "The wire is dead without the open line." },
      { to: "neon_strip", name: "The Neon Strip", hours: 1 },
    ],
  },
  { id: "synthsec_gridpoint", name: "Synthsec Gridpoint", ring: 1, discovered: true, points: [], roads: [] },
  { id: "neon_strip", name: "The Neon Strip", ring: 1, discovered: true, points: [], roads: [] },
];

const settle = async (node) => {
  await view.renderAsync(node);
  await view.renderAsync(node);
};

describe("core's map and a closed road", () => {
  beforeEach(() => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ places: PLACES }) }));
  });

  it("draws a closed road dimmed, with its sentence, and presses nothing", async () => {
    await settle(<MapScreen sessionId="s1" onClose={() => {}} />);
    const items = [...view.host.querySelectorAll(".map__roads li")];
    const closed = items.find((li) => li.textContent.includes("Synthsec Gridpoint"));
    expect(closed.getAttribute("data-closed")).toBe("yes");
    expect(closed.textContent).toContain("Toward Synthsec Gridpoint: The wire is dead without the open line.");
    const btn = closed.querySelector("button");
    expect(btn.getAttribute("aria-disabled")).toBe("true");
    click(btn);
    // pressing it moved the focus nowhere: the detail still names the place the player is at
    expect(view.host.querySelector(".map__name").textContent).toBe("The Grid");
  });

  it("links the closed road's sentence to its button as the accessible description", async () => {
    await settle(<MapScreen sessionId="s1" onClose={() => {}} />);
    const btn = view.host.querySelector(".map__roadlink--closed");
    const target = document.getElementById(btn.getAttribute("aria-describedby"));
    expect(target).not.toBeNull();
    expect(target.textContent).toBe("Toward Synthsec Gridpoint: The wire is dead without the open line.");
  });

  it("draws an open road as before", async () => {
    await settle(<MapScreen sessionId="s1" onClose={() => {}} />);
    const open = [...view.host.querySelectorAll(".map__roads li")].find((li) => li.textContent.includes("Neon Strip"));
    expect(open.hasAttribute("data-closed")).toBe(false);
    expect(open.textContent).not.toContain("Toward");
    click(open.querySelector("button"));
    expect(view.host.querySelector(".map__name").textContent).toBe("The Neon Strip");
  });

  it("dims the closed road's line on the plot", async () => {
    await settle(<MapScreen sessionId="s1" onClose={() => {}} />);
    expect(view.host.querySelectorAll(".map__road--closed").length).toBe(1);
    expect(view.host.querySelectorAll(".map__road").length).toBe(2);
  });
});

/* A gate is one direction's (NEON CITY's wire gates outbound only, spec section 14): the line reads the
   way out of the place the map is focused on, so it agrees with the road list beside it (review m3). */
const ONE_WAY = [
  {
    id: "the_undercroft", name: "The Undercroft", ring: 1, discovered: true, points: [],
    roads: [{ to: "shadow_crossing", name: "Shadow Crossing", hours: 2, closed: "You have not mapped the way." }],
  },
  {
    id: "shadow_crossing", name: "Shadow Crossing", ring: 2, here: true, discovered: true, points: [],
    roads: [{ to: "the_undercroft", name: "The Undercroft", hours: 2 }],
  },
  {
    id: "far_a", name: "Far A", ring: 2, discovered: true, points: [],
    roads: [{ to: "far_b", name: "Far B", hours: 1, closed: "Shut." }],
  },
  {
    id: "far_b", name: "Far B", ring: 2, discovered: true, points: [],
    roads: [{ to: "far_a", name: "Far A", hours: 1 }],
  },
];

describe("core's map and a one-way gate", () => {
  beforeEach(() => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ places: ONE_WAY }) }));
  });

  const line = (a, b) => [...view.host.querySelectorAll(".map__road")].find((l) => l.getAttribute("data-road") === [a, b].sort().join(">"));

  it("draws the road open from the end whose way out is open", async () => {
    await settle(<MapScreen sessionId="s1" onClose={() => {}} />);
    expect(view.host.querySelector(".map__name").textContent).toBe("Shadow Crossing");
    expect(line("the_undercroft", "shadow_crossing").classList.contains("map__road--closed")).toBe(false);
  });

  it("dims it once the map is focused on the end whose way out is closed", async () => {
    await settle(<MapScreen sessionId="s1" onClose={() => {}} />);
    const node = [...view.host.querySelectorAll(".map__node")].find((n) => n.getAttribute("aria-label") === "The Undercroft");
    // an SVG <g> has no .click() in jsdom; React listens for the event by type
    await React.act(async () => node.dispatchEvent(new window.MouseEvent("click", { bubbles: true })));
    expect(view.host.querySelector(".map__name").textContent).toBe("The Undercroft");
    expect(line("the_undercroft", "shadow_crossing").classList.contains("map__road--closed")).toBe(true);
  });

  it("draws a road away from the focus closed only when both ways are", async () => {
    await settle(<MapScreen sessionId="s1" onClose={() => {}} />);
    expect(line("far_a", "far_b").classList.contains("map__road--closed")).toBe(false);
  });
});
