/**
 * THE LONG CON — the right-hand column.
 *
 * Three veiled values: standing, heat, the_frame. They arrive as band words
 * and no number, and this file must never rebuild one. The work is
 * translation — the engine's none/faint/some/strong/utmost into the city's
 * own nouns — the same rule neon's heat ladder already holds.
 *
 * Everything else the story declares falls through to core's generic sheet.
 */
import React from "react";

import Meters from "@core/parts/Meters.jsx";
import { useSoundOnChange } from "@core/sound/index.js";

const BANDS = ["none", "faint", "some", "strong", "utmost"];

const STANDING = {
  none: { word: "stranger", gloss: "Nobody will take your call." },
  faint: { word: "a nod", gloss: "They know the name on the glass." },
  some: { word: "known", gloss: "Doors open. Not far." },
  strong: { word: "owed", gloss: "Somebody still answers after dark." },
  utmost: { word: "owned", gloss: "The city has decided you are useful." },
};

const HEAT = {
  none: { word: "quiet", gloss: "Nobody is looking." },
  faint: { word: "noted", gloss: "A name in a book nobody reads twice." },
  some: { word: "watched", gloss: "The bulls have a reason to walk this way." },
  strong: { word: "wanted", gloss: "A man they would like to have a word with." },
  utmost: { word: "burned", gloss: "Every room in this city is a decision about you." },
};

const FRAME = {
  none: { word: "clean", gloss: "Nothing has been hung on you yet." },
  faint: { word: "a pin", gloss: "Someone is trying the size of it." },
  some: { word: "a file", gloss: "The precinct has a folder with your brother's name." },
  strong: { word: "a charge", gloss: "They have a story. It almost fits." },
  utmost: { word: "hung", gloss: "The frame is built. You are what it holds." },
};

/** The case's four stages, in the city's words (`data/quests/the_case/`), by stage index. */
const CASE_QUEST = "the_dead_man_photographed";
const CASE_STAGES = ["the morgue", "the bar", "the harbour", "the cold room"];

/** "The case: the harbour": read from the payload's quest block, `state.world.quests[id].stage_index`. */
export function caseLine(quests) {
  const record = quests?.[CASE_QUEST];
  if (!record) return "";
  if (record.status === "completed") return "The case: closed";
  if (record.status === "failed") return "The case: gone cold";
  const stage = CASE_STAGES[Number(record.stage_index) || 0];
  return stage ? `The case: ${stage}` : "";
}

const TABLES = {
  standing: STANDING,
  heat: HEAT,
  the_frame: FRAME,
};

const OWN = new Set(Object.keys(TABLES));

const UNREAD = { word: "unread", gloss: "No reading. That is not the same as clean." };

function Readout({ name, row }) {
  const table = TABLES[name];
  const band = row?.band;
  const entry = table[band] || UNREAD;
  const index = BANDS.indexOf(band);

  return (
    <div className="lc-readout" data-band={band || "unread"}>
      <div className="lc-readout__row">
        <span className="lc-readout__label">{row?.label || name}</span>
        <span className="lc-readout__word">{entry.word}</span>
      </div>
      <p className="lc-readout__gloss">{entry.gloss}</p>
      <div className="lc-readout__marks" role="img" aria-label={`${row?.label || name}: ${entry.word}`}>
        {BANDS.map((step, i) => (
          <span
            key={step}
            className={`lc-readout__mark ${index >= 0 && i <= index ? "is-lit" : ""}`}
            aria-hidden="true"
          />
        ))}
      </div>
    </div>
  );
}

export default function Ledger({ state }) {
  const meters = state.meters || {};
  const own = Object.entries(meters).filter(([name]) => OWN.has(name));
  const rest = Object.fromEntries(
    Object.entries(meters).filter(([name]) => !OWN.has(name))
  );
  const world = state.world || {};
  const frameBand = BANDS.indexOf(state.meters?.the_frame?.band);
  // One sound when the frame tightens; never when it eases, never on a first read (the hook's own rule),
  // and never when the meter first appears: an unread value (-1) is not a lower band.
  useSoundOnChange(frameBand, "con.frame", { when: (a, b) => a >= 0 && b > a });
  const line = caseLine(world.quests);

  return (
    <aside className="lc-ledger" aria-label="The case">
      <header className="lc-ledger__head">
        <span className="lc-ledger__name">{world.player_name || "You"}</span>
        {world.archetype && <span className="lc-ledger__kind">{world.archetype}</span>}
      </header>
      {own.map(([name, row]) => (
        <Readout key={name} name={name} row={row} />
      ))}
      {line && <p className="lc-ledger__case">{line}</p>}
      {Object.keys(rest).length > 0 && <Meters meters={rest} />}
    </aside>
  );
}
