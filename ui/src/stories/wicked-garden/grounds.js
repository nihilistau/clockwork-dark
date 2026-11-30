/**
 * Where each ending is taken (v0.27.0 spec §8.5): ending id -> [the place its door deck is dealt at,
 * the ground in the story's words]. The mirror pool names the ground of an unlocked row from here.
 *
 * Not from `endings.yaml`: `endings.to_client` builds rows from a fixed key set, and a new key there would
 * move other stories' payloads. `tests/test_wicked_garden_doors.py` reads THIS FILE AS TEXT and holds each
 * row's place equal to the door deck that locks the ending, and its words equal to the place's name, so
 * keep one row to a line in this shape. E4e, the fail-forward, has a door on every ground (and the
 * backstop): its place is empty and its words say so.
 */
export const GROUNDS = {
  E1a: ["gate_of_briars", "the Gate of Briars"],
  E1b: ["gate_of_briars", "the Gate of Briars"],
  E1c: ["gate_of_briars", "the Gate of Briars"],
  E1d: ["gate_of_briars", "the Gate of Briars"],
  E6c: ["gate_of_briars", "the Gate of Briars"],
  E6e: ["gate_of_briars", "the Gate of Briars"],
  E2a: ["heart_grove", "the Heart Grove"],
  E2b: ["heart_grove", "the Heart Grove"],
  E2c: ["heart_grove", "the Heart Grove"],
  E3b: ["heart_grove", "the Heart Grove"],
  E5a: ["heart_grove", "the Heart Grove"],
  E5b: ["heart_grove", "the Heart Grove"],
  E3a: ["guest_house", "the Guest House of Soft Hours"],
  E3c: ["guest_house", "the Guest House of Soft Hours"],
  E4b: ["briar_deep", "Mother Briar's Deep"],
  E5c: ["briar_deep", "Mother Briar's Deep"],
  E6a: ["winter_spindle", "the Winter Spindle"],
  E4c: ["winter_spindle", "the Winter Spindle"],
  E6b: ["mirror_pools", "the Mirror Pools"],
  E4a: ["feasting_glade", "the Feasting Glade"],
  E4d: ["feasting_glade", "the Feasting Glade"],
  E6d: ["night_market", "the Night Market of Little Hungers"],
  E4e: ["", "wherever the Garden keeps you"],
};

/** The ground an ending is taken at, in words ("the Gate of Briars"), or "" for an id the table lacks. */
export function groundWords(id) {
  const row = GROUNDS[id];
  return row ? row[1] : "";
}
