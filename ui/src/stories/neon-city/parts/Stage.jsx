/**
 * The top of the centre column: where you are, and what is currently in the
 * way of you being somewhere else.
 *
 * THE FOUR-LAYER CANVAS, and why it is drawn here rather than reached for.
 * README non-negotiable 1 spells the scene background as black + an 80px
 * perspective drift grid + a radial scene glow + CRT scanlines, and calls it
 * non-negotiable for scene-level surfaces. Core ships `PaintFrame`, which is a
 * beautiful thing and is wrong for this: mist, a god-ray and a film lip are a
 * PAINTING's furniture, and this story's plate is a screen. So the frame below
 * is its own four spans and borrows nothing but the sizing convention.
 *
 * The glow and the grid both take `--nc-accent`, so the whole frame retones
 * when the district does -- one variable, set on <body> by the plugin.
 *
 * THE CONTACT STRIP. `world.encounter` carries engine-authored approaches:
 * anything in that list is a move `resolve_approach` will actually accept, and
 * anything the runner cannot pay for or reach at this hour is already absent
 * from it (engine/game/encounter.py::available_approaches). Rendering them is
 * not decoration -- without a panel the only route to an engine-legal move is
 * for the player to guess its wording into the compose box. It is drawn as a
 * HUD strip rather than as a combat board because this story's set-pieces are
 * arguments, gates and doors far more often than they are fights.
 *
 * Each approach carries its price in ₵ when it has one, because money is the
 * moral system here and a cost that only shows up after the fact is the one
 * kind of surprise the register does not permit.
 */
import React from "react";

import { useDigitKeys } from "@core/hooks/useDigitKeys.js";
import { matchApproaches, matchedChoiceIds } from "@core/panels/approaches.js";
import { prettyPlace } from "@core/parts/Chrome.jsx";
import { useSoundOnChange } from "@core/sound/index.js";

/** The five districts that retone the canvas, keyed off location id. */
const DISTRICT = {
  the_grid: "grid",
  neon_strip: "strip",
  club_noir: "strip",
  velvet_pit: "strip",
  junkyard_sprawl: "junkyard",
  deepstate_bunker: "bunker",
  synthsec_gridpoint: "gridpoint",
};

/** Which accent a place sets. Exported: the plugin's `bodyData` says it once. */
export function districtOf(locationId) {
  return DISTRICT[String(locationId || "")] || "neoncity";
}

function Approach({ approach, busy, offered, index, numbered, onTake }) {
  const cost = Number(approach.cost_gold) || 0;
  return (
    <button
      type="button"
      // An approach the narrator did not offer is drawn UNLIT (spec 8.2): dashed, muted, unnumbered.
      className={offered ? "nc-approach" : "nc-approach is-unlit"}
      // aria-disabled, never `disabled`, while a turn runs: a disabled button
      // throws its focus to <body> mid-turn (spec §8.2, F9).
      aria-disabled={busy || !offered ? "true" : undefined}
      onClick={() => {
        if (offered && !busy) onTake(approach);
      }}
    >
      {offered && numbered && index >= 0 && index < 9 ? (
        <span className="nc-approach__key" aria-hidden="true">{index + 1}</span>
      ) : (
        <span className="nc-approach__point" aria-hidden="true">▸</span>
      )}
      <span className="nc-approach__text">{approach.text}</span>
      {cost > 0 && (
        <span className="nc-approach__cost">
          <span aria-hidden="true">₵</span>
          {cost.toLocaleString("en-US")}
        </span>
      )}
      {approach.skill && <span className="nc-approach__skill">{approach.skill}</span>}
      {!offered && <span className="nc-approach__skill">not offered this turn</span>}
    </button>
  );
}

function Contact({ encounter, busy, offered, numbered, blocked, onTake }) {
  const approaches = encounter.approaches || [];
  const pressable = approaches.filter((approach) => offered.has(approach.id));
  // Keys 1-9 press the pressable approaches in order, only while the choice row below is empty (two lists
  // never bind one digit), never while a turn runs and never while a dialog is up. Core's `bindDigits`
  // drives core's own encounter panel, which this story's `ownsPanels` retires: the digits are the strip's.
  useDigitKeys(pressable, onTake, numbered && !busy && !blocked);
  return (
    <div className="nc-contact" role="group" aria-label="Contact">
      <div className="nc-contact__head">
        <span className="nc-contact__tag">◈ CONTACT</span>
        {encounter.round > 0 && (
          <span className="nc-contact__round">
            PASS {String(encounter.round).padStart(2, "0")}
            {encounter.max_rounds ? ` / ${String(encounter.max_rounds).padStart(2, "0")}` : ""}
          </span>
        )}
      </div>
      {encounter.intro && <p className="nc-contact__intro">{encounter.intro}</p>}
      {approaches.length > 0 ? (
        <div className="nc-contact__moves">
          {approaches.map((approach) => (
            <Approach
              key={approach.id}
              approach={approach}
              busy={busy}
              offered={offered.has(approach.id)}
              index={pressable.indexOf(approach)}
              numbered={numbered}
              onTake={onTake}
            />
          ))}
        </div>
      ) : (
        /* An encounter with no legal approach is a real state -- everything on
           the board costs more than you are holding, or the hour is wrong.
           Saying so is better than an empty strip, and the compose box is
           still there. */
        <p className="nc-contact__none">
          Nothing on this board is something you can currently afford to do.
        </p>
      )}
    </div>
  );
}

/** The plate. Black under everything, four layers over it, image on top. */
function Plate({ src, caption }) {
  return (
    <figure className={`nc-plate ${src ? "" : "is-dark"}`}>
      <span className="nc-plate__grid" aria-hidden="true" />
      <span className="nc-plate__glow" aria-hidden="true" />
      {src ? (
        <img
          className="nc-plate__img"
          src={src}
          /* Decorative: the narration already says where you are, and a
             screen-reader user hearing a filename-derived description of a
             render is worse served than by silence. */
          alt=""
          loading="lazy"
          draggable="false"
        />
      ) : (
        <span className="nc-plate__none" aria-hidden="true">NO FEED</span>
      )}
      <span className="nc-plate__scan" aria-hidden="true" />
      {caption && <figcaption className="nc-plate__caption">{caption}</figcaption>}
    </figure>
  );
}

export default function Stage({ state, controlsOff, blocked = false, onChoose }) {
  const encounter = state.world?.encounter || {};
  const offered = matchApproaches(encounter, state.choices);
  // True exactly when `hideChoices` hides every choice (core's `allMatched`: no choices at all is not an
  // empty row): only then do the digits belong to the approaches.
  const hidden = matchedChoiceIds(encounter, state.choices);
  const choices = state.choices || [];
  const choiceRowEmpty = choices.length > 0 && choices.every((choice) => hidden.has(choice.id));
  // Heard here, in the always-mounted Stage, not in the strip (which mounts with the encounter and so is silent
  // on its first render): spec §6.3 rule 2, Plan decision 11.
  const live = Object.keys(encounter).length > 0 && !encounter.resolved;
  useSoundOnChange(live, "encounter.start", { when: (a, b) => !a && b });
  // The place's name, never its id (final review 4).
  const world = state.world || {};
  const place = world.location_name || (world.location_id ? prettyPlace(world.location_id) : "");
  const caption = place.toUpperCase();

  return (
    <div className="nc-stage">
      <Plate src={state.sceneImage} caption={caption} />
      {Object.keys(encounter).length > 0 && (
        <Contact
          encounter={encounter}
          busy={controlsOff}
          offered={offered}
          numbered={choiceRowEmpty}
          blocked={blocked}
          // An approach is pressed as the narrator's intent-bearing choice
          // (spec §2.3, rule 1), never as typed text: the engine runs
          // encounter_approach before narration and stays the only writer
          // of the outcome. One the narrator did not offer is not pressable.
          onTake={(approach) => {
            const choice = offered.get(approach.id);
            if (choice) onChoose(choice);
          }}
        />
      )}
    </div>
  );
}
