/**
 * The mirror pool, available whenever the player wants to look into it.
 *
 * WHAT FEEDS THIS
 * ---------------
 * `state.world.endings` -- `endings.to_client()` on the server, which is the
 * READ-ONLY twin of `recompute`: it evaluates both gates for every declared
 * ending and commits nothing, so opening this screen is not a move. The key
 * exists only for a story with an endings table, which is what keeps this
 * overlay out of a borrowed plugin whose story has no finale.
 *
 * The tiers are the engine's, not this file's. `unlocked` is the eligible set,
 * `silhouette` is an ending whose `completable` half has failed -- something
 * still live makes it impossible -- and `locked` is everything else: earnable,
 * not yet earned. Those are separate on purpose upstream and the whole reason
 * this screen can be honest about which one the player is looking at.
 *
 * WHAT THE SERVER DELIBERATELY DID NOT SEND, and why this file does not invent
 * it: a silhouette has no `title`. The server withholds it, because a
 * silhouette carrying the name of the thing it is a silhouette of is not one,
 * and `EndingGallery` draws an em dash where a title would go. Likewise there
 * is no score anywhere in the payload -- `closeness` is one of the same five
 * band words a veiled meter uses, so there is nothing here to reverse into a
 * number.
 *
 * SWEARING IS AN INTENT (v0.27.0 section 7, rule 1). `swear` is pressed as `{action: "swear", target}`
 * for an ending `GET /api/intents/overlay` lists (core's `useOverlayIntents`): the engine re-checks it under
 * the turn lock and runs `endings.set_intent` before the narrator speaks, so the prose cannot tell of an oath
 * the save never took. Unlike every other overlay verb it is let through while a dealt card owns the turn
 * (it writes only the ending-intent track), so the button does not read `scene_owns_turn`. An ending the
 * server does not list shows why: its lock reason, "already sworn", or that the water will not take an oath
 * yet (before `mirror_shown`). The button goes dead once the finale has committed (`settled`). Looking stays
 * local and spends nothing.
 */
import React from "react";

import Modal from "@core/parts/Modal.jsx";
import { offerRow, overlayTurnKey, useOverlayIntents } from "@core/hooks/useOverlayIntents.js";
import { groundWords } from "../grounds.js";
import EndingGallery from "./EndingGallery.jsx";

/**
 * What to say about an ending whose story wrote it no `tease:`.
 *
 * Per TIER and not per ending, because the alternative is this file inventing
 * prose about twenty-three endings it did not author. The tease is an optional
 * authored line; when a story writes one it wins, and when it does not the
 * player still gets a sentence that is true of the tier rather than an empty
 * paragraph where prose should be.
 */
const NO_TEASE = {
  unlocked: "This one is yours to take. The water is quite calm about it.",
  locked: "The shape is there. What it becomes is still being decided.",
  silhouette: "An outline, and nothing behind it that you can reach from here.",
};

const WAITING = "Waiting for the turn to finish.";

export default function GalleryOverlay({ state, sessionId, busy, onAct, onClose }) {
  const { offer } = useOverlayIntents(sessionId, overlayTurnKey(state));
  const finale = state?.world?.endings || {};
  const rows = finale.gallery || [];

  // snake_case on the wire, camelCase in the component. Mapped in ONE place,
  // and `tests/test_ui_contract.py` asserts this map covers exactly the keys
  // the server ships -- the same guard that caught EpilogueCard reading five
  // field names the server had never sent.
  const listed = offer?.actions?.swear || [];
  const sworn = finale.intent && finale.intent !== "none" ? finale.intent : "";
  const oathOpen = listed.length > 0;
  // `NONE` (core's hook, before the first answer) has no verbs at all; every real answer carries all of them.
  const loaded = Object.keys(offer?.actions || {}).length > 0;
  // No reason is given for a pair the list has not answered yet, or while a turn runs: a false one is worse.
  const waiting = busy || !loaded;

  const endings = rows.map((row) => {
    const swearable = Boolean(offerRow(offer, "swear", row.id)) && !finale.settled && !busy;
    let swearWhy = "";
    if (!swearable) {
      if (finale.settled) swearWhy = "";
      else if (row.id === sworn) swearWhy = "Already sworn.";
      else if (waiting) swearWhy = WAITING;
      else if (!oathOpen && !sworn && finale.forced) swearWhy = "Nothing can be sworn toward now.";
      else if (!oathOpen && !sworn) swearWhy = "The water will not take an oath yet.";
      else swearWhy = row.lock_reason ? "" : "Not on offer now.";
    }
    return {
      id: row.id,
      title: row.title,
      tier: row.tier,
      tease: row.tease || NO_TEASE[row.tier] || "",
      lockReason: row.lock_reason,
      gate: row.gate,
      closeness: row.closeness,
      // Where it is taken, named for a row the player has reached (spec 8.5); the plugin's own table.
      ground: row.tier === "unlocked" ? groundWords(row.id) : "",
      swearable,
      swearWhy,
    };
  });

  /**
   * Whether every door but the fail-forward is genuinely SHUT.
   *
   * Not `finale.forced`, and the difference is a sentence that was wrong on
   * day one. `forced` means the eligible set is the fail-forward alone, which
   * on the first morning of a ten-day story is simply true and unremarkable --
   * twenty-two endings were sitting there "still open" under a line saying
   * only one door was. What the warning is actually about is every other
   * ending having become UNREACHABLE, which is the tier, not the set.
   */
  const shut =
    Boolean(finale.forced) &&
    rows.length > 1 &&
    rows.every((row) => row.tier !== "locked");

  const swear = (id) => {
    const row = endings.find((e) => e.id === id);
    if (!row?.swearable) return;
    onAct?.({ action: "swear", target: id, label: `Swear: ${row.title || id}` });
    onClose?.();
  };

  return (
    <Modal title="The mirror pool" onClose={onClose} wide>
      {rows.length === 0 ? (
        <p className="overlay__empty">
          The water has nothing to show yet.
        </p>
      ) : (
        <>
          <EndingGallery
            endings={endings}
            // Committed is committed. `settled` is the server's answer, not a
            // day number the client guessed at.
            canSwear={!finale.settled}
            onSwear={swear}
            // Looking is free and already local: the component opens its own
            // inspect panel, and spending a turn on it would make the honest
            // move the expensive one.
            onLook={undefined}
          />
          {loaded && !busy && !oathOpen && !sworn && !finale.settled && !finale.forced && (
            <p className="gallery__forced">
              Looking costs nothing, but the water will not take an oath yet.
            </p>
          )}
          {shut && (
            <p className="gallery__forced">
              Every other door is shut. What is left is the one that is always
              left, and it is a real ending — that is not the water being
              unkind, it is the water being accurate.
            </p>
          )}
        </>
      )}
    </Modal>
  );
}
