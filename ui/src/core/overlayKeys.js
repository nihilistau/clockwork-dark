/**
 * Core's own overlays (the map, the clue board) are appended after a story's, and a story's key outranks
 * a core one: a core entry whose key a declared overlay already claims is built WITHOUT a key, so the
 * Menu's keymap, the footer's "(K)" title and React's keys never list a shortcut the entry no longer owns.
 * A story that declares its own `map` or `clues` id replaces core's entry outright.
 */
export function withCoreOverlays(declared, core) {
  const claimed = new Set(declared.map((entry) => entry.key?.toLowerCase()).filter(Boolean));
  const own = new Set(declared.map((entry) => entry.id));
  const added = core
    .filter((entry) => !own.has(entry.id))
    .map((entry) => (entry.key && claimed.has(entry.key.toLowerCase()) ? { ...entry, key: undefined } : entry));
  return added.length ? [...declared, ...added] : declared;
}

/** The effective key -> overlay id map: the first entry to name a key owns it. */
export function overlayKeyMap(overlays) {
  const map = {};
  for (const entry of overlays) {
    const key = entry.key?.toLowerCase();
    if (key && !map[key]) map[key] = entry.id;
  }
  return map;
}
