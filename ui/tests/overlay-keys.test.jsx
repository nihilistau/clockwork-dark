// @vitest-environment jsdom
/**
 * A story's overlay key outranks core's (v0.28.0 T11a fix round 1): for every story that declares overlays,
 * the effective key -> overlay map has no duplicate and the story's own key wins; a core overlay whose
 * key a story claims has no key at all (no keymap row, no "(K)" title, no duplicate React key).
 */
import { describe, expect, it } from "vitest";

import { overlayKeyMap, withCoreOverlays } from "../src/core/overlayKeys.js";
import flagship from "../src/stories/clockwork-dark/index.jsx";
import garden from "../src/stories/wicked-garden/index.jsx";
import neon from "../src/stories/neon-city/index.jsx";

const CORE = [
  { id: "map", key: "m", label: "The map" },
  { id: "clues", key: "k", label: "What you know" },
];

describe.each([["clockwork-dark", flagship], ["wicked-garden", garden], ["neon-city", neon]])("%s", (_name, story) => {
  const overlays = withCoreOverlays(story.overlays, CORE);
  const keys = overlays.map((o) => o.key?.toLowerCase()).filter(Boolean);

  it("lists no key twice", () => {
    expect(new Set(keys).size).toBe(keys.length);
    expect(new Set(overlays.map((o) => o.id)).size).toBe(overlays.length);
  });

  it("lets the story's own key win, and strips the losing core key", () => {
    const map = overlayKeyMap(overlays);
    for (const own of story.overlays.filter((o) => o.key)) expect(map[own.key.toLowerCase()]).toBe(own.id);
    for (const core of CORE) {
      const claimed = story.overlays.some((o) => o.key?.toLowerCase() === core.key);
      const entry = overlays.find((o) => o.id === core.id);
      expect(entry.key).toBe(claimed ? undefined : core.key);
    }
  });
});

it("gives the kit k in NEON CITY and the mirror m in the Garden, and core keeps both in the flagship", () => {
  expect(overlayKeyMap(withCoreOverlays(neon.overlays, CORE)).k).toBe("kit");
  expect(overlayKeyMap(withCoreOverlays(garden.overlays, CORE)).m).toBe("mirror");
  const f = overlayKeyMap(withCoreOverlays(flagship.overlays, CORE));
  expect([f.m, f.k]).toEqual(["map", "clues"]);
});
