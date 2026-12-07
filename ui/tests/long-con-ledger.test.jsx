// @vitest-environment jsdom
/**
 * THE LONG CON's Ledger (v0.29.0 spec sections 8.6 and 8.7): the case's stage in one line under the frame, read from
 * the payload's quest block; and `con.frame`, played once when the frame's band rises in a sent turn, never when
 * it falls, never on a load.
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { CATALOG, gesture, installFakeAudio } from "./helpers/fake-audio.js";
import { mount } from "./helpers/dom.js";
import { installCatalog, resetSound, setLevels, soundLog, turnSent } from "../src/core/sound/index.js";
import { useTurnSounds } from "../src/core/sound/hooks.js";
import plugin from "../src/stories/the-long-con/index.jsx";

const PREFS = { muted: false, soundMaster: 1, soundUi: 1, soundGame: 1, soundAlert: 1, soundPhone: 1, soundWorld: 1 };
const CAT = { ...CATALOG, limits: { ...CATALOG.limits, throttle_ms: 0 }, events: ["con.frame"],
  sounds: { s: { category: "world", label: "s", synth: { layers: [{ wave: "sine", freq: 440, decay_ms: 40 }] } } },
  bind: { "con.frame": "s" } };
let view;
beforeEach(() => { installFakeAudio(); resetSound({ logPlays: true }); installCatalog(CAT); gesture(); setLevels(PREFS); view = mount(); });
afterEach(() => { view.unmount(); resetSound(); });
const heard = () => soundLog().filter((r) => !r.dropped).map((r) => r.event);

const Ledger = plugin.Ledger;
const stateAt = (band, quest) => ({
  meters: { the_frame: { label: "The frame", band } },
  world: { player_name: "Vance", quests: quest ? { the_dead_man_photographed: quest } : {} },
});

function Shell({ busy, turns, children }) {
  useTurnSounds({ busy, error: "", phoneUp: false, link: "live", turns });
  return children;
}
function playTurn(first, next) {
  view.render(<Shell busy={false} turns={0}><Ledger state={first} /></Shell>);
  turnSent();
  view.render(<Shell busy={true} turns={0}><Ledger state={first} /></Shell>);
  view.render(<Shell busy={false} turns={1}><Ledger state={next} /></Shell>);
}

describe("the case line", () => {
  it.each([
    [0, "The case: the morgue"], [1, "The case: the bar"], [2, "The case: the harbour"], [3, "The case: the cold room"],
  ])("names stage %i", (index, line) => {
    view.render(<Ledger state={stateAt("none", { stage_index: index, status: "active" })} />);
    expect(view.host.textContent).toContain(line);
  });

  it("says closed when the case is, and nothing without a quest block", () => {
    view.render(<Ledger state={stateAt("none", { stage_index: 3, status: "completed" })} />);
    expect(view.host.textContent).toContain("The case: closed");
    view.render(<Ledger state={stateAt("none", null)} />);
    expect(view.host.textContent).not.toContain("The case");
  });
});

describe("con.frame", () => {
  it("declares its event", () => {
    expect(plugin.soundEvents).toEqual(["con.frame"]);
  });

  it("plays once when the frame's band rises in a sent turn", () => {
    playTurn(stateAt("faint"), stateAt("some"));
    expect(heard()).toEqual(["con.frame"]);
  });

  it("is silent when the meter first appears, even at the bottom band (an unread value is not a rise)", () => {
    playTurn({ meters: {}, world: { quests: {} } }, stateAt("none"));
    expect(heard()).toEqual([]);
    playTurn({ meters: {}, world: { quests: {} } }, stateAt("some"));
    expect(heard()).toEqual([]);
  });

  it("is silent when the band falls, and on a load", () => {
    view.render(<Shell busy={false} turns={0}><Ledger state={stateAt("strong")} /></Shell>);
    expect(heard()).toEqual([]);
    playTurn(stateAt("strong"), stateAt("faint"));
    expect(heard()).toEqual([]);
  });
});
