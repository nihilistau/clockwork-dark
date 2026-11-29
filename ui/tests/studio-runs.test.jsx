// @vitest-environment jsdom
/**
 * Studio's Runs tab (v0.26.0 item 5, spec §6.6): the timeline draws markers from journal rows, the turn
 * panel shows Intent, Receipt, the diff and the evaluator, Branch is offered only where a checkpoint is
 * kept (and not for a phone story), and what-if posts the chosen offered choice.
 */
import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import Runs, { WINDOW_AFTER } from "../src/studio/Runs.jsx";
import { button, byTestId, click, mount } from "./helpers/dom.js";

const STORIES = [{ slug: "clockwork-dark", title: "The Clockwork Dark" }];
const ROW = (turn, extra = {}) => ({ turn, day: 1, hour: 8, location_id: "forest_clearing", label: `Go ${turn}`, markers: [], checkpoint: false, pivotal: false, receipts: 0, ...extra });
const FULL = (turn, extra = {}) => ({
  row: {
    turn, day: 1, hour: 8, location_id: "forest_clearing",
    chosen: { label: "Go one way", intent: { action: "travel", target: "deeper_forest" } },
    offered: [
      { label: "Go one way", intent: { action: "travel", target: "deeper_forest" } },
      { label: "Go the other", intent: { action: "travel", target: "edgewood_square" } },
    ],
    intent_resolved: true,
    tool_receipts: [{ skill: "move_to", success: true, result: { to_id: "deeper_forest" } }],
    evaluation: { overall: 0.8, tone: 0.75, passed: true, flag: false, notes: ["fine"] },
    negotiation: { ran: true, lead: "storyteller", plans: [{ agent: "storyteller", intent: "travel" }], receipts: [{ skill: "move_to" }], refused: [], resolutions: [], veto: null },
    governance: ["rule_a"], retries: 1, finish_reason: "stop", model: "m1", profile: "big",
    ...(extra.row || {}),
  },
  narration: "The path bends away from the clearing.",
  receipt_lines: ["You walk to the deeper forest."],
  checkpoint: true,
  ...extra,
});

let view;
let calls;
let answers;

function install(map) {
  answers = map;
  calls = [];
  globalThis.fetch = vi.fn(async (url, init) => {
    calls.push({ url: String(url), init });
    const path = String(url).split("?")[0];
    const hit = answers[`${init?.method || "GET"} ${path}`];
    if (hit === undefined) return { ok: false, status: 404, json: async () => ({ error: "no such route" }) };
    const body = typeof hit === "function" ? hit(init) : hit;
    return body && body.__status
      ? { ok: false, status: body.__status, json: async () => ({ error: body.error }) }
      : { ok: true, status: 200, json: async () => body };
  });
}

const base = "/api/studio/runs/clockwork-dark";
const standard = (phone = false, turnBody = FULL(2)) => ({
  [`GET ${base}`]: { slug: "clockwork-dark", phone, saves: [{ save_id: "s1", name: "Wren", turns: 3, branched_from: null }] },
  [`GET ${base}/s1/turns`]: { rows: [ROW(1), ROW(2, { markers: ["refused", "retry", "checkpoint"], checkpoint: true }), ROW(3, { markers: ["flag", "fallback", "pivotal"] })], total: 3, more: false, next: null },
  [`GET ${base}/s1/turns/2`]: turnBody,
});

const flush = () => React.act(async () => { await new Promise((r) => setTimeout(r, 0)); });

async function open(map, turn = 2) {
  install(map);
  await view.renderAsync(<Runs slug="clockwork-dark" stories={STORIES} />);
  await flush();
  click(byTestId(view.host, "save-row"));
  await flush();
  if (turn) {
    click([...view.host.querySelectorAll('[data-testid="timeline-row"]')][turn - 1]);
    await flush();
  }
}

beforeEach(() => { view = mount(); });
afterEach(() => view.unmount());

describe("Studio's Runs tab", () => {
  it("draws a marker on the timeline for each flag the journal row carries", async () => {
    await open(standard(), 0);
    const rows = [...view.host.querySelectorAll('[data-testid="timeline-row"]')];
    expect(rows).toHaveLength(3);
    const marks = (i) => [...rows[i].querySelectorAll("[data-marker]")].map((m) => m.dataset.marker);
    expect(marks(0)).toEqual([]);
    expect(marks(1)).toEqual(["refused", "retry", "checkpoint"]);
    expect(marks(2)).toEqual(["flag", "fallback", "pivotal"]);
    expect(rows[1].textContent).toContain("forest_clearing");
  });

  it("shows Intent, Receipt, the plan diff and the Evaluator for the clicked turn", async () => {
    await open(standard());
    const panel = byTestId(view.host, "turn-panel");
    expect(byTestId(panel, "turn-intent").textContent).toContain("travel deeper_forest");
    expect(byTestId(panel, "turn-receipt").textContent).toContain("You walk to the deeper forest.");
    expect(byTestId(panel, "negotiation-diff").textContent).toContain("Proposed");
    expect(byTestId(panel, "negotiation-diff").textContent).toContain("Committed");
    const ev = byTestId(panel, "turn-evaluator").textContent;
    for (const word of ["Passed", "tone: 0.75", "fine", "rule_a", "retries 1", "model m1", "profile big"]) expect(ev).toContain(word);
    expect(byTestId(panel, "turn-narration").textContent).toContain("The path bends");
    expect(byTestId(panel, "turn-raw")).toBeNull();
    click(button(panel, "Raw JSON"));
    expect(byTestId(panel, "turn-raw").textContent).toContain("move_to");
  });

  it("offers Branch only where a checkpoint is kept, and not for a phone story", async () => {
    await open(standard(false));
    expect(button(view.host, /Branch here/)).not.toBeNull();
    expect(button(view.host, /What-if/)).not.toBeNull();
    view.unmount(); view = mount();
    await open(standard(false, FULL(2, { checkpoint: false })));
    expect(button(view.host, /Branch here/)).toBeNull();
    expect(button(view.host, /What-if/)).toBeNull();
    view.unmount(); view = mount();
    await open(standard(true));
    expect(button(view.host, /Branch here/)).toBeNull();
    expect(button(view.host, /What-if: Go the other/)).not.toBeNull();
  });

  it("leaves the choice already taken out of the What-if list", async () => {
    await open(standard());
    expect(button(view.host, /What-if: Go one way/)).toBeNull();
    expect(button(view.host, /What-if: Go the other/)).not.toBeNull();
  });

  it("moves the rendered window when the timeline scrolls", async () => {
    const many = Array.from({ length: WINDOW_AFTER + 300 }, (_, i) => ROW(i + 1));
    const map = standard();
    map[`GET ${base}/s1/turns`] = { rows: many, total: many.length, more: false, next: null };
    await open(map, 0);
    const turns = () => [...view.host.querySelectorAll('[data-testid="timeline-row"]')].map((r) => Number(/#(\d+)/.exec(r.textContent)[1]));
    expect(turns()).toContain(1);
    expect(turns()).not.toContain(400);
    const box = byTestId(view.host, "timeline");
    box.scrollTop = 28 * 400;
    React.act(() => { box.dispatchEvent(new window.Event("scroll", { bubbles: true })); });
    expect(turns()).toContain(400);
    expect(turns()).not.toContain(1);
  });

  it("posts the chosen offered choice for a what-if, and shows the engine's notes", async () => {
    const map = standard();
    map[`POST ${base}/s1/whatif`] = (init) => {
      const sent = JSON.parse(init.body);
      return { taken: { label: "Go one way" }, not_taken: { label: "Go the other" }, deltas: [{ path: "gold", a: 1, b: 2 }], steps: 4, ms: 1.5, notes: ["the phone is silent in a projection"], sent };
    };
    await open(map);
    click(button(view.host, /What-if: Go the other/));
    await flush();
    const post = calls.find((c) => c.init?.method === "POST");
    expect(post.url).toBe(`${base}/s1/whatif`);
    expect(JSON.parse(post.init.body)).toEqual({ turn: 2, choice_index: 1, horizon_days: 3 });
    expect(byTestId(view.host, "whatif-note").textContent).toContain("phone is silent");
    expect(byTestId(view.host, "whatif-deltas").textContent).toContain("gold");
  });

  it("shows the engine's refusal text rather than failing silently", async () => {
    const map = standard();
    map[`POST ${base}/s1/branch`] = { __status: 400, error: "Turn 2 has no checkpoint" };
    await open(map);
    click(button(view.host, /Branch here/));
    await flush();
    expect(byTestId(view.host, "turn-note").textContent).toContain("Turn 2 has no checkpoint");
  });

  it("renders only a window of rows past 500", async () => {
    const many = Array.from({ length: WINDOW_AFTER + 300 }, (_, i) => ROW(i + 1));
    const map = standard();
    map[`GET ${base}/s1/turns`] = { rows: many, total: many.length, more: false, next: null };
    await open(map, 0);
    expect(view.host.querySelectorAll('[data-testid="timeline-row"]').length).toBeLessThan(80);
  });
});
