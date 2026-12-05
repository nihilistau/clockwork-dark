// @vitest-environment jsdom
/**
 * The real App, with the real story plugins (v0.28.0 T11a fix round 2): a story's overlay key outranks
 * core's. NEON CITY's `k` opens the kit and not the clue board; The Wicked Garden's `m` opens the mirror
 * pool and not the map; the Menu's keymap lists each key once. overlay-keys.test.jsx holds the helper; this
 * holds that App uses it.
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

let appSocket = null;
vi.mock("socket.io-client", () => ({ io: () => appSocket }));
vi.mock("../src/core/parts/MicButton.jsx", () => ({ default: () => null }));

import App from "../src/core/App.jsx";
import neon from "../src/stories/neon-city/index.jsx";
import garden from "../src/stories/wicked-garden/index.jsx";
import { mount } from "./helpers/dom.js";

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

let dom;
beforeEach(() => {
  window.localStorage.clear();
  globalThis.fetch = vi.fn(() => Promise.reject(new Error("no server in this test")));
  appSocket = fakeSocket();
  dom = mount();
});
afterEach(() => dom.unmount());

const fire = (name, ...args) => React.act(() => appSocket.fire(name, ...args));
const startRun = (state) => {
  appSocket.connected = true;
  fire("connect");
  fire("game_started", {
    session_id: "s1", save_id: "v1", state,
    opening: { narration: "Here.", choices: [{ id: "a", text: "Go on" }] },
  });
};
const keydown = (key) => React.act(() => {
  window.dispatchEvent(new window.KeyboardEvent("keydown", { key, bubbles: true, cancelable: true }));
});
const text = () => document.body.textContent;

const NEON_STATE = { location_id: "the_grid", threads: [], endings: {}, inventory: [] };
const GARDEN_STATE = { location_id: "mortal_threshold", threads: [], endings: { gallery: [], fail_forward: "E4e" } };

describe("the App's overlay keys", () => {
  it("opens NEON CITY's kit on k, not the clue board", () => {
    dom.render(<App story={neon} />);
    startRun(NEON_STATE);
    keydown("k");
    expect(text()).toContain("The kit");
    expect(text()).not.toContain("What you know");
  });

  it("opens the Garden's mirror pool on m, not the map", () => {
    dom.render(<App story={garden} />);
    startRun(GARDEN_STATE);
    keydown("m");
    expect(text()).toContain("The mirror pool");
  });

  it.each([["neon-city", neon, NEON_STATE], ["wicked-garden", garden, GARDEN_STATE]])(
    "lists each key once in %s's Menu keymap",
    (_name, story, state) => {
      dom.render(<App story={story} />);
      startRun(state);
      keydown("Escape");
      const keys = [...dom.host.ownerDocument.querySelectorAll(".keymap__row kbd")].map((k) => k.textContent);
      expect(keys.length).toBeGreaterThan(2);
      expect(new Set(keys).size).toBe(keys.length);
    }
  );
});
