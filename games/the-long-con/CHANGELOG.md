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

## [0.29.0] — 2026-12-08

- **The manifest's version is 0.2.0** (v0.29.0 T17, sanction S35): `game.yaml` `version` moves from 0.1.0 because the story's content moved; the local-mode golden's catalogue row moves by that one key.

### Deferred

- **T15 (the 27-plate art pack on Forge Neo) and T16 (live play with a model) were deferred by the owner on 2026-12-08, and T16b, their review, was skipped with them; THE LONG CON ships no plates and no model has narrated it.**

### Added

- The living city (v0.29.0 T2, spec §5.6): `data/rules/survival.yaml`, no hunger (`per_hour: 0`, `max: 0`: an older save's hunger falls to 0 on its first hour) and two rests, the office's cot (`sleep_bed`, 8 h, stamina full, hp up to 20, falling back to the short rest elsewhere) and `rest_short` (2 h, stamina +20) offered everywhere; rest is never gated.
- The roads bite (spec §5.7): `data/encounters/rules.yaml` (the `trigger:` block, scene shape and degree fallback) and four new road rows beside the car, `the_bulls_want_a_word`, `sarns_doorman`, `a_newsboy_with_your_name` and `the_rain_on_the_hill`; the car now fires on every edge touching the harbour road once heat is 30 or the manifest is seen. `tests/test_long_con_doors.py`.
- The manifest's new paths (v0.29.0 T3, sanction S34), each with its file: `data/rules/threads.yaml` (the book: tags `Debt` and `Favour`, the overlay's verbs, no cutters; the four templates land in T4), `data/rules/challenge_bounds.yaml` (an authored beat may move gold by 50 and the frame by 2; heat keeps the schema's 17), `data/world/schedules.yaml` (the inquest, a fire-once event from day 15) and `data/scenes/z9_the_inquest.yaml` (`Z9_the_inquest`, the backstop: the coroner's ruling locks `carrying_it`, dealt only to a run no ending has locked), and the art paths: `data/art/subjects.yaml` (27 subjects briefed: the eight places, the six people, six ending plates by `gallery_key`, seven items, the lamp and the coat among them), an empty `data/art/manifest.yaml`, `data/art/plates/` and `data/art/MISSING-PLATES.md`.
- The book (v0.29.0 T4, spec §5.5): `data/rules/threads.yaml`'s four templates, each sealed only by its card (`requires: {max_day: -1}`, so neither the narrator's `bargain` nor the book strikes one first), none cuttable: `the_retainer` (Debt, Delphine: gold +50 at the seal, due in 7 days, settled with her in the room and `nf_saw_the_manifest` for gold +50 and `reported_to_her`, broken for standing -6), `farrows_folder` (Favour, Farrow: no due day, never settled), `sarns_marker` (Debt, Sarn: gold +40 at the seal, due in 5 days, never settled, broken for heat +15 and the frame +1) and `sonias_tab` (Favour, Sonia: no due day, settled with her there and $15 in hand, gold -15 and standing +4). `reported_to_her` joins the canon dictionary.
- The case carried by cards, Acts I-II (v0.29.0 T5, spec §4.4): ten one-card decks in `data/scenes/`, each deck's `when:` its card's whole condition (place, person by `npc_here`, the case's stage) and each `repeatable: true`, so a "Not yet" or a failed check is dealt again on the next visit in its person's hours. `O1_the_retainer` (the office or Club Mirado, Delphine: the retainer sealed and `nf_took_the_case`), `L1_the_morgue` (The Ledger, Farrow: Farrow's folder, somebody else's press pass, or a lore check), `C1_who_dresses_a_man` (the Cadenza, Sonia: a favour on her tab, the bonded rye, or a laugh), `H1_pells_price` (the harbour, Pell: $15 for the carbon, offered with $15 in hand) and `H2_over_sarns_shoulder` (the harbour, Sarn: a stealth check), `S1_sarns_table` (Club Mirado, Sarn, the manifest seen: Sarn's marker), `D2_the_hyphen` (Hillcrest or Club Mirado, Delphine, the obituary read: a persuasion check for `nf_hyphen_named`; the retainer is not needed), `D3_the_report` (the office or Club Mirado, Delphine, the retainer live and the manifest seen: the retainer settled, as the book's Settle settles it), `C2_an_alibi` (the Cadenza, Sonia, the frame at 2 or more: standing -6, the frame -1, `sonias_alibi`) and `R1_the_third_drawer` (the Ninth, Ruse, standing 50 or more: standing -4, `nf_brothers_file` and a ledger fact). Each beat prices its answer in heat and standing. `nf_took_the_case`, `nf_hyphen_named`, `sonias_alibi` and `nf_brothers_file` join the canon dictionary.
- The roads up to Hillcrest are gated (spec §3.4, `data/world/locations.yaml`): from Club Mirado and from the harbour road, closed ("The gates up here open for cars, not for men on foot, and nobody at the top of the hill is expecting you.") until the retainer is taken; the roads down are open.
- The cold room and the interview (v0.29.0 T6, spec §4.4, §5.4): `data/scenes/d1_the_cold_room.yaml` (`D1_the_cold_room`, dealt in the drying room at `the_cold_room`: heat +16, standing -6, the dry coat and `nf_opened_the_cold_room`, which closes the case), and the interview as five one-shot decks dealt in order by their flags: `the_interview` (`TI_01_the_small_room`), `ti_02_what_you_give_him` (`TI_02`'s three beats kept, each now bringing the frame down on a pass, and two new: `TI_02_the_coat`, the frame -2, and `TI_02_where_you_were`, heat -6, with the cold room opened), `ti_03_the_statement` (`sign_it`, while the frame holds), `ti_04_he_lets_you_out` (`the_door_opens`: the frame -1 and `ruse_let_you_walk`, when it does not) and `ar1_the_car_is_parked` (`get_in`, forced when the frame fills again after he let you walk). `clock_beat_frame_full`, `ti_small_room_done`, `ti_answered` and `ruse_let_you_walk` join the canon dictionary.
- The frame fills from play (`data/rules/clocks.yaml`, spec §5.4): two rules, `frame_from_burning` (heat 75) and `frame_from_her_brother` (`reported_to_her`), beside the three kept; the beat `frame_full_again` (at the top, after `ruse_let_you_walk`) forces `ar1_the_car_is_parked`. A failed `H2` or `D2` and the car's failure write the frame +1 directly; the car's failure also takes the weighbridge carbon ("what is in your inside pocket").
- The drying room's road from the harbour is gated (`data/world/locations.yaml`): closed without the hand lamp ("Down there you take a light or you do not go down."); the way back up is open.
- Six endings at eight doors (v0.29.0 T7, spec §4.1-§4.3, §4.7): three new endings in `data/rules/endings.yaml`, `fourth_page` (Farrow's folder, the coat or the carbon, heat 60 or less, standing 20 or more), `sarns_arithmetic` (Sarn's marker live, the carbon held) and `the_second_envelope` (the report made, the coat held, standing 34 or less), beside `clean_hands`, `the_frame_holds` and `carrying_it`; each locked by name at its own door. Four menu doors, each `repeatable: true` beside "Not yet", dealt once the case is closed where their person is, the door beat and the deck both reading the ending's eligibility: `x1_a_public_corridor` (the precinct, Ruse: `clean_hands`), `x2_the_fourth_page` (The Ledger, Farrow: `fourth_page`), `x3_sarns_arithmetic` (Club Mirado, Sarn: `sarns_arithmetic`) and `x4_the_second_envelope` (Hillcrest, Delphine: `the_second_envelope`), each door beat writing a ledger fact naming who holds the truth. `TI_03`'s `sign_it` and `AR1`'s `get_in` lock `the_frame_holds` (doors 5 and 6), and `z1_the_drawer_that_locks` (the office, the case closed with neither the coat nor the carbon held) locks `carrying_it` (door 7) beside the inquest (door 8). Every clause carries an id and a `lock_reasons` sentence, every ending a `tease:` that names its shape and never its gate, and every Seal writes `ending_gallery_unlocked`. The three new endings' Speak, Act and Seal beats and two epilogue cards each (`data/epilogues/`), and three epilogue rows with their gallery keys (`the_fourth_page`, `gold_leaf_arithmetic`, `hillcrest_gloves`). `the_case_closed` and `ending_gallery_unlocked` join the canon dictionary.
- The prompt and the codex say what runs (v0.29.0 T12, spec §3.4, §3.6): `prompts/storyteller.md` gives each of the six scheduled people both their hours and where they can be found (Pell to 04:00, Ruse to 18:00, Farrow to 19:00; Sarn's harbour watch 16:00 to 20:00; corrected at v0.29.0 T14 to every hour a card deals: Sonia 13:00 to 05:00, Sarn's table 20:00 to 05:00, Delphine at the office to 17:00, at Club Mirado to 21:00 and in Hillcrest 21:00 to 02:00 and 10:00 to 14:00), a "where it ends" paragraph (the Ninth, the Ledger, Club Mirado, Hillcrest, the parked car, the drawer, the inquest; nothing about the truth) and "Offer 2-4, each a genuinely different intention, each under 12 words."; the opening's choice (c) reads "Stay in the chair and hear her out" (still no intent); `data/rules/spoilers.yaml`'s template mill-pond row is replaced by the drying room (`term: "the drying room"`, `instead: "a room under the bonded warehouse"`, `location: the_drying_room`). (Corrected at v0.29.0 T14: the row masks prompt regions wrapped in `mark_spoiler` and the client's role and activity lines (`engine/scenes/default_api.py::_gated`), none of which names the room, and never what the model writes, docs/GOVERNANCE.md's "static spoiler table's narration half" row; so it is forward data, and the prompt's NEVER line is the whole instruction.)
- Counterfactual echoes (v0.29.0 T10, spec §5.9): `data/epilogues/epilogue_index.yaml` gains a `counterfactuals:` block (`horizon_days: 1`, `max_alternatives: 2`, `max_shown: 2`) with three lines in the story's register ("Another door was still open." -- corrected at v0.29.0 T14 from "Another door was a day away.", which the one-day horizon does not measure --, "You took the near door.", and the money that would have gone to another pair of hands), and `render_order` gains `counterfactuals` after `echoes`. At a door the engine projects the beat taken and the beat not taken a day ahead and keeps the two that differed most; measured on the pinned seeds, Clean Hands' and the Fourth Page's doors each keep a line. T9 measured a line in 100% of the drifter's runs (the band was 30%), so the block stays.
- Two items (`data/items/goods.yaml`): `hand_lamp` ("A Hand Lamp", value 6), on Pell's counter at $8 (`data/economy.yaml`), and `the_dry_coat` ("A Dry Coat", evidence, value 0). The goods header says what money is for now.
- The book, the stage and the ending plate (v0.29.0 T11, spec §7, §8; `ui/src/stories/the-long-con/`): the book overlay (`parts/BookOverlay.jsx`, key `b`, gated on `state.world?.inventory`): Pockets (Use), the counter (Buy and Sell priced in `$`, when a vendor is there) and Owed (each live thread's terms, due day and Settle where the server lists it, its reason where not; Farrow's folder and Sarn's marker carry no button), every press an `{action, target, label}` intent, every button held with the engine's refusal while a card or an encounter owns the turn; `EndingArt` (the `gallery` plate for the epilogue's key, the door's frosted glass until one is painted, the key never printed); `defaultStage: true` (core's scene plate, so the roll card lies over the stage); the Ledger's case line ("The case: the harbour") under the frame; and the story's one sound event, `con.frame`, played when the frame's band rises (`data/sounds/sounds.yaml`, bound to the card slide; never when the meter first appears). Owed names each holder as the cast is named. The layout check's one advisory, recorded and not a failure: the encounter run at 1366x768 reports `logStarved` (the log 127px against the shelf; `--log-min` is not changed). The car's encounter run is NOT built: the car needs heat 30 or the manifest read, which a no-model walk cannot reach, so the `encounter` run is the night doorman's scene (`tests/test_screenshot_runs.py` pins it, the `card` run's `O1` and the `closed` run's refused Hillcrest road).

### Changed

- The case's first three stages (`check_the_morgue`, `ask_the_bar`, `the_harbour`) are carried by the cards (v0.29.0 T5, spec §4.5): they list no `narrative_flags`, so the narrator can no longer raise their flags, and their heat and standing moved onto the beats (today's +8; +10 and -8; +14 and -10 become each answer's own price). `the_harbour` keeps one effect, standing -4, paid whichever harbour card answered it: `H1`'s `pay_him` writes four effects, an outcome's limit. `complete_when` is unchanged.
- The interview, rewritten (v0.29.0 T6, spec §4.4, §14): `the_interview` keys on `clock_beat_frame_full` (the flag written when the frame fills), not on `being_looked_at` (written at 2), so it is never dealt at half a frame; it holds one card, `TI_01_the_small_room`, restaged in the back of the Ninth's car parked outside the laundry, with a third beat, `TI_01_he_waits` (`ti_small_room_done`); `TI_02_what_you_give_him` moved to its own deck with every beat id kept (`TI_02_nothing` is now a nerve check). `frame_full` takes standing -6 (was -10) and no longer resets the frame: `the_frame_holds` reads a full frame, and the interview's answers bring it down.
- The case's last stage, `the_cold_room`, is carried by `D1`: it lists no `narrative_flags` and pays no heat +25 and standing -12 on completion (the card's heat +16 and standing -6 are its price). `complete_when` is unchanged.
- The manifest (`game.yaml`, v0.29.0 T3): a run opens at 15:00 with Delphine in the client chair (`entry.start_hour: 15`); the city moves only on the detective's hours (`world.tick_hours` and `tick_max_hours` 0.0); Georgie Pell is listed on the barter screen (`trade.scheduled_vendors`); the people strip on the stage, the encounter panel and the roll card are declared (`ui.panels`). Every comment says what is true: no crossroads, no wood, no borrowed skin, and the "ships none of" list names what is still absent.
- Closing the case ends nothing (v0.29.0 T7, spec §4.5): the quest's `on_complete` loses its id-less `ending_lock` and its `ending_module` and keeps `the_case_closed` and its ledger fact, so `D1` opens the doors instead of handing the run to the highest-scoring class. No ending is decided by a score; `score:` rows stay for the closeness band.
- `the_frame_holds` reads a full frame (4, was 3: the frame no longer resets) and the cold room opened (`inside`: "Nobody can put you in a room you have never been in."), so a frame filled before the cold room goes to `TI_04` and the case goes on.
- The kept endings' prose agrees with their doors (spec §4.7): `clean_hands` is spoken to Ruse in a public corridor (the Ledger is `fourth_page`'s now) and its Seal names neither the coat nor the carbon; `the_frame_holds`' Speak is in the back of the Ninth's car, where the interview is held; `carrying_it`'s Act puts no manifest in the drawer (the drawer deals only with no carbon held). `clean_hands`' first epilogue card moves to `fourth_page` and is rewritten for the corridor. Every `echo_speaker` names a real person (`npc_ruse` for `clean_hands`; `npc_bette` did not exist); no engine code reads the key.
- The gumshoe's grit and the fixer's presence 12 (and craft 10), so each signature skill rolls +2, not +1 or -4 (the gumshoe's nerve was -4: grit 1). `craft` and `survival` read as this city's skills; `torn_and_muddy` is "Soaked Through"; the economy's header says dollars; the filed watch's comment names its source (`sarns_doorman`).

### Fixed

- The whole-branch review (v0.29.0 T14): the prompt's NEVER line no longer says the engine rewrites the drying room's name (`data/rules/spoilers.yaml`'s row masks prompt regions wrapped in `mark_spoiler` and the client's role and activity lines, none of which names the room, and never the narration; its header says so); the cast's hours in `prompts/storyteller.md` and the README's table are every hour a person's card deals (`data/world/npc_schedules.yaml`: Sonia's cards deal 13:00-05:00, Sarn's at Club Mirado 20:00-05:00, and his 03:00-04:00 line now has him at the back table, not upstairs out of reach); the inquest's line (`data/world/schedules.yaml`) says "today", because `Z9` is dealt on the event's first day; `sarns_arithmetic`'s `marker` reason (`data/rules/endings.yaml`) reads "Sarn has no page of yours left open in his book.", true for a marker that broke; the counterfactual closer (`data/epilogues/epilogue_index.yaml`) says "Another door was still open."; the book (`ui/src/stories/the-long-con/parts/BookOverlay.jsx`) draws Farrow's folder and Sarn's marker as instruments by their holder, not by their id; `data/rules/clocks.yaml`'s header says a rule that fires at a full frame is spent. Recorded, not changed: the car's crit carbon before the manifest (CLAUDE.md Deliberately deferred).

### Tests

- Measured (v0.29.0 T9 and its fix round 1): `scripts/simulate_case.py`, the doors harness, over every band of spec §10.2 (the root CHANGELOG's tables). No content moved: the one lever T9 kept, the cold room's heat +16 to +14, was reverted in fix round 1 because it took `clean_hands`' carbon losses out of their band. The rows it missed are CLAUDE.md's deferred rows, never widened.
- Every ending through its door (v0.29.0 T8, spec §12.1, §12.2): eight card-only walks from a new game, one for each of the eight doors (`tests/long_con_walks.py`), each locked by name in `tests/test_finales.py`, and a walk for 20 of the 21 gate clauses of the five earned endings that leaves it alone unmet, standing where its door would deal (every other part of the door's `when:` holds). The Fourth Page's `not_framed` has none: no frame writer lands at the Ledger with no hour after it, so a full frame is always met by the interview first. The case's price table, the retainer's two prices, card coverage and the bound beats' money in `tests/test_long_con_doors.py`; what each v0.28.0 save does on v0.29.0 in `tests/test_long_con_saves.py`. No content change.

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
