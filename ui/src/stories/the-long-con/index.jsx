/**
 * THE LONG CON — story plugin.
 *
 * Small by intent. The engine now supplies everything a story needs to be
 * playable — map, clue board, meters, log — so a plugin's whole job is the
 * things that are true of THIS city and no other: what it is called, what the
 * light looks like, and the two words on the Begin button.
 *
 * The mark is the office door's frosted glass with a name on it, and the name
 * has one too many Vances in it. That is the premise in one glyph: the man
 * you are is still trading under a dead man's name.
 */
import React from "react";

import BookOverlay from "./parts/BookOverlay.jsx";
import EndingArt from "./parts/EndingArt.jsx";
import Ledger from "./parts/Ledger.jsx";
import { BookIcon, DoorMark } from "./parts/Marks.jsx";

function Wordmark() {
  return (
    <span className="longcon-wordmark">
      THE LONG CON
    </span>
  );
}

function StartIntro() {
  return (
    <p className="longcon-intro">
      Two rooms over a laundry, a name on the glass with one too many Vances in
      it, and a client who has not taken off her gloves. The papers buried the
      man in her photograph nine days before it was taken.
    </p>
  );
}

export default {
  slug: "the-long-con",
  title: "THE LONG CON",
  documentTitle: "THE LONG CON",
  beginLabel: "Take the case",

  theme: () => import("./theme/long-con.css"),

  // One attribute, and the whole product retones. Core writes it and has no
  // idea what a skin is.
  bodyData: () => ({ storySkin: "longcon" }),

  Mark: DoorMark,
  Wordmark,
  StartIntro,
  Ledger,

  // The map and the clue board are core's (both are what this story wants: a city to cross and somewhere to
  // keep what you worked out). The story adds ONE overlay, the book (spec 7): pockets, the counter and what
  // is owed, every press an intent. The gate is the payload key that feeds it, `state.world.inventory`
  // (core sets it; `state.inventory` does not exist), and its key `b` is free of core's `k` and `m`.
  overlays: [
    {
      id: "book",
      key: "b",
      label: "The book",
      Icon: BookIcon,
      Component: BookOverlay,
      when: (state) => Boolean(state.world?.inventory),
    },
  ],

  // The ending's gallery plate (spec 8.5), the door's frosted glass until one is painted; the key never prints.
  EndingArt,

  // Core's scene plate (the procedural silhouette until art lands): a stage turns the stage track on, so the
  // roll card lies over the stage and not over a log line (spec 8.2).
  defaultStage: true,

  // The one story event: the frame's band rising (parts/Ledger.jsx). The palette is
  // games/the-long-con/data/sounds/sounds.yaml.
  soundEvents: ["con.frame"],

  onboarding: [
    {
      id: "the-city-keeps-books",
      title: "The city keeps books on everybody",
      body:
        "The paper files the dead by name. The precinct files the living. The " +
        "club files what people owe. Every one of those ledgers is missing " +
        "exactly one page, and finding out which is the job.",
    },
    {
      id: "what-you-know",
      title: "What you know is not what is true",
      body:
        "Half this cast is lying at any given moment. What you piece together " +
        "collects on your own board — press K — and it is yours, not theirs " +
        "and not the city's.",
    },
  ],
};
