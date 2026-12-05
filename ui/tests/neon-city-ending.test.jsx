// @vitest-environment jsdom
/**
 * NEON CITY's ending screen (v0.28.0 spec section 8.6): the `gallery` plate for the epilogue's `gallery_key`,
 * the canon's NO FEED without one, the key never printed; and the roads overlay's unlocked rows naming
 * where each door is taken (section 8.5).
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { mount } from "./helpers/dom.js";
import RoadsOverlay from "../src/stories/neon-city/parts/RoadsOverlay.jsx";
import plugin from "../src/stories/neon-city/index.jsx";

let view;
beforeEach(() => {
  view = mount();
});
afterEach(() => view.unmount());

const ENDING = {
  ending_id: "N1", title: "The Pen Is Yours", card_m: "Morning.", card_g: "After.", echoes: [], time_line: "Day 9.",
  gallery_key: "core_hall_pen", order: ["title", "card_m", "card_g", "time_line", "gallery_unlock"],
};
const settle = async (node) => {
  await view.renderAsync(node);
  await view.renderAsync(node);
};
const Ending = plugin.Ending;

describe("the ending plate", () => {
  it("registers an Ending of its own", () => {
    expect(typeof Ending).toBe("function");
  });

  it("draws the gallery plate and never prints the key", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ url: "/static/art/gallery/core-hall-pen.jpg" }) }));
    await settle(<Ending ending={ENDING} story={plugin} onNewRun={() => {}} />);
    expect(view.host.querySelector("img[src='/static/art/gallery/core-hall-pen.jpg']")).not.toBeNull();
    expect(view.host.textContent).not.toContain("core_hall_pen");
    expect(globalThis.fetch.mock.calls[0][0]).toContain("kind=gallery");
    expect(view.host.textContent).toContain("The Pen Is Yours");
  });

  it("draws NO FEED when the pack has no plate, still printing no key", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({}) }));
    await settle(<Ending ending={ENDING} story={plugin} onNewRun={() => {}} />);
    expect(view.host.querySelector(".nc-ending__plate img")).toBeNull();
    expect(view.host.textContent).toContain("NO FEED");
    expect(view.host.textContent).not.toContain("core_hall_pen");
    expect(view.host.textContent).not.toContain("Added to the gallery");
  });

  it("draws NO FEED with no gallery key at all", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({}) }));
    await settle(<Ending ending={{ ...ENDING, gallery_key: "" }} story={plugin} onNewRun={() => {}} />);
    expect(view.host.textContent).toContain("NO FEED");
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });
});

describe("the roads overlay names each door's place", () => {
  const row = (id, tier = "unlocked") => ({ id, title: id, tier, closeness: "near" });
  it("says where an unlocked pen is taken, and says nothing for a locked one", () => {
    view.render(
      <RoadsOverlay
        state={{ world: { endings: { gallery: [row("walk_away"), row("a_name_they_stopped_saying"), row("house_rules", "locked")] } } }}
        onClose={() => {}}
      />
    );
    const text = document.body.textContent;
    expect(text).toContain("refused at the lift");
    expect(text).toContain("in the Core Hall, or at Mira's counter, or wherever the file closes");
    expect(text).not.toContain("taken in the Core Hall");
  });
});
