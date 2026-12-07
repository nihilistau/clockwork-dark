// @vitest-environment jsdom
/**
 * THE LONG CON's ending plate (v0.29.0 spec section 8.5): the `gallery` plate for the epilogue's `gallery_key`,
 * the door's frosted glass without one, the key never printed.
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { mount } from "./helpers/dom.js";
import plugin from "../src/stories/the-long-con/index.jsx";

let view;
beforeEach(() => {
  view = mount();
});
afterEach(() => view.unmount());

const ENDING = { ending_id: "A1", title: "Clean Hands", gallery_key: "office_window_rain" };
const settle = async (node) => {
  await view.renderAsync(node);
  await view.renderAsync(node);
};
const EndingArt = plugin.EndingArt;

describe("the ending plate", () => {
  it("registers an EndingArt", () => {
    expect(typeof EndingArt).toBe("function");
  });

  it("draws the gallery plate and never prints the key", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ url: "/static/art/gallery/office-window-rain.jpg" }) }));
    await settle(<EndingArt ending={ENDING} />);
    expect(view.host.querySelector("img[src='/static/art/gallery/office-window-rain.jpg']")).not.toBeNull();
    expect(view.host.textContent).not.toContain("office_window_rain");
    expect(globalThis.fetch.mock.calls[0][0]).toContain("kind=gallery");
  });

  it("draws the door's frosted glass when the pack has no plate, still printing no key", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({}) }));
    await settle(<EndingArt ending={ENDING} />);
    expect(view.host.querySelector("img")).toBeNull();
    expect(view.host.querySelector(".lc-plate__glass svg")).not.toBeNull();
    expect(view.host.textContent).not.toContain("office_window_rain");
  });

  it("draws the glass with no gallery key at all, and asks for nothing", async () => {
    globalThis.fetch = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({}) }));
    await settle(<EndingArt ending={{ ...ENDING, gallery_key: "" }} />);
    expect(view.host.querySelector(".lc-plate__glass svg")).not.toBeNull();
    expect(globalThis.fetch).not.toHaveBeenCalled();
  });
});
