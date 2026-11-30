# Changelog — THE LONG CON

What changed in **THE LONG CON**'s own content: everything under
`games/the-long-con/`, plus the story-specific pieces that live elsewhere (its
UI plugin in `ui/src/stories/the-long-con/`). Engine changes, and each release
as a whole, are in the [root CHANGELOG](../../CHANGELOG.md). Version numbers
are the repo's releases, and a release is listed here only if it changed this
story. The root file is authoritative from 0.4.0; for anything earlier,
`git log -- games/the-long-con` is the authority.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.26.0] — 2026-11-30

### Changed

- The no-session map no longer names the drying room, a secret place, nor the road to it (v0.26.0 T9; no local-mode recording moves for this story).

## [0.24.0] — 2026-10-27

### Added

- Cards, chips and coin sound palette (v0.24.0 T10, spec 9.5): the story declares `paths.sounds` (`games/the-long-con/data/sounds/sounds.yaml`), reusing the engine's CC0 Kenney files by `engine:` with a synthesised fallback for each; the palette is in the README's Sounds table. It declares no story event of its own; its overhaul adds them.

## [0.21.0] — 2026-10-07

### Changed

- `--text-danger` lifted to #d16355 (was #b6564a): it measured 3.56:1 on
  the card surface, under WCAG's 4.5:1 (`ui/tests/contrast.test.js`,
  v0.21.0).
- Rolls are now shown: core's roll card (v0.21.0) draws each check's roll
  in the top-right corner of the scene and the log, never over the choices
  or the compose box, for six seconds or until the next turn -- skill, die,
  modifiers (with the dice-breakdown preference), total against the bar and
  the degree.
- The negotiation panel is an engine panel in the shelf now, bounded with
  the rest of the current move (`--shelf-max`) instead of growing the main
  column; its heading is an `<h2>` and its toggle a 44px target.

### Fixed

- The empty left column is gone at desktop widths (this story has no
  companion column), and the roll card says its degree in words (v0.21.0
  final fix wave).

- The road to Vance & Vance, Investigations shows its cost alone on its
  choice chip ("-> 1h"), no longer "-> Investigations, 1h": the engine read
  the comma in the agency's name as the end of the name.

## [0.20.0] — 2026-10-06

- `saves:` removed from `game.yaml`; the engine owns where saves go (`storage.root`, v0.20.0), and runs still land in `data/saves/the-long-con/`. No content change.

## [0.16.0] — 2026-09-27

### Fixed

- **A run opens on this story's own first arc**, `the_case` (`default:
  true` in `data/quests/arcs.yaml`), not on the flagship's `quiet_life`,
  which the journal carried for the whole run before (an engine fix,
  `quests.seed_default_arcs`; root CHANGELOG). A save from before still
  loads, and its journal lists only this story's arcs.

## [0.15.1] — 2026-09-26

### Added

- **This CHANGELOG**, linked from the story's README.

### Changed

- **README audit.** The drying room is revealed when the case reaches its
  stage, not when you first stand in it (since 0.13.0); the README also names
  the three ending classes, the veiled meters, the UI plugin and the story's
  test rows, and says plainly that it declares no art paths.

## [0.13.0] — 2026-09-25

### Fixed

- **The drying room was offered before the case sent anyone there.** Travel
  built its options from the raw graph, so the first visit to Harbour Road
  offered the secret room three stages early. It now stays off the map and out
  of travel until the case reaches `the_cold_room`, through the room's own
  `known_when:` in `data/world/locations.yaml`.
- **A save already on the cold-room stage can finish the case.** The reveal is
  derived from the quest's stage rather than stored, so a save made before the
  reveal existed knows the room with nothing to migrate.

## [0.9.0] — 2026-09-23

### Fixed

- **A critical success could never be rolled.** `data/rules/skills.yaml`
  kept the graph template's `crit_success` margin of 10; the best build here
  makes 21 on a natural 20 against the 23 a `standard` check needed. The
  margin is 6, the flagship's number.

## [0.8.1] — 2026-09-23

### Changed

- The canon-skill comment in `data/rules/skills.yaml` cites `AGENTS.md`.

## [0.8.0] — 2026-09-23

### Changed

- **Money reads in dollars:** `currency_format: "${n}"` in
  `data/tables/trade.yaml`.

### Fixed

- **Nobody was ever present.** Presence came only from procgen, which this
  story does not run; it comes from the schedules now (an engine fix), so the
  narrator knows who is in the room and gossip has somebody to spread through.

## [0.7.1] — 2026-09-23

### Changed

- **The city stopped selling mushrooms as cigarettes.** The items and tables
  were the graph template's under noir display names in a `name:` key that
  nothing reads, so a 1940s fence offered "Hedge Berries". The goods are now
  levers: cigarettes handed round (`heat -4`), bonded rye left on a desk
  (`standing +6`) and somebody else's press pass (`standing +5`, `heat +7`,
  once a day), the counterplay
  to a case whose every stage adds heat and spends standing.
- **Work is work this city has:** nights on the weighbridge and the door at
  the Cadenza, instead of a mill that does not exist here. The weighbridge
  pays partly in cigarettes, so the item carries the effect.

### Fixed

- **The only vendor profile described a man who is not in the city.**
  `trade.yaml` declared `npc_miller`, while Georgie Pell, who has stock and
  keeps the harbour road from 18:00, had no profile. Pell has one now, and two
  tests hold the seam.

### Removed

- `data/tables/forage.yaml`: leaf litter and hedge berries in a story with no
  ground to forage on and no hunger to feed.

## [0.5.1] — 2026-09-20

### Fixed

- `game.yaml`'s `governance.directives` no longer names an interceptor
  removed in 0.3.0, which logged an "Unknown interceptor" warning on every
  governance build.

## [0.5.0] — 2026-09-20

### Changed

- **The frame can be felt filling.** An engine change puts `the_frame`'s
  label ("How this ends up being your fault") and band into the GM prompt, so
  the interview no longer arrives out of a clear sky.

## [0.4.0] — 2026-09-20

### Added

- **Its own ledger and theme** in the UI plugin
  (`ui/src/stories/the-long-con/`), instead of the graph template's right
  column.
