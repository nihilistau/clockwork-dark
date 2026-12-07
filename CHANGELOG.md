# Changelog

All notable changes to The Clockwork Dark.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and
this project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html) —
loosely, since nothing imports this as a library. A MINOR bump is a release the
player or the author would notice; a PATCH is repair.

**Entries before 0.4.0 were written after the fact**, from the commits
themselves. Nothing was kept at the time, so they are shorter and less certain
than what follows. `git log` is the authority for anything before 0.4.0; this
file is the authority from 0.4.0 on.

## [Unreleased]

## [0.29.0] — 2026-12-08

### Deferred

- **T15 (the 27-plate art pack on Forge Neo) and T16 (live play with a model) were deferred by the owner on 2026-12-08, and T16b, their review, was skipped with them; THE LONG CON ships no plates and no model has narrated it.** The release run and the release itself follow.

### Added

- **`entry.start_hour`, a story's start hour (v0.29.0 T1, E1; spec §6.1, §12.3).** A manifest may declare `entry.start_hour`, an int 0-23: a new run is born at that hour of day 1 (`GameManifest.start_hour`, `registry.entry_start_hour()`, read by `engine/game/procgen.py::_story_start` as GameState's `world_clock_hours` keyword, as READ RECEIPTS' `creation.yaml` hour has been since v0.22.0). A birth, not a passage of time: no hunger accrues, no clock fires, no event rolls, and a save keeps its own clock. `StoryValidator.check_start_hour` (run after `check_opening`) reports an ERROR on anything but an int 0-23 (a bool, a string or a float included; read as undeclared) and on the key beside `paths.social`, whose `creation.yaml` hour stays that story's start. No story declares it yet (`tests/test_flagship_overhaul_isolation.py::test_no_other_story_declares_a_start_hour`), so every turn, save and golden is unchanged and every other story's new-game hour is v0.28.0's. docs/AUTHORING.md §2.4. `tests/test_start_hour.py`.
- **THE LONG CON's doors harness, `scripts/simulate_case.py` (v0.29.0 T9, spec §10.1; rule 10).** It plays the real story the way a player does: one deck dealt a turn (`director.ensure_scene`), every card answered through `director.resolve`, every other move through `execute_intent` (the book's `buy` and `use` as overlay presses), the gated roads walked through the travel intent (a refusal counted by its clause, a road closed by an item opened by buying it), quests evaluated around each deal. Nine policies: one per ending (each preferring its ending's writers, `WRITERS`, and answering every other card by the beat that moves its ending's clauses most, `aims`/`help_score`, uniform among ties), each with its archetype (the fixer for `clean_hands`, `the_second_envelope` and `sarns_arithmetic`; the gumshoe for `fourth_page`, `the_frame_holds`, `carrying_it` and `hothead`), and `drifter`, `hothead` and `wanderer` (the drifter's and the wanderer's archetype drawn on `case.archetype.<name>`). Every draw is on `world_rng(state, "case.policy.<name>")` (rule 4). A shared living routine (the office's cot, a short rest where it stands, the weighbridge and the Cadenza's door when a purchase needs money) and v0.28.0's pursuit (the fewest hours of open road to a card's place, a wait for its person and hour, given up after 24 h). `run(policy, seed, *, cap=400)`, `report(names, seeds, *, cap, jobs=1)` (worker processes give the same report), `bands(report)` (spec §10.2's rows), `render`, `pending(state)`; CLI `--policy --seeds --seed --cap --json --jobs`. `scripts/simulate.py --game the-long-con` runs it (`--policy`, `--seeds` from `--seed`, 40 from 0; `--days` and a policy it does not play are refused naming the story), so `NO_HARNESS_YET` is empty: only `dev-story`, the test bench, is refused.

- **THE LONG CON's book, stage and ending plate (v0.29.0 T11, spec §7, §8).** The client: the book overlay (`ui/src/stories/the-long-con/parts/BookOverlay.jsx`, key `b`, gated on `state.world?.inventory`; Pockets, the counter in dollars and Owed, every press an `{action, target, label}` intent through `routeOverlayAct`), `EndingArt` (the gallery plate, the door's frosted glass until painted), `defaultStage: true`, the Ledger's case line and the `con.frame` sound event (`games/the-long-con/data/sounds/sounds.yaml`). `ui/tools/layout-check.mjs` probes the book (`OVERLAY_PROBES`), `scripts/screenshot_runs.py` gains THE LONG CON's `card`, `encounter` and `closed` runs, `dist` is rebuilt. The golden did not move (S34 carried the panels). The car's encounter run is not built (a no-model walk cannot reach heat 30), so the `encounter` run is the night doorman's; the layout check's encounter run at 1366x768 carries a `logStarved` advisory (not a failure). The CLAUDE.md row "THE LONG CON has no stage" is closed.

### Changed

- **THE LONG CON's living city and roads (v0.29.0 T2).** The story ships `survival.yaml` (no hunger, two rests) and an encounter `trigger:` block, so its validator advisory ("no leg can open an encounter") is gone: `tests/test_story_content_integrity.py::KNOWN_ADVISORIES` is empty and `tests/test_neon_city_encounters.py` holds that no shipped story is warned. `tests/test_turn_intent_per_game.py`'s stamina soft-lock test now skips for the story (it ships rest). Story detail in `games/the-long-con/CHANGELOG.md`.
- **THE LONG CON's manifest (v0.29.0 T3, sanction S34; spec §11.2).** The story declares `entry.start_hour: 15`, the wall-clock tick off (`world.tick_hours` and `world.tick_max_hours` 0.0), `trade.scheduled_vendors`, its engine panels (`ui.panels: [{id: people, region: stage}, encounter, rolls]`) and six paths, each with its file in the same commit: `threads` (the book's vocabulary and overlay verbs; the templates landed in T4), `challenge_bounds` (gold 50, the frame 2), `world_schedules` (the inquest, which forces the new backstop deck `z9_the_inquest` from day 15 on a run no ending has locked) and the three art paths (a 27-subject brief, an empty manifest, `MISSING-PLATES.md`). **The local-mode golden moves by S34 only**: THE LONG CON's `games.json` catalogue row gains those six `paths`, those three `settings` and `ui.panels` (`with_long_con_catalogue`, held by `test_the_long_con_catalogue_sanction_is_exact`); `entry.start_hour` is not in the catalogue row. `tests/test_thread_effect.py::test_no_story_without_threads_keeps_a_bargain` moves to conftest's `story_declaring_nothing` (THE LONG CON now declares threads); `tests/test_ui_panels_manifest.py` lists THE LONG CON among the stories declaring panels; `tests/test_forced_and_repeatable_decks.py` names its inquest among the shipped events that force a scene. Story detail in `games/the-long-con/CHANGELOG.md`.
- **THE LONG CON's book (v0.29.0 T4, spec §5.5).** Four thread templates, each sealed only by its card (`requires: {max_day: -1}`), with no cutter: the retainer and Sarn's marker (Debt, due in 7 and 5 days, broken for standing -6 and for heat +15 and the frame +1), Farrow's folder and Sonia's tab (Favour, no due day); two of them never settle (a ruling, spec §14). Every money hook is `{type: gold}` inside the story's bounds, so V1 reports nothing for the story. Two items, `hand_lamp` (Pell sells it at $8) and `the_dry_coat` (evidence). No engine change and no recording moves. `tests/test_long_con_doors.py`. Story detail in `games/the-long-con/CHANGELOG.md`.
- **THE LONG CON's case carried by cards, Acts I-II (v0.29.0 T5, spec §3.4, §4.4, §4.5).** Ten one-card decks (`O1`, `L1`, `C1`, `H1`, `H2`, `S1`, `D2`, `D3`, `C2`, `R1`), each `repeatable: true` and keyed to its person by `npc_here`; the first three stages lose their `narrative_flags` and their meter effects to the beats (`the_harbour` keeps standing -4, because `H1`'s `pay_him` writes an outcome's four); the two roads up to Hillcrest are gated on `nf_took_the_case`. No engine change; no golden moves (the local-mode and LM Studio goldens are unchanged, and no sanction is issued), and one recording is re-recorded, below. `tests/long_con_walks.py`, THE LONG CON's card-only walker (on `tests/neon_walks.py`'s shape; a card it was not given an answer for is answered `not_yet` where offered, so `H2` never closes the harbour while a walk waits for `H1`); `tests/test_forced_and_repeatable_decks.py::SHIPPED_REPEATABLE` lists the ten, and its `SHIPPED_WALKS` LONG CON row is re-recorded under the plan's rule for that row, with the reason beside the digest (the walk stands in the office from 15:00 with Delphine in the chair, so the repeatable `o1_the_retainer` is dealt on its first step and its first beat seals the retainer; the interview is dealt as before); `tests/test_deck_beat_when.py` names THE LONG CON among the stories with beat `when:`s; `tests/test_secret_locations.py`'s map-and-travel agreement reads the map's open roads (a closed road is drawn with its sentence and not offered). `tests/test_long_con_doors.py`. Story detail in `games/the-long-con/CHANGELOG.md`.
- **THE LONG CON's cold room, frame and interview (v0.29.0 T6, spec §3.4, §4.4, §5.4, §5.7).** Content and tests; no engine change. The frame fills from play: two rules (`frame_from_burning`, heat 75; `frame_from_her_brother`, `reported_to_her`) beside the three kept, direct writers on a failed `H2` or `D2` and on the car's failure (which also takes the weighbridge carbon), and `frame_full` no longer resets it (standing -6, was -10). The interview is five one-shot decks dealt in order by their flags: `the_interview` (`TI_01_the_small_room`, restaged in the parked car, keyed on `clock_beat_frame_full` so it is never dealt at 2 or 3 -- Revision 1, C1), `ti_02_what_you_give_him` (its beat ids kept, two added), `ti_03_the_statement`, `ti_04_he_lets_you_out` (the frame -1 as a delta, `ruse_let_you_walk`) and `ar1_the_car_is_parked`, forced by the new beat `frame_full_again`. `D1_the_cold_room` carries the last stage (it loses its narrative flag and its heat +25, standing -12), and the drying room's road needs the hand lamp. The unlucky-route walk fills the frame through `D1`. No golden moves and no sanction is issued; `tests/test_forced_and_repeatable_decks.py`'s `SHIPPED_WALKS` LONG CON row is re-recorded with the reason beside the digest (the walk now deals `the_interview`, `ti_02_what_you_give_him` and `ti_03_the_statement`). `tests/test_finales.py::test_the_long_cons_clock_can_fill_from_the_graph` now asserts a frame of 4 and the forced interview from a new game (it held the ceiling of 3, spec §1.5); `tests/test_secret_locations.py`'s LONG CON tests carry the lamp. `tests/test_long_con_doors.py`. Story detail in `games/the-long-con/CHANGELOG.md`.
- **THE LONG CON's six endings at eight doors (v0.29.0 T7, spec §4.1-§4.3, §4.5, §4.7).** Content and tests; no engine change. Three new endings (`fourth_page`, `sarns_arithmetic`, `the_second_envelope`) beside the three kept, every one locked by name at its own door: four repeatable menu doors beside "Not yet" (`x1_a_public_corridor`, `x2_the_fourth_page`, `x3_sarns_arithmetic`, `x4_the_second_envelope`, each dealt where its person is once the case is closed, the door beat and the deck reading the ending's eligibility), `TI_03`'s `sign_it` and `AR1`'s `get_in` (`the_frame_holds`, which now reads a full frame and the cold room opened, `inside`), and the drawer `z1_the_drawer_that_locks` beside the inquest (`carrying_it`, never offered beside "Not yet"). The case's `on_complete` loses its id-less lock and module, so closing the case ends nothing and no score decides an ending (`score:` rows stay for the closeness band). Every clause has an id and a `lock_reasons` sentence, every ending a `tease:`, every Seal writes `ending_gallery_unlocked`; three epilogue rows (gallery keys `the_fourth_page`, `gold_leaf_arithmetic`, `hillcrest_gloves`) and two epilogue cards for each new ending, every `echo_speaker` a real id. No golden moves and no sanction is issued; `tests/test_forced_and_repeatable_decks.py`'s `SHIPPED_WALKS` LONG CON row is re-recorded with the reason beside the digest (its walk never opens the cold room, so `inside` keeps `the_frame_holds` shut and the interview deals `TI_04`, not `TI_03`), and `SHIPPED_REPEATABLE` lists the four menu doors. `tests/test_finales.py::test_the_long_cons_case_quest_ends_the_story` becomes `test_the_long_cons_case_closing_opens_the_doors_and_ends_nothing` (the quest's `on_complete` has `the_case_closed` and its ledger fact, and no lock or module); THE LONG CON does not join `COMPLETE_DOORS` until T8. `tests/test_long_con_doors.py`: the tables, the doors' eligibility, the drawer's state, the case closing unlocked, each menu door's "Not yet" and lock, the prose against the doors; T6's `UNTIL_T7` marker is gone, and the `TI_03` and `AR1` tests walk through `D1` and assert each locks `the_frame_holds`. Story detail in `games/the-long-con/CHANGELOG.md`.

- **THE LONG CON's prompt and codex say what runs (v0.29.0 T12, spec §3.4, §3.6).** `games/the-long-con/prompts/storyteller.md` gives each of the six scheduled people both of their hours (`data/world/npc_schedules.yaml`), a "where it ends" paragraph that names the places and the doors and never the truth, and "Offer 2-4, each a genuinely different intention, each under 12 words."; the opening's choice (c) is "Stay in the chair and hear her out"; the spoiler row for the drying room replaces the template's mill pond (corrected at v0.29.0 T14: it masks `mark_spoiler` prompt regions and the client's role and activity lines (`default_api._gated`), none of which names the room, and never the narration, docs/GOVERNANCE.md's narration-half row; forward data, not a rewrite). The LM Studio golden and the local-mode golden do not move. Story detail in `games/the-long-con/CHANGELOG.md`.

- **The docs pass (v0.29.0 T13, spec §13, §14).** `docs/GOVERNANCE.md` gains the release's NOT WIRED rows and rulings (the hunger default for a story with no `survival.yaml`, measured at T0 as hungry on day 2 and starving on day 3 in The Wicked Garden and Dev Story, put to the owner as a separate v0.29.x patch; the interview in the parked car; Ruse not placed at it; the once-only frame rules; the two threads that never settle; the carbon's sources; the ending plates `scripts/art_missing.py` lists no section for); `docs/AUTHORING.md`, `docs/DESIGN.md`, the root README and the spec's text corrections (the quick route's 44 / 27, the unlucky route's 62 / 25, the frame filled by the unlucky route plus the report, the carbon's sources) say what the branch does; CLAUDE.md's skip list, deferred rows and in-flight row follow.

- **The deck caches hold 512 (v0.29.0 C1).** `engine/content/deck.py::DECK_CACHE_SIZE` 256 to 512: THE LONG CON's 22 decks took the shipped total to 133, past half of 256, and `tests/test_deck_cache.py` holds the caches at twice the total (found by C1's `fast` run; T5 added the decks). No behaviour moves; a cache only.

### Fixed

- **v0.29.0 T14: the whole-branch review's fixes (THE LONG CON; content, docs, the book and tests, no engine change).** One Important finding: the drying-room spoiler row masks nothing a player reads (it rewrites prompt regions wrapped in `mark_spoiler` and the client's role and activity lines (`default_api._gated`), none of which names the room, and the narration half is docs/GOVERNANCE.md's NOT WIRED row), so the storyteller prompt's NEVER line no longer claims "the engine rewrites the name", and the story CHANGELOG, the spec's §5.8 and `spoilers.yaml`'s header say what the row does (each marked "corrected at v0.29.0 T14"); `tests/test_long_con_doors.py::test_the_spoiler_row_masks_only_marked_regions_and_never_the_narration` pins what the gate masks and what it does not. Nine Minor findings: the cast's hours in the prompt and the README now give every hour a person's card deals (Sonia 13:00-05:00, Sarn's table 20:00-05:00, Delphine's evening and Hillcrest hours; Sarn's 03:00-04:00 line no longer says he is out of reach), held by two tests that read `npc_sim.resolve_npc` hour by hour; the inquest's line says "today" (the event and `Z9` share day 15); `sarns_arithmetic`'s `marker` reason is true for a marker that broke ("Sarn has no page of yours left open in his book."); the book (`BookOverlay.jsx`) tells a debt paid at its holder's door by the thread's `source`, not its id's prefix (`dist` rebuilt); GOVERNANCE's counterfactuals row, the README's "a secret place", the epilogue index's header and CLAUDE.md's v0.28.0 skip list say what was measured; the frame rule spent at a full frame and the car's crit carbon are recorded (GOVERNANCE, CLAUDE.md Deliberately deferred), not changed, because T9's harness measures both. The parked minors: the counterfactual closer says "Another door was still open." (it said "a day away", which a one-day horizon does not measure), the echo row's canary must trip its own assertion, the systems-fire gate row reads the lamp's price from the counter and asserts Pell's hour, the second shift's refusal is asserted whole (refused, no hour, no wage, no carton), the `AR1` walk pins its dealing turn, S34's sanction test compares the row's `paths` whole but `sounds`, and the book's holder test reads every header. `tests/test_social_seam.py`'s LONG CON recording is re-recorded for the one lock reason. No golden moves and no sanction is issued. Story detail in `games/the-long-con/CHANGELOG.md`.

### Tests

- **v0.29.0 T9: the case measured.** `tests/test_simulate_case.py` (new, `slow`): each ending's policy on seeds 0-2 reaches its own ending as the 40-seed measurement says (`OWN_ON_THREE`: every policy 3, `clean_hands` 2), one drifter run waits for a person-keyed card, a run replays from its seed, worker processes give the same report (`process`), the item fingerprint is restored, `_strip` sets a place clause aside under `none` too, and the harness imports no `random`. `tests/test_simulate_thief.py`: THE LONG CON leaves `test_a_graph_story_with_no_harness_is_refused_truthfully` (dev-story stays), `test_the_long_con_dispatches_to_its_doors_harness` (new, neon's shape), the route's refusals parametrised over both doors harnesses, and two goldens recorded from the first green run, `case_doors.json` and `case_doors.txt` (two drifter seeds from 5). `tests/test_subprocess_sandbox.py` allows `scripts/simulate_case.py`'s one `ProcessPoolExecutor` door (`--jobs`), as it does the Garden's and NEON CITY's; `tests/tiers.py::HEAVY_UNITS` weighs `tests/test_simulate_thief.py::cli_runs` (the module's CLI runs started together, 202 s measured with the new goldens: 4 minutes). Fix round 1: `test_bands_reads_each_pooled_row_over_its_named_policies` (which policies each pooled row reads, `CARBON_ENDINGS` against endings.yaml, the frame's 60% floor) and the stream test made behavioural (every draw the harness asks for is on `case.policy.drifter` or `case.archetype.drifter`, and a run leaves the global `random` as it found it); the goldens re-recorded with `D1` at +16.
- **v0.29.0 T10: THE LONG CON's counterfactual echoes (spec §5.9, §10.0).** The story opts in (its epilogue index's `counterfactuals:` block); `tests/test_counterfactuals.py` drops `the-long-con` from `test_an_epilogue_with_no_block_has_no_key`'s parameters and gains `test_the_long_con_opts_in_and_renders_a_kept_ending_line`, and `tests/test_long_con_systems_fire.py` gains `test_counterfactual_echoes_are_kept` (a card-only walk to each of the four menu doors in a stub-narrated session, the door beat taken through `run_turn`: Clean Hands' and the Fourth Page's doors each keep a line; canary: the block removed). T9 measures the 30% band and removes the block if it misses.
- **v0.29.0 C1: the systems fire (spec §10.0).** `tests/test_long_con_systems_fire.py`, before any balance is measured (the v0.28.0 T9b lesson): one test per system a band reads, each from a new game through the engine's own calls (roads by the travel intent, hours by rest and work, cards by the director, the book by `GET /api/intents/overlay` on a session) and each run twice, live and on a temp copy of the story with that system's data switched off, where it must fail (the trigger block, the interview's `when:`, the car's failure, pay in kind, the archetypes' stats, `D3`'s beat, `trade.scheduled_vendors`, `survival.yaml`, `L1`'s person, the threads' due days, the inquest event, `tick_hours`, the roads' `requires:`). Encounters (every dangerous road a chance, a scene within 200 night legs, each of the five rows drawn on its own road); the frame (the unlucky route plus the report fills it to 4 -- `H2`'s failure, the report, the cold room, the heat -- and forces the interview on that turn, nothing at 2 or 3, a beat's direct fill forcing at the next hours spent, `TI_04` then a refill forcing `AR1` and never `TI_03`); the car taking the carbon; labour's wage and pay in kind and its once a day; the archetypes' +2; `D3` and the book's Settle; the book's `use`, `buy` and `discharge`; no hunger and the cot; all 22 decks dealt on scripted visits; the retainer and the marker breaking on their days; `Z9` forced on day 15; the clock still between actions and the 15:00 start; the Hillcrest and drying-room gates. Every degree comes from a pinned seed (seed search, never a patched roll). 26 tests, about 15 s. The counterfactual row is T10's (below).
- **v0.29.0 T8: every LONG CON ending through its door (spec §4.6, §11.1, §12.1, §12.2).** THE LONG CON joins `tests/test_finales.py`'s `COMPLETE_DOORS`: eight `ENDING_DOORS` rows (doors 1-8, six endings), each walked from a new game card-only by `tests/long_con_walks.py` (card answers, roads, rests, shifts and the book; the narrator's one write refused by the walk itself; every pass or failure a walk needs comes from its pinned seed, never a patched roll) and locked by name; and 20 `UNEARNED_DOORS` rows, one for every gate clause of the five earned endings but one, each leaving that clause alone unmet where its door would deal: the walk asserts every other part of the door deck's `when:` (place, person in, case closed, flags) holds where it ends (`long_con_walks.door_holds`), so the door refuses for the clause alone. Three `not_framed` clauses are walked, the frame's last segment landing at the door with no hour after it, before `frame_full` (a clock beat, read when hours pass) forces the interview: `D2` failing at Hillcrest (the second envelope) and at Mirado at 20:00 (Delphine's last hour, Sarn's first), and the car on the road into the precinct steps in Ruse's hours (Clean Hands). One clause is `UNFAILABLE`: `fourth_page`'s `not_framed` (`long_con_walks.UNWALKABLE`), because no frame writer lands at the Ledger with no hour after it (`D2` deals only at Mirado and Hillcrest, the car rides only the harbour roads, `H2` deals only on the harbour road, and Sarn's marker breaks near midnight, when Farrow is gone). The Frame Holds' `framed` row stands at `AR1`'s door, where the walk that never filled the frame ends (Ruse let the detective walk). `long_con_walks.check` asserts each path's writers, a wait for a person, its cards dealt and that no deck was spent with nothing dealt. `tests/test_long_con_doors.py`: the paths' registration, the case's price table through the bound beats (careful 42 / 35, quick 44 / 27, unlucky 62 / 25), the retainer's two prices (the report's frame 2, the break's standing 29), card coverage (21 of 22 by the paths and their doors; `R1` by its gate test) and money on every bound beat. `tests/test_long_con_saves.py`: what each v0.28.0 save does on v0.29.0 (the hour kept, `C1` next at the Cadenza, out of the cold room and refused back in by the `light` sentence, `carrying_it` kept with its epilogue, starving and hurt gone after an hour and a night, a frame of three that waits for its fourth). `tests/test_social_seam.py`: THE LONG CON compares against its own recording, `tests/fixtures/social_seam_payload_the_long_con_v0290.json` (under `CLOCKWORK_LONG_CON_SEAM_RECORD=1`; T2's skip is gone), which moves only `world_hour`, `time_of_day`, `hunger`, `stats` (grit), `threads` and `endings` from v0.21.1's (`test_the_long_con_recording_moves_only_its_named_blocks`). No engine change, no golden moves, no sanction.
- **v0.29.0 T0: recordings from v0.28.0.** `tests/fixtures/flagship_overhaul/v0280.json` (every story's catalogues, decks, runs, overlays, roads, encounters and quotes, plus each story's new-game hour) and `tests/fixtures/long_con_saves_v0280/` (six THE LONG CON saves built as v0.28.0 played it) are recorded from a clean worktree at a39569e, twice, byte-identical. `tests/test_flagship_overhaul_isolation.py` now compares against `v0280.json` (THE LONG CON is the story under change and is skipped; NEON CITY is compared, and its gated roads, encounter `when`s and markups leave the "no other story" checks through `BEFORE_V028`); `tests/test_long_con_saves.py` loads and plays each save; `tests/test_hunger_without_survival.py` measures whether a story with no `survival.yaml` tells its narrator the player is hungry (The Wicked Garden and Dev Story: "hungry" on day 2, "starving" on day 3, reached by the raw clock; a separate v0.29.x patch, not fixed here).

### Measured

**THE LONG CON's doors harness (v0.29.0 T9 and its fix round 1, spec §10; rule 10).** `scripts/simulate.py --game the-long-con --policy all --seeds 40 --json` (seeds 0-39, cap 400 turns; nine policies, 360 runs; `scripts/simulate_case.py --jobs 12` prints the same report). Bands written first (spec §10.2); each missed row then moved by one lever at a time in §10.3's order, each measured with the whole command and kept only if it brought a row into band and pushed none out; every row still missed is a CLAUDE.md deferred row, never a widened band. No lever is kept, so the table is the story as shipped by T8 and T10 (case-2, re-run after fix round 1; identical to T9's case-0):

| Row | Band | Measured |
|---|---|---|
| Own ending: `clean_hands`, `fourth_page`, `sarns_arithmetic`, `the_second_envelope`, `the_frame_holds` | 70%+ (the frame's 60%+) | 75%, 97.5%, 85%, 82.5%, 100% |
| Own ending: `carrying_it` (the fail-forward) | 70%+ | 67.5% (**missed**) |
| Another ending: `clean_hands` | 15% or less | 25%, all `the_frame_holds` (**missed**) |
| Another ending: `the_second_envelope` | 15% or less | 17.5%, all `the_frame_holds` (**missed**) |
| Another ending: `carrying_it` | 15% or less | 32.5%, `the_frame_holds` by the second car (**missed**) |
| Another ending: `fourth_page`, `sarns_arithmetic`, `the_frame_holds` | 15% or less | 2.5%, 15% (met at the edge: `carrying_it` 6, the drawer), 0% |
| Union: all six endings, each in 5+ runs | all 6 | 31-107 runs each |
| `drifter`: the most frequent ending | 40% or less | `sarns_arithmetic` 35% |
| `drifter`: the fail-forward; the inquest alone | 35%; 15% | 2.5%; 0% |
| `drifter`: the interview dealt | 25-65% | 32.5% |
| `hothead`: the interview dealt | 80%+ | 77.5% (**missed**, by one run) |
| `drifter`: heat at the cold room (median) | 40-70 | 48 |
| `clean_hands`: cartons used (median), both sources | 3 or less | 1 (most of its cartons are the weighbridge's pay in kind) |
| `clean_hands`: took the retainer | reported | 0% |
| Days at the lock (median) | 2-7 | 2-6 (`clean_hands` 6, `carrying_it` 6, `the_frame_holds` 4, the other three 2) |
| Turns to the lock (median) | 25-100 | `fourth_page` 22, `sarns_arithmetic` 19 (**missed**); the other four 31-81 |
| The inquest: no ending policy's run reaches day 15 | 0 runs | `carrying_it` 6 (**missed**; its own ending, the backstop door) |
| Encounters: `drifter` median a run | 1-5 | 2 |
| Encounters: the carbon lost, judged on the endings that read it (controller ruling, fix round 1) | 40% or less of runs, each | `clean_hands` 40% (met at the edge), `fourth_page` 25%, `sarns_arithmetic` 22.5%: met. Which count: `sarns_arithmetic`'s `his_page` is the carbon alone; `clean_hands`' and `fourth_page`'s `proof` is the coat or the carbon; `the_second_envelope` reads the coat only, `the_frame_holds` and `carrying_it` no evidence |
| Encounters: the carbon lost, every policy (reported) | none | the above, `the_second_envelope` 30%, `the_frame_holds` 57.5%, `carrying_it` 92.5% (its path), `drifter` 22.5%, `hothead` 32.5%, `wanderer` 82.5%; without `carrying_it` the same less its 92.5% |
| Waits: median for a person-keyed card; given up | 6 h or less; 10% or less | 0 h; 0.6% |
| Stamina at 20 or under | 10% or less of turns, every banded policy | 0.1-7.6% (`carrying_it` the most) |
| Threads: the retainer broken (drifter, of sealed); the marker | 25%; 30% | 0%; 0% |
| Card coverage | all 22 | 21: never `R1` (**missed**; standing 50 at the Ninth; the card-only walks deal it) |
| Counterfactual echoes | kept in 30%+ of `drifter` runs | 100% (every policy 100%): T10's block stays |

The levers (each over all nine policies and 40 seeds, but 3b's, screened over seeds 0-19):

| Lever (§10.3) | Aimed at | What it did | Verdict |
|---|---|---|---|
| 1, `D1`'s heat +16 -> +14 | the frame's losses (`clean_hands`, `the_second_envelope`, `carrying_it`) | `the_second_envelope` other 17.5% -> 15% (into band); but `clean_hands`' carbon 40% -> 42.5%, out of the judged carbon row (and `the_frame_holds`' 57.5% -> 70%, reported) | kept in T9; **reverted in fix round 1** with every price and walk it moved (the price table is careful 42 / 35, quick 44 / 27, unlucky 62 / 25 again) |
| 2, `clean_hands`' `quiet` 45 -> 50 (its cap) | `clean_hands` other | 25% -> 20% | reverted: no row into band |
| 3, `frame_from_heat` 55 -> 60 | the frame's losses | `clean_hands` other 20%, `carrying_it` 67.5%; nothing into band | reverted |
| 3b, the car's failure writes no frame +1 (one writer removed) | the frame's losses, the remaining misses' named cause | seeds 0-19: `carrying_it` own 75% -> 85% and other 25% -> 15% into band; but `carrying_it` days 5 -> 15, turns 74 -> 172.5 and inquest 2 -> 11, `clean_hands` and `the_frame_holds` inquest 0 -> 2 each, `drifter`'s interview 20% (band 25%) and `hothead`'s 75% out | reverted on 20 seeds, not taken to 40 |
| 4, Pell's price $15 -> $18 | turns to the lock | `fourth_page` 22, `sarns_arithmetic` 19 unmoved (both take the retainer's $50); `clean_hands`' carbon 52.5% | reverted |
| 5, `per_danger_dc` 0.03 -> 0.02 | the carbon row as T9 read it (every policy; judged by its endings it is met, so the lever was not owed) | `clean_hands` other 10% and `carrying_it` own 75% into band; but `carrying_it` days 9, turns 114, inquest 12 runs, and `drifter`'s top ending 42.5% out | reverted |
| 5, `per_danger_dc` 0.03 -> 0.025 | the same | `carrying_it` own 70% into band; `sarns_arithmetic` other 17.5%, `carrying_it` days 8 and turns 103 out | reverted |

Not moved: the car's row weight (lever 5's second half) changes nothing, the car being the only row drawn on the harbour's roads; lever 6 (`TI_02`'s chances) applies only when the interview's split misses (the drifter's 32.5% is in band; the hothead's 77.5% is the dealt rate, which `TI_02` does not decide); lever 7 (the inquest's day) would move only the fail-forward's own backstop runs. The rows still missed come from the frame refilling after `TI_04` (the car's failures, which 3b showed cannot be removed without the fail-forward's walks running to the inquest) and from the two shortest paths taking fewer than 25 turns.

The harness's choices (in its header; the first two ruled by the controller in fix round 1, as v0.28.0 T9's were):
- **The fail-forward's guarded walk.** After Ruse lets it walk it keeps heat under 70 and standing over 25 before the harbour roads, so the frame's two unfired meter rules stay unfired.
- **The walk home.** The living routine walks home when the road home would leave it at stamina 25 or under.
- **`not_yet` waits.** A card answered `not_yet` is not pursued again for 6 hours (`NOT_YET_HOURS`).
- **The answers.** The fail-forward answers `D2` `not_yet` and `C2` `ask_her_to_remember`; `clean_hands`, `fourth_page` and `the_frame_holds` answer `C2` `not_yet` (its standing price).
- **Who a pooled row reads.** The carbon row is judged on the endings that read the carbon (`CARBON_ENDINGS`), every policy reported beside it; the waits and stamina read every policy but the wanderer (`row_policies()`).

### Sanctions

Two golden sanctions were issued in v0.29.0 (no S36; `tests/test_local_mode_golden.py`):

- **S34** (T3): THE LONG CON's catalogue row in `games.json` declares six `paths` (`threads`, `challenge_bounds`, `world_schedules` and three art paths), three `settings` (`world.tick_hours` and `world.tick_max_hours` 0.0, `trade.scheduled_vendors` true) and its engine panels.
- **S35** (T17, the release): THE LONG CON's manifest `version` moves 0.1.0 -> 0.2.0 (`games/the-long-con/game.yaml`), because its content moved, as S24, S29 and S31 moved the flagship's, the Garden's and NEON CITY's. It moves its row's `version` in `games.json` and no other key or fixture (no launcher fixture prints THE LONG CON); `test_the_long_con_version_sanction_is_exact` holds it.

### Release (T17)

- **The release run** (`run_tests.py full --limit-minutes 240`, Windows, 2026-12-08): parallel phase 9786 passed, 17 skipped in 34.7 min; serial phase 520 passed, 15 skipped in 13.9 min; no failure, no `FLAKY` line. 10306 passed, 32 skipped in 48.6 minutes (v0.28.0: 10064 passed, 32 skipped in 52.3). 1009 client tests in 68 files. The heavy units: the three day-180 save-size saves 2030, 2021 and 663 s, `test_social_turn_cost.py`'s day-60 pin 772 s, `test_simulate_crossing.py`'s `three_seeds` setup 394 s. No `add to HEAVY_UNITS` advisory, so `tests/tiers.py::HEAVY_UNITS` is unchanged.
- **The layout check** passed for THE LONG CON with no change: 23 ok lines over the start, sounds, card, closed, encounter and play runs at 1366x768, 900x600, 390x844 and 844x390; one advisory (the encounter run at 1366x768, `logStarved`), recorded at T11.
- **Owner-gated tasks:** T15 (the 27-plate art pack) and T16 (live play) were deferred by the owner on 2026-12-08; T16b skipped with them.
- **Hunger (T0):** The Wicked Garden and Dev Story measure "hungry" on day 2 and "starving" on day 3 by the raw clock (`engine/game/survival.py`); the owner was told, and the fix is a separate v0.29.x patch with its own sanction.
- Versions: `pyproject.toml` and `ui/package.json` 0.29.0; THE LONG CON's manifest 0.2.0.

## [0.28.0] — 2026-12-05

### Deferred

- **T15 (the 88-plate art pack on Forge Neo) and T16 (live play with a model) were deferred by the owner on 2026-12-05, and T16b, their review, was skipped with them; NEON CITY ships no plates and no model has narrated it.** The release run and the release itself follow.

### Added

- **`trade.scheduled_vendors` (v0.28.0 T11a, sanction S33).** A config key (default `false`, `config/default.yaml`; allowlisted for a manifest's `settings:`, `engine/games/manifest.py::SETTING_ALLOWLIST`). Off, `/api/trade` and `GET /api/intents/overlay` list a place's procgen vendors, as every story has. On, `engine/scenes/default_api.py::vendor_tokens` iterates `trade.vendors_at(location, state=state)`, the scheduled vendors who trade there now, with the same `v<index>` tokens for strangers, and `trade_offer` takes a vendor's role from the schedule when procgen has no row for it. NEON CITY's vendors are scheduled NPCs, so its `game.yaml` opts in; no other story's `/api/trade` or recorded routes move (HUE & CRY's `story_routes.json` is unchanged). NEON CITY's paper and a new kit overlay press intents (the story's CHANGELOG). Core's overlay keys: a story's key outranks a core one, and a core overlay (the map, the clue board) whose key a story claims is built with no key, so the Menu's keymap and the footer never show a shortcut it no longer owns (`ui/src/core/overlayKeys.js`; NEON CITY's `k` and The Wicked Garden's `m`, whose CHANGELOG records it). `tests/test_trade_scheduled_vendors.py`.

- **NEON CITY's doors harness, `scripts/simulate_crossing.py` (v0.28.0 T9, spec §10.1; rule 10).** The story's real code through the director (one deck dealt a turn, every card answered through `director.resolve`), E1's gated roads through the travel intent, the declared weather and the count closing on the clock, the kit's and the paper's verbs with `overlay=True`, quests evaluated around each deal; seeds from 0, cap 600 turns, every policy draw on `crossing.policy.<name>`. Twelve policies: one per ending (each walks its §4.6 path as goals -- a card pursued at its place and person and waited for in two-hour rests, given up after 24 hours; a standing laboured up; heat cooled from Mira's kit; a debt settled -- and answers each card by its writers, else by the beat that moves its ending's clauses most, uniform among ties), `drifter` (a uniform target from `pending(state)` and the quest objectives that ask only to stand somewhere, uniform answers, the cheapest heat-work when Hunted), `hunted` (the heat-paying cards and beats first, the tunnels, no heat-work) and `wanderer` (uniform roads and answers, reported only). Every policy shares one living routine (eat at 60 hunger, meals stocked to three, sleep under 30 stamina, sell salvage nothing reads, work under ₵300, a medkit at a third of hp, a Debt settled when its terms can be met). Only `the_wrong_tray`'s flags are raised by hand (Plan decision 30). `--jobs` spreads the runs over worker processes, the same report either way. `scripts/simulate.py --game neon-city` dispatches to it (`NEON_SLUG`; the "no harness yet" refusal now names only THE LONG CON).

- **The parsed deck is memoised, and the deck cache holds every shipped story (v0.28.0 T8 fix round 1, review I2).** `director.due()` and `rearm()` read every deck the running story ships on each call; NEON CITY's 57 decks overflowed `engine/content/deck.py::_read_deck`'s LRU of 32, so every call re-read and re-parsed all 57 files (0 hits in 2394; `due()` 125 ms). The LRU is now `DECK_CACHE_SIZE` (256: the seven stories ship 113 decks), and `load_deck` returns a `Deck` memoised beside it, `_parsed_deck`, keyed on the file, its mtime and the bounds that clamped it (the running story's ceilings and allowed types, or the validator's `bounds_of` scope). The `Deck` is shared and read-only: nothing writes into a deck, card or beat after parsing, held by `tests/test_deck_cache.py::test_play_changes_no_parsed_deck`. Classified `warmed` (`_warm_decks`) and listed in `caches.LRU_CACHES`. Output is byte-identical for every story; a NEON CITY door walk fell from 24.9 s to 7.7 s.

- **V1: the validator reports what the bounder drops or clamps, and NEON CITY's manifest (v0.28.0 T3, spec §5.5, §6.4, §11.2; S30).** `validation.check_truncated_content` now also reports, as an ERROR, every authored effect `engine/challenges/spec.py::_clamp_effect` drops (code `bound_dropped`: one of its six drop notes, `validation.BOUND_NOTES`) or clamps (code `bound_clamped`: a ` clamped to ` note) in a deck beat, an ending module (its class's beats and, new, each `variants:` beats), a thread template or a renegotiation, an opening choice or a set-piece's challenge (`StoryValidator._bounds`); a thread's tag and cutter drops are not V1's (they read the running story). The text and effect-count cuts gain codes too (`text_cut`, `effects_cut`; their messages unchanged), and `StoryValidator._add` takes an optional `code`. The check runs inside `spec.bounds_of(ceilings, allowed)`, a context manager over one new `ContextVar` (`spec._VALIDATING`, `per_context`), built from the VALIDATED story's own `state.yaml` values and `paths.challenge_bounds` file through `spec.ceilings_for(values, bounds)` and `spec.allowed_for(values, bounds)` (the precedence `effect_ceilings`/`allowed_effect_types` always used, made pure; both read the scope first, and no turn sets it, so every turn is unchanged), so V1's answer is the same whichever story, or none, is running (the doctor and the studio validate every story while one is active). Over the seven stories it found NEON CITY's four `stat` gold hooks and `wrens_price`'s break (fixed, the story's CHANGELOG) and one other: The Wicked Garden's `hospitality_dawn` `on_break` favor -20, which the bounder has always clamped to -17, is now written as -17 (fix round 1; no run moves; the Garden's CHANGELOG). `tests/test_validate_bounds.py` keeps `KNOWN_BOUND_DEBT`, empty, subtracted by `tests/test_story_content_integrity.py` and read by `tests/test_studio.py`'s health check, for the next story V1 trips. NEON CITY's catalogue row gains `paths.decks`, `paths.challenge_bounds`, `settings."world.tick_hours"` 0.0 and `ui.panels` in one commit with the files they name: **sanction S30** (`tests/test_local_mode_golden.py`: `with_neon_catalogue`, `NEON_CATALOGUE_SANCTION`, `test_the_neon_catalogue_sanction_is_exact`), those keys and no other. `tests/test_scene_director.py`'s no-deck gate moves onto conftest's `story_declaring_nothing` (NEON CITY was the last shipped story with no decks); `tests/test_ui_panels_manifest.py` lists NEON CITY among the stories declaring panels. docs/AUTHORING.md §3.3. `tests/test_validate_bounds.py`, `tests/test_neon_city_doors.py` (new).

- **T2 fix round 1 (v0.28.0 review).** `/api/trade` quotes each `sells` row once; `trade.buy`'s receipt carries `markup` when the counter was marked up and `summarise_receipt` says so ("marked up against the buyer"); `trade.markup_problem` refuses a row with no `when`. No other story's recording moved. `tests/test_encounter_when.py`'s stream test now reaches its draws.

- **An encounter row's `when:` and a counter's markup (v0.28.0 T2, E2 and E3; spec §6.2, §6.3, §12.3).** `encounter.matches` reads `triggers.when` after every flat filter (a context-free condition; reads state, draws nothing; `row_floor` and `leg_chance` follow the eligible set from state alone). `trade.markup_for(state)` returns the first `markup:` row whose `when` holds as `{factor, label}`; a BUY quote multiplies its unit price by the factor before rounding and its receipt gains `markup: {factor, label}` only when a row applied (`default_api.trade_offer`'s `sells` rows carry the same key under the same rule); the sell side is untouched. `trade.markup_problem` and `encounter` `triggers.when` are checked by `check_tables` and `check_encounters` (ERRORs, `CONTEXT_FREE_FORBIDS`). No other story declares either (`tests/test_flagship_overhaul_isolation.py`), so every turn and golden is unchanged. NEON CITY's data (heat tiers, weather chain, half-hour roads as `minutes: 30`) is in its CHANGELOG. docs/AUTHORING.md §3.7 and §3.10. `tests/test_encounter_when.py`, `tests/test_trade_markup.py`.

- **Gated roads (v0.28.0 T1, E1; spec §6.1, §12.3).** A connection may declare `requires:` (a context-free condition, its top-level clauses optionally `id`'d), `refusals:` (`{<clause id>: sentence}`) and a `refusal:` default. One reader, `engine/game/locations.py::road_refusal(state, from_id, to_id) -> str`, answers every caller: `""` for an ungated road, a held condition or no session (a sessionless map shows no closures); otherwise the first failing `id`'d clause's sentence in authored order, else `refusal:`, else `locations.ROAD_CLOSED` ("That road is closed to you."). `intents._travel` leaves a refused road out of the enum (unsamplable), `GameEngine.move_to` refuses with the sentence (a `MoveResult` refusal that reaches the prose), a travel intent to it that the enum no longer holds (a stale choice, a resume or floor chip) is refused in the same sentence by `tool_dispatcher.execute_intent` (`intents.closed_road_refusal`; a road that does not exist keeps the generic line), `default_api._roads` gives the map's row `closed: <sentence>` (no key otherwise), and `default_state.resume_opening`'s roads skip it. It gates that direction only; a mirrored return carries no `requires`; a discovered hidden path to the far end is a way round, offered (enum, map, resume) and walked whatever the gate says, costed as the road it shortens (CLAUDE.md, Deliberately deferred). The narrator is not told a road is closed (docs/GOVERNANCE.md, NOT WIRED). `validation.check_locations` refuses `refusals:`/`refusal:` with no `requires:`, a `requires:` the context-free grammar cannot answer (`condition_problem(forbid=CONTEXT_FREE_FORBIDS)`) and a `refusals:` key naming no clause id. No shipped story declares a gate (`tests/test_flagship_overhaul_isolation.py::test_no_other_story_declares_a_gated_road`), so every turn, map and golden is unchanged. docs/AUTHORING.md §3.7. `tests/test_gated_roads.py`.

### Changed

- **Core's map draws a closed road (v0.28.0 T11b, spec §8.4).** `ui/src/core/screens/Map.jsx`: a road carrying `closed` (E1) is drawn dimmed (a dashed line, `.map__road--closed`; one line per road, dimmed when the way out of the place the map is focused on is closed, or, for a road that does not touch the focus, when every way along it is: T14 review m3) with `Toward <place name>: <sentence>` under its name in the focused place's roads, and presses nothing (`aria-disabled`). A road with no `closed` key draws as before, and no other story's payload carries the key. `scripts/screenshot_runs.py` gains a `("setup", "encounter", id, "")` step (`encounter.begin`) and NEON CITY's `encounter`, `card` and `closed` runs; `dist` rebuilt.

- **NEON CITY's nine endings, each at its own door (v0.28.0 T7, spec §4.1-§4.3, §4.7, §5.7).** `endings.yaml` is six classes with nine endings: `sign_for_it` (variants `quiet_floor`, kept, and the new `beta_city` and `standing_order`, each its patron's live commission and that faction at 40, under the class's heat 44 or under, the appointment not missed and the crew not burned), `publish_it` (`open_signal`, kept, with the render proven, and the new `house_rules`; no DeepState account), `long_quiet`, `blackout` (no patron, the Shadow zone crossed, the render proven), `walk_away` (at the lift, the pattern broken, no patron, the hall never entered) and the fail-forward `a_name_they_stopped_saying`. Every clause carries an `id` and a `lock_reasons` sentence, every ending a `tease:`, and each of the three new endings its Speak · Act · Seal (every Seal writes `ending_gallery_unlocked`), a closeness `score:`, an epilogue row (`employee_zero`, `review_desk`, `priced_by_the_query`) and two cards with an echo. The pen flags and `nf_walk_away` leave every gate: each ending is locked BY NAME at one door, and no id-less lock remains (`who_holds_the_pen` locks nothing and its choice offers the narrator no flag). The doors: `C9_the_pen` in the Core Hall, eight beats, each pen offered only while its ending is eligible and `let_it_finish` (the fail-forward) only when none is, with no `not_yet` (the hall has no road out); `L1_the_doors`' `walk_away`, its deck now dealt only while that ending is open (T6 review I1); `Z0_the_closed_counter` at Mira's counter on heat 90 or two broken `Debt` threads, a sequence card; the third knockout (`death.yaml` `terminal:` at `knockouts` 2, the respawn counting each); and `N9`, now gated on the lock itself rather than the Seal's flag (T3 review M3); `L1` and `Z0` read the lock too, so a caller playing on past a lock is dealt none of them. No card offers the fail-forward beside `not_yet`. Engine: `deck.beat_when_problems` accepts a menu card whose every beat is gated when one beat's `when:` is exactly `none:` of the others' (`_has_complement_beat`; `tests/test_deck_beat_when.py`). Recordings: `tests/test_terminal_death_ending.py`'s `neon_respawn` digest, re-recorded for the knockout the respawn counts (spec §11.2). `tests/test_neon_city_doors.py`.

- **NEON CITY's Act III on cards: the wire, the descent and the appointment (v0.28.0 T6, spec §3.4, §4.3-§4.5).** Content and tests; no engine change, no golden moved. Ten one-card decks (`G1`, `G2`, `V1`, `V2`, `B1`, `O3`, `X2`, `L1`, `AP1`, `AP2`), the Grid Point's road to the Shadow Crossing gated outbound on `wire_open`, heat under 70 and no storm, the lift's road down on the codes and `crew_committed` (each refused in its own words), `AP2` forced by the timestamp clock's `timestamp_due` beat (the story's first `forces_scene` clock beat), three quest stages freed of their narrative flags, `the_count` opening on a live Dane arrangement, and Dane's arrangement settled only by `G1`'s `four_seconds` (`dane_window_used`, T4 review m5). The story CHANGELOG has the detail. `tests/test_neon_city_doors.py` walks Act III card-only from the opened gate to the Core Hall (two crew, the window, the codes, the lift, `X2`, `AP1`, `L1`'s `not_yet`) and holds each gate; `tests/neon_walks.py` gains `Run.answer`, `Run.clear_sky` and `open_the_lift`.

- **NEON CITY's Acts I and II on cards, the undercroft and the Bunker (v0.28.0 T5, spec §3.4, §4.4, §4.5; S32).** Content and tests; no engine change. 44 one-card decks carry NEON CITY's Act I-II critical path, Mira's three cards and five patrons' commissions, each deck's `when:` its card's whole condition; eight stages a card carries lose their narrative flags; the shard is a gift sealing `grid_marker` on day 1. A secret place, the Colosseum Undercroft, replaces the Ripper Street–Grid Point road, with its road out gated on Dita's window and the sky; the DeepState Bunker is secret and its road refused above heat 40 or to a runner DeepState holds hostile. NEON CITY declares `paths.procgen_templates` (`data/procgen_templates/sprawl.yaml`: fourteen forage nodes, nothing else), so its scavenge verb is offered at all: before it no place was dealt a node (`engine/game/foraging.py::nodes_at`). S32: the local-mode golden's NEON CITY catalogue row gains that one path (`tests/test_local_mode_golden.py::test_the_neon_forage_sanction_is_exact`); a v0.27.0 NEON CITY save keeps its world and gains no node (pinned, a CLAUDE.md deferred row). `tests/neon_walks.py` is the story's card-only walker (roads by the travel intent, verbs by `execute_intent`, the kit's buy and sell through `overlay=True`, every card answer recorded with what it moved; no flag, standing, item, credit or heat by hand).

- **NEON CITY's bargains, commissions, heat's writers, ladders and three people (v0.28.0 T4, spec §3.3, §4.6, §5.3-§5.5, §5.7).** Content only; no engine change. `threads.yaml` opts into the paper (`overlay_verbs: true`), adds the `Patron` tag, keeps one cutter (`forged_id`; `paid_in_full` and `miras_word` are gone: a payment is a settlement, a cut breaks), and gives every template a strike window (`requires:`) and a settle condition (`discharge_requires:`), so no Settle is free: Collections' marker at ₵300, the Grid's favour at Mira's counter with a `grid_errand_slip` (the courier run's new in-kind pay, spent by the settlement), Dita's cut at the lift with ₵300, Dane's arrangement at the gate once `wire_open` (and struck only by a runner holding its ₵400), Wren's price at ₵1500 (DeepState +12; its seal now +5), a renegotiated Collections marker at its own price (each variant repeats its condition, as `threads.transform` drops it; half now is ₵200 plus ₵100). The Grid's marker and Wren's price can never be struck by verb or paper (`max_day: -1`): the gift and Wren's card are their only seals. Dita's and Dane's threads have no due day. Six commissions (`commission_omnicorp` ... `commission_deepstate`, tag `Patron`) each raise their faction +5 and charge its canon rivals -8, and never settle, lapse or cut. Heat is engine-written: `gm` loses `writes: [heat]`, `ghost` its `writes_with_reason: [heat]`, `heat.owners` is `[]` (NEON CITY's narrator schema loses heat as a patch target; no other story's moves; `the_line` is untouched). `state.yaml` gains the hidden `knockouts` meter (0-3; the respawn writes it, T7). Labour: the four jobs carry a faction and standing on the degrees that pay (crane +2, courier +1, bar +1 BlackMarket; data scrub +3 Ghost_Net) and four new jobs climb the corporate and archive ladders a day at a time (`plaza_courier` OmniCorp +4, `trial_subject` NeoTech +5 on `nerve`, `sweep_auxiliary` SynthSec +5 and Ghost_Net -1, `archive_shift` DeepState +3 within Wren's hours). Three canon people are placed and voiced by `gm`: Celine Dorr (OmniCorp), Dr. Ifeoma Okonkwo (NeoTech), Sgt. Odalys Bright (SynthSec). `tests/test_neon_city_doors.py`.

### Fixed

- **The whole-branch review's fixes (v0.28.0 T14; 0 Critical, 0 Important, 6 Minor).** Engine scope:
  - m1: a travel choice pressed while a dealt card, an open encounter, a set-piece or a job owns the turn is refused with "travel is not something you can do here right now." again, the reason the road is not on offer, rather than a closed road's gate sentence, which would still refuse it after the card for a reason the prose never gave. `engine/game/intents.py::closed_road_refusal` returns "" when `scene_owns_turn` (beside custody). No recording moved (the local-mode and LM Studio goldens, the social seam rows and the isolation recordings ran green unchanged); `tests/test_gated_roads.py::test_a_card_owned_turn_says_so_before_any_gate`.
  - m2: `engine/scenes/default_api.py::_quoted` is removed: its one caller, `trade_offer`'s `sells` rows, quotes through `_sells_row` since T2. `tests/test_reachability.py::test_every_private_helper_of_the_default_api_has_a_caller` holds the module's private helpers to a caller (the sweeps there walk skills and constants, not plain functions).
  - m3: core's map dimmed a road's one line when EITHER direction was closed, so at NEON CITY's Shadow Crossing the open road back to the undercroft was drawn closed beside a road list that offered it (the wire gates outbound only). `ui/src/core/screens/Map.jsx` now dims it when the way out of the focused place is closed, or, for a road that does not touch the focus, when every way along it is: what the road list beside it says. `ui/tests/neon-city-stage.test.jsx` (a one-way gate); `dist` rebuilt.
  - m5: NEON CITY's `bounty_team` lists no leg it can never be drawn on (its CHANGELOG).
  - Recorded, no code: m4, the map judges every road's gate from the player's current state, so a gate on `at_location` or `npc_here` would draw remote roads wrongly (AUTHORING's gated-road paragraph; a docs/GOVERNANCE.md NOT WIRED row naming `engine/scenes/default_api.py`); m6, spec §6.1's "refuses `requires` on an edge of a story with no graph" is vacuous (no graph, no edges) and has no code (the same two places).

- **NEON CITY's roads bite (v0.28.0 T9b).** The story declared no encounter `trigger:` block and no row a `min_chance`, so `encounter.leg_chance` was 0.0 on every road and no walk ever opened a street, wire or shadow scene, from the story's v0.1.0 to v0.28.0 T9 (spec §5.3's heat-tiered rows, and T9's Heat, Knockouts and Collections rows, presumed they fired). `games/neon-city/data/encounters/rules.yaml` (new) gives its roads a chance on locations.yaml's danger ladder (`per_danger_dc` 0.025, `time_of_day` dawn 1.0, day 0.9, dusk 1.1, night 1.3, `evil_progress_bonus` 0.0 (the story's doom rate is 0.0), `stealth_reduction_per_point` 0.01, `min_chance` 0.02, `max_chance` 0.50: a runner meets a scene on about 7% of low legs, 21% of medium, 32% of the wire and 44% of the shadow ground, measured), the flagship's `scene:` shape (a failure ends the scene; before it a scene ran its three rounds and a failure's price was paid each round) and `degree_fallback:`, and no `default_approaches` (each row carries its own three ways through). The validator warns about a table like the one NEON CITY had (`engine/games/validation.py::check_encounters`, code `no_encounter_trigger`, "no leg can open an encounter"): encounter rows with neither a `trigger:` block that can give more than 0 (`base`, `per_danger_dc` or `min_chance`) nor a row `min_chance`, or under a block whose `max_chance` is 0 or less (with no `min_chance` of its own to lift the clamp; fix round 1). THE LONG CON's one road encounter is such a table and is warned, recorded as debt (`tests/test_story_content_integrity.py::KNOWN_ADVISORIES`, a CLAUDE.md deferred row) for its overhaul; the `graph` story template gains its own `rules.yaml` so a scaffold's wood road can bite. `scripts/screenshot_runs.py`: NEON CITY's `encounter` run walks the Grid road until it deals a scene (the T11b `("setup", "encounter", ...)` step and its branch are gone). `scripts/simulate_crossing.py` counts legs and scenes by danger band and heat tier (`legs`, `encounters`, `encounter_ids`; the report's `encounters` block, and a `scenes:` line in the prose).

- **No story's turn imports `engine.social` (v0.28.0 C1).** Since v0.26.0, `engine/scenes/default_state.py::_journals` (the turn journal) and `engine/game/counterfactuals.py::capture_if_needed` imported `engine.social.saves.keeps_nothing` (and with it `engine.social.archive`) on every narrated turn of every story. `tests/test_social_seam.py`'s pin 9 compares `sys.modules` before and after a turn, so it failed only when it was the first test in its worker to reach that import: seven intermittent failures across four stories during v0.28.0's tasks, each passing alone. Both callers now read the harness store's `keeps_nothing` attribute directly; `test_a_turn_imports_no_social_module_even_from_a_cold_worker` evicts the social modules before the turn and fails on the old code for all six stories.

### Measured

**NEON CITY's doors harness (v0.28.0 T9, its fix round 1 and T9b, spec §10; rule 10).** `scripts/simulate_crossing.py --policy all --seeds 40 --json --jobs 15` (seeds 0-39, cap 600 turns; 12 policies, 480 runs). Bands written first (spec §10.2); each missed row then moved by one lever at a time in §10.3's order, screened over seeds 0-19 of every policy, and kept only if it brought a missed row into its band without moving another out. One lever is kept: the weather (lever 5, `data/world/schedules.yaml`), confirmed at 40 seeds in fix round 1 after its 20-seed screen had missed the storm-wait band by 0.2 h. **Re-measured in T9b** with the roads' encounters firing (they never had: no `trigger:` block, Fixed above): every figure below is the T9b 40-seed run (the weather kept, the encounter trigger in place), T9's in brackets where it moved.

| Row | Band | Measured |
|---|---|---|
| Each ending's policy reaches its own ending | 70%+ (`blackout`, `walk_away` 60%+) | 100% for the eight pens and the lift; the fail-forward 77.5% (T9 80%) |
| Each ending's policy locks another | 15% or less | 0% for eight; the fail-forward 20% (`long_quiet` 7, `walk_away` 1; T9 `long_quiet` 4, `blackout` 3, `house_rules` 1) (**missed**) |
| Union: all nine endings, each in 5+ runs | all 9 | all 9 (40-120 runs each) |
| `drifter`: the most frequent ending | 35% or less | the fail-forward, 57.5% (**missed**) |
| `drifter`: the fail-forward over all its doors | 35% or less | 57.5% (**missed**) |
| `drifter`: the backstop alone | 15% or less | 27.5% (T9 35%) (**missed**) |
| `drifter`: the fail-forward by door | reported | the core 12, the backstop 11, the counter 0, the knockout 0 (of 40; T9 14, 9, 0, 0) |
| Days at the lock (median) | 14-24, every ending policy | `quiet_floor` 11, `beta_city` 12, `standing_order` 13, `house_rules` 7, `open_signal` 7, `long_quiet` 6, `blackout` 6, `walk_away` 6, the fail-forward 28 (**missed**, all nine) |
| Lift reached by day 21 | 60%+ of the eight non-fail policies | 100% |
| Labour days per pen (median paying days) | within +2 of §4.6 (4, 4, 4, 1, 1, 4 or 2), read as no more than 2 over: the band guards against a long ladder, so fewer days (`archive_shift` 0) count as met | `plaza_courier` 4, `trial_subject` 4, `sweep_auxiliary` 4, the house's cranes and packages 2 (a bar shift 1 more), `data_scrub` 1, `archive_shift` 0 |
| Waits: median for a person-keyed card | 6 h or less | 6.0 h over the eleven banded policies (3337 waits; T9 6.2 h, missed): the eight path policies 8.0-8.2 h each, `drifter` and the fail-forward 0 h, `hunted` 2.0 h (met) |
| Waits: pursuits given up past 24 h | 10% or less | 0% |
| Heat: `drifter` days at Hunted or above | 10-35% | 0% (heat's day-end tiers: clean 45%, noticed 51%, wanted 3%; median peak 41, T9 31.5; 2 of 40 drifter runs touch heat 70 within a day) (**missed**) |
| Heat: `drifter` runs reaching Burned | 15% or less | 0% |
| Heat: `hunted` reaches Hunted | 80%+ | 12.5% (median peak 46; T9 10%, 38.5) (**missed**) |
| The wire: `hunted`'s crossings by the undercroft | 50%+ | 83 of 83 (100%; T9 92%) |
| Knockouts: `drifter` mean; terminal | 1.0 or less; 5% or less | 0.0; 0% (only `wanderer` is knocked down: 0.05 a run, two of its 40 runs, no terminal death) |
| Collections: `drifter`'s marker sealed; broken of those | 20-60%; 30% or less | 0% (no drifter's purse falls to Collections' ₵80-150 floor; `wanderer` seals it in 7.5%); none (**missed**) |
| Threads broken unpaid: `ditas_cut`, `danes_arrangement`; `grid_marker` | 0; 25% or less of runs | 0, 0; 1.5% of all runs (the fail-forward's 7.5% the most) |
| Storms: at least one storm | 50%+ of runs | 54.4% of all runs (the path policies 22.5-65%, the four longer-lived 77.5-92.5%) |
| Storms: median wait; blocked past day 25 | 1 day or less; none | 24.2 h (T9 23.9 h, met): a storm lasts its declared day, waited out in two-hour rests, so the median sits on the day's edge and the scenes' extra hours tip it over (**missed**, by 0.2 h); none blocked |
| Turns to the lock (median) | 180-400, ending policies | `quiet_floor` 180.5, `beta_city` 181, `standing_order` 205.5 and the fail-forward 375 in band (T9: two); the five that miss 119-146.5 (`open_signal` 146.5, `long_quiet` 137, `house_rules` 131.5, `blackout` 122, `walk_away` 119) (**missed**) |
| Card coverage | all 57 dealt | 55 (T9 51): never `G2`, `N2` (nobody carries papers); `K1`, `K2`, `X3` and `Z0` are dealt now, `wanderer`'s scenes taking its purse and heat to Collections and the closed counter (**missed**; every one is dealt by the card-only walks, tests/test_neon_city_doors.py) |
| Counterfactual echoes | kept in 30%+ of `drifter` runs | 100% (every policy 100%): T10's block stays |
| Road scenes (T9b, reported) | none banded | 5,337 scenes on 37,415 legs over the 480 runs (14.3%): by danger band low 7.3%, medium 21.5%, high (the wire) 31.6%, severe (the shadow ground) 44.1%, doors 0%; by heat tier at the leg clean 13.7%, noticed 15.1%, wanted 12.3%, hunted 11.9%, burned 21% (14 legs); `drifter` 12.2 a run, the path policies 5.5-11.3, `wanderer` 40.4. Drawn: `street_toll` 2068, `glitch_weather` 1429, `a_tail` 839, `camera_sweep` 352, `sweep_team` 244, `undercroft_squatters` 165, `acid_bite` 122, `patrol_stop` 53, `the_dark_takes_inventory` 30, `the_unattended` 14, `bounty_team` 10, `patrol_at_the_wire` 5, `storm_front` 5, `kill_order` 1 |

The levers (each screened over seeds 0-19 of every policy; T9b re-screened lever 3 with the roads biting):

| Lever (§10.3) | Aimed at | What it did | Verdict |
|---|---|---|---|
| 1, the pens' gates 40 -> 45 (DeepState 30 -> 35) | days and turns at the lock | days: `standing_order` 15 (in band), `quiet_floor` 13.5, `beta_city` 13, `house_rules` 11, `open_signal` 10, the other three unmoved; but `house_rules`' paying labour days 2 -> 8 (band 3 or less) | reverted: moved the labour row out |
| 1, the offers 25 -> 20 (DeepState 20 -> 15) | `drifter`'s fail-forward | `drifter`'s fail-forward 18 of 20 (90%), the fail-forward policy's other endings 30% | reverted: no missed row into band |
| 3, the critical path's stage heat doubled (`jack_it` 2, `get_the_registry` 5, `which_kind_of_stopped` 3, `the_errand` 6, `who_gets_the_manifest` 4) | the heat rows | `drifter` Hunted days 0%, `hunted` reaches Hunted 15%; the pens' median peak 34 -> 49-51 | reverted: no heat row into band |
| 3 (T9b), the tier encounters' weights doubled (`a_tail` 22 -> 44, `patrol_stop` 20 -> 40, `bounty_team` 15 -> 30, `kill_order` 10 -> 20), the trigger in place | the heat rows | `drifter` Hunted days 0.2%, `hunted` reaches Hunted 10%; the person-wait median 6.2 h (out of band again) | reverted: no heat row into band, the wait row out |
| 3 (T9b), the critical path's stage heat doubled again with the trigger in place (`jack_it` 4, `get_the_registry` 10, `which_kind_of_stopped` 6, `the_errand` 12, `who_gets_the_manifest` 8) | the heat rows | `drifter` Hunted days 0%, `hunted` reaches Hunted 45% (median peak 68); the pens' median peak 46-77, `open_signal` reaching Hunted in 80% of its runs | reverted: no heat row into band |
| 5, the weather (rain 0.20 -> 0.30, acid 0.35 -> 0.50, storm 0.40 -> 0.60) | the storm row | 20 seeds (T9): storms 54.2%, median storm wait 24.2 h, reverted on the wait row. 40 seeds (fix round 1): storms 22.7% -> 55.2% (into band), median wait 14.2 -> 23.9 h (in band), no other row out of its band (the person-wait median 8.0 -> 6.2 h, the fail-forward policy's other endings 22.5% -> 20%, `hunted` 7.5% -> 10%, `walk_away`'s days 5 -> 6; each still where it was) | **kept** |

Not moved: lever 2 (the ladders' deltas) aims at the same days-and-turns rows as lever 1's gates and moves the same labour-days row (a smaller delta is more paying days); lever 4 (prices) cannot reach the Collections row, which waits on a purse under ₵80-150 that no policy's ₵2000 and wages fall to; lever 6 (the timestamp's slips, the backstop's day) cannot lower the drifter's fail-forward (a later backstop leaves the same runs unended at the cap); lever 7 (the crew rule) is last and moves every ending, and no missed row is a crew row.

The harness's choices, ruled within §10 by the controller (v0.28.0 T9 review):
- **A clause that must stay false is kept by the beat that does not write it.** An ending policy answers a card that is not one of its writers by the beat that moves its ending's clauses most, uniform among ties, and a beat that scores negative (a commission against `no_patron`, `give_it_nothing` against `survived`) loses to a neutral one. The Wicked Garden's harness takes a scored beat only when its score is positive and is otherwise uniform. Measured the Garden's way over seeds 0-39 (a one-off, the weather kept), the eight path policies: `blackout` 85% own (15% the fail-forward), `walk_away` 77.5% (22.5% the fail-forward, **out** of the 15% band), the six pens 100% as now. So the reading keeps `walk_away`'s other-endings row in band and moves Blackout by 15 points.
- **The drifter's pool is the pending cards and the quest objectives that ask only to stand somewhere** (the crossing, the lift head, the hall, the Bunker's door: an active stage whose `complete_when` holds once its `at_location` and `visited` clauses are set aside). No card sits at the shadow ground or the lift before `lift_reached`, so without them the drifter never crosses (Revision 1 I5's pool is the pending cards alone). Every drifter row is measured with them.
- **The drifter's free action is uniform over the verbs** (work, forage, sell, rest), with the first offered target of a verb, not uniform over every target.

Carried from earlier reviews (T9b's figures; T9's in brackets): (T7 m6) `drifter` stands at the lift with no pen open in 42.5% of runs (40%) and ends at the core's `let_it_finish` in 30% (12 of 40; 22.5%), and at Blackout, the cheapest pen, in 0% (7.5%); `wanderer` reaches the lift in 5% of runs, never unpenned, and ends at the backstop in 33 of 40 and the closed counter in 4 (the backstop in 40 of 40); `hunted` 52.5% at the lift unpenned (37.5%), 35% at the core (22.5%), 0% Blackout (2.5%). A lever on either needs a spec ruling (proposed in the T9 report: a `requires` on the descent road that refuses when no pen is open, which would retire door 9). (T4 m3) Paying days are 59.6-72.6% of the days a shift is worked, every policy (59.5-73.2%); DeepState reaches 30 in 100% of `long_quiet` runs with no paying archive shift (median 0): `heat_forty` +10, `W1`'s seal +5, the commission +5 and Wren settled +12 make 32.

### Sanctions

Four golden sanctions were issued in v0.28.0 (S34 was never issued; `tests/test_local_mode_golden.py`):

- **S30** (T3): NEON CITY's catalogue row in `games.json` declares `paths.decks`, `paths.challenge_bounds`, `settings."world.tick_hours"` 0.0 and its engine panels.
- **S31** (T17, the release): NEON CITY's manifest `version` moves 0.1.0 -> 0.2.0 (`games/neon-city/game.yaml`), because its content moved, as S24 and S29 moved the flagship's and the Garden's. It moves its row's `version` in `games.json` and no other key or fixture (no launcher fixture prints NEON CITY); `test_the_neon_version_sanction_is_exact` holds it.
- **S32** (T5): NEON CITY's catalogue row declares `paths.procgen_templates` (the forage nodes alone).
- **S33** (T11a): `trade.scheduled_vendors`, NEON CITY's opt-in, in its catalogue row's settings.

### Release (T17)

- **The release run** (`run_tests.py full --limit-minutes 240`, Windows, 2026-12-05): parallel phase 9547 passed, 17 skipped in 37:55; serial phase 517 passed, 15 skipped in 14:23; no failure, no `FLAKY` line. 10064 passed, 32 skipped in about 52 minutes (v0.27.0: 9682 passed, 39 skipped in 43.0). 980 client tests in 65 files. The heavy units: the three day-180 save-size saves 2225, 2214 and 734 s, `test_social_turn_cost.py`'s day-60 pin 859 s, `test_simulate_crossing.py`'s `three_seeds` setup 426 s.
- `tests/tiers.py::HEAVY_UNITS` weighs `test_simulate_crossing.py::test_a_drifter_run_replays_from_its_seed` (148.65 s, 3 minutes), the one unit over 120 s the table did not.
- **The layout check** found NEON CITY's encounter run at 390x844 showing three whole log lines and a cut fourth (T9b made that run a real walk, so its log is longer than T11b measured); the contact strip's narrow rule now sets `--log-min` to 10.5rem (`ui/src/stories/neon-city/theme/neon-city.css`), `dist` rebuilt, and the check passes: 23 ok lines over the start, sounds, card, closed, encounter and play runs at 1366x768, 900x600, 390x844 and 844x390.
- Versions: `pyproject.toml` and `ui/package.json` 0.28.0; NEON CITY's manifest 0.2.0.

### Tests

- **NEON CITY's roads bite (v0.28.0 T9b).** `tests/test_neon_city_encounters.py` (new): every NEON road with a `danger_dc` has a chance above 0 by day and by night and a door none (failed first: `leg_chance` 0.0 on `club_noir>neon_strip`), the ladder rises with danger, the scene rules end a failure, a walk on the Grid road opens a scene that the `encounter` intent resolves in at most three rounds (travel withdrawn while it stands), the same seed walks into the same scene, and the validator's warning on synthetic stories (rows with no trigger warned; a trigger block or a row floor silences it; a trigger block that can give nothing, or whose `max_chance` is 0 (fix round 1), is warned) and over the shipped stories (exactly THE LONG CON, its one recorded advisory). `tests/test_neon_city_doors.py`: the papers walk steps out and back while `N2`'s scan fails (the roads' checks draw on the same dice, so at seed 7 the first scan now fails, and the repeatable deck deals it again; fix round 1 pins the one retry, `PAPER_RETRIES_AT_SEED_7`, the failed scan's heat +6 and the passing scan's none), and the undercroft test skips `rules.yaml`, which carries no rows. `tests/test_story_content_integrity.py::KNOWN_ADVISORIES` (THE LONG CON's warning). `tests/test_screenshot_runs.py`: NEON CITY's encounter run is a walk. Re-recorded, each for the roads' scenes: `tests/fixtures/simulate/crossing_doors.json` and `.txt` (the drifter pair: both seeds now end at the fail-forward, and the prose gains its `scenes:` line).
- **NEON CITY's doors harness (v0.28.0 T9).** `tests/test_simulate_crossing.py` (`slow`): each ending's policy on seeds 0-2 reaches its own ending as the 40-seed run measured (`OWN_ON_THREE`), a drifter run deals a person-keyed card after a wait and replays from its seed, `pending` sets aside place, person and hour only, and `--jobs` gives the same report (`process`). `tests/test_simulate_thief.py`: NEON CITY leaves the "no harness" refusal's parameters, `test_neon_city_dispatches_to_its_doors_harness` and `test_the_neon_route_refuses_what_it_would_ignore` join, and `crossing_doors.json` and `crossing_doors.txt` (two drifter seeds from 5) join `GOLDEN_RUNS`. `tests/test_subprocess_sandbox.py` allows the harness's one `ProcessPoolExecutor` door by name, as it allows the Garden's. Fix round 1: the harness's item-fingerprint memo is a context manager put back in `finally` (`test_a_run_leaves_the_engines_item_fingerprint_as_it_found_it`), `_strip` sets a place clause aside under `none` too (`test_strip_sets_aside_a_place_clause_under_none_too`), the drifter's prose line drops its own and other shares, the crossing goldens are re-recorded for the weather and that line, and `tests/tiers.py::HEAVY_UNITS` weighs the module's `three_seeds` fixture (7 minutes).

- **Every NEON CITY ending through its door, card-only (v0.28.0 T8, spec §4.6, §12.1, §12.2, §12.4).** `tests/neon_walks.py` gains §4.6's spine as steps a path composes (act one, the toll by Lyra's render or by BlackMarket's labour, the gate, the crew, the window, the codes, a ration and `X1`, the crossing, the lift) and twelve paths, one per door of spec §4.3 (`PATHS`, `ENDING_OF`, `DOORS`, `SEEDS`, `walk_to`): each a new game played by card answers, roads, rests, labour (a shift a day until the standing reads its threshold), the kit's spoofs and the paper's Settle, standing at its door with the door's deck due and undealt (`Run(state=...)`, `Run.stop_at`) so the driver deals it; each asserts its ending's writers answered, a wait for a person, `T2` then `T3` (or `K1` then `K2`, or `X2` then `L1`) on one stay, no deck spent empty and the cards it deals (`check`, `DEALS`). The third knockout is two hunger deaths, then `Door.death()`. `tests/test_finales.py`: NEON CITY's twelve `ENDING_DOORS` rows, 29 `UNEARNED_DOORS` rows (one per gate clause, each the ending's walk with that clause's writer avoided: `neon_walks.UNEARNED`, `unearned`), six `UNFAILABLE` clauses with their reasons, and `COMPLETE_DOORS` gains `neon-city`. `tests/test_neon_city_doors.py`: the nine endings card-only, §4.6's standings table (labour with the check forced, the patron cards taken), the file's clock (`tick_hours: 0.0`) and every card dealt by some walk. `tests/test_neon_city_saves.py`: §11.1's outcome for each v0.27.0 fixture, and an undercroft-mapped save knows the undercroft. `tests/test_social_seam.py` compares NEON CITY against its own recording, `tests/fixtures/social_seam_payload_neon_city_v0280.json` (recorded under its own `CLOCKWORK_NEON_SEAM_RECORD=1`, review finding 14; only its `endings` block moved, held by `test_the_neon_recording_moves_only_its_endings_block`), and T7's one-case skip is gone. No golden moved; no sanction taken.

- **Recordings from v0.27.0 (v0.28.0 T0, spec §11.2, §11.3, §12.4).** `tests/fixtures/flagship_overhaul/v0270.json` holds v0.26.0's recordings read again at b8f0cfb plus three new seam captures for every story: `default_api._roads` for every place (at the opening seed and with no session), every raw edge's eligible encounter ids and leg chance, and every vendor's buy quotes. `tests/test_flagship_overhaul_isolation.py` now compares the six stories other than NEON CITY (the story under change, `UNDER_CHANGE`) against it, and the overlay lists are compared strictly. `tests/test_neon_city_saves.py` and `tests/fixtures/neon_saves_v0270/` hold nine NEON CITY saves built as v0.27.0 played the story, each loaded, played one stub turn and round-tripped. Both recorders write only under `CLOCKWORK_NEON_RECORD=1` and refuse a tree that is not clean at b8f0cfb (`_at_v0270`); recorded twice in a worktree, byte-identical.

## [0.27.0] — 2026-12-01

### Added

- **The Garden declares its engine panels, and S28 (v0.27.0 T12, spec §8.2).** `games/wicked-garden/game.yaml` lists `ui.panels: [people, negotiation, rolls]`, so core draws the people strip, the negotiation shelf and the roll card; the plugin's ending plate, night line and ground labels are in the story's CHANGELOG. The spec expected no golden move (it read the games list as recording `plugin` only), but `/api/games` records `ui.panels` as it does for HUE & CRY (S5), so the Garden's row in `games.json` moves: **sanction S28** (`tests/test_local_mode_golden.py`: `with_garden_panels`, `GARDEN_PANELS_SANCTION`, `test_the_garden_panels_sanction_is_exact`), the Garden's `ui` key and no other. `tests/test_ui_panels_manifest.py` lists the Garden among the stories declaring panels. `ui/tools/layout-check.mjs` probes the Garden's three overlays (`OVERLAY_PROBES`); passes at 1366x768, 900x600, 390x844 and 844x390 on the `deck` and `play` runs.

- **The Garden's contracts overlay and mirror pool press intents (v0.27.0 T11, spec §7).** The client half of T4's five overlay verbs: `ui/src/stories/wicked-garden/parts/ContractsOverlay.jsx` and `ContractScroll.jsx` press `discharge`, `renegotiate`, `cut` and `bargain` as `{action, target, label}` through core's `useOverlayIntents` and `onAct` (no typed sentence, no "Accept"), `GalleryOverlay.jsx` and `EndingGallery.jsx` press `swear` (pressable while a card owns the turn; an unlisted ending says why). A pair the server does not list is drawn disabled with its reason. `ui/tests/wicked-garden-overlays.test.jsx`; `dist` rebuilt; docs/GOVERNANCE.md's overlay row loses the Garden.

- **The Wicked Garden's doors harness (v0.27.0 T10 and its fix round 1, spec §10.1).** `scripts/simulate_garden.py` plays the real story through `director.ensure_scene` (with the night's `deal=False` turn), `director.resolve`, the overlay verbs and travel (`tool_dispatcher.execute_intent`), and the doors, with a `StoryLedger` per run as a session holds one. `POLICIES`: one per ending (named for it: `e2c_bittersweet`), preferring the writers of its ending's clauses and answering every other choice uniformly on `garden.policy.<name>` (rule 4): the §4.7 flag and item writers by name (`PATHS`, which the card-only walks share; E2's also the knife at the water, `EXTRA_WRITERS`), then, on any other card, the offered beat whose effects move the ending's clauses its way most (`aims` reads the ending's gate, class and variant, requires and completable, and the gates of its named writers, as directions; `help_score` weighs a flag or item clause over any value move, `FLAG_WEIGHT`), else uniform. One action a morning: a step toward its visit, or the overlay press that helps it most (a cut, a renegotiation, a seal, or a settlement that costs nothing; never the last live thread a gate reads), or nothing; the mirror's `swear` while `D8_04`-`D8_07` is dealt; after the finale its ground, the deal following each door hand as in `run_turn` (the backstop, from day 12), waiting on a neighbour that is no ground. `drifter` answers uniformly, takes a uniform morning action (stay, any road, any contracts or mirror press) and tries uniform grounds. `run(policy, seed, *, cap=400) -> RunReport`, `report(policies, seeds, *, cap, jobs=1)` (worker processes give the same report), CLI `--policy --seeds --seed --cap --json --jobs`. It reports per policy the own/other/none shares, turns and days, clocks full, threads keyed `<template>/<variant>` (by status: discharged, broken unpaid, cut by cutter, transformed, live), forced hands, visits and absent people, oaths, each ending's lone binding clause, the share of cards left to the uniform draw, and the drifter's counterfactual receipts (each card answered with another beat on offer is captured and passed through `counterfactuals.run_pass`); over all, card coverage and the union of endings.

- **Five overlay verbs and the oath through a card (v0.27.0 T4, E4; spec §4.4, §6.4).** `GET /api/intents/overlay` (`overlay_offer`) lists five more keys, `bargain`, `discharge`, `renegotiate`, `cut` and `swear`, each an empty list for every story but The Wicked Garden. `OVERLAY_ACTIONS` gains the five, `OVERLAY_ONLY_ACTIONS` `renegotiate`, `cut` and `swear` (the narrator's grammar is unchanged: `bargain` and `discharge` were already in it), `OVERLAY_WORDS` their words; rows are `intents._bargain_rows` (the templates `threads.offerable` lists), `_discharge_rows` (live threads `can_discharge` allows), `_renegotiate_rows` (`thread_id/variant_id`, a variant's `requires:` holding, never a `negotiated` one nor an `outcome: none` one), `_cut_rows` (`thread_id/cutter`, `threads.can_cut`, never `death`) and `_swear_rows` (eligible endings, the fail-forward out, nothing locked). The four thread verbs list only where `threads.yaml` declares `overlay_verbs: true` (`threads.overlay_verbs_open`), `swear` only under `endings.yaml`'s `swear_when:` (`endings.swear_open`); the validator refuses a non-boolean `overlay_verbs` (`threads_overlay_verbs_type`) and checks `swear_when` against the condition grammar. Three skills, `renegotiate_thread`, `cut_thread` and `swear_ending` (`engine/skills/builtin/scenes.py`); `renegotiate_thread` refuses an `outcome: none` variant before `threads.transform` writes. `intents.OVERLAY_DURING_CARD` (`swear`) is the one verb `execute_intent(overlay=True)` runs while a dealt card alone owns the turn (`intents.card_alone_owns_turn`); a set-piece, encounter, job or scene still refuses it. `overlay_refusal` gives a stale `cut` its `can_cut` reason and a stale `swear` its reason in words. The Garden opts in (`overlay_verbs: true`, `swear_when: {flag: mirror_shown}`). The local-mode golden is unmoved. An already-sworn ending is not listed again ("Already sworn."), a stale `renegotiate` or `discharge` gets its own reason, and a cut reads "Cut with the law: ..." (fix round 1). docs/AUTHORING.md §2.5, docs/GOVERNANCE.md. `tests/test_overlay_intents.py`.

- **A deck's night, the morning after it, and deck priority (v0.27.0 T1, E1; spec §6.1).** A deck may end with `on_finish: { advance_to_hour: H }` (`Deck.on_finish`): when its hand finishes on its own -- not cut by a death or by a card that played an ending -- `director.resolve` moves the clock to the next `H:00` through `clock.advance_time` (`director._night`, over `clock.hours_until`) and the card's receipt carries `night: {from_day, to_day, hours}`. The turn whose own card receipt carries a night deals no further deck: `director.ensure_scene(state, *, ledger=None, deal=True)`, and `run_turn` passes `deal=not default_state._night_fell(intent_receipts)` (only `resolve_scene_card` receipts count; nothing is saved; no rest verb is gated, rule 6). `priority:` (`Deck.priority`, an integer, default 0) orders `director.due`'s scheduled loop, higher first, then id, so with every priority 0 it is the order every story had. `validation.check_deck_calendar_keys_in(folder)` (run by `validate_story` on `paths.decks`) refuses an `on_finish` that is not `{advance_to_hour: 0-23}` (`deck_on_finish_hour`, `deck_on_finish_key`) and a non-integer or boolean `priority` (`deck_priority_type`); `Issue` gains an optional `code` (empty for every older check), and `deck_played_` joins `validation.ENGINE_FLAG_PREFIXES` (the director writes it on every deal, so a `when:` that reads one is not a gate that never opens; no other story reads one) -- but only for a deck the story ships: a read naming no deck in `paths.decks` is an error, `deck_played_unknown` (fix round 1). Any ending played takes no night, a run locked before the card included (fix round 1). Only The Wicked Garden declares either key, so every other story's turns are byte-identical (`tests/test_flagship_overhaul_isolation.py`, the goldens). docs/AUTHORING.md §3.3, docs/STATE.md. `tests/test_deck_on_finish.py`.

- **The `thread` effect: an authored card keeps a bargain (v0.27.0 T3, E3; spec §5.3, §6.3).** `{type: thread, op: seal|gift|discharge|cut, template?, variant?, item_id?, name?, from?, using?, sealed_by?}` (`engine/game/effects.py::_e_thread`). `seal` runs `threads.offer`, then `renegotiate` when a `variant` is named, then `seal`; `gift` runs `threads.accept_gift` (the item under its `name`, and the story's `gift_obligation` template sealed with it); `discharge` and `cut` take the NEWEST live thread of `template` (a renegotiated thread keeps its base template id, so there is no variant selector). A card seal ignores the template's own `requires:` and honours once-a-run (`threads.struck`, new, the public `_struck`) and a variant's `requires:`; an `outcome: none` variant's seal is `ok: true, outcome: "none"`. Every refusal is a receipt (`ok: false` and the reason) that reaches the prose (below); a story with no `paths.threads` gets "this story keeps no bargains". Authored-only: `"thread"` joins `spec.STRUCTURAL_EFFECT_TYPES`, so a model-composed challenge has it dropped. `threads.accept_gift` gains `by` (default `"engine"`, its one existing caller unchanged), handed to the item and to `seal`, so the writer id reaches every hook. The validator refuses a `thread` effect inside a template's or variant's own `on_seal`/`on_discharge`/`on_break` (ERROR, code `thread_effect_in_thread_hook`). No other story uses the kind; their turns are unchanged. The Garden's cards use it (its CHANGELOG); the values each bargain path pays, before and after (spec §10.4, first values T10 measures from):

  | Path | Before (v0.26.0) | After (v0.27.0, first values) | Delta |
  |---|---|---|---|
  | Card `accept_the_gift` | favour +14, autonomy -10; no collar, no thread | autonomy -10 (beat); `obligation_gift` sealed by the gift, `on_seal` favour +14; the collar granted | favour 0; collar and thread new |
  | Card `extract_a_costly_gift`, `on_fail` | favour +6, autonomy -4, the ring; no thread | autonomy -4, favour -8 (beat); `obligation_gift` sealed by the gift, `on_seal` favour +14; the ring granted | favour 0 (net +6); thread new |
  | Card `extract_a_costly_gift`, `on_pass` | favour +12, desire +8, the petal; no thread | desire +8, the petal (beat); `costly_gift` `on_seal` favour +12, knowledge +8 | knowledge +8; thread new (due in 20 days, never in a run) |
  | Card `renegotiate` | knowledge +5; no thread | knowledge +5 (beat); `service_named` `on_seal` autonomy +4 and `service_named_owed`; then `D4_00` discharges it (favour +8, autonomy +4) or it breaks at the roll into day 9 (favour -12, autonomy +5) | autonomy +4 at the seal; +8/+4 or -12/+5 by day 9 |
  | Card `refuse_cleanly_aftermath` | autonomy +8, knowledge +3 | knowledge +3 (beat); `refuse` `on_seal` autonomy +8 (was autonomy +6, favour -8, never reached) | none |
  | Card `outcome_take_the_passport` | knowledge +8, ashen_route +1, the passport | ashen_route +1, the passport (beat); `ashen_service_owed` `on_seal` knowledge +10, corruption +2 | knowledge +2, corruption +2; thread new (due in 15 days, never in a run) |
  | Card `enter_as_guest` | favour +8, corruption +2 | the same, plus `hospitality_dawn` `on_seal` knowledge +3; then `D1_00` discharges it (no `on_discharge`) or it breaks at the roll into day 3 (favour -20, corruption +5) | knowledge +3 |
  | Card `bargain_at_the_threshold` | knowledge +4, favour +4 | the same, plus `three_nights_or_truths` `on_seal` knowledge +3; then `D3_00` discharges it (favour +4, autonomy +2) or it breaks (favour -8) | knowledge +3; +4/+2 or -8 by day 5 |
  | Card `feed_her_ambition` | knowledge +4, briar_hunger +1 | the same, plus `briar_witness` `on_seal` knowledge +2 (no due day) | knowledge +2 |
  | Narrator's `bargain` verb striking `obligation_gift` (no gift branch taken, no `gift_refused`, after day 1 is dealt) | `on_seal` favour +6 | `on_seal` favour +14 | favour +8 |
  | Overlay renegotiation into `costly_gift` (T4) | unreachable (`on_seal` was knowledge +8, favour -2) | knowledge +8, favour +12, clears `service_named_owed` | new path |
  | Overlay renegotiation into `service_named` (T4) | unreachable | autonomy +4, `service_named_owed`; discharged by `D4_00` if live then | new path |
  | Overlay renegotiation of `ashen_service_owed` into `intel_only` (T4) | unreachable | knowledge +6 (unchanged) | new path |

### Changed

- **The Wicked Garden's other five doors, four court visits and its prompt's two lines (v0.27.0 T7, spec §3.4, §4.2, §5.5).** Content only: no engine line moved. Five more ground decks (`the_deep`, `the_spindle`, `the_pools`, `the_glade`, `the_ledger`), so every one of the 23 endings is locked by name at a door; the person-bound doors read `npc_here` and their cards give the person's hours, never their presence. Four court visits (`the_night_market`, `the_aviary`, `lior_at_the_water`, `the_gate_watch`; repeatable, `draw: 0`, `priority: 1`), each a second writer of a flag an ending reads; everything that decides a visit, its person included, is in the deck's `when:`, because a required card's own `when:` is never read. The storyteller prompt names the eight grounds and says that a day ends with a night and the toll is charged before morning (the night line T1 left to the story's prompt; `summarise_receipt` still reads no `night`, docs/AUTHORING.md). The local-mode golden is unmoved. The story's CHANGELOG has the detail. `tests/test_wicked_garden_scenes.py`, `tests/test_forced_and_repeatable_decks.py`.
- **The Wicked Garden's endings are at doors: the Gate, the throne, the soft hours and the backstop (v0.27.0 T6, spec §4).** Content only: no engine line moved (one stale docstring in `engine/content/deck.py::eligible_cards` corrected). The finale hand ends at the threshold and locks nothing (its id-less `F3` lock, `F4_ending_module` and `F6_gallery_and_ng_plus` are gone), so no ending is picked by a score tie broken by id (spec §1.3); each ending is locked by name on a beat of a door card at its ground, offered by a beat-level `{ending: {eligible: <id>}}` (and `npc_here` for a person's ending), its module played on the same beat. Three ground decks (`the_gate_at_dawn`, `the_throne`, `the_soft_hours`; repeatable, `draw: 0`, `priority: 1`) and the backstop `the_garden_keeps_you` (E4e from day 12). Every gate clause has an `id:` and a `lock_reasons` sentence, every variant a `tease:` (so the Garden's payload gallery moves: `tests/test_social_seam.py` re-recorded it in T9), E3a-E3c read `ending_closed_<id>` so swearing E1a shuts their doors, and every Seal writes the gallery key and the NG+ seed. `mirror_shown` is written on every way through D8_03, its gated beat's `on_fail` included. The other five grounds' doors followed in T7. The local-mode golden is unmoved (no sanction). The story's CHANGELOG has the detail. `tests/test_wicked_garden_scenes.py`, `tests/test_finales.py`, `tests/test_forced_and_repeatable_decks.py` (the Garden walk re-recorded: the backstop is dealt on day 12).
- **The Wicked Garden's three legacy event slots are declared `events:` (v0.27.0 T5, spec §5.6), with four fire-once presence events for days 10 and 11, and its day 5 splits around the labyrinth (spec §5.4).** Content only: no engine line moved. The legacy slots stay for Dev Story alone (`tests/flagship_overhaul_recorder.py`'s `LEGACY_SLOT_STORIES`; docs/GOVERNANCE.md's two rows). The Garden's directory walk is re-recorded (`tests/test_forced_and_repeatable_decks.py`). Story CHANGELOG has the detail.
- **`scripts/simulate.py --game wicked-garden` runs the Garden's doors harness** (v0.27.0 T10; T1 had it exit 2 until the harness existed): `--policy` names one of `scripts/simulate_garden.py`'s 24 policies or `all` (the default), `--seeds` its seeds from `--seed` (40 from 0); `--days` and an unknown policy are refused naming the story. `scripts/simulate_decks.py --game wicked-garden`, which walked the prologue and stopped with no word of why, now exits 2 pointing at `scripts/simulate_garden.py` (`GARDEN_REFUSAL`), and `simulate_deck_story` refuses the Garden when it is the active story. `tests/test_simulate_decks.py`'s walker properties stay on the scaffolded template story. **Balance (lever 7, spec §10.3):** `day7_toll`'s `the_clocks_advance` (`games/wicked-garden/data/scenes/day_07_reckoning.yaml`) winds `ashen_pressure` alone, no longer `briar_hunger` (Measured, below).

### Documentation

- **v0.27.0 T13: the docs pass.** docs/GOVERNANCE.md gains rows for what the Garden's overhaul leaves unwired or ruled (a card beat's successful effects reaching the narrator as the chosen beat alone, `engine/agents/prompts.py::summarise_receipt`; `ending_sworn` with no reader; a required door card dealt to a locked run; the night's words; a fork dealing no card; a visit not due while its person is away; the morning as one action; a night begun after midnight; a v0.26.0 save inside day 5's hand; the seven factions with no writer); the Garden's README, scenes README and CHANGELOG, the root README (features, the doors harness, the roadmap row) and CLAUDE.md (the "In flight" row through T12, the counterfactual, `simulate_decks.py` and balance rows) were reviewed against the branch and corrected.

### Fixed

- **A value held at its bound is no longer told to the narrator as REFUSED (v0.27.0 T14, review finding 1).** `engine/game/effects.py::_e_value` reports `ok: false` whenever a write leaves the number where it was, which is either the store refusing a writer that does not own the value or a value already at its bound, clamped. T3 fix round 1's `_refused_card_effects` read both as a refusal, so a Garden beat taking autonomy below 0, or winding the full hidden clock `briar_hunger`, handed the narrator "REFUSED: the value did NOT happen: What the roots want unchanged: ...", ordering it to deny the beat's own fiction and naming a hidden clock; Dev Story's `campus_day` cards lowering `popularity` or `influence` at 0 gained the line with no sanction. Every card beat writes as the engine, which the store always permits, so an engine-written value receipt now adds no line (the function's docstring states the discriminator); a value refused to another writer keeps the line and names only a public value. Every other effect's `ok: false` still means it did not happen and keeps its line. Dev Story's narration input is byte-identical to v0.26.0's (`tests/test_refused_card_effects.py`).
- **The overlay's oath, renegotiation and cut reach the narrator in words (v0.27.0 T14, review finding 2).** `renegotiate_thread`, `cut_thread` and `swear_ending` had no summariser in `engine/agents/prompts.py::_SUMMARISERS`, so their receipts' `text` reached the narration input: "ending_intent = E6d", "obligation_gift_1 became service_named", "cut with mirror_glass_knife: ...". New `_sum_swear` (the sworn ending's declared label and the ones it shuts, never an id), `_sum_renegotiate` (the old terms and the new) and `_sum_cut` (the cutter by `threads.cutter_words`, new: an item by its display name, a law or word spelt out, and the terms). Their refusals are worded too: `threads.cut_refusal` (new; `can_cut`'s reasons, which name ids, are unchanged for their other readers) answers `cut_thread` and `intents.overlay_refusal`'s cut, `renegotiate_thread` says "There is no live bargain there." or "Those terms are not on the table.", and `swear_ending` gives the ending's first lock reason. Only the Garden opts into these verbs (`overlay_verbs: true`, `swear_when:`), so no other story's narration input moves.
- **A test's own monkeypatch can no longer leave the session's storage root unset (v0.27.0 T14, review finding 3; pre-existing).** A test's `monkeypatch` is set up before `_no_test_writes_real_saves` (autouse fixtures run in name order and `_no_real_grok_cli` requests it), so it is torn down after the redirect and restored what it recorded: after `tests/test_local_mode_golden.py::test_local_mode_is_unchanged` (`default_storage_root`) `CLOCKWORK_DATA_DIR` was unset for the rest of the worker, and after a test that deleted it, left at that test's guard directory. A later module fixture (`tests/test_simulate_thief.py`'s `measured_collisions`, `measured_living`) then resolved the owner's real root and drew HUE & CRY's opening plate into `data/media/images/`. `tests/conftest.py::pytest_runtest_teardown` (new, the outermost wrapper) puts the session's root back after every test's teardown; `session_data_dir(config)` exposes it.
- **docs/AUTHORING.md's day decks (v0.27.0 T14, review finding 7):** the night's paragraph said the labyrinth was not yet split; it names the decks with no night (`day_05_labyrinth`, `thorn_labyrinth`, the finale).
- **A refused card effect reaches the narration input (v0.27.0 T3 fix round 1, rule 1).** `director.resolve` reports a card `ok: true` with each beat's effect receipts nested under `beats[].effects`, and `engine/agents/prompts.py::summarise_receipt` read none of them, so an effect a beat promised and the engine refused (a bargain whose terms were not met) was narrated as done. `_refused_card_effects` now appends one engine-authored line per nested effect refused with a reason, `REFUSED: the <type> <op> did NOT happen: <reason>. Do not write it as happening.`, after the card's own sentence. A card with no refused effect reads exactly as before.
- **A clock-forced card keeps its chapter (v0.27.0 T2, E2; spec §1.5, §6.2).** A clock beat whose `forces_scene` names a single CARD used to deal that card's deck at once, whatever the deck's own `when:` said and whether or not it was played, as a one-card hand that spent the deck (`deck.draw` returns nothing while its `when:` is false): The Wicked Garden's `sophia_break` filling on day 5 dealt `D8_06b_sophia_unmasked` alone and day 8 was never dealt, and `F5b_the_empty_rooms`, forced after the finale's scheduled deal, dealt `day_09_finale` a second time. Now, in `engine/content/director.py`: `due()` skips a forced card whose holding deck is played or whose `when:` does not hold (it waits, neither dealt nor retired, as a forced deck has since v0.17; the same wait applies to a card forced by a declared event, which no shipped story forces); `begin` keeps a forced card in its authored place when the draw holds it (first only when it does not), retires every card in the hand that any clock beat names (`clocks.card_promises()`, new, the clock table only), filled or not, through `clocks.mark_scene_played`, and records them in `state.scene["retired"]` (present only when non-empty, never the forced card) and the forced card in `state.scene["forced_card"]` (only on a forced hand naming a card); `_retire_kept_promises` (new, called by `ensure_scene` before `due()`) retires a promise found pending behind a played one-shot deck, with one warning per id through `_WARNED_FORCED` (in shipped content only a v0.26.0 save that lost its chapter reaches it; a declared event forcing a card of a played one-shot deck is retired the same way); `abandon` clears the forced card's flag by `forced_card` (falling back to `card_ids[0]` for an older hand) and every retired card's. Every other story forces decks, not cards, so its `state.scene` and its deals are unchanged (their recorded walks and the v0.26.0 isolation recording hold). Rulings (docs/GOVERNANCE.md): a clock's beats fire only inside `clock.advance_time`, and a clock that fills after its card's chapter forces nothing.

### Measured

**The Wicked Garden's doors harness (v0.27.0 T10 and its fix round 1, spec §10; rule 10).** `scripts/simulate_garden.py --policy all --seeds 40 --jobs 14` (seeds 0-39, cap 400 turns; 24 policies, 960 runs; `--jobs` gives the same report as one process, `tests/test_simulate_garden.py`). Bands written first (spec §10.2); each missed row moved by one lever at a time in §10.3's order, each lever measured with the whole command (all 24 policies) and kept only if no other row left its band; every row still missed is a CLAUDE.md deferred row, never a widened band. Fix round 1 replaced T10's first instrument (each policy answered nearly every card from T9's card-only walk, so it measured those walks) with spec §10.1's: a policy prefers the writers of its ending's clauses and answers every other choice uniformly; the T9 walks stay as tests. The table is that instrument's, before the one kept lever (the wind restored, `garden-L7recheck`) and after it (`garden-4`):

| Row | Band | Before the lever | After |
|---|---|---|---|
| Each ending's policy reaches its own ending | 70%+ (E3a-E3c 50%+) | 100% for 21 policies; E2a and E6a 87.5% | the same |
| Each ending's policy locks another | 15% or less | 0%; E2a and E6a 12.5% (E4e at the backstop: E2a five runs short of favour 70, E6a five with neither passport nor debt) | the same |
| Union: every ending in 5+ runs | all 23 | all 23 (35-76 runs each) | all 23 |
| `drifter`: most frequent ending | 35% or less | E4e 65% | E4e 65% (**missed**) |
| `drifter`: the fail-forward | 25% or less | 65% | 65% (**missed**) |
| `drifter`: the backstop | 5% or less | 0% (the policies: E2a 12.5%, E4e 17.5%, E6a 12.5%) | 0% |
| Turns to the lock (median) | 130-240 | 121-129 (drifter 124) | 121-129 (drifter 124.5) (**missed** for all 24) |
| `drifter`: `briar_hunger` full | 10-40% | 42.5% (**missed**) | 22.5% |
| `drifter`: `sophia_break` full | 10-40% | 2.5% | 2.5% (**missed**) |
| `drifter`: `ashen_pressure` full | 10-40% | 22.5% | 22.5% |
| `drifter`: `mortal_collapse` full | 100% | 100% | 100% |
| Forced cards: one-card hands, retired by the guard, dealt outside their chapter | 0 | 0, 0, 0 | 0, 0, 0 (of 423 forced hands) |
| Threads: five templates and four renegotiations sealed | each in one policy | all nine | all nine (`refuse` counted by its flag: it is `outcome: none`, no thread record) |
| Threads: a cut with the law, with the knife | each 1+ | law 55, knife 0 | law 55, knife 0 (**missed**) |
| `drifter`: broken unpaid (`hospitality_dawn`, `three_nights_or_truths`, `service_named`) | 10% or less of runs that sealed it | 0/15, 0/7, 0/23 | the same |
| Door deals with the person away (days 10-11) | 5% or less | 0 of 325 arrivals | 0 of 325 |
| Arrivals at a visit's place in its window, person away | reported | 2 (visits dealt 101) | 2 (101) |
| Card coverage | every card | 150 of 150 | 150 of 150 |
| Counterfactual echoes kept, `drifter` | 30%+ | 100% of runs | 100% |

How much of each policy's play is its writers: of the cards it answered, the share left to the uniform draw is 1-14% for E1-E3, E5 and E6c, 20-30% for E4a, E4c and E4d, 49% for E4b and 57-62% for E4e, E6a, E6b, E6d and E6e (the drifter's 62% is every card with a choice).

The levers, in §10.3's order, each measured with the whole command and reverted unless kept:

1. The narrow gates, by 5: E3's favour 75 to 70, E3's desire 60 to 55, E5's knowledge 70 to 65, `F2b`'s E2b seed 3 to 2. Not one run of the 960 moved: no policy and no drifter run is one such clause short. Reverted.
2. The finale declarations: `F2b`'s E2b favour 65 to 60: no run moved; reverted. `F2`'s dual-standing check `hard` to `standard` was not measured, because it changes nothing: the Garden ships no `skills.yaml`, so `checks.difficulty_dc` plays every `hard` as `standard` (logging "Unknown difficulty band ... using=standard"), and `lore` and `persuasion` fall back to a stat (a CLAUDE.md deferred row; T10's first report counted it as measured).
3. The visits' windows, 4. the backstop's day, 5. the events and presence days, 6. the displaced `on_seal` values: not moved. No missed row reads them (the backstop, door-wait, visit and broken-unpaid rows are met; no `on_seal` value puts a knife and a knife-cuttable thread in one run).
7. Clock winds. `day7_toll`'s `the_clocks_advance` (`day_07_reckoning.yaml`) no longer winds `briar_hunger` (it winds `ashen_pressure` alone; its INTENT and text say "the winter road, by one"): the drifter's `briar_hunger` 42.5% to 22.5%, and no policy's run changed (re-measured with the wind restored under fix round 1's policies). **Kept.** `sophia_break` +1 to +2 on `D7_06`'s `terms_will_discuss_leave` and on `D7_02`'s `crisis_delta_seat_challenge`: no run moved (2.5% each). Reverted.

What the measurement says about the items earlier tasks carried here:

- **§10.4's moved bargain values** stand as T3 set them: no thread row missed, so lever 6 did not move.
- **`discharge_requires` (T4):** `hospitality_dawn` does not break: `D1_00` settles it in all 86 runs that sealed it. `three_nights_or_truths` is settled by `D3_00` in 110 of 137 runs (27 cut with the law). The Vale's debt is settled from the overlay once the collection is due in 21 of 76 runs (51 kept live, among them E6a's, whose gate reads it; 2 cut with the law, 2 renegotiated). `service_named` is settled by `D4_00` in 107 of the 135 runs that sealed it (19 cut with the law, 6 still live at the lock).
- **Counterfactual lines (T8):** every drifter run keeps at least one, so the block stays.
- **Binding clauses (T9):** `e1_knowledge`, `e3b_not_forsworn` and `e3c_not_forsworn` were never the one clause shutting their ending at the finale's end in any of the 960 runs. `e2_no_collar` was, in 40 runs of six policies (the drifter 11, E4b 8, E4e 8, E6b 6, E6d 6, E6a 1): a collar or ring kept after a discharge or a break shut E2 for them (the T9 ruling stands). No E2 policy's run was shut by it.
- **The visits' declines pay nothing (T7)**: no row reads them. The caravan gate (T5) and the `tinker_camp` and `militia_press` rates are not measured by this harness (no row asks for them); the door-wait row they protect is met (0 of 325).

### Sanctions

Two golden sanctions were issued in v0.27.0; there are no others (`tests/test_local_mode_golden.py`):

- **S28** (T12): The Wicked Garden's catalogue row in `games.json` records its `ui.panels` (`people`, `negotiation`, `rolls`).
- **S29** (T17, the release): The Wicked Garden's manifest `version` moves 0.1.0 -> 0.2.0 (`games/wicked-garden/game.yaml`), because its content moved, as S24 moved the flagship's. It moves its row's `version` in `games.json` and no other key or fixture (no launcher fixture prints the Garden); `test_the_garden_version_sanction_is_exact` holds it.

### Tests

- **v0.27.0 release run (T17, 2026-12-01).** `run_tests.py full --limit-minutes 240`: 9682 passed, 39 skipped, 0 failed in 43.0 min (parallel 9168 passed, 24 skipped, 31.7 min; serial 514 passed, 15 skipped, 11.2 min); no FLAKY line, no `add to HEAVY_UNITS` advisory. 936 client tests in 60 files; the Garden's layout check passed at the four sizes.
- **v0.27.0 T14: the review's fixes.** `tests/test_refused_card_effects.py` (new): a value clamped at its bound adds no REFUSED line, a full hidden clock is neither refused nor named, a real refusal beside a clamp keeps its one line, and Dev Story's `campus_day` `eat_and_go` at popularity 0 summarises exactly as v0.26.0 did. `tests/test_overlay_intents.py`: an oath, a renegotiation and a cut pressed from the Garden's overlays reach `receipts_block` with no id (ending, thread, variant, cutter or `ending_intent`) and with the label, the terms and the cutter's name; each skill's own refusal and the overlay's cut refusal are worded with no id. `tests/test_session_storage_root.py` (new): a module fixture set up after a `default_storage_root` test that set the variable through `monkeypatch`, and after a test that deleted it, sees the session's root (each failed before the fix: `None`, then the earlier test's guard directory), canaried by disabling the restore. `tests/test_subprocess_sandbox.py`'s scan for process doors that bypass `Popen` failed on T10's `scripts/simulate_garden.py` (`ProcessPoolExecutor`, `--jobs`; no fast run had followed T10): it now allows that one door in that one file by name (`_ALLOWED_DOORS`; its workers inherit the marker and the storage root, and the one test starting them is marked `process`), and any other door there still fails.
- **v0.27.0 T10: the doors harness's tests.** `tests/test_simulate_garden.py` (new, `slow`): every ending has a policy and the drifter none; each policy on seeds 0-2 reaches its own ending as the 40-seed run measured (3 of 3, pinned); no run reaches the cap; a drifter run replays from its seed; `--jobs 2` gives the same report as one process (`process`). `tests/test_simulate_thief.py`: the Garden's route dispatches to the harness (in process), its refusals of `--policy cautious`, `--policy thief` and `--days` name the story, and `garden_doors.json`/`garden_doors.txt` (two drifter seeds from 5) join `GOLDEN_RUNS`. `tests/test_simulate_decks.py`: the deck walker refuses the Garden by CLI and by the active story. `tests/garden_doors.py` imports its grounds, `PATHS`, `MORNINGS`, `DOORS` and `road` from the harness and keeps its own profiles (`KEEP` ... `LEGION`, `BASES`); `tests/test_wicked_garden_doors.py`'s walker guard allows exactly those names and holds `road`'s source to the same allowlist. `tests/tiers.py`'s `HEAVY_UNITS` weighs the new module fixture.
- **v0.27.0 T9: every Garden ending through its door, from a new game.** `tests/garden_doors.py` (new) is the card-only walker (spec §4.7, §12.1): every dealt card answered through `director.resolve` (the beat a profile prefers where offered, otherwise the first offered), one action on each morning a night leaves (a step of a road through the real `travel` intent, or an overlay press through `execute_intent(..., overlay=True)`), and after the finale the road to the ending's ground, a step a turn from `legal_intents`' travel targets, any door met on the way walked past with `not_yet`; the walk stops at the ground and the door is the driver's. It never imports a writer of state (`tests/test_wicked_garden_doors.py` holds that by AST). Five ways of living the ten days (`KEEP`, `EQUAL`, `KEPT`, `SHOWN`, `WINTER`, with `ROOTS`, `FEAST`, `LEGION` and `LEARN_LITTLE`), `PATHS` (each ending's §4.7 writers), `DOORS`, `UNEARNED` and `UNWALKABLE`. `tests/test_finales.py`: 24 Garden `ENDING_DOORS` rows (every ending at its door, E4e twice: at the Pools with Lior's legion unearned, and by the backstop after a walk past every door into day 12), an `UNEARNED_DOORS` row for each of 64 gate clauses (that clause's writer avoided, the door's beat refused, that clause's own reason the only one), and `COMPLETE_DOORS` gains `wicked-garden`. Every walk was tried on seeds 1-20 and pinned; every ending is reached, so none is deferred. `UNFAILABLE` names the Garden's other 16 clauses, each with its reason: 10 cannot fail while the rest of their gate holds, and six no card-only walk can leave alone unmet (E1a-E1d `e1_knowledge`: knowledge reached 55-76 over seeds 1-20 on the walk that skips every teaching beat; E3b's and E3c's `not_forsworn`), recorded for T10 (CLAUDE.md). The T6 bridge that wrote the chapters' played flags for E6e is gone. `tests/test_wicked_garden_doors.py` (new) takes spec §12.2 bullet by bullet (its docstring maps each to its test): the calendar from a new game (the finale on day 10, each night to 08:00, the night's turn dealing nothing), `hospitality_dawn` kept by `D1_00` and broken when nothing keeps it, both Act I mortal days reaching day 5 at 52 and the heart still dealt, the epilogue's ten days and hundred, the door people at their grounds on days 10-11 over ten seeds, the quiet night after the oath, the dual standing offered only after the peer attempt, day 8 dealt whole in authored order, and no door card over eight beats; T5-T7's labyrinth, event, door and visit tests moved here from `tests/test_wicked_garden_scenes.py`. `tests/test_wicked_garden_saves.py`: each v0.26.0 save's next step (§11.1): an unturned calendar is dealt day 2; a day 5 past `D5_01` finishes its hand, is dealt day 6 and ends at 91 days (the fixture owed one shard besides its tolls, so 10 short of 101): E1d never eligible, `mortal_collapse` never full, `F5b` silent; a day 5 before `D5_01` is dealt the interior and the heart; a finished old day 5 is dealt day 6; the lost day 8 answers its saved one-card hand and is never dealt one again; a finale saved before `F3` ends without a lock and never shows `F4` or `F6`; E6e stays locked. Fix round 1: the walker's guard is an allowlist of the imports and engine calls a walk may make (no deletion, reflection, aliasing or method call on a state but `.get`), canaried with `director.begin` and `state.flags.update` among six back doors; each walk asserts its ending's §4.7 writers were answered; `obligation_gift` is tagged `Body`; fix round 2: E2's `e2_no_collar` reads the worn collar or ring (a ruling, docs/GOVERNANCE.md: a discharge or break leaves the gift worn, only a cut takes it off), so it has its three unearned rows (the collar worn to the throne) and four tests pinning the ruling; fixture (3) asserts E1d's own lock reason; the seam test holds that only the Garden's `endings` block moved. `tests/test_social_seam.py`: the Garden's payload recorded from the branch (`tests/fixtures/social_seam_payload_wicked_garden_v0270.json`, under `CLOCKWORK_GARDEN_RECORD=1`) and compared against, its one-case skip removed; the five others stay v0.21.1's.
- **v0.27.0 T2: forced cards keep their chapter.** `tests/test_forced_and_repeatable_decks.py` gains ten tests (a card filled early waits for day 8 and is dealt in authored order with the two other clock cards retired; a clock filling after its chapter forces nothing; the guard on a lost day 8; `abandon` clearing the retired promises and the forced card, not the first card; the setpiece reading its clock in the hand) and, in fix round 1, the two other setpieces read in the hand (`D8_06c` silent over a full clock with no live Vale thread and speaking over one; `F5b` silent at debt 99 and speaking at 100), and the event-forced-card probe now holds the new rule (the card waits for its deck's `when:`). The Garden walk is RE-RECORDED: `day_09_finale` is dealt once. The other four shipped walks are unchanged.
- **v0.27.0 T3: the bargains, wired.** New `tests/test_thread_effect.py`: the effect's ops, refusals, `by` on every op, the `service_named_owed` flag and its clear, the validator's `thread_effect_in_thread_hook`, the model-spec drop, every §5.3 card row with its §10.4 values, and the three discharge cards (each quiet without its thread). `tests/test_forced_and_repeatable_decks.py`'s Garden walk RE-RECORDED: three discharge cards open days 1, 3 and 4.
- **v0.27.0 T0: recordings from v0.26.0 (20daffd).** `tests/fixtures/flagship_overhaul/v0260.json` (v0.25.0's recording plus every story's uncapped overlay rows and each deck file's top-level keys) and eight Wicked Garden saves in `tests/fixtures/garden_saves_v0260/`, made by tests under `CLOCKWORK_GARDEN_RECORD=1` in a worktree of 20daffd, twice, byte-identical. `tests/test_flagship_overhaul_isolation.py` now compares against `v0260.json`, skips the story under change (`wicked-garden`) and holds the overlay verbs and deck keys of the other six; `tests/test_wicked_garden_saves.py` loads each Garden save, plays a stub turn and round-trips it.
- **v0.27.0 T1's Garden re-recording.** `tests/test_forced_and_repeatable_decks.py`'s Garden walk is RE-RECORDED (its deck sequence unchanged, its digest moved: the chapters follow played flags and end with a night, so the walk's 8-hour steps no longer decide when each is dealt). `tests/test_finales.py::_swear_mara_on_the_ninth_day` marks the nine chapters played through `apply_effect` instead of advancing to day 9 (a T1-era bridge; T6 replaced it with a door walk, and T9 with a card-only walk from a new game).

## [0.26.0] — 2026-11-30

Engine correctness and tools (the owner's triage of an outside review, 2026-10-27): negations read across a whole clause, intent options ranked before the cap, a faster test suite, counterfactual echoes in epilogues, a replay inspector in Studio, a per-model compliance report, and the barter screen, the no-session map and a respawn's open hand made to agree with the verbs.

**Release measurements (T14).** `scripts/run_tests.py full --limit-minutes 240` on Windows, 2026-11-30: 9332 passed, 29 skipped, 0 failed in 39.5 min (parallel phase 8820 passed, 14 skipped in 28.7 min; serial phase 512 passed, 15 skipped and 1 failed in 10.6 min; the failure, `tests/test_admin_model.py::test_a_worker_restarted_for_another_reason_during_the_drain_boots_under_the_old_file`, passed on the automatic solo re-run and is the run's one FLAKY line), against v0.25.0's 93.0 min. Client: 909 tests in 58 files. The three slow social files passed on this branch. The day-180 save: `SAVE_SIZE_MEASURED`'s attentive pin (843,415) is v0.24.0 T11's figure and the test asserts a bound, not equality; T4 measured 864,175. Seed-7 romantic-voice attentive day-60 saves at v0.25.0 (b4542f8), before T1 (0b7a0db), after T1 (fed90a8) and at the release head are 651,332, 651,332, 651,333 and 651,332 bytes (the one byte is a real-clock float's repr; archives identical at 2,162,396), so nothing between v0.25.0 and this release moved the state, and the gap to the pin predates v0.25.0 (T11's figures predate T14's `waking` fix, `engine/social/windows.py`). The pin is left as measured; the full run does not print the size under xdist.

### Added

- **Studio's Runs tab (v0.26.0 item 5, T11; spec §6.1, §6.5, §6.6)**: five Studio routes, mounted only with the rest of Studio (`CLOCKWORK_STUDIO=1`, so absent in hosted mode, which refuses Studio at startup): `GET /api/studio/runs/<slug>` (the story's saves: id, name, turns, last played, `branched_from`, and whether the story is a phone story), `GET .../<save_id>/turns?from=&to=` (journal rows paged at 200 with receipts, negotiation and evaluation reduced to markers: refused, flag, retry, fallback, pivotal, checkpoint), `GET .../turns/<n>` (the full row, its narration joined from `transcript.jsonl`, the receipt summariser's lines and `checkpoint`) and `POST .../branch` and `.../whatif` over `engine/persistence/replay.py`, whose refusals ("Turn N has no checkpoint", the phone story's) come back as a 400 with the engine's own words. A save id goes through the store's own rules (a separator or `..` is a 400, a missing save a 404). The client: a **Runs** switch in Studio's header, `Runs.jsx` (saves, a timeline windowed past 500 rows), `TurnPanel.jsx` (Intent, Receipt with raw JSON behind a button, Evaluator, narration; What-if wherever a checkpoint was kept, Branch only for a story that is not a phone story) and `NegotiationDiff.jsx` (proposed to committed), five fetchers in `ui/src/core/api.js`, and the rebuilt `dist`. `tests/test_studio_runs_api.py`, `ui/tests/studio-runs.test.jsx`. No golden moves (`app_shape.json` holds no Studio route).
- **The turn journal and checkpoints, with branch and what-if (v0.26.0 item 5, T10; spec §6.2-§6.4)**: `engine/persistence/replay.py` (new) keeps, as flat files in each save's own folder (so `SaveStore.delete`, `reindex` and the hosted purge delete them unchanged), `turns.jsonl` (one row per narrated turn: the offered and chosen choices, `intent_resolved`, receipts, evaluation, negotiation, governance, quest events, finish reason, retries, the narrator call's model and profile, the tick's hours, the rng counters before the choice, `checkpoint`, `pivotal`, `counterfactual: {score}`; no narration; rotated at `replay.journal.max_bytes` 8 MiB keeping 2) and `checkpoint-<n>.json.gz` (the pre-intent `to_save_dict` and ledger, gzipped with mtime 0 so equal content is equal bytes), thinned at write time to every turn of the last 50, every 10th back to n-500, every 50th before, turn 1 and every pivotal turn (recorded flat in `pivotal.json` beside the save, written atomically, read at each thinning), capped at `replay.checkpoints.max_files` 200 (oldest thinned dropped first, one exact path at a time). `default_state.run_turn` takes the capture once (the counterfactual pass's when it took one) and builds a `default_state.TurnRecord` beside the payload, never in it; `_autosave(turn=)` writes the row and checkpoint after the transcript line, only on a `SaveStore` that keeps files with `replay.journal.enabled` (default true), never in hosted mode; a phone save, a phone action and a harness store (`keeps_nothing`) write none and take no capture. `replay.branch` writes a new save (new save and session ids, the ledger as it stood) from a checkpoint with the transcript and journal rows before it and `branched_from` in its index row (`SaveStore.mark_branched`) and in a flat `branched_from.json`, from which `reindex` and a save after the index bound pruned the row restore it, reading the original folder only; a phone story's branch is refused ("Branching a phone story is not wired", a docs/GOVERNANCE.md row). `replay.whatif` forks the checkpoint twice, applies the taken and an offered intent, steps both 1-14 days under `forking()` and returns `fork.diff`'s deltas with three banners; nothing is saved. Both refuse another story's save ("Activate <story> first") and hosted mode ("Branching and what-if are local only"); a turn with no checkpoint is refused in the engine's words, a phone story's saying it keeps one every 5th world turn. Studio's routes and Runs tab are T11's. Golden sanction **S27** adds exactly `turns.jsonl` and `checkpoint-1..4.json.gz` to each recorded run's save tree (`save_tree_clockwork-dark.json`, `save_tree_hue-and-cry.json`; their contents in `tests/fixtures/local_mode_sanctions/`, `save_tree` now reading `.json.gz` decompressed).

  **Measured (spec §6.3)**, capture + gzip + write on this workstation: the flagship 2.0 ms median over 20 writes both on a new game (gzip 1,731 bytes) and on the v0.25.0 mid-levy save (1,910 bytes), under the 5 ms budget (asserted only under `CLOCKWORK_FORK_COST_BOUND=1`); HUE & CRY 8.7-9.9 ms median (9.9-12.0 KB gzipped: a new game, the v0.25.0 save, and a state stepped 12 days headless), over the flagship's 5 ms budget, under the spec's 15 ms line. The ceiling per save: the journal 24 MiB (8 MiB x 3 files), checkpoints at most 200 (about 0.4 MB for the flagship, 2.4 MB for HUE & CRY, 18 MB for READ RECEIPTS at day 60). READ RECEIPTS' day-60 state (`tests/test_social_turn_cost.py`'s builder): **52.8 ms median, 91,122 bytes gzipped**, over the 15 ms the spec allows, so `replay.checkpoints.every_phone` is **5** (a phone story checkpoints, and captures, every 5th world turn; the others write a journal row only). The default `simulate_social.py` report (6 sessions, 2 seeds, attentive, 15 s) is byte-identical before and after but its wall-time line: the harness store keeps nothing.
- **The barter screen agrees with the verbs** (v0.26.0 T8, spec §16.1, §16.2, §16.7): `GET /api/trade`'s `buys` are what the `sell` verb offers and the engine would take (`intents._sell_rows` filtered by `trade.quote`, priced at the quote), and each `sells` price is the quote's `unit_price` (list price only when no quote), so the screen shows what the skill charges. `default_api.vendor_tokens` numbers every listed vendor once (the real id once met, else `v<index>`); `/api/intents/overlay` (`overlay_offer(state, ledger)`) writes a stranger's `buy`/`sell` row with that token and names them as `/api/trade` does, and `resolve_overlay_intent` maps a token back to the real id (a token that matches none is refused as stale; the player's sentence keeps the stranger unnamed). `intents._buy_rows`, `overlay_targets` and `describe_overlay_intent` take an optional `vendor_name`; `legal_intents` never passes it. Golden sanction **S25** moves exactly the flagship's `/api/trade?session_id` recording: the caravan master's `buys` gain the road bread (1 crown, 2 carried) and ten of his `sells` prices move to their quotes. Closes three docs/GOVERNANCE.md rows.
- **`scripts/simulate_social.py --voice corpus`** (v0.26.0 T1, spec §3.5): a claimful stub voice (`CorpusVoice`) whose one bubble is a texter row of the agreement scope corpus, drawn on the harness's own stream (`harness.corpus_voice`), so the agreement checks' retries and fallbacks can be measured. Not in `VOICES` (never in `--voice all`), never the default: `FULL_MEASURED` and every pin are unchanged.
- **Forks of a captured turn (v0.26.0 item 4, T5; spec §5.1, §5.2, §5.7)**: `engine/game/fork.py` (`capture`, `fork`, `forking`, `apply_intent`, `step`, `cut_hours`, `diff`, `score`, `Delta`, `SIGNALS`) and the leaf `engine/game/forkstate.py` (`FORKING`, a `ContextVar` classified `per_context`; `ForkEscaped`; `guard`; `survival_held`), the machinery T6's counterfactuals build on. A fork is the capture rebuilt (`GameState.from_dict`, `StoryLedger.from_dict`) under a `fork-<hex>` session id, stepped in fixed cuts (`world.tick_hours` clamped to [1, 24], 1 for a story that ticks nothing) with `QuestEngine.evaluate` once per in-game midnight crossed and never `WorldSim.on_tick`. Under `fork.forking()` every session-reached side effect raises `ForkEscaped` (one guard line, the entry point's first statement: `SessionStore.create`, `resume` and `_build`, `default_state._autosave`, `SaveStore.save`, `engine/social/saves.py::mark_dirty`, every media submission (`MediaQueue.enqueue`, `ImageWorker.submit`, `SpeechWorker.submit`, `MediaJobWorker.submit`), `FlaskScene.emit_to_session`, `LMStudioBackend.chat` and `chat_stream`, `backend.chat_probe`); `clock.advance_time` skips `survival.tick` and `encounter.check_death`; and `dice.roll_dice` with no world stream raises instead of using `_UNSEEDED`. Outside a fork each costs one `ContextVar.get` and no recorded byte moves (no sanction). Read against the code: the clock-beat prefix is `clocks.BEAT_FLAG_PREFIX` (`clock_beat_`, as the brief sketched; no caller passes another); a `stage` delta is a stage COMPLETED in one fork only, every index below `QuestProgress.stage_index` (the stage in play, bumped past the last on completion), not the in-play index the sketch compared; custody is `state.law["custody"]` and a `moved` row's words its `text`, as sketched. The flagship's seven days stepped in 24-hour and in 1-hour cuts agreed on every world signal, so `CUT_DEPENDENT` keeps only the two recorded paths (`moved`, `clock`). What a fork does not run is two new docs/GOVERNANCE.md NOT WIRED rows; docs/DESIGN.md has a Forks section.

- **Counterfactual echoes (v0.26.0 item 4, T6; spec §5.3-§5.6), the flagship only**: `engine/game/counterfactuals.py` (`spec`, `wanted`, `capture_if_needed`, `classify`, `may_compute`, `keep`, `run_pass`, `render_lines`) over T5's forks. A story opts in with a `counterfactuals:` block in its epilogue index (`horizon_days` 1-14, `max_alternatives` 1-2, `max_shown` 1-2, one template per signal); with none nothing is captured, forked, saved or shipped. `run_turn` takes the pre-intent capture after the background tick and gossip and before `execute_intent`, only when the chosen intent's previous payload offered another intent (`session.last_turn`, read before it is replaced), and runs the pass after `_evaluate_quests`, before the choices and the payload, each in a `try` that logs and keeps the turn. A turn is a candidate when its intent resolved, another offered intent is still legal on a fork of the capture, and it is (b) a door (the chosen beat carries `ending_lock`, or an ending's tier moved), always computed; (a) a `pivotal: true` beat chosen or stage completed (read from the progress records, so the payload's `quest_events` keep their shape); or (c) a thread, arc, faction band or doom phase moved. Of (a) and (c) one a day, (a) outranking (c), the day and class kept in the state so a resume cannot re-open it. The taken road and up to two others are each stepped `horizon_days`; the alternative scoring highest against the taken fork (ties to the earlier, 0 keeps nothing) becomes a receipt (`{turn, day, horizon_days, projection: engine, score, taken, not_taken, deltas}`), its labels the engine's (`intents.player_label`, else the catalogue's), never the narrator's. `GameState.counterfactuals` (`{kept, day, class}`, popped from the save while empty, like `social`; not in `to_client_dict`) is written only by the new engine-only `counterfactual` effect (`keep`: the top two, a newcomer replacing the lowest only if strictly higher, ties to the earlier turn; `mark_day`), in `effects.ENGINE_ONLY_EFFECTS` and `agendas.BOOKKEEPING_EFFECTS`. `Epilogue.counterfactuals` holds at most `max_shown` lines, highest score first, each worded by the template of its strongest delta (`{not_taken}`, `{ending}`, `{phase}`, `{faction}`, `{band}`, `{text}`, `{day_end}`). `{not_taken}` is the engine's own button words for the option (`counterfactuals.phrase`, fix round 1: "Set out for <place>" for a road, `intents.ENGINE_CHOICE_WORDS` for a verb with no target, else `intents.describe_intent`), and an option it can name only by its raw id (a forage node) is not taken as an alternative; the flagship's templates quote it (`Had you chosen “{not_taken}” instead, ...`); `to_dict` writes the key only when a line exists, so every other epilogue is unchanged. `deck.bound_beats` keeps `pivotal` only when authored. The validator checks the block four ways (`validation.counterfactual_block_problems`: known fields and signals, the clamps as errors, no legacy event slot in `schedules.yaml`, no `paths.social`) and that `pivotal` on a beat or a stage is a boolean (`validation.pivotal_problem`). Core's `Ending.jsx` draws a `counterfactuals` block (the echoes' markup without a speaker; `story?.beginLabel` so a null story draws too), and the committed `dist` is rebuilt; no flagship UI file changes and the gallery carries nothing. The flagship's templates and `render_order` are its own CHANGELOG's. Three docs/GOVERNANCE.md NOT WIRED rows (phone stories, legacy slots, HUE & CRY); docs/STATE.md, AUTHORING.md (`pivotal:`, the block) and HOSTING.md (the pass's GIL time).

  **Measured.** Cost: a hand-built three-road flagship candidate is exactly 252 clock steps at every seed (3 forks x 7 days x 24 / 2.0, `tests/test_fork_cost.py`), median 136 ms and p95 154 ms over 20 seeds on this workstation. The doors harness does not drive `run_turn` (its policies answer cards through `director.resolve`), so the distribution was measured, outside the suite, by projecting each card a policy answered from a menu of two or more beats, the chosen beat against up to two others, through the same `classify`, `apply_intent`, `step`, `diff` and `score` (seeds 0-39, all eight policies, cap 1,000): 1,462 such answers, a projection median 69 ms, p95 91 ms, at most 278 ms (168 steps with one alternative, 252 with two). 305 of them were computed candidates (259 doors, 46 structural, no authored: no shipped beat or stage is `pivotal`), and 149 of those kept a non-zero score: 2 (42), 3 (51), 5 (14), 11 (36) and a few 1, 4 and 6; median 3, p95 11. The strongest delta was a standing in 99, an ending further off in 48 and a `moved` line in 2; over all 1,462 the deltas seen were standing 202, `moved` 155, `stage` 110 and `ending_further` 48, never a phase, thread, clock or Law delta in seven days. No projection had two stage deltas, so the carried point that two stages (3 each) would outweigh an ending (5) did not arise; where a stage and an ending differ together (36, `S2_pay_it`) the ending names the line. The weights are kept as the spec's first values. Doors often keep nothing: `W1_the_list`, `J1_the_pin` and `Q1_tell_her_or_dont` scored 0 every time, and `H1_the_question` in 50 of 80: locking an ending against a beat that locks nothing leaves the world walking on alike for seven days, since a fork deals no card and the lock moves no signal (`tests/test_counterfactuals.py` holds the Hearth's case). Every captured turn, candidate or not, also pays the capture, one fork, `classify` and the legality check (fix round 1, measured over 40 repetitions each): on the v0.25.0 flagship saves (`tests/fixtures/v025_saves/`, about 6 KB captured) a median 3.6-9.4 ms (p95 3.7-9.9 ms), the capture itself 0.4 ms; on a doors-harness state at its end (seed 0), `witness` day 42 (21 KB) 7.6 ms median, 8.1 ms p95 (capture 0.7 ms), and `marcher` day 28 (21 KB) 36.5 ms median, 44.8 ms p95 (capture 1.0 ms; the rest is `classify`'s two `endings.eligible` reads and the catalogue). The local-mode golden did not move: the recorded run has no computed candidate (no sanction used).

- **Per-model compliance records and report (v0.26.0 item 6, T7; spec §7)**: `engine/telemetry/compliance.py` keeps, one JSON line each in `<storage.root>/telemetry/compliance.jsonl`, results the engine already computes, joined to the role, profile, provider and model that produced them. No new evaluator, check or heuristic, and it is mechanical agreement (an intent declared and honoured, a grammar kept, a receipt agreed with), never a content judgement (rule 12). `compliance_context(role, story=, turn=, session=)` sets a `ContextVar` (roles `storyteller`, `assistant`, `character`, `planner`, `texter`, `scene`, `world`, `summarizer`, `draft`, `probe`; a call outside any is `unknown`, never dropped); `carrying` takes it into a pool thread as the `planner` (`pipeline._gather`, both paths, beside `carrying_held_lane`). Kinds: a `call` from `engine/llm/backend.py` for every HTTP request (`chat`'s two routes, each retry net's request with its `net`: `reasoning_off`, `measured_room`, `think_false` on Ollama, and `recover_starved`'s; `chat_stream`, a stream the caller closes early recorded as an `error`; the ladder probes and `chat_probe`, role `probe`, its raw diagnostic post included) with the transport, the rung read off the request's own `response_format` (never a probe), latency, token counts (`null` where `LMSResponse` holds 0), finish reason, `starved` and an outcome (`ok`, `starved`, `unparsed`: a grammared answer that is no JSON object, `error`, `unavailable`); a `turn` from `default_state.run_turn` after the oracle (the narrator's role: `scene` in a phone story's in-person scene, `world` for its world narration, else `storyteller`; the negotiation, the storyteller, the character and the companion each in their own context): `EvaluationResult.to_dict()`'s subscores and pass with each note as its rule code (`evaluator.NOTE_CODES`, `note_code`: the fixed notes by text, `cast_note` and `continuity_note` by their builders' shape, any other `other`), `retries` and `retry_reasons` (`cut_short`, `evaluator`, `prose_check`: `StorytellerTurnResult.retry_reasons`, new, never in `to_dict`), the fallback (`llm_unavailable`, `scene_receipts`), the governance rule ids, `intent_declared`, `intent_resolved`, the narrator's own `choices` and `choices_without_intent` (counted, never read), `schema_valid` and `conformed_away`; a `reply` for each voiced reply (attempts, the failed check names, `first_pass` / `corrected` / `dropped_bubble` / `fallback`): `voicing.voice(snap, llm_fn, trace)` fills a trace and writes nothing (`voicing.reply_record` turns it into the fields), `_one_call` keeps the row on the pass (`VoicePass.reply_records`), and `voicer.run_pass` writes it under the `texter` context only after the call's admission is released and the VOICE turnstile let go (`_write_reply_records`, fix round 1: the record's file I/O inside the held window could move which due messages share a burst), its recap the `summarizer`'s; a `scene` from `ProseCheck.record` (its drafts' failed check names, `first_pass` / `corrected` / `fallback` / `no_model`). The summarizer (`summarize_with`) and Studio drafting (`scripts/author.py::_complete_json`, role `draft`) enter their roles. A `call` leaves its provider, model and profile on the live context, so the turn, reply and scene records name the model that produced them; the payload is unchanged (`retries`, `model` and `profile` are recorded beside it, never in it). Every string is from a closed set or reduced at the writer whatever a caller passed (I8): `model_name` keeps a server id's last path component (80 characters at most), `finish` maps into `stop`, `length`, `tool_calls`, `content_filter`, `none` or `other`, `conformed_away` names a dropped key only when it is in `schemas.KNOWN_TURN_KEYS` (new: the turn schema's own property names, `PARSE_DEFAULT_KEYS` and `tool_calls`), check names come from `agreement.CHECKS` and the voicer's two, and the session is `session_hash`: 12 hex digits of SHA-256 under a per-root salt (`<storage.root>/telemetry/compliance.salt`, 32 random bytes made on first use with `O_CREAT | O_EXCL`, mode 0600, so workers racing on one root make one salt and the loser reads it; double-checked under a leaf lock, re-read when the root moves). The hash is computed at a context's first record, never at its entry, so entering a context costs no I/O: a first build that hashed on entry read the salt at the start of a hosted voicing pass, and that much delay moved which due messages shared one burst, so the scripted run's voice note was withdrawn (`tests/test_admin_no_play_text.py` found it). `conformed_away` is on the `turn` record, not the `call` the spec's table names: the backend never parses a turn, `storyteller.conform_turn` does. Hosted mode writes one file per process (`compliance-<slug>.jsonl`, the supervisor's `CLOCKWORK_GAME`; `compliance-frontdoor.jsonl` from `CLOCKWORK_BUS_ROLE`). The file rotates past `telemetry.compliance.max_bytes` (16 MiB, new in `config/default.yaml` with `enabled: true` and `keep: 4`) through `engine/persistence/jsonl.py` (one try per move inside the writer, so a reader holding a file defers the rotation instead of holding the lock; new: `rotated_path`, `replace`, `rotate` moved out of `engine/hosting/audit.py`, generalised by file name and returning what happened for the caller to log, which `audit.py` now imports, its words and behaviour unchanged; and `append_rotating`, which never raises). The suite's owner-storage guards (`tests/conftest.py`'s audit hook and session snapshot) watch `<root>/telemetry/` too. Two new leaf locks (`compliance._WRITE_LOCK`, `_SALT_LOCK`) in `engine/locks.py`, `tests/lock_order.py` and `renew_after_fork`; the module's three `ContextVar`s are `per_context` rows. `enabled: false` writes nothing and makes no salt; `compliance.switched_off()` turns it off for one context, which `scripts/simulate_social.py::_quiet_summaries` enters for every run (I13: the harness's own layer is a context, not a config overlay, because the overlay is the story activation's). `scripts/compliance_report.py` (new; `--since`, `--story`, `--role`, `--by role,profile,model`, `--json`, `--path`) reads `compliance*.jsonl*` line by line, skips and counts a malformed line, and prints one row per group: calls, turns, replies, scenes, schema pass (over grammared calls, rung 1 or 2, that came back `ok`, `unparsed` or `starved`), turns that parsed, evaluator pass and subscore means, retries per turn (mean, p95) and top reasons, fallback rate, refusal rate, the share of choices with no intent, reply first-pass / corrected / dropped / fallback with the top three failing checks, scene first-pass, starved, nets fired, latency p50 / p95 (nearest rank over sorted whole numbers) and output tokens with the reasoning share; it runs no model and writes nothing. No request byte moved (the LM Studio golden) and the local-mode golden did not move (its capture already asserts it writes nothing outside its temp root): no sanction used. The hosted file name reads `registry.GAME_ENV_VAR` and, in the hosted branch only, `bus.BUS_ROLE_ENV` (one spelling of each), and T5's `forkstate.FORKING` `ContextVar` is renamed `forking` (was `clockwork_forking`, which that test refused). docs/MODEL_SERVERS.md § The compliance report, docs/HOSTING.md § The compliance record, docs/DESIGN.md, and a docs/GOVERNANCE.md NOT WIRED row (compliance in the admin panel). The off-switch check (spec §3.5 item 4), run at the release (T14): AGENTS.md's default report (`simulate_social.py --game read-receipts --sessions 6 --seeds 10 --policy attentive --model-seconds 30`) in a scratch worktree at dfb2d45 (before T7) and at the release head, diffed ignoring the wall-time line: **byte-identical** (147 s and 146 s). The harness's switch is also asserted in `tests/test_compliance.py`.

### Changed

- **The no-session atlas keeps every secret place; a respawn closes the open hand** (v0.26.0 T9, spec §16.3-§16.6; sanction S26). `locations.is_known(None, <secret place>)` is now False (it was True: a codex opened with no session knew everything). It reaches every caller that passes None: `default_api.codex_places(None)` and its `_roads(None, ...)` (the sessionless map no longer lists the flagship's `the_works` and `the_join`, HUE & CRY's `the_undercroft`, `rooftop_road` and `old_bell_tower`, or a road to any), and `codex_souls(None)` (a declared soul whose home is a secret place has its home blanked; no recorded soul lives in one); `map_points(None)` returns `{}` before any `is_known` and is unaffected. No play path passes None (`engine.py`, `intents.py`, `interceptors.py`, `default_state.py`, `simulate_hoard.py` all hold a state). THE LONG CON's `the_drying_room` is secret too and has no local-mode fixture, so no recording moves for it. `engine/content/director.py::abandon(state) -> str` (`""`, `"unspent"`, `"ended"`) is called by `encounter._check_death_inner` before its `end(state)`: a hand with no card answered is un-spent (`deck_played_<deck>`, and for a forced deal `scene_played_<first card>` and `scene_played_<deck>`, cleared through `apply_effect`, never any other card's flag), an answered one ends spent. `encounter.check_death(state, *, ledger=None, keep_hand=False)`: `director.resolve` passes `keep_hand=True`, so a card's own death keeps its path and `resolve` closes the hand afterwards, as before. Writers of `location_id` in `engine/`: `encounter._check_death_inner` (the respawn; abandon runs before it), `effects._e_arrest` (moves the player to the gaol; a card's beat may run it and the hand CONTINUES there, by design), `Engine.move_to` (a move: no card owns the turn, `scene_owns_turn` refuses travel; a hand left open by one is the GOVERNANCE row), and READ RECEIPTS' `social/world.py` (no director hand). S26 in `tests/test_local_mode_golden.py` removes the secret places and the roads to them from the no-session `/api/codex/places` of the flagship's and HUE & CRY's `story_routes.json` (S27 is not issued yet: checkpoint C1 decides item 5). `tests/test_resume_open_encounter.py` pins that the road floor never fires inside an encounter, card, job or cell (canary-checked: both `_floor_rows` early returns reverted fail it).
- **Heavy-first scheduling for the parallel phase (v0.26.0 item 3A, spec §10.1)**: `tests/tiers.py::HEAVY_UNITS` weighs, in whole minutes, the sixteen units the v0.24.0 release run measured over 50 s (a node id, or `<file>::<fixture>` for a module-fixture group, the name `tier_plugin.xdist_groups` gives it); it changes no tier, timeout or selection. Under `--dist loadgroup` the controller's scheduler is `tests/tier_plugin.py::HeavyFirstScheduling` (a `LoadGroupScheduling` subclass returned by `pytest_xdist_make_scheduler`; any other `--dist` and a serial run keep xdist's own): the queue holds the heavy units first, by weight descending (ties by scope), then the rest in xdist's order, so the first deal gives the heaviest W units to the W workers; a worker holding a pending heavy unit takes the first light unit in the queue instead of the head, so while light work lasts no worker holds two, and a worker done with its heavy unit takes the longest one left. When no light unit is left the rule yields (T3 fix round 1): an xdist worker runs a test only once another index or its shutdown is queued behind it (`remote.py`, `run_one_test`), so the first build, which made such a worker wait, hung any run whose light work ran out before its heavy units did (a heavy-only selection, or a run's tail); now a worker waits only while it holds two or more pending tests and otherwise takes the queue's head. A crashed worker's heavy units go back ahead of the light work (xdist re-queues them at the back), each unit's weight is computed once, and the hook stands down to xdist's own scheduler under an xdist minor its copied `schedule` steps were not checked against (`tier_plugin.XDIST_CHECKED`, 3.8). A unit's weight is its scope's plus its tests', each key counted once (`tier_plugin.unit_weight`). `run_tests.py full` now prints `--durations=50` (was 25; `fast`, `files` and the solo re-run keep 25), and every run's summary lists each `--durations` line over 120 s whose node id and group are not `HEAVY_UNITS` keys under `add to HEAVY_UNITS (advisory; only the slowest N are seen):` (`run_tests.unlisted_heavy`), a printed line, never a failure. The fixture keys were confirmed from a real `loadgroup` run's node ids (`--collect-only` prints no `@group` suffix, so the measured run's log was read instead): `tests/test_simulate_thief.py::measured_living`, `::measured_collisions`, and `tests/test_hue_and_cry.py::measured_living`, `::measured_law`, `::measured_agendas`, `::measured_scrounge`, `::measured_acts` each appear as their tests' `@<group>`, unrenamed. Measured once (spec §10.4, without the three slow social files): `run_tests.py files tests/test_social_turn_cost.py tests/test_simulate_thief.py tests/test_hue_and_cry.py --workers 6 --limit-minutes 60`, 564 passed, wall 13.8 min (829.3 s), bounded by the turn-cost pin alone (811.1 s). The log says `scheduling tests via HeavyFirstScheduling`, and the first six units started were the subset's six heaviest: rows 3, 6 and 11 (the turn-cost pin, the thief's `measured_living` 348.3 s setup, `measured_collisions` 188.8 s) on gw0, gw1 and gw3, the Hue & Cry `measured_living` (146.0 s), `measured_law` (79.5 s) and `measured_agendas` (76.4 s) on gw2, gw5 and gw4. The basetemp's `popen-gwN` folder mtimes, from the 02:00:06 start: gw4 02:03:40, gw5 02:03:58, gw2 02:04:00, gw3 02:04:03, gw1 02:05:57, gw0 02:13:40 (a folder's mtime is its last entry's change, so it is a worker's last temp write, not its exact finish). The save-size rows (1, 2 and 4) are measured by T14's release run; that they never share a worker is proved by the unit test.
- **READ RECEIPTS' per-action caches (v0.26.0 item 3B, spec §10.2)**: engine changes whose motive is the suite's runtime. Each cache is a pure function of its key and the active story's social data, returns an immutable value, and (but B3, which reads no story data) is an `engine/games/caches.py` `LRU_CACHES` row, so a story activation starts it cold; each has its `tests/fixtures/module_state.yaml` row. B1: `apps._labels(table)`, `{id: label}` per population table (a `MappingProxyType`, the first row of an id winning as the scan's did), which `apps._label_of` reads instead of scanning the table per label. B2: `agreement._phrases_table()`, relationships.yaml's lists normalised once (`_phrases` reads it; a name it does not hold is computed as before), and `agreement.name_forms` an `lru_cache(4096)` returning a `frozenset` (it reads `ordinary_names`, so it is cleared on activation; `_another_person` builds its contacts' forms from it). B3: `population._player_key_of(mode, age_from_discovery, sex, age_min, age_max)`, `lru_cache(256, typed=True)` on exactly the fields `_player_key` reads, the filter's two read fresh on every call, so it is pure on its key, reads no story data and is not an `LRU_CACHES` row (an unhashable value takes the old path). B4: `apps._order_indices(story, seed, app, day, size)`, the day's shuffle as positions into pool + overlap band (`random.shuffle` swaps by position with draws that depend only on the length, so it is the same permutation), `lru_cache(64, typed=True)`; `order` maps it to a fresh list (matching's "Likes you" pick shuffles what it is given) and `_scan` maps positions one at a time. B6, by the re-profile: after B1-B4 `media.ask_refusal` was 10.1% of the profiled run (16.1 of 159.5 s), of which its person's name (looked up on all 805,731 calls, said only in the "too soon" refusal), `apps.capabilities` and `apps.label` were most; the name is now looked up only when said, and `apps.capabilities` and `apps.label` are `lru_cache`s per app name. A cache keyed on the person's state (stage, this episode's asks, the cap key) was not built: its key costs what the check does. `apps._labels`, `_phrases_table`, `capabilities` and `label` are warmed (`caches._warm_social_tables`, for a story declaring `paths.social` only); `name_forms`, `_player_key_of` and `_order_indices` are `locked` (functools' own lock; nothing to warm). B5 (one `phone_block` build shared within an action) was measured and dropped: over the save-size harness's first 5 days (seed 7, attentive, 474 phone actions, 1,121 builds: 474 `_run_mechanics`, 560 the harness's `_rebuild`, 86 `run_turn`), the one in-action pair (`_run_mechanics`, then `_rebuild` after voicing) gave equal payloads in 354 of 474 actions and had no `apply_effect` between in 166, so no pair is provably equal. Measured on `scripts/simulate_social.py --day-save 20 --policy attentive` (seed 0) under cProfile:

  | Profiled day-20 run | before | B1-B4 | B1-B4 and B6 |
  |---|---|---|---|
  | total (wall) | 213.0 s (215 s) | 159.5 s (159 s) | 131.6 s (131 s) |
  | `payload.phone_block` (4,773 builds) | 102.4 s, 48.1% | 74.8 s, 46.9% | 59.2 s, 45.0% |
  | `messaging._offered_asks` (281,873) | 39.3 s, 18.5% | 38.8 s, 24.3% | 25.4 s, 19.3% |
  | `apps._scan` (18,078) | 23.0 s, 10.8% | 3.3 s, 2.1% | 3.0 s, 2.3% |
  | `agreement._phrases` | 21.8 s, 10.2% | 0.0 s | 0.0 s |
  | `population.profile` | 20.8 s, 9.7% | 14.1 s, 8.9% | 9.7 s, 7.4% |
  | `apps.order` | 20.5 s, 9.6% | 0.0 s | 0.0 s |
  | `agreement.name_forms` | 20.3 s, 9.5% | 0.0 s | 0.0 s |
  | `apps._label_of` (1,663,026) | 18.0 s, 8.4% | 0.6 s, 0.4% | 0.5 s, 0.4% |
  | `media.ask_refusal` (805,731) | 17.3 s, 8.1% | 16.1 s, 10.1% | 4.8 s, 3.6% |
  | `agreement._another_person` (1,521) | 15.8 s, 7.4% | 0.1 s | 0.1 s |
  | `population._player_key` | 10.6 s, 5.0% | 3.6 s, 2.3% | 2.3 s, 1.8% |

  The day-20 save's game state and its `phone_archive.jsonl` are identical before and after (only the real-clock fields, `last_active_wall` and the save's `updated_at`, and the run's ids differ, which can move `save.json` by a byte). The default report (`--sessions 6 --seeds 2 --policy attentive --model-seconds 15`) is byte-identical but its wall-time line: 29 s, now 18 s. The harness's day-180 save, run once after the caches (`--day-save 180 --first-seed 7 --policy attentive`, romantic voice, the save-size pin's form): `save.json` 864,175 bytes (`phone_archive.jsonl` 10,565,536) in 1,244 s of wall, against the 2,072 s the v0.24.0 release run measured for that param (under xdist, spec §1.3); for 9 of its 21 minutes it shared the machine with a 4-worker affected-files run. The bytes are not `SAVE_SIZE_MEASURED`'s attentive 843,415: that figure is v0.24.0 T11's, and the save has moved since (the pin holds a bound, 1,000,000, not the figure). That the caches moved none of it was shown on cheap saves, as the spec says, each pre-T4 save made from the same tree with the T4 engine changes stashed: seed 7, attentive, romantic voice, day 20 and day 60, the game state and `phone_archive.jsonl` identical before and after (`save.json` 320,953 against 320,951 and 651,333 against 651,332 bytes, the real-clock float alone), in 73 s against 51 s and 406 s against 286 s of wall (each pair run side by side). The release's `full` run (T14) is the measurement of record.
- **The best eight under the cap (v0.26.0 item 2, spec §4)**: `intents._capped` keeps the best `_MAX_OPTIONS` (still 8) rows by `(rank, walk position)` and returns them in their original order; at or under the cap nothing changes and no rank lookup runs (a rank may be a callable, called only over the cap). The five uncapped row builders (`_eat_rows`, `_buy_rows`, `_sell_rows`, `_work_rows`, `_craft_rows`) return `OptionRow(target, label, rank)`; `overlay_targets` still returns `(target, label)` pairs. Ranks, lower first: `buy` (carried 0/1, the vendor's own order, price); `sell` (tier: a fence's hot goods 0, a quote the vendor takes 1, a refusal 2; then the higher price); `eat` the most filling (negative hunger); `work` the higher `expected_wage`; `craft` an output not carried first; `forage` the node used fewest times; `case` the most unknown lines; `burgle` the fewest unknown; `discharge` the sooner due day. `check`, `flag`, `challenge`, `set_piece`, `flashback`, `job`, `lift`, `guise`, `bargain`, `card` and `travel` keep walk order (`travel` was never capped). Only NEON CITY's `buy` was over the cap in the recorded runs, so no golden moves; the isolation test sanctions its 21 recorded neon-city entries (`rain_shell` out of the eight, `sump_coffee` in), checking that the counts and every other verb stand. No shipped story draws a validator advisory. `validation.check_option_overflow` advises (warning) on a menu card of more than eight beats and a place of more than eight set-pieces. Measured: `_sell_rows` on a 40-item pack at Marrow's counter (HUE & CRY), median of five calls 108 ms (`tests/test_intent_ranking.py`).
- **The agreement checks read a negation and a subject in the claim's own clause (v0.26.0 item 1, spec §3)**: `NEGATION_WINDOW` (the three words before a claim phrase) is gone from `engine/social/agreement.py`. A comma, a semicolon, a colon, a dash or a coordinator (`CLAUSE_BREAK_WORDS`) ends a clause (`_Clause` remembers where `_norm`'s marks were; `_scope`). Site A, `_negated`: the LAST negation in the clause that is not an idiom ("can't wait", "don't worry", "never mind", "not me", "not only", "not gonna lie"; `NEGATION_IDIOMS`) cancels the claim, unless an I/we/you word after it (`FIRST_SECOND`) with no complement word between (`COMPLEMENT_WORDS`: think, sure, able, going, ...) has opened a new clause. Sites B-E (`_someone_else`, `_promise_hits`' who, `_third_party`, `_someone_elses_arrival`) read the person-word NEAREST before the hit in its subject scope (`_subject_scope`: a subject carries over "and"/"or", `SUBJECT_BREAK_WORDS`); "my" is someone else only before a relation (`RELATION_WORDS`, a closed list; "my mum's" by its stem), so "my sister keeps saying see you tomorrow" is hers and "finished my shift see you tonight" still fails `plan_claimed`, and the arrival check's bare-"my" rule is gone ("I'll bring my charger, I'm here" fails). Site A also reads the PLAYER's typed words (`promises.phrase_match`, `plans.on_player_text`): "I don't think I'll be running late" no longer extends a plan, and "can't wait, I'll message you tonight" records the promise its shipped phrase makes (the corpus's P4 says "text", which `promises.yaml` does not ship; it is measured under the test's overlay, below). A clause also breaks at a colon only outside a clock time ("7:30" is one word, review fix round 1), and `commitment_claimed`'s clauses (`_step_claim`) break where the scanner's do, a dash or a colon included, not at a comma or semicolon alone. Agreement is in no prompt, so no golden moves. Measured (spec §3.5):

  | Scope corpus class (rows meeting their expectation) | v0.25.0 (window) | v0.26.0 (clause) |
  |---|---|---|
  | N, long negations (site A) | 0/14 | 14/14 |
  | F, earlier-clause negations (site A) | 10/18 | 18/18 |
  | S, third parties in replies (sites D, E) | 5/10 | 10/10 |
  | R, `my <word>` (sites D, E) | 3/4 | 4/4 |
  | C/T, scene prose (sites A-C) | 16/18 | 17/18 (C4, the known miss below) |
  | P, the player's words (site A; P3/P4 under the phrase overlay) | 2/4 | 4/4 |

  By site: A fixed every N row, F2-F7, F10, F16 and the player's P1 and P4; B fixed C1 ("Her brother laughs and says see you tomorrow"); C moved no row; D fixed S2, S3, S5, S6 and S8; E fixed R4. The texter rows' "before" is T0's recording (`scope_before_v0250.json`); the scene and player rows were scored on a b4542f8 worktree. R2 ("see you at 8") and P3/P4 ("I'll text you tonight") use phrases READ RECEIPTS does not ship (`meet_claims`, `promises.yaml` `phrases.me.tonight`), so the corpus test lays them over a copy of the data (`tests/test_social_agreement_scope.py` `EXTRA_PHRASES`); no shipped value moved.

  | Per-check fixtures (`tests/fixtures/social_agreement/`) | before | after |
  |---|---|---|
  | bad caught | 85/85 | 85/85 (108/108 with the corpus's 23 rows) |
  | good passing every check | 109/109 | 109/109 (130/130 with the corpus's 21 rows) |

  | `simulate_social.py --voice corpus`, 6 sessions, 2 seeds, attentive, 15 s, per 1,000 replies | v0.25.0 (756 replies) | v0.26.0 (747 replies) |
  |---|---|---|
  | agreement failures (every check call) | 527.8 | 440.4 |
  | of them `plan_claimed` / `commitment_claimed` / `promise_claimed` / `media_claimed` / `arrival_claimed` | 256.6 / 144.2 / 97.9 / 29.1 / 0 | 195.4 / 148.6 / 54.9 / 37.5 / 4.0 |
  | correction retries | 387.6 | 328.0 |
  | dropped bubbles (a one-bubble voice drops to the fallback) | 0 | 0 |
  | fallbacks (two failures) | 140.2 | 112.4 |

  The default voice's report at the same scale is byte-identical before and after (the run's wall-time line aside): 677 replies, 1,376 check calls, 0 failures. The replays' and the harness's player texts (`tests/test_rr_playtest_replay.py`, `tests/test_social_replay.py`, `scripts/simulate_social.py`) hold no claim phrase at all, so none moves in either direction (M13). Known miss: READ RECEIPTS' `negations` lacks "doesn't" and five more (a deferred row, docs/GOVERNANCE.md and CLAUDE.md).

### Fixed

- **The whole-branch review's findings (v0.26.0 T13).**
  - The texter's model calls are recorded as the `texter`'s again (I1): `voicer.run_pass` runs every reply's call under ONE `texter` compliance context, its session hashed before the turnstile is first tried, so a `call` record names role, story and session and leaves the provider, model and profile for the `reply` records, which are still written with `record_in` after the turnstile is let go (T7 fix round 1 had dropped the context, so texter calls were `unknown` and replies named no model). The recap's `summarizer` context nests inside it.
  - A turn's summarizer call (`_record_memory`) runs under a `summarizer` context carrying the turn's story, turn and session (M1); it had run after every context closed.
  - `fork.diff`'s `law` signal also reads the face worn's wanted band per jurisdiction (`wanted:<jurisdiction>`), as spec §5.3 says, in a story with a Law (M2); a Law-less story's deltas are unchanged.
  - Studio's branch and what-if routes answer any failure past the engine's refusals (a fork that met a guard, a malformed checkpoint) as JSON 500 with a logged reference, not Flask's HTML page (M4).
  - Docs: `SaveStore.mark_branched`'s docstring says `reindex` restores `branched_from` (M3); DESIGN.md's checkpoint ceiling and `config/default.yaml` say pivotal turns are kept past the 200 cap (M5); docs/HOSTING.md records that a `call` record is appended inside the inference slot (M7, kept).
  - Found by this task's run, not the review: on Windows the compliance salt was created without `O_BINARY`, so a 0x0A byte was written as CR LF and the file's salt differed from the one the process hashed with (a restart, or another worker on the root, hashed every session differently; `test_the_salt_is_made_once_per_root` failed when the random salt held a newline). `compliance._read_or_make_salt` now opens it binary.

### Tests

- v0.26.0 T13: `tests/test_social_voicer.py::test_the_texters_call_and_reply_records_carry_its_context` (drives `run_pass`; role, story, session, provider, model and profile on both rows), `tests/test_compliance.py::test_the_turns_memory_step_runs_under_the_summarizers_context`, `tests/test_fork.py::test_a_wanted_band_in_one_fork_only_is_a_law_delta`, `tests/test_studio_runs_api.py::test_a_replay_that_fails_past_its_refusals_answers_json_with_a_reference`, `tests/test_compliance.py::test_a_salt_with_a_newline_byte_is_written_as_it_is`; each failed before its fix.
- `tests/test_turn_journal.py`, `tests/test_checkpoints.py`, `tests/test_replay_branch.py` (new, v0.26.0 T10): one journal row per narrated turn with spec §6.2's keys and no narration; none for a phone save, a phone action, a harness store (and no capture), hosted mode or the switch off; rotation at the byte cap; a v0.25.0 save's journal starting at its next turn. The thinning policy over 1,200 turns and its cap; a checkpoint round-tripping the exact pre-intent capture; byte equality; pivotal turns kept; `SaveStore.delete` removing a save holding checkpoints, with the subfolder canary that makes it raise; the cost (the phone story's day-60 measurement is `slow` and opt-in, `CLOCKWORK_FORK_COST_BOUND=1`: a third day-60 build would add about 7.5 minutes to every `full` run). A branch equal to its checkpoint under new ids with the rows before it (rotated journal files included) and `branched_from` kept through a later save; the original folder byte- and mtime-identical; a phone story and another story refused; what-if under `forking()`, saving nothing, its horizon clamped and its banners. `tests/test_counterfactuals.py::test_a_story_with_no_block_takes_no_capture` switches the journal off, so it still counts the counterfactual pass's capture alone.
- `tests/test_compliance.py` (new): a call outside any context is `unknown`; an inner context inherits story, turn and session; an unknown role is `unknown`; `carrying` reaches a pool thread as the planner, and `pipeline._gather` (both paths) plans as the planner; the reducers (`model_name`, `finish`, `conformed_away`); `KNOWN_TURN_KEYS` holds the schema's and the parser's keys (`PARSE_DEFAULT_KEYS` equal to `_PARSE_DEFAULTS`); every literal note the evaluator writes (read off its source) has its own code, the two named notes by shape; disabled writes nothing and makes no salt; `switched_off`; rotation keeps `keep`; an unwritable append returns False; hosted file names; the salt made once per root and re-read after a restart; a starved call and its `reasoning_off` retry as two `call` records (rung, model reduced, tokens `null`); `unparsed` and `unavailable`; the request bytes equal with the record on and off; a stream's one record; a `turn` record's codes and the model it inherits; a real flagship turn's record; a voiced reply's (first pass, then two unparsed attempts and the fallback); the harness's `_quiet_summaries` turns it off. `tests/test_compliance_no_play_text.py` (new): spec §7.2's sentinel test (a sentinel in a finish reason, a model path, a dropped key and a note), the writer reducing whatever a caller passed, a READ RECEIPTS reply and a backend call, and a played flagship turn (narration, choices, an invented key, the player's name and action), none reaching the file. `tests/test_compliance_report.py` (new): every column on a synthetic file of two models and three roles, the filters, the percentiles and the script's output and footer, writing nothing. `tests/test_admin_no_play_text.py`: each hosted worker's own `compliance-<slug>.jsonl` holds turns and no sentinel, typed line or planted text.
- `tests/test_counterfactuals.py` (new): no capture and no key for a story with no block; the capture equals the state after the tick and before the intent, in `run_turn` too; no other offered intent, or an unresolved one, is no candidate; a sentinel in every offered label reaches neither the state, the receipt, the save nor the lines; a door is always computed, (a) after (c) is, (c) after (a) is not, and a resume on the same day does not re-open it; top-two retention and tie order; the effect is engine-only and the one writer (an unknown op refused); a receipt names only endings fork A shows; the pass is deterministic with the tick pinned; each class (a), (b), (c) classified, a door beat and a pivotal beat included; `bound_beats` keeps `pivotal` only when authored; the validator's four checks and the boolean; the flagship's lines from its templates, the strongest delta's template and `max_shown`; a door turn's own counterfactual in that turn's `ending` (the diff forced, the wiring real) and the Hearth's real projection keeping nothing; no epilogue key with nothing kept or no block (five stories). `tests/test_fork_cost.py` (new, `slow`): 252 steps at seeds 5, 7 and 1234; the p95 printed, asserted under 750 ms only with `CLOCKWORK_FORK_COST_BOUND=1`. `ui/tests/ending-counterfactuals.test.jsx` (new): the lines drawn with no story and beside the flagship's plate, nothing for an empty list. `tests/test_state.py`'s rich state carries `counterfactuals`; `tests/test_ui_contract.py` reads the epilogue's keys off one that carries a line (the key ships only then).
- `tests/test_fork.py` (new): for the six stories with no `paths.social`, two forks of one capture stepped seven days leave the live state's save dict, its `rng_counters` and the live ledger byte-equal and come out equal to each other, under a `fork-` session id; READ RECEIPTS forks too; each of the twelve guarded entry points raises `ForkEscaped` under `forking()`, called with empty arguments; survival ticks outside a fork and not inside; an unseeded roll raises in a fork; the cut is 2.0 for the flagship and 1.0 for a story that ticks nothing; 24-hour and 1-hour cuts agree on every signal outside `CUT_DEPENDENT`; `apply_intent` moves the fork, not the live run, and tags its receipts `projection: engine`.
- `tests/test_social_caches.py` (new): each READ RECEIPTS cache (B1-B4, B6) held to the computation it replaced, written out as it read before (labels for every card's job, place, photos and hobbies; every phrase list; name forms of the decks' people and edge names; the player's key over six players, an unhashable one included; the order on every dating app over five days; the top card read lazily against the scan over the reshuffle; each app's capabilities and label), to an immutable memo (a `MappingProxyType`, a `frozenset`, a tuple; a caller shuffling `order`'s list never moves the memo), and to the reset (`reset_all_caches` empties each and the next call recomputes); `media.ask_refusal` looks the name up only for the "too soon" refusal. The new names failed with `AttributeError` before the change (nine tests).
- `tests/test_heavy_scheduler.py` (new): `HeavyFirstScheduling` on fake workers that obey xdist's worker rule (a test runs only with a next index or the shutdown queued behind it; the controller's shutdown modelled once `tests_finished`), over a synthetic collection of light tests, groups and the sixteen heavy units: the heaviest W units land one per worker (W = 2 and 6), the whole collection runs to the end with each test sent once and no worker holding two pending heavy units while light work waits, a heavy-only collection runs to the end (W = 2 and 6, and three lone heavy tests on two workers), a worker done with its heavy unit takes the longest left, a crashed worker's tests are sent again with none lost and its heavy unit re-queued ahead of the light work, and the hook answers `None` for a `--dist` other than `loadgroup` and for an unchecked xdist. Canary-checked: the three heavy-only tests stall against the first build's wait (`stalled: queued {'gw0': [0], 'gw1': [1]}`); with the light-first rule off five tests failed, with the heavy-first queue off three. On a real xdist run of four heavy-only units (one test each of Hue & Cry's `measured_law`, `measured_agendas`, `measured_scrounge` and `measured_acts` groups, `--workers 2`): the first build ran nothing and was stopped at its 4-minute wall limit (exit 124); the fixed one passed all four in 117.5 s, each worker taking a second heavy unit behind its first. `tests/test_suite_tiers.py` holds every `HEAVY_UNITS` key to a file that exists and a function defined in it (AST, no collection) and every weight to a positive int; `tests/test_run_tests_script.py` feeds the advisory a synthetic durations block (an inner session's block ignored, `@group` dropped or matched, an `@` inside brackets kept) and checks `full`'s `--durations=50`.
- `tests/test_social_agreement_scope.py` (new) runs every row of the scope corpus (`tests/fixtures/social_agreement/scope_corpus.yaml`, committed by T0): the texter rows against their expectation, the scene rows' failing checks exactly (C4 asserted as today's `plan_claimed`, never `xfail`), the player's words, and T0's before-recording. The corpus's rows join the five per-check fixture files; `tests/test_social_companion.py` gains the C cases; `tests/test_simulate_social_cli.py` (new) holds `--voice corpus` and the unchanged default without running a simulation.
- v0.25.0 recordings for v0.26.0's byte-identity, save and agreement tests (`tests/fixtures/flagship_overhaul/v0250.json`, `tests/fixtures/v025_saves/`, `tests/fixtures/social_agreement/scope_before_v0250.json`), recorded from b4542f8 by `CLOCKWORK_FLAGSHIP_RECORD=1` (twice, byte-identical; the saves pin `session_id`, which is minted per run); the isolation test re-pointed at v0250 (over-cap entries: NEON CITY's `buy`, at its opening and in all twenty turns of its stub run; no other story).

## [0.25.0] — 2026-11-11

The Clockwork Dark's overhaul (spec docs/superpowers/specs/2026-10-27-v0.25.0-clockwork-dark-overhaul-design.md): four people placed, two secret places, every road banded, the eight endings each locked at a door, fourteen decks and 34 cards, Sera's levy and Sergeant Venn's bargain, overlays that press real intents, an art pack of 47 plates, the doors harness and its balance pass, and live play on LM Studio (T16, which found and fixed the narrated turn with no intent). The story's own rows are in `games/clockwork-dark/CHANGELOG.md`; the flagship's manifest `version` is 0.3.0.

### Added

- **A `forge` image provider (v0.25.0 T15)**: `media.image_provider: forge` (or `scripts/generate_art.py --provider forge`) generates on a local Stable Diffusion WebUI Forge Neo through its AUTOMATIC1111-compatible API (`POST /sdapi/v1/txt2img`; `engine/media/providers/forge.py`), with the checkpoint and its additional modules (VAE, text encoder) from `config/default.yaml`'s new `media.forge` block: the owner's Qwen Image 2.1 GGUF by default. No negative prompt is sent. The seed is per plate: `ImageRequest.seed` (new; 0 means none, and it is not part of the cache key) or a hash of the cache key. `available()` is a 3-second GET of `/sdapi/v1/sd-models`. Verified live: the flagship's art pack was made on it (docs/MEDIA_SERVERS.md § Forge Neo). The Settings panel's provider list does not offer it (its options are pinned by the local-mode golden; a docs/GOVERNANCE.md NOT WIRED row). A failed plate logs a warning, a refused connection or a timeout included. The local-mode golden's sanction S21 moves the no-session map's pictures of the places the art pack changed, exactly those (twelve, each to its own new base).
- **`scripts/generate_art.py --story-plan` (v0.25.0 plan decision 13)**: runs the flagship through the generic story plan (`plan_plates`) instead of its legacy one, which is unchanged without the flag. The plan gains two kinds, `enemies` (`enemies/<id>.jpg`) and `gallery` (`gallery/<key>.jpg`); a location subject's `phases: [consuming]` plans one `<name>-corrupted.jpg`, generated at `consuming` and promoted by APPENDING to the entry's `corrupted:` pool; and an opt-in `base: true` plans a location's base beside its `times:` dayparts (READ RECEIPTS' `base: <daypart>` is another field and plans nothing). `--dayparts` selects a location's slot by name, so `base` and `corrupted` can be chosen like `night`. `--seed N` re-rolls a plate on a provider that takes a seed: it regenerates the selected plates even when cached, and Forge skips its cache hit for a seeded request and overwrites the cached file (fix round 1). An `enemy` request's prompt now reads the subjects file's `enemies:` block (`engine/media/art.py::_enemy_fields`); it used to fall through to `locations:` and render the bare id.
- **Probabilistic declared world events (E1, spec §6.1)**: an `events:` entry with `probability_per_day` (0 to 1) draws once per ELIGIBLE in-game day crossed, on `advance_time`'s day roll, on its own stream (`stream:`, default `event.<id>`; the legacy `schedule.caravan`/`.tinker`/`.militia` are refused by the loader and the validator, `schedules.declared_event_problem`). Eligible: at or past `min_day`, its `when:` holding (a gate asked per day, no `event_fired_` flag, so the event repeats), and no instance active on that day, read per day from the instances held before the step's expiry plus the step's own draws (`advance_time` passes `active_before`). So its days depend on the seed, the days crossed and the choices, never on how the hours were cut. `rumor_from` draws a rumour attributed to that NPC on the same stream. The force hook (`WorldSim.on_tick(force=...)`) starts a declared event today with no draw while its gates hold. A story with no `probability_per_day` is unchanged (`engine/world/schedules.py`, `engine/game/clock.py`, `engine/world/world_sim.py`, `engine/games/validation.py::check_declared_events`).
- **The overlay intent path, server half (E2, spec §7.1-§7.2)**: an overlay's press is a real engine intent. `intents.overlay_targets(state)` lists, UNCAPPED and beside the narrator's catalogue, every legal `(target, label)` for a closed set of verbs, `OVERLAY_ACTIONS` (`buy`, `sell`, `eat`, `use`, `equip`, `unequip`, `craft`, `work`); the five shared verb builders were split into row functions so the narrator's eight are the first eight of the same rows (its catalogue does not move). The socket event `overlay_action {session_id, intent: {action, target}}` and `POST /api/game/choice {session_id, overlay_intent}` refuse a verb outside the set, or a pair not on offer, before any turn runs (`turn_error`, `stale_choice: true`; 409 over REST), and otherwise run the turn with the engine's own sentence (`"The player chooses: Use: Poultice bandage"`, `describe_overlay_intent`; the client's label is never read). Under the turn lock `execute_intent(..., overlay=True)` checks the pair against the overlay's list again: gone stale, it is refused in the prose (`overlay_refusal`: the skill's own reason, else "That is not on offer here and now."); a dealt card, an encounter, a set-piece or a job owning the turn refuses it in the prose too, the scene untouched. `use`, `equip` and `unequip` are overlay-only (`OVERLAY_ONLY_ACTIONS`): no story's turn schema offers them. `GET /api/intents/overlay?session_id=` answers `{scene_owns_turn, actions}`, with `slot` on the `equip`/`unequip` rows. A phone story (a narration turnstile) refuses every overlay press. `inventory.use_refusal` is the one rule `use` refuses on and the overlay's `use` rows are built from. The local-mode golden's sanction S14 adds exactly the route and the socket handler. The flagship's four overlays send it (the client half, below; the barter's sell rows cannot be pressed yet, Known gaps) (`engine/game/intents.py`, `engine/agents/tool_dispatcher.py`, `engine/scenes/default_state.py`, `engine/scenes/default_scene.py`, `engine/scenes/default_api.py`, `engine/game/inventory.py`, `engine/agents/prompts.py`).
- **The legacy terminal death may lock an ending (E3, spec §6.3)**: `death.yaml`'s `terminal: {phases, flag}` may name an `ending:`. The first death in a listed phase still only sets the mark and respawns; the second locks that ending through the same guarded `terminal: true` lock as `{when, ending}` (`_terminal_ending_death`), so its module plays and `epilogue.for_state` shows its card. The two shapes are told apart by `when`, never by `ending` alone (`evaluate_condition(None)` is true, so that would have made every first death terminal). `death_terminal_problem` refuses an `ending` with neither `when` nor both `phases` and `flag`, and an undeclared one. A legacy terminal naming no ending is unchanged (`engine/game/encounter.py`).
- **`GET /api/factions?session_id=` (E4, spec §6.4)**: every faction the story declares, in declared order, as `[{id, name, band: {id, label}, score}]` (`default_api.faction_rows`). Read-only and session-required (404 without one); a route, not a payload key, so no turn payload moves. The local-mode golden's sanction S15 adds exactly the route; hosted, it is one of `tests/test_hosting_ownership.py`'s doors.
- **A menu beat's own `when:` (E5, spec §6.5)**: kept on the bound beat only when authored (`deck.bound_beats`), so every other story's beats bind to the dicts they always did. `director.options` and `player_options` drop a beat whose `when:` is false; `resolve`, whose legality reads `options`, refuses a stale pick ("is not on this card"), and a menu card with a beat-level `when:` resolved with no choice takes its first OFFERED beat. The validator reports `deck.beat_when_problems`: a `when:` on a card that is not a menu, a menu card whose every beat has one, an unknown predicate (`engine/content/deck.py`, `engine/content/director.py`, `engine/games/validation.py`).
- **The `npc_here` predicate (E6, spec §6.6)**: `{npc_here: <npc_id>}` (or a list, all of them) is true while that person is at the player's place and available, as `npc_sim.resolve_npc` reports it: their routine or an override flag (`npc_at_<id>`) puts them there and their routine's slot has them awake (an override moves a person, it does not wake them), or an active event or a quest pin puts them there awake. Registered by `engine/world/npc_sim.py`, which joins `quests._GRAMMAR_MODULES`. It closes the GOVERNANCE NOT WIRED row for an `npc_present` predicate.
- **The `gallery` art kind (E7, spec §6.7)**: an ending's plate, keyed by its epilogue's `gallery_key`: the shipped provider reads the manifest's `gallery:` section (`shipped_art_url(key, "gallery")`, `/api/art?id=<key>&kind=gallery`), and the art prompt reads the subjects file's `gallery:` block (`art._gallery_fields`). A manifest with no `gallery:` section resolves nothing new (`engine/media/providers/shipped.py`, `engine/media/art.py`).
- **The overlay intent path, client half (v0.25.0 T11, spec §7.3-§7.4, §8.1)**: an overlay's `onAct(act)` takes a string (the player's typed words, as before) or an `{action, target, label}` intent (`ui/src/core/overlayAct.js::routeOverlayAct`), which core emits as the `overlay_action` socket event (`App.jsx::sendOverlay`; a retry re-sends it). `fetchOverlayIntents` and `fetchFactions` (`ui/src/core/api.js`) read `GET /api/intents/overlay` and `GET /api/factions`; `useOverlayIntents(sessionId, turnKey)` (`ui/src/core/hooks/`) refetches the list on a new turn, a busy flip or a refusal. The flagship's barter, pack, recipes and notice board use it (the story's CHANGELOG); NEON CITY's paper and The Wicked Garden's contracts overlay still send typed text (their overhauls'). Client only: no route, payload or recording moves.
- **`EndingArt`, an optional plugin slot (v0.25.0 T12, spec §8.6)**: core's ending screen (`ui/src/core/screens/Ending.jsx`) draws `story.EndingArt({ending})` for the `gallery_unlock` block in place of its "Added to the gallery: <key>" line; a story without one keeps the line (`ui/src/core/story.js`, `ui/tests/plugin-contract.test.js`). The flagship's draws the `gallery` plate. The layout check opens and probes each story's `OVERLAY_PROBES` overlays by key (`ui/tools/layout-check.mjs`: a dialog must open, every control scroll into the window and the card, Escape close it), the flagship's four (`i`, `b`, `n`, `e`), and `scripts/screenshot_runs.py` gains the flagship's `barter` run (the square, which holds vendors). The flagship's encounter, sheet, "The ways it ends" and people are the story's CHANGELOG.
- `scripts/simulate.py --event-rates` (the flagship only): starts per eligible day of the caravan, tinker and press, per policy.
- **`scripts/simulate_doors.py`, the doors harness** (v0.25.0 T10, spec §10.1; also `scripts/simulate.py --policy doors`): one scripted policy per ending's door (`baker`, `settler`, `witness`, `marcher`, `namer`, `payer`, `pinner`, `drifter`, `reckless`), headless, no model, every dealt card resolved through `director.resolve`, the narrator's stand-in raising only flags no card writes. It reports each policy's own, other and no lock, the median turns, day and doom, deaths by cause, card coverage (the union of cards answered), each card's most deals in one run (`max_deals`) and any menu answered by the director's fallback (`fallback_answers`). Its condition helpers (`stage`, `done`, `locked`, `inside_window`) are the ones `tests/clockwork_walks.py` imports. `scripts/simulate.py --seeds N` runs the five-policy table over seeds.
- **The validator names an `npc_here` for a person the story never declares** (v0.25.0 T14): `{npc_here: npc_marris}` loaded, validated clean and was false forever, so the door it gated never opened. `StoryValidator.check_npc_here_references` reports it as an ERROR unless the id is an `npc_schedules` row, a canon procgen NPC (`canon_npcs`) or an event's `npc_ids` (`engine/games/validation.py`).

### Changed

- **The codex's Souls read the declared cast (spec §8.7)**: `codex_souls` lists, after the procgen people, every person the active story declares in `npc_schedules.yaml` and its procgen list lacks (deduplicated by id; read from the schedule file, so the no-session answer has them too), unmet like any other soul (opaque `s<index>`, "Someone"), and a met one is named through `npc_sim.display_name`, never a raw id. So `/api/codex/souls` now lists the declared cast of every story that has an `npc_schedules.yaml`: the flagship's four new people, HUE & CRY's fourteen (missing until now), The Wicked Garden's 8 (its `bloomkin_generic` and `court_generic` placeholders included), NEON CITY's 11, THE LONG CON's 6, Dev Story's 7 and READ RECEIPTS' 7 staff. Only the flagship's UI draws the Codex; the route moves for the others. An unmet person stays unnamed ("Someone", an opaque key, no portrait), and a soul's place is shown only once the player knows it exists (`locations.is_known`, the map's gate), so a secret home is never named early. The local-mode golden's sanction S16 adds exactly those rows to the two recorded souls answers, and S17 Nessa's relation to the flagship's recorded save tree (its recorded run stands in the square in her hours) (`engine/scenes/default_api.py`).
- **The Clockwork Dark overhaul** (v0.25.0 T4-T12; the story's CHANGELOG has every row): four people the lore named are placed with hourly routines; two secret places; every road banded; the eight endings each locked by name at a door, most of them a card dealt where its person is (`npc_here`), with a one-line `tease`; fourteen decks (twelve repeatable) and 34 cards that carry every stage on an ending's path the narrator alone used to complete; Sera's levy (a hidden clock that forces the press) and Sergeant Venn's bargain (a thread); the second death in `consuming` locks the fail-forward; five content bugs fixed (the ninth pin, the sacrifice, Nessa's surname and age, the Join's place, the riddle's count). A v0.24.0 save loads and plays (`tests/test_clockwork_dark_saves.py`, nine saves); one whose narrator already raised `nf_sacrifice_paid` while still holding the written name completes `pay_it` with nothing removed (accepted). Its overlays, encounter, sheet, "The ways it ends", people and ending plate are the UI rows above and the story's CHANGELOG.
- **The flagship's map (spec §3.4, §5.3)**: two secret places, `the_works` and `the_join`, and every road banded: the 22 roads marked `# needs band` carry a band's `danger_dc`, taken by five new encounter files, and the Fallow holding's walk by two rows of its own in `village.yaml` (the story's CHANGELOG has the content). Content only, no engine change. The local-mode golden's sanction S18 rebands exactly those 22 roads in the flagship's two recorded map answers and adds the two secret places, with their roads, to the no-session one (`codex_places(None)` does not filter secret places, as it lists HUE & CRY's: a spoiler on a map drawn with no session, left for v0.26.0 because the fix moves HUE & CRY's recording, a CLAUDE.md deferred row); with a session neither is known, so nothing of them appears.
- **The flagship's caravan, tinker and press are declared `events:`** (`games/clockwork-dark/data/world/schedules.yaml`) at the measured legacy means: caravan 0.768, tinker 0.00465, press 0.173 per eligible day (the tables below). The legacy payload's `goods` and `npc_id` are not carried over (`npc_ids` carries the NPC; nothing read `goods`, a GOVERNANCE row). The legacy slots stay for The Wicked Garden and Dev Story.
- **The flagship declares `paths.clocks` and `paths.threads`** (v0.25.0 T8, spec §5.1): Sera's levy, a hidden clock that forces the press, and Sergeant Venn's bargain, one thread template; with its seven critical-path decks (the story's CHANGELOG has the content). Content only, no engine change. Its payloads carry an empty `threads` list (a story that declares threads carries their summary), and its catalogue rows the two paths: the local-mode golden's sanction S20 adds exactly those, and `tests/test_social_seam.py`'s flagship payload also gains the empty `quests["_meta"]` block the levy's `event_seen` read creates (`quests._meta` is get-or-create).

### Fixed

- **A doom or clock beat's `npc_moves` moved nobody with a routine** (Plan decision 1): it rewrote the procgen row's `location_id`, which `npc_sim.resolve_npc` reads only for a person with no routine slot, so the flagship's Ilya (0.50) and Sera (0.88) stayed where their routines put them. A move now also writes the override flag `npc_at_<id>` = destination (through `apply_effect`), which outranks a routine and stays below an event and a quest pin, and it accepts an NPC declared only in `npc_schedules.yaml` (before, one with no procgen row was skipped with a warning). An override moves a person and does not wake them: whether they count for `npc_here` is still their routine's `available` for the hour. Only the flagship declares `npc_moves` (`engine/game/clocks.py::_apply_npc_moves`). A v0.24.0 save already past 0.50 or 0.88 fired those beats before a move placed anyone, so Ilya and Sera keep their routines there (no migration; a CLAUDE.md deferred row).
- A death check's own unconsciousness hours that crossed midnight rolled those days' declared events twice: once in the nested `advance_time` and again in the outer call, which read its end day after the check, out of date order (a probabilistic event drew twice for a day, and its older-dated instance replaced the newer). In a story with a probabilistic declared event (the flagship), the nested call now leaves the declared-event roll to the outer, which rolls every day crossed once and in order (`engine/game/clock.py`, `schedules.declares_probabilistic`). Every other story keeps v0.24.0's order (an event the respawn's hours reach starts inside the respawn, before its effects), pinned for HUE & CRY's starvation respawn into the fair's day 10 (`tests/test_hue_and_cry.py`).
- **READ RECEIPTS: a narrated world turn could leave nothing that passes time.** A model that answered a world turn with choices carrying no intent (measured live 2026-10-30: "Open Natter", "Check Matchstick", "Check Front Porch") left the player with no way to move the clock. A narrated turn of a phone story now keeps the narrator's choices first and adds every `away.world_choices` row whose intent none of them carries (`engine/social/away.py::with_world_choices`, called from `engine/scenes/default_state.py::run_turn` only when `social.declared()`; every other story's row is unchanged). `.claude/launch.json` gains a `read-receipts` preview entry (port 5606).
- **A narrated turn in an open scene could offer none of its moves** (v0.25.0 T16, found in live play on LM Studio with `gemma4-26b-a4b-qat-uncensored-hauhaucs-balanced`). `intent` is optional in the turn grammar and that model left it out of every choice it wrote, so a road that started the flagship's dog encounter came back with "Seek work at the smithy", "Find food at the oven" and no approach: every approach on the encounter panel read "not offered this turn" and only a reload (the resume's scene choices) could end the scene. A narrated turn now ends with the engine's floor, mirroring READ RECEIPTS' `with_world_choices` (`engine/scenes/default_state.py::_with_scene_choices`, `_floor_rows`): while a scene owns the turn, a row that carries no intent the scene accepts gets the scene's own choices, the rows a resume offers, under `scene_` ids (a row that carries one is left as written); in a cell with no scene open, each way out (`pay_fine`, `serve`, a set-piece that requires custody) the row does not hold, under `cell_` ids (T16 fix round 1: the floor had been the whole catalogue, beds and a purse to lift included, and one held rest withheld every way out); and otherwise, when the row carries no `travel` intent, every legal road as "Set out for <place>", under `road_` ids (T16 fix round 1: outside a scene the live model never offered a road, so the square was as far as the player got). The local-mode golden's HUE & CRY turns in an open `watch_stop` gain the four approaches (sanction S22), and the flagship's six narrated turns in Edgewood Square gain its nine roads (sanction S23, `tests/test_local_mode_golden.py`): those are the only recordings that move, since no other story records a narrated turn outside a scene, but the road floor itself applies to every story's intentless turns outside a scene. The seven turns of the T16 run where the prose missed or contradicted the receipt (the evaluator passed each): 3 and 4 (a typed line and an intentless choice narrated as arriving in Edgewood), 5 and 19 (an encounter begun and never named), 6 (a failed sympathy roll narrated as sitting quietly beside Nessa), 16 (19:00 narrated as early light) and 21 (a partial, "leave the line a mess", narrated as the line left set).
- `tests/test_law_arrest.py::test_serve_takes_exactly_its_days_through_the_clock` failed since v0.25.0 T6 (test-only): it bounded a served sentence at two `advance_time` calls a day, "midnight only", and the flagship's timed decks add due boundaries (24 calls for two days). The bound now reads `director.due_boundary_hours(in_custody=True)` and the ration interval, so it still holds every hour to the clock in a bounded number of calls (T16 fix round 1).
- **One Escape did two things in a real browser** (v0.25.0 T12, found by the layout check's overlay probe): a dialog's focus trap closes it on Escape, and React flushed that close in a microtask before the event reached window, so App's keydown listener, re-bound with `blocked` false, saw the same Escape. The press that closed an overlay opened the pause menu, and the press that closed the menu opened it again. App's listener now ignores a key already handled (`defaultPrevented`) (`ui/src/core/App.jsx`, `ui/tests/app-escape.test.jsx`; jsdom dispatches synchronously, so the test holds the guard, not the race).
- The people strip in the ledger region kept its visually-hidden heading outside the sheet column's scroller (absolutely positioned against a block outside it), so the heading never scrolled into view; `.people--ledger` is its containing block (`ui/src/styles/index.css`). No shipped story drew the strip there before v0.25.0.
- **Hosted mode did not count or cap an overlay's press** (v0.25.0 T14): the socket's `overlay_action` runs a whole narrated turn but was not in `ACTION_EVENTS` (`engine/hosting/sockets.py`), so it skipped the account's actions bucket and the input caps (the REST twin, `POST /api/game/choice` with `overlay_intent`, was counted). It is an action event now, and `limits.over_cap` holds every string in an overlay's nested `intent`/`overlay_intent` and its echoed `label` to `hosting.max_input_chars`: refused, never cut, on both doors.
- **A forced fire-once declared event could start again** (v0.25.0 T14): `WorldSim.on_tick(force=[...])` started a `when:`-gated event with no probability but never wrote its `event_fired_` flag, so once it ended its still-true `when:` started it a second time (the flagship's `the_last_hour`, through the system skill `advance_world_tick(force_event=...)`; no player choice reaches it). The day roll and the force hook now share `WorldSim.apply_started` (apply the events, then each `fired_flag` through `apply_effect`); no recording moves.
- `GET /api/factions` answers `[]` (logged) when a read fails, as `/api/people` does, not a 500; and `GET /api/intents/overlay`'s failed read answers `scene_owns_turn: false` with nothing pressable, so the flagship's overlays no longer say "Answer what is in front of you first" with nothing in front of the player (v0.25.0 T14, `engine/scenes/default_api.py`).
- The flagship's overlay log line carries its verb ("Wear: Wool cloak", "Take off: Wool cloak", "Buy: ..."), not the bare target label; an unpressable overlay button no longer glows or sinks on hover and press (its rows outrank core's `.btn:hover:not(:disabled)`); and "The ways it ends" has its own door icon, not the Journal's (v0.25.0 T14, `ui/src/stories/clockwork-dark/`).
- The flagship's narrator can no longer raise `nf_lastquiet_told_her` or `nf_lastquiet_said_nothing` (v0.25.0 T14 follow-up, `games/clockwork-dark/data/quests/convergence/the_last_quiet_thing.yaml`): either completed `tell_her_or_dont` and the quest with no ending locked; the morning firing's `Q1` beats write them as they lock The Named Wound. And `tests/test_vertical_slice.py`'s scripted narrator answers a dealt card, which owns the turn since v0.25.0 (its mock had kept offering `eat` and `flag` intents the live grammar refuses while a card is open, so three of its tests failed; test-only).

### Measured

**The legacy rates, measured before the conversion** (v0.25.0 T1, rule 10; `scripts/simulate.py --policy all --turns 200 --seed 42 --seeds 40 --event-rates --json`, seeds 42-81, the default background tick): starts per ELIGIBLE in-game day (no instance carried from an earlier day, and the event's own gate: the caravan from day 5, the press while awareness was 20 or more at the day's first sample), summed over the 40 seeds.

| Policy | Caravan starts / eligible days (per day) | Tinker (per day) | Press (per day) | First caravan (median day) |
|---|---|---|---|---|
| baker | 567 / 735 (0.7714) | 6 / 1439 (0.0042) | none eligible (awareness never 20) | 5 |
| cautious | 475 / 617 (0.7699) | 6 / 1222 (0.0049) | 199 / 1109 (0.1794) | 5 |
| hero | 362 / 422 (0.8578) | 6 / 918 (0.0065) | 146 / 659 (0.2215) | 5 |
| pauper | 526 / 653 (0.8055) | 6 / 1313 (0.0046) | none eligible (awareness never 20) | 5 |
| reckless | 709 / 1112 (0.6376) | 6 / 1958 (0.0031) | 225 / 1888 (0.1192) | 5 |
| **mean** (policies with an eligible day) | 0.768 | 0.00465 | 0.173 | |

Spec §6.1's DERIVED rates, for comparison (worked out from the legacy roll per background tick, not measured): caravan 0.71-0.90, press 0.12-0.22, tinker 0.0025-0.0048 per day. Measured and derived agree on the caravan and the press; the tinker's six starts per policy are too few to tell the two apart. The policies differ only because their turns cut a day into a different number of background ticks, and each tick rolled.

**The rates after the conversion** (the same command, seeds 42-81, measured on the converted events; each policy's per-day rate against its pre-change rate and spec §10.2's ±20% band):

| Policy | Caravan starts / eligible (per day; vs pre) | Tinker (per day; vs pre) | Press (per day; vs pre) | First caravan (median day) |
|---|---|---|---|---|
| baker | 570 / 737 (0.7734; +0.3%, in) | 8 / 1436 (0.0056; +33.6%, OUT) | none eligible | 5 |
| cautious | 474 / 622 (0.7621; -1.0%, in) | 7 / 1222 (0.0057; +16.7%, in) | 201 / 1111 (0.1809; +0.8%, in) | 5 |
| hero | 337 / 446 (0.7556; -11.9%, in) | 6 / 915 (0.0066; +0.3%, in) | 121 / 653 (0.1853; -16.4%, in) | 5 |
| pauper | 515 / 667 (0.7721; -4.1%, in) | 7 / 1311 (0.0053; +16.8%, in) | none eligible | 5 |
| reckless | 793 / 1023 (0.7752; +21.6%, OUT) | 9 / 1944 (0.0046; +51.1%, OUT) | 327 / 1880 (0.1739; +46.0%, OUT) | 5 |
| **mean** | 0.768 (pre 0.768) | 0.00557 (pre 0.00465) | 0.180 (pre 0.173) | |

Written down as measured, not tuned (T10 owns the bands and the levers, §10.3 lever 5). The reckless policy's caravan and press sit outside the band because they collapse UP to the shared rate: its long turns cut its days into the fewest ticks, so it had the lowest legacy rates, and that spread was the wall-clock dependence the conversion removes. The tinker's moves rest on 6-9 starts per policy over 40 seeds, too few to separate from noise.

**The first measurement of the overhaul (v0.25.0 T10, rule 10), BEFORE any constant moved.** Commands, from the repository root: `scripts/simulate_doors.py --seeds 40 --json` (seeds 0-39, cap 1,000 turns, 51 min); `scripts/simulate.py --policy all --turns 200 --seed 42 --json` (seed 42); `scripts/simulate.py --policy all --turns 200 --seed 42 --seeds 40` (seeds 42-81, 14 min); the same with `--event-rates --json` (14 min). Each row stands beside its spec §10.2 band.

The doors table (40 seeds, cap 1,000; turns, day and doom are the medians of the runs reaching their own ending; deaths are summed over the 40 runs):

| Policy (ending) | Own | Other | None | Turns (band) | Day | Doom | Deaths (starved) |
|---|---|---|---|---|---|---|---|
| baker (Hearth) | 97.5% | 2.5% | 0% | 170 (120-300, met) | 25 | 0.347 | 3 (3) |
| settler (Dark, stay anyway) | 100% | 0% | 0% | 218.5 (150-350, met) | 32.5 | 0.243 | 75 (75) |
| witness (Long Witness) | 97.5% | 2.5% | 0% | 400 (200-400, met) | 56 | 0.356 | 130 (127) |
| marcher (Counted March) | **55%, missed** | **45%, missed** | 0% | 301.5 (200-400, met) | 48 | 0.560 | 252 (249) |
| namer (Named Wound) | 97.5% | 2.5% | 0% | 506 (350-650, met) | 63 | 0.544 | 11 (11) |
| payer (Price Asked) | 92.5% | 7.5% | 0% | 569 (350-650, met) | 74 | 0.557 | 131 (128) |
| pinner (Pin and Join) | **0%, missed** | **100%, missed** | 0% | none (400-750, missed) | | | 197 (190) |
| drifter (Stopped Wheel) | 100% | 0% | 0% | 485 (500-900, **missed**) | 72 | 1.0 | 1 (1) |
| reckless (terminal death) | 100% (band 50%+, met) | 0% | 0% | 275.5 | 72 | 0.856 | 1,210 (1,154) |

Where the misses went: the marcher's eighteen lost runs all stopped at the Counted March's `counted` clause (the militia at 20, which the gate's one shift a day earns +3 at a time between four-hour walks back to the bakery for bread; seed 3 held 17 at day 66), and then the world reached `consuming` and a second death there locked the fail-forward (13 runs); or the wheel stopped, 2; or the bakery's dawn door dealt the Named Wound, 3). Every pinner run stopped at `the_ninth_pin`'s `pay_for_it`: `T2_pay_for_it` was never dealt (a content gap, below). Card coverage: **31 of 34** answered; never dealt: `J1_the_pin`, `R1_measure_it`, `R2_walk_the_join`, the pinner's last three.

The levy (the press dealt to the `marcher`): in 37 of 40 runs, median **day 32**; its band, written now from this first measurement as the median ±25% (§10.2), is **day 24-40**. The Whisper open for `witness`: 40 of 40 runs by day 20 (median day 8; band 80%, met).

Parked from T8 and T9, measured: (a) two decks due at one place deal by deck id (`the_levy_table` before `the_muster_roll` at the gate; `the_ninth_pin` before `the_price` at the caravan): no own-ending run was lost to it, each costs the turn its card takes; (b) a card whose stage waits is dealt again on each rising edge of its deck: `H1_the_question` up to 34 times in one namer run (the bakery at dawn with the Hearth's quest open, answered "not yet"), `S1_choose_what` up to 11 in a marcher run (Ilya in the square after 0.50); recorded, not changed (the final measurement's counts are below it); (c) the batch's craft 11 (`the_last_quiet_thing`): a wayfarer starts at 8 and three quiet-life quests pay +1 each (the apprenticeship, Teward's roof, the shrine's mural, which itself asks 10), so the `namer` does all three before the naming; without them, two of three seeds stopped at the batch with craft 9.

The five-policy table at 200 turns against docs/DESIGN.md § EvilTicker's (±25%):

| Policy | DESIGN h/turn, doom | Seed 42 h/turn, doom (deaths) | 40 seeds: median h/turn, doom (deaths summed, starved) |
|---|---|---|---|
| hero | 3.00, 0.176 | 2.58, 0.178 (0), met | 2.68, 0.160 (33, 27), met |
| cautious | 3.21, 0.183 | **4.57, 0.254 (14), missed (+42%, +39%)** | 3.66, 0.206 (249, 248), met |
| baker | 4.16, 0.501 | 4.24, 0.511 (0), met | 4.25, 0.511 (0, 0), met |
| pauper | 3.56, 0.560 | 4.03, 0.530 (2; starved 0, met) | 3.85, 0.580 (8; starved 0, met) |
| reckless | 5.62, 0.699 | 5.92, 0.694 (24, met: at most 30) | 5.81, 0.652 (942, 877; 23.6 a run) |

The cautious policy's seed-42 miss is new in this release: at v0.24.0 (3c6882f, the same command) it played 2.91 h/turn to 0.176 with no death. The five policies never answer a dealt card, and v0.25.0 moved the march's and the whisper's stage completions onto cards, so at seed 42 cautious completes 6 quests, not 9, earns 17 gold, not 52, works 27 shifts, not 11, and starves 14 times. No §10.3 lever addresses a policy that does not play cards; recorded.

The event rates after the conversion (`--event-rates`, seeds 42-81) are T1's post-change table to the start, but for the pauper's caravan (510 / 662, 0.7704). Against the pre-change MEANS (§10.2: ±20%, the five policies' spread excepted): caravan 0.767 (pre 0.768, met), tinker 0.00557 (pre 0.00465, +19.9%, met), press 0.180 (pre 0.173, +4.0%, met). First caravan: median day 5 for every policy (T1's 5; band ±1, met). `--game clockwork-dark` measures the same rates byte for byte; without it the levy's `value` effects are logged as unknown and ignored (no state schema is built without an activation), which moves no number in this table.

Encounters per danger leg, by the band file whose `triggers.edges` names the leg: wood 0.244 (386 legs, the pauper's foraging walks; band 0.15-0.40, met); forest 0.249, road 0.546 (the old bands, for scale); barrows, toll road and heartland: **no leg walked** by any policy, unmeasured.

**After step 1: the harness's policy gaps and one content gap (no balance constant moved).** The same command, seeds 0-39, cap 1,000. The policies gained what the first runs showed missing (the report lists each): they keep what a door needs instead of selling it at the first counter (a pinner bought the road map and sold it back to Odran the next turn), carry six meals out of the bakery, wait out a goal's hours at the nearest place no deck names (not a four-hour walk home from the gate), earn at the nearest posting still hiring, follow a door's own gate (`{ending: {eligible: ...}}`) for the march's and the witness's standing, and stop chasing a quest that failed. The content gap: `ward_charms` unpinned Ilya when it ended, inside the ninth pin's quest, so `T2_pay_for_it` was never dealt (story CHANGELOG, Fixed).

| Policy | Own (before) | Other | None | Turns (band) | Day | Doom | Deaths (starved) |
|---|---|---|---|---|---|---|---|
| baker | 100% (97.5%) | 0% | 0% | 138.5 (120-300, met) | 21 | 0.289 | 0 (0) |
| settler | 100% (100%) | 0% | 0% | 184.5 (150-350, met) | 24.5 | 0.245 | 65 (64) |
| witness | 92.5% (97.5%) | 7.5% | 0% | 381 (200-400, met) | 50 | 0.360 | 82 (79) |
| marcher | 87.5% (55%), met | 12.5%, **missed** | 0% | 182 (200-400, **missed low**) | 33 | 0.342 | 86 (77) |
| namer | 100% (97.5%) | 0% | 0% | 527 (350-650, met) | 68 | 0.562 | 13 (11) |
| payer | 90% (92.5%) | 7.5% | 2.5% | 560 (350-650, met) | 70 | 0.562 | 108 (102) |
| pinner | **12.5% (0%), missed** | **85%, missed** | 2.5% | 620 (400-750, met) | 87 | 0.661 | 181 (165) |
| drifter | 100% (100%) | 0% | 0% | 491 (500-900, **missed**) | 72 | 1.0 | 0 (0) |
| reckless | 100% (100%) | 0% | 0% | 275.5 | 72 | 0.856 | 1,210 (1,154) |

Card coverage: **34 of 34**. The pinner's 35 lost runs: 25 stopped at `the_heartland_road`'s `walk_the_join` (the Join, 10-15, six road hours past the gate), 8 at the pin's `pay_for_it`, two elsewhere; 11 dealt the Named Wound at the bakery's dawn door on the way, 23 locked the fail-forward in `consuming`. The levy row on this harness: the press dealt in 29 of 40 marcher runs, median day 25 (band 24-40, met). Witness: the Whisper by day 20 in 39 of 40 (band 80%, met). Encounters per danger leg on the new bands, from the pinner's walks: toll road 0.490 (49 legs; band 0.30-0.60, met), heartland 0.456 (160 legs; band 0.40-0.70, met); wood 0.244 (the five-policy pauper, met); barrows: no leg walked, unmeasured.

**Lever 1, convergence timing (§10.3): tried, measured, REVERTED.** The pinner missed its own-ending band (12.5%). The gate every convergence step waits on, `min_phase: spreading`, was widened to `any: [{min_phase: spreading}, {min_awareness: 100}]` in all six places the naming and what follows it read it (`naming_the_wound`'s `say_it_aloud`, `the_naming`'s G1 and G2, `the_sacrifice`'s and `the_heartland_road`'s preconditions; N = 100, the awareness the door policies hold at the median day the pinner's band wants: they reach the cap by about day 30, and no flagship effect lowers it). All nine policies re-measured, the same command and seeds (0-39):

| Policy | Own before -> with lever 1 | Other | Turns (band) |
|---|---|---|---|
| pinner | 12.5% -> 25% (toward, still missed) | 85% -> 75% | 620 -> 487 (400-750, met) |
| namer | 100% -> 100% | 0% | 527 -> 471.5 (350-650, met) |
| payer | 90% -> 95% | 7.5% -> 2.5% | 560 -> 537 (350-650, met) |
| witness | 92.5% -> 92.5% | 7.5% | 381 -> **409 (200-400, moved OUT)** |
| marcher | 87.5% -> 82.5% | 12.5% -> **17.5% (further out)** | 182 -> 194 (200-400) |
| reckless | 100% -> 87.5% terminal (band 50%+) | 0% -> 12.5% (the naming completes) | 275.5 -> 280 |
| baker, settler, drifter | unchanged | | |

It moved the witness's turns out of their band and the marcher's other-locks further from theirs (the door policies raise the convergence's narrator flags as side quests, and an earlier convergence fills the witness's and the marcher's days), so by §10.3's rule it is not kept: the six gates are `min_phase: spreading` again, as shipped at C1, and the T9 soft-lock test stands unchanged. Lever 1's second half, `doom_resistance` grants on the convergence stages, is next in order: 22 of the pinner's 35 lost runs end in the fail-forward once the world reaches `consuming`, and a slower doom after the naming is time on the road to the Join.

**Lever 1, second half: `doom_resistance` on the convergence stages: tried, measured, REVERTED.** Every stage grant of the six convergence quests (`naming_the_wound`, `what_edgewood_keeps`, `the_last_quiet_thing`, `the_sacrifice`, `the_ninth_pin`, `the_heartland_road`) doubled, 8 to 16; the quests' completion grants (25) unchanged. All nine re-measured (seeds 0-39): the pinner stayed at 12.5% own (other 85% -> 87.5%; 26 runs still stop at `walk_the_join`); the marcher moved 87.5% -> 92.5% own (other 12.5% -> 7.5%); every other row unchanged to the digit. It did not move the row it addresses, so it is not kept: the grants are 8 again.

**Lever 2, the march's `counted` (§10.3): tried, measured, REVERTED for the golden.** The marcher's other-locks missed their band (12.5%: five runs; four stopped at `counted`, the militia at 20, holding -6 to 16 on days 81-85, and one held 20 and never stood at the gate in the roll's hours; every own run locked holding 30-33). `the_counted_march`'s `counted` lowered 20 -> 16 and re-measured (marcher, seeds 0-39): own 87.5% -> 95%, other 12.5% -> 5% (into its band), median turns 182 -> 152 (further below its band), the press dealt in 52.5% of runs (was 72.5%; median day 24). But the lowered number is in the endings' gate text every turn payload carries, so it moves nine recorded fixtures (the local-mode golden's flagship `http_turns`, `join_live`, `new_game`, `save_load`, `socket_resume`, `socket_stream_turn`, `socket_turns` and `state`, outside sanction S19, and `tests/fixtures/social_seam_payloads_v0211.json`), and a lever may not move a golden: the gate is 20 again, and the row is recorded as missed.

Levers 3-5 were not moved for the pinner or the marcher. Lever 3 (the new roads): the pinner's runs stop on the heartland road, but its rate is in band (0.456 a leg, band 0.40-0.70); a lower `danger_dc` would take the rate out of its band (it scales with the DC), and the weights choose which encounter, not how often. Lever 4 (the levy): its row is met. Lever 5 (the events' rates): every rate row is met.

**Fix round 1 (the T10 review): the pinner's provisioning, then one content lever, KEPT.** The review traced the pinner's seed 0: it left the square for the gate with no bread (`_stock_up` fires only at the counter, which the road to the gate never passes), turned back hungry from the gate, reached the heartland road after the 10-15 window and let `walk_the_join` expire; and its stage-2 goal used `stage`, so an expired walk was chased for the rest of the run. Harness work, not a lever: a policy bound for a place three road hours or more from the square, still in the village and carrying fewer than `STOCK` meals, goes by the bakery first (`DoorRun._provision`), and the pinner's two inward-road goals read `settled`. A menu card the policy has no answer for is now counted (`fallback_answers`). All nine re-measured (seeds 0-39): the pinner 12.5% -> 37.5% own (other 85% -> 60%; turns 620 -> 617; deaths 181 -> 122); the marcher, which walks to the gate too, 87.5% -> 90% own (other 12.5% -> 10%, into its band; turns 182 -> 186.5); every other row identical to the digit. Still under 80%, so the review's content lever: `walk_the_join`'s objective names midday ("Walk the place where the two ends meet, at midday. ...") and its `expires_after_days` goes 3 -> 5, matching `the_ninth_pin`'s `pay_for_it`. All nine re-measured on it: the pinner 37.5% -> 42.5% own (other 60% -> 55%, turns 630), every other row identical to the provisioned harness's. It moves its row toward the band and no other out, and no golden moves (the objective rides no recorded payload), so it is kept.

**Fix round 2: the Named Wound's door gains "not yet".** Fix round 1 counted the pinner's 8 Named Wound locks (the payer's 1) as forced: `Q1_tell_her_or_dont` is dealt at the bakery 04-10 once The Named Wound is eligible, a dealt card is the whole turn (`engine/game/intents.py`), and both its beats locked, so a player working the dawn shift there had to end the story. Q1 now has a third beat, `not_yet` ("Not this morning"), with no effect: it locks nothing and the card comes round again on a later visit, the same re-deal as every waiting card. `tell_her` and `say_nothing` are unchanged. The harness's non-Named-Wound policies answer it `not_yet` (`SAFE`); the namer still answers `tell_her`. All nine re-measured (seeds 0-39): the pinner 42.5% -> 57.5% own (other 55% -> 40%, every one the fail-forward in `consuming`; turns 630 -> 617); the payer 90% own unchanged, its one Named Wound now a fail-forward (deaths 108 -> 115); every other row identical. Q1 re-dealt up to 10 times in one pinner run and 14 in one payer run.

**The final measurement** (seeds 0-39, cap 1,000, the nine policies side by side, about 15 min; the provisioned harness, the `walk_the_join` lever and Q1's `not_yet`):

| Policy | Own (band 80%+) | Other (band 10% or less) | None | Median turns (band) | Day | Doom | Deaths (starved) |
|---|---|---|---|---|---|---|---|
| baker | 100%, met | 0%, met | 0% | 138.5 (120-300, met) | 21 | 0.289 | 0 (0) |
| settler | 100%, met | 0%, met | 0% | 184.5 (150-350, met) | 24.5 | 0.245 | 65 (64) |
| witness | 92.5%, met | 7.5%, met | 0% | 381 (200-400, met) | 50 | 0.360 | 82 (79) |
| marcher | 90%, met | 10%, met | 0% | 186.5 (200-400, **missed**) | 32 | 0.415 | 27 (26) |
| namer | 100%, met | 0%, met | 0% | 527 (350-650, met) | 68 | 0.562 | 13 (11) |
| payer | 90%, met | 7.5%, met | 2.5% | 560 (350-650, met) | 70 | 0.562 | 115 (109) |
| pinner | **57.5%, missed** | **40%, missed** | 2.5% | 617 (400-750, met) | 80 | 0.629 | 126 (116) |
| drifter | 100%, met | 0%, met | 0% | 491 (500-900, **missed**) | 72 | 1.0 | 0 (0) |
| reckless (terminal death) | 100% (band 50%+, met) | 0% | 0% | 275.5 | 72 | 0.856 | 1,210 (1,154) |

Card coverage 34 of 34. A waiting card's most deals in one run (`max_deals`): `H1_the_question` 24 (namer), `Q1_tell_her_or_dont` 14 (payer) and 10 (pinner), `S1_choose_what` 3 (pinner). The pinner's 17 lost runs are all in `consuming`: 16 lock the fail-forward and one locks nothing. By the goal each stopped at: 9 with the walk settled and the door not locked, 6 at the pin's quest, 2 earlier. No policy resolved a menu card without an answer of its own (`fallback_answers` empty). The Whisper open for `witness` by day 20 in 39 of 40 runs (met; median day 11). The levy: the press dealt to the marcher in 28 of 40 runs, median day 27.5 (band 24-40, met). Encounters per danger leg on the new bands: wood 0.244 (met), toll road 0.386 (44 legs, met), heartland 0.475 (200 legs, met), barrows unmeasured (no policy walks it). The five-policy table (`scripts/simulate.py`, whose policies the doors harness's provisioning does not touch), re-run at the end of step 1 with every change but fix rounds 1 and 2 in place, is the first measurement's to the digit (seed 42: cautious 4.57 h/turn and 0.254 doom, missed; the rest met; 40 seeds: all met; deaths per seed, median and most: reckless 24 and 27, at most 30, met; pauper starvation 0, met). Missed and recorded (CLAUDE.md, deferred): the pinner's own-ending and other-lock rows, the marcher's turns, the drifter's turns, cautious at seed 42, barrows unmeasured.

### Tests

- Tests: v0.24.0 recordings for v0.25.0's byte-identity and save tests (`tests/fixtures/flagship_overhaul/`, `tests/fixtures/clockwork_dark_v0240/`), recorded from 3c6882f by `CLOCKWORK_FLAGSHIP_RECORD=1`.
- Tests (v0.25.0 T9): `tests/test_finales.py`'s unearned-door rows carry a story (`UnearnedDoor` gains `slug` and `entry`, HUE & CRY's rows take the defaults), and the two unearned tests run over every story in `COMPLETE_DOORS`, now HUE & CRY and The Clockwork Dark (`UNFAILABLE` per story; the tests' ids gain the slug). `tests/clockwork_walks.py` is the flagship's card-only walk harness (`Walk`, `WALKS`, `DOOR_DECKS`, and the condition helpers T10's door simulator takes over). Test-only; the story's CHANGELOG has the rows. `tests/test_social_seam.py` passes run alone (its import of `tests.test_local_mode_golden`, which reaches `tests/llm_golden.py`, moved to module level, and `tests/test_social_scene.py`'s import of it too), and `test_no_test_imports_llm_golden_inside_a_function` now flags an in-function import of any tests module that reaches `llm_golden` through its module-level imports, `from tests import llm_golden` included.
- Tests (v0.25.0 T16 fix round 1): `tests/test_hue_and_cry.py`'s six module-scoped measurement fixtures (`measured_law`, `measured_jobs`, `measured_agendas`, `measured_scrounge`, `measured_living`, `measured_acts`) each pin a temp storage root (`_own_storage`). They are set up before conftest's per-test redirect, so a scene with no shipped plate drew its procedural SVG into the owner's real `data/media/images/` (`f499a156b41cb920.svg`, rewritten on every run of the file); the session's storage check failed seven tests on it in T16's affected-file runs. A serial re-run of the batch after the fix left the file untouched.
- Tests (v0.25.0 T17, the release's full run): eleven tests and pins that earlier tasks' affected-file runs never reached failed alone on the T16 commit, each bisected and shown to be exactly its task's change: T8's empty `quests._meta` block (the levy's `event_seen` read) in two death digests (`tests/test_terminal_death_ending.py`, `T8_EMPTY_META`, asserted and taken out); T15's art in the flagship map digest (`tests/test_secret_locations.py`, mapped back through S21's pictures); 6510adc's world choices in READ RECEIPTS' two replay pins (`tests/fixtures/social/world_session_replay.json` and `turn_cost_replay.json`, re-recorded: every payload differs only by `world_` choices appended, the trajectory and the save identical); T14's narrator flags in `tests/fixtures/simulate/flagship_all.json` (the reckless policy's 12-turn walk raises one flag fewer and takes an approach; re-captured with `--write-golden`, the other three goldens unchanged); `the_works_below`, a find with no reprieve by design (`tests/test_doom_resistance.py`'s `FLAGSHIP_FINDS`); the levy, a bag-backed clock (`tests/test_state_schema.py`); and two tests whose patches now meet the levy's and the secret places' grammar reads (`tests/test_survival.py`, `tests/test_hosting_gate.py`). Test-only.
- Tests (v0.25.0 T17): the flagship's manifest `version` moves 0.2.0 -> 0.3.0, so the local-mode golden's sanction S24 moves exactly that key in the flagship's three recorded catalogue rows and the one launcher line naming it (`launcher_check.txt`, `launcher_main.json`), held by `test_the_version_sanction_is_exact`.

### Known gaps

- **The flagship's barter screen cannot sell.** `/api/trade` builds a vendor's `buys` from its stock list alone while `/api/intents/overlay` offers what `trade.deals_in` accepts, so the barter answers "Nothing you carry interests them" while the engine would take the sale; and at a trader not yet met the barter's rows cannot be pressed until a turn is played at that counter (`/api/trade` names the vendor by an opaque token the overlay does not share). Both fixes move the local-mode golden's recorded `/api/trade`, so they are v0.26.0's (docs/GOVERNANCE.md; CLAUDE.md, Deliberately deferred).
- The no-session atlas (`/api/codex/places` with no session) lists secret places, the flagship's `the_works` and `the_join` among them (v0.26.0; the fix moves HUE & CRY's recording).
- Five balance rows missed and recorded, never widened (Measured, above): the pinner's own and other rows, the marcher's and the drifter's turns, cautious at seed 42; the barrows' encounter rate is unmeasured.
- Live play covered part of Act I only (T16): the caravan, Acts II and III, any door walked by hand, the road floor's roads and the overlays' wear, take off, sell and recipe presses were not played live; nobody has listened to the sounds; READ RECEIPTS' scripted live walk is still not done.

## [0.24.1] — 2026-10-27

A repair release: v0.24.0's CI run failed one test on Linux, `tests/test_release_hygiene.py::test_every_file_a_governance_row_names_exists`, because two GOVERNANCE rows name `config/local.yaml`, the owner's gitignored machine layer, which exists on the owner's machine and never on CI. The check now leaves machine-local files out (`MACHINE_LOCAL`); every other named file must still exist.

### Fixed

- The GOVERNANCE file check no longer fails on CI for `config/local.yaml` (`tests/test_release_hygiene.py`).

## [0.24.0] — 2026-10-27

Sound effects for the engine and every story (the owner's brief, docs/superpowers/briefs/2026-10-13-sound-effects-brief.md; spec docs/superpowers/specs/2026-10-23-v0.24.0-sound-design.md), READ RECEIPTS' morning after and its four remaining life-event decks, and v0.23.0's deferred tail: the full balance pass, the docs pass and the whole-branch review. Live play with a model was deferred again by the owner (Changed, below).

### Added

- **Sound as data** (spec 3-5): `engine/games/sounds.py` reads the engine's `content/sounds/sounds.yaml` (the twenty-five engine events, each bound) and a story's `paths.sounds`, checks every 4.4 rule, and merges the two (engine first, the story's sounds and binds over it). A `sound:` config block (`enabled`, `root`, `cache_seconds`), `check_sounds` in the story validator, an `engine sounds` row in `doctor.py`, and the loader's cache in `LRU_CACHES` and `WARMERS`. A story that declares no sounds hears the engine's set and is byte-identical (dev-story declares none, by design).
- **The sound routes** (spec 10, `engine/api/sounds.py`): `GET /api/sounds` (the running story's merged catalogue; `{enabled: false}` when `sound.enabled` is off), `GET /api/sounds/catalog` (the engine and every story, only `hosting.stories` when hosted; a file row carries its `provenance`: author, pack, licence) and `GET /sound/<scope>/<path>` (a `.ogg` of the engine or of a story that declares `paths.sounds`, refused unless the name exists with exactly that case, `Cache-Control: private`). Hosted, all three are behind the login gate. The local-mode golden moves by its sanctioned S13 (the three URL rules in `app_shape.json`) and S12 (`paths.sounds` in the five declaring stories' catalogue rows).
- **The engine's fifteen CC0 sound files** (spec 8): Ogg Vorbis from Kenney's Casino Audio, RPG Audio, Impact Sounds and Sci-fi Sounds packs under `content/sounds/files/kenney/<pack>/`, copied byte for byte and lower-cased by `scripts/import_sounds.py` (which reads only the members it is named, from an untrusted archive), each recorded in `content/sounds/PROVENANCE.yaml` (path, sha256, bytes, pack and its version where the pack's licence states one, source page, archive and its sha256, member, licence) with each pack's own `License.txt` under `content/sounds/LICENSES/`. 216,524 bytes against the 1 MiB budget (48 KiB a file, at most 2 channels, 48 kHz). `computerNoise_000.ogg` is over the per-file cap, so NEON CITY's `neon.data` uses `laserretro_000.ogg`. Every file is bound by a sound row.
- **The client sound engine, triggers and settings** (spec 5.1, 6, 7): `ui/src/core/sound/` (a Web Audio synth with `.ogg` playback and a synth fallback, nothing before the first gesture), the shared play screen's cues (turns, choices, the roll card, the panels, the link, saving, endings) and a Sound fieldset in Settings (Master, Interface, Game, Alerts, Phone, World, Narration, "Mute all sound", "Quiet interface"); mute and the master also cover the narration audio. Sound is client-only: no turn or phone payload carries it (rule 1).
- **The audition page** (spec 11): `/?sounds=1` lists the engine's sounds and each story's, with play buttons, a filter, each row's key, events, source and licence, and a broken story's error. It edits nothing.
- **A palette for each of the six played stories** (spec 9): READ RECEIPTS (the phone's pops, tones, ringtones, lock and unlock; its Settings app chooses the ringtone and the notification tone), the flagship, the Wicked Garden, NEON CITY, THE LONG CON and HUE & CRY, each `paths.sounds` with a `data/sounds/sounds.yaml` over the engine's files, and their own events fired by their plugins.
- **READ RECEIPTS' morning after** (spec 12.1): a stay-over wakes into a `morning` scene, at the flat's kitchen or the host's home (`scenes.yaml` `morning:`, checked at load), closed by seeing them out or heading home, or by its own moments; it is the night's tail and counts no second scene. The phone payload's `scene` section gains `kind` and `id` (the one sanctioned payload addition).
- **READ RECEIPTS' four remaining life-event decks** (spec 12.2): `neighbour_party`, `lift_out`, `family_visit` and `wedding_invite`, six in all, and the validation that holds them (`engine/games/validation.py::_check_life_events`: a player row's `scene` that is no deck, a deck whose `when:` does not read the row's flag, a row with a `flag` or `news` but no `lasts_days`).

### Changed

- **READ RECEIPTS' balance harness plays full sessions** (spec 13; v0.23.0's T29b): `scripts/simulate_social.py`'s sessions put the phone down and play the world day through the engine's own narrated turn (work, plans and their scenes, dinner, the life decks, the morning after, the long-term steps, bed), with the phone capped at 60% of a session (`PHONE_SHARE`, a harness shape); `--phone-only` keeps v0.23.0's phone-only sessions. A run refuses any model server. New rows for scenes, deep growth, life events, the long-term stages, active relationships and the day-60 morning jump. Measured at the owner's 10-seed scale: 19 rows banded, 19 deferred by data (CLAUDE.md), one data change (`scenes.yaml` `end_bands`; the story CHANGELOG has the tables). The 40-seed confirmation the v0.23.0 plan called for was NOT run: the owner chose the 10-seed scale for this release's balance pass (2026-10-24), as 40 seeds would take about 17 hours per policy. `tests/test_simulate_social.py` holds the full-session rows as measured values (`FULL_MEASURED`) against their bands, `tests/test_social_balance_pin.py` fails when a balance file they were measured on changes, and `tests/test_social_save_size.py` pins a day-180 save per policy.
- A deliberate behaviour change (READ RECEIPTS data): the `wedding_invite` and `promotion` player events now run a window (`lasts_days` 5 and 7), so their news is offered as a `tell_about` topic for that long and then not (before, with no window, it was never offered).
- CI's suite runs `run_tests.py full --workers 2 --limit-minutes 240` in a 270-minute job, and `run_tests.py`'s `full` default is 240 (it was 120, in a 150-minute job): READ RECEIPTS' slow pins alone measured about 120 minutes at the balance pass (`tests/test_ci_workflow.py` holds the pair).
- The docs pass (v0.23.0's T32) and the whole-branch review: docs/AUTHORING.md, DESIGN.md, GOVERNANCE.md (its READ RECEIPTS rows rewritten to the shipped state; `tests/test_release_hygiene.py` now fails on a row naming a missing file or waiting for a task number), HOSTING.md (the sound routes, and that `sound.enabled: false` governs play, not serving), every story's README and CHANGELOG, this file's README and CLAUDE.md read against the code.
- Live play with a model was DEFERRED by the owner (2026-10-26; v0.23.0's T31). Never verified live: the addendum-4 meet-up walk in the browser pane; listening to the sounds; one click giving exactly one sound in a real browser; the order of a READ RECEIPTS rejoin frame and its `openSeq` bump on a real socket; whether NEON CITY's `neon.data` substitution suits the story; and the world and scene latency estimates against a person. No live model has narrated a scene, a world turn or a typed line. CLAUDE.md's deferred list records it.

### Fixed

- READ RECEIPTS' broken lift's minutes (`engine/social/world.py::go`) were charged to EVERY move while the lift was out; they are charged only to a move whose path passes the lift: one end in the flat upstairs (`places.is_upstairs`), the other not, so a move from the lobby or the lift itself is not charged either. A room-by-room walk through `bldg_lift` with core `travel` pays nothing extra (a GOVERNANCE NOT WIRED row).
- READ RECEIPTS' sleep (and the morning after a stay-over) for a player who works nights or studies: the `waking` window took the first awake band of the calendar day, the tail of the night before (a night shift's 00:00-02:00, a student's night out), so a bartender home at 02:30 slept to the next midnight and a student a day on. It now skips a band from 00:00 that ends by `clock.morning`, as the `morning` promise window does (`engine/social/windows.py`); a person of those shapes has the same `waking` initiation window.
- A morning at THEIR home that ran out of its moments left the player standing in the other person's home; it now sends them home, as "Head home" does (the travel charged), and says so.
- "...and say you'll do it again soon" claimed a plan whether or not `plans.make` made one; the receipt is worded from the result ("They don't commit to anything yet." when none was made; rule 1).
- A story declaring `paths.sounds` with no `sounds.yaml` made `/api/sounds` and the catalogue 500 (an uncaught `FileNotFoundError`): it is a `SoundError` the validator reports, the catalogue shows as the story's error row, and `/api/sounds` logs and answers with the engine's set alone.
- An absolute `sound.root` lost its leading slash and became project-relative on POSIX (rule 11); it is now used as given when absolute.
- READ RECEIPTS' client (the whole-branch review's wave B, `ui/src/stories/read-receipts/`): every phone sound now has a visible counterpart (spec §7: the buzz banner on a push with the phone down, `phone/Notice.jsx` for a message in another thread and for a match); system lines no longer sound as incoming; one sound per arrival; the deck's arrow keys bound only while the phone is up, focus moved between the layers and the hidden one inert; the plan sheet takes the engine's kinds; a resume clears a local pick-up; a late `game_started` no longer drops pushes. The story CHANGELOG has the player's view.
- `engine/social/turnstile.py::report_share` swallowed a failure silently; it logs at warning with the exception (it still never raises).
- The promise `phrases:` are documented as what they are: read on every player message, with a model or without (a model's proposal for the same window is the same promise); the code was right, its docstrings, spec R11 and AUTHORING said "with no model".
- Tests that could pass on nothing now cannot: the sound budget asserts it found files, the provenance check asserts the engine's files are there and checks a story's own files are bound, and the no-sound-in-payload test asserts each answer's status and covers a turn and READ RECEIPTS' phone action as well as the opening.

## [0.23.3] — 2026-10-23

v0.23.2's CI run errored all six tests of `tests/test_admin_no_play_text.py` in their shared setup on Linux, solo re-run included: "their voice note never fell due". Reproduced in `python:3.11-slim-bookworm` (pinned) on a fresh clone; the failing run's save held the player's voice-note ask `pending` seventeen game days on, no read queued for it and no media row. A repair release.

### Fixed

- **An ask sent while their reply is still due is answered** (READ RECEIPTS, `engine/social/convo.py`). The burst rule folds a player's send into a reply already due (re-decided in place, or, while a voicing pass holds it, left to the pass's commit), but an ask (`request` message) is answered only by the person's read, and neither path queued one: the ask stayed pending for good. On Linux the test's ask reached the worker 9 ms after its voice note, before the background voicing pass had worded the reply to it (on Windows the pass has, in practice, committed first). `on_player_send` now gives an ask the read branches whatever is due (their read at the ask's minute in an open conversation), and `after_commit` does not count an ask as the player speaking after the pass's snapshot, so the answer is not followed by a second, plain reply. `tests/test_social_convo.py::test_an_ask_sent_while_their_reply_is_due_is_still_answered` (unmarked and marked) failed before the fix.
- `tests/test_admin_no_play_text.py`: a timeout of the voice-note wait names the porch thread's last messages and, as last saved, its asks and media rows; and the resume after the socket turn re-sends on a 409 busy answer (bounded), as the phone actions already did: in the container the run could still hold its turn lock a moment after the socket's turn answered.

## [0.23.2] — 2026-10-23

v0.23.1's CI run failed `tests/test_social_turn_cost.py::test_a_world_turn_at_day_60_costs_little_and_moves_nothing` on Linux ("the save after the turns moved") while its turn payloads matched the Windows-recorded fixture. Reproduced in `python:3.11-slim-bookworm` (pinned) on a fresh clone; the two day-60 saves, dumped as sorted JSON, differed in one value: p0387's `matched_at` (in `people` and in `apps.matchstick`), `170.38475129978946` on Windows and `170.38475129978943` on Linux. A repair release.

### Fixed

- **One seed, one save, on every platform (AGENTS.md rule 11).** `matched_at` is a like time plus a lognormal delay (`matching.see_like_hours` -> `behaviour.lognormal_minutes`), drawn through `random.gauss` (libm `log`, `cos`, `sin`) and `math.exp`; MSVC's and glibc's libm round the last bit differently. New `engine/game/detmath.py` computes `exp`, `log`, `pow`, `sin`/`cos`, `erf`, the normal CDF and its inverse (AS241, the stdlib's own fallback) in software through `decimal`, and `gauss` with `random.Random.gauss`'s own algorithm (the same two draws, the same spare on `gauss_next`). Routed through it: `behaviour.lognormal_minutes`, `growth._jitter` and the guarded halving (now an int power), `this_or_that.chance_of_a`, `population._age` (was `statistics.NormalDist`) and its selectivity draw, `scene`'s prior and moment draws, `foraging.depletion_multiplier` and `ledger.StoryLedger.decay` (were float `**`). The results are the correctly rounded value in all but vanishingly rare cases, and the same bits on both platforms.
- `tests/test_detmath.py`: a scan of `engine/` for any libm transcendental, libm-backed `Random` distribution, `NormalDist` or float `**` outside `detmath` (failed on v0.23.1, naming every site above); every such engine draw re-run with `math`'s and `random`'s functions moved one ulp (another platform's libm) must give the same floats (failed on v0.23.1: `lognormal_minutes` first); and detmath's results pinned as hex floats recorded on Linux, passing on Windows.
- Re-recorded on Windows: `tests/fixtures/social/turn_cost_replay.json`'s `save` digest only (`0966d3b9...` -> `6117b427...`); its 17 turn payload digests and `world_session_replay.json` are unchanged. The Linux fast tier (`run_tests.py fast`, 8136 passed) passed with every other fixture as recorded on Windows.

## [0.23.1] — 2026-10-23

v0.23.0's CI run (39867929090) failed one test, `tests/test_social_turn_cost.py::test_a_world_turn_at_day_60_costs_little_and_moves_nothing`, and its log named no reason. A repair release.

### Fixed

- The world-turn cost bound (400 ms median at day 60) holds on the owner's workstation only; on a CI runner (`CI` set, two shared vCPUs) a wall-clock bound times noise, so there only the test's byte-identity pins hold.
- `scripts/run_tests.py`'s summary gives pytest's one-line reason for each failure ("why (pytest's short summary):"), from the outer summary only, so a log read only through the summary (CI's) names the cause (`tests/test_run_tests_script.py::test_the_summary_gives_pytest_s_reason_for_each_failure`).

## [0.23.0] — 2026-10-23

READ RECEIPTS, reworked from the owner's playtest (brief and addenda: docs/superpowers/briefs/2026-10-13-read-receipts-growth-brief.md; spec: docs/superpowers/specs/2026-10-14-v0.23.0-read-receipts-rework-design.md). People grow at their own pace (a disclosure depth, an openness meter, willingness per step), conversations are episodes with instant replies and promises kept in engine state, there is no set time on dating (plans with a kind, a venue and a time of day in words), phone numbers follow the conversation and not the calendar, and the world outside the phone is played: 28 places (the player's flat and its rooms, homes for the cast, venues) with 48 plates, in-person scenes with the person you meet (the narrator voices them under the texter's fact checks), chance meetings, homes and visits, living together, engagement and marriage as live stages (never an ending), and life events. A v0.22.0 save loads and is upgraded. The voice is reworked (per-person memory, recap jobs, a narration turnstile so a world turn and a voice pass never overlap). Sound effects and the rest of the story's life-event decks stay in v0.24.0.

**Deferred to the end of v0.24.0 (the owner's word, 2026-10-23):** T29b (the full balance pass over full sessions, including the 40-seed simulator confirmation), T31 (live play with a model, including the addendum-4 meet-up walk), T32 (the docs pass) and T33 (the whole-branch review). v0.23.0 therefore ships with phone-only measurements (T9), no live model run and no whole-branch review; the simulator rows that missed their bands stay deferred by data (CLAUDE.md). T24 (the morning scene) and T25 (four more life-event decks) were moved to v0.24.0 at checkpoint C1.

### Added

- v0.23.0 T28: hosted, the rest. The narration share is reported as `phone` metric rows (`narration_world`, `narration_voice`; `ms` held, at most once a minute per run; no new kind). `hosting.drain` also waits for a phone story's world turns waiting at, or holding, the narration turnstile (they hold no turn lock while they wait). The admin no-play-text scan plants scene narration, a recap, a story, a chance scene's narration and a held text; the scripted worker probe can plant them and forces availability and boundary draws under `scripted.always_replies`.
- v0.23.0: an `xai` image provider (`media.image_provider: xai`, `engine/media/providers/xai.py`) calls xAI's image API directly, so art generation no longer needs the Grok CLI signed in. Key in a gitignored `xai_api_key.txt` or `XAI_API_KEY`; tests stub HTTP; not verified live.
- v0.23.0 T26: READ RECEIPTS' art subjects (48 plates over its 28 places), manifest and the three `paths.art_*` in its `game.yaml`; the local golden's READ RECEIPTS row carries them. No engine change in the subjects; the plates are rendered through the `xai` provider (T27, in the story's CHANGELOG). Every frame of a phone story carries its place's plate: the resume frame, a phone action's answer and a world turn's payload carry `scene_image` (`engine/social/away.py::resume_frame`, `engine/social/turn.py`, `default_state.run_turn` gated on `social.declared()`, `default_scene._meet_if_here`), and `ui/src/core/store.js` takes a turn's `scene_image` when it has one (other stories' turns carry none; `tests/test_social_scene_image.py`, `ui/tests/rr-scene-plate.test.jsx`). `ui/tools/screenshots.mjs` takes `read-receipts-world` and `read-receipts-beside`; the README shows all three world captures.
- v0.23.0 T23H (addendum 4 §7): the owner's playtest, replayed. `tests/test_rr_playtest_replay.py` walks the sequence through the real routes (`/api/phone/action`, `/api/game/choice`) with the storyteller stubbed and every draw forced: go to The Anchor through the Places app, ask to meet there, put the phone down, "Wait for {name}", the arrival and the scene's moves in one frame, a typed line, a held text landing when the scene ends, and typing at home. Each of symptoms (a)-(d) is asserted where it used to happen. `ui/tests/rr-playtest.test.jsx` holds the client side: the world's choices after a phone action with no refresh, the arrival line with the scene's choices in one frame, and the compose box. The browser-pane walk (A4 §7.5) is written out as the plan's Task 31 Step 0. Docs: the main spec's sections that A4 §9 names are corrected, GOVERNANCE gains the background-people row, and CLAUDE.md carries the status, the deferred rows and a roadmap note on strangers. No engine or client source changed.
- v0.23.0 T23G (addendum 4 W9; C3, I7): chance presence for a `paths.social` story. `engine/social/presence.py` gains the chance tier: `chance_here(state, location)` (venues only, not at work; the candidates are the live contacts, at most `chance.max_candidates`, most recent contact first, less the blocked, unmatched, ghosting, away, household partner, `now`/`tonight` planned and scene person; one counterless `stable_rng(seed, "chance:<pid>:<day>:<block>")` per person and block decides out-or-not under `chance.prob[status]` and picks one of `places.fitting_venues`, `pick_venue`'s overlap factored out with no behaviour change; at most `chance.max_here`, by pid). `here_view` carries `chance`, `with_player` and `where` read it; with no view `with_player` asks about one person (their own draw, the whole tier only when it puts them here), so the delivery seam (`messaging.held`, per due event) stays O(1) a person. Measured at a day-60 save (1,691 people rows, 71 live, 45 candidates): `here_view` 0.82 ms median / 0.86 ms p95 at a venue, 0.014 ms off one; 47 delivery-seam questions 1.33 ms. No global, no cache. `scene.py` gains `kind: chance`, the world `scene` target `approach:<pid>` ("Go over to {name}", `approach_options`), the prior's `chance.prior_bias`, `_end`'s gates (the number swap only under `willing.number`, `numbers -> meeting` only under `willing.meet`, `meets_good` only from `meeting`; every other kind unchanged and asks no `willing`) and `_close_options`' gate (the plan-making closers only under `willing.meet`). A chance scene's end writes the person row's `chance_met` (one "<day>:<block>" string; no re-approach that block) and queues no `post_meet`. `turn.run_mechanics` and `default_scene._meet_if_here` call `messaging.release_held`, so texts held by a chance presence that a block boundary ended land at the next action or turn, whose pass voices them. The chance tier is computed once per world turn or phone action: `presence.one_pass()` (around `default_scene`'s social world turn and `turn.run_mechanics`) memoises `chance_here` in a ContextVar (`kinds.PRESENCE_PASS`, classified `per_context`) that every recorded social effect clears; it was computed six times a turn. After a run-in the person stays present, only not approachable (`scene.approach_options` reads `chance_met`). A chance scene's narrator line reads "in person: you ran into each other at The Anchor." `scenes.yaml` gains the optional `chance:` block (`check_data`). The payload's `world` section gains its sixth key, `here: [{name, kind: contact|around}]` (W8's background people on shift as `around`), and `world.narration_block` an "Also here" line; `World.jsx` draws "Also here" on the plate, names only. READ RECEIPTS' `storyteller.md` softens "Name only those listed" and rewraps VOICE. `tests/test_social_chance.py` (new); `tests/test_ui_contract.py` pins six keys and a names-only `here`. No other story's turn, payload or golden moves (the tier is reached only through `engine/social`).
- v0.23.0 T23F (addendum 4 W8, W10): READ RECEIPTS declares `paths.npc_schedules` for seven background people with no `home` (`games/read-receipts/data/world/npc_schedules.yaml`; `npc_sim`, PEOPLE HERE, dossiers and the cast gate unchanged, the roster these seven only), and its `storyteller.md` gains the 80-200 word target, CHOICES, TYPED LINES and WHO IS AROUND. No engine code moves. Re-recorded for this story alone: the `READ_RECEIPTS_ROW` in `tests/test_local_mode_golden.py` (the `games.json` row gains `paths.npc_schedules`); no other fixture moves. AUTHORING 3.15 documents `npc_schedules` in a phone story.
- v0.23.0 T23E (addendum 4 §3, §3.1, W7; C2, R1): typed world input for a `paths.social` story. Both route handlers hand `custom_text` to `run_guarded(..., typed_text=)`, read only by `_run_world_turn` (the `paths.social` turnstile branch), after its first inbox drain and under the turn lock: new `engine/social/typed.py::intent_for` turns the line into ONE intent the engine offers now (`match_offered`: a legal `do` or core `travel` target by a closed matcher over `activities.yaml` `say:` and `typed:`; in a scene a named topic, else the new `talk` move), re-checked against `legal_intents`, or `{}`. The route never accepts a client intent and `resolve_player_intent` still returns `{}` for typed text (its docstring points to the new reading). A typed intent's receipt carries `typed: true` and a `typed_line` that `prompts.summarise_receipt` leads with; only the action and target are logged. `scene.MOVES` gains `talk` (`MOVE_WORDS` "You talk"), which replaces `phone` among the offered moves; the `phone` row still scores the phone picked up in company. `world.check_activities` checks `say:` and `typed:`. Seam pin 10 (`tests/test_social_seam.py::test_a_typed_turn_carries_no_intent_for_every_other_story`): no other story's typed turn carries an intent or imports `engine.social.typed`; no other story's turn, payload or golden moves.
- READ RECEIPTS, task 23D: a quiet phone while together. `messaging.held` / `_land_due` hold a due text while the person is with the player (`presence.with_player`), re-pushing the same event `together.hold_retry_minutes` on; `voicer._voiceable` skips their unvoiced texts; `Decision.after_together` marks a text that waited. Gated on a story declaring `social`.
- Build freshness guard: `npm run build` now writes `dist/build-source.txt`, a hash of the build inputs (`ui/tools/build-source-hash.mjs`: CRLF normalised, package.json reduced to its bundle-relevant keys), and `tests/test_ui_contract.py::test_the_committed_build_is_not_behind_its_source` compares it with the hash of the inputs committed at HEAD. The old git-history comparison could not be satisfied by a comment-only change to `ui/src` (a rebuild is byte-identical), and could not see a dist built from stale source.
- v0.23.0 T23C (addendum 4 W2-W4, C1, I3-I5): READ RECEIPTS' plans are kept in place (see the story's CHANGELOG). Engine: a `now` / `tonight` plan row gains `due_at`, `arrives_at` and `arrived` (`plans._arrival`: travel by kind plus a lateness from a counterless `stable_rng` keyed on the plan id); patience, `running_late`, the `late` op and the quiet lapse count from `arrives_at`, and `_upgrade` recomputes them; a plan made in person arrives with the player. A new event `plan_arrive` only records the arrival (`social_plan` op `arrived`) and queues the `arrived` text when the player is elsewhere; `plans.meet_if_here` opens the scene where the clock has stopped (`world.go`, `put_down`, the end of `do`, the world verb `scene`'s new `plan:<id>` "Wait for {name}" target, `end_scene` staying, and `engine/scenes/default_scene.py::_run_world_turn` after its drain, a `paths.social`-only path). An interruptible activity and `wait next` stop at an arrival at the player's place. New `engine/social/presence.py` (the plan tier of where the cast is; stateless). A new agreement STATE check, `arrival_claimed` (relationships.yaml `arrival_claims`), re-run at commit; the texter's plan line gains where they are, from the snapshot's plan rows. `turn.world_fingerprint` covers the open plans and their arrivals. `_run_world_turn` rewrites the returned frame (and `last_turn`, and a second socket `turn_update`) to the scene's choices plus "<name> arrives." when its `meet_if_here` opens one; `turn.wait` ends with `meet_if_here`; an arrival at the player's place with the phone up is a no-model `arrived` notification and is never stood up; `arrival_claimed` is judged only with a plan open and skips "my <relation>" and contact-name subjects. No other story's turn, payload or golden moves.
- v0.23.0 T23: READ RECEIPTS' scene UI (see the story's CHANGELOG). Engine: the payload's `world` section gains `household` (`scene.household_card`: `pid`, `name`, `where`, `portrait`, or `{}`); `turn.run_mechanics`' answer carries `away.world_choices` instead of `[]`; `scripts/screenshot_runs.py` gains the `world` and `scene` runs; `ui/tools/layout-check.mjs` drops its injected choices and walks Places and the plan sheet. No other story changes. The committed `dist` is rebuilt.
- v0.23.0 T22: READ RECEIPTS' conversation UI (see the story's CHANGELOG). Engine: a new phone verb `set_wake {to: on|off}` (skill `social_set_wake`) sets `settings.wake_for_messages`, which the payload's `settings` now reports; a phone story's resume frame carries the world layer's legal choices (`engine/social/away.py::world_choices`, `resume_frame`) rather than none. No other story's resume or payload changes. The committed `dist` is rebuilt.
- A v0.22.0 READ RECEIPTS save loads (v0.23.0 T20, spec §16): `SaveStore.load`, after `GameState.from_dict`,
  calls `engine/social/migrate.py::upgrade` for a `paths.social` story only (lazily imported, gated on
  `social.declared()`; every other story's load is unchanged and `CURRENT_SAVE_VERSION` does not move). The
  upgrade decides everything reading only (`_plan`), writes through the new engine-only `social_migrate`
  effect (`op: apply`, then `op: seal`, which alone sets the slice's `schema: 2`, last) and the effects it
  builds on, and is idempotent; any fault is a `MigrationError` and the save is refused, never half-migrated
  (docs/STATE.md has the table). `SessionStore._build` refuses a phone slice at any schema but 2, so a route
  that bypassed the load cannot voice a v0.22 slice. `messaging._last_at` is public (`last_at`), and
  `memory.bridge_of` builds a bridge from thread rows. `GameState.from_dict`'s `home` -> `apt_lounge` alias
  (`places.LOCATION_ALIASES`, T10) is deleted: the migration maps the location. The fixture
  `tests/fixtures/social/v022_save/` is a save RECORDED by v0.22.0's own code at 60215f4
  (`record_v022.py`, run in a worktree, its README); `tests/test_social_migrate.py` resumes it by each route
  (local, hosted, `SaveStore.load`) and checks every table row, the archive kept whole, and a
  save-load-save that round-trips byte for byte.
- READ RECEIPTS' long term (v0.23.0 T18, spec §12; F29): the stages `living_together`, `engaged` and
  `married` are reached (`relationships.yaml`: `{willing: move_in}` from `exclusive`, `{willing: propose}` from
  `exclusive` or `living_together`, and the new trigger `event` for `married`), and are live
  (`relationships.LIVE_STAGES`): none is an ending. The household is its own record, `state.social["household"]`,
  written only by the new `social_household` effect kind (`move_in`, `move_out`; `kinds.SOCIAL_EFFECT_KINDS`):
  `relationships.apply_move_in` moves the stage only from `exclusive` and at `engaged` or `married` records the
  household alone (m6), writing one history row; ending, fading, expiring, an unmatch or a block moves the
  partner out (`social_stage`, `matching._e_unmatch`), and an open `their_place` plan with them lapses as they
  move in. `engaged_since` is written by
  `social_stage`. The player's `ask` gains `move_in` and `propose` (`relationships.ask_kinds`, `ask_ready`), the
  person's proposals gain `move_in` and `propose` (through `legal_proposals`), and the scene closer `propose`
  makes them engaged. The `wedding` life event (`life_events.yaml`, `plan: wedding`) queues the engine's own
  `wedding` plan (`plans.make_wedding`, at the registry office; it blocks no other plan and never lapses, and
  is called off at an end, a fade, an expiry, an unmatch or a block, `plans.call_off(kinds=)`)
  `wedding_after_days` after the engagement; arriving opens `scene.open_scene(..., kind="wedding")`: only
  `scenes.yaml` `wedding.moves`, every band floored at `fine`, no closer, and `married` at its end. With a
  household partner home and free (`convo._status`), the world verb `scene` opens `kind="at_home"` with no plan,
  and the narrator gets the partner's scene line and companion block (`scene.present_pid`, `narrator_lines`;
  `default_state.run_turn` fact-checks that turn's prose against `agreement.HOME_PROSE_CHECKS` only -- the
  profile, other people, the stage -- since "see you tonight" at home is no plan, and appends a turn's opening
  scene lines only when a scene open as it began has ended) plus `scene.household_line`. The partner who lives
  with the player gets no `their_place` plan (`plans.ask_refusal(kind=)`, `plans.make`) and never moves house
  (`life._eligible` skips a `home: redraw` row for them). Being seen
  (`life.seen_check`, `life._seen_drawn` on SOCIAL_LIFE) runs at every scene's end. The voice's YOU AND THEM
  says "You live together" with the household, and moving in counts as a step taken only with it
  (`agreement._taken_commitments`).
- READ RECEIPTS life events (v0.23.0 T17, spec §11): `engine/social/life.py` and the `social_life` effect kind
  (`kinds.SOCIAL_EFFECT_KINDS`). A daily hook (`events.daily_hooks`, SOCIAL_LIFE) draws the player's own events
  and each live person's from `life_events.yaml` (checked at load by `life.check_data`, and by
  `validate_content`). A person's events write a canon line, a follow-up, the next episode's `news` (told once
  by `convo.decide` as the situation `news`), a mood for its days (`social_regard` gains `mood_hours`), a new job
  (`life.person_now`, read by `who_now`, the voice's snapshot and the agreement view; `population.profile`
  stays the seed's) or a new home, and a holiday makes them unavailable (`convo.available`). A hard event is
  supported by a reply or a scene (`growth.gain("support")`, once; `growth._STUBBED` is empty). The job offer
  is a `stay_or_go` request that `relationships.answer` hands to `life.answer_request`. The player's events are
  `tell_about` topics (`scene._move_options`), narrator lines (`world.narration_block`), a sign-off reason
  (`convo._reason`), overtime in the player's work band (`windows._lengthened`) and a slower `go` while the
  lift is out. `life.forget_past` prunes past events at every save (`saves.compact`).
- READ RECEIPTS homes and visits (v0.23.0 T16): the `stay_the_night` closer (`engine/social/scene.py`
  `stay_offered`, `stay_the_night`, the `social_scene` `stay` op). Story detail in
  games/read-receipts/CHANGELOG.md.
- The companion in the narration (v0.23.0 T15, spec §10.6, I10, R5; pre-flight F29). While a phone story's
  in-person scene is open, `engine/social/world.py::narration_block` carries the companion block
  (`scene.companion_block`: `growth.who_now`, where you are, the person's memory parts through
  `memory.budgeted` and voicing's own block builders, this moment in the engine's words), budgeted to the
  new config `social.world.companion_tokens` (1200); plain titled lines, no register line. The scene's
  prose is held to every texter fact check (`agreement.check_scene_prose` over `agreement.scene_view`,
  one sentence a bubble via `agreement._sentences`): `profile_contradicted`, `another_person`,
  `stage_claimed`, `promise_claimed`, `plan_claimed`, `commitment_claimed`. The checks read narration
  through `AgreementView.companion` (the companion's name forms and pronouns): the companion's own claim,
  or the player's, counts; a claim whose subject is someone else (another pronoun, another contact's
  name, "her brother says") does not; the profile is read from the companion's attributed quotes and the
  narration's statements about them, another person only in their mouth. In a scene a commitment holds
  only when a closer recorded it or the stage is past it, and a promise may be named only as one already
  held: nothing the narration states is adopted. `StorytellerAgent.run_turn` gains `prose_check` (None
  for every other caller, and `default_state.run_turn` passes it only on a turn that began in a scene):
  a first failure retries once through the evaluator's retry path with the correction as one more note,
  in the same call, turn and turnstile hold; a second ships `scene.receipt_lines` (the moment's engine
  words) in place of the prose, logged at INFO (`operation=scene_prose`, check names only) and counted by
  a hosted `phone` metric row, event `scene_prose` (new member of the `phone` kind's `event` enum),
  status `fallback` (`default_scene.report_scene_prose_fallback`, through `phone_metric`). With no model a
  scene turn shows its receipt lines too (§21). A kept moment row carries `too_deep` when it was one.
  The scene line and block are read BEFORE the intent, so a closer's turn (the
  scene already ended) is narrated with the facts it is checked against (`scene.narrator_lines`, handed to
  that turn's prompt beside `narration_block(agreed)`); the scene's correction lines speak in the
  narrator's frame (`scene.SCENE_CORRECTIONS`, the companion by name; voicing's texter lines unchanged);
  a scene promise is judged by who made it (`AgreementView.player_windows`, `agreement._promise_hits`);
  a scene turn's stream is held until its prose passes, so a rejected draft never reaches the screen; the
  receipt lines ship with the engine's own choices (`scene.engine_choices`, the legal moves), never the
  rejected draft's; the block opens with one line saying whom "you" and "they" mean inside it.
- The director's fourth wait (v0.23.0 T14, spec §10.1 N4): `engine/content/director.py::ensure_scene` deals no deck while a phone story's in-person scene is open; the deal waits unspent and lands on the first turn after. Asked only through `social.declared()` and `social.scene_open`, so the other six stories import no social submodule there (seam pin 8, `tests/test_social_seam.py`).
- Scenes (v0.23.0 T13, spec §10.1-§10.4, §19.6): `engine/social/scene.py`. A kept plan's arrival opens a
  scene (`scene.open_scene`, from `plans.arrive`), `state.social["scene"]`, written only by the new
  `social_scene` effect (ops `open`, `moment`, `round`, `phone`, `record`, `turn`, `end`), which joins
  `SOCIAL_EFFECT_KINDS` while v0.22's `social_meet` LEAVES it with `meets.py` (deleted). The scene owns the
  turn: `intents.scene_owns_turn` gains `_social_scene_open` (asked only of a state with a social slice,
  through `social.scene_open`), and `legal_intents`' `paths.social` branch offers `scene` and `close` (and
  `do` for scenes.yaml's shared activities) before the shift's; `SOCIAL_WORLD_ACTIONS` is `{do, go, scene,
  close}`, with the system-only skills `social_scene` and `social_close` and their `to_tool_call`,
  `SKILL_FOR_ACTION` and `REFUSAL_KEY_FOR_ACTION` rows. The evaluator learns the moment bands as receipt
  outcomes: `contradicts` fails a landing narrated over a `social_scene` receipt whose band is `misstep`
  (`_CLAIMS_LANDED`), read from no other receipt. `default_state.run_turn` gains one post-turn hook,
  `scene.archive_turn` (the scene turn's narration to the archive as a `scene` row), behind
  `social.declared()`, so no other story imports or runs it (`tests/test_social_seam.py` pin 10). A
  conversation episode of kind `scene` opens with the scene and closes only at its end (m9); growth's
  scene-moment gain is switched on (`growth._STUBBED` loses `moment`); the end swaps numbers, moves
  `numbers` to `meeting`, counts `scenes_done` and `meets_good`, and queues `post_meet`. `plans.make` gains
  `in_person` (a closer's plan: no time to find, no flake). Venues moved to `places.py` (`venues`, `venue`,
  `place_line`, `pick_venue`, `venue_faults`); the `scene` payload section (`{pid, name, stage_words,
  closeness_words, portrait}`, words only); `scene.check_data` runs at load and in `validate_content.py`
  (`StoryValidator._check_scenes`), refusing a move key beyond `label`, `minutes`, `fit`, `bands` and a
  `fit.traits` key that is no population trait (F23); `memory.DUE_KEYS` gains `band`; config
  `social.meets_kept` is replaced by `social.scene_moments_kept` (12). Deleted with `meets.py`:
  `tests/test_social_meets.py`, its surviving cases moved to `tests/test_social_scene.py`.
- The narrated turn, opened for a phone story (v0.23.0 T11, spec §3.6,
  §8.2-§8.5, §14.4, §20.1's world side). `engine/social/world.py`: the
  saved `phone_up` flag (`pick_up`, `run_mechanics`' first step after the
  inbox; `put_down`, a phone verb), `world_turn_refusal` ("Put the phone down
  first."), the activities (`activities.yaml` beside `paths.locations`,
  `check_activities` at load), `do` with `advance_interruptible` (event by
  event through `clock.advance_time`, stopping at the first notification
  that may wake the player; a buzz-stopped activity's end kept as `resume`
  for "Carry on"), work (`at_work`, `work_until`; `legal_intents` offers
  only `carry_on_working` and `leave_early` then), sleep to the player's
  waking band at least `clock.min_sleep_hours` ahead, `go` and
  `go_targets` ("Head home" first from outside the flat; the open plans'
  destinations, then the venues by shared hobbies; at most eight), the
  Places app (`places_targets`, the phone verb `go`, the payload's `places`
  section `{venues: [{id, label}]}`), the buzz (`buzz`, from
  `counters["notification"]` against `buzz_from`), `narration_block`, and
  the `social_go` effect (`op: place`; in `SOCIAL_EFFECT_KINDS`).
  `engine/game/intents.py`: `SOCIAL_WORLD_ACTIONS` (`do`, `go`), their
  `SKILL_FOR_ACTION`, `REFUSAL_KEY_FOR_ACTION` and `to_tool_call` rows, and
  the world branch of `legal_intents`, all behind `paths.social` (seam pin 3);
  `execute_intent` resolves those actions as the system (Plan decision 4:
  `social_do`, `social_go`, category WORLD; `social_put_down`,
  `social_places_go`, phone skills). `engine/scenes/default_scene.py`:
  `run_guarded`'s body is `_run_locked` (lifted verbatim), and a session with
  a narration turnstile runs a turn with no runner through `_run_world_turn`
  (the turnstile first, holding no lock; the turn lock tried; the `phone_up`
  re-check; the inbox drained before and after; then
  `voicer.request(session, now=True)`, which brings a pass the turn
  deferred out of its backoff). The choice route and `player_choice` refuse
  only while the phone is up (409 / `turn_error` with `phone_up: true`);
  `turn.played_on_the_phone` is removed. `engine/agents/governance.py`:
  the `SocialWorld` directive (priority 40), named by READ RECEIPTS alone;
  `config/default.yaml`'s chain is untouched (seam pin 4).
  `messaging.notify(..., promise_id=)` names a person's promised message's
  promise on its notification row (a sleeper's wake rule), left out of the
  client's rows. Tests: `tests/test_social_world.py`,
  `tests/social_world_stub.py::StubNarrator` (a storyteller with no model),
  `_live_session(llm_fn=)`; seam pins 3-6 and 9 (`tests/test_social_seam.py`);
  `test_every_world_skill_has_a_world_verb`; the local-mode golden's READ
  RECEIPTS row edited in place (version, directives, `paths.decks`).
- Edges in minutes (v0.23.0 T10, spec §8.1, I3): `engine/game/locations.py` accepts
  an optional edge key `minutes` (0-59; `hours` defaults to 0 with it, a bad one is
  dropped and logged), `GameEngine.move_to` charges `hours + minutes/60`,
  `MoveResult.minutes` is reported only when non-zero, and the travel label
  reads "Kitchen, 1 min". An edge without `minutes` is unchanged (seam pins 1-2),
  so no other story moves. READ RECEIPTS' world grows to 28 locations
  (`engine/social/places.py`; story CHANGELOG). A v0.22 `home` location becomes
  `apt_lounge` through the migration at load (T20; T10's `from_dict` alias is gone).
- The narration turnstile, voice side (v0.23.0 T8, spec §20.1 N1, N3,
  m10): `engine/social/turnstile.py` (`Turnstile`, `WORLD`, `VOICE`,
  `NULL`, `of(session)`, `world_wait_seconds()`), so one READ RECEIPTS
  player's world turn and voicing pass never both ask for a narration
  ticket. `GameSession.narration_turnstile` (never saved) is built by
  `SessionStore._build`, before the session is published, only for a
  story declaring `paths.social`; every other story's is None (seam pin 9,
  `tests/test_social_seam.py`). `voicer.run_pass` now works one model call
  at a time, each holding the turnstile it only TRIES
  (`try_acquire_voice`): busy, the pass answers the new `deferred` outcome
  (`voicer.OUTCOMES`), not an attempt, re-queued by the scheduler on
  `social.voice.commit_retry_ms` (`VoicePass.deferrals`), and
  `run_until_quiet` stops on it. Each call is admitted (hosted) and
  snapshots ONE person (`voicer.snapshot(session, p, limit=1)`, the people
  left counted on `VoicePass.more`); the recap runs under the turnstile
  too, and a recap card still gets no typing dots. A pass dropped after
  `social.voice.max_attempts`, or past its deadline, commits each OPEN
  episode's due reply as its templated fallback
  (`voicer.commit_open_fallbacks`; a busy turn lock parks it in the inbox
  as `{kind: open_fallback}`). `engine/locks.py` gains "THE NARRATION
  TURNSTILE" (turnstile, then turn lock, then every listed lock) and its
  twenty-second leaf, `Turnstile._cond`; `tests/lock_order.py` gains
  `TURN`, `TURNSTILE`, `install_turnstile` and `track_turn_lock`, and its
  checker judges both holds before any rank lookup. The world side
  (`run_guarded`) is T11's. A busy admission after the pass committed a
  reply is progress, not an attempt (its commits are reported), and a call
  that would snapshot only people the pass already voiced asks no ticket
  .
- `scripts/screenshot_runs.py` sets the voicer's summary function too (a
  build and a served phone build), so a recap step takes its deterministic
  fallback and never reaches the production model (the gap came with T6's recap).
- Follow-ups (v0.23.0 T6, spec §7.3): `memory.add_open`, `close_open` and
  `followup_due`; `convo.decide` sets `Decision.followup_id` to the oldest
  due one (a burst's re-decision keeps it), and `social_voiced` closes it
  when that reply is committed. `relationships.apply_followups(state, pid,
  rows)` records a reply's `{about, when}` rows (`tomorrow`, `days:<n>`,
  `after:<window>`, `followup_due_at`) under `relationships.yaml`'s new
  `proposals.followups` row (`max`, at most 2), which `legal_proposals`
  never offers: T7's reply schema carries them. A broken player promise
  writes a follow-up ("your plans tonight", from the person's side since T7).
- The archive's `scene` row kind (v0.23.0 T6): `archive.append(directory,
  rows, *, kind)` (`ROW_KINDS`: `message`, `scene`), which `spill` now
  uses; a scene row pages like a message (T13 writes them).
- `conversation.yaml` `reasons_recap:` (v0.23.0 T6): the recap fallback's
  words for each `reasons:` key, checked at load to have exactly its keys;
  an episode's end now records its key (`end_key`).
- Willingness (v0.23.0 T5, `engine/social/growth.py`): `willing(state, pid,
  commitment) -> (ok, why)` over `growth.yaml` `willing:` (why: `not_yet`,
  `stage`, `needs`, `household`; `WILLING_WHYS`, `WHY_WORDS`), and
  `closer_soon(state, pid)`. `check_data` now refuses a `willing:` key
  outside its closed set, `days_since_exclusive` on any row but `move_in`, a
  stage that is not one and a value of the wrong type. Reaching `everyday`
  queues an `offer_number` event (`events.KINDS`, pre-flight F45), handled
  in `engine/social/convo.py` (`_on_offer_number`: `offer_skip`, the forceable
  `_offer_drawn` on SOCIAL_CONVO, a request of theirs and a due
  `offer_number` decision, a `voicing.SITUATIONS` row); a yes is answered
  through `relationships.answer`; an offer made before `talking` moves the
  stage only by the normal transitions (talking's own gate, then
  `numbers`' `from`), else the yes is refused. `convo.cap_key` and
  `convo.available_words` (read-only; `windows.work_bands`,
  `relationships.pending_offers`, `relationships.gate_spec_from` public).
  An ask made with no conversation going is carried into the conversation
  its read opens (`convo._open`), so it counts against that episode's cap.
  The payload gains a `hints` section (`engine/social/payload.py`): per live
  person `{closer_soon, available_words, number: {ok, why}}`, booleans and
  words, never a number; `number.ok` is `relationships.can_reach`, the Ask
  menu's own rule. `scripts/simulate_social.py` refuses, before any write,
  a run whose storage root is unset or the owner's (`_private_storage`,
  first in `Phone.__init__`).
  `tests/test_social_willing.py`; `tests/test_social_no_days.py` walks
  `growth`, `relationships` and `media.yaml` and fails on any day-ish key
  but its named exemptions.
- The fixed per-person attribute registry (`engine/social/attrs.py`): an
  owning module registers a drawer, `attrs.of` reads a person's attributes
  (computing, never writing, any not stored) and `attrs.materialise` writes
  them once at first match through `social_person`. Each is drawn from a
  counterless key, so no draw order can change it. Growth registers the
  first two (`pace`, `topics`, T2).
- Four rng streams: `SOCIAL_CONVO`, `SOCIAL_GROWTH`, `SOCIAL_LIFE` and
  `SOCIAL_SCENE` (`engine/game/rng.py`). Growth draws on `SOCIAL_GROWTH`
  (T2); the other three are drawn on by nothing yet.
- Growth (v0.23.0 T2, `engine/social/growth.py`): a per-person disclosure
  depth (five rungs, self-disclosure and topics only), an openness meter
  filled and drained only by engine-measured events (`gain`, `loss`), a
  fixed pace, archetype caps, a `guarded` count that halves gains for a
  number of episodes, floors and play counts per rung (never days), a
  counterless reveal of the next layer at each step and a history row, and
  `who_now`, the voice's who-they-are-now block (not yet given to the
  voice: T7). The closed disclosure vocabulary lives in code (`RUNGS`,
  `KINDS`, `COMMITMENTS`); `growth.check_data`, run by `social.load_all`
  and by `validate_content.py` (`validation._check_growth`), refuses at
  load a kind outside it, a rung listing another rung's kind, any unknown
  key in a rung, topic or layer row, a count in days, a `trait_mult` key
  that is not a population trait, a number of the wrong type or range, and
  `depth` on any willingness row but `number` and `meet`; `gain` and `loss`
  raise on an event they do not know. The new engine-only effect kind
  `social_growth` (ops `gain`, `step`, `guard`, `tick`, `reveal`) is its one
  writer; it refuses a person the player has not met, a gain with no amount
  and a reveal with no layer, and never makes a people row.
  `behaviour.Archetype` gains `growth` (`pace`, `cap`, `cap_in_person`,
  `decay_mult`, checked at load). `voicing._style_words` takes an optional
  `length` in place of the row's.
- Conversations (v0.23.0 T3, `engine/social/convo.py`): an episode per
  person (`people[pid]["episode"]`), written only by the new engine-only
  effect kind `social_episode` (ops `open`, `exchange`, `end`, `close`,
  `redecide`, `one_more`). In an open episode the player's send queues the
  person's `read` at the send's minute, so the reply is due at that minute;
  otherwise the read waits for `next_available` (their schedule and phone
  habits: `available`, a fixed `habits` attribute on `SOCIAL_CONVO`). The
  ghost and reply draws are per episode START (`_ghost_factor`,
  `_reply_factor`); a ghost cancels only `events.REPLY_FAMILY`. `decide`
  shapes each reply (`mode`, `min_bubbles`, `end`, `reason`) from the
  episode's length against its drawn target, energy and the minutes to the
  next schedule boundary (`boundary_minutes`); a burst is re-decided in
  place; a send made while a voicing pass holds the reply (`MARKED`) is
  answered by the next decision at the commit (`after_commit`). An episode
  lapses after `episode_gap_minutes` (the new `episode_lapse` event kind)
  and its closed row joins `recap_due` (bounded by the new config key
  `social.recap_due_max`, 20); closing ticks growth and, after a good
  sign-off, gains `good_end`; every reply decided gains `exchange`.
  A boundary is a change to LESS available only (review I1); a left-on-read
  spell holds the person's next read until their next boundary or
  `left_on_read_quiet_minutes` (`convo.read_hold_until`, `people[pid]["read_hold_until"]`).
  Initiations are a daily hook by window (`engine/social/windows.py`:
  `resolve`, `schedule_of`, which reads the player's job from creation's
  `attributes.job`). `convo.check_data` checks `conversation.yaml` at load
  and in `validate_content.py` (`validation._check_conversation`).
- Promises and sign-offs (v0.23.0 T4, `engine/social/promises.py`): a
  promise is engine state, `state.social["promises"]["pr<n>"]`, written only
  by the new engine-only effect kind `social_promise` (ops `make`, `keep`,
  `break`, `void`). It is made by the new phone verb `sign_off {who: me|you,
  window}` ("Talk later", skill `social_sign_off`: the line sent, the
  promise recorded, the person's reply a sign-off), by the person's own
  sign-off (`convo._maybe_promise`, the archetype's `promise_prob` drawn on
  `SOCIAL_CONVO`, recorded before voicing), by the relationships proposal
  `promise` (legal only while the episode is winding or signed off;
  `apply_proposal` takes `args`), or with no model by a phrase in the
  player's message (`promises.phrase_match`, agreement's matcher; a pending
  `promise_asked` the next decision accepts). An open promise of the same
  side and window whose span overlaps is the same promise (`make` returns
  it), so a chip's own line, a late decision or a repeated proposal never
  stacks a second. The person's promise queues the new event kind
  `promise_due` (their `promised_message`, inside the window); it is KEPT
  when that message is voiced (`promises.on_voiced`, from `social_voiced`'s
  handler) and void if it cannot land or is withdrawn (`promises.on_landed`,
  from messaging's due handler, now split into `_on_due` and `_land_due`).
  The player's queues `promise_close` (broken at the window's close plus
  the grace: trust, warmth and openness lost, and the next reply carries
  it once); a message in the window keeps it (`promises.on_player_message`,
  from `social_message`'s handler), and either is void if the person has
  gone. No ghost is drawn while a person holds an open promise
  (`convo._ghost_protected`). `engine/social/windows.py` resolves the
  promise windows (`morning`, `tonight`, `weekend`, `at_work`, `later`,
  `at:<hour>`; `first_free`; `owner_of`, the speaker rule); a window they do
  not have is their next free band, worded truthfully. `wait` gains a
  `promise:<id>` target per open promise (through `IntentVerb.extra`,
  labelled "Wait for <name>", or for the player's own "Wait until <window>
  (you said you'd message <name>)"), and `wait next` stops at a
  `promise_due` whose promise is still open (`turn.NOTIFYING`,
  `turn._stale_promise`). `relationships.ended` and
  `relationships.apply_regard_exact` are new; `growth.gain("promise_kept")`
  is no longer stubbed; `voicer.PERSON_ROW_MAPS` gains `promises`. The
  payload's new `promises` section (time-varying) lists open and recent
  promises in words only. `promises.check_data` checks `promises.yaml` at
  load and in `validate_content.py` (`validation._check_promises`).
- How long a person is away after a sign-off is data, by what ended it
  (`conversation.yaml` `talk.away_after_sign_off`, T3 review M6): a schedule
  boundary's sign-off at least until the boundary, a glance at work,
  energy, length and the player's "talk later" each their own minutes, in
  place of a fixed 15 minutes. A glance at work and the player's sign-off
  have their own reasons (`reasons.glance`, `reasons.player`).
- `social.FILES` names nine more fixed files (`conversation`, `promises`,
  `growth`, `topics`, `layers`, `plans`, `scenes`, `life_events`, `homes`);
  `social.world_dir()` finds `activities.yaml` beside `paths.locations`
  (`load_all()["activities"]`); `social.scene_open(state)` says whether a
  social scene owns the turn, False for every story without `paths.social`.

### Changed

- v0.23.0 T29a: a world turn's engine cost, cut with no behaviour change. Two serialisation shortcuts, each exact: `GameState.to_save_dict` copies its fields through `state._plain_copy` (a value of exactly dict, list, str, int, float, bool or None copied directly; anything else through the standard library's own `asdict` step), not `dataclasses.asdict`'s per-leaf `copy.deepcopy`; and `write_json_atomic` writes `json.dumps`' text in one write, not `json.dump`'s stream, which never takes the C encoder (a payload that cannot be written now fails before the temp file is made). Every story's saves and turns are byte-identical. Measured on a day-60 READ RECEIPTS run (`write_day_save(7, 60, "attentive")`, 1,691 people rows) at The Anchor, 15 typed world turns through `POST /api/game/choice` with `StubNarrator`, three runs each: median 366-375 ms (p95 400-405) before, 101-105 ms (p95 126-129) after; `to_save_dict` 114 to 13 ms and the save's write 88-94 to 17-18 ms (a world turn pays both twice and once: its transaction snapshot and its autosave). `tests/test_social_turn_cost.py` (new): the day-60 benchmark (`slow`, median held under 155 ms, payload and save hashes pinned in `tests/fixtures/social/turn_cost_replay.json`), a short world session's replay pinned in the fast tier (`world_session_replay.json`, recorded at f47ef9c before the change), `_save_asdict` against `asdict` for all seven stories and every non-JSON kind, and the atomic write's bytes against `json.dump`'s.
- v0.23.0 T23B: `ui/src/core/App.jsx` hands a story-owned `PlayScreen` `onCustom(text)` (sent as `custom`, as core's compose box does); READ RECEIPTS' world layer draws a compose box with it. No other story has a `PlayScreen`, so none changes. The committed `dist` is rebuilt.
- v0.23.0 T23A (addendum 4 W1): `turn.run_mechanics` writes a phone action's choice row into `session.last_turn` (it was returned but never saved, so its ids were refused as stale after any narrated turn, and a refresh restored the old row). A new `turn.world_fingerprint` (place, scene, work, clock, legal `do`/`go`/`scene`/`close`/`travel` targets) decides: unchanged keeps the narrator's row, changed rebuilds it with `away.world_choices(state, prefix="world")`, which now offers core `travel` (the flat's rooms, labelled by the place's name). A scene opened by a phone action is said in the engine's words, with no model call. Gated on `paths.social`; no other story changes.
- v0.23.0 T21: core's `ChoiceRow` takes an optional `disabledNote` (a greyed row with a note); `ui/src/core/App.jsx` hands a story-owned `PlayScreen` the same `onChoose` core's `Play` gets; READ RECEIPTS' payload gains the `world` section (`engine/social/world.py`). Other stories are unchanged.
- v0.22's `meeting` stage gate (warmth 70, trust 70) is removed (v0.23.0 T18): nothing read it once a scene's
  end moved `numbers` to `meeting`. `relationships.check_data` now refuses a gate on a stage reached by `meet`
  or `event` (`GATED_TRIGGERS`); the `numbers_pid` fixture and `scripts/screenshot_runs.py`'s numbers set-up
  set warmth and trust 70 as their own values.
- Plans, ask and upgrade (v0.23.0 T12): `ask_meet` follows `growth.willing(..., "meet")` (spec §9.2), its
  `gate: meeting` removed; `social_plan` `op: upgrade` turns an open `soon` plan into a `now` / `tonight` one on
  either side's ask (§9.3); a plan they proposed draws no flake; `running_late` honours negation.
- Plans (v0.23.0 T12, spec §9, §13.4): `engine/social/plans.py` replaces the
  appointment half of `engine/social/meets.py`. `social_plan` joins
  `SOCIAL_EFFECT_KINDS` (ops `make`, `pick`, `met`, `lapse`, `cancel`,
  `stood_up`, `late`, `forget`); `events.KINDS` gains `plan_lapse` and
  `plan_flake` and loses `meet_start`; `convo`'s episode `close` calls
  `plans.on_episode_close`; `plans.arrive` is `world._arrive`; `messaging.ask`
  and the `ask` verb take `kind`, `venue` and `when`; `agreement`'s
  `meeting_claimed` is `plan_claimed` (`AgreementView.plans`,
  `PersonSnapshot.plans`); the `plans` payload section (words, never times)
  replaces `calendar`, and `meet_options` lists `venues`, `kinds` and
  `whens`; closed plans are bounded at every save (`plans.forget_closed`,
  plans.yaml `closed_kept`). Removed from `meets.py`: the slots,
  proposing, `meet_start`, the no-show, the morning lapse, the `propose_meet`
  and `meet` phone verbs and skills (`social_propose_meet`, `social_meet`'s
  verb; the `social_meet` effect left with `meets.py` in T13); and from the tests,
  with their replacements in `tests/test_social_plans.py`:
  `test_an_agreed_meet_is_a_calendar_row_and_a_start_event`,
  `test_a_busy_slot_is_countered_with_the_nearest_free_one`,
  `test_a_counter_line_carries_its_slot_and_accepting_it_agrees_the_meet`,
  `test_below_the_meeting_gate_the_answer_is_not_yet`,
  `test_meet_is_legal_only_when_due`, `test_a_late_cancel_costs_more`,
  `test_no_answer_by_the_slots_end_is_a_no_show`,
  `test_a_flake_is_drawn_at_agreement_and_shown_at_the_start` (`test_a_flake_shows_as_their_message`),
  `test_their_ask_meet_is_a_request_the_player_answers`
  (`test_their_ask_is_a_request_the_player_answers`),
  `test_an_unreadable_venue_costs_only_its_words`,
  `test_the_players_ask_to_meet_is_answered_at_their_read`
  (`test_the_ask_is_answered_at_their_read_and_makes_the_plan`), and the rest
  of the slot tests of `tests/test_social_meets.py`.
- The voice's tail, the wait and the save's marks (v0.23.0 T9): the voice's verbatim tail is
  read through the run's archive when a save left state short
  (`voicing._tail_rows`, `snapshot_of`'s `directory`), so a prompt does not
  depend on when the game saved; `wait {until: next}` stops only at a read
  that shows the player a receipt; the save marks a message whose `thread_id`
  it dropped (`"_t": 1`, `engine/social/packing.py`) and loading restores it
  only there; `latency_table` no longer carries the prompt tokens it did not
  use; docs/AUTHORING.md documents `promises.yaml`'s required `closed_kept`
  and a promise made inside its own window.
- The balance harness, v2 (v0.23.0 T9, spec §3.4, §17, §20.2;
  `scripts/simulate_social.py`): a run is SESSIONS (`--sessions`, `Session`),
  each 40 real minutes of the policy's actions priced by `REAL_SECONDS`
  (send 30, read a bubble 3, swipe 4, world 35, moment 40) and the model's
  `--model-seconds` per reply (6, 15 or 30) on a `RealClock` that reads no
  wall clock, then a wind-down ("talk later" where it is still talking, its
  own promises kept) and `wait {until: morning}`. T9's sessions are phone
  only. Ten policies (`devoted`, `bachelor`, `flaky` and `chatty` new); the
  players chat (answer every reply until the person signs off or their own
  patience says "talk later" with a promise) and keep or break their
  promises. `REPORT_ROWS` v2 (the plan's Shared interfaces) and
  `DERIVED_ROWS` (`ratio.*`, never banded); `run(seed, sessions, policy,
  voice, *, model_seconds)`, `report(seeds, sessions, policy, voice, *,
  model_seconds, companion)` (an attentive report runs the flaky player
  beside it for its row), `--no-companion`; `--days` is gone. The stub voice
  proposes a follow-up on one reply in ten and a promise on half the
  sign-offs that offer one, answers `followup_asked` and `opened_up` true,
  and records its prompt's tokens per mode. `Phone.voice` re-runs a pass a
  turnstile deferral stopped and raises if the run's own thread holds the
  turnstile. `write_day_save` plays sessions too. `latency_table`
  estimates each mode's p50, p95 and p95 with the starvation retry.
  `tests/test_simulate_social.py` is rewritten: `BANDS` (the phone rows that
  hold at all three latencies), `DEFERRED_ROWS` (the rest, each its CLAUDE.md
  row), one parametrized test per latency, in-process (about 3 minutes each);
  `DEFERRED_CLOSENESS` and the v0.22.0 tests that read it
  (`test_every_deferred_closeness_cell_is_a_cell`, `test_closeness_takes_its_days`,
  the closeness loop of `test_every_deferred_row_is_recorded_in_claude_md`)
  and `test_dry_texters_never_reach_close` (its `days_to_close` row is gone)
  are removed, as are `tests/test_social_replay.py`'s
  `test_the_away_row_counts_one_advances_events` (its row is gone) and
  `tests/test_social_promises.py`'s T9 pointer.
  `test_a_dead_model_server_progresses_slowly` compares the three voices
  priced alike (`model_seconds` 0: a fallback costs no model time, so at a
  real latency the no-model player out-paces the neutral one, 3.17 numbers a
  run against 2.33 at 15 s); the on-disk test plays 8 sessions and leaves
  the stub's prompt sizes out of its comparison. A reply the engine wrote as
  its fallback (`voiced: "fallback"`) counts as landed for the players and
  the rows.
- The day-180 save is under its budget, losslessly (v0.23.0 T9; 861,222 bytes, 13.9% under the 1 MB budget, from 1,519,674): a phone
  save's slice is packed (`engine/social/packing.py`, from
  `GameState.to_save_dict`, unpacked by `GameState.from_dict`): a message's
  decision keeps only its non-default fields, a message's own `thread_id`
  is left out, and a media row keeps only its non-default fields; save,
  load and save give the same bytes, and the loaded slice is the saved one,
  key order and all. State keeps a thread's conversation going on (its open
  episode), its unread messages, its last turn as far as a reply reads it
  (`archive._last_turn`: their run with the player's message before it, or
  the player's run up to `BURST_READ`, 3) and, for the thread the player has
  open, one screen (`social.state_messages` 8, was 24 for every thread); any
  other thread keeps `social.closed_thread_tail` (0) more
  (`archive.keep_for`); the open thread's screen is filled from the archive
  when state holds less, and the lock screen reads an emptied thread's stamp.
   The harness's player opens a thread
  before it answers in it (as the client does, so what it answers is read);
  a run on disk still measures what one in memory does, and the measured
  rows are unchanged.
- The balance harness's waits and promises (v0.23.0 T9): `wait {until: next}` stops at
  a `read` of a thread whose last word is the player's (`turn._awaited_read`:
  the reply is decided there; before, the wait ran past it). A promise made
  inside its own window resolves to that window's next occurrence
  (`promises.span_for`), which ends the glance-at-lunch loop. Closed promise
  rows are bounded at save compaction (`saves.compact` ->
  `promises.forget_closed`, `social_promise` `op: forget`, `promises.yaml`
  `closed_kept`), tallied on the person (`promises_closed`), keeping every
  row a reader still needs; the harness counts the tallies. The harness reads
  a spilled thread as the engine does (`messaging.last_shown`, the person's
  `last_player_at`), so a run on disk again measures what one in memory does.
  New tests in `tests/test_social_promises.py`. 
- The texter's latency levers (spec §20.2), applied by T9's probe at the
  ASSUMED 20 tokens/s (p95 quick 15.0 s, chatting 28.0 s, deep 38.0 s):
  `conversation.yaml` `modes.chatting_after` 5 (was 3); a new
  `modes.deep_as_chatting` (read by `voicing.mode_caps`, checked by
  `convo.check_data`) puts `deep` on `chatting`'s caps on any binding;
  `social.voice.window_tokens` 6144 (was 8192). New
  `tests/test_texter_latency_probe.py` (`@pytest.mark.live`, skipped unless
  `CLOCKWORK_LIVE_LLM` names the configured provider) measures the
  tokens-per-second figure live.
- The voice, reworked (v0.23.0 T7, spec §4.5, §7.4, §13;
  `engine/social/voicing.py`): `messages` builds the persona and eight
  blocks, stable to volatile (`BLOCK_TITLES`: WHO YOU ARE NOW from
  `growth.who_now`, YOUR STORY TOGETHER, WHAT YOU KNOW ABOUT THEM, STILL
  OPEN, YOU AND THEM, THIS CONVERSATION with the bridge, RIGHT NOW with the
  mode, the end and its reason, a promise, a follow-up and a layer to open
  up about, and FORMAT). `voicing._who` is gone; its helpers are public
  (`labels`, `style_words`, `one_line`). `mode_caps(mode, degraded=)` reads
  `conversation.yaml` `modes.caps`; `reply_schema` takes the bubble count
  and length from the mode and gains `followups` (at most 2, `when` an
  enum the engine resolves) and `promise` (only while winding or signing
  off with no promise made, its window an enum of those that resolve);
  `promise` and `followups` leave the `proposals` enum. `window_for(usable,
  mode)` derives the window per call and degrades below
  `social.voice.window_tokens` (8192; 6144 since T9); `memory.budgeted(parts, window,
  degraded=)` trims older recaps, the story, canon, history, then the
  conversation, never `now`, `who_now`, `open` or `bridge`.
  `production_llm_fn` is a `TexterCall` that passes the mode's
  `max_tokens` through `backend.chat` (`llm.profiles.texter.max_tokens` is
  now 800, a ceiling) and reads the binding's usable context. The commit
  applies a reply's promise, follow-ups (`relationships.apply_followups`,
  its first production caller) and the layer it opened up about
  (`growth`'s `reveal`), each re-checked (`voicer._apply_extras`), and
  closes a follow-up only when the reply raised it (`social_voiced`'s
  `followup_raised`). New agreement checks: `promise_claimed` and
  `commitment_claimed` (a state check), over `relationships.yaml`
  `claims.promise` and `claims.commitment`; `AgreementView` gains
  `willing`, `recorded`, `promises` and `makes_promises`.
  `relationships.followup_due_at` accepts the initiation windows.
  A promise a reply states in its words,
  in any mode, is adopted at commit when its window resolves
  (`relationships.adopt_promise`, `agreement.promise_windows_now`,
  `AgreementView.promise_windows`); `reply_schema` gains `followup_asked`
  and `opened_up` booleans (offered only when a follow-up or a layer is),
  and the commit closes the follow-up or records the reveal on true alone,
  the word match (`voicing.words_carry`, two key words or one of six
  letters) kept for replies no grammar held; `commitment_claimed` reads
  second-person phrases and skips a third-person subject; an arc's reveal
  is told "Tell them now."; the window keeps back `WINDOW_MARGIN` (128).
- Memory is per PERSON (v0.23.0 T6, spec §7.1-§7.3, `engine/social/memory.py`):
  `people[pid]["memory"]` holds `current` (the open conversation, either
  side, from every app, `memory.verbatim` bubbles), `bridge` (the last
  `bridge_bubbles` of the previous one), `episodes` (closed episodes'
  recaps, at most `episodes_kept`, the oldest folded into `story`, at most
  `story_words`), `open` (follow-ups, at most `open_max`, the oldest closed
  first) and v0.22's `canon`, `knows`, `told` and `history`, moved under it
  with their bounds (a v0.22.0 row's top-level copies are read by
  `memory.part` and moved by the first write; since T20 the migration moves them at load).
  `social_memory` gains `op: spoken | recap | fold | open_add | open_close`;
  `op: summary` is gone, and nothing writes a thread's `summary` or
  `summary_through` any more (new threads carry neither). `note_spoken`
  runs from `social_message`'s handler for the player and from
  `social_voiced`'s for the person, so the conversation is the same list
  whatever app it moves to; `voicing.snapshot_of` reads it
  (`PersonSnapshot.memory`; the tail now holds their other apps' lines, the
  summary block their story and recaps). Canon leaving state folds into
  the story, not into thread summaries. `social.memory` is now `{verbatim:
  40, verbatim_min: 16, bridge_bubbles: 6, episodes_kept: 12, story_words:
  300, open_max: 8, history_min: 4, recap_words: 70, dormant_days: 30}`.
- The recap job replaces the thread summary (v0.23.0 T6, spec §7.2):
  `voicer._recap_one` takes one job per pass -- the oldest closed episode in
  any person's `recap_due` (those the pass voiced first), or first, when
  that person's `episodes` are full, the fold of their oldest recap into
  the story -- its view under the tried lock (`memory.job_view`,
  `recap_view`: `current` and the person's threads in state), the archive
  off the lock (`memory.with_archive`, `archive.archived_before`), one
  utility call through `summarize_with` and `prompts/episode_recap.md`
  (`memory.write_recap` / `write_fold`, the deterministic `recap_fallback`
  and `cap_story` on no model), then committed under the lock in the
  person's scoped transaction (`commit_recap` refused as stale when its
  `recap_due` row is gone, `commit_fold` when the story or the oldest
  episode moved). A committed recap consumes its `recap_due` row, which
  now keeps only what a recap reads (`memory.DUE_KEYS`), so the backlog
  that took the day-180 save past its bound since T3 is spent as play
  goes. Spec §17.2's lever is LOSSLESS (T6 review I1): at each save
  (`saves.compact`), a DORMANT person -- no conversation for
  `memory.dormant_days`, none open and none waiting for its recap -- has
  their recaps past three, their story, `current` and `bridge` appended to
  `phone_archive.jsonl` as one `recap` row (a shelf, `s<n>`) and only then
  taken out of state (`memory.compact_dormant`, `op: shelve`; nothing is
  folded or cut). When they talk again the pass's memory job brings the
  shelf back first (`restore_view`, `restore_with_archive` off the lock,
  one `write_restore` call condensing it into the story, `op: restore`),
  and a fold job writes the recap and story it folds to the archive before
  it commits (`job_record`): the archive keeps every word
  (`memory.archived_memory`), and `cap_story` bounds only what the prompt
  gets. State keeps memory rows compact -- an empty part left out
  (`_prune`), a history row without its `day` (`full_history` derives
  it), a message row with its app for its thread, no `from` for the
  person, no `text` kind, times to four places -- and `memory.person`
  returns them whole. `add_recap` clears `current` only up to its row's
  `to_at`; `with_archive` reads an episode's archived messages by its time
  window (`archive.archived_between`); a follow-up with no `due_at` is
  never due.
  `voicer.pending` counts a due recap, and a pass with only a recap due
  runs it without a narration ticket. `memory.recap_prompt()` is a
  warmed cache (`_RECAP_PROMPT_CACHE`, `caches._warm_recap_prompt`, a
  `NULLED_ATTRIBUTES` row). The thread summary's functions are gone
  (`thread_view`, `summarize_thread`, `commit_summary`,
  `fallback_thread_summary`, `summary_messages`, `summary_prompt`,
  `cap_summary`; `voicer._summarise_one`).
- Per-episode caps (v0.23.0 T5, spec §6.4, I9): `social_regard` caps a
  gain per conversation episode (`regard.per_episode_gain`,
  `regard.fallback.per_episode`), counted in `people[pid]["regard_episode"]`
  against `convo.cap_key(state, pid)` -- the open episode's id, else
  `after:<the last closed episode's id>` (the `close` op writes
  `last_episode`), so the between-episodes allowance resets as each one
  closes (pre-flight F36); the day's tally stays for a fight and a
  making-up. The player's asks count per episode
  (`relationships.asks_this_episode`, `count_ask`; `asks_today` is gone,
  `asks.per_episode`, refusal `GIVE_IT_A_WHILE` "Give it a while"); media
  budgets refill and the unasked draw is made as each episode closes
  (`media.after_episode`, `social_media_decision` `op: episode`;
  `budget.*.per_episode`, `unsolicited.per_episode_at_stage`), no longer in
  the morning step. A stage gate refuses `days` and `stage_days` at load
  and accepts `willing: <commitment>`.
- `relationships.ask_decision` reads willingness (v0.23.0 T5): the stage's
  `from`, then its gate (`gate_why`: the `willing:` commitment's why, else
  `not_yet` for a measure), then `needs`, then the draw. `ASK_WHYS` is
  `not_yet`, `stage`, `needs`, `household`, `draw` (v0.22.0's "not yet" is
  still read off an old save's request by the voice and the phone,
  `NOT_YET_WHYS`). `needs_hold_spec` lifts `needs_hold`'s body so a
  `willing:` row can use it. `social_stage` writes `exclusive_since` on
  entering `exclusive`.
- The social slice moves to schema 2 (v0.23.0 T1, `engine/social/kinds.py`):
  `empty_slice` carries `schema: 2`, `promises`, `plans`, `scene`,
  `household`, `phone_up`, `at_work`, `settings.wake_for_messages` (and no
  longer `settings.auto_wait`) and the `episode`, `promise` and `plan`
  counters; `Decision` gains `mode`, `min_bubbles`, `end`, `reason`,
  `promise_id`, `followup_id` and `plan_id` (a `mode` or `end` outside
  `MODES` or `DECISION_ENDS` is a `ValueError`); `STAGES` gains
  `living_together`, `engaged` and `married`, ranked after `exclusive`.
  `CURRENT_SAVE_VERSION` is untouched, so no other story's save moves.
  
- Conversations are episodes, and replies are instant (v0.23.0 T3). The
  reply LATENCY of `engine/social/messaging.py` is removed
  (`schedule_reply`, `_reply_minutes`, `_status_mult`, `_burst_factor`,
  `_interest_factor`, `_stage_factor`, the per-thread `pending_read` mark
  and the read handler's delays); a player's send goes to
  `convo.on_player_send`. `_player_burst`, `_open` and `_answer_ask` are
  public as `player_burst`, `is_open` and `answer_ask` (an ask is answered
  at the read's own minute, shaped by the conversation; `media.answer_request`
  likewise, taking that shape), `_live` and `_initiation_thread` as
  `live_people` and `initiation_thread`, and a burst no longer counts a due
  message not yet voiced as "they wrote". v0.22.0's daily initiations by
  hour are replaced by the conversation's by window. `wait`'s targets are
  `next`, `1h`, `evening` and `morning` (`15m` is refused; `morning` is
  `conversation.yaml` `clock.morning`, 7, not 8) and its label is "Wait";
  a message's cost is `conversation.yaml` `costs:` (`turn.cost_hours`), and
  `apps.COST_VERBS` loses `text`, `photo`, `voice` and `video`.
  `social.away.mode` defaults to `none` (spec §3.6): a resume moves the
  clock by 0; `real` stays an option. `behaviour.Archetype`:
  `ghost_per_exchange` is `ghost_per_episode`, `read_minutes` is gone,
  `promise_prob` and `offer_number_prob` are required, and an initiation
  row is `{id, kind, window, prob: [d0..d4], when?, instruction?}`
  (`at_hours`, `prob_per_day` and a single `prob` are load errors). The
  `pacing:` block and `behaviour.check_pacing` are gone (a `pacing:` block
  is a validation error). The stored-decision rebuilds (`voicer._decision_of`,
  `voicing._decision`, `agreement.decision_of`) share
  `kinds.decision_from_row`, which reads an unknown `mode` or `end` as its
  default with a WARNING instead of raising. `events.cancel` no longer
  clears `pending_read` (the burst rule reads the queue, Plan decision 22).
  The voiced commit (`voicer._apply_reply`) asks `convo.after_commit` inside
  its scoped transaction and sets the pass's `rerun` when it queued the
  next decision; `PersonSnapshot` and `VoicedReply` gain `through_id`.
  `run_mechanics` runs the action inside `convo.marking(session.voicing)`.
  `relationships.settle_left_on_read` costs openness (`growth.loss`) at a
  spell's first charge.

### Fixed

- The Grok image provider names why the CLI produced no image: Grok 1.0.x reports a failed session under `message` (a signed-out CLI read only "no image produced"; `engine/media/providers/grokbuild.py::_explain_failure`, `tests/test_grokbuild_failure_reason.py`).
- `scripts/simulate_social.py`'s `main` restores the caller's `logging.disable` level after its run (as `scripts/simulate.py` does): left disabled, `tests/test_save_id_containment.py`'s two WARNING-log tests failed whenever `tests/test_social_replay.py` ran first in the same process (pinned by `test_a_harness_run_puts_logging_back_as_it_found_it`).

### Removed

- READ RECEIPTS' removal sweep (v0.23.0 T19, spec §3.6, §22): `rng.SOCIAL_MEET` (a venue tie is drawn on
  `SOCIAL_SCENE`); `empty_slice`'s `meets` and `counters.meet`; the payload's `phone.auto_wait` and the client's "Let time pass"; the v0.22 meet-up recap card (`scene.voice_recap` and its helpers,
  the voicer's recap branch and `snap.recap`/`snap.meets`, `Decision.meet_id`, `agreement.meets_of`) with
  `prompts/date_recap.md`. A v0.22.0 save's pending recap card is skipped by the voicing pass, and the
  migration drops it at load (T20). `tests/test_social_removed.py` scans the server, the story and the scripts for the removed names;
  its client half (`CLIENT_GONE`) scans the story's client. The skipped
  `test_morning_scene_after_stay_over` is deleted (T24 moved to v0.24.0).

## [0.22.0] — 2026-10-14

### Added

- The `paths.social` seam (v0.22.0 T1): a story that declares the new
  `paths.social` directory turns the phone and its people on
  (`engine/social/`); any other story pays nothing -- no `engine.social`
  submodule is imported on its turns, its payload carries no `phone` key and
  its saves no `social` key, and its payload is byte-identical to v0.21.1's
  (`tests/test_social_seam.py`, against a recording). With it:
  `GameState.social`, seven `SOCIAL_*` rng streams, the `social_*` effect
  kinds (engine-only), a `social:` block of engine bounds in
  `config/default.yaml`, a skeleton `check_social` and a doctor row.
- `endless: true` in a manifest (AUTHORING §2.6): a story with no ending by
  design, which may not declare `paths.endings` or `paths.epilogues`;
  `tests/test_finales.py` holds every shipped story to the finale list or
  to `endless`.
- READ RECEIPTS, a new story (v0.22.0, `games/read-receipts/`; its own
  CHANGELOG has its content): a dating story played on a phone, an
  `endless` manifest declaring `paths.social`, one location, its four
  prompts and its eight social data files, built across the entries below
  and played through its own `PlayScreen`. Its skeleton (T2) joins the catalogue (`GET /api/games`), the one sanctioned
  change to the local-mode golden (S11, `tests/test_local_mode_golden.py`).
  `engine.games.registry.catalog_key` is the catalogue's sort key, lifted
  out of `catalog` so the sanction sorts as the route does.
- The population (v0.22.0 T3, `engine/social/population.py`, spec §4): a
  person is a pure function of (seed, index) on the `SOCIAL_POPULATION`
  stream -- never stored, no model call -- with sex and name on their own
  keys so `population.yaml`'s `filter.sex` (`opposite`, `same`, `any`) moves
  nothing else. Profiles are cached per process in a bounded LRU under a new
  LEAF lock (`_PROFILES_LOCK`, the first module lock among the leaves --
  Tile Talk's `_WORDS_LOCK` is the second, T22 -- `engine/locks.py`; the order checker now wraps module-level leaves too),
  keyed by the filter mode, and dropped by the cache-reset walk
  (`RELOADERS`). `check_social` gains the population checks (the filter, the
  eleven neighbourhoods and a symmetric 0-4 distance table, the name pools,
  every weight, the bio and prompt templates' names).
- Player creation (v0.22.0 T4, `engine/social/creation.py`, spec §3): a
  story's `creation.yaml` declares its form (`text`, `choice`, `int`,
  `multi`, `sliders` fields, nested mappings, `of_table` naming a
  `population.yaml` table). `POST /api/game/new` takes an optional
  `creation` object in a story declaring `paths.social`, passed through
  `SessionStore.create(..., creation=)` to
  `procgen.new_game_state(..., creation=)`; an unknown key, a value outside
  its choices or range, or a list of the wrong length is refused 400 naming
  the field, every omitted field takes its default (seeded where it must be
  chosen), and the profile is written by the engine-only `social_profile`
  effect. Elsewhere `creation` is refused 400 ("this story has no creation
  form"), never ignored. `GET /api/social/creation` (`engine/social/routes.py`,
  registered only for a story declaring `paths.social`, so no other story's
  app shape moves) serves the form with its tables expanded to `{id, label}`
  rows. `check_social` gains the form's checks: every field's kind, bounds
  (`min <= max`, a multi's `max` within its choices, a text field's `max`
  required) and default (the discovery defaults an ordered range), every
  `of_table` a real table, and each attribute table's drawn ids among its
  field's choices.
- Behaviour and the event queue (v0.22.0 T5, `engine/social/behaviour.py`,
  `engine/social/events.py`, spec §5, §9.1): `clock.advance_time` walks the
  social event queue for a story declaring `paths.social`, after every other
  world pass and before the death check. The queue is
  `state.social["queue"]`, kept in `(at, seq)` order (`at` an absolute
  in-game hour, `seq` a monotonic counter), pushed through the engine-only
  `social_queue` effect and applied one event at a time through
  `social_event` and the handler its module registers (`@events.handles`),
  bounded at `social.max_events_per_advance` with an ERROR. `daily` runs at
  04:00 each in-game day, calls each module's `events.daily_hooks` in order
  and re-queues itself; `social_profile` queues the first. Only the
  `engine.social` package import is guarded in the clock: a declared story
  whose social submodule fails to import logs one ERROR per process
  (`engine.social.import_fault`), never a silent skip. Behaviour builds an
  `Archetype` from `behaviours.yaml` (a `ValueError` naming the file and
  key), derives a person's status (`asleep`, `work`, `free`, `out`) and next
  waking hour from their job shape's week with no draw, and gives each
  person their own draw counter per stream (`person_rng`). `check_social`
  gains the behaviour checks: every archetype whole, every arc's shape,
  every archetype an app weights declared, and every job shape's week well
  formed.
- The phone channel (v0.22.0 T6, spec §7, §16.1): a story declaring
  `paths.social` is played through the `phone_action` socket event and its
  HTTP twin `POST /api/phone/action` (`engine/social/routes.py`, registered
  only for such a story, so no other app shape moves), each a structured
  `{action, target, args, text}` intent (rule 1): the typed words are
  payload, never mechanic. `engine/social/intents.py` is the phone's
  catalogue, rebuilt from the live state and grown by `@phone_verb` rows
  (target membership, enums, ints, lists, text caps -- refused, never cut);
  `tool_dispatcher.execute_phone_intent` returns ONE receipt, a refusal in
  the engine's words for anything illegal, never nothing. Each action runs
  a system-only `social_*` skill (`engine/skills/builtin/social.py`,
  `pack="social"`, `category="PHONE"`, `agents=["system"]`), so the
  storyteller's and the skills server's tool lists do not move. The first
  three: `wait` (`next`, `15m`, `1h`, `morning`, through
  `clock.advance_time`), `edit_profile` and `set_receipts` (the
  engine-only `social_settings` effect). `run_guarded` gains `runner`,
  `admit` and `metric`: a phone action runs `turn.run_mechanics` under the
  turn lock with no admission and no model call, and answers a
  `turn_update` with empty narration, its receipt and the state, whose
  `phone` block (`engine/social/payload.py`, sections registered per
  module) carries the clock, the apps, the player's profile and the last
  refusal. `player_choice` and `POST /api/game/choice` in such a story
  answer "<title> is played on the phone." Hosted: a phone bucket of its
  own (`hosting.rate_limits.phone_actions_per_minute`, 90; the actions
  bucket is never spent), the text cap on every phone text field
  (`limits.phone_over_cap`), and a seventh metric kind, `phone`
  (`default_scene.phone_metric`, `metrics_emit.hook_phone`): a phone action
  refused -- by its cap, the phone bucket or the engine -- is a `phone`
  `refused`, never a `turn`, and the store counts it per minute. A phone
  skill that faults is still a refusal the player sees (hosted: a generic
  line, the exception logged). A declared
  story's phone block that fails to build now logs an ERROR (the T1-T5
  quiet `ImportError` branch is gone).
- Apps and matching (v0.22.0 T7, `engine/social/apps.py`,
  `engine/social/matching.py`, spec §6, §8): the dating apps' decks -- a
  day's order is the app's pool and overlap band shuffled on a stable
  `SOCIAL_MATCH` key, filtered lazily as cards are shown by the player's
  discovery settings (the filter's sex, the age range and, from the
  player's new `neighbourhood` creation field, the distance) -- and their
  daily likes and super likes, refilled at the 04:00 `daily`. Six new phone
  actions, each a system-only skill: `swipe` (`like`, `pass`, `super`),
  `like` (a browse card, on a photo or a prompt, a comment up to 140
  characters), `like_back`, `pass`, `unmatch` and `block`; each spends its
  app's `cost_minutes` through `clock.advance_time`. A verb row may name its
  own refusal (`phone_verb(..., why_not=)`), so a spent day reads "No likes
  left today." Compatibility is deterministic (looking-for, hobby tags,
  personality, preferences and dealbreakers, distance, plus the person's
  chemistry); the like-back is drawn once per pair, and a mutual like
  becomes a match only at its `see_like` event, hours later. Front Porch's
  "Likes you" arrive through each day, about `likes_you_per_day` x the
  profile's completeness, each with a comment from the liker's texting
  style; liking one back is a match at once. A match nobody writes in
  expires with an engine line; an unmatch or a block closes the thread,
  leaves a line on the person's card and takes the person off every app
  (no deck, no "Likes you", no match again). New engine-only effects
  `social_person`, `social_app`, `social_match` and `social_unmatch`; queued
  kinds `see_like`, `likes_you` and `expire`; the phone block gains `deck`
  and `likes_you`. `check_social` gains the apps checks: every app's kind,
  capabilities (`text`, `photo`, `voice`, `video`) and `cost_minutes` verbs,
  the dating apps' decks, limits and culture weights (each id known, each
  weight above 0), and the `matching:` block (its weights summing to 1.0).
  `edit_profile` now spends Settings' 2 minutes.
- Messaging and pacing (v0.22.0 T8, `engine/social/messaging.py`, spec §9):
  threads across the apps, with three new phone actions, each a system-only
  skill: `send` (a text; the app's capabilities checked, a closed thread
  refused with its reason, its `cost_minutes` spent), `open_thread` (the
  player's read marks and the thread's focus) and `ask {what: number}`.
  The ENGINE decides when people answer (rule 1): a send schedules the
  person's `read` (`read_minutes`, or their waking time), one per burst; at
  the read, a ghost draw (`ghost_per_exchange` x (1 - interest/100) x the
  stage's factor; hidden, and it cancels their queue), then a pending number
  ask, else a reply (`reply_prob` x interest and burst factors) or left on
  read. Replies, openers (queued at every match, `opener_prob` drawn when
  due, cancelled if the player writes first), the day's initiations
  (behaviours.yaml `initiations`, at their free hours, while their `when`
  holds) and double texts (after `after_hours` of the player's silence,
  capped at `max_in_row`) land as DUE messages: `voiced: false`, no words,
  carrying the engine's `Decision` (`engine/social/kinds.py`, which the
  voicing pass reads). Read receipts on a `receipts: true` app, both ways,
  hidden both ways when the player turns theirs off; `left_on_read_since`
  is recorded for the interest cost (T9). A number accepted (a draw on
  trust x the archetype's `accept_mult`) moves the stage to `numbers` and
  opens the Texts and Natter threads. New engine-only effects
  `social_message` and `social_read`; queued kinds `read`, `reply`,
  `initiate` and `double_text`; the phone block gains `threads` (closed
  ones hidden), `notifications` (bounded at `social.notifications_max`) and
  `open_thread`, and the apps' badges count unread messages. The streams
  `SOCIAL_PACE` and `SOCIAL_BEHAVIOUR` are read from here.
  `check_social` gains behaviours.yaml's `pacing:` block, every
  initiation's `when` condition, and the apps' `first_message` and `unlock`.
- Relationships (v0.22.0 T9, `engine/social/relationships.py`, spec §10):
  the engine keeps each person's warmth, trust, interest, mood,
  familiarity (exchanges, days in touch), stage and history, and the model
  can later only propose. `social_regard` clamps a proposed move per reply
  and per in-game day (losses uncapped), multiplies a gain by the
  archetype and stops it at the archetype's closeness band; `social_stage`
  is the ONE writer of a stage (an AST scan pins it, tuple targets
  included; `social_person` refuses a `stage`, and T7's and T8's stage
  writes moved to it); `social_history` keeps the card's engine lines,
  bounded at `social.history_max` with the oldest folded into one
  "earlier" row; `social_request` holds asks both ways. Stages move by
  their gates (`relationships.yaml`): talking automatically, numbers and
  exclusive by an ask accepted (the player's, decided at the person's next
  read by the gate and a draw; or the person's proposal, answered by the
  player), winding down after five cold days or a turn (a cold spell's
  recovers to the stage it left after `cold.recover_days` mornings at
  `cold.recover_above`; a turn's only by a reconnect), faded after 21
  silent days, re-opened when the person writes again; no stage ends the
  story. `relationships.mood_now` reads a mood against the clock (the
  morning step also clears it); an engine move (`exact`) never counts
  toward a fight. The `arc_beat` event fires a turner's turn at its drawn exchange
  count (canon, history, its `then`, a due message carrying the reveal);
  a drifter's arc drains interest each morning past its point. Ask pacing:
  a second ask of a kind the same day lowers its odds and costs warmth, a
  third is refused by the catalogue ("Give it a day", through a new
  per-intent `refuse` hook on a phone verb). New phone actions `answer`
  and `end`, and `ask {what: exclusive}`; the phone block gains `requests`,
  and each thread row its `stage_words` and `band`. Every write to a person
  bumps their `rev`. `check_social` gains relationships.yaml whole and what
  behaviours.yaml names in it (stages, bands, arc measures); the cap bands
  are also checked when the data loads (`relationships.check_cap_bands`).
  `regard.fallback` is validated for T13's fallback replies.
- The phone's saves and payload (v0.22.0 T10, `engine/social/saves.py`,
  `engine/social/archive.py`, spec §16.5, §17.2-17.3). Every phone save goes
  through one path, `saves.save_now`, made holding the run's turn lock and
  refused, writing nothing, for a session an admin is ending (checked
  first) or, hosted, a closed account -- the two checks a turn's save makes.
  A match, a stage change or an ending saves inside the action (a
  transcript line naming the phone action); any other action marks the run
  dirty, and a dirty-save timer (`DirtySaver`, one thread per process, a
  new leaf lock and an ordered getter lock in `engine/locks.py`) saves it
  within `social.autosave_seconds`, writing no transcript line. A run taken
  for good (the idle sweep, hosted one-run-per-account) is flushed first;
  local shutdown and a hosted drain flush every free dirty run. A thread
  keeps `social.state_messages` messages in state; older ones move to the
  save directory's append-only `phone_archive.jsonl` at each phone save
  (never a message still waiting for its words), deduplicated by id on read,
  and `GET /api/phone/thread/<thread_id>` pages back through state then the
  archive, owner-checked; `open_thread`'s `more` counts the archive. Each
  phone skill's result lists the social effects it applied (its events'
  included), read for the save triggers and taken off the receipt before
  the client sees it. `GameSession` gains `epoch` (new per build), `dirty`
  and `store`; `engine.session.store.release_turn` is now the one way a turn
  lock is let go (`run_guarded` and `owner_write` call it, unchanged in
  behaviour); `SessionStore` gains `is_live` and `live_sessions`;
  `SaveStore.path_for` is `_dir`'s public twin; `default_state._autosave`
  takes `record` and `entry` (a turn's call is unchanged).
  `payload.thread_row` builds one thread row (the `phone_message` push's, T14).
  `_autosave` answers whether it wrote (a failed phone save stays dirty and
  is retried); the timer keeps one entry per run; a resume of a save first
  flushes the live run it came from (when its lock is free), so the resumed
  run loads its phone; a torn last archive line is closed before the next
  append. The module-state scan now counts a module-level `itertools.count`.
- The agreement checks (v0.22.0 T11, `engine/social/agreement.py`, spec
  §11.5): `agreement.check(reply, decision, view)` judges a voiced reply
  against what the engine holds, PURE over an `AgreementView` (Plan decision
  24; `view_from_state(state, pid)` builds one, `view_of` and `decision_of`
  build one from a fixture). Seven checks, each a `@check_fn`: media
  claimed (no media attached), media denied (media attached), stage claimed
  (a stage neither reached nor passed through), profile contradicted (their
  age, job or neighbourhood, or a learned fact about the player's), another
  person (a contact's name as a whole word of two letters or more, never a
  title, an ordinary word the story lists, the person's or the player's own
  name, or a name the player told them, `AgreementView.told`), number
  (bubbles over the decision's) and decline wording. Off a live stage,
  stage claimed reads the stage they left (`AgreementView.stage_before`); a
  learned fact is read as the player's only when its subject is the player. Facts only, never tone (rule
  12): every phrase is the story's, matched whole, case-folded, in a
  statement, a negated claim skipped. Measured both ways by
  `tests/fixtures/social_agreement/`. `engine/agents/cast.py`'s
  `_surface_forms` is public as `surface_forms` (the old name kept), and its
  `_COMMON_WORDS` as `COMMON_WORDS`. The
  validator checks `relationships.yaml`'s phrase lists. The voicing pass
  runs them on every reply, and `STATE_CHECKS` once more at its commit (T14).
- Memory (v0.22.0 T12, `engine/social/memory.py`, spec §12): one memory per
  relationship, written only through the new `social_memory` effect (`op:
  canon | knows | told | summary`). Canon (what they shared, bounded at
  `social.canon_max`, the oldest folded into the summary of each of their
  threads), knows (what they learned about the player, bounded at
  `social.knows_max`, the oldest dropped; no fact crosses threads), told
  (the contacts the player named to them, recorded as the messages leave
  state for the archive, so `agreement.view_from_state` still counts a name
  the archive holds), and each thread's running summary (at most
  `social.memory.summary_words`, 180) over the conversation older than the
  voice's verbatim window. `engine/memory/summarizer.py` gains
  `summarize_with(existing, items, *, renderer, fallback, system,
  new_label, llm_fn, max_words) -> (text, model_wrote_it)`, the one
  summarizing call; `summarize` now runs on it with its own renderer,
  fallback, prompt and "NEW EVENTS", its request bytes unchanged (pinned by
  a literal and by the LM Studio golden). A thread summary sends
  `prompts/thread_summary.md` verbatim and "NEW MESSAGES" in the thread's
  own form ("Tue 21:14 you: ..."), falls back to a deterministic
  compression that keeps folded canon ahead of the conversation, and reads
  `phone_archive.jsonl` when the archive holds a message newer than the
  summary: `thread_view` copies state under the turn lock, and
  `with_archive` reads the file off it, from its end
  (`archive.archived_after`, as far back as the summary reaches; a thread's
  `archived_through` names the newest archived message). A spill never
  takes a message past the summary unread, and an archive that should hold
  such messages and does not leaves the summary where it is. A memory write
  for a person with no row is refused; a story with no
  `thread_summary.md` is warned of once. A summary written from a
  snapshot is committed with the summary it was written over and refused
  as stale if that moved. `memory.production_summary_fn()` is the
  production binding: one argument, the `small` profile (the utility lane),
  reasoning off, a starved reply read as "" (pre-flight F10); a busy
  utility lane in hosted mode is the deterministic fallback.
  `memory.budgeted(blocks, window)` trims the voice prompt (§12.4: the
  verbatim tail to `memory.verbatim_min`, history to `memory.history_min`,
  canon, then the summary). New `social.memory` bounds: `verbatim_min`
  (12), `history_min` (4), `summary_words` (180), `summary_batch` (40). An
  arc's `reveal` now writes its canon row's PROSE (`behaviours.yaml`'s new
  `canon:` table, checked at load and by the validator) instead of the row
  id. The voicing pass (T14) folds the summary and stores a reply's facts.
- The voicing call (v0.22.0 T13, `engine/social/voicing.py`, spec
  §11.1-11.4): `voice(snapshot, llm_fn)` words one person's due burst in
  one thread and writes no state (rule 1; the commit is T14's).
  `snapshot_of(state, thread_id)` copies what it reads under the turn lock
  into a `PersonSnapshot` (the person's profile and slice, the thread's
  tail, summary and due messages, the legal proposals, the player, the
  time, the contacts, their meets, every word the player wrote them, and
  `seed`). `reply_schema(decision, proposals, moods)` is built per call: 1
  to the decision's `max_bubbles` bubbles, a `media` caption only when media
  is attached, regard inside -4..4 / -2..2 narrowed by `relationships.yaml`
  `regard.per_reply` (`regard_bounds`) and the story's moods, learned
  and shared facts, and `proposals` only when one is legal (an empty enum is
  left out rather than sent). `messages(snapshot)` is exactly seven blocks:
  the system message is `texter.md`'s persona section verbatim (Plan
  decision 22), the user message WHO YOU ARE, WHERE YOU ARE WITH THEM (mood
  read through `relationships.mood_now`), WHAT YOU KNOW ABOUT THEM, THE
  CONVERSATION, RIGHT NOW (ending with the situation's own line from
  `texter.md`'s instruction table) and FORMAT, trimmed by `memory.budgeted`
  to `social.voice.window_tokens` (4096, new) less the texter's reply cap.
  The reply is conformed and held to its bounds, checked by
  `agreement.check`, retried once with a one-line correction naming only
  the fact it got wrong (after a reply that did not parse, "Reply with the
  JSON object only."), then trimmed of what disagreed, else the fallback; a
  content fault (an unknown situation, a broken `texter.md`) falls back with
  an ERROR, with or without a model, and never raises.
  `fallback_reply(snapshot, why, *, failures=())` picks the archetype's line
  for the situation from `texter.md`'s fallbacks by `stable_rng(seed, ...)`
  keyed by the first due message, and proposes `relationships.yaml`
  `regard.fallback` (the §10.2 ruling, never zero), keeping the agreement
  failures that led to it (pre-flight F9). `production_llm_fn()` calls the
  new `llm.profiles.texter` (narration lane, no tools, 4096 context, 360
  tokens, reasoning off with no budget, temperature 0.9) through the
  backend's structured-output ladder; a reply starved with no content falls
  back. `agreement.view_from_snapshot(snapshot)` mirrors `view_from_state`
  (`told` from their memory and the words still in state, `stage_before`),
  both now built by one shared function. `texter.md` is parsed once
  (`texter_prompt`, a NULLED_ATTRIBUTES cache warmed for a story declaring
  `paths.social`), and every situation the engine (`voicing.SITUATIONS`) or
  `behaviours.yaml` emits must have a row: a load-time ValueError, and a
  validator error naming the row. `tests/social_stub.py::StubVoice` is the
  suite's scripted voice. `memory.stamp`, `memory.message_words`,
  `population.in_sentence` and `population.template_words` are public (the
  voice prompt reads them), as are `agreement.player_said`, `said_to` and
  `meets_of`, which the snapshot and `view_from_state` share. The voicing
  pass (T14) calls it; `voicing.fallback_reply_for(state, pid, thread_id,
  wanted, why)` builds the same fallback from the live state, for the
  commit.

- The voicing pass (v0.22.0 T14, `engine/social/voicer.py`,
  `engine/social/inbox.py`, spec §16.2-16.5, §17.1's pushes): after a
  phone action has released its lock, the due messages are voiced by a
  background pass the player never waits for. A pass is bound to the
  session OBJECT and its `epoch`: before admission, its snapshot and every
  commit it checks the object is still its store's live run of that build,
  and ends -- committing and saving nothing -- when it is not. Hosted, it is
  admitted BEFORE it marks anything (`admit_turn(label="voice",
  account=<owner>)`, `social.voice.admit_wait_seconds`, the turn deadline,
  its cancel), re-queued with backoff (2-32 s) when busy and dropped after
  `social.voice.max_attempts`; the voice call then runs inside that ticket.
  Under the turn lock (tried, never waited for) it drains the run's inbox,
  takes at most `social.voice.max_per_pass` people by thread focus, warmth
  and age, and marks their messages in `GameSession.voicing` (never in
  state or a save); it calls the model holding no lock
  (`GameSession.typing` drives the thread row's `typing`), and commits each
  reply under the lock re-validated against the live state -- still wanted,
  proposals legal now, `agreement.STATE_CHECKS` re-run, a failing bubble or
  fact dropped, none left the fallback -- as one transaction of effects:
  the new `social_voiced`, the regard (a fallback's too), the facts, each
  proposal. The pass's last commit saves under its lock; a commit that
  cannot get the lock parks the reply in the run's `SessionInbox`, drained
  by the next action (`run_mechanics` step 1) or pass. At most one thread
  summary follows, off the lock. Each commit pushes `phone_message`
  (`message`, `messages`, `thread`, `badges`, `notification`) through the
  new `FlaskScene.emit_to_session`, which runs the hosted room check first;
  a "New message" notification takes the reply's words. The scheduler is a
  process singleton (`get_scheduler`): a bounded queue
  (`social.voice.queue_max`, one entry per session object), lazy worker
  threads, a new leaf lock and an ordered getter lock in `engine/locks.py`
  (and `SessionInbox._lock`, a leaf). `SessionStore`'s release cancels a
  gone run's passes (`voicer.forget`); a hosted drain cancels every pass and
  waits for `voicer.in_flight() == 0` too; hosted, a run's room emptying
  cancels its passes; `saves.flush_all` cancels them first. A `voice_pass`
  phone metric reports `ok`, `fallback`, `discarded`, `busy` and `dropped`.
  `voicer.run_until_quiet(session, llm_fn)` runs the same pass on the
  caller's thread for harnesses. `tests/social_fixtures.py` keeps every
  social test's voicer stubbed and its scheduler paused (pre-flight F2).
  The texter's live latency is not measured (docs/MODEL_SERVERS.md).
  Review fix round 1: a request that lands while the run's pass is
  cancelled but still in its call queues a fresh pass when that one ends
  (it was absorbed); the due messages of a person who left (unmatched,
  blocked, ended) are withdrawn (`voiced: "withdrawn"`, through
  `social_voiced` `op: withdraw`), never voiced and out of the payload,
  the thread pages and the unread count; a burst answered with fewer
  bubbles withdraws the rest rather than voicing them wordless; a hosted
  pass with nothing due takes no ticket; one inbox item's fault costs that
  item only; a socket closing cancels only the passes of its own rooms;
  `voice_pass` is one metric row per pass run; a commit asks liveness again
  just before its save. Fix round 2: a withdrawn message is never pushed,
  a withdrawal is pushed at once (the thread row, no message), withdrawn
  messages count as never sent (double-text cap, opener, burst, "written
  in"), and a cancel that lands just after a request has set `rerun` still
  queues a fresh pass.
- `scripts/simulate_social.py` (v0.22.0 T15, spec §20): READ RECEIPTS'
  balance harness. Every action goes through `engine.social.turn.run_mechanics`
  and is voiced by `voicer.run_until_quiet` on the caller's thread, in a
  `SessionStore` whose save store keeps nothing (`keeps_nothing`, Plan
  decision 28): no save, no thread, no model. Its `REPORT_ROWS` are the plan's.
  The same seeds give the same report; seed ranges run side by side fold into
  one (`--raw`, `--fold`). Since T26 it measures every §20 row: the meet-up
  rows (every policy that asks also asks to meet and goes to each meet-up
  that comes due), photos, voice notes and videos per relationship-week, the
  turners (`--days` 75 or more), the 72-hour away's events, the due messages
  it leaves and the meet-ups it misses; `neutral_model` (a working model's
  pleasant, unremarkable replies, +1/+1) is the default voice; `--disk DIR`
  plays on a real save store, spilling every thread into its archive after
  each action as play does (a test holds the measurements equal on disk and
  off); and `write_day_save` writes the save spec §17.2's size bound pins
  (`tests/test_social_save_size.py`). `tests/test_simulate_social.py`
  (`slow`) pins every row's band on ten seeds, but the rows deferred by
  data (`DEFERRED_ROWS`, each with its CLAUDE.md row). `tests/test_social_replay.py` covers spec §19.1's replay,
  the voice-independence of the mechanics, and one person's draws unchanged
  by another person's history.
- Away and resume (v0.22.0 T16, spec §15, `engine/social/away.py`): in a
  story declaring `paths.social`, `SessionStore.resume` runs one away
  advance after `_build`, under the run's turn lock (`away.apply_on_resume`):
  the real seconds since `state.social["last_active_wall"]` times
  `social.away.rate`, capped at `social.away.max_hours`, as ONE
  `clock.advance_time` (fractional hours kept), recorded in the transcript
  as `{kind: away, hours, real_seconds}`, re-stamped and saved at once
  (`saves.save_now`), released through `release_turn`. A second resume
  adds only the time between; a wall clock that went backwards adds
  nothing; `social.away.mode: none` advances nothing. `social_settings`
  gains `away_since` (the in-game hour the absence began; the next
  mechanics action clears it). `default_state.resume_opening`'s phone
  branch is the lock screen (`away.resume_frame`: no narration, no choices,
  `lock_screen` = `away.lock_screen(state, away_since)`, its `lines`, `text`
  and the notifications after it). `default_scene`'s `resume` and
  `join_session` handlers request a voicing pass. A phone story's new run
  is born at `creation.yaml`'s `start_hour` (`creation.start_hours`, given to
  `GameState` by `procgen.new_game_state`, checked by the validator); every
  other story keeps 08:00. `scripts/simulate_social.py` gains `Phone.away`
  (the harness's own wall clock, never the real one), one 72-hour away in
  the replay script, and the `events_per_72h_away_day60` row (runs of 60
  days or more; no longer `NOT_BUILT`). `tests/test_social_away.py` holds
  spec §2.3's survival test: 72 hours away change only the payload's
  `TIME_VARYING_SECTIONS`, with no death and no refusal, and no phone module
  or prompt names hunger, hp or stamina. Review fix round 1: `SessionStore.create` stamps a phone run's
  `last_active_wall` before its first save, so a run left with no action
  counts its first absence; a failed save keeps its transcript line
  (`GameSession.pending_entry`) for the retry; a skipped advance is logged at
  WARNING; a failing pass request never blocks the resume's or join's answer.
- The ComfyUI client and workflows (v0.22.0 T17, spec §13.4,
  `engine/media/comfy/`): `ComfyClient` speaks to one ComfyUI server, local
  or hosted -- `system_stats`, `upload_image`, `submit`, `history`, `wait`
  (polls `/history` every `comfyui.poll_seconds`, and past
  `comfyui.job_timeout_seconds` posts `/interrupt` and raises), `outputs`
  (the declared node's `images`, `gifs`, `videos` and `audio`), `fetch`
  (streamed, refused past `comfyui.max_bytes`) and `interrupt` -- every call
  bounded by `comfyui.timeout_seconds` and every failure a `ComfyError` by
  kind (`http`, `node_errors`, `execution`, `timeout`, `auth`, `oversized`,
  `unreachable`; `bad_type` and `cancelled` are the job worker's), never a
  raw `httpx` exception. A key (`comfyui.api_key`, from the gitignored
  `comfyui_api_key.txt` or `CLOCKWORK_COMFYUI_API_KEY`) is sent in
  `comfyui.auth_header`, `Bearer <key>` under `Authorization`.
  `workflows.load_workflow` reads `comfyui.workflows.<name>`: an API-format
  template exported from ComfyUI unmodified and its bindings (value ->
  `[node, input]`); a binding naming a missing node or input refuses to load
  (`BindingError`, naming the key), and `bind` fills a deep copy. The
  shipped `photo` and `portrait` workflows bind `config/comfyui/photo_sdxl.json`,
  which reproduces v0.21.1's in-code graph node for node (held equal by
  test against a verbatim recording, `tests/fixtures/comfy_reference.py`).
  The art provider (`engine/media/providers/comfy.py`) is rebuilt on both:
  its graph is the bound `photo` template (`ComfyProvider.graph_for`;
  `build_workflow` is gone) and it reads only the output node's files, still
  switched by `comfyui.enabled`. The phone's media have their own switch,
  `phone_media.provider` (`procedural`, the default and off, `stub` or
  `comfyui`; with `phone_media.portraits` and `phone_media.daily_job_cap`),
  read by `phone_media_provider()`, which never reads `comfyui.enabled`
  (pinned by a source scan); an unknown value is off, warned once per
  value. Every reply but `/view` is streamed and refused past
  `comfyui.max_json_bytes` (`oversized`), and a prompt id is quoted into its
  path. A sandboxed child of the test suite resolves no `comfyui.api_key`
  but its sandbox layer's own (`engine/config.py::_force_sandbox`), as for
  `llm.api_key`. Not verified against a live ComfyUI.
- The phone's media jobs and their storage (v0.22.0 T18, spec §13.2,
  §13.4, §13.5; `engine/media/comfy/jobs.py`, `storage.py`):
  `MediaJobWorker`, one background thread per process
  (`get_media_worker`), runs a queued `JobSpec` off every turn lock --
  build and bind the workflow, upload a reference image when the workflow
  binds `reference_image`, submit (`client_id` = the media id, so a
  resubmission after a restart is the same request), poll, collect, fetch,
  type by magic bytes, store -- and hands a `JobResult` (`ready` or
  `failed`, never a raise) to its `on_done`. An execution error is
  resubmitted up to `comfyui.retries` times. Ordered by priority (thread
  media, the player's own photos, portraits), then round-robin by account,
  then age; `phone_media.daily_job_cap` per account per real day, past which
  `submit` answers False (the procedural tile), logged once per account per
  day; a job already queued or running under the same owner, save and id is
  not queued twice. `stop()` abandons a job sleeping between polls at once
  (logged, never handed on). A video's poster is stored beside its clip
  (which file is T20's `output.poster_node`, below). Files land at
  `media/phone/<owner or local>/<save_id>/<mid>-<digest>.<ext>` (T19: the digest is the request's) through the new
  `engine/persistence/atomic.py::write_bytes_atomic`; every name is checked
  as a save id, so nothing traverses. Deleting a save removes its phone
  media (`SaveStore.owner`, set by `save_store_for`), and purging an account
  removes the account's; `scripts/users.py adopt` moves a run's media with
  it, first, and back if the run's move fails (a clash in the account's
  media refuses the adoption). Every id is
  checked at `submit` (a bad one is refused), every file name before its
  write, and a job writes only while its save's folder still exists, so a
  delete or purge mid-job leaves nothing behind. `scripts/comfy_stub.py` serves a scripted stub
  ComfyUI on loopback (`--exit-with-parent`) and `tests/comfy_stub.py`'s
  `StubComfy` the same table in process; a sandboxed child of the suite
  keeps the sandbox layer's `comfyui.base_url` only on a loopback stub port
  the test registered (`tests/conftest.py::sandbox_comfy_stub`,
  `CLOCKWORK_TEST_COMFY_STUB_PORT`), and its key stays cleared. New locks:
  `jobs._worker_lock` (ordered after the speech worker's) and the leaf
  `MediaJobWorker._lock`. A job already queued or running that a resumed
  run resubmits is handed to the newer run (its session id and build, T19).
- Phone media (v0.22.0 T19, spec §13.1-13.4, §16.1 step 3;
  `engine/social/media.py`): photos, voice notes and videos are special
  events the ENGINE decides (rule 1) from a story's `media.yaml` -- a
  per-person budget per kind (refilled each morning to a cap, opened at a
  stage), the app (a thread carries only its app's capabilities), and a draw
  on `SOCIAL_MEDIA` at accept odds from trust, warmth, the archetype's
  `accept_mult` and the mood's multiplier (held inside relationships.yaml
  `mood.media_mult`). The player's `ask {what: photo|voice|video}` is
  answered at the person's next read: accept (the medium is due, its
  caption the model's), decline, or "later" (kept or broken the next
  morning); a third ask of a kind in a day is "Give it a day". A voiced
  reply's `offer_photo|voice|video` proposal (relationships.yaml) is legal
  only with budget, the stage and a capable thread, and draws at
  `unsolicited.offered_mult`; on success a new due message carrying the
  medium lands at once. Each morning a person may send one unasked. Subjects
  gate on fixed `flags`, never canon. A media row (`state.social.media`,
  through the new `social_media` and `social_media_decision` effects) rides
  on its message; `run_mechanics` step 3 (`media.submit_due`, also run after
  a voiced commit) submits the rows whose caption is committed and the
  portraits due by `phone_media.portraits` (`on_match`: the matched,
  `on_view`: also each deck's shown card, `off`), one past the day's cap a
  procedural tile at once; with `phone_media.provider: procedural` (the
  default) nothing is submitted and every row is the procedural tile. The
  image prompt (`media.photo_request`) is the person's appearance, the
  subject's scene, the caption (cut to 200 characters), the time of day and
  status, and the story's `style`: no negative prompt, nothing filtered
  (rule 12). Seeds are `_mix` of the run's seed (`face` per person for
  portraits). A finished job is handed back (`media.hand_off`, the worker's
  `on_done`): the run found by id, its liveness, owner and build checked,
  its turn lock tried -- applied through `social_media` and pushed as
  `media_ready` (`{message_id, mid, url, poster_url, kind, thread}`), or
  parked in the run's inbox for the next action (`voicer.drain_inbox`'s
  `media` branch, the account re-checked). A resume resubmits the run's
  unfinished jobs with their stored request (`SessionStore.resume`); a
  hosted drain stops the media worker; each hand-off is a `phone` metric
  `media_job` (`ok|failed|fallback|dropped`). The player sends photos (a
  camera-roll photo, `photo_id`, or a `player_subjects` row) and videos
  (`subject`) with an optional caption (`send`, refused until now). A
  message's view carries `media` (`kind`, `sending|ready|fallback`, the URLs,
  the caption), and thread rows and deck cards an `avatar_url` (the ready
  portrait's). `GET /api/phone/media/<save_id>/<name>` serves a run's files,
  the owner taken from the login, never the URL. `validate_content.py`
  checks `media.yaml` whole (every `requires_flag` a population flag, every
  `when` a status). docs/MEDIA_SERVERS.md is new. Not verified against a live
  ComfyUI.
- Video messages (v0.22.0 T20, spec §13.8): `comfyui.workflows.video` is
  declared, on the new `config/comfyui/video_wan.json` -- Wan 2.1
  text-to-video (1.3B) on ComfyUI's native nodes, saved by `SaveWEBM`, 49
  frames at 16 fps (about 3 s) at 480x832, binding `positive`, `seed`,
  `width`, `height`, `frames` and `filename_prefix`, its negative encode
  empty and bound to nothing (rule 12). A person's video (the `video`
  budget, `ask {what: video}`, `offer_video`) and the player's own (`send
  {kind: video, subject}`) are now jobs like photos: the clip typed by its
  magic bytes, its poster the clip's first frame (`ImageFromBatch` and a
  `SaveImage` node named by the new optional `output.poster_node`, read by
  `workflows.load_workflow`; the row's `poster_url`), else the procedural
  tile; with `phone_media.provider: procedural` a video is the poster tile
  and its caption. `MediaJobWorker._store_poster` picks its file before
  fetching -- never the clip itself, only a file named as an image -- so
  native `SaveWEBM`, which lists its clip under `images`, is downloaded
  once. `media.photo_request` carries only the sampler keys the workflow
  binds (a video's request, and so its digest, no longer holds the SDXL
  keys; a photo's is unchanged). `scripts/comfy_stub.py` gains a
  `native_video` script (the native nodes' history shape). The template is
  unverified until run against a live ComfyUI (docs/MEDIA_SERVERS.md; a
  docs/GOVERNANCE.md row).
- Voice notes (v0.22.0 T21, spec §13.6-13.7): `tts.voices` in
  `config/default.yaml` (`{id, sex}`: `neutral_male`, `neutral_female`,
  `warm_female`, `old_male`) is the Settings panel's voice list (read from
  it, no longer a literal) and each READ RECEIPTS person's `voice_id`, one of
  their sex, drawn last on its own `SOCIAL_POPULATION` key so no earlier
  field moved (`tests/fixtures/social_people_v022_t21.json`). A person's
  voice note is a row of kind `voice` whose transcript (the model's
  `media.caption`, checked as a reply's bubbles are,
  `voicing.transcript_failures`; the prompt names it a transcript) is cut by
  whole words to `media.yaml` `voice.max_seconds` at 150 words a minute and
  to `tts.max_chars`
  (`media.voice_transcript`, `voice_note_seconds`). With `tts.enabled` (off
  by default) it is spoken in their voice on the `SpeechWorker` (a request
  with `on_done` and a deadline, `tts.job_timeout_seconds`, spoken uncached
  by the new `TTSClient.speak`), the WAV checked (magic bytes, `tts.max_bytes`,
  length) and stored as `<mid>-<digest>.wav` with the save's media, handed
  back through `media.hand_off`. Each new note is one of the account's
  `phone_media.daily_job_cap` jobs, counted with its images and videos
  (`MediaJobWorker.charge`), and a resume's resubmission of a note still
  queued is retargeted to the newer run, never queued twice
  (`SpeechWorker.submit(key=)`). Otherwise, or on any failure, the
  transcript tile (`media.voice_fallback`: `fallback`, `seconds`, the
  transcript). The player sends `send {kind: voice, audio_transcript}` on an
  app that carries voice: a message of kind `voice` with the transcript, no
  audio kept. `tests/tts_stub.py::StubTTS` is an in-process TTS server for
  the suite. Not verified against a live Voxtral server
  (docs/MEDIA_SERVERS.md).
- Tile Talk (v0.22.0 T22, spec §21.1): `engine/social/games/` -- the games
  registry (`GAMES`), the `social_game` effect (`op: start | move |
  abandon`), the `game_move` event, the catalogue rows `game_invite` (a pid
  the Games app's `unlock` stage has reached, none running, none asked; the
  game starts at once, the player first) and `game_move` (`move: play |
  pass | swap`, `tiles: [{x, y, letter, blank?}]`, `letters` to swap; legal
  on the player's turn, else "It's not your turn"), the skills
  `social_game_invite` and `social_game_move`, and the payload's `games`
  section (`time_varying`): the board, the premiums, the player's OWN rack,
  the bag's count, the scores and the moves, never the other rack or the bag
  (`tests/test_ui_contract.py` scans for `bag` and `racks`).
  `engine/social/games/wordgame.py` is the judge of every move, the
  player's and the person's (rule 1): placement in one unbroken line, the
  first word over the centre, every later one joining the board, every word
  formed in the story's `words.txt`, scored with premiums (a blank scores 0)
  and the seven-tile bonus, each refusal in the engine's words. The bag is
  shuffled once per game from `stable_rng(seed, f"{SOCIAL_GAME}:{game_id}")`.
  The person's move is anchor-based generation over the word list's prefix
  set, bounded by `node_budget` prefix extensions (`NodeCounter`; never a
  wall clock), sorted `(-score, placement)`, picked from the top `k` for
  their archetype's `games.skill` on their `SOCIAL_GAME` stream (the
  stream's `ALLOWED_UNREAD` row is gone), as a `game_move` event at their
  pace; a `banter_prob` draw lands a due `game_banter` message whose RIGHT
  NOW block carries the engine's line about the game
  (`PersonSnapshot.games`). The person's `invite_game` proposal (§10.5) is
  a request the player answers; yes starts the game. A finished game adds
  familiarity (`relationships.add_familiarity`) and interest, and a crushing
  win costs `<archetype>_crushing_warmth` through `social_regard`; a game
  whose person left, ended or faded is abandoned the next morning; one left
  on the turn of a person who ghosted is re-armed when they come back
  (`games.rearm`, called from messaging's reconnect), and the player may
  resign on either turn (`game_move {move: resign}`, `social_game op:
  resign`: status `resigned`, their loss, no finished-game effects, the
  pair free for another). A swap needs the bag to hold as many tiles as it
  swaps and games.yaml `swap_bag_min` (`wordgame.can_swap`). Declining
  their game invite costs no warmth (`asks.turned_down` is for a number or
  exclusivity). `engine.social.turn._cost` is public as `cost_hours`. Local
  mode does not warm the word list: the first move of a run loads it
  inside its turn (about 1.5 s; a background warm could publish one
  story's list after a story switch's reset). Finished
  games keep no bag or racks and at most `social.games_kept` (20) are kept,
  each with its last `social.game_moves_kept` (16) moves (config). The word
  list (`words()`, `prefixes()`, frozensets) is two `NULLED_ATTRIBUTES` rows
  warmed by `caches._warm_words`, loaded under a new leaf lock,
  `wordgame._WORDS_LOCK`: 172,820 words and 387,880 prefixes hold 47 MiB
  per process (53 MiB at the load's peak, about 1.5 s, measured with
  `tracemalloc` on Windows). `validation.check_social` checks games.yaml's
  `wordgame:` (11x11 premiums, a 72-tile bag with two blanks, its numbers)
  and `words.txt` beside it.
- This or That (v0.22.0 T23, spec §21.2): `engine/social/games/this_or_that.py`,
  the registry's second row. `new_game` deals five pairs from games.yaml's
  bank with `stable_rng(seed, f"{SOCIAL_GAME}:{game_id}")`; the player
  answers with one `game_move {move: answer, answers: [a|b x5]}` (the
  catalogue's `answers` is a list of exactly five `a`/`b`: `ArgSpec` gains
  `min_len`); the person's picks are the engine's (rule 1, `their_answers`):
  each option's pull from their hobbies, traits and personality sliders
  through games.yaml `tags`, one draw per pair on their `SOCIAL_GAME`
  stream, at their pace, only after the player's are in. Right after their
  answer the `game_move` event runs `reveal`: a `social_game` move
  (`reveal`) ends the game with the agreements, the finished-game effects
  plus each agreement's (`bonus`, a new per-module hook beside `REVEALS`;
  the crushing-win check now runs only for a game whose effects carry
  `crushing_margin`), each agreement written as canon both ways
  (`memory.add_canon`, `add_knows`) in the engine's words ("You both pick
  mountains over beaches"), and a due `game_banter` message whose RIGHT NOW
  line is `banter_note`. The payload shows the player's own picks
  (`mine`), theirs (`theirs`) and the count only once the game is over;
  the row's `picks` never leaves the server (`tests/test_ui_contract.py`
  scans for it). `validation.check_social` checks the block: its numbers,
  each tag's hobbies, traits and sliders against population.yaml, and a
  bank of 60 or more pairs naming only declared tags.
  Two items carried from T22: a person's own game invite is now drawn each
  morning (`games._queue_their_invites`, a `daily` step: one
  `SOCIAL_GAME` draw per person with games open, none running or asked,
  not ghosted, against their archetype's behaviours.yaml
  `games.invite_prob_per_day`, until now read by nothing), queued as a
  `game_move` event carrying `invite: true` at the morning's hour or when
  they wake, and made when it lands through `relationships.apply_proposal`
  (which gains `at=`), with a notification; and which game an invite asks
  for is chosen with no draw (spec §10.5): the offered game the pair has
  played least among the rows kept, ties to apps.yaml's `offers` order.
- Meet-ups (v0.22.0 T24, spec §14): `engine/social/meets.py`. A meet is a
  `state.social["meets"]` row (`t<n>`), written only by the new
  `social_meet` effect. The player's `propose_meet {pid, venue, day (1-7
  ahead), slot}` is answered at once by the engine: `accept` when the
  stage is `numbers` or past it, relationships.yaml's `meeting` gate holds
  and both sides are free (their schedule, the player's calendar), else
  `counter` (the nearest free slot that day or the next), else `not_yet`.
  `ask {what: meet}` (answered at their read) and the person's `ask_meet`
  proposal (a request the player answers) leave the venue (by shared
  hobbies, ties on `SOCIAL_MEET`) and the first free slot to the engine.
  An agreed meet moves `numbers` to `meeting`, draws the person's flake
  once (`flake_prob`, `SOCIAL_MEET`, never in the payload) and queues a
  `meet_start` event (no pid, so a ghost's queue drop never strands it):
  a flake or a person gone quiet is shown at the start as an engine line;
  otherwise the meet is due (`wait` stops) and `meet {go | cancel}` is
  offered; a meet still due at the slot's end is a no-show
  (`meets.no_show`). `cancel` costs `meets.cancel_cost`, larger the later.
  `go` moves the clock by the venue's `duration_hours` through
  `clock.advance_time` from the phone action, then resolves `quality`
  (one `SOCIAL_MEET` draw) into a band (`great`/`good`/`fine`/`awkward`/
  `bad`): the band's exact regard, a history row, `meets_good` (two
  good-or-better meets branch `meeting` to dating, friends or fling), the
  recap as a due system card, and -- unless the band or archetype is in
  `meets.post_meet`'s lists -- their `post_meet` text at their pace. The
  voicing pass voices a recap through `meets.voice_recap` (its own prompt:
  `date_recap.md` verbatim and WHO, WHERE, HOW IT WENT, TOPICS, FORMAT,
  pinned by test), checked against the band (`meets.recap_tone`), retried
  once, else the engine line; a recap moves no regard. The agreement check
  `meeting_claimed` (a `STATE_CHECK`) fails a reply stating a meet-up not
  agreed (relationships.yaml `meet_claims` by today/tomorrow/any, against
  `AgreementView.agreed_meets` and its new `now`) or denying one that is
  (`meet_denials`); "see you tonight" is judged here now. The payload
  gains `calendar` (time-varying); the voice's RIGHT NOW names a meet-up
  just had and the plans made. `venues.yaml` holds fifteen venues and
  their kinds; `validation.check_social` checks them and the `meets:`
  block; `social.meets_kept` (20) bounds the rows kept. A ghosted person
  gives no answer to a proposal; their meet request lapses (answered no
  by the engine, free, with an engine line) at its slot's start or the
  first morning it can no longer be met (a `daily` step); unmatching,
  blocking or ending calls off every plan with them at no cost
  (`meets.call_off`); a meet missed while away is a no-show with its own
  notification; a recap whose meet row is gone is withdrawn.
- The client's core seams for READ RECEIPTS (v0.22.0 T25, spec §18.1): two
  plugin slots, `PlayScreen` (replaces the play screen wholesale; core keeps
  the banner, menu, saves and settings around it and offers it no overlays)
  and `NewRun` (opened by the start screen's Begin; its `creation` goes to
  `POST /api/game/new`), both stripped when a plugin is borrowed
  (`story.js::dressPlugin`, pure and tested); `phone_action` outbound
  (`socket.js::emitPhone`, the catalogue's shape only) through a sender that
  keeps one action on the wire and re-sends a busy answer once after 150 ms
  without showing it, and hands what never reached the server back to the
  plugin as `PHONE_DROPPED` (`createPhoneSender`); `phone_message` and
  `media_ready` inbound, left by core's reducer to the plugin's `reduce`;
  `fetchCreation()` in `api.js`. `tests/test_ui_contract.py`'s emit scan now
  reads `engine/social/` and a push to one session's room
  (`emit_to_session`, the voicer's `emitter`/`voicer.emit`).
  `ui/tests/helpers/dom.js` is the phone tests' shared `createRoot` +
  `React.act` verbs. The committed `dist` is rebuilt.
- READ RECEIPTS' phone plugin, first part (v0.22.0 T27, spec §18.2-18.3,
  `ui/src/stories/read-receipts/`): the phone frame (a bezel at 900px wide
  and over, `min(100vh - header, 860px)` tall at 9:19.5; no bezel below),
  the lock screen, home, Matchstick and Front Porch, a first thread view, and
  the setup wizard (`NewRun`) over the creation form. Its slice merges the
  `phone_message` and `media_ready` pushes idempotently (a duplicate, or a
  photo finished before its message, lands as one in-order delivery), and
  an action that never went -- core's second busy, a `PHONE_DROPPED`, a
  refused `onAct` -- keeps what the player wrote with "Not sent — tap to
  retry". `scripts/screenshot_runs.py` builds a READ RECEIPTS phone run
  (phone actions over the HTTP twin, voiced by the fallback lines), and
  `npm run layout-check` walks it at the four sizes with a phone probe set
  (`layout-probe.js::probePhone`: no page scroll, the screen in the window,
  the bezel's shape, and the lock screen's, the dock's, the deck's and a
  thread's controls reachable).
- READ RECEIPTS' phone plugin, the thread (v0.22.0 T28, spec §18.2-18.3,
  `ui/src/stories/read-receipts/thread/`): bubbles, read state, typing dots,
  photo / voice / video tiles (a `src` only from the media route,
  `thread/media.js::mediaSrc`), request, game and meet-up cards, "Load
  earlier" over `GET /api/phone/thread/<id>`, and the compose bar with the
  app's attachments, the mic (`MicButton`) and asks; a list | thread split
  on the landscape phone. The payload's phone block gains each app's
  `capabilities` and the player's `camera_roll` and `subjects`
  (`engine/social/payload.py`), and a meet-up request its `venue_label` and
  `when` (`relationships.py`). A full payload no longer clears a push it
  does not yet hold (a reply voiced after the payload was built but
  delivered before it, `state.js::keptPushes`). The layout check's thread
  step probes the compose bar's tools and, at 844x390, the list beside the
  thread. The committed `dist` is rebuilt.
- READ RECEIPTS' phone plugin, the rest (v0.22.0 T29, spec §18.2-18.3,
  `ui/src/stories/read-receipts/`): the contact card (`contact/`, a side
  sheet beside the phone at 1200px wide and over), Games with Tile Talk and
  This or That (`games/`; a placement is sent as one `game_move {move:
  play, tiles}` the engine judges, and a thread's game card opens its
  game), Photos, Calendar, and Settings with "Let time pass"
  (`settings/letTimePass.js`: local only, a localStorage preference; 30 s
  idle on a thread whose person is typing or due sends `wait {until:
  15m}`, paused while the page is hidden, core's menu or an in-phone
  confirm is up, and after four in a row with no input). The payload's phone block gains `contacts` (time-varying, F14:
  per person their profile, stage words, band, history lines, their
  `canon` as `about`, `last_heard_days`, `matched_on` from the person's own
  match record; `engine/social/relationships.py`),
  `gallery` (received photos and videos once voiced, `media.py`),
  `meet_options` (venues, slots, days ahead; `meets.py`) and `settings`
  (Natter's receipts, and `bio_max`, the edit_profile cap); its `auto_wait` now says whether the client may
  offer "Let time pass" -- true locally, false hosted -- rather than
  reading a state setting nothing wrote (`payload.py`). Two NOT WIRED rows
  (docs/GOVERNANCE.md): changing discovery during a run, and "Let time
  pass" hosted or kept server-side. The committed `dist` is rebuilt.
- In the pane (v0.22.0 T30, spec §18.3, §17.1): `scripts/screenshot_runs.py`
  builds a second READ RECEIPTS run, `media` -- the first match taken to
  numbers (`("setup", "numbers")`, the one step that is not a phone action:
  `social_stage` and `social_person` through `apply_effect`, as
  `tests/social_fixtures.py` does, because with no model numbers takes
  in-game weeks -- measured, 16 days and 2100 actions with no one past
  `talking`), then by phone actions a text on Natter, the three asks
  answered with a photo, a voice note and a video (procedural, fallback
  lines), and a Tile Talk game; `--serve` gains `--voice-delay SECONDS`
  (each voicing call waits, then falls back: a visible "typing" with no
  model) and logs the phone's INFO lines to its stdout. `routes._run` logs
  one line per phone action, `[social] Phone action
  (operation=phone_action, action=<name>, t=<monotonic>)` -- a catalogue
  verb's name, else `?` (a crafted action string is the client's own text),
  never the text. `ui/tools/layout-check.mjs` probes the compose bar whole
  and walks a run with a Tile Talk game to its board through the Games app:
  the board wholly on the screen and uncut, the rack and the move buttons
  reachable, at rest at the three strict sizes and scrolled into view at
  844x390 (`probePhone`'s new `scroll`). The phone-action cadence, measured
  in the pane, is in docs/HOSTING.md (p95 34 a minute while swiping, under 75% of 90:
  `phone_actions_per_minute` unchanged).
- From the T30 walk (the coordinator's rulings): a meet-up counter-offer's
  line carries the countered venue, day and slot (`meets._line`'s `extra`,
  through `social_meet`), the player's view of it says whether it is still
  `open` (`meets.counter_view`), and the thread draws Accept on it, the same
  `propose_meet` at that slot; a new match notifies "New match"
  (`messaging.notify` inside `social_match`, opener or not; spec §15.3
  counts new matches); a procedural photo or video tile shows its caption
  under the tile, as a generated one does; the player's own ask answered
  "later" reads "<name> said maybe later.", not "Waiting for ..."; and the
  core menu's key table leaves out "1 – 4" and "/" for a story with its own
  `PlayScreen`, where core binds neither. The committed `dist` is rebuilt.
  And a phone build (`screenshot_runs.py`) sets the voicer's model function
  to one that raises for its duration: each phone action also requests a
  background voicing pass, which otherwise took `voicing.production_llm_fn`
  and, in a test process whose backend was made earlier under another
  config, reached localhost:1234 (caught by the suite's live-call guard when
  `tests/test_screenshot_runs.py` ran after the social tests; latent since
  T27's phone run). The build also pauses the voicer's scheduler and, before
  restoring the function, cancels whatever it queued.
- The docs for the phone (v0.22.0 T31, spec §25): docs/AUTHORING.md §3.15
  documents every `paths.social` file (its keys checked against the loaders
  and the validator), the event queue, archetypes, proposals, the filter,
  `texter.md`'s instruction table and Fallbacks fence, and how to add an
  app, a creation field and an archetype; §5.2 the phone's simulator; §6 the
  story. docs/GOVERNANCE.md gains the spec's §22 rows (voice and video
  calls, jealousy, an authored friend, real-clock alignment, the shipped
  populations, group chats, bio edits after a match, the `comfyui` provider
  verified live) and a third dating app's screens. docs/DESIGN.md describes
  the social system and the lock order's v0.22.0 additions; docs/HOSTING.md
  voice notes in hosted mode. `ui/tools/screenshots.mjs` captures READ
  RECEIPTS' phone (a walk from its lock screen per capture), and the README
  carries four of them.

### Changed

- One identity for the phone's player (v0.22.0 T27, the T4 ruling):
  `creation.name` is the story's name for the player, a new game's
  `player_name` (when it is not the engine's "Traveler" and the form
  accepts it) is that field's default, and the run's `player_name` is the
  name the creation stored (`social.creation.seeded_name`, `name_of`;
  `procgen.new_game_state`). The wizard starts the run with the same name
  as both.
- Escape while typing in a story's own play screen (`PlayScreen`) leaves
  the field and no longer opens the pause menu over half a message; with
  nothing focused it opens the menu as before (`App.jsx`, v0.22.0 T27).
- The phone sender's owed late answer can no longer re-arm: an action whose
  own answer may have been eaten as a timed-out one's owes nothing when it
  times out in turn, and the answer it credits to nobody reaches the store
  marked `stale: true` (`socket.js::createPhoneSender`, v0.22.0 T27).
- `PlayScreen` also gets `blocked` (true while core's menu, settings, an
  overlay or a cutscene is up), so a screen's own window-level keys -- READ
  RECEIPTS' deck arrows -- stand down under them (v0.22.0 T27).
- A phone action whose argument names a value its row declares but does
  not offer now (an `ask` for a photo where the app cannot carry it, or past
  today's asks) is refused in the row's own words (`phone_verb(refuse=)`,
  `intents.not_offered`; v0.22.0 T19), not with the enum's list of what is
  left; a malformed payload keeps its own refusal.
- The in-turn ComfyUI stub submit is retired: no story's turn contacts
  ComfyUI (v0.22.0 T17, spec §13.4). `engine/media/comfyui.py`'s
  `ComfyUIClient` posted a one-node graph (a lone CLIPTextEncode, which
  ComfyUI accepts and which produces nothing) on every turn of every story
  once `comfyui.enabled` was on; `_submit_prompt`, `is_available` and the
  client's connection attributes are deleted, and `enqueue_image` answers a
  placeholder (or a cached URL) whatever the switch says. Its queue and
  prompt building stay (a docs/GOVERNANCE.md NOT WIRED row).
- `TTSClient.synthesize` reads the server's answer to at most `tts.max_bytes`
  (8 MiB) and keeps an `audio/*` answer only if it is a WAV by its magic
  bytes; anything else is the text fallback, nothing written (v0.22.0 T21).
- A voiced reply's commit (`engine/social/voicer.py::_apply_reply`, spec
  §16.3 step 4) no longer snapshots the whole state under the turn lock
  (v0.22.0 T26). Its transaction was `StateTransaction`, a `to_save_dict` per
  reply: over the 400 policy steps after day 30 of an attentive run (seed 7,
  the warm stub, T15's constants; 1,011 people, 247 threads and 13,441
  messages kept unspilled by the end) a commit held the lock 435 ms at the
  median and 1.2 s at the p95, and an action's voicing 458 ms at the median. It is now `ScopedTransaction`: the replying person's own
  rows (their person row, and their threads, requests, media, games, meets
  and queued events) copied deep, every other row of the slice by reference,
  the small keys and `rng_counters` whole, restored in place. The same commit
  now holds it 14.5 ms at the median (35 ms at the p95; 20.8 ms per action's
  voicing), on the same 1,815 commits.
  `tests/test_social_commit_scope.py` rolls back every commit of a played
  run after all of its writes and holds `to_save_dict` byte-identical, and a
  commit that raises at any of its writes or whose `social_voiced` refuses
  leaves the state as it was. The balance harness's `light_commits` and its
  `--snapshots` flag are deleted: it measures the engine's own commit.
- A thread's page (`GET /api/phone/thread/<thread_id>`, `archive.page`, read
  under the turn lock) reads `phone_archive.jsonl` from its end and stops
  once it holds the page (`archive.archived_before`), decoding only the
  lines that hold the thread's id (v0.22.0 T26). It read the whole file for
  every page: 17.7-24 ms for a day-60 save's 335 KB archive, growing with
  every day played; now 2.4-3.3 ms for the same pages, which are
  byte-identical (`tests/test_social_saves.py` holds a page equal to the
  whole-file read on every cursor, and that another thread's lines are never
  decoded).
- The phone's save keeps its state bounded (spec §17.2; v0.22.0 T26 fix
  round 1; `engine/social/saves.py::compact`, run at every save before the
  envelope is written). A dead thread -- its person faded, ended, unmatched
  or blocked, or left behind for a messenger, not the open thread, nothing
  due or unread, quiet
  `social.archive_dead_after_days` (7) -- goes to `phone_archive.jsonl`
  whole and keeps a stamp of its last message (`messaging._stamp`: every
  reader of a thread's messages falls back to it, so it reads as it did); a
  person the player only swiped is cut to the swipe
  (`matching.compact_swiped`, `social_person` `op: compact`); answered
  requests past `social.requests_kept` (30) are forgotten
  (`relationships.forget_answered`, `social_request` `op: forget`). A dead
  thread is never summarised (no model call for it), and a media row whose
  message a save spilled reads it back from the archive
  (`archive.archived_message`).
  `social.state_messages` 60 -> 24, and `save.json` is written without
  indentation for a phone story (`write_json_atomic(compact=True)` when the
  state carries its `social` slice; it reads back the same; every other
  story's save is written byte-for-byte as in v0.21.1, indented, held by
  `tests/test_social_compaction.py`). A day-180 attentive READ RECEIPTS save went from
  2.87 MB to 0.82 MB (817,664 bytes), pinned under the spec's 1 MB by
  `tests/test_social_save_size.py`. None of it changes a mechanic:
  `tests/test_simulate_social.py` plays the same run on disk (compacting
  after every action) and in memory and holds every measurement equal, and
  `tests/test_social_compaction.py` holds each reader equal across an
  emptied thread.
- `scripts/simulate_social.py` runs under a throwaway storage root unless
  `CLOCKWORK_DATA_DIR` names one: a run's opening drew its scene art into the
  owner's `data/media/images/` (v0.22.0 T26).

### Fixed

- READ RECEIPTS' phone numbers (the owner's "phone numbers don't work at
  all", v0.22.0 final review wave 2). The chain worked; the gate did not:
  - The numbers gate needed 6 in-game days and trust 40, which a session
    that moves hours never reaches, so every ask was "not yet". It is now
    warmth 30, trust 23, 20 exchanges and no days
    (`games/read-receipts/data/social/relationships.yaml`, its header the
    measurement: the gate holds after 10-18 of the player's messages to
    one person, from its second in-game day). Three simulator rows left
    their bands and are DEFERRED (CLAUDE.md, `tests/test_simulate_social.py`
    `DEFERRED_ROWS`): v0.23.0 redesigns pacing around real session time.
  - Why a no was said is kept: `relationships.ask_decision`'s `why` ("not
    yet", "draw", "stage") was dropped at the read; `settle_ask` now records
    it on the answered request (`social_request` `answer` `why`), the voice
    is told "Your answer: not yet, it's too early" for the gate (a draw's no
    stays a plain no), and their decline carries `declined: not_yet`, which
    the thread shows as "Not yet.".
  - Each thread row carries `asks` (`messaging.ready_asks`): the asks
    offered now, a stage ask only once its gate holds
    (`relationships.can_reach`). The Ask menu greys "Their number" until the
    row lists it. The committed `dist` is rebuilt.
- The roadmap renumbered (owner, 2026-10-13): v0.23.0 is READ RECEIPTS'
  rework (docs/superpowers/briefs/2026-10-13-read-receipts-growth-brief.md
  with its addendum), v0.24.0 sound effects, and the overhauls v0.25.0
  (The Clockwork Dark), v0.26.0 (The Wicked Garden), v0.27.0 (NEON CITY)
  and v0.28.0 (THE LONG CON); `scripts/simulate.py`'s refusal names the new
  overhaul numbers, and none for Dev Story. READ RECEIPTS counts toward
  v1.0.0 and needs its art and live play (owner).
- The v0.22.0 final review's fix wave (READ RECEIPTS' phone runtime):
  - A media result parked in the inbox while the turn lock was busy (a
    timed save, a pass's commit) waited for the player's next tap; hosted
    play has no auto-wait, so it waited indefinitely (I1).
    `media.hand_off` now requests a voicing pass when it parks, and
    `voicer.run_pass` drains the inbox under a tried lock BEFORE admission:
    applying parked items calls no model, so a pass that finds only inbox
    items (or nothing) due asks no narration ticket.
  - A meet request's lapse event (`meet_start` with a `request_id`) no
    longer stops `wait {until: next}` once the request is answered or can no
    longer be met (`turn._stale_lapse`, read at the one reader so it covers
    every way a request closes and events already in a save); a lapse
    writes no line into a thread that is unlisted or whose person is gone
    or ended (M1).
  - The social event pass is fault-isolated (`events.advance`): a raising
    handler is logged at ERROR with its kind and person, its event dropped,
    and the pass goes on, so an action's minutes and an away advance's
    record, stamp and lock screen still land. A handler moving the clock
    (`clock.SocialPassClockError`, rule 2) still raises. `away.apply_on_resume`
    marks the run dirty if its advance ever raises (M2).
  - The state route, `join_session` and the start/resume answer build a
    phone story's client state holding the turn lock, tried on a short
    schedule (`default_scene._client_state`, about 0.4 s at most) and built
    unlocked as before if it stays busy; other stories are unchanged (M4).
  - A page joining after the player has acted past a resume's lock screen
    (a reload) is no longer shown that absence again: the first phone action
    empties the saved opening's `lock_screen` (M5).
  - docs/HOSTING.md and the GOVERNANCE row say the media worker's
    per-account daily cap is in memory, reset by a worker restart or a
    drain (M3); AGENTS.md, CLAUDE.md and the README say seven stories ship,
    READ RECEIPTS endless (M6).
- `apps.yaml`'s `typing` is read (v0.22.0 T31 review): a thread row and the
  open thread report `typing` only when the voicing call is in flight AND
  the thread's app shows typing dots (`messaging._typing_shown`; true when
  unset). It was documented and read by nothing, so READ RECEIPTS' Texts
  (`typing: false`) showed dots like Natter.
- `post_meet` is in `voicing.SITUATIONS` (v0.22.0 T31 review): the engine
  emits it after a meet-up, and a `texter.md` without its row now fails the
  validator as any other missing situation does. `_right_now`'s table
  lookup raises the content fault `voice` falls back on (a `ValueError`
  naming the situation), never a bare `KeyError`.
- READ RECEIPTS' lock screen kept "New message" for a reply already voiced:
  the payload lists a notification while its message is still being written,
  and the voicing pass's `phone_message` push carries the SAME notification
  id with the words, which the client's merge skipped as a duplicate
  (`ui/src/stories/read-receipts/state.js::withNotification`, found in the
  T30 walk). A held row is now replaced in place. The committed `dist` is
  rebuilt.
- The TTS disk cache ignored the voice: `write_audio` and `cached_url`
  named the file by the text alone, so two voices saying the same line
  shared one file, the first voice's (v0.22.0 T21, F7). Every reader and
  writer now keys by `tts.cache_key(text, voice)` (`write_audio(..., voice=)`,
  `cached_url(text, voice)`, `synthesize`). Narration cached before the fix
  (named by the text alone) is still read for the configured `tts.voice`,
  the only voice it can have been spoken in, so an existing cache is not
  spoken again. The narration pipeline now looks the cache up in the voice the
  speech worker speaks with, not "storyteller" (`engine/media/pipeline.py`).

## [0.21.1] — 2026-10-08

A patch: test speed. Measured on Windows: `run_tests.py full` 16.7 min (the
serial full suite 28m50s), `fast` about 5.8 min.

### Added

- A stall watchdog: `pytest-timeout` (pinned 2.4.0) gives every test a
  limit, 300 s and 900 s for a `slow` or `process` test, stretched by
  `CLOCKWORK_TIMEOUT_SCALE`; a hang fails with every thread's stack.
  `faulthandler_timeout` is 0: its watchdog, dumping a test still running
  at 120 s, read running threads' frames without the GIL and crashed the
  run with an access violation. A `process` test's limit uses SIGALRM on POSIX so its fixtures
  still stop their children. On Windows the test session puts itself in a
  kill-on-close Job Object, so a bare `pytest` that times out, hangs or is
  killed takes its children with it.
- `scripts/run_tests.py fast|full|files`: a fresh basetemp and log per run
  (under `CLOCKWORK_TEST_BASETEMP_ROOT`, never inside the repository) and a
  wall-clock limit on the whole run. On Windows an overrun, an interrupt or
  the run's end stops the whole tree (a Job Object). On POSIX pytest gets
  SIGINT so its teardowns run, then its process group is ended; a child in
  a session of its own is stopped only by its teardown or its own lifeline
  (the hosted test supervisor dies with its parent on Linux).
- Parallel test runs with `pytest-xdist` (pinned 3.8.0, with `execnet`
  2.1.2). `run_tests.py full` is a hybrid: every test but the `process`,
  `mcp_server` and `loopback` ones on 6 workers (`--dist loadgroup`), then
  those serially, under one limit and one exit code, with a summary that
  lists each failed id and a command to re-run it alone. A test that failed
  in the serial phase is re-run once, alone, in the same limit; if all pass
  the run passes and the summary lists them as `FLAKY (passed on solo
  re-run)`. Parallel-phase (unmarked) failures, a storage change and more
  than 40 failures are never re-run; `--no-rerun` turns it off. `fast` is the
  same over the fast tier (a short serial tail of its loopback and
  skills-server tests); `files` and `--workers 0` are serial; a bare `pytest` stays serial, and `pytest
  -n N` alone means loadgroup. The xdist controller is not sandboxed: it
  drops the sandbox marker before its workers start (each worker sets its
  own, as a serial session does), holds the guarded model ports for all of
  them and compares the owner's storage once, after the last worker; a
  change fails the run (never turning a worse exit into 1) with a red
  STORAGE CHECK FAILED section at the end of the summary that names the
  tests running when each file changed, and `run_tests.py` repeats it.
  Each worker has its own nested kill-on-close job on Windows, so a worker
  that dies takes its children with it. Tests that share a module, class
  or package fixture run in one worker, so each such fixture is built once;
  every `mcp_server` test shares one; `-n` with a `--dist` other than
  loadgroup (the command line, `PYTEST_ADDOPTS` or the ini) warns when
  skills-server tests are collected. The FAST TIER banner is printed by the
  controller from the workers' count. A new `loopback` marker: a test that
  binds an in-process server on loopback, itself or through a fixture, and
  is not marked (or `process`) fails, so the stall-prone tests stay in the
  serial phase.

### Changed

- CI's one `suite` job runs `python scripts/run_tests.py full --workers 2` (the
  hybrid, every tier, on the 2-vCPU runner), with `pytest-xdist` and
  `pytest-timeout` installed from `requirements.txt` under `constraints.txt`;
  no tier jobs. AGENTS.md and the README carry the new way to run tests
  (`files` for a task, `fast` day to day, `full` once at a release).
- The test suite has tiers: `slow` (balance measurement) and `process`
  (starts an interpreter or a hosted supervisor) are left out of a bare
  `pytest`; `--full` runs every test, and so does any explicit path, `-m`,
  `-k`, `--lf` or `--sw`. An unmarked test that starts an interpreter, or
  uses a fixture that started one, fails. CI and the start scripts pass
  `--full`.
- Tests: the per-test guard dirs (saves, storage root, LM Studio's
  `mcp.json`) are numbered by a counter under `<basetemp>/guards`, not by
  `mktemp`'s scan of the whole basetemp, which grew every test's setup from
  ~10 ms to ~50 ms over a run; one a test left empty is removed at its
  teardown. (`tmp_path` still scans, but the root now gains one entry per
  `tmp_path` test rather than three or four per test.) The fresh-interpreter import checks (`tests/test_imports.py`)
  and the simulate CLI goldens (`tests/test_simulate_thief.py`) start their
  children together, at most 8 at a time (`tests/child_batch.py`), and only
  those the session's selected tests read, within one budget for the
  batch below the test's own limit; on an exception or a deadline
  every child still running is ended by its identity and reaped
  (`tests/test_child_batch.py`). Measured on Windows: `test_imports.py`
  4.6 s to 1.6 s, the seven simulate CLI tests 13.8 s to 4.5 s.
- The engine reads YAML through libyaml (`engine/yamlio.py`), falling back
  to the pure parser for its error text; every shipped file parses
  identically (`tests/test_yamlio.py`). A file handle's error still names
  the file, and a file that is not UTF-8 fails as it did. libyaml is more
  lenient than the pure parser about a tab after a token (`a: 1\t`) and a
  byte-order mark past the first character, so a document holding either
  goes to the pure parser, which refuses or reads it as before; no shipped
  file does. The doctor's two config reads and `scripts/author.py` use it
  too.
- The engine's one-shot HTTP requests (model discovery, the health and
  liveness probes, the doctor's chat probe, the TTS health check) go through
  one process-wide `httpx.Client` (`engine/net.py`) instead of
  `httpx.get`/`httpx.post`, each of which built a new SSL context and
  reloaded the CA bundle, about 0.21 s a request on Windows, plain `http://`
  included; the model clients and the media clients verify with the same
  one context. Each request is unchanged: its own timeout and headers, no
  redirect followed, no cookie kept, its own connection (no keep-alive).
  The proxy and CA environment variables, and on Windows the system proxy
  settings in the registry, are read once, at first use, not per request:
  a system-proxy change is seen at the next start. `net.close()` drops the
  client (the proxies are re-read) but keeps the SSL context.
  `tests/test_llm_ollama.py` runs in about 4 s, from about 97 s.

### Fixed

- Tests: `test_supervisor.py`'s `boot.main` test left a hosted child's
  metrics queue enabled in the suite's own process, so a later in-process
  front door or worker started a metrics sender on a bus that then closed,
  and `test_hosting_bus.py`'s health check read dropped metrics. It passed
  serially only because that file ran first; xdist's order exposed it. The
  test now stops the queue, and a conftest guard
  (`_no_metrics_queue_outlives_its_test`) fails any test that leaves one.
  `test_hosting_queue_remote.py`'s shared instance allows five missed health
  checks, not two (nothing there measures them; a loaded machine marked a
  worker degraded mid-test). `test_studio.py`'s writing tests wrote probe
  files into the live `games/dev-story/` tree, where another xdist worker's
  validation of the bench read them; they write a private copy now.
- A hosted child whose one connect to the supervisor's bus was lost on
  loopback waited out its hello and exited 1, so a model apply restarting
  it rolled back ("did not start under the new settings"). `BusClient.connect`
  now starts attempts 5 s apart, timed from the first start however the one
  before ended (a connect reset at once waits its slot), up to 6
  (`bus.CONNECT_SECONDS`, `CONNECT_ATTEMPTS`), and keeps listening to every
  earlier one, taking the first that accepts the token: the token is
  single-use, so a late answer the server already accepted must not be
  thrown away. One deadline, 30 s from the first start, bounds every
  connect, read and wait. A refused token starts no new attempt and ends it
  once no attempt is open; the losing attempts' refusals are logged by the
  supervisor as `hello refused ... credential=live` (docs/HOSTING.md). The
  30 s sits inside the default `supervisor.boot_seconds` (120); under a
  shorter one the supervisor's boot limit ends the child first and starts it
  again with a new token.
- `tests/test_admin_model.py` failed about 2 runs in 3 on the owner's
  workstation, where fresh loopback connections fail in bursts while kept
  ones do not (measured). Besides the bus fix: the test front door's bus side
  door keeps its connection alive (it was a new one per 0.1 s poll);
  `HostingInstance.call` sends a lost read again, and `http(retry=True)`
  any request whose connect failed and a GET or HEAD whose connection was
  lost (never one that timed out); a new
  instance is given the bus's own retry bounds plus 30 s to be ready (it was
  30 s, which the wake pair alone may take); a held turn's request outlasts
  the drain that holds it; and each test on the module's instance first
  waits for it to settle, so one failure no longer fails the rest. It now
  passes about 9 runs in 10 there; each failure left fell in a burst, seen
  by a loopback monitor beside the run, in which fresh connects failed for
  minutes and kept ones were reset (CLAUDE.md, Deliberately deferred).

## [0.21.0] — 2026-10-07

### Added

- The client's engine panels have one framework (spec §2): a registry
  (`ui/src/core/panels/registry.js`, kept equal to `UI_PANELS` by
  `tests/test_ui_panels_manifest.py`, read as text), a resolver
  (`resolve.js`: the manifest's `ui.panels`, carried as
  `story.panelDeclaration`, or the data-gated defaults, minus the plugin's
  new `ownsPanels`) and five regions on the play screen: header chips, the
  stage, the shelf, a ledger list under the sheet column's Ledger, and the
  toast layer. Core's `Panel` shell is a `<section aria-labelledby>` with an
  `<h2>` (F11) and an optional disclosure; `useMedia`, `scaleIndex` and
  `Marks` are the shared parts the later panels use. The flagship declares
  `ownsPanels: ["rolls", "encounter"]`, NEON CITY `["encounter"]`; a
  borrowed plugin keeps its claim, and no plugin can set the declaration.
  `negotiation` and `casing` are the first two drawn: the negotiation panel
  in the shelf, its heading an `<h2>` and its toggle 44px; the casing board
  in the ledger region (the Sheet tab on a narrow screen), headed "Casing —
  n houses here · k empty now · Prep: word", each house a disclosure row
  that starts open only when the house is empty now. With ledger panels
  under it the sheet column scrolls rather than crushing the Ledger's card.
  AUTHORING §2.5 documents `ownsPanels`.
- `ui.panels` in `game.yaml`: which engine panels a story draws
  (`wanted`, `job`, `casing`, `negotiation`, `rolls`, `people`, `encounter`),
  each in its default region or one it allows. Omitted, a story gets the
  data-gated defaults and its catalogue row is unchanged. A malformed
  declaration is a problem at activation and an error in
  `validate_content.py`; a panel whose system the story does not declare is
  an advisory there and in the doctor (`UI_PANELS`, `UI_PANEL_SYSTEMS`,
  `ui_panel_problems`, `GameManifest.panel_declaration`). AUTHORING §2.5.
- The `law` and `job` payload blocks carry `scales`: the display order of
  their words, low to high (a story with a Law or jobs only). The local-mode
  golden sanctions it (S3).
- `GET /api/people?session_id=`: who is at the player's place, for the people
  strip -- the prompt's own list (`merge_npcs_at_location`), crowds dropped,
  generated household people capped as PEOPLE HERE caps them (`more` counts
  the rest). A row carries no NPC id (an opaque `key` instead); `name` and
  `portrait` only once the player has met that person; `role_label` and
  `activity` pass the awareness spoiler gate. Session-required and owned like
  every session route (hosted: another account's id answers as a missing
  one, 404); any failure inside answers an empty list, never a 500. The
  local-mode golden sanctions the one new route row (S4).
- `join_session`'s `game_started` carries `turn_running`: whether a turn is
  still being played, so a rejoining client knows `opening` is the previous
  turn (read before `opening`, so it never marks a stale opening idle). The
  local-mode golden sanctions it in both recorded joins (S6).
- The wanted poster and its header chip (`ui/src/core/panels/WantedPoster.jsx`,
  v0.21.0): `world.law` drawn as a collapsible panel headed "Wanted" -- the
  face worn, a sketch whose layers fill in with the clarity word's place in
  its scale, each jurisdiction's band word with marks lit to its place, and a
  "Held" stamp with the fine or the days (as words) while in custody -- and
  a chip in the header (`sought · a description`, hidden while nobody is
  looking) that opens it. The scale lights marks and picks layers and is
  never printed; `veiled.test.js` now scans `src/core/panels/` for
  arithmetic on a band, anchored on `scaleIndex(` (its arithmetic arm is built
  with `String.raw`; a first cut with single backslashes matched nothing). A
  story with `paths.law` draws it by default; `ui.panels` can move it to the
  shelf or leave it out. The chip opens a collapsed poster (a `panel:open`
  event the collapsible `Panel` listens for) and switches a phone to the Sheet
  tab only when the poster is in the ledger; on a screen under 560px it shows
  only the band word (the label names all). The chip names where the worst band
  is ("the Quay: wanted", the payload's own district label), shows the clarity
  word only above its lowest, and reads core's "Held" while the thief is held.
  The header's chips sit outside the "World clock" group: only the ring
  and the day now carry that label.
- The job panel (`ui/src/core/panels/JobPanel.jsx`): `world.job` drawn in
  the shelf while a job is open -- headed "The job — <house>", the stages as
  a stepper (`aria-current="step"` on the current one, earlier ones done),
  the alarm and the prep each as a word with marks lit to its place in
  `scales` ("raised", the alarm's last word, in the danger token). Collapsed
  by default on a narrow screen. No figure, percentage or width is made from
  a band (`veiled.test.js`; the job panel's own test renders every band).
- The people strip (`ui/src/core/panels/PeopleStrip.jsx`, `fetchPeople` in
  `api.js`): `GET /api/people` drawn under the scene plate (or as a column in
  the ledger) for a story that declares `people` in `ui.panels` -- a met
  person's portrait (alt: their name) or initial, a stranger a silhouette and
  a role, the activity on one line, "+n more". Refetched when the place, the
  hour or the turn moves; a failed fetch draws nothing. Keyed on the route's
  opaque `key` only, and drawn only for the session it was fetched for. On a
  short screen (landscape phone) it keeps one line.
  The people strip takes its own room: with the strip
  in the stage, the stage track's floor is the plate's 12vh plus the strip's
  row (`--stage-floor`, `--people-strip`), so a job open in the shelf no
  longer squeezes the scene plate under the strip (it measured ~30px at
  1366x768 and 5px at 844x390; now 94 and 49). The room comes out of the
  shelf, which scrolls.
- The roll card (`ui/src/core/panels/RollCard.jsx`): the turn's
  `dice_result` as a toast in the top-right corner of the main column's
  stage and log rows (a `.toast-area` laid over those rows only, so it never
  covers the choices or the compose box, and it takes no pointer events) --
  skill and difficulty, "d20 n",
  the modifiers (with the dice-breakdown preference on), "= total vs dc" and
  the degree word -- in a polite `role="status"` region, for six seconds or
  until the next turn, once per roll however often the panel remounts. On a
  short screen it lays the degree beside the figures. Every story that does
  not draw rolls itself
  (`ownsPanels: ["rolls"]`, the flagship) now shows its rolls.
  It is one line on a screen 800px tall or less, so it sits in
  the stage rather than over the newest narration; on a
  screen 560px tall or less it is pinned to the viewport at the top-right of
  the column's view, so a player scrolled down to the choices still sees it
 . The layout gate's `--roll` probe now also fails a card that is not
  wholly in view (at rest and with the column scrolled to its end,
  photographed `...-roll-scrolled.png`) or that covers the log while the
  stage could hold it, and every probe fails a scene plate squeezed under
  the people strip.
- The core encounter panel (`ui/src/core/panels/EncounterPanel.jsx`, v0.21.0
  spec §4.5), the `encounter` row of the panel registry: for a story that
  declares it in `ui.panels`, the shelf shows a live encounter's terms -- the
  threat and its resolve ("resolve 2 of 3"), the round ("round 1 of 3": the
  payload's `round` is 0-based), the intro on the first round -- and one
  button per approach with its skill and difficulty words, "no roll", or its
  cost. A button presses the narrator's choice that carries that approach's
  `encounter` intent (`ui/src/core/panels/approaches.js::matchApproaches`); an
  approach the narrator did not offer this turn is drawn, `aria-disabled`,
  and says "not offered this turn". The play screen hides exactly the matched
  choices (`matchedChoiceIds`): any other narrator choice stays, and nothing
  is hidden when nothing matched. When every choice matched, the choice row
  goes and the approaches take keys 1-9 (`useDigitKeys`, now the choice row's
  binding too, so two lists never bind one key); on a narrow screen the panel
  then never folds. A plugin's `hideChoices` may now return a list of choice
  ids as well as `true` or nothing (`ui/src/core/story.js`). While they hold
  the digits, the pressable approaches wear the choice row's number badge
  (and `aria-keyshortcuts`), counted over the pressable ones. Core's panels
  are no longer handed `onCustom`. When the panel holds the only moves, the
  shelf takes the choice row's room (`data-moves="shelf"`); under 900px it
  sits above the log with a floor of one button (`--shelf-moves-floor`), the
  intro clamped to two lines and, at 500px tall and under, the intro and the
  stage giving way, so the first approach is on screen at rest on a phone
  (the layout probe's `firstApproachVisible` gates it at every size). A shelf
  panel never shrinks to fit the shelf (`.shelf > * { flex-shrink: 0 }`):
  beside a tall panel the collapsed negotiation was crushed to 2px, its
  toggle unreachable. `ui/tests/encounter-panel.test.jsx`;
  `tests/test_ui_contract.py` checks that the panel reads only keys a
  recorded `watch_stop` sends.
- Core's scene plate (`ui/src/core/parts/ScenePlate.jsx`): a plugin that sets
  `defaultStage: true` and has no `Stage` of its own gets the place's plate
  (`state.sceneImage`, its alt the place name; with no image, the frame's wash
  and the name) at the top of the play column. The engine's own plugin sets
  it, so `dev-story` and `hue-and-cry` now see where they are; their split is
  40/60 (`_engine`'s `--row-visual: 4fr; --row-log: 6fr`), not the flagship's
  painted 60/40. A plugin with neither keeps a stage-less column
  (`data-stage="off"`, THE LONG CON).
- HUE & CRY's own skin (spec §9): `ui/src/stories/hue-and-cry/`, a plugin
  that fills no component slot and owns no panel -- a theme (its palette
  under `body[data-story-skin="hue-and-cry"]`, on `check-styles.mjs`'s
  palette list and in the contrast test), a wordmark, a begin label, three
  onboarding cards and `defaultStage` -- so every panel it shows is the
  engine's, worn in a real story's tokens. `games/hue-and-cry/game.yaml`
  declares `ui.panels: [wanted, casing, job, people, encounter, negotiation,
  rolls]`, the first story to declare any, which brings the people strip
  and core's encounter panel to it. `dist` gains `hue-and-cry.js` and
  `hue-and-cry.css`. The local-mode golden sanctions the catalogue row's
  `ui` and `ui_plugin` in `games.json` and `games_hue-and-cry.json` (S5).
- The game page reconnects on its own (v0.21.0 spec §6, `ui/src/core/link.js`).
  It used to read "Reconnecting…" forever after the server closed its socket
  or refused its connect (Socket.IO retries neither), and it resumed the save
  on every connect, rebuilding a run that might still be live. It now keeps
  one connection state and says it in a banner under the header on every
  screen ("Connection lost.", "The server is not answering.", "Reconnected —
  picking up your run…", "Your move is still being played…", "Opening your
  run…"), with **Try now**, **Resume** or **Try again** where a press helps,
  and a countdown (`aria-hidden`) only for a retry the page scheduled itself.
  On a reconnect it re-joins its run first (`join_session`, re-sent at 8, 16
  and 30 s) and resumes the save only on the join's exact "session not
  found"; a turn still running on the server keeps the controls off until it
  lands (`turn_running`, with a re-join every 15 s), a turn that finished
  meanwhile is picked up once from `last_turn` (its ending included), and a
  move the server dropped unanswered offers **Try again**, never re-sent on
  its own. Hosted: an ended login (a probe of `/api/games/active` answering
  401, 409, or 403 "password change required") goes to `/` once, and twice in
  a minute stops with **Sign in again**; at the account's connection cap
  the front door, whose 429 on the WebSocket upgrade the browser cannot
  read, answers that probe 429 with the cap's words, and the banner shows
  them (`engine/hosting/frontdoor/proxy.py::Proxy.at_connection_cap`); a
  stopped story shows the front door's "story unavailable". **Try now**
  works mid-backoff (it closes the Socket.IO Manager first), a resume after
  a server restart neither repeats the narration the log ends on nor loses
  the move in flight (**Try again**, sent to the new session, and never a
  move that was already answered), and a late second answer to a re-join
  changes nothing on screen (if it says a turn is running on an idle page,
  the page re-joins and the fresh answer decides). On a screen
  500px tall or less the choice list's floor is one wrapped chip. Every control (chips, approaches,
  the compose box, Send, and `send` itself) is live only when the link is
  live and no turn is running (`store.js::controlsLive`), so a press can no
  longer be buffered for a socket that is down. `resume_failed`'s message
  now reaches the start screen. `ui/tests/connection.test.js` (one case per
  transition, 1-40), `ui/tests/store.test.js`.
- Hosted mode tells a released tab why (v0.21.0 spec §6.5). The server keeps
  one live run per account, and a release used to close the run's Socket.IO
  room with no word, so the tab simply went quiet. `SessionStore._release`
  now passes a reason to the release hook (`on_release(session_id, reason)`,
  `engine/session/store.py`'s `RELEASED_ELSEWHERE`, `RELEASED_ENDED`,
  `RELEASED_IDLE`), and hosted mode's hook emits `session_ended {"reason",
  "session_id"}` to the run's room before closing it
  (`engine/hosting/__init__.py`). The page that held the run says "This run
  is open in another window." with **Play here** (`elsewhere`: a new game or
  a load in another window), or "This session was ended. Your run is saved."
  with **Resume** (`ended`, an admin's end; `idle`, the idle sweep), and
  never resumes on its own (that would release the other window, whose own
  resume would release this one). Begin and Load first leave the tab's run
  (`link.leaving`, transition 31), so the event about the run they release is
  ignored there (30), and join their new run (`link.join`, 32), which goes
  live on its own answer whatever the banner said (a join the socket could
  not send is sent on the reconnect). Play here and Resume resume THIS
  tab's save (App's `saveRef`, from `state.saveId`; the shared
  `localStorage` id is only the first load's fallback, since the tab that
  released this one has just written its own there), and pressed while the
  socket is down they connect, check the login and resume on the connect. A
  Begin or Load the server refuses (the save cap, the other window's turn)
  keeps the tab's run (`link.stay`); one lost to a network error keeps the
  drop. Begin or Load during a rejoin stops it, so the old run's miss never
  resumes the old save over the new run. The room's sockets are re-checked
  (`_room_check`) before they hear it. Local mode sets no hook and emits
  nothing. `tests/test_ui_contract.py` now scans `engine/hosting/`
  for socket events (skipping `metrics_emit.py`, whose `emit` is a metric);
  `tests/test_hosting_sessions_ended.py`; transitions 29-32 in
  `ui/tests/connection.test.js`.
- The layout gate (`npm run layout-check --prefix ui`, `ui/tools/layout-check.mjs`, `ui/tools/layout-probe.js`) probes every story at 1366x768, 900x600, 390x844 and 844x390 and fails on:
  - `layout-check.mjs` gates the shelf's panels: each heading must come on
    screen inside the shelf and the column's view (scrolled to if need be;
    `atRest` reports whether it already was, and a needed scroll is
    photographed as `...-shelf.png`; `shelfHeadingVisible` in
    `layout-probe.js`). `probeLayout` fails a roll card whose box meets a chip
    or the compose box, or lies outside the main column. Two tool-only
    overrides, acting on the probe's own browser context and nothing else:
    `--panels '<json>'` answers the story's `ui.panels` (to photograph a panel
    before its story declares it; PNGs and JSON suffixed `-declared`), and
    `--roll <recorded socket fixture>` delivers a recorded `dice_result` over
    the page's own WebSocket, then probes and photographs the card
    (`...-roll.png`).
  - The layout gate also fails a control inside a scroller shorter than the
    control (a crushed scroller scrolls to nothing), and checks that every
    ledger panel's heading scrolls into view (through the Sheet tab where the
    tab bar shows), photographing that tab as `...-sheet.png`. The shelf
    keeps a 44px floor when it holds a panel, so on a landscape phone the
    current move's panel is never crushed to 0.
  - `probeHeader` in the layout gate (`ui/tools/layout-probe.js`, run by
    `layout-check.mjs` at every size): the top bar must not scroll sideways, paint
    past its edge, wrap the place name, the chip or the clock, overlap them, or
    show a ring that is not round; it reports the bar's slack (`gap`) and whether
    the place name is ellipsized.
- Screenshot tooling (spec §11):
  - `scripts/screenshot_runs.py --root <fresh
    dir>` builds every story's README runs at one seed and name with no model:
    each reply is the story's own `entry.fallback_narration`, each move one
    the turn's own intent enum offered (a move it does not offer stops the
    script, naming it), every run saved under that root and listed in
    `runs.json`. It refuses unless `CLOCKWORK_DATA_DIR` names that fresh
    root, and pins its config to `<root>/config/local.yaml`, so
    `config/local.yaml` is never read: the discard model URL with no key, and
    the MCP bridge, ComfyUI, TTS, STT, managed services and live image
    generation off, as the test sandbox holds a child, and the wall-clock
    world tick out of reach. It refuses while `CLOCKWORK_CONFIG` is set, whose
    files would layer above the pin. `--serve <slug> [--port N]` serves the
    story over those saves. `npm run screenshots --prefix ui`
    (`ui/tools/screenshots.mjs`, thirteen captures) photographs them through
    the browser already installed (Chrome by default, `--channel` or
    `--executable-path` for another), on the new devDependency
    `playwright-core` 1.48.2, which ships and downloads no browser. Its two `package.json` keys
    are bundle-neutral to the committed-build guard (`BUNDLE_NEUTRAL`).
  - `scripts/screenshot_runs.py` has an `("offer", action)` step, a run's last:
    the last reply offers the move on every legal target, nothing presses it,
    and the build stops unless every legal target reached the turn's choices.
    The save stands in that state. The capture and the layout gate open a save
    by resuming it, and a resume in an open encounter offers its approaches as
    intent choices, so the approach buttons are pressable on screen.
    The flagship's `encounter` run ends on it, and HUE & CRY has an `encounter`
    run: the panels run's job walked on its first approach until the watch
    takes the thief (at seed 1021, on its eighth stage), which begins the Law's
    `watch_stop`, its approaches offered as `encounter` intents.
  - `screenshot_runs.py`: HUE & CRY's `wanted` run (the Quay names the thief, then
    the Lantern House: the poster's lit bands and the chip beside the longest
    place name) and `held` run (the stamp), each by engine-offered intents only;
    `--serve` refuses a port that already answers (werkzeug's `SO_REUSEADDR` let a
    second server share a Windows port and a stale one answer), notes its own pid
    and creation time in `<root>/serve-<port>.json`, and takes `--exit-with-parent`.

### Changed

- Deck beats take an optional `label:` (at most 120 characters): the
  player's words for a menu beat, beside the narrator's `text`
  (docs/AUTHORING.md, the story template's deck).
- The four plate-heavy README captures are JPEG (quality 85;
  `ui/tools/screenshots.mjs`): the title screen went from 1.06 MB to 153 KB.
- The pace slider's hint says what its sweep table says: at 0.028 the
  median run only just reached SPREADING (S10's hint constant follows).
- The overlays' comments no longer claim the engine resolves their actions:
  barter, item use, crafting, posted work and NEON CITY's paper send typed
  text, which runs no skill (a GOVERNANCE NOT WIRED row; the v0.23.0 and
  v0.25.0 overhauls).
- The choice list fades its bottom edge while rows lie below its fold
  (`data-more`, set by `ChoiceRow`), and on a short viewport a swipe on the
  chips chains to the column (`overscroll-behavior-y: auto` under
  `max-height: 560px`).
- The LM Studio golden's harness input (`tests/llm_golden.py`'s variants and
  scenario layers) is written as `llm:` (spec §1.3): the `legacy` variant
  keeps its name and recordings and now holds the v0.18 block renamed
  (`keep_alive_seconds`). Every recording replays byte for byte.
- Settings in hosted mode (v0.21.0 spec §7): when `GET /api/settings`
  answers `writable: false`, the engine fields are shown read-only, Apply
  and "Reset to defaults" are not offered, and the footnote reads "These are
  set by the operator of this server." (it used to render an empty `<code>`
  where the omitted `config_path` stood). The client preferences stay
  editable. Local mode's success line now names the file the server wrote
  (`config_path`), not a hardcoded `config/local.yaml`.
  `ui/tests/settings.test.jsx`.
- The save browser is per story (spec §8.1, F7): core no longer prints the
  flagship's "the pattern is quiet" on every story's saves. A plugin's new
  optional `saveMeta(save) -> string | null` says a row's own line (the
  flagship's says the pattern; stripped when a plugin is borrowed, like the
  other naming slots, `ui/src/core/story.js`). A save's declared columns
  (`save.values`) are drawn, a public one as "label value", a veiled one as
  "label: band word", never a number. The archetype and the place are named
  (`/api/archetypes`, `/api/codex/places`, read once when the browser opens),
  falling back to the id. `ui/tests/saves.test.jsx`.
- Focus is kept through a turn and restored when it lands (spec §8.2,
  F9): the choice chips, the flagship's and NEON CITY's approach buttons
  and the compose box are `aria-disabled` (the box also `readOnly`) while
  the controls are off, with a press that does nothing, instead of
  `disabled`, which threw a keyboard player's focus to the page at every
  press. When the turn lands its new chips replace the pressed one, and
  focus goes to the first of them if it was in the row (never taken from
  the compose box, a panel or an overlay, nor while the screen is
  blocked). An off control is dimmed through its colour and its contents,
  never `opacity` on itself, so its focus ring keeps its contrast (it
  measured 2.5:1 dimmed); an approach not offered this turn is now dimmed
  too. Send keeps `disabled`. The plugins'
  approaches read the slot's `controlsOff` (`controlsLive`), so they are off
  while the link is down as well as while a turn runs, and so are an
  overlay's act buttons (core hands overlays `busy` from `controlsLive`).
  On a touch screen the compose placeholder drops its key hints ("press /
  … Esc", F10). Settings' read-only engine fields now look it (dimmed,
  `not-allowed`), and a save row says "1 turn", not "1 turns".
- The pace slider holds the value the game ships with. Its row
  (`world.evil_base_rate_per_day`, `engine/api/settings.py`) kept the range
  (max 0.02), marks and hint written for the old 0.006 default when the
  default went to 0.028 (measured with `scripts/simulate.py` when it was
  set): the thumb sat pinned at its end and a touch wrote 0.02. The range
  is 0.001-0.05, the marks are the measured rates (0.006 Dormant, 0.020
  Stirring, 0.028 Spreading: where the median 200-turn run ended) and the
  hint states only that measurement (it claimed day counts nothing
  measured). The balance constant is unchanged. A configured value outside
  a numeric row's range widens that row's view (`_fit_range`). The
  local-mode golden's `settings.json` moves under S10.
  `tests/test_settings_pace.py`.
- Contrast is measured (spec §8.3, `ui/tests/contrast.test.js`): every
  text pair core draws, in every theme and every flagship phase and NEON
  CITY district, is held to WCAG 2.1 (4.5:1, 3:1 for the panel marks and
  the focus ring on the scene; the chip's lifted face runs `color-mix`,
  mixed premultiplied as CSS does),
  resolving `var()` chains and `color-mix()` as the files hold them. Three
  tokens were lifted, each recorded in its story's CHANGELOG: the engine
  skin's `--text-danger` (#c46a5c, 4.48:1 on the card, to #c56a5c), THE
  LONG CON's `--text-danger` (#b6564a, 3.56:1, to #d16355) and the
  flagship's consuming-phase `--accent-brass` (#5a6f3a, 2.90:1 as a panel
  mark, to #5c723b). Core's own tokens pass unchanged.
- A panel's quieter text reads a new core token, `--panel-muted` (derived
  from `--text-muted`, so every theme that sets no panel tokens draws as
  before), and the casing board's house name reads `--panel-ink` and its
  "empty now" `--panel-mark`: they read the scene's `--text-*` tokens, which
  on a parchment panel (HUE & CRY's) measured about 2:1 and left the casing
  board's house names nearly invisible. The contrast test holds
  `--panel-muted` on `--panel-paper` to 4.5:1, and a test fails any core
  rule on panel paper that colours its text with a `--text-*` token.
  Focus inside a panel reads `--panel-focus` (derived from `--focus-ring`):
  core's ring measured 2.04:1 on that parchment, and the contrast test now
  holds `--panel-focus` on `--panel-paper` to 3:1 in every theme. A panel's
  row rules read `--panel-rule` (derived from `--line-soft`).

### Removed

- **The `lmstudio:` and `stack.services.lmstudio` config aliases** (read as
  `llm:` and `stack.services.llm`, with a WARNING, since v0.19.0;
  `engine/config.py`). A `lmstudio.*` key read is no longer answered from
  `llm.*`.
- **The `paths.saves` config alias** (read as the exact local save base,
  with a WARNING and a doctor `legacy paths.saves` WARN row, in v0.20.x;
  `engine/persistence/storage.py`). A story manifest's `paths.saves` is
  still ignored with an advisory, as since v0.20.0.
- **The `engine.lmstudio` package**, the shim that aliased each old module
  path to its `engine.llm` module since v0.19.0. Import `engine.llm`.

### Upgrading

An operator layer -- `config/local.yaml`, `config/<CLOCKWORK_ENV>.yaml`, a
`CLOCKWORK_CONFIG` file, or hosted mode's admin layer -- that still holds one
of these keys is now **refused at config load** (`LegacyConfigError`), with a
one-line message naming the file, the old key and the fix:

- `lmstudio:` -- the block was renamed `llm:` in v0.19.0: rename the block;
  `ttl_seconds` inside it is now `keep_alive_seconds`.
- `stack.services.lmstudio` -- renamed `stack.services.llm` in v0.19.0:
  rename it.
- `paths.saves` -- saves live under `storage.root` as `<root>/saves`: set
  `storage.root` (or `CLOCKWORK_DATA_DIR`) to the folder that holds your
  `saves` folder, or move the saves there.

`launcher.py` prints the message and exits 2; `scripts/doctor.py` reports a
`Config` FAIL row per key (`legacy lmstudio`, `legacy stack.services.lmstudio`,
`legacy paths.saves`) and still runs to the end; the hosted supervisor refuses
to start (exit 1); and the test suite stops at collection (exit 2) with the same
message. Every finding of every layer read is reported at once.

### Fixed

- The hosted test files could hang the suite on Windows: the supervisor's
  bus (`engine/hosting/bus.py`) made its selector's wake pair with
  `socket.socketpair()`, which Windows emulates over loopback TCP and waits
  for in `accept()` with no bound. On the owner's workstation a loopback
  connect sometimes never reaches its listener (13 of 3000 in a plain loop,
  measured; many more 1-16 s late), so a `BusServer()` waited forever. It
  uses `bus.wake_pair()` now: each attempt bounded (`WAKE_PAIR_SECONDS`,
  `WAKE_PAIR_ATTEMPTS`), only its own peer accepted, an `OSError` when none
  arrives; POSIX keeps the AF_UNIX `socketpair()`. The test sockets that
  accepted or read with no bound (`test_hosting_limits.py`'s listeners, a
  child's first line in `test_hosting_accounts.py`) are bounded too.
  `test_hosting_bus.py`'s canary fails, rather than hangs, with the stdlib
  call put back.
- The whole client was unmounted and mounted again on every render of
  `App` for a story with no `Wrap` (every story but the Garden): the
  default `Wrap` was an arrow made inside `App`, so each render handed
  React a new component type. The pressed chip lost its focus as the turn
  began, and the compose box lost its typed text at any socket event. It
  is one module-level component now (`ui/src/core/App.jsx::PassThrough`).
  An open overlay (the pack, the journal, the notice board) now keeps its
  tab and contents through a turn instead of re-fetching at every render.
  Found by a browser focus check; `ui/tests/connection.test.js` ("the
  pressed chip keeps focus through the turn, in the whole App") failed
  before it.
- A save resumed while an encounter is open offered no approach: the
  resumed frame was always take stock, two roads (refused while the scene
  is open) and wait, so every approach read "not offered this turn" until
  an ordinary turn passed. While a scene owns the turn (an encounter, a
  dealt card, a set-piece, a job) or the watch holds the player,
  `default_state.resume_opening` now offers exactly the legal intents
  (`intents.legal_intents`, the turn builder's own source): an open
  encounter's approaches come back as `encounter` choices in their authored
  words, a job keeps `abort`, and a save reloaded in a cell offers `serve`
  (and `pay_fine` when the purse covers it) where it offered two roads the
  cell refuses. A verb with no target is one choice, worded as every chip
  words it (`describe_intent`); a puzzle step, whose answer is typed,
  offers none.
- No raw engine id reaches a choice. `intents.describe_intent` worded a verb
  with no target by its id, so a turn's chip -- and the resumed frame --
  read "abort", "serve" or "pay_fine"; such verbs are now worded from one
  engine table, `intents.ENGINE_CHOICE_WORDS` ("Abandon the job", "Serve
  your time", "Pay the fine"), which also holds the resume's "Take stock of
  where you are" and "Wait, and listen". And `intents._set_piece` read a
  piece-level `title` the challenge files never carry, so a set-piece was
  labelled by its id ("lantern_house_break"); it now reads the authored
  title on the piece's `challenge:` ("The Ring on the Nail"). `tests/test_resume_open_encounter.py`: every shipped
  encounter of every story that has any, and one resume per gate (job,
  card, set-piece, encounter, custody). The local-mode golden's
  HUE & CRY resume, recorded during an open `watch_stop`, moves under S9
  (spec §1.2): its two roads become the four approaches.
- Rule 1: an agent's choice could push the narrator's intent-bearing choice
  out of the list. `pipeline.merge_choices` always gave the agent's
  reserved slot the narrator's last choice, and an agent choice (which can
  carry no intent) offering the "fight" approach's own words displaced the
  narrator's `encounter -> fight` -- the chip stayed and ran nothing. Now an
  agent choice never displaces one that carries an intent: it is dropped
  when its words duplicate a narrator choice, or near-duplicate an
  intent-bearing one (its words inside that choice's; that choice's inside
  its own with at most one word added; or its words exactly the intent
  target's), and the reserved slot comes from the last intent-less narrator
  choice; a list whose every choice carries an intent takes no agent choice.
  A companion's warning that names the action ("Not that door.", "Talk to
  the guard" beside "Talk") is not a duplicate and survives.
  `tests/test_agent_pipeline.py`.
- Rule 1: the flagship's and NEON CITY's encounter approach buttons resolved
  nothing. They sent the approach's text as typed text (`onCustom`), and typed
  text carries no intent (`default_state.resolve_player_intent`), so the
  engine ran no `encounter_approach` before narration; the approach happened
  only if the model reached for it some other way. Each button now presses
  the narrator's choice whose intent is `{action: "encounter", target: <the
  approach>}` (`onChoose`), so the engine resolves it first and the turn's
  receipt shows `encounter_approach`; an approach the narrator did not offer
  this turn reads "not offered this turn" and cannot be pressed. Their
  `hideChoices` hides only those matched choices, where it hid every choice
  while an encounter had approaches. `tests/test_ui_contract.py` now bans,
  outside comments, any `onCustom` under `ui/src/stories/` and
  `ui/src/core/panels/` (an allowlist names any line a real free-text
  feature needs; none does), and any `player_choice`, `custom_text` or
  `.emit(` outside `core/App.jsx` and `core/socket.js`.
- The shelf's grid track is `auto`, not `minmax(0, auto)`: the fixed 0 base
  ignored the shelf's 44px floor, so on a landscape phone (844x390) the track
  was crushed to 0 and the job panel's heading painted over the choices (the
  layout gate caught it). With an `auto` base the column scrolls instead.
  The flagship's two encounter templates take the same `auto` (no visible
  change: its shelf is empty).
- A choice chip's hint keeps only the cost when the place's own name holds a
  comma: `default_state._trim_echo` took the name to end at the FIRST comma,
  so THE LONG CON's road to "Vance & Vance, Investigations" read
  "-> Investigations, 1h" instead of "-> 1h". The name is now the longest
  comma-bounded head the choice text says (`tests/test_travel_hint_comma.py`,
  every story's travel labels).
- The play screen's main column is a grid of NAMED areas (stage, frame, log,
  think, shelf, choices, compose), each in a fixed wrapper, not rows handed to
  its first two children whatever they were. On the engine's skin the log had
  taken the picture's row and an optional panel the log's, so HUE & CRY's
  casing board could land in a fixed 7rem row and paint over the choices; it
  now sits in the shelf, capped (`--shelf-max`: 32vh, 16vh under 900px) and
  scrolling inside itself. A live deck's or challenge's line has its own row
  instead of taking the log's. The choice list's cap is a token
  (`--choices-max`: 34vh, 26vh under 900px). Empty areas cost nothing
  (`row-gap: 0`, a margin only between non-empty areas), and the choice list
  keeps its one-chip floor, so on a short screen the column scrolls rather
  than the chips painting over the compose box. The flagship's narrow
  encounter still grows the column instead of being clipped, so its
  approaches stay reachable. Checked in a browser on every story at 1366x768,
  900x600, 390x844 and 844x390, including a flagship encounter, with the new
  gate (`npm run layout-check --prefix ui`, `ui/tools/layout-check.mjs`),
  and again with the casing board in the ledger region. A live negotiation
  is still unchecked in a browser: no model was reached.
- The suite no longer rewrites the owner's `data/media/images/` (test only,
  no engine change: `storage.image_dir()` reads the root on every call). A
  module-scoped fixture is set up before the per-test `CLOCKWORK_DATA_DIR`
  redirect, and ran with no storage root of its own: HUE & CRY's
  `measured_law` built twenty sessions on the real root, and each opening's
  procedural scene image rewrote `tallow_docks`'s SVG, seen only by the
  session-end snapshot. `pytest_configure` now sets `CLOCKWORK_DATA_DIR` for
  the whole session to the sandbox layer's root; the audit hook watches the
  real root's `media/` too; a write it records outside any test fails the
  next test's setup (or the session) instead of being cleared unseen; and a
  test's `from tests.conftest import` no longer clears the environment again
  (`tests/conftest.py`, `tests/test_persistence.py`).
- A resumed run's "PREVIOUSLY" recap no longer repeats itself or prints
  location ids. With no summarizer model the running summary was folded by
  `summarizer._fallback_summary` as "On day 1 at tallow_docks, <the turn's
  first sentence>." once per evicted turn, so a run whose turns opened on the
  same ambient line (every fallback-narrated turn) recapped that line once per
  turn, under the raw id. An entry now reads "On day 1, at The Lantern House:
  <sentence>." in the story's own place name; a sentence already summarised
  moves to its newest entry instead of being added again; only the newest six
  entries are kept (`MAX_RECAP_ENTRIES`), and the word cap drops whole
  entries, oldest first, never half of one. Only a candidate naming a place
  of the story (a known name, or for the old form a known id or snake_case
  token) is read as an entry, so a model-written summary saying "On day 2 at
  dawn, ..." is kept byte for byte. The recap shows the summary through
  `summarizer.tidy_summary`, which repairs a pre-fix save's summary on load,
  and its heading reads "PREVIOUSLY:" so it no longer runs into the text when
  the client collapses the newline (`tests/test_resume_recap.py`, every story).
- A card beat's author notes no longer reach the player. A beat's `text` is
  the narrator's direction and the intent enum's label, and it was also the
  chip on a resumed card and the hint under every card chip ("Sets
  `resisted_call`, which is the only thing..."): 41 menu beats carried
  such notes. The player now reads the beat's new `label:` key, else the
  first sentence of its text with code spans removed
  (`director.player_label`, `intents.player_label`); the narrator's prompt
  and the enum keep the full text. A menu beat whose text holds a note and
  no `label:` draws a validator advisory (`validate_content.py`,
  `doctor.py`); the Wicked Garden's and Dev Story's such beats carry labels
  (`tests/test_player_labels.py`, every story's decks).
- A dealt card's header shows the card's title, not the deck id ("day 00
  prologue"); a challenge without a title shows no id. The client's scene
  block is now the deck id, cursor, count and the card's title: the dealt
  hand's card ids (a beat's or an outcome's name, in the Garden and HUE &
  CRY) no longer reach the browser, where a hosted player could read the
  cards to come.
- A resume in a cell offers the beds by their story labels ("A pallet at Old
  Nance's", "The plank bench in the cells"), not "sleep flophouse"; the
  hint under a narrated rest chip reads the same label.
- "Try again" after a server restart no longer re-sends a choice the resumed
  frame does not hold. The engine ran no mechanic for it and narrated "The
  player chooses option 3" -- a move nobody made. The server now refuses a
  choice id the frame does not offer, before any turn runs (HTTP 409, or a
  `turn_error` with `busy: false` and `stale_choice`); the client re-offers
  the dropped move only when the frame still holds its intent (matched by
  intent, under the frame's own id) and otherwise says the move is no longer
  on offer and focuses the choices (`tests/test_stale_choice.py`,
  `ui/tests/store.test.js`).
- The resume recap no longer repeats the narration printed under it (an
  entry the narration holds is left out), and a summary's sentence is no
  longer cut at "Dr." or "1.5".
- Places, speakers and degrees are named, not id'd: the Wicked Garden's and
  NEON CITY's plate captions, the flagship's scene caption, alt text and
  sheet ("Place"), the flagship's notice board (posted elsewhere), an
  epilogue echo's speaker (the engine's new `speaker_name`) and the roll
  card's degree ("Critical success", not "crit success").
- The empty left column is gone: a story with no companion column (HUE &
  CRY, Dev Story, THE LONG CON, NEON CITY) gives its ~270px back to the play
  column at desktop widths (`data-aside="off"` was set and read by nothing).
- The narration log keeps three lines on a short window. Under 820px tall
  its floor is 8rem (its padding 12px), the job panel starts collapsed, and
  beside the people strip the shelf's cap is 20vh; under 640px tall the
  scene plate gives way to the strip. Measured on HUE & CRY with the strip
  and a job: 1366x768, the log 100px -> 163px; 900x600, the log 116px and
  both rows of choices shown (one before). The layout gate fails a log under
  its floor (`logFloor`) and prints `logStarved` and `choicesHidden`
  advisories.
- The phone's Scene/Sheet tab labels were painted under the scene's
  atmosphere layer and read dim; the tab bar is lifted above it.
- The flagship's Begin button is on screen at 1366x768 and 1024x768 (it sat
  43px below the fold): the start card tightens under 820px tall, and the
  gate checks every story's start screen at 1366x768.
- The archetype descriptions on the start screen wrap inside the card. Under
  820px tall they were set to one line, and the fieldset grew to that line
  (a fieldset's minimum width is its min-content), so on every story but the
  flagship the archetypes ran off the card and the window at 1366x768 and
  900x600 (HUE & CRY's were 1048px wide in a 518px card). The fieldset may
  now shrink (`min-inline-size: 0`) and the descriptions wrap; NEON CITY
  widens its own card on a short, wide window to keep "Take the shard" on
  screen. The layout gate checks every start screen at 1366x768, 900x600
  and 390x844: nothing past the window's sides or the card's, nothing cut
  by a clip.
- On a portrait phone (390x844) with the people strip and a job, the log
  had 138px -- three lines under a first one cut at its top -- while the
  stage took 6fr (plate 166px, strip 50px), and the strip's third card was
  cut at its edge. Under 600px wide, with the strip in the stage, the split
  is 4fr/6fr (the log 201px, four whole lines; the plate on its 12vh
  floor), and the strip's cards are each half its width and snap, two
  whole cards in view and the rest a swipe away. The layout gate fails a
  log showing under three whole lines, or a first line cut over three or
  fewer (`logLines`), and a people strip past the window or cutting a card
  (`people`). The README's `neon-city-title.png` and `hue-and-cry-phone.png`
  are retaken.
- Smaller client fixes: a casing row opens when its house empties later, and
  an opened row with nothing learned says so; the negotiation toggle names
  its body (`aria-controls`); focus stays on a chip that survived its turn;
  this tab's own missed join is forgotten, so a later reconnect does not
  resume the old save; a Begin or Load whose request never reached the
  server keeps this tab's run; two same-named traders' tabs are numbered,
  and a vendor opening a sentence is capitalised.
- Test-suite health: a `--basetemp` under the real storage root is a usage
  error; the drain-refusal admin test passes run alone; the panel registry
  is read without its comments; each screenshot run is checked for its
  archetype, and the exit-with-parent test no longer races its stand-in.

### Security

- The codex no longer identifies people the player has not met (hosted
  mode serves it to every account). `GET /api/codex/souls` sent every
  soul's NPC id -- the flagship's ids are names (`npc_maris`), HUE & CRY's
  lay out each household -- and, with no session, called every canon NPC
  met (name, traits, portrait); its role was ungated. Now an unmet soul's
  `id` is an opaque per-response key (`s0`...), nobody is met without a
  run, and the role passes the awareness spoiler gate. `GET
  /api/codex/things`' `from` named every vendor from its id ("Maris"); an
  unmet vendor is now "the <role>". The local-mode golden sanctions it
  (S7).
- The same rule (one helper, `known_as`) now names vendors everywhere else
  a route did: the map's vendor points (`/api/codex/places`, a full name at
  every place), the pack's `vendor` (`/api/items`, the title-cased id) and
  the barter screen (`/api/trade`), whose unmet vendor gets an opaque
  `npc_id` (`v0`...), "the <role>" and `known: false` -- standing at a
  counter is not meeting, as the ledger meets the people present only when
  a turn ends. The local-mode golden sanctions it (S8).
- No authored activity names its own person (the people strip shows a
  stranger's activity): NEON CITY's Frankie and Rho lines are rewritten,
  and `tests/test_activity_names_nobody.py` holds every story's schedule
  and every generated household's routine to it, with a short justified
  allowlist (HUE & CRY's shop signs).

## [0.20.2] — 2026-10-06

**A test that read gunicorn's refused respawn as the restarted worker
(test only, no engine change).**
`tests/test_admin_model.py::test_a_worker_restarted_for_another_reason_during_the_drain_boots_under_the_old_file`
failed on Linux CI every run ("its llm report", last: None) and passed on
Windows. Under gunicorn the kill ends gunicorn's WORKER; its master forks a
replacement at once, which writes its probe identity, has its reused bus
token refused (single-use tokens) and halts the master, exactly as
docs/HOSTING.md § Restarts under gunicorn describes; the supervisor then
restarts the story with a fresh token, and that worker booted under the old
file within about two seconds (reproduced in `python:3.11-slim-bookworm`
under gunicorn 23.0.0). The test waited for the llm report of the FIRST new
identity, the refused respawn, which never builds. It now waits for the
newest identity since the kill to have built. The production path was right.

## [0.20.1] — 2026-10-06

**A pasted random hex cookie key is accepted.** v0.20.0's first CI run
refused its own throwaway key: `hosting.secret_key` had to use at least 16
different characters, and a random 64-digit hex key (`openssl rand -hex 32`)
misses one of the sixteen digits about one time in four, so the image job's
container stopped at startup ("uses only 15 different characters"). An
operator pasting that common command hit the same refusal at random. Now a
hex key of 64 digits or more needs 10 different characters, every other key
still 16, and any configured key that is one shorter pattern repeated
(`"0123456789abcdef" * 4`, which the old count let through) is refused
(`engine/hosting/config.py::check_secret_key`, `tests/test_hosting_config.py`).
20,000 keys from `secrets.token_hex(32)` all pass. docs/HOSTING.md states the
rule.

**CI's first run, otherwise.** The client job passed on Node 24 and the
`v7` actions exist. The suite ran in 40 minutes on `ubuntu-latest`: 5790
passed, 22 skipped and one failed, a timing margin. In
`tests/test_admin_model.py` a worker killed during a model apply's drain
must restart and report its boot inside that drain, and the module's 15 s
drain was too short on the two-vCPU runner; it is 45 s now (one refused-drain
test waits it out, about 30 s longer).

## [0.20.0] — 2026-10-06

**Linux, and a hosted mode**, the second of the two platform releases before
v1.0.0. **Linux is a first-class platform**: every script has a PowerShell
and a POSIX way in (`scripts/start.sh` beside `start.ps1`), every path the
engine and the stories name is checked for case and separators on every
platform, one `constraints.txt` pins the versions the suite was proven green
on, and the suite runs green in a pinned `python:3.11-slim-bookworm`
container. **Hosted mode** (`hosting.enabled`, off by default and then never
imported) turns the game into a small group's server: operator-made
accounts and a signed-cookie login on every route and socket event; every
run and save owned by one account; one live run per player; one model
server shared fairly through one queue for every story, a turn admitted
before any mechanic runs; limits on actions, input and connections; a
**supervisor** running a worker process per story behind one **front door**
(one port, one login, a story picker, HTTP proxied and the game's WebSocket
relayed); gunicorn on Linux; an **admin panel** (users, sessions, saves,
stories, the model server's settings, the queue, metrics, errors) whose
every change is written first to an **audit log**, and which shows how the
service runs and nothing that was played; and a **Docker image** with a
Compose file. **vLLM** was run live (0.31.0, its Docker image, on an RTX
2060) and its provider cells verified. Local play changes in two ways only,
each pinned by a golden recorded on v0.19.0 code: **the game binds
`127.0.0.1`** (LAN play is one line of `config/local.yaml`), and
`paths.saves` leaves the story manifests (the engine owns where saves go,
and they still land where they did). The design survey's defects are fixed,
each with a test that fails on v0.19.0: a save id was a path (a `DELETE`
could unlink files anywhere the process could write), a socket joined a
room before its session was found, the Host header and cross-site writes
went unchecked, and module state raced between sessions in one process.
**Deprecated, removed in v0.21.0:** `paths.saves` in `config/local.yaml` or a
`CLOCKWORK_CONFIG` file (read, with a WARNING), alongside v0.19.0's
`lmstudio:` config alias and `engine.lmstudio` shim. Each story's only
change is the `saves:` line leaving its `game.yaml`.

### Added

- **The local-mode golden** (`tests/test_local_mode_golden.py`, recorded once by `tests/local_golden.py` on untouched v0.19.0 code into `tests/fixtures/local_mode/`): everything a local player's process shows -- the URL map, request hooks, Socket.IO handlers and bind, the Flask and Socket.IO config surface and response headers, `GET /`, the flagship and HUE & CRY played at a fixed seed with a scripted model over HTTP and Socket.IO (turns, joins, saves, resume, the story routes, voice), a streamed socket turn per story, the saves written and where, the catalogue, settings, art and media routes, and `launcher.py`'s `--check` and bare runs. It allows exactly two sanctioned differences (the bind, and `"saves"` leaving the games payloads), each asserted to apply; v0.19.0's LM Studio golden is unchanged. `test_local_mode_never_imports_hosting` builds the app and plays a turn in a fresh interpreter.
- **Linux as a first-class platform** (AGENTS.md rule 11, now "Platform-neutral, server-agnostic"). **`scripts/start.sh`** (`100755`, LF by `.gitattributes`) is `start.ps1`'s POSIX twin: it builds `.venv` with `python3.11`, or a `python3` 3.11 or newer, installs under `constraints.txt`, runs the suite and prints the same next steps (`tests/test_start_scripts.py` holds the two to the same commands); a venv creation that fails (Debian and Ubuntu without `python3.X-venv`) removes its half-made `.venv` and names the apt package, and an existing `.venv` that does not run, is older than 3.11, has no pip, or is a dangling symlink is refused with the reason and never deleted. README's Getting started, docs/AUTHORING.md, every story README and the usage docstrings of five scripts give the POSIX spelling beside the PowerShell one. **Case and separators are checked on every platform** (`tests/test_portable_paths.py`): every manifest `paths:` value, every file-naming string in a story's YAML, every relative path in `config/default.yaml` and every `games/...` file a literal in `engine/`, `scripts/` or `launcher.py` names holds no `\` and no drive letter, and each component matches its directory entry exactly; no two tracked files differ only by case. **The doctor's `platform` row**: the system and release (Windows 11 by its build) and whether the filesystem under the checkout is case-sensitive, probed in a temporary directory (under the storage root when the checkout is read-only). **The suite on Linux**: in `python:3.11-slim-bookworm`, pinned by digest, on a clone in a container volume, installed with `-c constraints.txt`: 4641 passed, 8 skipped, no failures, and no Linux-only fix needed. The client built in `node:20-bookworm-slim` matched the committed `dist` byte for byte but for `index.html`'s line endings; `.gitattributes` now keeps `ui/index.html` and the built copy LF, and `dist` was rebuilt (line endings only; no `ui/src` change). New **docs/HOSTING.md** § Linux: the start script, each optional service there, and the container recipe. Linux is what was run; other POSIX systems, macOS included, should work but are untested.
- **`constraints.txt`: one set of versions everywhere** (spec §3.10). `requirements.txt` keeps its ranges; `constraints.txt` pins what the suite was proven green on (the owner's Windows `.venv`, plus keyring's Linux backend, the optional `faster-whisper` tree and `gunicorn==23.0.0` from the Linux container), leaves out installer tooling and a stale `fastmcp-slim` record, and every install path uses `-r requirements.txt -c constraints.txt`. `tests/test_constraints.py` holds every requirement to one pin and the installed version to it. **Pillow is declared** (`pillow>=12.0`, pinned 12.3.0): the art tools and three tests import it, and a clean install failed them. **`requirements-server.txt`** (and `pyproject.toml`'s `server` extra): the core plus `gunicorn>=23`, without `faster-whisper`, `fastmcp` or the test runner.
- **CI** (`.github/workflows/ci.yml`, spec §3.8): on pushes to `main` and `release/**` and on pull requests, `ubuntu-latest`, no secrets, no model server; a newer push cancels the run in progress. `suite`: Python 3.11, `requirements.txt` and `requirements-server.txt` under `constraints.txt` (so the hosted tests run under gunicorn), full history, `pytest tests -q`, 150 minutes. `client`: Node 24, `npm ci`, `npm test`, `npm run build`, then `git diff --exit-code` on the committed `dist`. `image`: build the Docker image, run it with a cookie key made on the runner, `GET /api/health`, and stop it (exit 0, "Shut down", nothing terminated or killed); never pushed. The workflow runs only once pushed; `tests/test_ci_workflow.py` holds its shape until then.
- **`CLOCKWORK_CONFIG`: config files outside the repo** (`engine/config.py`): one or more YAML files, joined by `os.pathsep`, merged left to right after `config/local.yaml` (and the admin layer, below) and before the game overlay. A named file that is missing, unreadable, does not parse or is not a mapping stops `get_config` naming the path (and, for a parse error, only its line and column). `external_config_keys()` lists the keys they set; `POST /api/settings` answers `"shadowed": [...]` when a key it just wrote is one of them; the doctor gains a `CLOCKWORK_CONFIG` row per file, keys only.
- **One storage root** (`engine/persistence/storage.py`, `config/default.yaml`'s `storage:` block): `CLOCKWORK_DATA_DIR`, else `storage.root` (default `data`), a relative value taken against the repository, never the working directory. Saves live in `<root>/saves/<slug>/`, generated images in `<root>/media/images/`, narration audio in `<root>/media/tts/`, and hosted mode's files in `<root>/hosting/` and `<root>/users/<id>/saves/<slug>/`. With the default every local path is v0.19.0's, so existing runs load with no action; until now saves and media were relative to the working directory, so `python /path/to/launcher.py` started elsewhere wrote saves there and served media that did not exist. The old `MEDIA_DIR`, `IMAGE_DIR` and `AUDIO_DIR` constants are deleted, not aliased. The doctor gains a `storage` row (the root, and whether it is writable).
- **A session carries its save store** (spec §4.4): `GameSession.owner` (`""` locally) and `GameSession.saves`, resolved at create or resume and used by the autosave, `SessionStore.create`/`resume` and the four save routes; `saves.save_store_for(owner, slug)` caches one store per pair. One index lock per save folder (`saves.index_lock_for`, keyed by the resolved, case-folded path), so a store a config reset dropped and its replacement never race one `index.json`.
- **The test guards hold across processes** (spec §3.5). Every guard in `tests/conftest.py` was a monkeypatch, which a child process does not inherit, so a test that ran a script started a process that read the owner's `config/local.yaml`, could dial the owner's model server and could write LM Studio's `mcp.json`. Now the suite writes a **sandbox config layer** into its temp root (the model server on the discard port, `llm.mcp` off, `storage.root` in the temp root, no managed service) and puts the **`CLOCKWORK_TEST_SANDBOX` marker** in its own environment before any engine import, so every child inherits it however it is started; a `subprocess.Popen` wrapper re-injects it whatever `env=` says and ends each child's `CLOCKWORK_CONFIG` with the layer. In a child, `get_config` never reads `config/local.yaml`, merges the layer last, forces every service off and the model server to the discard port (unless a test registered a loopback stub, `sandbox_model_stub`), and has no API key but the layer's own. A marker the suite did not set stops the suite at import and is a FAIL in the doctor and `launcher.py --check`. An in-process audit hook refuses a write to the real `config/local.yaml`, and a **session snapshot** of the owner's storage, `local.yaml` and every `mcp.json*` is compared at session end. `tests/test_subprocess_sandbox.py` starts a probe child by every route, and an AST scan keeps the other process-starting routes out of first-party code. **The network guard is default-deny** (`_no_live_model_calls`): a test reaches only loopback and AF_UNIX, resolves no outside name, and reaches no model-server port but a registered stub, unless `@pytest.mark.live`.
- **Many sessions, one process: the module-state inventory and one lock order** (spec §5.1-§5.2). `tests/fixtures/module_state.yaml` classifies every module-level global and class instance, class-level container, `lru_cache` and thread, timer or pool site in `engine/` under one of eight verdicts, and `tests/test_module_state_inventory.py` fails on one it does not list. **`engine/locks.py`** gives every named lock a place in one total order (warming's lock first, the config lock innermost), `tests/lock_order.py` fails any test that takes one out of order, per-object leaf locks take nothing under them, and every module lock is renewed in a forked child. **`engine/games/caches.py::warm_all_caches()`** runs every loader its `WARMERS` table registers, the grammar first, so a process serving many sessions has no cache left for two first readers to build; hosted startup calls it. Every loader of a cache a config reset nulls reads it once into a local and returns the local (`tests/test_cache_reset_race.py`). The races this found are under Fixed.
- **Hosted mode: accounts and the login** (spec §6.1-§6.3, §6.9; docs/HOSTING.md § Accounts). `hosting.enabled` (default **false**; local mode never imports `engine/hosting/`) and the `hosting:` block, a **closed schema** (`engine/hosting/config.py`: unknown keys, wrong types and out-of-range values refused at startup naming the key, and its keys and comments scanned for rule 12's words). **Accounts** are the operator's: `scripts/users.py` (`add [--admin]`, `passwd`, `disable`, `enable`, `admin <name> on|off`, `list`, `remove [--purge]`, `adopt [--game]`; passwords by `getpass`, never argv or the environment) over `<root>/hosting/users.json`, whose one writer (`engine/hosting/accounts.py`) mints ids with `secrets`, hashes with Werkzeug's scrypt, bumps an account's epoch on a password change, disable, reset or role change, refuses a row whose id is not an account id, keeps no backup of retired hashes, makes its folder 0700 and files 0600 on POSIX, and does every write as a read-modify-write under an operating-system lock; `adopt` moves the local runs into an account (a rename, or across volumes a verified copy, leaving exactly one complete copy whatever fails). **The login** is Flask's signed cookie `clockwork_session` (`HttpOnly`, `SameSite=Lax`, `Secure` per `hosting.cookie_secure`, `hosting.session_days`), keyed by `hosting.secret_key` (32+ characters, 16+ different) or a key generated once (0600) and shared by every process on the root; `/login`, `/logout` and `/account` are plain server-rendered pages. A wrong name, a wrong password and a disabled account fail identically, with the same scrypt work; logins are limited per address (an IPv6 /64 as one), per (address, name) at half that, and across failing addresses together, and at most `max_concurrent_logins` scrypt checks run at once; forms carry CSRF tokens (a stateless HMAC of `uid|epoch` when logged in, so a password change retires them all); a state-changing request from another origin is refused. **The gate** (`engine/hosting/gate.py`): one `before_request`, registered before any route, so everything but `/api/health`, `/login`, `/logout` and `/static/*` needs a live account, re-read every request (`tests/test_hosting_gate.py` walks every rule and method). **The socket door**: every handler is registered through `FlaskScene.on(event)` (in local mode `socketio.on` itself), which hosted wraps in the socket guard (`engine/hosting/sockets.py`): no connect without a live account, the account re-read on every event, a revoked login's sockets disconnected at once (in this process by the accounts store's revocation listener, and for another process's change by a check of a room's sockets before each emit to it); `tests/test_hosting_sockets.py` asserts every event is guarded.
- **Hosted mode: ownership and errors** (spec §6.4, §6.6; docs/HOSTING.md § Ownership and errors). The owner is a `ContextVar` (`engine/session/store.py::current_owner`) set from the cookie, never the body; every door that names a session or a save -- the game, save, voice and story routes, `join_session`, `player_choice` and `resume` -- answers another account's id byte for byte as a nonexistent one, an unset owner is refused, and each account's saves are its own store. Two players' interleaved turns on two threads each equal their solo run (`tests/test_hosting_crosstalk.py`). A player sees "The turn could not be completed (ref `<8 hex>`)" and likewise generic text with a reference for any failure, the exception logged under it (`engine/hosting/errors.py`); `GET /api/settings` drops `config_path`. `tests/test_hosting_secrets.py` crawls every rule, method and socket event, healthy and failing, through the front door and with an admin's login, and finds no key, password, hash, token, server address, path or exception class in any body.
- **Hosted mode: one live run per player, and one model server shared fairly** (spec §5.3-§5.4, §6.5; docs/HOSTING.md § One live run per player, § Sharing the model server). **FIFO lanes** (`engine/llm/gate.py::FifoSemaphore`) wait `hosting.queue_wait_seconds` (600). **A turn is admitted before anything runs**: `run_guarded` takes a narration ticket before `run_turn`, so a busy server refuses the turn untouched -- 409 or the socket's `turn_error` with `busy: true`, "The storyteller is busy with other players. Try again in a moment." -- where it used to narrate stock prose over a turn whose mechanics had run and autosaved; every narration call inside an admitted turn re-enters its ticket (carried into the planner threads), and a utility call waits only `hosting.utility_wait_seconds` (5) before it is skipped and degrades as any utility failure does. **`hosting.turn_deadline_seconds`** (900) bounds every admitted turn: past it no model call starts and a call in flight is cut (`engine/llm/client.py::cut_at_deadline`, bound to the connection its stream started on), so a slow model ends the turn through the fallback narration and frees its ticket. **One live run per account**: a new game or a resume releases the account's other run, refused with 409 "A turn is still running in your other window." while that run's turn holds its lock, so the old engine never autosaves over the new one. **The idle sweep is on** in hosted mode, run on a disconnect and on `require` at most once a minute, never evicting a running turn.
- **Hosted mode: limits** (spec §6.5; docs/HOSTING.md § Limits; `engine/hosting/limits.py`). An actions bucket per account (`rate_limits.actions_per_minute`, 12) over new game, choice, resume, save and transcribe, a rest counted like any choice (rule 6); every text a client sends held to `hosting.max_input_chars` (1000) and a player name to 40, refused and never cut (a length and nothing else, rule 12); `hosting.max_upload_mb` (16, 413 past it); the socket's 64 KiB message cap; `hosting.max_saves_per_story` (50), whose count and write are one step under the folder's lock; a request that may run a turn has its whole body read within `hosting.body_read_seconds` (30, 408 past it; under gunicorn a timer shuts the read side) before it asks for a turn slot, and a chunked body is refused 411; at most `hosting.threads - 4` HTTP turns in flight per process and one per account (429), so logins, pages and polling always have threads; at the front door, relayed WebSockets, long polls and HTTP turn slots share those same `threads - 4` long holds (503 past them), and `hosting.max_connections_per_account` (4) bounds one account's open game connections at the front door and each worker.
- **Hosted mode: the supervisor and the bus** (spec §14.1-§14.3, §6.9; docs/HOSTING.md § Orchestration). **`python -m engine.hosting.supervisor`** serves no HTTP and runs no turn: it checks `hosting.enabled`, `hosting.stories` (each slug installed and valid) and the startup refusals before any child starts, then starts one worker per story and the front door after them, each from `sys.executable` in a process group of its own. **Health**: every `health_interval_seconds` a bus `health` and a `GET /api/health`; failed bus checks, an exit, a lost link or no `ready` within `boot_seconds` restart the child with backoff (1 s to 60 s), a failed HTTP check only marks it `degraded`, and a child that keeps crashing (`max_restarts` in `restart_window_minutes`) is held down until an operator restarts it. **Operations** (`stories.start`, `stop`, `restart`) run one at a time on their own thread; a stop drains first through the shared queue (no new turn; the stop waits for the admitted ones, at most `drain_seconds`, and a drain that runs out resumes the story and is recorded `refused`), then `stop_seconds`, `terminate()`, `kill()`. **Shutdown** on SIGTERM, SIGINT, Ctrl+C or Ctrl+Break: nothing is restarted; every worker is drained and stopped together, and **the front door last**, in a reserve of its own (`FRONTDOOR_STOP_RESERVE_SECONDS`, 10), so a turn drained to its end still reaches its player; all within `shutdown_seconds`, which must be at least `drain_seconds + stop_seconds + 17` (167 by default; 180 shipped). That order holds for a shutdown the supervisor runs: a supervisor killed outright takes every child down at once through the lifeline. **Logs**: each child's output in `<root>/hosting/logs/<process>.log`, rotated at `observability.log_max_mb`, `log_keep` kept. **The bus** (`engine/hosting/bus.py`): one loopback TCP connection per child, one JSON object per line (64 KiB, nesting capped before parsing, any malformed frame closing only its connection); a `hello` within `hello_seconds` with a 32-byte token minted per child start (`secrets`, single-use, compared with `hmac.compare_digest`, passed in the environment only and deleted from it once read); a closed op table naming each op's direction, the roles that may call it and its argument schema; the process and story stamped from the connection; and the lifeline -- a child whose link drops exits. Local mode starts none of it (`launcher.main([])` spawns nothing naming `engine.hosting`).
- **Hosted mode: one queue for every story** (spec §14.4; docs/HOSTING.md § Model server: one queue for every story). The supervisor holds the lanes for every worker (`engine/hosting/supervisor/queue.py::LaneQueue`, sized by `llm.lanes`, now counted across stories): grants go to the first eligible waiter in arrival order, whichever worker asked, asynchronously, so no thread waits per waiter and the bus's selector never blocks. A supervised worker's gate takes its tickets over the bus (`engine/hosting/lanes_remote.py::RemoteLanes`, behind the gate's new `set_lane_backend`; with the link down a turn is refused, never run unqueued). Tickets belong to the connection (a crashed worker frees all it held); an account holds one narration ticket across stories (`other_window`); a wait is withdrawn when its player disconnects; a pause stops new narration admissions but never an admitted turn's utility calls; **`hosting.supervisor.max_hold_seconds`** (1200, at least `turn_deadline_seconds + 120`) is a backstop that reclaims a ticket and restarts its worker only if it does not acknowledge.
- **Hosted mode: the front door** (spec §14.5, §6.2, §7.3; docs/HOSTING.md § The front door, § Reverse proxy). **`engine/hosting/frontdoor/`**, the one process players reach (on `scene.clockwork.host`/`port`): it activates no story and holds no session; mounts the login (a player logs in once), the story picker (`GET /stories`, `POST /stories/<slug>`, the choice kept in the signed cookie), `GET /api/health` and the admin panel; and passes everything else to the chosen story's worker after one check shared with its WebSocket door (`frontdoor/gate.py::authenticate`). **The proxy** (`frontdoor/proxy.py`): one pooled `httpx` client, bodies streamed and read within `body_read_seconds`, hop-by-hop headers dropped, `X-Forwarded-*` replaced with what the front door resolved and a per-start proxy token added; per-route read timeouts (60 s for a long poll, `queue_wait_seconds + turn_deadline_seconds + 60` for a turn, 30 s otherwise); 503 for a story not running, 504 for one that does not answer. **The WebSocket relay** (`frontdoor/ws_relay.py`): on a `/socket.io/` upgrade it authenticates, checks the `Origin` and takes a long hold (each refusal plain HTTP, nothing sent to a worker), opens its own WebSocket to the worker carrying the cookie and the proxy token, then relays both ways until either side closes; a login revoked at the front door closes its relayed connections at once, and every relayed connection re-reads its login every 2 s. **The cookie has one writer**: the front door; a supervised worker reads it through a read-only session interface and its `Set-Cookie` for it is stripped, so a slow response can never set back a story switch or a password change. **Forwarded headers**: `hosting.trusted_proxies`' `ProxyFix` is the front door's alone; a worker trusts `X-Forwarded-*` only with the proxy token, and deletes them (and RFC 7239 `Forwarded`) otherwise. `launcher.py` with hosting on runs the supervisor in the foreground; `--check` adds the front door's health and the log folder.
- **Hosted mode: gunicorn** (spec §7.1; docs/HOSTING.md § The supervisor on a Linux host). On POSIX with gunicorn importable, the supervisor starts each child as `python -m gunicorn -c deploy/gunicorn.conf.py <role's wsgi>:app` (`engine/hosting/wsgi.py`, `engine/hosting/frontdoor/wsgi.py`, both refusing local mode and a missing bus); elsewhere, the boot runner on Werkzeug, with a WARNING. `deploy/gunicorn.conf.py`: one `gthread` worker with `hosting.threads` threads (any other count, class or override refused in `on_starting`), the bind by role, no access log, no forwarded-header trust of its own (`forwarded_allow_ips = ""`), and `post_worker_init` reporting the bound port; a gunicorn worker stops its master only by the master's identity (pid and creation time, `engine/hosting/process_identity.py`), never a bare pid. The supervisor strips `GUNICORN_CMD_ARGS` and `WEB_CONCURRENCY` from every child. Proved under gunicorn 23.0.0 in the Linux container.
- **Hosted mode: the admin panel** (spec §14.6-§14.9; docs/HOSTING.md § The admin panel). `/admin` on the front door: server-rendered pages through their own Jinja environment, one stylesheet and one refresh script (`textContent` only, GET only), no `ui/` change. **The admin role**: an account's `admin` and `must_change` flags; the first admin is made with `scripts/users.py add <name> --admin`; the last enabled admin and the caller's own account cannot be demoted, disabled or removed, checked inside the accounts lock. **The guard** (`admin/guard.py`), keyed by path so every `/admin` URL meets it: no login 401 (a page to `/login`), not an admin 403 with one fixed body, `must_change` to `/account`, a password re-asked after `hosting.admin.reauth_minutes` (15), and on every state-changing request the Origin check, the CSRF token and the admin actions bucket (`rate_limits.admin_actions_per_minute`, 30); every response carries a strict CSP, `X-Frame-Options: DENY`, `no-store`, `no-referrer` and `nosniff`. **Pages**: Overview; **Users** (create, reset -- a one-time password shown once, by POST-redirect-GET from the front door's memory, never logged, audited or put in a URL, and replaced by its owner at first login -- disable, enable, grant and revoke admin, delete with the name typed, keeping or purging the account's folder; a disable or delete ends the account's sessions everywhere, and a turn still running then finishes but saves nothing); **Sessions** (every live session across the stories, through the supervisor's fan-out, as ids, times, turn counts and socket counts; end one, refused while its turn runs); **Saves** (each account's saves as an allowlisted projection of each `index.json`: id as a keyed hash, kind, turn, time, format and size; never a save's own file); **Stories** (state, pid, port, uptime, restarts, last exit, live sessions; start, stop and restart as the supervisor's drained operations); **Model server** (the provider, base URL, health and models the supervisor reads; the API key only as set or not and where from; the panel's `llm.*` keys editable, a key a `CLOCKWORK_CONFIG` file sets shown locked, only changed keys sent, a stale form refused, and the key never sent to a moved base URL without the admin's tick); **Queue** (each lane's holders and waiters by account, and the last hour's waits); **Metrics**, **Errors** and **Audit** (below). **The model apply** (`engine/hosting/supervisor/llm.py`): validate, probe a new server (refused if it does not answer, unless applied anyway), drain every story, write the admin layer atomically (the old one kept as `admin.yaml.prev`), resize the lanes and restart the workers one at a time, rolling back if one does not come up. **The admin layer** (`engine/config.py`): `<root>/hosting/admin.yaml`, merged after `config/local.yaml` and before `CLOCKWORK_CONFIG` only when hosting is on; a key outside the panel's allowlist (`engine/hosting/admin/model.py::EDITABLE`, so never `hosting.*`) or a file that does not parse stops startup naming the file and the key. The doctor gains `admins` and `admin layer` rows.
- **Hosted mode: the audit log** (spec §14.11; `engine/hosting/audit.py`, its only writer): `<root>/hosting/audit.jsonl`, one JSON line per row with a closed field set and action enum, appended under an operating-system lock with one `O_APPEND` write and an `fsync`. **Write-first**: a `started` row before every admin action and every `scripts/users.py` change, the action refused if that row cannot be written, and its outcome (`ok`, `refused`, `error`) after under the same reference; a story operation or model apply started at the front door is finished by the supervisor under the same reference. Rotated by size (`observability.audit_max_mb`, 20; `audit_keep`, 10); the Audit page reads a bounded tail, newest first, filtered by action or actor.
- **Hosted mode: metrics and errors** (spec §14.10; docs/HOSTING.md § Metrics and errors). **Observability, not moderation** (rule 12): the supervisor keeps how the service ran and nothing of what was played. A **closed schema** (`engine/hosting/metrics_schema.py`): six kinds (`turn`, `lane`, `session`, `login`, `error`, `process`) whose every field is a timestamp, a number, a patterned id, a code name or an enum member -- no free string. **The store** (`engine/hosting/supervisor/metrics.py`): SQLite under `<root>/hosting/`, the supervisor its only writer and reader; events that fail the schema dropped and counted; refusals counted per minute with no account; at most 100 metrics a second per connection; pruned by `observability.retention_days` (30) and capped by `metrics_max_mb` (512); a corrupt store moved aside and a store that will not open never blocking a start (`metrics.disabled` audited). The front door asks only named queries, a page at a time. **Emitters**: a bounded, never-blocking queue in each supervised child; an ERROR log handler that keeps the logger and the exception class and never the message. **The Oracle projection** (`metrics_schema.project_oracle`): a worker's Oracle numbers as counts and latencies only, no stat name a model claimed, no play state. **Pages**: Metrics (turn durations, waits, outcomes, refusals, per-account usage, each story's Oracle numbers) and Errors (find a player's `ref`, then read its traceback in that process's log on disk; metrics rejected and dropped; process events). `tests/test_admin_no_play_text.py` plays a sentinel as a name, actions, a save label, the narration and a claimed stat across two stories, and finds it on no admin page or JSON, in no metrics row, audit line or bus frame. The doctor gains a `metrics store` row.
- **Hosted mode: Docker** (spec §8; docs/HOSTING.md § Docker). **`Dockerfile`** (multi-stage, `python:3.11-slim-bookworm` by digest): `requirements-server.txt` under `constraints.txt` (faster-whisper only with `--build-arg WITH_WHISPER=1`, no MCP layer), the engine, the stories with their lore indexes built in, the committed client build, `deploy/`, `config/default.yaml` and `config/docker.yaml`; the user uid/gid 10001, who cannot write `/app`, given `/data` before `VOLUME /data`; `CLOCKWORK_ENV=docker`, `CLOCKWORK_DATA_DIR=/data`, `CLOCKWORK_CONFIG=/data/config.yaml`; `HEALTHCHECK` on the front door's `/api/health` at the address it binds (`deploy/healthcheck.py`); `ENTRYPOINT ["/app/deploy/entrypoint.sh"]` (proves `/data` writable or names the `chown`, warns without an init) and `CMD ["python", "-m", "engine.hosting.supervisor"]`. No secret is in it; `.dockerignore` keeps out history, tests, `data/`, `config/local.yaml` and every key file. **`config/docker.yaml`**: the front door on every interface, hosting on, runs released after 30 idle minutes, the model server at `host.docker.internal:1234`, push-to-talk off. **`docker-compose.yml`**: the `game` service published on the host's loopback (`127.0.0.1:5573:5573`; widening it is the operator's edit, behind a proxy), the `clockwork-data` volume, `host.docker.internal` mapped, `init: true`, `stop_grace_period: 210s`, `no-new-privileges`, `cap_drop: [ALL]`, a read-only root with a `/tmp` tmpfs and `pull_policy: build`; the two secrets passed through by name; and a `vllm` service under the `vllm` profile, pinned to the tag and digest that ran live. **The smoke test** (`tests/test_docker_smoke.py`, opt-in with `CLOCKWORK_DOCKER_SMOKE=1` and a built image): two accounts on two stories play a streamed turn each over the WebSocket under gunicorn, neither reaches the other's run, the admin panel sees both, a gunicorn master is killed and its orphan reaped, and `docker compose stop` drains a turn in flight to its player and exits 0 within the grace.
- **The doctor, hosted** (spec §7.4): with hosting on, rows for the `hosting:` block, the accounts (FAIL at zero), the cookie key's source (never the value), `cookie_secure` (WARN when false), `public_origin`, `trusted_proxies`, each startup refusal (FAIL), the production server (WARN on Windows or without gunicorn), `llm.lanes` with its sizing hint, `hosting.threads` with the players it carries, `hosting.stories`, `admins`, `admin layer`, `metrics store`, and in the image a `/data` uid 10001 cannot write (FAIL naming the `chown`). With hosting off, the Config `hosting` row is OK "local single-player on 127.0.0.1", or a WARN naming the port when the game binds elsewhere; and under the model server, `skipped key` names a scoped key source skipped because it belongs to another provider (never the value). The v0.19.0 `doctor_llm.txt` baseline is unchanged.
- **vLLM, run live** (spec §10; docs/MODEL_SERVERS.md § vLLM). The `vllm/vllm-openai:v0.31.0` image on Docker Desktop's WSL2 backend with an RTX 2060 (Turing, sm_75) and Qwen/Qwen3-1.7B: the V1 engine on the TRITON_ATTN backend (FlashAttention 2 refuses sm_75), `--dtype half`, `--enforce-eager`, `--max-model-len 16384`, `--gpu-memory-utilization 0.90` measured from `nvidia-smi`. `tests/test_llm_live.py` is green against it, the `vllm` row's cells are verified against vLLM 0.31.0 (bar `mcp_integrations`), and its fixtures are recorded (`scripts/record_llm_fixtures.py --provider vllm`), three left authored with a note saying why. Measured: vLLM names the thinking channel `reasoning`; with `--reasoning-parser` the grammar binds after the thinking, so only the reasoning-off patch keeps a grammared request from thinking first; it reports `reasoning_tokens`, so measured room works; `/health` is an empty 200 and nothing listens while the model loads. Once in six live narration turns without the parser the 1.7B model looped on whitespace under the grammar to the cap (salvaged; the lever is the operator's). Not run: the game container narrating through `http://vllm:8000/v1` on the compose network.

### Changed

- **The local game binds `127.0.0.1` by default** (owner decision): `scene.clockwork.host`, `FlaskScene.run`'s default and `engine/scenes/spec.py::DEFAULT_SCENE_HOST` go from `0.0.0.0` to loopback, since local mode has no login. LAN play is `scene: {clockwork: {host: "0.0.0.0"}}` in `config/local.yaml` or `launcher.py --host`, and then the launcher and the doctor warn that the game is reachable with no login. The local-mode golden's first sanctioned difference (`app_shape.json`'s `run_kwargs.host`).
- **`paths.saves` leaves the story manifests** (spec §4.2): the six shipped `game.yaml` files and the three `scripts/new_story.py` templates drop it (a manifest's `paths:` outranked `config/local.yaml`, so the owner could not move saves). `config_overlay` drops the key, a story that still declares it plays, and `scripts/validate_content.py` and the doctor give it an advisory; `storage` is refused as a story setting. The local-mode golden's second sanctioned difference (`"saves"` leaves `paths` in the games payloads).
- **Service commands without `.exe`** (`config/default.yaml`: `target/release/tts-server`, `target/release/voxtral`): `ServiceSpec.resolved_command` resolves a path as `shutil.which` resolves a name -- on Windows with each `PATHEXT` suffix in order, so the same `tts-server.exe` is found and an owner's `.exe` still resolves; on Linux exactly, and only a regular file with its exec bit counts. The doctor's services baseline is unchanged.
- **The LM Studio skills server runs its own `uvicorn.Server`** over fastmcp's SSE app, so it can be stopped (`SkillsServer.stop`: its `mcp.json` entries dropped, uvicorn told to exit, its thread joined); a start a config reset discarded, or one that timed out, is stopped rather than left listening. It starts outside its getter's lock (other turns go on without tools meanwhile, and a turn played without them carries an engine-authored receipt saying so), a failed start waits `llm.mcp.start_retry_seconds` (new, 60) before the next try, and `fastmcp` is bounded `<3.3`. Not live-checked with a model loaded at the release (CLAUDE.md).
- **`ModelRegistry.models` is single-flight**: concurrent callers on a cold cache share one discovery, and a failure re-raises in every waiter.
- **Push-to-talk transcribes once**: a failed or silent clip is no longer sent to the STT server a second time.
- **`scripts/record_llm_fixtures.py` scrubs the operator's real API key** from every fixture it writes (`<redacted>`); `error_401` sends a dummy key on purpose.

### Fixed

- **Module state raced between sessions in one process** (spec §5.1-§5.2, survey finding 12), each forced with a barrier in `tests/test_thread_safety.py` and failing on v0.19.0: **a skipped collection payout** (`inventory._evaluating_collections` was a module bool, so while one player's payout ran every other session's completed set was not paid that turn; now a `threading.local`); **a predicate read as unmet after boot** (`quests._ensure_grammar` set its flag before importing the predicate modules; now under a lock, the flag set after); `validation._RUN_DOCS` shared between overlapping validator runs (now a `ContextVar`); `get_config` built twice by two first callers, and a reset could be undone by a build in flight (now under an `RLock`, double-checked); the Oracle's totals lost updates (now locked); `saves._migrated`, `save_store_for` and every lazy getter -- the lore manager, both model-server clients, the rules engine, the media queue, the image and speech workers (two first calls started two threads), the session store, the Oracle, `registry.active()` -- built shared objects with no lock (now double-checked under their own); and a config reset between a loader's store and its return handed the caller `None` (each now returns its own local). The skills server's getter no longer holds its lock across a ten-second start.
- **`join_session` joins a room only after the session is found** (`engine/scenes/default_scene.py`): any socket could sit in any room, a not-yet-created session's included, and receive its stream (`tests/test_join_session_order.py`).
- **The secrets chain's scopes, read exactly** (v0.19.0's re-review, N1-N3): `file:/srv/keys/what?.txt` is read whole; a scope is compared ignoring case, and one that names no provider is refused at load naming the key; a scoped single alternative (`${lmstudio?env:X}`) is scoped; a provider that is itself a scoped chain no longer recurses; the Settings panel refuses a `${...}` value. The shipped key string, and every key it resolves, are unchanged.
- **Final-review fixes.** A failed login's log lines carry a length and a keyed-HMAC marker, never the typed name (it may be a password typed into the wrong field); the container healthcheck bypasses `http_proxy`/`HTTP_PROXY` (an opener with an empty `ProxyHandler`); `engine/locks.py`'s leaf list is complete (`TurnSlots._lock` and `RemoteLanes._lock` added, the count and the `RemoteLanes` sentence corrected, the front door's and worker's other leaves named) and `tests/lock_order.py` tracks the two on the worker's turn path.

### Deprecated

- **`paths.saves` in `config/local.yaml`, `CLOCKWORK_CONFIG` or an environment layer**, removed in v0.21.0: until then it is read as the exact local save base, with one WARNING and a doctor `legacy paths.saves` WARN row naming the file (`engine/persistence/storage.py::local_saves_base`). A story manifest's is ignored already.
- Still due in v0.21.0, from v0.19.0: the `lmstudio:` config alias and the `engine.lmstudio` shim.

### Security

- **A save id is a name, never a path** (`engine/persistence/saves.py::SAVE_ID_RE`, `^[A-Za-z0-9_-]{1,64}$`). Every save door passed any id to `root / save_id`; Flask's router stops `/` but not `..` or `%2e%2e`, and on Windows hands the view `..%5c..%5cx` as `..\..\x`, so a `DELETE /api/saves/<id>` could unlink every plain file in any directory the process could reach, a `POST` wrote a save anywhere, and a `resume` could load another story's run -- reachable from the LAN under the old `0.0.0.0` bind. Every store method refuses such an id (`InvalidSaveId`), as it does a Windows device name and an id that differs only in case from an existing save's; every door answers a refused id exactly as a missing save, and a save that is there but will not load is a 500, never "not found" (`tests/test_save_id_containment.py`, failing on v0.19.0).
- **A Host-header allowlist** (`engine/scenes/host_guard.py`, around the whole WSGI app): only `localhost`, `127.0.0.1`, `[::1]` and the bound host (on a wildcard bind, any IP literal and the machine's name) are answered, any other Host a 400, so a DNS-rebinding page cannot drive a local game; a bracketed IPv6 host is parsed exactly.
- **Cross-site writes and sockets refused** (`engine/scenes/host_guard.py`): a request that is not GET, HEAD or OPTIONS whose `Origin` (or, absent it, `Referer`) names another host is refused 403, and so is every request on the Socket.IO path or WebSocket upgrade, whatever its method (the polling handshake, JSONP polling's `Referer`, the upgrade), so a page on another site can neither start a game on the owner's model nor open a socket; the Socket.IO path is read off the constructed server. Hosts are compared, not ports. Local mode's recorded `cors_allowed_origins="*"` value itself stays (a CLAUDE.md deferred row).
- **One slug allowlist** (`engine/games/manifest.py::is_valid_slug`, by `fullmatch`, no Windows device name) asked by every door that makes a slug a path (`registry.get`, which read any directory's `game.yaml` given `C:%5c...`; discovery; `validate`; the studio; `scripts/new_story.py`); scene targets and quest ids likewise by `fullmatch`. **The studio's file paths** refuse a backslash, a drive letter, a trailing dot and a device name per component, on every platform.
- **Hosted mode's surface**, together (spec §14.12; docs/HOSTING.md): the closed `hosting:` schema; startup refused for the studio, `llm.mcp.enabled` and a weak cookie key; the Settings save refused 403 and `/api/metrics` 404; generic errors with a reference; every secret (the cookie key, API keys, bus and proxy tokens, passwords, one-time passwords) kept out of every response, log line, URL, argv, audit row and metrics row, pinned by the secrets crawl.
- **`.gitignore` covers hosted mode's runtime files** (`data/hosting/`: the cookie key, password hashes, audit log; `data/users/`: player saves) **and the agent workspace** (`.superpowers/`), pinned by `tests/test_gitignore_secrets.py` through `git check-ignore`. Documented, not wired: a Socket.IO connection id is not bound to the account that opened it (docs/HOSTING.md § Ownership and errors), and `docker compose config` prints passed-through secrets (docs/HOSTING.md § Docker Compose). A story overlay's `llm.base_url` is not covered by `llm.api_key_origin` (docs/GOVERNANCE.md NOT WIRED).

## [0.19.0] — 2026-09-30

**Model-server agnostic**, the first of the two platform releases before
v1.0.0. The engine speaks five model servers through one provider table
(`engine/llm/providers.py`, mirrored cell by cell in the new
docs/MODEL_SERVERS.md): **LM Studio**, still the default and unchanged on
the wire bar one prompt block (below), pinned by a 24-scenario golden
recorded on v0.18.0; **llama.cpp's `llama-server`** and **Ollama**
(through its native `/api/chat`, so the context is set per request), both
run live -- discovery, a flagship and a HUE & CRY turn on the grammar's
rung, reasoning off, a forced starvation and the doctor -- with their
fixtures recorded; and **vLLM** and **any other OpenAI-compatible server**,
spoken from their documentation. **Not live-verified:** vLLM (v0.20.0, on
Linux), a generic server (there is no one server to verify it against),
Ollama's gpt-oss-style effort levels, and `mcp_integrations` off LM Studio.
Every server gets model discovery, `llm.declared_models`, a structured
output ladder (grammar, then JSON, then the schema sent as text), a
reasoning-off patch that is sent but untrusted until the owner declares
the model, a per-provider starvation retry that keeps the grammar,
inline-`<think>` stripping, and a health check the doctor, the launcher,
the stack and the summarizer all ask. The five defects the design survey
found are fixed, each with a test that fails on v0.18.0: an environment-only
API key was ignored; the test guard let a portless URL through; the stack
probe chose whether to send the key by sniffing the port; the planner's
grammar was OpenAI-shaped on every server; and **narration executed a
reply's `tool_calls`** whenever no grammar was on the wire -- the call is
deleted, on every config. **What changes on LM Studio:** under
`structured_output: off` a turn's system prompt now carries the format
block, and every reply is conformed to what the engine offered; the rest of
its requests are v0.18's, byte for byte, bar one sanctioned health-check
URL. **Deprecated, removed in v0.21.0:** the `lmstudio:` config block (read
as `llm:` with a WARNING) and the `engine.lmstudio` package (an identity
shim over `engine/llm/`). No story changed.

### Added

- **The LM Studio golden** (`tests/test_llm_golden_lmstudio.py`, recorded on v0.18.0 code by `tests/llm_golden.py` through the shared `httpx` wire seam `tests/llm_wire.py`): 24 LM Studio paths, for the shipped config and a legacy `lmstudio:` `local.yaml`, pinned on their exact requests (every header the engine sends; httpx's own transport headers are left out) and on the parse of each answer, plus the doctor's and the launcher's text for a healthy LM Studio (`tests/fixtures/llm/golden_lmstudio/`).
- **The `llm:` config block.** `config/default.yaml`'s `lmstudio:` block is now `llm:`, with `provider: lmstudio` (validated at load against the provider table below: an unknown name refuses to start and lists the legal ones), `keep_alive_seconds` (was `ttl_seconds`), `declared_models` (below) and `reasoning_off_body` (the generic server's reasoning-off patch, below). `stack.services.lmstudio` is `stack.services.llm`; while the provider is LM Studio the doctor and the launcher still show it as `lmstudio`. Every engine and script reader moved to `llm.*`, and the Settings panel writes `llm.*` (its "Use LM Studio's native endpoint" row is listed only for LM Studio).
- **The legacy alias**, so an existing `config/local.yaml` keeps working: each config layer's `lmstudio:` block (and `stack.services.lmstudio`) is renamed `llm:` before that layer merges, with one WARNING naming the file, so an owner's `lmstudio.base_url` still beats the shipped `llm.base_url`. A layer holding both blocks keeps every key, the `llm:` one winning a key both set. A read of `lmstudio.*` is answered from `llm.*`. The Settings panel rewrites the file's block as `llm:` the first time it saves. **The alias is removed in v0.21.0.**
- **The secrets chain.** `${a|b|...}` tries `file:`, `env:` and bare-name alternatives left to right, and the first non-empty one wins; a token with no `|` resolves as before. An alternative written `<provider>?<alternative>` is tried only while `llm.provider` is that provider. The shipped key is `${file:llm_api_key.txt|lmstudio?file:lmstudio.txt|env:CLOCKWORK_LLM_API_KEY|lmstudio?env:LMSTUDIO_API_KEY}`: the two LM Studio-named sources answer only for LM Studio, so its key is never sent to another server (below); `llm_api_key.txt` is gitignored.
- **The provider table** (`engine/llm/providers.py::PROVIDERS`): one row per model server -- `lmstudio`, `vllm`, `llamacpp`, `ollama`, `openai_compat` -- and one cell per fact about it (transport, structured output, probe, reasoning off, inline `<think>`, discovery, keep-alive, context, auth, tools, MCP, health, default base URL), each saying whether it was verified on a live server. `lmstudio`'s row is v0.18's behaviour, and all of it is verified; `llamacpp`'s is verified live against llama.cpp server b7966 (below), bar `mcp_integrations`; `ollama`'s against Ollama 0.34.4 (below), bar `mcp_integrations` and the reverse-proxy pass-through of `auth` (and its gpt-oss-style effort levels, which no cell names but were not run); `vllm`'s and `openai_compat`'s come from their documentation and are marked unverified. **`docs/MODEL_SERVERS.md`** (new, hand-written) carries the same matrix, held to the code cell by cell by `tests/test_llm_providers_table.py`.
- **Model discovery for every server** (`engine/llm/discovery.py`): LM Studio's `/api/v1/models` (unchanged); vLLM's model list (`base_url` + `/models`) and its `max_model_len`; llama-server's list and `/props` `n_ctx`; Ollama's `/api/tags`, `/api/show` per model (`tools` and `thinking` capabilities, `<arch>.context_length`) and `/api/ps` (what is loaded); a generic server's ids (and `max_model_len` if it reports one). The OpenAI list hangs off `base_url` itself, so a generic server mounted outside `/v1` is asked where it serves. Each server's list is shape-checked, and a 200 carrying another server's list or an `{"error": ...}` is refused as `NotAModelList` naming the provider (`NotV1Models` stays as its alias); one Ollama model whose `/api/show` fails is skipped with a warning, not the whole list. `ModelInfo` carries the parser as `source` and what a declaration filled as `declared_fields`. llama-server's multi-model router mode is not supported. For a model not from LM Studio's list, "is it a reasoning model" reads only a declaration or Ollama's `thinking`, never a name. The list probe (`registry.probe_models`) asks the configured provider's own list when it is given no URL; it is the list half of every server's health check (below).
- **`llm.declared_models`** is read: per model id, `context`, `tools`, `reasoning` and `reasoning_default` fill only what the server left empty (the context precedence, for every provider: served or loaded, then declared, then `llm.context_tokens`, so a declaration beats a trained or advertised window but never a served one; LM Studio's capability list is never overridden), and a declared id the server does not list is warned about and never bound. Ollama's `thinking` capability says only that a knob exists, so for a model that reports it a declared `reasoning` list **narrows** its options (never grants one): `["low", "medium", "high"]` for a gpt-oss-style model sends those levels as `think: "<level>"` and no `think` for `off`. **`reasoning_off_trusted: false`** marks a model's reasoning-off patch untrusted on every server but LM Studio: still sent, but the cap keeps the reasoning budget and a request that starves with it is never re-sent. It is named in the model's `declared_fields`; on LM Studio, which sends no patch to trust, it is ignored and the doctor says so.
- Non-LM Studio fixtures under `tests/fixtures/llm/<provider>/`, with `tests/fixtures/llm/PROVENANCE.yaml` naming each file's server, version and origin -- `recorded` from a live server (with the model and date), or `authored` from the server's documentation (with its source) (`tests/test_llm_fixture_provenance.py`). llama-server's and Ollama's are recorded (below), bar the Ollama answers no live Ollama could give (each row's `note` says why); vLLM's and the generic server's are authored.
- **llama-server, run live** (llama.cpp server b7966, the Windows Vulkan build, on Qwen3-4B-Thinking-2507, Qwen3-0.6B and Phi-3.1-mini): discovery bound both profiles, flagship and HUE & CRY narration turns parsed on the grammar's rung with every intent one the engine offered, a `reasoning: off` utility call answered without thinking, a forced starvation recovered on the patched retry (Qwen3-0.6B) or stood down after it (Qwen3-4B-Thinking-2507), and the doctor showed no FAIL. Its cells are marked verified, and its 17 fixtures are recorded from it: the model list, `/props`, `/health` (ok, and the 503 while loading), an unserved route's 404, a plain and a streamed answer with reasoning, the `json_schema` and `json_object` probes, a patch honoured and a patch ignored (whole and streamed), inline thinking under `--reasoning-format none`, a tool call, a 400 and a 401. docs/MODEL_SERVERS.md § llama-server says how to run it and what was measured -- among it, that a `response_format` grammar binds from the first token, so a reasoning model narrating on llama-server spends no thinking time.
- **`tests/test_llm_live.py`** (`@pytest.mark.live`): skipped at module level unless `CLOCKWORK_LIVE_LLM` names the configured provider; `CLOCKWORK_LIVE_LLM_CONFIG` names a YAML file read as the local config layer for the run. Discovery binds `big` and `small`; a flagship and a HUE & CRY turn parse on rung 1 with legal intents; an `off` utility call's answer holds no thinking (and reports none when the patch is trusted); a forced starvation recovers or stands down with at most one retry; the doctor's section has no FAIL. Green on llama-server, Ollama and LM Studio (`nvidia/nemotron-3-nano-4b`, at the release). Its starvation test spies LM Studio's native client too, which serves an ungrammared request there; it had spied only the compat client and failed on an empty record against a live LM Studio.
- **Played in the browser at the release** on llama-server (Phi-3.1-mini): a flagship turn and two HUE & CRY turns narrated as they streamed, rendered their choices, and executed their intents (a move with its encounter; a stealth and a persuasion check).
- **Ollama, run live** (Ollama 0.34.4, the portable Windows build, on the library's `qwen3:4b` and a Phi-3.1-mini GGUF imported by a Modelfile): `tests/test_llm_live.py` green on both, its cells marked verified (bar `mcp_integrations` and the proxy pass-through `auth`), and 15 of its fixtures recorded -- the version, the live model list, `/api/ps` and `/api/show`, a missing model's 404, an answer with thinking, the probe under `format` with `think`, a starved answer, a tool call, the 400 for `think` on a model without `thinking` (`"<model>" does not support thinking`), a `think: false` the model ignored (whole and streamed), and a stream with thinking and a starved one. Measured and recorded in docs/MODEL_SERVERS.md § Ollama: `/api/ps` reports the `num_ctx` sent; `keep_alive` is honoured; a thinking model thinks before `format` binds, so `qwen3:4b` starves a narration turn at the `big` cap and is recovered by `think: false` on the same grammar; `think: false` alone is ignored by `qwen3:4b`. **Not live-verified:** gpt-oss-style effort levels and `reasoning_off_trusted: false` (the owner declined the 14 GB download), and vLLM (v0.20.0, Linux).
- **README Getting started: Model server.** LM Studio's steps are unchanged and it stays the default; llama-server, Ollama, vLLM and a generic server each get their launch command and their `config/local.yaml` lines, and the reference is docs/MODEL_SERVERS.md. AGENTS.md rule 11 reads `Windows-aware, server-agnostic`; docs/DESIGN.md's architecture names the model backend, and docs/AUTHORING.md says `author.py` rides it.
- **`scripts/record_llm_fixtures.py --provider llamacpp|ollama`** (live, run by hand): re-records the server's fixtures and rewrites their PROVENANCE rows as `recorded` (server version, model, date, and a note when a recipe needed a flag or a kind of model), keeping the file's comments. A recipe that needs a kind of model checks the answer and refuses to write a fixture that would be mislabelled. Nothing machine-specific is kept (`/props`' `model_path` is cut to the file name).
- **Request shaping for vLLM, llama-server and generic OpenAI-compatible servers** (spec §4-§5), read from each provider row, never from its name. With it those three servers can narrate a game; Ollama has its own transport (below). LM Studio's requests are unchanged (the golden), bar the `structured_output: off` block below.
  - **The structured-output ladder.** `llm.structured_output` is a rung: `json_schema` (the full schema), `json_object` (valid JSON, shape free: `{"type": "json_object"}` on these servers, still the permissive `json_schema` on LM Studio), or `off` (no grammar), each in the row's wire form. `auto` probes once per process by the row's `probe`: LM Studio's is v0.18's, byte for byte, and a no still means no grammar. Every other row's is **`constraint_won`**: a schema that allows only `{"answer": "yes"}` against a prompt asking for `{"answer": "no", "note": "free"}`, passing only if the reply parses to exactly the schema's answer -- so a server that accepts `response_format` and ignores it fails, which v0.18's check could not see. A failed probe tries rung 2 (a prose question under `json_object`, passing only on a JSON object) before landing on rung 3. A compat row never asks LM Studio's native route anything.
  - **The format block** (`schemas.render_format_block`). When a turn has a schema but no grammar on the wire, the schema travels as text, appended to the system message: the envelope's keys, the choice ids and hints, and for each intent verb the targets legal this turn. Rung 1 appends nothing.
  - **The reasoning-off patch** (`Provider.reasoning_off_patch`): `chat_template_kwargs: {enable_thinking: false}` on vLLM and llama-server for an `off` request, `llm.reasoning_off_body` on a generic server (now read). **Trusted** only when a declaration lists `off` in the model's `reasoning`, or the owner declared the body; a declaration that excludes `off` sends nothing. The wire cap drops the reasoning budget only for a trusted patch: an untrusted one is sent beside the full "on" cap, so a template that ignores it still has room to think and then answer.
  - **The starvation retry, per provider.** A starved request without the patch is retried once on the same route with the same `response_format` -- the grammar survives, which LM Studio's retry cannot offer -- plus the patch. One that already carried it, or one on a row with no patch at all, is never repeated: measured room if the server reported its reasoning tokens, else it stands down after one request. The log says which case it was and advises only what fits it: the patch was sent and ignored (raise `max_tokens`, or mark the model `reasoning_off_trusted: false`), no patch was available (declare the model's `reasoning`, or `llm.reasoning_off_body`, or raise `max_tokens`), or nothing came back at all -- no content, no reasoning, no tokens, as from a stream cut before its done line -- which is not starvation and gets no declaration advice. The storyteller's streamed narration recovers through the same rules (`backend.recover_starved`); on LM Studio that is v0.18's reasoning-off call.
  - **Inline `<think>` is stripped** on every row whose `inline_think` is `strip`: a leading `<think>…</think>` in the content channel -- streamed and split across deltas anywhere, or not -- moves to the reasoning channel before the narration decoder and the tag buffer see it, so an `[IMAGE:]` written while thinking never fires; an unclosed span is reasoning, and the response reads as starved. LM Studio (`pass`) is untouched.
  - `ttl` is sent only where the row's `keep_alive` is `ttl` (LM Studio). The planner's grammar rides the ladder off LM Studio (finding 4): its own `response_format` at the resolved rung in the row's wire form, the format block on rungs 2 and 3, and on rung 3 its parse-failure path (a silent plan). On LM Studio it is v0.18's, always on.
- **Ollama's native transport** (`engine/llm/ollama.py::OllamaClient`, spec §6): every Ollama request, streamed (NDJSON) and not, goes to `POST /api/chat`, never Ollama's OpenAI-compatible route, because only `/api/chat` can set `num_ctx` -- and Ollama, left at its default of a few thousand tokens, cuts a longer prompt from the front, silently, persona first. Every request carries `options.num_ctx` (the profile's bound context: the declared context, else `llm.context_tokens`, capped by the model's trained window), `options.num_predict` (the wire cap), `options.temperature`, `keep_alive` (`llm.keep_alive_seconds`; 0 sends nothing, so Ollama's default applies rather than its "unload now"), `tools` when a caller passes them, and `think` only for a model whose `/api/show` lists `thinking` (`false` for an `off` request, trusted only once a declaration lists `off`; a declared effort level as its string; `true` otherwise) -- any other model would answer 400. A stream that closes with no `done` line reads as truncated, not finished. The structured-output rung goes as `format` (the schema, or `"json"`), and a caller's own OpenAI-shaped `response_format` (the planner's, `scripts/author.py`'s) is translated the same way; anything else is refused (`UnsupportedResponseFormat`) with an ERROR naming the caller's label, and nothing is sent. `message.thinking`, and a leading `<think>` inside `message.content`, go to the reasoning channel, never to the narration; `done_reason` is the finish reason (`length` reads as starved), `prompt_eval_count` / `eval_count` the tokens, `message.tool_calls` the tool calls. A starved request without `think: false` is retried once, same request and `format`, with it; one that carried it is never repeated. The client is rebuilt on a config reload (`engine/games/caches.py`), and the tests pin its `is_available` like `NativeClient`'s (`tests/conftest.py`, canary in `tests/test_conftest_guard.py`). Its fixtures under `tests/fixtures/llm/ollama/` are recorded from Ollama 0.34.4 where a live Ollama could give them, the rest `authored` from its API reference (`tests/test_llm_ollama.py`). **docs/MODEL_SERVERS.md § Ollama** says how to set it up.
- **`schemas.conform`**, run on every turn right after the reply is parsed (spec §4.4): it drops a top-level key the schema does not declare, an out-of-enum value of a declared one, and any WHOLE choice whose intent verb or target the engine did not offer this turn -- never only the intent, which would leave a choice promising a walk nothing performs -- each with a log line naming it; it tops the choices up to two from the generic "Look around" / "Continue" rows and cuts them at four; and it holds `ledger_delta` to exactly what `apply_ledger_delta` accepts -- nothing the ledger would take is dropped, nothing it would refuse survives, and a value the ledger coerces (a fact's text, a due day of `"3"` or `3.0`, a disposition) is coerced here, the ledger's order kept (the first three facts and the first promise are read, then the bad ones skipped). What it took off the top level is kept under `conformed_away`, so governance R003 and the evaluator's "a check claimed, no roll made" gate still see a model's `stat_changes` and `skill_check` claims (`schemas.claimed`) while the turn acts on none of them. On rung 1 the grammar made all of that unsamplable, so it changes nothing -- bar the free-form values the schema leaves open (a disposition written as text), which are coerced or dropped as the ledger would.
- **Health checks for every server** (`Provider.health_probe`, spec §8): the row's `health` cell, asked in order, each route read by its shape -- LM Studio's `/api/v1/models` (v0.18's request, byte for byte); vLLM's `/health`, then its model list; llama-server's `/health` (`{"status": "ok"}`; a 503 while the model loads reads as down, with a detail that says `loading`); Ollama's `/api/version`, then `/api/tags`; a generic server's list. A 200 with an error body fails on every row. It is what the summarizer's gate (`LMStudioBackend.server_available`: `LMSClient.is_available`, or `OllamaClient.is_available` on Ollama, both now this probe), the stack's model-server service, `launcher.py` and the doctor ask (`tests/test_llm_health.py`, `tests/test_llm_availability.py`).
- **The doctor's model-server section, for every server** (`scripts/doctor.py::check_llm`): `LM Studio` on LM Studio, byte for byte v0.18's (T1's baseline), else `Model server (<provider>)`, with liveness (the health probe), the model bound, the chat probe, and off LM Studio a `reasoning off` row (the patch, trusted or untrusted, or unavailable), the `grammar rung`, and `inline <think>` (a WARN naming `--reasoning-parser` or `--reasoning-format` when a probe answer carried its thinking in the content). An `ignored key` WARN names each set key the provider ignores (`llm.prefer_native` off LM Studio, `llm.keep_alive_seconds` where there is no keep-alive, `llm.reasoning_off_body` on a row with its own patch, a `reasoning_off_trusted` on LM Studio), and an `mcp` row shows when `llm.mcp.enabled` is set. Under `Config` a layer still holding a `lmstudio:` block is a `legacy lmstudio: block` WARN naming the file, and the key row is `llm key` off LM Studio (the key's length only, as before). The chat probe's raw diagnostic post goes to the route the row's turns use: Ollama's `/api/chat`, in its own shape, not a compat route the engine never uses there (`tests/test_doctor_llm.py`).
- **`llm.mcp` is LM Studio-only** (spec §7): Phase A needs the provider row's `mcp_integrations`, which only LM Studio's native `integrations` has. On any other provider `llm.mcp.enabled: true` turns it OFF (`mechanics.mechanics_enabled`, and the skills server never starts): one ERROR per process names why, the doctor shows a FAIL row, and the turn is the MCP-off turn, byte for byte (`tests/test_llm_mcp_gate.py`). No engine-side tool loop replaces it (a docs/GOVERNANCE.md NOT WIRED row, beside one for more than one model server per process).
- `docs/MODEL_SERVERS.md` § Health checks, and what the doctor says (with a `manage: true` `llama-server` example: `launcher.py --stack` starts it and waits out its 503 while the model loads) and § MCP: LM Studio only.

### Changed

- The inference gate's log lines (`engine/llm/gate.py`: a lane opened or resized, the concurrency set) say `[llm]`, not `[lmstudio]`, whatever the server.
- The client's outage line says "check the model server is running", not "check LM Studio is running" (`ui/src/core/store.js`; `dist` rebuilt).
- A `${file:…}` secret is read as its first line, as it was always documented (v0.18 read the whole file), and a byte-order mark before it is dropped; `${env:NAME}` is accepted as a spelling of `${NAME}`.
- A Settings panel save refuses to overwrite a `config/local.yaml` that does not parse, and says so, rather than replacing it with the panel's own keys. It refuses a row it does not list for the configured provider (`llm.prefer_native` outside LM Studio).
- **What changes on LM Studio.** Its REQUESTS have two differences from v0.18's -- the health check of an LM Studio moved off port 1234 now asks where it is (Fixed, below), and this one -- and its turns three:
  - **`structured_output: off`: the prompt carries the shape** (spec §4.2) -- the one difference in a turn's requests. With no grammar on the wire, a narration turn's system prompt gains the format block, so a model that used to answer in prose -- collapsing the three authored choices to "Look around / Continue" -- is told the envelope, the choice ids and each verb's legal targets. Its requests differ from v0.18's by exactly that block, which the golden asserts (`06_turn_off`). LM Studio's `json_object` rung and the turn after a failed `auto` probe are sent exactly as v0.18 sent them (golden `05` and `08`).
  - **The reply is conformed on every rung** (above). Under `off`, `json_object` and a failed probe -- where the grammar is not there to forbid it -- a choice whose intent the engine did not offer is dropped whole and the list topped up or cut to two-to-four, an undeclared key is set aside (its claims still audited, below), and a malformed `ledger_delta` is cleaned. Under `json_schema` it changes nothing.
  - **Narration executes no `tool_calls`** (Fixed, below): under `off` and a failed probe a reply's `tool_calls` array no longer changes the world.
  - The golden pins LM Studio's requests and the parse of its answers, not the storyteller's parsed turn, so the last two are held by `tests/test_turn_conform.py` and `tests/test_narration_tool_calls.py` instead.
- The non-LM Studio liveness detail names the URL that answered (`http://…/v1/models answers: …`), not the relative `/models`, and a non-LM Studio 401 says the key may be missing **or wrong**. LM Studio's texts are unchanged.
- **The model server's stack service ships with `health_url: ""`**: an empty URL on `stack.services.llm` means the configured provider's health probe against `llm.base_url` (`stack.probe_service`); a URL set there is probed as before. With the shipped LM Studio config the request is v0.18's, `GET http://localhost:1234/api/v1/models`.
- **The model server is the one FAIL-level service, whatever its provider**: the doctor's `Services` row and `launcher.py --check`, which now exits 1 when it is down (and 0 when only an optional service is). Off LM Studio its consequence line says "the model server is down"; LM Studio's is unchanged (`tests/test_launcher_llm.py`).
- `scripts/start.ps1` prints the configured provider and base URL, read through the engine's own config, not "LM Studio expected at http://localhost:1234/v1".
- **The golden's second sanctioned difference** (`tests/test_llm_golden_lmstudio.py`, `SANCTIONED_URL`): the legacy variant's `23_stack_probe` asks `http://127.0.0.1:1235/api/v1/models`, its own `base_url`'s server, where the v0.18 recording asked `http://localhost:1234` (Fixed, below). That one URL is put back and the request must then equal the recording; the headers and the parse are v0.18's, and the shipped variant is byte-identical. The recording was not re-made. Its harness asks the stack's model-server service (`probe_service`) rather than a config URL.
- Four tests that drove a `tool_calls` array through a turn now call `tool_dispatcher.execute_tool_calls` directly -- what their names always said they tested (`tests/test_storyteller.py`, `tests/test_turn_integration.py`) -- and `test_storyteller_retries_on_hallucination`'s fixed draft no longer rolls its own dice through `tool_calls`.
- **The package `engine/lmstudio/` is `engine/llm/`** (spec §1.1), since it serves five servers: a move with no logic change, proved by the LM Studio golden. `native.py` is `engine/llm/lmstudio_native.py`. Every import and string patch target in `engine/`, `scripts/`, `launcher.py` and `tests/` names `engine.llm`, and its loggers are `engine.llm.*`. `backend.LLMBackend` is `LMStudioBackend` by its provider-neutral name; no class was renamed (the `LMS` prefix is historical). **Deprecated:** `engine/lmstudio/__init__.py` stays as an identity shim -- every `engine.lmstudio.<module>` (`native` included) is the same module object as its `engine.llm` one, by import and by attribute, so an outside import or dotted patch target still works -- and **is removed in v0.21.0**, with the `lmstudio:` config alias. `tests/test_llm_package_shim.py` holds the shim to that and fails if anything in the repo names the old package in an import -- absolute or relative (`from .lmstudio import ...` inside `engine/`) -- or a string, `content/` included.
- **A verified `reasoning_off` cell no longer makes the patch trusted** (spec §5.1, amended from the live run). The cell says the SERVER passes `enable_thinking` to the template; whether the template honours it is the model's -- measured on llama-server b7966, Qwen3-0.6B's does and Qwen3-4B-Thinking-2507's does not. Only a declaration listing `off` (or a generic server's declared body) makes it trusted.
- **Ollama's `think: false` is trusted only once declared** (spec §5.1, amended from the live run). `/api/show`'s `thinking` says a knob exists, not that the template honours `think: false`: the library's own `qwen3:4b` reports it and thinks anyway. Undeclared, `think: false` is still sent, beside the full cap, and its answer is read knowing it may be ignored (below); a declared `reasoning` listing `off` makes it trusted, as on vLLM and llama-server. The doctor's `reasoning off` row is then a WARN for an undeclared Ollama thinking model.

### Fixed

- **A model that ignored its reasoning-off patch had its whole train of thought read as the answer** (measured live on llama-server b7966). A template that opens `<think>` in the prompt whatever `enable_thinking` says (Qwen3-4B-Thinking-2507's) thinks anyway, and the server, told thinking is off, stops splitting it out: the thinking arrived in `content` with no opening tag, then `</think>`, then the answer -- so a summary, a plan or an `off` utility answer was the model's musings. The client now reads the answer to an UNTRUSTED patch knowing that (`client.InlineThinkSplitter(forced_open=True)`): text up to a `</think>` no `<think>` opened is reasoning (a `<think>` the thinking merely mentions on the way does not cancel it), a stream with no grammar on its request is held until that is decided -- one under a grammar streams as it arrives, since the thinking cannot reach grammared content -- and an answer cut at the cap before one arrived reads as starved (so it takes the §5.3 retry rules, not the player's screen), unless the request carried a grammar and it starts as JSON; with no grammar a cut answer, prose or JSON, is the documented loss (thinking that drafts its JSON opens with a brace too). The patched stand-down log no longer advises `reasoning_off_trusted: false` for an undeclared model, whose patch is already untrusted: it advises room or a template that honours the patch. The log names the model once and advises leaving it undeclared -- never declaring `off` for it -- so the patch stays untrusted (declaring `reasoning: ["on"]` instead was measured on Ollama to starve the probe) (`tests/test_llm_inline_think.py`, on the recorded answers; fails at 10ded3c).
- **Held-stream edges of the same reading** (T8 re-review): a held stream whose first delta was only part of `<think>` (a lone `<`) was decided on that delta, so ignored-patch thinking that began with `<` went to the content, `[IMAGE:]` included, when split there; the splitter now waits for more. And the JSON tell that keeps a cut answer applies only under a grammar: with none, thinking that drafts its JSON opens with a brace too (`tests/test_llm_inline_think.py`, every split point; both fail at 5dce685).
- **llama-server's `--reasoning-format none` thinking, from such a template, is split in a whole answer.** It too arrives as `…</think>answer`, with no opening tag, which the leading-span rule missed; a non-streamed answer is now read for that orphan close, and it counts as inline thinking, so the doctor's WARN names the flag. A stream is not (docs/MODEL_SERVERS.md says not to run that flag; the default splits server-side).
- **The same on Ollama** (measured, Ollama 0.34.4): `qwen3:4b` under `think: false` put its thinking in `message.content`, closed by an orphan `</think>`, streamed and not. `OllamaClient` reads an untrusted `think: false` answer the same way (`tests/test_llm_ollama.py`, on the recorded answers).
- **A thinking model could starve the structured-output probe and put a grammar-enforcing server on rung 3** (measured, Ollama 0.34.4): the `constraint_won` probes went with the `big` profile's `on`, `qwen3:4b` thought 13,000 characters past the 3400-token cap, both probes failed, and every turn was sent with no grammar. The probes now ask for reasoning `off` (the row's patch, trusted or not, the reasoning budget kept): with a grammar beside it the patch binds the grammar from the first token, on Ollama and on llama-server, even on a template that ignores it. LM Studio's v0.18 probe is untouched (`tests/test_llm_ollama.py::test_the_probes_ask_for_no_thinking`, which fails at 7055b6c).
- **A llama-server (or vLLM, or generic) refusal was logged as LM Studio's**: `[LMSClient] LM Studio refused the request` named LM Studio whatever the provider. It names the configured server now; LM Studio's line is unchanged.
- **The test suite could write the owner's LM Studio `mcp.json`.** `engine/mcp/skills_server.py` edits LM Studio's own `mcp.json` in place (registering a session, and pruning stale entries whenever a skills server starts), and `mcp_json_path` finds it under the owner's home; nothing in the suite redirected it, so a test was safe only if it passed its own path or stubbed the server. `test_mcp_skills_server.py`'s real-server tests pruned the real file on every run, and a v0.19.0 canary that forced Phase A on registered a session in it. An autouse guard (`tests/conftest.py::_no_owner_lm_studio_files`) now redirects `mcp_json_path` into each test's temp directory, refuses (and fails the test on) any `mcp.json` backup or write outside the temp root, and lets a real skills server start only under the new `@pytest.mark.mcp_server` marker; it resets the server singleton and the MCP gate's once-per-process flag after each test. Canaries in `tests/test_conftest_guard.py`, each safe with its guard removed (a fake home, a target whose directory does not exist, a server that cannot start).
- **The stack's health check sniffed the port for the key** (spec finding 3). `engine/stack.py::probe` sent the bearer key only to a URL containing `1234` or `lmstudio`, so a vLLM or llama-server started with `--api-key` was reported "refuses every request" while it worked -- and any service that happened to sit on a port 1234 was handed the key. The key now goes only to the configured server's origin, the scheme, host and port of `llm.base_url`; a 401 from anywhere else no longer names the model server's key (`tests/test_stack_llm_probe.py`, which fails on v0.18.0).
- **A moved LM Studio was health-checked on the wrong port.** The shipped `health_url` was a fixed `http://localhost:1234/api/v1/models`, whatever `lmstudio.base_url` said, so an LM Studio on another port was reported down while it narrated -- or a different server on 1234 reported up. The probe is derived from `llm.base_url` (above).
- **Every server but LM Studio read as down to the summarizer.** Its gate, `LMSClient.is_available`, asked LM Studio's `/api/v1/models` whatever the provider, so on vLLM, llama-server, Ollama or a generic server the running summary fell back to deterministic compression forever. It asks the provider's own health probe now (`tests/test_llm_availability.py`, which fails on v0.18.0).
- **Narration no longer executes `tool_calls`, on any config** (spec finding 5). `StorytellerAgent.run_turn` handed any `tool_calls` array a reply carried to `tool_dispatcher.execute_tool_calls`. Unsamplable under the turn grammar, it was live under `structured_output: off` -- and under `auto` whenever the probe failed -- so a narration turn could move the player through the very channel AGENTS.md rule 1 forbids. The call is deleted: the only receipts a turn carries are the engine's (the resolved intent, Phase A's). The dispatcher keeps its production caller, the Assistant (`tests/test_narration_tool_calls.py`, which fails on v0.18.0).
- **A malformed `ledger_delta` crashed the turn after it committed.** Under `structured_output: off` a reply carrying `"facts": [42]`, `"names": ["Maris"]` or `"npc_disposition": [["maris", 3]]` raised `AttributeError` in `apply_ledger_delta`, and a due day or a disposition of `Infinity` (which `json.loads` reads) raised `OverflowError`. `conform` now cleans the shape, and `apply_ledger_delta` type-guards every entry besides, skipping and logging a malformed one (`tests/test_turn_conform.py`).
- **`conform` dropped ledger entries the ledger accepts.** It held `ledger_delta` to the schema's stricter wording, so a fact written as plain text, a fact whose text was a number, and a due day of `"3"`, `3.0` or `3.7` were lost before `apply_ledger_delta` -- which takes all of them -- could read them. It now accepts exactly what the ledger accepts (`tests/test_turn_conform.py`, each shape applied both ways and the ledgers compared).
- **The ledger recorded a promise of nothing.** `StoryLedger.add_promise` took empty or whitespace text and left a blank promise owed; it now refuses it (returns None), `apply_ledger_delta` reports nothing for it, `conform` drops it, and a thread whose terms are blank seals its promise under its fallback wording (`engine/game/threads.py`).
- **An Ollama context taken from `llm.declared_models` lost its provenance.** The declared context became the model's `num_ctx`, which discovery records as the loaded number, so `apply_declared` saw it filled and `ModelInfo.declared_fields` never said `context`. It says so now when the declaration set the number -- not when the trained window capped it (`tests/test_llm_discovery.py`).
- **`tests/conftest.py::llm_server` leaked its model server into the next test.** Its teardown's cache reset ran while the config directory still pointed at the test's own `local.yaml`, so every cache reloader -- and the config singleton -- was rebuilt from it, and a test after it (`test_conftest_guard.py`, when ordered after `test_turn_conform.py`) saw a vLLM config. The fixture now puts the real config back before the reset, and restores the singleton it found.
- **A non-JSON `/api/show` body cost every Ollama model.** A 200 with an HTML page (a proxy's) raised a `ValueError` past the per-model skip, and discovery lost the whole list; it now skips that model only (`tests/test_llm_discovery.py`).
- **A key set only in the environment was ignored.** README and `default.yaml` said `${file:lmstudio.txt}` fell back to `LMSTUDIO_API_KEY`; it returned the default whenever the file was absent, so every request went out without the key. The secrets chain above makes the fallback real (`tests/test_config_secrets.py`).
- **LM Studio's key went to every server** (the release's final review). The chain as first shipped read `lmstudio.txt` and `LMSTUDIO_API_KEY` whatever `llm.provider` said, so an owner who kept LM Studio's key there and pointed the engine at a remote `openai_compat` host sent that host LM Studio's key as its bearer token (AGENTS.md rule 5). Those two sources now answer only while the provider is `lmstudio`; any other server reads `llm_api_key.txt`, `CLOCKWORK_LLM_API_KEY` or an explicit `llm.api_key`. LM Studio's own chain, and so its golden, is unchanged (`tests/test_config_secrets.py::test_lm_studios_key_is_never_sent_to_another_server`, which fails on the chain as first shipped).
- **The tests' live-call guard skipped a URL with no port**, so a hosted `https://…` model server was not guarded at all, and two of the keys it read had never existed. It reads `llm.base_url` and the model server's health URL, on the scheme's default port when none is given, and refuses a guarded host by NAME before it is resolved (checked only at `connect`, a remote name arrived as an IP and never matched) (`tests/test_conftest_guard.py`).
- **The live-call guard left the other servers' ports open, and was frozen at import.** It guarded only the configured URL, read once when the tests were collected, so a test reaching vLLM on 8000, llama-server on 8080 or Ollama on 11434 was not refused. It now also guards every provider's default URL, and reads the endpoints each time it checks (`tests/test_conftest_guard.py`).
- **A `config/local.yaml` that is not UTF-8 answered the Settings panel with a 500**: `_read_local` caught a parse error but not a `UnicodeDecodeError`. It is refused like a file that does not parse, and nothing is saved (`tests/test_settings_llm.py`).
- **A config reload kept the compat client**, and with it the previous base URL and API key, until the process restarted: a Settings save or a game swap now rebuilds it (`engine/games/caches.py`). The old client is released, not closed, so a turn still streaming through it finishes; it closes once nothing holds it.

## [0.18.0] — 2026-09-29

**HUE & CRY: the thief policy, and burglary pays**, the sixth of the v1.0
stages. `scripts/simulate.py --game hue-and-cry` runs the story's own
harnesses from the repo's balance entry point -- the heister by default,
any of the endings harness's eleven policies, the five thieves the agenda
collisions are measured over, or the living policies -- and every other
route prints byte-for-byte what it printed before, pinned by golden copies.
The agendas' collisions with the player are measured for the first time:
the Magpie robs a house the player cased on 36% of runs, true night-time
co-presence is rare (4.5%), and Ardane's net falls on a thief carrying hot
goods on 84%. The two measurements earlier releases left for this one are
made. The fencing burglar -- the first policy in any harness that lives on
its hauls -- found that the fences paid a quarter of a haul's value, so a
burglar lived no better than a purses-only pickpocket; **by the owner's
decision burglary now pays**: the fences' spreads and cuts are raised
(content, `data/tables/trade.yaml`) so a hot haul fetches 0.53 (Pell) and
0.63 (Marrow) of its value, the burglar keeps 7.25 of 14 days against the
careful pickpocket's 4.33, and the honest porter, at 13.05 and no deaths,
stays the safe road. With that pay, welshing on a fence's credit costs a
burglar more than it gains (fewer kept days, 0.7 more deaths a run, about
30 crowns less fenced), which is where v0.15 said its cost would fall. The
careful pickpocket still starves, all of it hunger, by the owner's v0.14
decision -- measured and not tuned -- and a careful thief who takes a
porter's shift when hungry keeps 11.9 days. Raising the fences' pay opened a
lockpick money loop at the Porters' Hall bench; the picks' registry value
drops to 6 and two guards now check every recipe against every counter,
haggled to the cap. No engine code changed: the release is harnesses,
measurements and HUE & CRY content.

### Added

- **`scripts/simulate.py --game hue-and-cry`: the thief policy** (v0.18 T1).
  The dispatcher refused every graph story but the flagship; it now routes
  HUE & CRY to the story's own harnesses and re-implements none of them.
  Every policy is a class in `scripts/simulate_endings.py`, played through
  its `play` over `--runs`/`--seeds` seeds from `--seed` (default 40 from 0,
  that harness's own) for `--days` days (default: to the fair's last day +
  2). `--policy thief`, the default, is `simulate_endings.THIEF_POLICY`, the
  heister -- the one policy there that burgles for its own sake; the
  investigators burgle to follow a trail, the loyalist for the Company, and
  the reckless thieves only lift purses. `--policy all` runs all eleven, and
  any one may be named; `--json` prints the raw report. One report per
  policy: simulate_endings' own table (endings, lock days, the fair, arrests
  and days served, the jailbreak, the heist, the barge, the trail) plus a
  `thief` block read off each finished run -- the worst wanted band at the
  end, jobs tried and carried out and the loot's value, clues, deaths and
  respawns, crowns lifted from purses and the gold in hand. Kept days come from
  `scripts/simulate_labour.py`, because the endings harness feeds its thief
  and keeps every day by construction: a `living` block, that harness's
  careful pickpocket paying for its own bread and bed over the same seeds
  and days (agendas off, its own default). The harness seams are small and
  default to what they did: `EndRun` gains the fields `_play` reads at the
  end (`summarise` ignores them), `play(days=)` cuts the horizon, and
  `simulate_labour.measure(first=)` starts the seeds elsewhere; every
  earlier table is unchanged. Nothing is saved (every player is
  `simulate_law.Thief`, whose session store is `_KEEPS_NOTHING`; tested
  through the CLI). neon-city, the-long-con and dev-story are still
  refused, and the refusal now names the overhaul that gives each a harness
  (v0.24.0, v0.25.0, v0.26.0). With no `--game`, the flagship by name, or a
  deck story, `simulate.py` prints byte-for-byte what it printed before:
  `tests/test_simulate_thief.py` holds golden copies captured at the commit
  before the route (a flagship `--policy all` and `cautious`, and the
  Garden, JSON and prose), and replays `--game hue-and-cry` from its seed.
  The flagship's `--policy` is checked after dispatch rather than by
  argparse, so its `--help` text changed; its output did not. Measured, 40
  seeds x 14 days (`simulate.py --game hue-and-cry`): the heister locks The
  Legend on 20% of seeds (8 of 40, day 10, as simulate_endings' table),
  carries out 2.4 of 3 jobs a run for 32.27 crowns of loot it never sells,
  finds 0.57 clues, is never arrested and never dies, and ends `sought` 9,
  `wanted` 15, `hunted` 16 with 2.48 crowns in hand; the careful pickpocket
  keeps 31% of its days (fed 54%, roofed 64%) and dies 2.90 times a run,
  95% of runs reaching 0 hp at least once (restated in T3 fix round 2 at
  the fences' new pay; at T1 it was 30%, 53%, 2.92 and 97.5%) -- the
  owner's v0.14 pressure, reported and
  not tuned.
- **Agenda collisions, measured** (v0.18 T2): where the Magpie, Captain
  Ardane and Silas Crook meet the player, read from state with nothing new in
  the engine -- the agenda pass's `hits` (stamped `agenda`, `hour`,
  `deed_id` since v0.16), the custody log (`law.held_at`), the clocks' beat
  flags, and the houses the player cased or opened a job on, which the
  harness timestamps after every action because the engine keeps no hour for
  either. `scripts/simulate_endings.py` defines seven kinds
  (`COLLISIONS`) and reports them per policy (`summarise_collisions`);
  `simulate.py --game hue-and-cry` prints them as a `collisions` block, and
  `--policy thieves` plays the five they are measured over
  (`THIEF_POLICIES`). No policy reads any of it. Not the same thing as
  `scripts/simulate_agendas.py`'s `collision_rate` (a share of the player's
  JOBS on a house an agenda had already robbed): these are per-run meetings
  of every kind, and both harnesses say so. The kinds:
  `magpie_on_your_house` -- the Magpie robs a house the player cased or
  opened a job on, before or after (its day: when both had happened);
  `same_night` -- co-presence: the player cased or opened a job on that
  house in the night hours (20:00-05:00, the engine's own `night` daypart)
  of the night the Magpie robbed it; `cased_the_same_day` -- the looser
  span, any hour of the same noon-to-noon day; `robbed_while_held` -- a
  Magpie robbery that filed a deed while the watch held the player, the
  alibi's source; `net_on_a_marked_thief` -- Ardane's doubled watch or
  sworn warrant stands while the player carries hot goods or is `sought` or
  worse; `net_on_hot_goods` -- the same net while the player holds stolen
  goods still hot, whatever the band; `split_on_a_sworn_thief` -- Silas
  splits the Company while the player is sworn to it. Measured,
  `simulate.py --game hue-and-cry --policy thieves --seeds 40 --days 14`
  (agendas on; share of runs, mean first day):

  | Collision | heister | investigator_a | investigator_b | investigator_c | loyalist | all 200 |
  |---|---|---|---|---|---|---|
  | Magpie on your house | 10% (d2.8) | 60% (d8.5) | 52% (d8.8) | 55% (d8.9) | 0% | 36% (d8.4) |
  | same night (night hours) | 0% | 8% (d7.0) | 8% (d8.0) | 8% (d8.0) | 0% | 4.5% (d7.7) |
  | cased the same day | 0% | 18% (d7.3) | 12% (d7.4) | 15% (d8.5) | 0% | 9% (d7.7) |
  | robbed while held | 0% | 18% (d5.7) | 20% (d8.8) | 15% (d9.3) | 0% | 10.5% (d7.9) |
  | Ardane's net on a marked thief | 100% (d8.3) | 92% (d8.0) | 90% (d8.3) | 90% (d8.3) | 85% (d7.9) | 92% (d8.2) |
  | Ardane's net on hot goods | 92% (d8.1) | 92% (d8.1) | 88% (d8.5) | 85% (d8.6) | 62% (d7.1) | 84% (d8.1) |
  | Silas's split on a sworn thief | 30% (d7) | 10% (d7) | 20% (d7) | 20% (d7) | 45% (d7) | 25% (d7) |

  The Magpie was there first in 101 of the 122 house collisions: it robs
  shining tier 2-4 houses, and the investigators' casing sweeps each
  district's houses in id order (`simulate_acts.Investigator.next_to_case`),
  so they walk into houses it has already emptied; the heister's small
  houses and the loyalist's Silk Row job rarely or never cross it. True
  co-presence is rare: half of the same-span meetings (9 of 18 runs) had
  the player at the house in the night hours. A robbery while held comes
  about three to a held run (0.53 a run over 17.5% of investigator_a's
  runs). Ardane's net always meets a thief under the doubled watch (clock
  6), never first under the warrant; the marked-thief kind is near certain
  because the Magpie's own reports make nearly everyone `sought`, so the
  hot-goods kind is the one that says what the player did -- 84% of runs,
  the loyalist least (62%). Silas's split lands on day 7 whenever it lands (his
  clock's own pace), so the sworn thief meets it before the fair. Replay:
  the JSON of two runs is byte-identical. `tests/test_simulate_thief.py`
  pins the definitions on hand-built records and these rates, loosely and
  with floors as well as ceilings, over the first 8 seeds.
- **The burglar's credit, and the careful pickpocket** (v0.18 T3): the two
  measurements the owner's v0.14 and v0.15 decisions left for this release.
  `scripts/simulate_labour.py` gains four policies, and
  `simulate.py --game hue-and-cry --policy living` runs them beside the
  honest porter and the careful pickpocket (`LIVING_POLICIES`, agendas off,
  that harness's own default):
  - `burglar`, the **fencing burglar** (`FencingBurglar`), the first policy
    in any harness that turns loot into bread. It pays its own way like
    every policy there. Each day it breakfasts on the quay and robs one
    tier-1/2 house it has not tried: cased to two facts, waited on until
    the casing board says nobody is home (never past 20:00), and burgled
    simulate_jobs' careful way. It pays for no flashback that would leave
    it short of a night's bed and the next day's bread. It sells the haul
    to Pell Hollis when she opens and to Marrow at five, only to a fence
    (an honest counter reports a hot offer), and buys lockpicks once it can
    spare them.
  - `burglar_pell` and `burglar_marrow`: the same burglar, taking that
    fence's line when its purse is lean and **never repaying it**. This is
    the welsher the v0.15 decision named.
  - `careful_porter`: the careful pickpocket, plus a shift on Dock Mag's
    gang on any morning it is still `hungry` after breakfast or holds less
    than a night's bed and the next day's bread.

  Every run now also logs how each death happened
  (`simulate_law.cause_of_death`, read before the respawn): the clock's
  hour is hunger, an encounter round the street, and held is custody
  whoever asked; the terminal death is the fair, and a job stage or a card
  are named for themselves. The report gains `death_causes`,
  `deaths_by_day` and `first_death_day`. It also reads the hauls and the
  loot still unsold at the end, kept days counted as DAYS
  (`kept_days_per_run`, as v0.15's credit tables), and the endings open
  when the run is over. The policies act on what a player sees (an AST
  guard over the new classes). Nothing in those changes moved an earlier
  policy's numbers; the fences' new pay (Changed, below) moved some, and
  says which.

  Measured with the fences' new pay, 40 seeds x 14 days, flophouse,
  agendas off (`simulate.py --game hue-and-cry --policy living --seeds 40
  --days 14`). The same policies before the fences were made to pay are
  in brackets.

  | policy | kept days of 14 | deaths / run | earned / day | fenced / run (loot taken) | loot unsold at the end | collectors met | end gold |
  |---|---|---|---|---|---|---|---|
  | porter (honest) | 13.05 | 0 | 2.35 cr | -- | -- | -- | 5.83 |
  | careful (purses only) | 4.33 (4.20) | 2.90 (2.92) | 1.78 cr (1.54) | -- | -- | -- | 6.90 (3.80) |
  | **careful_porter** | **11.88** (11.88) | **0.03** (0.03) | 2.54 cr (2.45) | -- | -- | -- | 5.78 (4.55) |
  | **burglar** (never borrows) | **7.25** (4.75) | 0.70 (1.43) | 3.71 cr (1.39) | 51.7 (99.4) [19.3 (85.1)] | 3.0, 22.5% of runs (2.4, 15%) | -- | 13.32 (1.27) |
  | **burglar_pell** (welshes) | **6.62** (5.42) | 1.43 (1.90) | 1.43 cr (0.55) | 19.7 (100.0) [7.6 (92.7)] | 61.7, 95% (59.6, 97.5%) | 2.05 (2.02) | 2.33 (0.03) |
  | **burglar_marrow** (welshes) | **6.65** (5.33) | 1.40 (1.77) | 1.61 cr (0.57) | 22.4 (99.1) [7.8 (91.8)] | 57.1, 92.5% (58.3, 87.5%) | 1.70 (2.25) | 3.83 (0.05) |

  `fenced / run` counts only what the counters paid for stolen units (fix
  round 1; the earlier column counted every sale, which for these burglars
  was the same thing).

  **Burglary now beats pickpocketing; honest work stays the safe road.**
  The fencing burglar keeps 7.25 of 14 days against the careful
  pickpocket's 4.33, dies 0.7 times a run against 2.9, and earns 3.71 cr a
  day against 1.78. It ends with 13.3 crowns, and 55% of runs buy
  lockpicks. The honest porter still keeps the most days (13.05) and never
  dies, on 2.35 cr a day. So burglary pays better and lives worse: it does
  not make honest work pointless. The burglar's lost days are hunger: 28
  deaths over 40 runs (fix round 2 logs each death's gold and place). 17 of
  the 28 came with no coin in hand, and 17 came at 04:00-06:00 in its bed
  in the Snuffs, before the quay's breakfast (24 of 28 in the Snuffs). The
  11 that held coin held 1-12 crowns, 9 of them in that same pre-dawn bed:
  its two carried meals (`STOCK`) were gone before first light, and no
  counter was open. So it starves between hauls more often than with a
  full purse -- the lean nights after a day with no job carried out.

  **Welshing now costs a burglar more than it gains.** Paired by seed
  against the burglar who never borrows, over 14 days:
  - Kept days move -0.62 (Pell) and -0.60 (Marrow). Each is under 1.3
    standard errors, so nothing is gained. Compare the purses-only
    pickpocket, which still gains +3.1 and +1.2 over 10 days.
  - Deaths rise +0.72 and +0.70 a run (5.5 and 4.4 standard errors).
  - It ends 11.0 and 9.5 crowns poorer. Only one seed of 40 ends richer,
    and that is Pell's.
  - Every line struck breaks, and then neither counter buys. The fences
    pay 19.7-22.4 crowns a run instead of 51.7, a loss of about 30 crowns
    against an advance of 10 (Pell) or 5 (Marrow).
  - The hauls after the break stay in its pockets: 57-62 crowns of
    registry value at the end, in 92.5-95% of runs.
  - The collectors find it about twice a run.

  Over 10 days the advance still front-loads bread, and the welsher keeps
  more days: +0.48 (6.28 against 5.80) and +0.40. By 14 days the shut-out
  has cost more than the advance bought.

  **The owner's v0.15 decision, restated with the numbers.** Welshing on a
  fence's credit still nets a purses-only pickpocket kept days: +3.1 on
  Pell's advance and +1.2 on Marrow's slate over 10 days. Those gains are
  unchanged by the new fence pay (5.75 against 2.62, and 3.85 against
  2.67). v0.15 said the real cost would fall on a thief who needs a fence,
  and it does. Over two weeks, the fencing burglar who welshes keeps fewer
  days, dies 0.7 more a run, and loses about three times the advance in
  fence pay. The credit lines are unchanged.

  **The careful pickpocket, broken down** (the owner's v0.14 pressure;
  reported, not tuned). All its deaths are hunger: 2.90 a run, 2.92
  before the new fence pay. None happened in the street, in the cells or
  at the fair. They come at 05:00 in its bed and at 21:00, while it waits
  in the Snuffs for the night's purse. Before the new pay, that split was
  62 and 55 of 117. The first death falls on day 6.2 on average and never
  before day 5. The fences' new pay reaches it only through the cheap
  goods in its marks' purses. It earns 1.78 cr a day instead of 1.54, but
  it banks the difference (6.9 crowns at the end) instead of eating it,
  so it keeps 4.33 days instead of 4.20.

  **A careful thief who adapts keeps fed.** On a hungry or lean morning it
  takes a porter's shift (0.74 a day) and still lifts purses every run. It
  keeps 11.9 of 14 days, 1.2 behind the honest porter, and dies once in 40
  runs. So purses-only starvation is the pressure the owner chose, not a
  wall: the living exists one shift away.

  Replay: two `--policy living` JSON runs through the CLI are
  byte-identical. `tests/test_simulate_thief.py` pins the headlines over
  the first 8 seeds x 14 days (one module fixture, about 4 minutes)
  and replays a welsher's run from its seed, field for field.

### Changed

- **HUE & CRY's fences are made to pay** (v0.18 T3 fix round 1, the
  owner's decision; content, `data/tables/trade.yaml`). A fence prices a
  stolen unit at value x her sell spread x her fence cut
  (`engine/game/trade.py`, unchanged). The spreads were 0.55 (Pell) and 0.4
  (Marrow), and the hot cuts 0.45 and 0.7. So a hot haul fetched 0.25 and
  0.28 of its registry value, about 4 crowns for a 15-crown haul, though
  `data/economy.yaml`'s lockpicks note priced it at "7 to 10 at a fence
  once it is hot". That note read the cut as the whole price and left out
  the spread. The fencing burglar measured the gap: it lived no better
  than a purses-only pickpocket.

  Neither lever alone reaches the range. At Marrow's 0.4 spread, even a
  cut of 1.0 pays 0.4. At Pell's 0.45 cut, the spread would have to top
  1.0, paying more than face for a clean thing. So the spread is the lever
  that was wrong: a fence whose business is buying paid less for a clean
  thing than an honest counter's 0.5. The cuts move only as far as keeps
  each fence's shape.

  | fence | spread (was) | cut hot / cool (was) | hot / cool of value (was) | a 15-cr haul hot |
  |---|---|---|---|---|
  | Pell Hollis | 0.75 (0.55) | 0.7 / 0.95 (0.45 / 0.8) | 0.53 / 0.71 (0.25 / 0.44) | ~7.9 |
  | Marrow | 0.7 (0.4) | 0.9 / 0.92 (0.7 / 0.85) | 0.63 / 0.64 (0.28 / 0.34) | ~9.5 |

  Pell is still the better buyer once a thing has cooled, and Marrow the
  better for tonight's haul. Measured, the fencing burglar sells at 0.54 of
  what it sells, and the picks are two good nights, as the note always
  said. The note is corrected.

  The spread is capped by the Porters' Hall bench, because a fence pays
  the spread for a clean thing too, and the lockpicks' registry value
  drops from 10 to 6 (`data/items/tools.yaml`) so the bench cannot mint
  coin, even argued to the haggle cap. The fences now pay 4 for a set, 5
  haggled; Dock Mag pays 3 either way. A set from bought makings costs 7.25
  at +0 craft and 6.63 at +2, the story's best (skills.yaml's degrees
  note), or 5.92 haggled.
  - At a 0.8 spread Pell paid 8 for a set and the bench minted a crown
    a set: `test_no_workshop_recipe_turns_bought_inputs_into_profit` caught
    it, and so her spread is 0.75. That test is now held at +2 craft.
  - `test_no_workshop_recipe_is_a_money_loop_haggled_to_the_cap` checks
    every recipe against every counter at the haggle cap (20 points on
    both sides) and +2. It failed at value 9, where a set haggled from the
    bench for 5.92 sold to Pell for 8.
  - The value is the lever because it prices only the picks' own resale.
    No house holds a set, and Marrow's counter names its own 15, so the
    fences' pay for a haul is untouched. A dearer tang barely helps: a
    haggle rounds 7 and 8 alike to 6, and the 11 that would close it makes
    a bench set cost more than 60% of Marrow's 15. Cutting the spreads
    under 0.56 would undo the fence pay.
  - Marrow still sells the picks for 15, so "two good nights" holds.
  - The burglar keeps its picks and no house holds any, so no measured
    number moved (re-run at 40 x 14 below).

  What it moved, old against new, every harness re-run at its default:
  - `simulate_jobs`, `simulate_hoard`, `simulate_endings` and
    `simulate_scrounge` print byte-identical JSON: nothing their thieves
    sell is priced by the new numbers (the jobs, hoard and endings thieves
    keep what they carry out).
  - `simulate_labour` over 10 days: the porter and the dipper are
    identical. The scrounger earns 1.11 cr a day (was 1.10). The careful
    pickpocket earns 1.76 (was 1.50) and keeps 2.67 days (was 2.55). Its
    credit gains are unchanged: Pell +3.1 (5.75 against 2.62, was 5.65
    against 2.50) and Marrow +1.2 (3.85 against 2.67, was 3.75 against
    2.55).
  - The burglars over 10 days: the non-borrower keeps 5.8 (was 4.1) and
    the welshers 6.3 and 6.2 (were 5.4, 5.2).
  - Every published v0.15 welshing statement about the pickpocket still
    holds.
- **`simulate.py` refuses flags a route does not read** (v0.18 T2): any
  `--policy` on the deck walker (it has none), and `--days` outside
  hue-and-cry (the flagship plays `--turns`, a deck story `--max-days`).
  Both were silently ignored after T1; the golden no-drift outputs are
  unchanged. The hue-and-cry prose report's header now says `(agendas on)`,
  and a golden mismatch names its re-capture command and the CHANGELOG
  obligation.

## [0.17.0] — 2026-09-28

**HUE & CRY: Act III and the eight endings**, the fifth of the v1.0 stages,
and the release that makes the story finishable. The Hanging Fair comes to
Gallows Green on days 10-12 and opens Act III: the ballad, the Showing of
the Flame, the Everflame's heart on the palace steps to watch or to steal,
and a gallows on the last morning for the thieves the Watch saved up for it.
All eight endings the design names are declared, each with Speak/Act/Seal
and an epilogue card, each through a door that locks it by name and opens
only while it is earned: Cleared, A Lantern, Honest After All, Partners, The
Legend, Guildmaster, The Dapper's City, and The Rope, the fail-forward.
HUE & CRY ships `death.yaml` at last: an ordinary hp 0 respawns in the
Snuffs (still held, if held), and only a death in the cells during the fair
is The Rope. The cells gain a jailbreak, one try a day, and a sentence now
stops when a scene falls due in the middle of it. The engine seams are
generic and opt-in -- `respawn.in_custody`, `held_before_event`, `retry:
next_day` on a set-piece, labour `effects`, a quest stage's `refusals`,
`wanted {own}`, `committed_deed` -- and a story that declares none of them
builds the turns it built before. The validator now reads set-pieces, the
events a condition names, a `report`'s deed and every cut the loader makes
to authored text; that last check found 28 cards and a beat in two stories
whose tails the narrator had never read, so authored text gets its own cap
(1500) and those tails now reach the prose (The Wicked Garden's CHANGELOG
lists them) -- all but the author's notes among them, which moved to YAML
comments. A committed harness, `scripts/simulate_endings.py`, plays
eleven policies to the ending each run locks: every ending is reached by the
policy that plays for it, the fair stays on day 10, nothing was tuned, and
three of its findings went to the owner -- Honest After All means no
thieving at all, Guildmaster waits for the fair, and Partners gains a door
after it. Where a harness table moved, it is restated here with its
measurement; every other re-ran byte-identical.

### Added

- **Set-pieces are validated with the rest of a story's content.**
  `validation.check_set_pieces` (so `scripts/doctor.py` and
  `scripts/validate_content.py` both run it) reads `paths.challenges` and
  reports each set-piece whose `location_id` is not in the graph, whose
  `requires:` the grammar cannot read, whose `requires_flags` /
  `forbids_flags` are not lists of flag names or whose `grants_flag` is not
  one, whose `challenge` the spec validator rejects, whose outcome applies an
  effect no set-piece may, or which carries `release` anywhere but a
  challenge's success outcome (a `reward`, or a dice-table row). Missing and
  duplicate ids are reported too. The rules live in
  `set_pieces.set_piece_problems`; the runtime loader is unchanged. Every
  shipped story validates clean.
- **A per-ending test driver**, `tests/endings_driver.py`
  (`drive_ending(slug, ending_id, door, setup=None, *, state=None, seed=7,
  location_id="")`): one ending, through its real door (`Door.quest`,
  `Door.card`, `Door.set_piece`, `Door.death`), to `endings.locked` and that
  ending's epilogue card. `tests/test_finales.py` registers doors per ending
  (`ENDING_DOORS`), and a story in `COMPLETE_DOORS` must register one for
  every ending it declares. Proved on HUE & CRY's evening barge and the
  Wicked Garden's F3 finale card.
- **HUE & CRY: The Rope and death.yaml** (content; the story's CHANGELOG has
  the prose and the full table). `the_rope` is declared and is the
  fail-forward. Ordinary hp 0 respawns on Old Nance's step in the Snuffs,
  and a thief who dies held wakes still held. Dying held while the Hanging
  Fair is on is terminal and locks The Rope. Measured at 40 seeds x 10 days
  (simulate_labour): the careful pickpocket still reaches 0 on 95% of seeds,
  now ~1.9 respawns a run, and keeps 26% of days instead of 7%. The porter,
  scrounger, streets, jobs and acts tables are unchanged, since none of them
  dies. Welshing's gain over never borrowing, accepted by the owner for
  v0.15, shrank over the 10 flophouse days from about +4.7 kept days to
  +3.1 (Pell) and from +2.4 to +1.2 (Marrow). The credit lines did not
  change: the respawn keeps the no-credit baseline alive. v0.18.0's
  re-measure should start from these figures.
- **`respawn.in_custody` in `death.yaml`: a death in the cells can leave the
  player held** (opt-in). By default a respawn releases a held player and
  carries them to `respawn.location_id`. A story that declares
  `respawn.in_custody` (`true`, or a mapping of respawn keys laid over the
  respawn's -- a `text`, `effects`) respawns a player held AT THE MOMENT OF
  DEATH at the Law's `arrest.gaol`, the custody record untouched, so the stay
  goes on and ends the usual way (paid, served or broken out); a repeatable
  deck keyed on `in_custody` is not dealt twice, since the stay never ended.
  The death record gains `kept_in_custody: true`. A `location_id` inside the
  block is refused (the gaol is where a held player wakes). A story that
  does not declare it respawns byte-identically -- asserted by a digest of a
  held player's respawn measured before the change, alongside the shipped
  stories' existing death digests. HUE & CRY opts in (the owner's ruling):
  dying is not a way out of the cells.
- **The HUE & CRY harnesses count deaths.** `simulate_law.counting_deaths()`
  wraps `encounter.check_death` for a run and counts every death it handles
  (`simulate_law.deaths(state)`); simulate_law, simulate_labour,
  simulate_scrounge, simulate_streets, simulate_jobs and simulate_acts each
  run under it and report `runs_with_a_death` (and `deaths_per_run` where it
  reads). Since HUE & CRY ships death.yaml a death respawns inside the very
  hour that reached 0, so the sampled `min_hp` alone no longer sees it;
  simulate_labour's `runs_at_zero_hp` now counts a run that died.
  `simulate_hoard.severity_sweep` now feeds its idle thief each morning. It
  measures a file cooling, and unfed it starved by day three; a respawn's
  move to the Snuffs then shifted the band it read. Its recorded
  table is reproduced exactly.
- **`{held_before_event: <event id>}`, a Law predicate** in the shared
  condition grammar (`engine/world/law.py`, registered beside `in_custody`;
  an agenda gate may use it only with a Law). True while the player is held
  in a stay whose `since_hour` is at or before the midnight the live event
  started on; false when free, with no Law, when the event is not active,
  and for a pre-v0.16 custody record with no `since_hour`. It answers "was
  the watch already holding the player when this event began?", which
  `in_custody` plus `event_active` cannot: HUE & CRY's gallows hangs the
  thieves the Watch saved up for the fair, not one taken while it is on.
- **HUE & CRY: the Hanging Fair and Act III** (content; the story's CHANGELOG
  has the prose). The story's first declared world event, `hanging_fair`
  (days 10-12 on Gallows Green), forces the fair deck (`fair_day`, dealt
  once on the Green: the Showing of the Flame, and the Everflame's heart as
  a severe stealth roll) and opens Act III (`the_hanging_fair`). The gallows
  deck (`the_gallows`) is The Rope's hanging door, dealt at nine on the
  fair's last morning to a thief held since before it began. New: the
  `everflame_heart` item, a `relic` tag no counter deals in, and the
  `sacrilege` deed (severity 5). The fair deck's header reserves four card
  ids for v0.17's remaining ending doors.
  Measured at 40 seeds against the commit before it: `simulate_agendas`
  (all policies, 10 days) is byte-identical but for wall-clock timing;
  `simulate_acts` (12 days) moves only where an investigator crosses the
  Green during the fair and answers its deck (one more patrol roll per
  card): alibis presented 0.175/0.2/0.15 -> 0.125/0.15/0.125 by opening,
  houses cased 7.72/7.53 -> 7.70/7.50 (a/b), clue jobs 3.48 -> 3.42 (c).
  Unmasking, namings, min hp and deaths are unchanged.
- **The validator checks the events a condition names.**
  `validation.check_event_references`: an `event_active`, `event_seen`,
  `held_before_event` or `days_since_event: {event}` naming an event the
  story never raises -- no `world_schedules` event, engine slot block,
  procgen festival or `event_id` its own content emits -- is an error, since
  the predicate is false forever. Every shipped story validates clean. A
  validator run now parses each YAML file once (`_read_yaml` memoised for
  the length of one `StoryValidator.run`), so the new check costs nothing
  measurable: flagship 0.83s, Garden 0.82s, HUE & CRY 0.67s a run, against
  1.9 / 2.4 / 1.5s with the check and no memo.
- **HUE & CRY: the jailbreak** (content; the story's CHANGELOG has the
  prose). The story's first `paths.challenges`: two skill gauntlets in the
  Lantern House cells (`data/challenges/lantern_house.yaml`), offered only
  while held. Success is a `release` and a fresh `escape` report (a new
  deed, severity 4, measured below); failure a hiding (`hp -3`) and no
  second try until the next day (`retry: next_day`, below). On the Hanging
  Fair's last morning it is the only way past the gallows for a thief who
  cannot pay.
- **`retry: next_day` on a set-piece** (opt-in; `engine/challenges/
  set_pieces.py`). A FAILED piece that declares it is not offered again on
  the world day it failed: `resolve` stamps the day of the attempt under
  `set_piece_failed_on_<id>` through the `flag` effect, and `is_available`
  compares it with today; midnight reopens it. The validator reports any
  other `retry` value. A piece without the key is offered again at once, as
  before, so no flagship set-piece changes. Why: a challenge takes no time,
  so HUE & CRY's break-out could be rolled again inside one turn until hp
  ran out, and 37 of 40 careful thieves walked out of every stay (review of
  v0.17 T4); one try a day brings it to 13 of 40 (below).
- **The validator checks a `report`'s deed, guise and jurisdiction, and
  refuses engine-only effects,** in every file a story's `paths.*` resolve to
  (`validation.check_law_effects`): a `report` naming one the law file does
  not declare is refused at runtime and files nothing, so a set-piece's or a
  card's report with a typo did nothing, silently (a value holding `{` is an
  agenda placeholder and left to the agendas loader). And an effect of an
  `effects.ENGINE_ONLY_EFFECTS` kind -- `custody_served`, below -- is an
  error anywhere in a story; the agendas loader refuses it too
  (`agendas.BOOKKEEPING_EFFECTS`), and no bounder admits it, so a card, a
  thread or a set-piece drops it. Every shipped story validates clean.
- **The law harness counts what a served day costs.** `simulate_law` records
  `clock.advance_time` calls per day served (`max_advances_per_day_served`:
  3.0 in HUE & CRY), and `test_a_sentence_never_kills_and_a_day_is_cheap`
  holds that at 4 or fewer instead of a 1.0s-a-day wall-clock guard that sat
  inside the owner's machine noise (0.7-1.25s between identical runs); a 3s
  backstop stays. `--break-out` has a held thief try the jailbreak first and
  reports attempts, escapes, hidings and the Wick's band as it walks out.
  Measured, 40 seeds, 10 days, one try an arrest (a failure closes it for
  the day, and the thief then pays or serves): 13 of 40 careful thieves
  taken off the barge walk out (0.33 a try), 16 of 43 reckless arrests
  (0.37); before one-try-a-day it was 37 of 40 (103 tries) and 54 escapes
  in 144 tries. `escape` at 3 leaves a quietly-taken thief `noticed` walking
  out and forgotten by morning, at 4 `sought` walking out and `noticed`
  three mornings on, at 5 `sought` and below `sought` on 91% of seed-days
  instead of 100% -- 4 ships (the table is in law.yaml's header; measured
  before one-try-a-day, and re-measured at 4 after: every escape still
  walks out `sought`). Without the flag
  nobody breaks out: `simulate_law` (every policy) and `simulate_acts`
  (every opening) are byte-identical to the commit before but for the new
  key and wall-clock timing.
- **A labour posting can leave a record: `effects:` on a `labour.yaml` job**
  (opt-in; `economy.work`). Authored effects, each row optionally
  degree-gated with `degrees:` as `in_kind` and `reputation` rows are, applied
  through `effects.apply_effect` after the wage and listed on the receipt's
  `effects`. The shift cap's markers expire with the day, so nothing kept a
  record that the player had ever worked; HUE & CRY's four postings now write
  `honest_wage_earned` on the degrees they pay, and its Honest After All
  reads it. The validator's two-direction flag sweep counts these rows as
  writers (`StoryValidator._labour_flags_written`), so an ending may read a
  flag only a shift writes; a posting with no `effects` writes exactly what
  it did (no other story declares one).
  The validator checks each row (`_check_labour_effects`): a known effect
  type, fields that agree with it, and `degrees` naming only the job's
  `pay` degrees.
- **A quest stage can say why it will not close: `refusals: [{when, text}]`**
  (opt-in; `QuestEngine.stage_refusal`, the shape a thread's and a bed's
  refusals already use). While one holds, the narrator's objective line
  reads `<quest> - <objective> (Not yet: <text>)`, and the stage's own
  `narrative_flags` leave the narrator's vocabulary
  (`allowed_narrative_flags`, so the `flag` intent's enum and
  `set_narrative_flag` too): the prose cannot report as done a step the
  engine will not close, and a player who tries is answered with the reason
  (audit question 2). It gates nothing itself -- `complete_when` does. The
  validator (`_check_stage_refusals`) wants a `when` and a `text` on every
  row, a `when` the grammar reads, and no ledger predicate (the objective
  line is built with none). A stage without refusals is unchanged, line for
  line; only HUE & CRY's evening barge declares them.
- **`wanted {..., own: true}`: your own deeds only** (opt-in; the `wanted`
  predicate, `law.filed_score/wanted_score/wanted_band(own=)`). Skips every
  report row the agendas pass stamped (`agenda`/`hour`) -- the Magpie's
  robberies pinned on a face the watch links to yours -- and still counts
  everything the player did, under any linked guise; each file's cooling
  stands. Absent, every row counts, byte-identically. The agendas loader and
  now the story validator (`check_law_effects`, over every story file) check
  a `wanted` condition: a known band, guise and jurisdiction, `own` a boolean.
- **`scripts/simulate_labour.py --endings`**: the share of seeds at the end
  of days 3/5/8/10/12 whose state holds what HUE & CRY's earned endings read
  (the Watch's standing, your own record and the whole file, the fences, the
  wage, Honest After All itself). The endings tables come from it.
  Since T6 it reads endings II too: `hall_trusts` (the Honest Company's
  standing at Guildmaster's `GUILD_STANDING`, 5) and `silas_won`; the
  earlier keys are unchanged.
- **HUE & CRY: Cleared, A Lantern, and Honest After All earned** (content;
  the story's CHANGELOG has the prose and the measurements). Two new endings,
  each through doors gated on the ending itself (`{ending: {eligible:
  <id>}}`), re-offered until taken: Cleared at the Hanging Fair (`fair_day`'s
  `F3_the_real_magpie`) and, after it, at the front desk
  (`D4_cleared_at_the_desk`); A Lantern at the front desk (`D3_the_badge`),
  whose card also offers Cleared when both are earned.
  Honest After All is gated (your own record below `sought`, square with the
  fences, an honest wage) and the evening barge's stage waits on it and says
  why not. Measured with the agendas on: an honest porter qualifies on 100%
  of seeds every day to day 12 (by the whole file it would be 70/53/5/0/5% at
  days 3/5/8/10/12). `tests/test_finales.py` drives each through its doors
  and walks each door with its gate unmet (`UNEARNED_DOORS`).
- **The validator counts a collection's completion `effects` as flag
  writers** (`StoryValidator._collection_flags_written`, beside the labour
  sweep): an ending may read a flag only a completed set writes (HUE & CRY's
  `magpies_hoard_complete`, read by The Legend). Writers only; every shipped
  story validates clean.
- **HUE & CRY: Partners, The Legend, Guildmaster, The Dapper's City**
  (content, v0.17 T6; the story's CHANGELOG has the prose and tables). All
  eight of the design's endings are declared, each through a door that locks
  it by name and opens only while it is earned. Partners: a confrontation
  deck (`the_confrontation`) at each suspect's haunt, dealt as the
  accusation is (the clues favour them; judged by `agenda_role` only in the
  beat), then the heart taken together at the fair (`F6`). The Legend: the
  fair's heist starts a getaway quest that locks on reaching the Snuffs with
  the heart; the Hoard flag's first reader and the Temple faction's first
  mover. Guildmaster: Mother Gannet's long table (`porters_hall`) any
  evening, the fair's reserved `F5` released. The Dapper's City: Silas's
  move at the fair (`F4`). Measured: a sworn porter holds Guildmaster's
  standing on 20/8/10/20/30% of seeds at days 3/5/8/10/12, and Silas's rise
  wins on 42% of seeds, all by day 8.
  Review round 1: Honest After All is also empty-handed (no heart in the
  pack; after a right naming the heist's sacrilege is the Magpie's alone),
  and the front desk sets aside a suspect confronted wrongly. Guildmaster
  can end a run on days 2-4; Task 8 measures it.
- **`scripts/simulate_endings.py`: HUE & CRY's endings as a distribution**
  (v0.17 T8). A committed harness that plays eleven policies -- three
  investigators (one per opening), a lamplighter, a partner, a heister, a
  loyalist, a Silas man, a porter, a reckless pickpocket and one who wants
  the barge -- from the morning barge to two days past the Hanging Fair, and
  reads the ending each run locks (`endings.locked`), the door, the day, and
  how early each ending was open; the fair, the gallows, the jailbreak, the
  heist and the barge's refusals. It builds on `simulate_acts.py`'s
  investigator through two new seams (`Investigator.choose_beat`,
  `CASING_ENDS`) whose defaults leave that harness's tables byte-identical.
  Policies act only on what a player sees (a test reads the harness's code
  for the Magpie's role, `points_to`, `clues_favour` and eligibility);
  `--fair-day N` moves the loaded fair, `--break-out all|none` who tries
  the jailbreak; it replays byte for byte (tested) and keeps no save. The
  numbers (story CHANGELOG): every ending is reached by the policy that
  plays for it, the fair stays on day 10, and three findings went to the
  owner (fix round 1, below: no numbers were tuned). Every earlier
  harness re-run at 40 seeds is byte-identical.
- **What the player did, seen or not: `committed_deed`** (v0.17 T8 fix
  round 1). `law.commit_deed` now counts every deed it commits before it
  looks for a witness -- the engine-only `law_deed_committed` effect, into
  `state.law["committed"]`, no roll drawn -- and the condition grammar gains
  `{committed_deed: <deed> | [<deed>, ...]}` (and `law.committed`): true
  once the player has committed a deed of a kind named, whether or not
  anybody saw it. `wanted` and `filed` read what the Watch knows; this reads
  what the player did. A deed only filed by a `report` was never committed
  and is not counted. A story with no Law never reaches it (`commit_deed`
  returns first), so its saves and turns are byte-identical; in HUE & CRY
  the harness tables that do not read Honest After All are byte-identical
  too. The validator names a `committed_deed` deed the law file does not
  declare, and reports `law_deed_committed` in any story file as the
  engine's bookkeeping (it is in `ENGINE_ONLY_EFFECTS` and the agendas'
  `BOOKKEEPING_EFFECTS`). HUE & CRY's Honest After All reads it: no
  thieving at all (the story's CHANGELOG has the owner's three rulings --
  that, Guildmaster waiting for the fair, and Partners' door after it).
  `simulate_acts.py` gains a third seam, `trail_done`, for the endings
  harness's partner; its tables are unchanged.
- **`resolve()`'s broken oaths, driven** (T7's review): deterministic cases
  for the combinations the sampled property test never reached, and the
  sample now checks each pick against what the ending needs and forbids,
  written from the design rather than asked of the gate.

### Changed

- **A malformed `death.yaml` is refused at activation.** `registry.validate`
  (which `activate` raises on before repointing anything) now runs the
  loader's checks through `encounter.death_file_problem`: `terminal: {when,
  ending}` against the endings file, and `respawn.in_custody`. The loader
  reads death.yaml only when the player first reaches hp 0, so a misspelt
  terminal ending used to be a ValueError on the turn they died; an
  unreadable file, which the loader reads as no rules at all, is refused
  there too. The validator's `check_death_rules` shares the same helpers
  (`declared_ending_ids`, `death_respawn_problem`). Every shipped story
  activates clean.
- **A forced deck honours its own `when:`.** A deck forced by a clock beat or
  a declared event whose `when:` does not hold now WAITS in
  `director.due`: neither dealt nor retired, and other due decks (a
  scheduled or repeatable one, such as an interrogation) may deal meanwhile.
  It deals once the `when:` holds while the promise stands; if the event
  lapses first, it is not dealt. It used to come due anyway and `begin`
  answered "no cards were eligible" every turn, outranking every other
  deck. A forced deck with no `when:` -- every one shipped -- and a forced
  single CARD are unchanged; the shipped director walks replay to their
  recorded digests.
- **A card that takes hp to the death threshold is a death on that card.**
  `director.resolve` runs `encounter.check_death` when the card lowered hp
  (a terminal `death.yaml` block locks its ending there; a respawn carries
  the player out), ends the hand, and puts the death record on the receipt
  (`death`), whose line in the narrator's results block now ends with the
  death's text. It used to wait for the next `advance_time`, so the player
  answered the rest of the hand at 0 hp. No shipped card touches hp, so no
  shipped turn changes.
- **A scene that falls due stops a sentence.** `law.serve_sentence` serves
  days in one action and decks deal only at a turn, so a deck whose `when:`
  came true mid-sentence was walked straight past. After each meal step
  (the last included, before the release) it now asks `director.due`, and a
  deck due now that was not due when the sentence began stops it: the
  prisoner stays held, and the receipt says `served_out: false` and names it
  (`interrupted_by`); `run_turn` deals it on the same turn, and the
  narrator's results line says the prisoner was still waiting out the
  sentence when the day's business came to the cell door. A deck owed at
  the start (the stay's interrogation) does not interrupt. Serving again
  after a stop serves only what was left (v0.17 Task 4, below). Only a
  story with a Law serves, so no other story's turn changes.
- **A serve stops at the hour a scene falls due.** `serve_sentence` still
  feeds the prisoner once a meal, but cuts each meal at every hour `due` can
  change its answer (`director.due_boundary_hours(in_custody=True)`:
  midnight, plus each `hour_between` bound of a deck that can be due while
  held -- in HUE & CRY midnight and nine) and asks `director.due` at each
  cut. With a day-long meal step it asked once a day, at the hour the serve
  began, so a sentence begun before nine checked the fair's last day before
  the gallows was due and the day after the fair, and walked free. Three
  `advance_time` calls a day held in HUE & CRY (an hourly walk was 24, and
  pushed the law harness's slowest day over its 1s guard).
- **A repeatable forced deck with its own `when:` re-arms on that `when:`.**
  `director.rearm`'s trigger for a deck forced by an event used to be the
  event alone, which is still active after the player walks off a fair's
  green, so the deck could never re-arm for a return. A forced deck that
  declares a `when:` (and is dealt only while it holds, since v0.17) now
  re-arms when its `when:` falls. Only that row changes: a declared event
  forcing a single CARD stays the trigger (the forced card deals whatever
  the deck's `when:` says, so the event must hold the deck spent), and a
  clock beat's permanent row still never lets its deck re-arm. A forced
  deck with no `when:` is unchanged; no other shipped deck is both forced
  and repeatable.
- **A sentence stops at a `time_of_day` band edge.** When any deck that can
  be due while held reads `time_of_day`, `director.due_boundary_hours` adds
  the band edges (`director.TIME_OF_DAY_EDGES`: 5, 8, 17, 20) to the hours
  a serve cuts at; a dusk-gated deck used to fall due and away again
  between two cuts and be waited out in the cell. The docstrings now say
  what the cuts do NOT catch: a gate on a flag, value or clock that the
  hours move in passing is caught at the next cut, not on its hour. No
  shipped deck reads `time_of_day`, so no shipped serve changes.
- **A challenge step that takes hp to the death threshold is a death on
  that step**, as a card's beat is: `runner.resolve` runs
  `encounter.check_death` when the step lowered hp and puts the record on
  the result (`death`, on the receipt only when set), and the narrator's
  results line for `resolve_challenge` ends with the death's text. It used
  to wait for the next `advance_time`. No flagship set-piece touches hp, but
  a MODEL-COMPOSED challenge may apply `hp` (within its ceiling) in any
  story: one that takes the player to 0 now dies on that step -- the same
  death, respawn or terminal, arriving at the step instead of at the next
  clock tick -- so that turn's receipt and prose change for it.
- **A card that plays an ending ends the hand** (`director.resolve`). When
  one card both locks the run's ending and plays its module, and neither had
  happened before it, the scene ends there: no later card in that hand is
  presented or resolved. Before, a second door dealt in the same hand was
  still presented, and its "this ends the story" prose and ledger fact
  resolved over an ending already locked (its own lock refused). Scoped to
  the card that PLAYS the ending, so the Wicked Garden's finale -- which
  locks on F3 and plays the module on F4, with epilogue cards after -- runs
  on exactly as before (its recorded walks replay); no other shipped hand
  locks.
- **A locked run is dealt no door** (`deck.eligible_cards`, carried from
  v0.17 T5's review). `endings.eligible` reads each ending's gate and ignores
  a lock already made, so a door card gated on its own ending's eligibility
  (HUE & CRY's re-offered doors) could be dealt again after the run had
  ended -- reachable only by an API or harness caller playing on. A POOL card
  whose beats carry an `ending_lock` anywhere (`deck.locks_an_ending`) is now
  rejected while the run is locked ("the run's ending is locked"). Required
  cards are untouched: the Wicked Garden's finale spine, whose only lock is
  its required F3 and which is re-dealt after the lock by its forced card,
  replays its recorded walk byte for byte. A story with no endings is never
  locked, so it is unchanged. (So a required door -- HUE & CRY's gallows
  card -- is still dealt to a locked run; CLAUDE.md records it.)

### Fixed

- **Thread docs say what is wired.** docs/AUTHORING.md §3.4 and §5.2 no
  longer say an agent seals a thread mid-scene: the player seals one with
  `bargain`, settles it with `discharge`, and `expire_due` breaks it when
  due. Renegotiation (`threads.transform`/`renegotiate`), cutting
  (`cut`, `cut_item`, `cut_arbitrary`), `accept_gift` and two templates the
  Garden names but never declares are recorded in docs/GOVERNANCE.md's NOT
  WIRED table, for The Wicked Garden's v0.23.0 overhaul.
- **A stopped sentence is resumed, not begun again.** The new
  `custody_served` effect counts the hours of the live stay served
  (`custody["served_hours"]`, its only writer; refused outside a live stay,
  and engine-only: no story file may name it), `law.serve_sentence` applies it
  after every step it serves, and a later `serve` waits out `days x 24` less
  that. It used to serve the full term again after a scene stopped it
  (docs/GOVERNANCE.md's NOT WIRED row, now closed). A resumed serve's
  receipt carries `resumed: true`; a serve nothing stopped is receipted and
  cut exactly as before. Still unreachable in a shipped story -- HUE &
  CRY's one interrupting deck ends it -- so no shipped turn changes.
- **Nothing authored is cut short in silence** (v0.17 T8 fix round 2). The
  bounders clamp rather than reject, and text was cut with no record at all:
  `spec._text` and `deck._text` now RECORD a cut in the adjustments they are
  handed (`spec.TEXT_CUT`), beside the effects cut (`spec.EFFECTS_CUT`), and
  the new `validation.check_truncated_content` reports every one as an
  error -- asked of the real bounders, so the caps cannot drift: deck cards
  (title and text against the deck's caps; beats through
  `deck.bound_beats`), ending modules, thread templates and renegotiations
  (plus terms, label and broken text), opening choices
  (`authored_choice.bound`) and set-pieces (`spec.validate`). A model's
  output mid-turn is still clamped, not refused. The first scan found 28
  card texts and one beat cut short in two shipped stories -- eight in HUE &
  CRY, and twenty cards and a beat in The Wicked Garden, among them
  `D8_06b_sophia_unmasked`, `D8_06c_ashen_collects` and
  `F5b_the_empty_rooms`, whose "fires only where ... on every other run
  this card deals and stays silent" constraints the narrator had never
  seen whole.
- **Authored text gets an authored cap** (v0.17 T8 fix round 3, the
  controller's ruling: the cap bounds MODEL-composed text; the bug was
  authored text cut in silence, not authored text being long).
  `spec.MAX_AUTHORED_TEXT` (1500) sits beside `spec.MAX_TEXT` (400) and
  applies on the `authored=True` bounder path (`spec.text_cap`): outcome
  text in `clamp_outcome`, set-piece steps, nodes, prompts and dice rows.
  A deck is always a story's own file, so `deck.MAX_TEXT` -- card and beat
  text, 600 until now -- is the authored cap too. 1500 is set above the
  longest authored line any shipped story has (a Wicked Garden beat, 1097
  characters; the longest card is 950), measured across all six. Model
  output is bounded exactly as before. Fix round 2's rewrites are reverted:
  every one of the 28 cards and the beat is back to its authored text,
  whole, and `check_truncated_content` (still an error) now fires only past
  the authored cap. **This changes what the narrator reads** in The Wicked
  Garden and HUE & CRY: those cards' tails -- their closing CONSTRAINT and
  MENU lines -- now reach the prose, where they had been cut. Nothing else
  moves: ids, gates, effects and flags are untouched, and the other four
  stories' turns are byte-identical. The longest card in play still fits
  the default prompt budget with its text whole (tested).
- **No author's note reaches the narrator** (v0.17 final review). Lifting
  the cap also carried The Wicked Garden's notes to its author and its
  engine into the prose: "RUNTIME: call `endings.recompute(state)`...",
  "NOTE: the design lists a fifth delta...", `the_asking_night`'s "WHY IT
  IS NOT ON D8_05" and its "two doors", F2b's note on the deck's order and,
  on eight cards and beats (`D1_05`, `bargain_at_the_threshold`, `D4_05`,
  `D6_06`, `answer_the_vale`, `D8_06c`, `the_vale_claims_his_debt`, and
  the E1b ending's `E1b_act`), an instruction to open, discharge or break a
  thread "through the thread tool" (and `renegotiate`'s "through
  threads.yaml") -- the narrator told to act, against AGENTS.md rule 1. Each note is now a YAML comment beside its card or beat,
  intact for authors (and, for the thread notes, saying what is true: no
  card effect touches a thread; the player's `bargain` and `discharge`
  verbs do). Ids, gates, effects and numbers are unchanged; the Garden's
  deck-walk digests did not move. `tests/test_no_author_meta_in_narration.py`
  fails any story's narrator-visible `text` carrying `RUNTIME:`, `NOTE: the
  design`, `WHY IT IS NOT`, `thread tool` or `through threads.yaml` (it
  failed on 20 texts before the move). The longest shipped authored line
  is now a card, `D8_06b_sophia_unmasked` at 899 characters (it was
  `the_asking_night`, 1097), and the prompt-budget test reads it.

## [0.16.0] — 2026-09-27

**HUE & CRY: Acts I and II**, the fourth of the v1.0 stages. The story now
has a spine to walk. The barge opening's three choices are real: a run that
is a deed, a talk that can put the Magpie in a sergeant's book, and coming
quietly as an arrest on the quay. The Honest Company swears the thief in
through the story's first deck, and the oath opens Act II. Every arrest ends
in the Lantern House's small room, a repeatable interrogation deck that can
change the file but never the sentence. The seed hides the Magpie's trail in
the city's houses, so burglary is also the investigation, and the Lantern
House front desk is where it ends: an alibi from the Watch's own duty book,
and an accusation that unmasks the Magpie or costs the accuser. The engine
seams are generic and opt-in -- `narrate` on an arc; the law's memory
(`custody_log`, `law_unlink`, `linked`, `alibi`, `agenda_role`,
`law_discharge {alibi}`); `deed`/`on_pass`/`on_fail` on an authored opening
choice; a bed's `refusals`; `clues.yaml`, `clues_favour` and `fresh_flag`;
`ledger_fact` in authored content -- and a story that declares none of them
builds byte-identical turns. Three engine fixes land with it: no hand is
dealt over an open encounter, every story opens on its own default arcs
rather than the flagship's, and a card's beats see the session's ledger. A
new harness, `scripts/simulate_acts.py`, plays the spine on purpose and set
the accusation's evidence bar (3 -> 2). Along the way the trail moved
only the greedy burglar's numbers, a little, and the oath moved the guild
bunk's labour bounds slightly up, each restated where it moved; at the end
every earlier harness re-ran identical. The trail
reads slowly -- a deliberate investigator unmasks the Magpie by day 12 on
60% of runs -- and that was measured and left (CLAUDE.md's deferred list).

### Added

- **Acts the narrator can see: `narrate: true` on an arc.** While an arc
  that declares it is the active arc, the world-state prompt carries one
  line, `ACT: <name>. <blurb>` (`prompts.act_block`), the same two strings
  the journal shows. Arcs reached the prose before only sideways, through an
  unlock fact and their quests' objectives. Opt-in: a story whose arcs don't
  declare it builds a byte-identical prompt, asserted for all five of them.
- **HUE & CRY's first two acts.** `hue_and_cry` (Act I, the default, order
  1) and `honest_work` (Act II, order 2, opening on `guild_initiated`, which
  the initiation deck sets, below). `the_way_out` stays the default
  door at order 0 and `the_magpies_hoard` a side arc at order 0, so neither
  takes `active_arc` from an act. Pacing is unchanged: `plot.arc_weight`
  reads the involvement of arcs the player holds quest records in, not of
  unlocked arcs or `active_arc`, so an act's involvement (1 and 2) counts
  only once a quest filed under that act has started -- and neither act has
  a quest yet.
- **The law's memory: custody hours, joined robberies, broken links.** The
  engine seams HUE & CRY's interrogation, clues and alibi stand on. All
  generic; a story with no Law or no agendas pays nothing.
  - `arrest` stamps `since_hour` beside `since_day` (`law.next_hour`: the
    first whole hour the clock has not crossed, the agendas pass's own
    boundary), and `release` appends `{since_hour, until_hour, jurisdiction}`
    to `state.law["custody_log"]` before it clears custody.
  - An agenda move's or reaction's `report` rows carry `agenda` and `hour`,
    and a robbing move's `agenda_hit` carries that report's `deed_id`
    (`agendas._try_move`), so a robbery can be joined to the charge it put on
    a name. (A reaction cannot rob, so it has no hit to join.)
  - `law_unlink {a, b}` breaks a direct link and records it in
    `broken_links`. A broken link stays broken until a witness sees the
    guise change again: authored `law_link` is refused for the pair, and
    only `law.change_guise`, when someone present notices, re-forms it (it
    applies `law_link` as `law.WRITER_WITNESS`, a writer id no YAML can
    choose). Wanted is read live
    through `law.links`, so an unlinked Magpie report stops counting against
    `self` at once -- in the wanted score, the charge sheet, `best_precision`,
    `filed {linked}` and `quash_reports {linked}`.
  - Predicates: `linked {a, b}` (the watch takes them for one person),
    `alibi {agenda?, min?}` (at least `min` joined robberies fell while the
    player was held, logged or live; `agendas.alibi_deeds` names them) and
    `agenda_role {role, npc}` (the seed chose that NPC; no draw, and no
    prompt renders it). The agendas loader checks each in a gate.
  - `law_discharge` takes `alibi: true` (plus an optional `agenda`),
    resolved to `agendas.alibi_deeds` when applied. `law_discharge` and
    `law_unlink` join `STRUCTURAL_EFFECT_TYPES`: an authored card, thread or
    set-piece may use them; a model-composed challenge still drops both.
  - Old saves load unchanged: no log, no broken links, rows and hits without
    the new keys. A custody record with no `since_hour` releases without a
    log row, and a hit with no `deed_id` is never an alibi. Re-measured,
    `scripts/simulate_law.py` (agendas off and on) and
    `scripts/simulate_agendas.py` at 40 seeds give identical numbers; only
    the wall-clock timings differ.
- **Authored choices: `deed`, `on_pass`, `on_fail` on an opening choice**
  (`engine/game/authored_choice.py`). What one intent cannot say about an
  authored moment. `deed: <kind>` is committed after the intent, pass or
  fail, through `law.commit_deed` (witnesses on the LAW stream, the check's
  margin passed through). `on_pass`/`on_fail` -- `{text, effects,
  encounter}` -- apply by whether the choice passed (a `check` at `success`
  or better; otherwise, the intent went through); `text` is the narrator's
  line for the outcome (receipt skill `authored_choice`, summarised with the
  Law effects' own words and whether the deed was seen, never an id);
  `effects` are bounded like a card's plus `arrest`
  (`spec.AUTHORED_CHOICE_EFFECT_TYPES`, which no card, thread, set-piece or
  model-composed spec gets); `encounter` begins that scene through
  `encounter.begin`, the patrol's door. A refused intent applies nothing.
  - Authored only. `default_state.resolve_authored_choice` reads the keys from
    the MANIFEST, by choice id, and only while `last_turn` is the opening frame
    (`opening()` now stamps `frame: "opening"`; no turn payload carries it), so
    a narrated choice that writes `deed:` -- whose extra keys do ride through
    `_positional_ids` into `last_turn` -- gets nothing, and the keys never reach
    the client. Both turn doors (`POST /api/game/choice`, `player_choice`)
    pass it to `run_turn(authored=...)`, which applies it after the intent and
    before the patrol.
  - Shown before it is taken (rule 1). An arrest is not a verb the grammar
    offers, so an opening choice that arrests carries no intent and had no
    consequence chip. `default_state._label_authored` now labels any opening
    choice with no intent whose authored `on_pass` carries `arrest` as
    `arrest · <the gaol's name>` (HUE & CRY's (c): `arrest · The Lantern
    House`, the name the arrest receipt says). Display only: it runs and
    widens nothing, and every other story's opening choices are
    byte-identical (asserted per story).
  - Opt-in: every other story's opening resolves to `{}` and its turns are
    unchanged (asserted per story). `validate_content.py` gains
    `check_opening`: a deed the law file does not list, an undeclared
    encounter, an effect an authored choice may not use.
  - `scripts/simulate_law.py --opening a|b|c` takes a barge choice through the
    same three halves before the policy's first day and reports what it did;
    without it every number is as before (re-measured: agendas off and on,
    and `simulate_agendas.py`, identical at 40 seeds).
- **HUE & CRY's opening is real** (Act I's first beat). Run is a stealth
  check plus `resisting_watch`, a new deed at severity 3; failing it begins
  the Lantern's `watch_stop` on the spot (the encounter, rather than the
  patrol's next roll: the patrol recognises nobody below `sought`, so a
  fumbled run would otherwise be nothing). Talk is persuasion, hard; failing
  it files a `pickpocket` report against `magpie` on the Quay at 0.3, and
  success files nothing. Coming quietly is an `arrest` on that same blurred
  report: three crowns or one day, and custody ends as all custody does.
  `resisting_watch`'s severity, measured with `simulate_law.py --opening a
  --days 3` (40 seeds, careful; the Quay's band each morning; 80% of runs
  filed, 50% passed, 8% ended in a cell):

  | severity | morning 1 | morning 2 | morning 3 |
  |---|---|---|---|
  | 2 | unknown 40 | unknown 37 | unknown 37 |
  | 3 | noticed 29, unknown 8 | unknown 37 | unknown 37 |
  | 4 | noticed 29, unknown 8 | noticed 29, unknown 8 | noticed 29, unknown 8 |
  | 3, agendas on | noticed 30, unknown 7 | noticed 2, unknown 35 | noticed 2, unknown 35 |
  | 4, agendas on | noticed 32, unknown 5 | noticed 31, unknown 6 | sought 2, noticed 28, unknown 7 |

  At 2 the deed is invisible within the hour (2.0 is `noticed`'s floor); at
  4 it is `sought` the hour it is filed. Three: noticed through the next
  morning, never sought alone. (Rows read fewer than 40 where a sentence
  swallowed a morning.)
- **A bed's `refusals:`, in the story's own words**
  (`engine/game/survival.py::_refusal`). A rest entry whose `requires:` is
  unmet may carry `refusals: [{when, text}]`, the shape threads already use.
  The first row whose `when` holds becomes the downgrade's note in the
  receipt, in place of the generic "that bed is not yours tonight". It is
  still a downgrade to `fallback`, never a refusal (rule 6). A raising or
  malformed row is skipped. A story that declares none gets the same text as
  before, and its receipts are unchanged.
- **HUE & CRY's first deck, the initiation** (the story's CHANGELOG has
  the detail). The engine is unchanged by it. hue-and-cry joins the deck
  walks in `tests/test_forced_and_repeatable_decks.py`, whose test is renamed
  `test_shipped_deck_stories_deal_as_recorded`: its row is a new recording,
  not a before. That walk starts in the Snuffs and is kept fed. The other
  three digests are unchanged.
- **A masked role's trail, laid in the houses: `clues.yaml`**
  (`engine/world/clues.py`). HUE & CRY spec §3's unbuilt promise, as a
  generic seam: a story whose `paths.premises` holds `clues.yaml` has the
  seed hide a role's trail in its generated houses, so casing and burglary
  are also the investigation. A story without the file pays nothing: its
  premises gain no key, and every other story's city and turns are
  byte-identical.
  - **Laid at world generation** by `premises.generate`, after its last
    PREMISES draw, on a new named stream, `rng.CLUES`. `trail` clues point at
    the role's chosen candidate -- READ through the new
    `agendas.role_for_seed(seed, name)`, the derivation `agendas.role` now
    delegates to, never drawn -- and `herrings` at each other candidate.
    Every premise carries `clue` (a row id, or ""); anchors never hold one.
    No house moved: HUE & CRY's pinned premise digests
    (`test_the_secret_ways_never_move_a_house`) are equal once the new field
    is struck out, and a city generated with `place` disabled equals one
    with the field removed (asserted).
  - **Casing** gives a clue house up last, as "something here doesn't
    belong" (`premises.CLUE_HINT`, appended AFTER the shuffled intel so no
    other row's order moves), and only while the clue is still in the house
    (`clues.in_house`): carried out, the hint leaves the district block and
    the board. **The score** puts the clue's words on its
    receipt (`clue`), cased or not, and an emptied house still holds it. **A
    job carried out** keeps it through `clues.take`: the flag
    `clue_found:<id>`, an engine-sourced ledger fact of `kind: clue`, and
    the story's `evidence` meter +1, all through `apply_effect`; the
    getaway's receipt carries `clue_taken` and `evidence` (the band word).
    Caught, aborted or hurt, nothing is kept, as with a secret.
    `prompts._sum_job_stage` speaks both moments, in the clue's own words
    and never whom it points to.
  - **`clues_favour {npc, min?: 1}`** joins the shared grammar
    (`quests._GRAMMAR_MODULES`): at least `min` found clues point at `npc`
    and strictly more than at any other candidate. A condition only; nothing
    under `engine/agents/` reads it, a row's `points_to` or the tally
    (asserted, as T2 did for `agenda_role`).
  - **The loader refuses**, naming the file: an undeclared role, a role with
    one candidate, an `evidence` value that is not a veiled, bounded meter, a
    `points_to` outside the role, a duplicate id, too few rows for any
    candidate, a trail longer than the city has houses, a clue text that
    names any candidate by display name or alias (the mask's own matching),
    and a text longer than the ledger clips a fact at (`MAX_FACT_CHARS`;
    the `clue` fact leads with the clue, so a long house name is what a
    clip would cut).
  - The file cache is registered in `engine/games/caches.py`.
  - A save from before the trail loads and plays: no `clue` key, no hint,
    nothing found (asserted; CLAUDE.md's deferred list).
  - `scripts/simulate_jobs.py` reports what its thieves found of the trail
    (clues a run, runs that found one, runs whose finds lean toward the real
    Magpie); no policy hunts for clues. **Measured, 40 seeds, before and
    after:** `simulate_hoard.py` byte-identical; `simulate_jobs.py` outcome
    rates identical for every policy. Only greedy moved, since it cases
    until watching yields nothing and a clue house yields one more line
    (one more watch, one more loitering roll): deeds filed a job 0.75 →
    0.74, runs ending sought or worse 37.5% → 32.5%, wanted 2.5% → 5%;
    with `--agendas`, arrests a job 8.9% → 7.6%, sought or worse 80% →
    82.5%. Found per run: blind 0.65 (52.5% of runs find one, 27.5% lean
    toward the real Magpie), careful 0.6 (45%, 20%), greedy 0.2 (20%,
    7.5%), greedy_bare 0.
- **The reveal and the alibi: four small seams** (v0.16 T7), all opt-in by
  content, so every story that does not use them is byte-identical.
  - **`alibi {open: true}`** (`engine/world/agendas.py`). `alibi` stays true
    once earned: the robbery happened while you were held, and discharging
    it does not undo that. `open: true` counts only the joined robberies
    whose deed is not yet discharged (`law.discharged`), so a card gated on
    it is offered once per alibi EARNED: once presented it closes, and a
    robbery in a later stay opens it again. `alibi_deeds` and
    `law_discharge {alibi: true}` are unchanged. A non-bool `open` is false
    at run time and refused in an agenda gate at load.
  - **`clues_favour {excluding: [npc, ...]}`** (`engine/world/clues.py`).
    It sets candidates aside: the lead is counted among the others, and an
    excluded `npc` never leads. HUE & CRY uses it so a suspect already named
    wrongly stops standing in front of the rest. Malformed (not a list of
    names), it is false.
  - **`fresh_flag`, an optional `clues.yaml` key.** It names a flag that
    `clues.take` sets true on every clue carried out, through
    `apply_effect`, so content may clear it and later ask "a clue found
    since then?". It is refused if it is not a name, or if it is a
    `clue_found:` one. A story that does not name one gets no new write.
  - **`ledger_fact` is a structural effect** (`STRUCTURAL_EFFECT_TYPES`):
    authored content (a deck card, a thread, a set-piece, an authored
    choice) may write what the story now knows. A model-composed challenge
    still may not write itself into memory as truth (asserted).
- **HUE & CRY's reveal and alibi** (the story's CHANGELOG has the whole
  shape). A third deck, `lantern_house_desk`, repeatable, is dealt at the
  Lantern House to a thief walking in free.
  - The duty book's alibi discharges exactly the Magpie's robberies walked
    while the thief was held (`alibi {open: true}`). The interrogation's
    `Q4_the_alibi` is the same card in the cells, with the same effects,
    asserted equal. **Ruling: the alibi alone does not unlink `self` from
    `magpie`.** It proves you were not the Magpie on those nights; breaking
    the Watch's belief is the accusation's job. Each door ships the book
    twice (Task 8), one card per belief -- `D1_the_alibi`/`Q4_the_alibi`
    while the file says Magpie, `D1_the_alibi_struck`/`Q4_the_alibi_struck`
    once a right naming struck the word off -- because an alibi can still
    be open after the naming, and the old card told the narrator the file
    "still says Magpie" then.
  - The accusation names, to Captain Ardane, the one suspect the thief's
    found clues favour. It is gated on Evidence at 2 or more AND
    `clues_favour` -- together, at least two clues that agree (agree, not
    necessarily true: two herrings can open a wrong naming; the bar was
    measured by Task 8, below, and the first cut was a provisional 3).
    `agenda_role`
    decides whether the name is right:
    - right: `magpie_unmasked`, then `law_unlink self/magpie`, plus ledger
      facts;
    - wrong: `magpie_named_wrongly`, `wrongly_accused_<suspect>`, and a new
      `false_witness` deed (severity 3) filed against your own face. Alone
      that is `noticed` for two days and never `sought` -- but no accuser's
      face is alone: the Watch still links it to the Magpie, so the false
      witness stacks on the Magpie's Wick file and usually lands the thief
      at `sought` or worse (measured below).
  - **A second try is allowed (owner's decision),** only once a clue has
    been carried out since (`fresh_flag`), and never against the same
    suspect (`excluding`).
  - **For v0.17's endings:** `magpie_unmasked`, `magpie_named_wrongly`,
    `wrongly_accused_wren` / `_silas` / `_imelda` (count them for the
    number of wrong namings, at most two), and `alibi_proven`.
  - The earlier harnesses never walk in free or accuse anyone, so
    `simulate_jobs` (with and without agendas), `simulate_law --agendas`
    and `simulate_agendas` were identical before and after (40 seeds).
    `scripts/simulate_acts.py` (below) measures the reveal.
- **`scripts/simulate_acts.py`, the Acts harness** (HUE & CRY). The first
  harness that plays the spine on purpose, and the first that deals decks:
  after every action the director deals what is due, as `run_turn` places
  it (after the intent and the patrol), and the hand is answered through
  the `card` verb -- the initiation and the interrogation roll-free, the
  alibi presented, the name said. Built on `simulate_jobs.Burglar` (so on
  `simulate_law.Thief`: the same action channel, stop and cell, and no
  save written). Agendas ON by default, unlike every earlier harness: the
  Magpie's robberies are the spine, and `agenda_role` reads nothing
  without them (`--no-agendas` is the control). `--opening a|b|c`,
  `--gate N` (the desk deck's evidence bar, patched in the loaded deck
  only) and `--set deeds.false_witness=N`; `--json`. The table is below.

### Fixed

- **A card's beats see the session's ledger** (`resolve_scene_card`,
  `engine/skills/builtin/scenes.py`). The `card` intent's skill called
  `director.resolve(..., ledger=None)`, so a beat's `ledger_fact` was dropped
  ("no ledger in scope") and a gate on `disposition` could never hold at
  resolution, even in a live session. It now passes the engine's session
  ledger, as the `job_stage` skill does. No shipped deck read either before
  v0.16 T7, so no story's recorded behaviour moves.
- **No hand is dealt over an open encounter** (`director.ensure_scene`).
  The director guarded against an open scene and an open job, but not an
  open encounter. In `run_turn` the Law's patrol runs before the deal, so a
  Lantern could stop a thief on arrival and the scene the arrival made due
  was then dealt over the stop. `legal_intents` checks a dealt card first
  (a card can open an encounter, never the reverse), so `card` was the only
  verb and the stop was left hanging. Found in HUE & CRY's initiation review.
  Now the deal waits, unspent, and lands on the first turn after the
  encounter resolves if its `when:` still holds. A turn with no encounter
  open is unchanged. The four shipped deck walks (the Garden, THE LONG CON,
  dev-story, HUE & CRY) open no encounter and deal exactly as recorded, and
  the flagship's and NEON CITY's no-deck gate still passes.
- **A story's run opens on its own default arcs.** `GameState` defaulted
  `active_arc` and `arcs_unlocked` to the flagship's `quiet_life` for every
  story, so each of the others carried a phantom "quiet_life" in its journal
  forever. `procgen.new_game_state` now seeds them from the story's
  `default: true` arcs (`quests.seed_default_arcs`); the flagship's default is
  `quiet_life`, so its fresh state is unchanged, and a story declaring no
  default arc keeps the placeholder. A save from before this still loads
  (the unknown arc reads as order -1 and is climbed off on the next
  evaluate), and the journal lists only arcs the story declares.
- **The live-model guard survives `monkeypatch.undo()`.**
  `tests/conftest.py::_no_live_model_calls` installed its socket guard and
  its three pins through the test's shared `monkeypatch`, so a test that
  undid its own patches mid-body (`test_forced_and_repeatable_decks` does)
  dropped the guard for the rest of that test. It holds its own
  `pytest.MonkeyPatch()` now, as the saves redirect has since v0.15.
- **A test orphaned `engine.media.comfyui`.**
  `test_games.py::test_reset_all_caches_is_idempotent_and_never_imports`
  popped the module from `sys.modules` and never put it back, so every file
  imported earlier kept an old module object whose `_TEMPLATE_CACHE` the
  per-test cache reset could not reach. The first turn run afterwards in a
  story with no image templates (HUE & CRY's new opening tests) memoized `{}`
  there, and `tests/test_media.py` failed in the full suite only. The pop goes
  through `monkeypatch` now and is restored.
- **A studio test left a tracked file modified.**
  `test_studio.py::test_a_write_reports_the_health_it_caused` writes
  `games/dev-story/README.md` through the studio API and restored it as text
  with `newline="\n"`, so a CRLF checkout came back with LF endings and
  `git status` showed it modified after every suite run. It restores the
  bytes now, and asserts they match.
- **The acts told the narrator two things that were not so** (final review;
  `games/hue-and-cry/data/quests/arcs.yaml`, whose blurbs are the ACT line of
  every prompt and the journal's). Act I said "fresh off the evening barge";
  the story opens on the morning one. Act II said every Magpie robbery
  "lands on your name", false once a right naming breaks the link -- and
  60% of investigators unmask by day 12, still in Act II. Act I now says the
  morning barge, and Act II conditions the robberies on the Watch taking the
  two of you for one, true on both sides of the naming.
- **The struck alibi said what `law_discharge` does not do.** The duty book
  presented after a right naming (`D1_the_alibi_struck`, `Q4_the_alibi_struck`)
  said the nights were "marked in red against the Magpie's name, where they
  belong"; `law_discharge` drops those reports from every file, the Magpie's
  included. The cards and their ledger fact say so now.
- **`test_a_wrong_naming_always_costs_the_accuser_something`** held only
  that the band did not fall, which an accuser already `hunted` passes
  having paid nothing. `simulate_acts.py` records the Wick score around each
  naming (`score_before`/`score_after`), and the test asserts it strictly
  rises.

### Measured — Acts I–II (Task 8)

`scripts/simulate_acts.py` (new, above), 40 seeds x 12 in-game days per
barge choice, agendas on. One `investigator` policy: it takes the opening,
is sworn to the Company, cases the city's generated houses to the end for
the clue hint, burgles every clue house it learns of, and walks to the
Lantern House desk whenever it has something new to show, naming the
suspect the desk offers and presenting every alibi. Replays byte for byte:
run twice, the JSON is identical for every opening.

| | a: run | b: talk | c: come quietly |
|---|---|---|---|
| opening passed / filed / stopped / arrested | 50% / 80% / 50% / 8% | 28% / 72% / 0% / 0% | 100% / 100% / 0% / 100% |
| days served in the opening, mean | 0.23 (3 runs x 3 days) | 0 | 0 (the fine is paid) |
| runs arrested / arrests a run / days served a run | 18% / 0.17 / 0.53 | 20% / 0.20 / 0.60 | 100% / 1.15 / 0.45 |
| Lantern stops a run | 0.65 | 0.80 | 0.62 |
| sworn to the Company | day 1 (37), day 4 (3) | day 1 (40) | day 1 (40) |
| houses cased to the end / clue houses found | 7.7 / 2.4 | 7.5 / 2.4 | 7.7 / 2.4 |
| clues carried out by day 6 / 10 / 12 | 1.23 / 2.27 / 2.52 | 1.35 / 2.30 / 2.48 | 1.38 / 2.27 / 2.48 |
| evidence "some" or better, mornings 6 / 8 / 10 / 12 | 43% / 80% / 90% / 93% | 48% / 83% / 93% / 95% | 48% / 83% / 93% / 98% |
| evidence "strong" or better, morning 12 | 53% | 48% | 48% |
| a name offered at the desk (first offer, mean day) | 75% (8.9) | 75% (8.8) | 78% (8.9) |
| first naming right / wrong | 62% / 12% | 62% / 12% | 65% / 12% |
| retried after a wrong naming, and right | 1 run / 1 run | 1 run / 1 run | 1 run / 1 run |
| **unmasked by day 6 / 8 / 10 / 12** | 10% / 28% / 43% / **60%** | 10% / 30% / 45% / **60%** | 10% / 33% / 48% / **60%** |
| unmasked, mean day | 9.1 | 9.0 | 9.0 |
| an alibi opened / presented (all at the desk) | 18% / 18% | 20% / 20% | 15% / 15% |
| lowest hp | 10 | 11 | 12 |

No clue job was caught (0 of ~3.4 a run). An alibi opens only for a thief
who served days, and the investigator presents it the moment it is released
at the desk; none was presented in the cells.

**The evidence bar, tuned: 3 -> 2.** Every opening, the same seeds:

| `--gate` | unmasked by day 12 | mean day | first naming wrong | retried |
|---|---|---|---|---|
| 1 | 89% | 5.9 | 42% | 39% |
| **2 (shipped)** | **60%** | **9.0** | **12%** | 2.5% |
| 3 (T7's provisional) | 48% | 9.7 | 19% | 5% |
| 4 | 21% | 11.5 | 4% | 4% |

The desk also needs the clues to lean (`clues_favour`, a tie favours
nobody), so at 2 the favoured suspect holds both clues: two that agree
(agree, not necessarily true -- two herrings can agree, and open a wrong
naming). 3's weakest lead is the same two plus one that points elsewhere,
so by construction it makes a first naming no more accurate than 2; it only
arrives a house later. Measured, fewer runs got there (48% unmasked by day
12, against 60%) and its first namings were no more often right (19% wrong
pooled over the three openings, 18-20% per opening, against 12%). 1 is a guess
off a single clue. 4 leaves four runs in five without a reveal inside the
spine's ~10-12 days. So the bar is the lead, not the count. The trail
itself is slow -- a clue is the last thing a watch learns, so one costs ~3
houses cased to the end -- and was left as it is (CLAUDE.md's deferred
list names the two levers).

**`false_witness`, kept at 3 -- restated.** "Never `sought` alone" is true
of a clean face only, and no accuser has one: until a right naming, the
Watch links you to the Magpie, and a false witness lands on top of the
Magpie's Wick file. The harness reads your heat in the Wick at every name
the desk offered (94 offers) and the band a false witness of each severity
would have left you in (exact: it adds whole to your own file):

| severity | unknown | noticed | sought | wanted | hunted |
|---|---|---|---|---|---|
| (at the offer) | 27% | 32% | 20% | 9% | 13% |
| 2 | – | 27% | 37% | 19% | 17% |
| **3 (shipped)** | – | 13% | 46% | 21% | 20% |
| 4 | – | – | 39% | 39% | 21% |

At 3, 87% of wrong-namers stand at `sought` or worse (42% before), where a
Lantern can know them on the way out. The 15 real wrong namings measured
went from unknown 6 / noticed 7 / sought 1 / hunted 1 to noticed 5 / sought
8 / wanted 1 / hunted 1; 3 were stopped afterwards and none was arrested
before day 12. A cost, not a spiral. The desk's header, `law.yaml`'s and
the HUE & CRY CHANGELOG now say so; `tests/test_hue_and_cry.py` pins the
linked case.

**Every earlier harness, re-run at 40 seeds** against a worktree of the
commit before (JSON compared, wall-clock keys aside): `simulate_law`
(default, `--agendas`, and `--policy careful --opening a|b|c`),
`simulate_jobs` (with and without `--agendas`), `simulate_agendas`,
`simulate_labour` (flophouse and `--bed bunk`), `simulate_scrounge`,
`simulate_streets` and `simulate_hoard` (default, `--no-pass`,
`--severity`) are identical. None deals a deck or walks into the desk, and
nothing they walk moved. No bound moved.

## [0.15.1] — 2026-09-26

A documentation and cleanup release: every story now keeps its own
CHANGELOG.md, every README was audited against the content it describes,
AGENTS.md gains the "Docs move with the change" convention, and the last
leftovers of the layer removed in 0.3.0 are gone -- including rating
language in The Wicked Garden's narrator-read deck and ending text (no id,
flag, gate or number changed). The art prompts no longer carry negative
keyword lists, in any story; the only engine change follows from that: the
ComfyUI tag dialect is positive-only and its workflow encodes an empty
negative.

### Added

- **Each story keeps its own CHANGELOG.md** (`games/<slug>/CHANGELOG.md`,
  backfilled from 0.4.0), beside a README audited against its content; this
  file now covers the engine and the release. AGENTS.md's "Docs move with the
  change" makes both part of every change, and `tests/test_release_hygiene.py`
  holds every story to an `## [Unreleased]` section and releases no newer
  than `pyproject.toml`'s.

### Removed

- **The last leftovers of the layer removed in 0.3.0** (AGENTS.md rule 12,
  owner's decision): NEON CITY's `BIBLE.md` §8; rating and fade language, and
  bare "Suggestive" register labels, in The Wicked Garden's deck, ending and
  epilogue text, its art and canon files;
  a "safety" negotiation rule named in three rosters' comments (two stories
  and the `minimal` template), in docs/AGENTS.md's pipeline and in
  docs/DESIGN.md, which the engine does not have (only voice ownership is
  structural); `SafetyCeiling` named as the shipped commit-chain occupant in
  docs/GOVERNANCE.md (the chain ships empty); a `safety:` manifest key in
  `engine/scenes/spec.py`'s docstring; and a `.gitignore` comment.
- **The client's dead "fade card" styles** (`.fade`, `.fade__*`,
  `.fade__aftercare` in `ui/src/styles/index.css`): no component used them,
  and they were the removed fade control's UI. The committed `dist` is
  rebuilt.
- **Every negative-prompt keyword list** (owner's decision, 2026-09-26): all
  of them, art-style terms as much as any other. Gone from the `style.negative`
  (and The Wicked Garden's `style.variants.mortal.negative`) blocks of five
  stories' `data/art/subjects.yaml`, from clockwork-dark's
  `procgen_templates/comfyui.yaml` (`negative_prompt`), from every `NEGATIVE:`
  line of the three regenerated `MISSING-PLATES.md` briefs, and from
  docs/CLAUDE_DESIGN_BRIEF.md and `Design_files/`. Whoever generates their own
  plates drives their own model; nothing ever read a user-supplied negative,
  so no config key replaces them. `engine/media/art.py::render_tags` now
  returns the positive tags alone; `providers/comfy.py` keeps the negative
  `CLIPTextEncode` node KSampler requires and gives it an empty string;
  `engine/media/comfyui.py`'s job payload drops its `negative_prompt` slot;
  `scripts/art_missing.py`, `generate_art.py` and `generate_dice_art.py`
  print no negative line. `tests/test_no_negative_prompts.py` fails the suite
  if a story's art or procgen-template file declares one again.
- A rating clause in docs/AUTHORING.md's worked premise, and the "Fade card"
  slot in docs/DESIGN.md's client layout diagram.

## [0.15.0] — 2026-09-26

**HUE & CRY: the guild economy**, the third of the v1.0 stages. A thief in
Tallowmere now has something to build, something to collect and something to
hold over people: a bench at the Porters' Hall where the new `craft` verb
turns fence-bought makings into picks, smoke, a lamplighter's coat and a
forged Hill pass; the Magpie's Hoard, six famous shines to carry home and
never fence; a secret carried out of a job held as a lever, and four
squeezes on the people who matter; and the fences' credit, a lifeline that
turns on a welsher. Brask names no price to a clean record now. The engine
seams it needed are generic (`filed`, `secret_held`, `repeatable`,
`broken_text`, `refusals`, `refuses_to_buy`, `districts`, `min_chance`, a
collections validator), and the flagship gains the `craft` verb wherever it
can actually make something. Every number was measured, and re-measured
together at the end; no earlier bound moved. Welshing on a fence still nets a
purses-only pickpocket a few kept days, and the owner let that stand (below).
Neither the balance harnesses nor the test suite write saves any more.

### Added

- **`filed`, a condition predicate: is there anything on file?**
  `{filed: {jurisdiction, guise?, linked?}}` is true while a live report row
  matches, read through `law.report_matcher` -- the one row matcher the
  `quash_reports` effect now uses too, so a gate and the bribe it guards
  agree on which rows are meant. False in a story with no Law, with no
  jurisdiction (a blank or whitespace-only one included: it used to strip
  to "no filter" and match every drawer), or naming a jurisdiction or guise the Law does not know; an
  agenda naming one is refused at load, and a lawless story's agenda may not
  use it at all.
- **`craft`, an intent verb: making something is a choice now.**
  `craft_item` was an optional storyteller skill no choice could reach
  (`tests/test_reachability.py` allowlisted it as "needs a recipe-selection
  surface first"; that row is gone). The verb's enum is built per turn from
  `mechanics.craftable_here` -- the recipes whose station is here (or which
  have none), whose tools are held and whose inputs are carried -- asked of
  the same refusal rule `craft_item` applies (`_craft_refusal`), so an
  unaffordable recipe is unsamplable, and one that goes illegal before it
  runs (the station left, an input spent) comes back as the engine's refusal
  and reaches the prose as one. `craft_item` now reports the attempt under
  `ok` (a spoiled batch happened; `success` is how it went), adds the
  recipe's `name` and a `spent` list, and has a receipt line: what was
  made, how well, and what was spent. It is in the evaluator's
  `ROLLING_SKILLS`, because the check rolls inside it. With nothing
  craftable the verb is absent altogether, so every story without
  `paths.recipes` keeps byte-identical turns (asserted per story).
  **The Clockwork Dark gains the verb** wherever the player can actually
  make something: at the forge or the bakery with the tools and the stock,
  or anywhere for a stationless recipe (five wild mushrooms to dry, say).
  Its opening pack crafts nothing, so a new run's first turns are unchanged.
- **HUE & CRY: the Porters' Hall bench.** The story declares
  `paths.recipes` (`data/recipes/workshop.yaml`): four recipes, all
  `station: the_snuffs`, all `craft` -- file a set of lockpicks (bent wire
  and a file tang), roll two smoke pellets (candle ends for the tallow, and
  saltpetre), cut a **lamplighter's coat** (rags and brass buttons) and
  forge a **Margrave's Hill gate pass** (a vellum offcut, candle ends for the
  seal). Every input comes from a fence or the gutters, never an honest
  counter: Marrow sells wire, file tangs and rags; Pell Hollis sells vellum,
  saltpetre, buttons and candle stubs; the Snuffs' middens now turn up bent
  wire and saltpetre among the odd finds (`forage.yaml` `tenements`,
  uncommon). New items `bent_wire`, `saltpetre` (scrounge.yaml),
  `file_tang`, `vellum_offcut` (goods.yaml), `lamplighters_coat`
  (guises.yaml) and `forged_pass` (tools.yaml). The coat is a new guise,
  `lamplighter` (`law.yaml`): wear it and a witness files "a lamplighter".
  The pass is a jobs `tools` row -- approach and the door, -1 -- limited to
  Margrave's Hill by the new `districts` key (below). Nobody sells a coat or
  a pass; the bench is the only way to one. The `craft` verb reaches
  HUE & CRY only at the bench with the makings in hand; everywhere else its
  turns are byte-identical (asserted: the docks' opening, the bench
  empty-handed, the makings away from it).
- **`districts` on a jobs `tools` row.** Optional, a name or a list: the
  tool applies only to jobs on premises standing in those districts. Each
  must be a location that `districts.yaml` puts a house in -- an unknown
  place, or one with no premise, is a load fault naming the file. A row
  without it applies everywhere, as before (asserted); docs/AUTHORING.md
  §3.12. `premises.house_districts()` answers the loader.
- **HUE & CRY: the Magpie's Hoard.** The story's one collectable set
  (`data/tables/collections.yaml`, new): six famous shines off the Watch's
  list that the ballad says the Magpie took and never fenced -- the Lantern
  House Knocker, the Margrave's Swan Salt, the Nightingale Comb, the
  Chandlers' Loving Cup, the Mitre of Saint Wick and the Harbourmaster's
  Chain (goods.yaml, each `shiny`, `named` and `collection:
  magpies_hoard`). Four rest in the anchors, so in every seed: the Captain's
  Office, the Margrave's Treasury, Vessaline House (a piece stolen FROM the
  house and returned by the Watch) and Mother Gannet's House. Two are found
  in secret places by standing there -- under the Old Bell Tower's cracked
  bell and on a grating in the Undercroft -- as quests that start and finish
  on arrival (`data/quests/the_magpies_hoard/`, a side arc that opens only on
  a visit to one of them, so the journal says nothing before the place is
  known). Named pieces stay hot for good, so the Hoard is kept, not fenced;
  it counts only what is carried, and pays once. Completing it: the Honest
  Company +8, the flag `magpies_hoard_complete` (read by nothing until
  v0.17.0's The Legend -- CLAUDE.md), and a ledger fact; its reward line
  reaches the prose whether the last piece came by a burglary (the receipt
  line) or a find (the quest event's text, `quests._with_closed_sets`). No word of it names a secret place or any of the three people the
  seed may make the Magpie (asserted). `goods.yaml`'s "shiny: nothing reads
  it yet" now says what does: the Magpie's agenda (`loot_tag: shiny`).
- **`check_collections`, a validator for collectable sets.** There was none.
  Every set's members must be items, `counts` may name only members, an
  item's `collection:` must name a declared set, and every member must name
  its own set in its item row. `check_collections_data` is the reusable
  half (tests/test_items.py feeds it broken tables).

- **A secret carried out of a job is held: `secret_held`.** Before, a
  cased secret reached the job's score receipt as prose and nothing else --
  no state, no memory, and no line the narrator was ever given. Now the
  score's line says it was FOUND (and is the thief's only if they get
  clear), and the getaway that carries the job out (`clean` or `noisy`)
  writes, through `apply_effect`, the flag `secret_held:<premise>:<secret>`
  and an engine-sourced ledger fact of `kind: secret` (the kind
  `LedgerFact` already declared) about the premise's owner, through the
  ledger the `job_stage` skill passes. Held at the getaway and not at the
  score: a thief caught leaving the Captain's Office must not squeeze the
  captain over a file the Watch just took back (review, fix round 1).
  Caught, aborted, hurt, uncased or a failed score: nothing held.
  `{secret_held: {premise?, secret?}}` joins the shared grammar beside
  `premise_robbed`. The getaway's line says the thief came away holding the
  secret and, where it opens a thread, who it is a lever over
  (`receipt["held"]`, `receipt["lever"]`, a name) -- never a price, since
  whether a squeeze can be struck is its thread's own gate. No new draw, so
  a seed replays the same. Stories without jobs never write the flag (asserted for the flagship
  and the synthetic Law-only story).
- **`thread:` on a premise secret.** `{id, text, thread?}`: the template
  holding the secret opens. Checked at load: it must be a template in the
  story's `threads.yaml`, and its `requires` must read `secret_held` for that
  secret (an anchor's clause may name its own premise too), or the premise
  file fails naming itself -- a lever offered before it is held, or never,
  is the inert shape. docs/AUTHORING.md §3.10 and §3.12.
- **HUE & CRY: four squeezes.** Each anchor's secret names a `Blackmail`
  thread (a new tag), sourced by the person it squeezes and struck only
  where and when that person is awake and receiving (their schedule rows),
  with the secret held:
  - **The butler's memoir** (`vessaline_memoir`) -- Lady Imelda, in her
    parlour or at the silversmith's window; twenty crowns, collected at the
    window of an afternoon. It turns on her butler's book about the rest of
    the Row and on nothing that says whether she is the Magpie (asserted:
    no `magpie`, `debt`, `owes`, `ruin`, `motive` or `thief` in its words).
  - **The strike fund's IOUs** (`gannet_ious`) -- Mother Gannet, in the
    Porters' Hall; twelve crowns, and the Company's goodwill -5 the moment
    it is struck (`on_seal`: the guild bunk wants 0 or better).
  - **The captain's own file** (`ardane_magpie_file`) -- Captain Ardane, at
    her desk or in her office, only while the Watch holds something on you
    somewhere (`filed`, all three jurisdictions asked). Her price is looking
    away: `quash_reports`, `linked`, with NO jurisdiction -- every
    watch-house, because all four officers and the sergeant answer to her,
    where Brask's drawer is only the Wick's.
  - **The mint-master's ledger** (`quill_light_crowns`) -- Steward Quill, at
    his table on the terrace; twenty-five crowns.
  Left uncollected for two days, each has teeth: the Row, the Hill and the
  captain file `blackmail` in their own jurisdiction (the Rise, the Rise,
  the Wick) at precision 1.0, and each squeezed party's people think 10
  worse of you (`silk_row`, `margraves_household`, `lantern_watch`); Mother
  Gannet does not go to the Watch -- nobody in the Snuffs does -- and the
  Company takes another 10. Two of the three factions CLAUDE.md listed as
  moved by nothing are moved now; only the Temple waits for the Acts.
- **`blackmail`, a Law deed, severity 3.** Decided against the deed list
  (`law.yaml`, pickpocket 1, fencing 2, burglary 3, assault_watch 5): a
  squeeze is a crime, and the Watch should be able to hear of it -- but a
  squeeze is struck in private, so its only witness is its victim, and it
  is never committed on the street as a deed with bystanders. It is FILED,
  whole, by the victim, in the thread's `on_break`: the one moment the
  victim has both the reason and the time to go to the Watch. Precision
  1.0: they saw your face. Severity measured (`scripts/simulate_hoard.py
  --severity`: one report up the Rise, then quiet days, the band each
  morning): 1 files nothing a Lantern notices; 2 is `noticed` the day it
  is filed; **3** is `noticed` for two days alone, and beside a lift seen
  up the Rise it is `sought` -- recognised on sight -- the day it lands
  and `noticed` four days more; 4 makes a squeeze alone a stop. Three,
  burglary's weight: a crime against a house, never against the Watch.
  (Restated in Task 8 from that committed replay: the first draft's
  "three days alone" and "sought for five or six" came from a scratch
  script and do not reproduce. `test_the_blackmail_deed_weighs_what_law_yaml_says`
  holds the replay.)

- **HUE & CRY: the fences' credit.** Two `Credit` threads (a new tag),
  each struck only at its fence's own counter while she is trading there
  (`at_location` plus her schedule's hours) and only while no copy of it is
  open:
  - **Pell Hollis's advance** (`pell_advance`), Wickmarket, 08:00-23:00: ten
    crowns across the counter when struck (`on_seal`), thirteen back across
    it inside three days.
  - **Marrow's slate** (`marrow_slate`), the Snuffs, 17:00-01:00: smaller
    and dearer -- five crowns, eight back inside two.
  Settled in coin at her counter, in her hours, with the crowns in hand
  (`discharge_requires`), and then offered again. **Repaid in coin, not
  goods** -- the honest fallback the brief allowed: nothing in the condition
  grammar can say "carrying hot goods worth V", and no effect can hand over
  unnamed goods, so the debt is counted in crowns and the interest is the
  price (30% over three days, 60% over two). Left unpaid (or broken
  early) it breaks, with teeth. **The word goes round the fences:** neither
  fence buys from you (a flag both trade profiles' new `refuses_to_buy`
  read; their shelves stay open) and neither stands you credit again. **Her
  collectors walk the streets after dark for you:** two new street scenes,
  `pells_collectors` and `marrows_lads` (`data/encounters/streets.yaml`,
  the Docks, the Snuffs and Wickmarket, 18:00-06:00, weight 30,
  `requires_flag` on the break's flag, so nobody who never welshed ever
  draws them and the ENCOUNTER stream is unchanged for them, asserted).
  They take coin on account, chase or hurt (never more than three hp, a
  -2 stealth wound at worst -- the lifting hand), and paying the whole
  debt clears the flag and opens the fences again. **By day too** (owner,
  fix round 2): `pells_collectors_by_day` and `marrows_lads_by_day`, the
  same scenes (a YAML merge of the night rows), only in Wickmarket and the
  Snuffs, 06:00-18:00, at a `min_chance` floor of 10% -- 8.3% of a
  welsher's day legs into those districts, against 9-18% of a night leg
  from 20:00 to 03:00 and 22% at its worst (04:00, Wickmarket to the
  Snuffs); `scripts/simulate_streets.py --collectors` prints the table,
  hour by hour. (Earlier drafts said 13-18% and 14-18%; neither was the
  whole range.) Every one has a way out
  that needs no roll, coin or flag. Pell's stallholder neighbours think 5
  worse of you (`market_stalls`). The narrator hears the break once, in the
  thread's own `broken_text` (who is waiting after dark, and why), the
  collectors' own intro names the fence and the sum, and at a fence's
  counter afterwards the PEOPLE HERE line says she buys nothing from you,
  and why. No credit state gates rest (rule 6, asserted: a rough night
  everywhere and a paid flophouse bed after welshing on both). Both survive
  the thread bounder whole.
- **`repeatable: true` on a thread template.** A line of credit, not a
  once-a-run contract: offered again as soon as no copy of it is open, never
  while one is. Without it a struck template is still never offered again.
  Validated as a bool (`"yes"` would load as once-a-run). docs/AUTHORING.md
  §3.4.
- **`broken_text:` on a thread template.** The narrator's line when the
  thread breaks, journalled once through `engine/game/moved.py` (kind
  `promise`) -- a thread that comes due on the day tick otherwise breaks in
  silence, its `on_break` applied and nothing in the prose saying why.
  Carried on the thread only when declared, so every other thread keeps its
  shape and breaks exactly as before (asserted). Told on any break -- came
  due, broken early or cut -- so worded true for all three. **Every HUE &
  CRY thread with an `on_break` carries one** (asserted): the credit
  threads, Mother Gannet's contract, and the four squeezes, whose lines say
  who went to the Watch (so the narrator can explain the heat) -- Lady
  Imelda's about her butler's memoir and nothing else, and none naming or
  hinting at the Magpie (asserted).
- **`min_chance` on an encounter row.** While the row is eligible for a
  leg, the leg rolls at least that chance (`encounter.row_floor`,
  `leg_chance`, which `roll_for_encounter` now uses), capped at
  `trigger.max_chance`, only on an edge with a `danger_dc`. A row no one
  matches raises nothing. So every leg of a player who never welshed rolls
  exactly the v0.14 chance and draws exactly the v0.14 scene, at every hour
  (asserted draw for draw against the old formula on a seeded stream). The
  validator refuses a value outside (0, 1]. docs/AUTHORING.md §3.7.
- **`refusals: [{when, text}]` on a thread template.** When its
  `requires:` fails and a row's `when` holds, `strike_bargain` refuses in
  that row's words instead of "not here and now". HUE & CRY's credit lines
  say "no fence stands credit to a known welsher -- not until the debt is
  paid" while either welsh flag is set (asserted). Validated like any
  condition, no ledger predicates.
- **`refuses_to_buy: {when, text}` on a trade profile.** While `when` holds
  (the shared grammar) the vendor buys nothing from the player: `quote` and
  `sell` refuse in her own words (never a `fencing` deed), the `sell` verb
  leaves her out so the refusal is unsamplable, and the narrator's PEOPLE
  HERE line carries it. Her shelves stay open. The validator refuses a
  block with no `text` or `when`, or a `when` the grammar cannot answer
  here (an unknown predicate, or one that needs a ledger).
  docs/AUTHORING.md §3.10.

### Changed

- **A thread may file a `report`.** `report` joins `quash_reports` in
  `engine/challenges/spec.py::STRUCTURAL_EFFECT_TYPES`, the kinds authored
  content (threads, deck gates, set pieces) may use and a model-composed
  challenge may not. Without it the thread bounder dropped a squeeze's
  `on_break` report with only a logged adjustment -- the blackmail deed
  filed nothing. It has no magnitude to clamp (severity comes from the law
  file), and a model-composed challenge still drops it (asserted: a dice
  table must not frame the player). docs/AUTHORING.md §3.11 and
  docs/GOVERNANCE.md say so. Every squeeze is asserted to survive the
  bounder whole; the steward's price was written at 30 and the bounder
  clamps gold at 25 in this story, so it is 25.
- **Brask names no price to a clean record.** HUE & CRY's `brask_bribe`
  now requires `{filed: {jurisdiction: wick, guise: self, linked: true}}`
  beside the desk, so the `bargain` verb offers it (and `strike_bargain`
  accepts it) only while the Wick's drawer holds something against you or
  against the Magpie, whom the watch takes for you. Before, it could be
  struck and paid with nothing filed, quashing nothing; that row leaves
  CLAUDE.md's deferred list. His `discharge_requires` asks the same `filed`
  clause beside the twelve crowns, so a file that goes before payday (the
  captain's squeeze quashes it, say) cannot be paid for: the thread comes
  due and, having no `on_break`, ends without charge.
  `test_brask_takes_no_price_once_his_file_is_gone`. The captain's own
  squeeze is deliberately NOT gated so: her discharge refused would force a
  break, which files a report and costs -10.
- **A set closes by any door its last piece comes in.** Collection payouts
  moved from `inventory.grant` into the `item` effect, which every grant
  goes through: a job's getaway, a quest reward and a boon now close a set
  on the spot (before, only `grant` did, and the rest waited for the
  `collections` skill), and the payout rides the receipt as `collections`.
  A job's getaway receipt carries it up, and the narrator's receipt line
  now reads any set a receipt closed, in its `reward_text`
  (`prompts.summarise_receipt`). `evaluate_collections` takes the caller's
  ledger, so a set's `ledger_fact` lands when a quest hook closes it, and
  when a job's getaway does: `jobs.resolve_stage` takes a `ledger`, which
  the `job_stage` skill passes from the engine. A quest event whose hook
  closed a set carries the set's `reward_text` in its text
  (`quests._with_closed_sets`), which is what the ledger and the client get.
- **An agenda's robbery never takes a collectable set's piece.** An agenda
  robs by recording a hit, not by moving items, and the thief who burgles
  the house afterwards found it bare -- so HUE & CRY's Magpie, robbing the
  Captain's Office, Gannet's House or Vessaline House first, quietly erased
  that house's Hoard piece from the run. Now the score on an emptied house
  takes exactly the loot rows that are set pieces (`jobs._left_by_agendas`,
  no JOB draw, generic to any story), and the narration says the house was
  robbed of everything but them (`prompts`: the score, the close line and the
  job block).
  `scripts/simulate.py --policy all --turns 200` is byte-identical for The
  Clockwork Dark.

- **`strike_bargain` refuses a template already struck, and says why.**
  `can_strike` asked only the template's `requires:`, so the skill would seal
  a second copy of a contract the `bargain` verb had stopped offering; it now
  asks the verb's own once-a-run rule (or, for a `repeatable` template, "no
  copy open") first, and `offerable` reads it through `can_strike`. The
  refusal names the gate that is shut (`threads.strike_refusal`): "already
  struck and still open -- settle it first", "already struck once", or
  "cannot be struck here and now" -- never the last for the first two.

### Fixed

- **The balance harnesses and the test suite filled the owner's save
  folder.** Both wrote real runs into `data/saves/<slug>/` -- about 29,700
  of them in `hue-and-cry/` alone, nobody's play, crowding the load menu's
  index. The owner has cleared them. Two leaks, two fixes:
  - **The harnesses** wrote one save per seed (`SessionStore().create`'s
    first save, through `simulate_law.Thief`, which every harness's player
    is built on). `DefaultSessionStore` now takes an optional `save_store`
    for one instance, and the harnesses hand it one that keeps nothing (no
    path, so nothing to configure or clean up). The measured runs are
    unchanged: a save reads the state and never writes it.
    `test_a_harness_run_leaves_the_save_store_untouched` plays a short day
    of every harness and asserts no save is written.
  - **The tests** wrote one for every session they created or turn they
    played (autosave): `paths.saves` is an engine output no story overlay
    moves, and only a handful of tests redirected their own store. A new
    autouse fixture, `tests/conftest.py::_no_test_writes_real_saves`,
    points `saves.saves_base` -- the one function every save root is built
    from -- at a per-test temp directory and drops the cached store on the
    way in and out; a test that names its own `SaveStore(root=...)` (the
    legacy-migration tests) is untouched. A breach fails the test at
    teardown (a save failure is logged and forgiven, so nothing in the test
    body can be trusted to see it), by two O(1) checks about this process
    only: an audit hook (`sys.addaudithook`) records every write-mode
    `open`, `mkdir`, `rename`/`replace` and `remove` aimed under the real
    directory, and the redirect must still be in force (`saves_base` and
    the cached store's root outside it). It does not scan the directory, so
    it costs the same with the owner's thousands of saves as with none, and
    the owner's own game autosaving mid-suite fails nothing. The redirect
    is held by the fixture's own `MonkeyPatch`: the teardown check found
    that a test calling `monkeypatch.undo()` mid-body
    (`test_forced_and_repeatable_decks`) undid it along with its own spy,
    so the rest of that test saved into the owner's folder
    (`test_a_tests_own_monkeypatch_undo_keeps_the_saves_redirect`).
    `test_the_saves_guard_sees_a_write_into_the_real_directory` is its
    canary (each write aims at a folder that does not exist, so nothing
    lands). After a full-suite run, `data/saves/*` is still empty.
- **The `craft` verb re-parsed every recipe file on every build.**
  `mechanics._load_recipes` read the recipe YAML each time
  `craftable_here` built the verb -- three or four `legal_intents` calls a
  turn, ~30 ms each for the flagship's 22 recipes. It is memoized now on
  the recipe directory and every file's name and mtime (a story switch, an
  edit, an added or removed file all reload), and nulled on activation and
  between tests (`engine/games/caches.py`). A flagship `legal_intents`
  went from 36.4 ms to 2.8 ms a call.
- **The collectors' day rows spoke of the night.** `pells_collectors_by_day`
  and `marrows_lads_by_day` were YAML merges of the night rows and inherited
  "see you another night", "they let you go -- tonight" and "They let you
  by, tonight" -- in a noon street (audit questions 2 and 3). The day rows
  now restate `approaches` (the unchanged ones by YAML anchor, the two whose
  words were the night's in full) and Marrow's lads' intro, day-true.
  Mechanics identical (checked field for field but the text).
  `test_no_daytime_street_scene_speaks_of_the_night` fails any row that can
  only fire by day and says "night" anywhere in its words.
- **A found place kept its cover name.** The awareness gate rewrote on
  awareness alone, so once HUE & CRY's Undercroft was found the travel
  choices called it "The Undercroft" while every gated GM line still said
  "the old drains". A `spoilers.yaml` row may now carry `location: <id>`;
  the gate drops the row for a player who knows that place
  (`locations.is_known`), in gated prompt regions. The three
  hue-and-cry secret rows name their places; `check_spoilers` refuses a
  `location:` that is not in the graph. No other story's rows name a place,
  so their gated prompts are byte-identical (asserted per story).
- **The lore paired a cover name with its place.** `the_hidden_city.md`
  said "the old drains ... the Undercroft" in one sentence, teaching the
  narrator they are one place; it no longer does, and a test keeps every
  secret's cover and name out of the same chunk. Rebuild the story's
  `lore.db` with `CLOCKWORK_GAME=hue-and-cry python scripts/seed_lore.py
  --clear`.
- **The flagship's tinderbox never closed the road kit.** It is a
  `road_kit` member whose item row did not say so, and a set settles only on
  an item that names its set, so a tinderbox bought last closed nothing.
  The new collections validator found it; `gear.yaml` names the set now.
- **`recall_subject` never had a ledger in a live session.** It reads the
  session's memory off the engine (`getattr(engine, "ledger", None)`), and
  nothing ever put it there, so in every session it answered "no ledger in
  this session". `SessionStore._build` now sets `engine.ledger` to the
  session's ledger; the `job_stage` skill reads it the same way.

### Measured — the fences' credit

`scripts/simulate_labour.py` gains `careful_pell` and `careful_marrow`: the
careful pickpocket's own day, plus one line of credit struck whenever that
fence will stand it one and its purse is under 3 crowns, repaid at her
counter the moment it holds the debt. `--no-credit` runs each as its own
control (the same visits to her counter, no line ever struck), and
`collectors_met` counts the collectors' street scenes, night and day, that
came for it. Flophouse beds, agendas off, 40 seeds. Kept days are counted
as DAYS (days fed and under a roof, per run), because a share of a longer
run is not comparable with a share of a shorter one:

| policy | run | kept days | gain over control | earned / day | end gold | broken | collectors met |
|---|---|---|---|---|---|---|---|
| careful_pell `--no-credit` | 10 d | 0.7 | -- | 1.36 cr | 2.30 | -- | -- |
| **careful_pell** | 10 d | **5.4** | **+4.7** | 1.20 cr | 1.85 | 95% | 0.53 |
| careful_pell `--no-credit` | 20 d | 1.0 | -- | 1.39 cr | 2.92 | -- | -- |
| **careful_pell** | 20 d | **5.8** | **+4.8** | 1.25 cr | 3.10 | 95% | 1.20 |
| careful_marrow `--no-credit` | 10 d | 0.7 | -- | 1.36 cr | 2.17 | -- | -- |
| **careful_marrow** | 10 d | **3.1** | **+2.4** | 1.18 cr | 1.27 | 93% | 0.50 |
| careful_marrow `--no-credit` | 20 d | 1.0 | -- | 1.44 cr | 3.52 | -- | -- |
| **careful_marrow** | 20 d | **3.4** | **+2.4** | 1.27 cr | 2.50 | 93% | 1.32 |
| porter (honest) | 20 d | 18.4 | -- | 2.37 cr | 7.42 | -- | -- |

**Welshing still beats never borrowing, and the teeth do not erode the
gain.** A careful pickpocket who takes Pell's advance and never repays it
keeps about 4.7 more days fed and roofed than one who never borrows. Over
20 days the gain is +4.8, the same. Marrow's slate gives +2.4 at both
lengths. Nothing claws the gain back. The ten crowns of bread are eaten in
the first week; after that the welsher's days look like the control's.

What welshing does cost it:
- 93-95% of lines break.
- No fence buys from it again: earnings are about 0.15-0.19 cr a day lower.
- Neither fence lends to it again.
- The collectors find it about once in ten days and about 1.2-1.3 times in
  twenty. That is by day too, in the fences' districts, since fix round 2.
  But they rarely find more than a crown or two on a thief who lives on
  less than it needs, and it usually outruns them.

At 20 days a Marrow welsher holds less coin than its control. A Pell welsher
holds a little more (3.10 against 2.92), because its lost sales are
cheap goods and its lost crowns are its rent.

Welshing is never a living: 5.8 kept days out of 20, against an honest
porter's 18.4.

**The owner's decision, for v0.15.0: this stands.** Welshing on a fence's
credit still nets a purses-only pickpocket about 5 kept days over never
borrowing (Pell's advance) or about 2 (Marrow's slate), and the owner
accepted that for this release. The real cost of welshing falls on a thief
who needs a fence -- a burglar with a haul to sell, shut out of both
counters -- and v0.18.0's thief policy is where that is measured. Nothing
in v0.15.0 re-tunes the credit to close the gap.

**Where hp goes to 0** (Task 8; `simulate_labour.py` now reports
`runs_at_zero_hp` and `collectors_hp_lost`). Hunger, not the collectors:
the careful pickpocket who never borrows reaches 0 hp on 95% of seeds in 10
days (97.5% in 20), on bread it cannot afford. On credit it starves less --
Pell's advance 45% of seeds in 10 days, Marrow's slate 82.5%; 97.5% for both
in 20 -- and the collectors cost it 0.15-0.45 hp a run in 10 days and
0.3-0.6 in 20 (three hp is the most one meeting takes). A starving welsher
meeting the collectors is a way to 0 hp, but a rare one; the everyday way
is the empty purse. Both wait on v0.17.0's `death.yaml` (CLAUDE.md).

(Earlier drafts of this entry said kept days "halve" between 10 and 20
days. They did as a share -- 54% to 29% -- only because the run doubled;
in days they did not move.)

The policy never sets the advance aside to repay it, and for this earner
that changes nothing. A purses-only pickpocket takes in about 1.4 cr a day
and spends about 1.6 on bread and a bed. It could find thirteen crowns by
the third day only by leaving the advance unspent. That returns it to where
the control is, three crowns poorer. The credit helps it only if it is
spent, and a spent advance is one it cannot repay.

The controls reproduce the v0.14 `careful` row exactly (1.36 / 7% / -0.28
at 10 days), so no draw moved. The difference is the credit, not the walk
to her counter.

A note on method: control figures from runs made eight at a time once
drifted by a hundredth in earnings on two rows, and the table uses solo
re-runs for those rows. Task 8 re-checked it on a clean tree (a detached
worktree at `wip T7: fix round 2`): the two controls run four times each,
all eight at once, came out byte-identical, and equal to the table. No
engine path could cause the drift; content edited mid-batch is the likely
cause, and every Task 8 figure was measured in a worktree nobody edited.

`tests/test_hue_and_cry.py::test_pells_advance_is_a_lifeline_and_a_trap`
holds four things over 8 seeds x 8 days:
- the lifeline;
- the trap;
- the lower earnings;
- the gap to the porter.

### Measured — the bench

An exact expectation rather than a sample: every d20 face through HUE & CRY's
skills.yaml DCs and degree table at each recipe's band, for a thief at +0
craft (every archetype, fed and rested), inputs at the cheapest fence price,
a failed attempt's salvage credited at that price (`tests/test_hue_and_cry.py`
`_per_attempt`, the same arithmetic the tests assert):

| recipe | band | hours | coin a try | made a try | coin each | at a counter | best a counter pays |
|---|---|---|---|---|---|---|---|
| lockpicks | easy | 4 | 9 | 1.00 | **7.25** | 15 (Marrow) | 5 |
| smoke pellets (x2) | standard | 2 | 3 | 1.10 | 2.7 | 4 (Marrow) | 1 |
| lamplighter's coat | standard | 3 | 4 | 0.70 | 5.1 | nobody | 1 |
| forged Hill pass | hard | 3 | 4 | 0.45 | 8.9 | nobody | 2 |

So a set of picks from the bench costs under half of Marrow's 15 and four
hours his counter does not. Against the v0.14 cost of living ([0.14.0]: a
careful pickpocket keeps ~1.4 cr a day, a porter ~2.3), the 7.75 crowns saved
are five or six days' keep; the four hours are a sixth of a day's bread
(~0.3 cr) and an evening not spent casing. Nothing on the bench is a mint:
everything made sells for less than its bought makings cost, unhaggled and
haggled -- at the 20% cap on both sides the picks cost 6.5 and fetch 6, which
is why the tang is 7 crowns and not 6 (at 6, a double haggle cleared a
quarter-crown a set).

The middens' two new finds were measured against HEAD before them (40 seeds
x 10 days, a detached worktree at `wip T3`): `simulate_scrounge.py`'s
scrounger 1.01 -> 1.02 cr a day and mornings 0.66 -> 0.65, food a day, hungry
days, min hp and every secret way's share and day unchanged (the finds are
uncommon rows, so the draws are the same and only which odd thing turns up
moves); `simulate_labour.py` identical for porter, dipper and careful, the
scrounger's end gold 4.53 -> 4.50; `simulate_jobs.py` byte-identical (no
policy carries a pass, and the careful thief's picks are still on Marrow's
counter). No bound in tests/test_hue_and_cry.py moved.

**Found on the way: the `buy` verb shows eight things a place.** Adding the
bench's makings to Marrow's counter (five rows before, ten in the first
draft) pushed `rag_bundle` and `smoke_pellet` off the end of the enum
(`intents._MAX_OPTIONS`, cut in id order): stock nobody could choose, and
the pellet gone from its only counter. Caught by this task's own
buy-everything test before it shipped. The makings were split between the two fences so each
holds eight, docs/AUTHORING.md §3.7 says so, and
`test_every_counter_offers_all_of_its_stock` fails if a row is cut again.

### Measured — the Hoard against the jobs harness

`simulate_jobs.py`, 40 seeds, re-run against the run before the Hoard: only
the greedy thief's haul moved, because only it robs an anchor -- the
Treasury's 780 -> 980 crowns (the Swan Salt), its "all" row 277.4 -> 320.6.
Every other cell of every policy is identical (`data/rules/jobs.yaml`'s
table restated). `simulate_agendas.py` identical but for wall-clock timings:
the Magpie chooses a house by the `shiny` tag, and every anchor it may rob
already held a shiny piece. Re-run once more after an agenda's robbery
stopped taking set pieces: `simulate_agendas.py` again identical but for
timings (it counts collisions, not what a collision leaves), and
`simulate_jobs.py` byte-identical (agendas off). How often a run completes
the Hoard is measured below (the guild economy, all at once).

### Measured — the guild economy, all at once (Task 8)

**Every HUE & CRY harness, re-run at 40 seeds** -- on the release branch's
head (`wip T7: fix round 2`) and on the `v0.14.0` tag, each in a detached
worktree nobody edited during the batch:

| harness | v0.14.0 | v0.15 head | moved because |
|---|---|---|---|
| simulate_law | careful below `sought` 100%; reckless `wanted` by day 4 75%; reckless / briber arrested 82.5% / 82.5% | identical (but wall-clock timings) | -- |
| simulate_jobs | careful tier 1-2 carried out 80.8% / caught 0%; blind caught 36.7%; prepped Treasury 20% | identical, but the greedy Treasury haul 780 -> 980 cr | the Swan Salt (the Hoard, above) |
| simulate_agendas | idle `sought` by day 6 80%; Magpie 9.8 houses a run; reckless net at `utmost` 65% | identical (but timings) | -- |
| simulate_scrounge | scrounger 1.01 cr a day, mornings 0.66 | 1.02, 0.65 | the middens' two new finds (the bench, above) |
| simulate_labour | porter 94% kept, +0.05 cr a day; dipper 87%; careful 7%; scrounger end gold 4.53 | identical; scrounger end gold 4.50 | the same finds |
| simulate_streets | night legs 19.7% a scene, 0.09 cr lost a night leg | byte-identical | -- |

No bound in `tests/test_hue_and_cry.py` moved, and none is restated. (One
correction to [0.14.0]'s restatement table: its "after" cells for the jobs
harness, 80.6% and 36.5%, are not what the v0.14.0 tag measures -- the tag
gives 80.8% and 36.7%, the table's "before".)

**A concurrent determinism re-check.** The fences' credit measurement (above)
once saw a hundredth of drift between runs made eight at a time. On the
clean worktree, `careful_pell --no-credit` and `careful_marrow --no-credit`
(40 seeds x 10 days) were each run four times, all eight at once: every copy
of each came out byte-identical (and equal to the table). No drift.

**Crafted against bought tools**: the bench's table above (the exact
per-attempt expectation). A set of picks from the bench costs 7.25 crowns
and four hours against Marrow's 15; nothing on the bench sells for more than
its makings.

**Fence-credit kept days**: the credit table above -- +4.7 days over 10 (+4.8
over 20) on Pell's advance, +2.4 on Marrow's slate, 93-95% of lines broken,
and the owner's decision beside it.

**The Magpie's Hoard in a twelve-day run** (`scripts/simulate_hoard.py`, new:
the `hoarder` robs the four anchors one a night, easiest first, the
simulate_jobs greedy way -- lockpicks and smoke pellets, cased until casing
tells it nothing more, in at eleven, never walking away -- and goes at the
Treasury carrying the **forged Margrave's Hill pass**, v0.15's own tool for
it (jobs.yaml: -1 at the Hill's approach and door). Nobody sells a pass, so
it makes one as a player would: the makings for five tries bought at Pell
Hollis's counter on day one (20 crowns), then the Porters' Hall bench of a
morning until a try takes. It scrounges the streets whose hidden paths lead
to the secret places, walks to one the moment it knows the way, and keeps
everything; fed and rested, and handed its kit's price on day one, as the
jobs harness is; agendas off; 40 seeds. `--no-pass` is the control: the
same thief without the pass, which is what this entry first reported):

| | 12 days | 20 days | control (`--no-pass`), 12 / 20 days |
|---|---|---|---|
| **Hoard completed** | **2.5%** (1 run of 40) | **10%** (mean day 18) | 5% / 10% |
| the Hill pass made (mean day) | 92% (1.2), 2.0 tries a run | 92% (1.2) | -- |
| Treasury tries carrying it | 70% | 83% | -- |
| pieces held at the end, mean | 3.2 | 2.1 | 2.5 / 2.2 |
| runs ending with no piece | 20% | 45% | 40% / 45% |
| Mother Gannet's House carried out / caught a try | 100% / 17% | 100% / 17% | 100% / 11% (both) |
| the Captain's Office | 100% / 11% | 100% / 11% | 98-100% / 11% |
| Vessaline House | 48% / 80% | 68% / 83% | 48% / 79%, 70% / 82% |
| **the Margrave's Treasury** | 2% / 90% (0.25 tries a run) | **20% / 92%** (2.6 tries) | 5% / 91% (0.57), 12% / 96% (2.9) |
| the Old Bell Tower found (mean day) | 88% (4.5) | 92% (5.2) | 80% (4.4), 88% (5.3) |
| the Undercroft found (mean day) | 78% (4.2) | 100% (7.3) | 92% (4.5), 98% (5.1) |
| arrests a run | 0.28 | 0.88 | 0.5 / 1.05 |

The one twelve-day completion closed on the twelfth night's getaway, in the
small hours of day 13.

**What the pass buys: a little, late.** Over twenty days it takes the
Treasury from 12% of runs to 20%, and a try there from 96% caught to 92%.
Over twelve it buys nothing measurable: the day at the bench pushes every
job back a night, so the Treasury -- robbed last -- is reached a quarter as
often (0.25 tries a run against 0.57), and twelve-day completion is 2.5%
against the control's 5% (one run against two: noise, at 40 seeds). The
Treasury stays the wall -- caught on nine tries in ten with the pass or
without -- and Vessaline House nearly as hard. And **an arrest takes the
whole Hoard back**: every piece is `named`, so hot for good, and
`{type: arrest}` takes every hot thing carried (watch_stop.yaml). That is
why a fifth to a half of runs end holding nothing -- they held pieces until
a stop went wrong. A thief who wants the Hoard wants the Treasury last, a
pass in its coat, and no Lantern in between.

**Blackmail yield** (the same runs, with the pass: a secret carried out is
squeezed the next day at its owner's door and collected there on the spot,
so almost none broke):

| squeeze | secret held (12 d) | pays when collected |
|---|---|---|
| The strike fund's IOUs (Mother Gannet) | 100% | 12 cr, and the Honest Company -5 on striking |
| The captain's own file (Captain Ardane) | 100% (collected in 92%) | no coin: each collection makes about 3 Watch reports go missing, in every watch-house |
| The butler's memoir (Lady Imelda) | 40% | 20 cr |
| The mint-master's ledger (Steward Quill) | 0% (15% over 20 days) | 25 cr |

20.0 crowns a twelve-day run from squeezes (28.75 over twenty; the control
22.25 and 28.0) -- almost all of it Mother Gannet's twelve and, in two runs
of five, Lady Imelda's twenty, because the richest squeeze sits behind the
hardest door. The captain's is the one a thief with a file on it most
wants: it pays in files, not crowns. `scripts/simulate_hoard.py --severity`
replays the `blackmail` deed's weight (the deed's entry above, restated
from it).

**The collectors' share of a welsher's legs**, hour by hour:
`scripts/simulate_streets.py --collectors` (no dice -- the table the draw is
made from, for a fresh thief). 8.3% of every day leg into Wickmarket or the
Snuffs (06:00-16:00), 4-8% at dusk, 9-18% of a night leg from 20:00 to
03:00 (the most on Wickmarket to the Snuffs), and 22% at 04:00, the worst
hour. The same for both fences.

## [0.14.1] — 2026-09-26

A documentation release: the GitHub README, rewritten. No engine, content or
client change.

### Changed

- **README.md** now leads with what the engine is (a deterministic engine
  that resolves, local models that narrate) and shows it: a table of the six
  stories and what sets each apart, the systems grouped by what they do, a
  turn-loop diagram, getting started kept to what `launcher.py` and
  `scripts/start.ps1` actually do, and the roadmap to v1.0.0 in the owner's
  order, every item there marked planned.
- **docs/images/** adds 13 images (952 KB): 11 captures of the running UI
  (opening screens, maps, one deck card -- taken with no model server, so no
  generated narration is shown) and two montages of committed art plates.

## [0.14.0] — 2026-09-26

**HUE & CRY: the living city**, the second of the v1.0 stages. Tallowmere
becomes somewhere you can live, not just rob: a bed (and, for the first time
in this story, a rest verb -- rough sleep is never refused), bread to buy, the
gutters to scrounge, honest work that pays thin but true, luck that turns,
streets that are dangerous after dark, seven factions with an opinion of you,
and the city's lore for the narrator. The three secret places can finally be
found. Every number was set by measurement and re-checked together at the
end; no earlier bound moved.

### Fixed

- **A rest note named a place by its id.** When a bed was out of reach the
  rest receipt said "(no bed at forest_clearing)"; it now uses the place's
  display name, in every story -- the flagship's and NEON CITY's note text
  changes by exactly that (ids never reach the narrator).
- **Rest could be refused or handed out by a slip.** A misspelt rest kind
  fell back to the first entry without asking its gates (a story whose first
  rest is a priced bed gave it away free), and a `requires:` that raised
  would have propagated out of `rest()`. Both now downgrade along the
  fallback chain; rest is never refused (rule 6).
- **A found way was spelt as an id.** The forage discovery line read "a
  quicker way through to the undercroft"; it now uses the place's name.
- **The narrator's town-wide work list ignored hours.** Work elsewhere that
  keeps hours (`when:`) now says whether it is `open_now`, so the narrator
  no longer hears that Wren is taking on hands at eight in the morning. Jobs
  that keep no hours read exactly as before.
- **A typo in `hidden_path_placements` would strand a secret place.** The
  validator (doctor) now checks each pinned `from` and `leads_to` is a place
  in the story's graph.

### Added — HUE & CRY: somewhere to sleep (v0.14 task 1)

- **A rest verb in Tallowmere.** HUE & CRY shipped no `survival.yaml`, so it
  had no rest verb at all (and, because of that, walking was free). It now
  ships `games/hue-and-cry/data/rules/survival.yaml`: a pallet at Old Nance's
  flophouse in the Snuffs (1 cr), a free bunk over the Porters' Hall for anyone
  the Honest Company has no quarrel with (standing 0 or better), a room at the
  Snuffed Wick or over the Tallow Barge (3 cr), the plank bench in the cells
  while held, `rest_short`, and `sleep_rough` anywhere, always, ungated (rule
  6). Every one-hour street now costs 5 stamina, which is the engine's rule for
  a story that can restore it. Starvation bites at the flagship's 0.4 hp an
  hour rather than the engine default of 1.0 (no `death.yaml` yet).
- **Meals.** `data/items/food.yaml`: heel of bread (1 cr) and eel pie (2 cr)
  from Dock Mag's basket, ship's biscuit (1 cr) at Pell Hollis's into the
  evening, each with an `eat:` row.
- **Engine: priced and gated beds** (`engine/game/survival.py`). A rest entry
  may declare `cost: N` (paid at the door through the `gold` effect; the
  receipt gains `paid` and the narrator's receipt line says "paid 1 cr for the
  bed") and `requires:` (a condition in the shared grammar). Unmet, either
  downgrades to `fallback` — never a refusal — and the fallback chain is itself
  checked. Stories that declare neither are unchanged key for key.
  docs/AUTHORING.md §3.14 documents `survival.yaml` for the first time.

Measured (a scripted day: simulate_law's careful and reckless days, 40 seeds x
10 days, agendas off, the thief buying two heels of bread each morning with its
own coin instead of being fed by the harness):

| policy | bed | coin in/run | end gold | unfed days (of 9) | min hp | arrests/run |
|---|---|---|---|---|---|---|
| careful | bunk | 10.1 | 2 | 5.8 | 1 | 0 |
| careful | flophouse | 10.6 | 0 | 7.3 | 0 | 0 |
| careful | rough | 9.6 | 1 | 5.9 | 0 | 0 |
| reckless | bunk | 28.8 | 13.5 | 0.03 | 20 | 0.80 |
| reckless | flophouse | 28.6 | 6 | 0.40 | 14 | 0.82 |
| reckless | rough | 28.1 | 13 | 0.00 | 20 | 0.95 |

A careful pickpocket (about 1.3 cr a day, coin plus goods at a fence) cannot
feed itself on purses alone against a ~2 cr bread floor; a reckless one (3.5)
can, and pays for the flophouse. Honest pay (task 3) is set against this floor.
The v0.10–v0.12 bounds in `tests/test_hue_and_cry.py` are unmoved: the
harnesses still feed and rest their thief each morning, and no route they walk
comes near the stamina floor.

### Added — HUE & CRY: scrounging and the secret ways (v0.14 task 2)

- **Every secret place can be found.** Since v0.13 the Undercroft, the
  Rooftop Road and the Old Bell Tower stayed off the map and out of the travel
  options until known, and nothing in the story ever made them known, so no
  player could reach them. (A HUE & CRY save from before v0.14 keeps the world
  it was generated with, so it never gains the new rooftop and grating paths;
  the arrest reveal of the Undercroft reaches it, and a new game has all of
  them.) Each now has at least one legitimate way in, all
  through mechanisms the engine already had:
  - **the Undercroft** — scrounging the Snuffs can turn up a yard grating (a
    hidden path), and every way the Lantern's stop ends in the cells sets
    `location_known:the_undercroft`: the drain in the cell floor
    (`data/encounters/watch_stop.yaml`; the cell's rest line now mentions
    it). The road is there to take once the Watch lets you go.
  - **the Rooftop Road** — scrounging Wickmarket (a drainpipe up the back of
    the pie shop) or Chandlers' Rise (a loading crane) finds a hidden path.
  - **the Old Bell Tower** — `known_when` on the tower: standing on, or having
    stood on, the Rooftop Road reveals it; scrounging Gallows Green can find
    the gap in the burnt churchyard's wall.
  Turn one still offers none of them, from any district, on any seed.
- **Scrounging.** `data/tables/forage.yaml`: two hours and six stamina in the
  gutters of the five streets tagged `scrounge` (the docks, Wickmarket, the
  Snuffs, Gallows Green, Chandlers' Rise — never Silk Row, the Hill, the
  Lantern House or a secret place) for a heel of bread, a bruised apple, a
  ship's biscuit, candle ends and rags a counter takes for a crown, and now
  and then a brass button, a pawn ticket, beeswax tapers or a silver thimble.
  New items in `data/items/scrounge.yaml`. The forage ground and the hidden
  paths come from the story's first `paths.procgen_templates`
  (`data/procgen_templates/tallowmere.yaml`, the margin only — no villagers,
  buildings or festival).
- **Engine: pinned hidden paths** (`engine/game/procgen.py`,
  `engine/game/foraging.py`). Row N of a template's `hidden_path_placements`
  (`{from, leads_to, labels}`, each optional) pins hidden path N; a pinned
  path starts at its `from` — when that place can be foraged — instead of
  wherever the round-robin deal puts it. A pin changes which pool a draw is
  taken from, never how many draws there are, and a template without
  placements generates exactly what it did: the flagship's world is pinned
  byte for byte for three seeds (`tests/test_secret_locations.py`).
  docs/AUTHORING.md §3.7 documents hidden paths as the third reveal.
- **`scripts/simulate_scrounge.py`**: `scrounger` (four streets a day, lives
  on it) and `mornings` (two streets, the pickpocket's sideline), on the
  production channel, not fed by the harness.

Measured (simulate_scrounge, 40 seeds x 10 days, agendas off):

| policy | attempts/day | sold cr/day | food/day | value/hr | hungry days (of 10) | min hp |
|---|---|---|---|---|---|---|
| scrounger | 4.0 | 0.97 | 38.1 | 0.37 | 0.38 | 15 |
| mornings | 2.0 | 0.64 | 22.4 | 0.46 | 0.72 | 0 |

Food is hunger taken off by what was found (a day's hunger is 48). Twelve
hours in the gutters every day feeds a thief most of the way and earns under
a crown — less than a careful pickpocket's ~1.3 cr, and nothing like a
flophouse, a tool or a job; a half-day of it still goes hungry (one seed
starved to 0 hp: no `death.yaml` until v1.0). The first cut measured 2.75 cr
and 70 food a day, a better living than stealing, and was cut to this;
`tests/test_hue_and_cry.py` bounds both sides. A scrounger finds the Rooftop
Road on 100% of seeds (mean day 2.5), the Undercroft's grating on 97% (2.5),
the churchyard wall on 68% (3.4).

HUE & CRY's premises do not move: they draw on their own stream after every
PROCGEN draw, and the world minus its new margin is pinned for three seeds as
measured before the templates existed. The Law, jobs and agendas harnesses
report the same tables as before this change (their thieves never scrounge).

### Added — HUE & CRY: honest work, luck and trade (v0.14 task 3)

- **Honest work in Tallowmere.** `games/hue-and-cry/data/tables/labour.yaml`
  gives the story its first labour table: carrying for Dock Mag's gang on
  Tallow Docks (6 h, nerve, 2 cr and the end of the loaf, +1 Honest Company
  standing when it goes well), dipping candles at Marsh & Daughters on
  Chandlers' Rise (6 h, craft, 4 cr), running errands for the Wickmarket
  stalls (3 h, persuasion, 1 cr) and going round the lamps with Wren at dusk
  (3 h, lore, 1 cr). Two shifts a day, each posting once. They are on the
  notice board (`/api/notices`) and in the `work` enum only in the hours the
  employer is scheduled at the counter: Mag from first light until noon, the
  vats from 06:00 until 13:00, the stalls 08:00–17:00, and Wren in the market
  at 18:00. A test holds each posting to its employer's schedule.
- **Engine: a job can keep hours** (`engine/game/economy.py`). A labour job
  may declare `when:` (a condition in the shared grammar, most often
  `hour_between`) and `closed_text:`. Unmet, the job is shut like any other
  gate: off the board and out of the enum, and `work` refuses it in the
  `closed_text` words at no cost. No other story declares one, so their jobs
  are offered exactly as before. `intents._work`'s docstring had claimed
  since v0.8 that the board filters "on the hour"; nothing did until now.
  docs/AUTHORING.md §3.7 documents it; the graph template and the flagship's
  labour header list the keys.
- **Tallowmere's luck.** `boons.yaml` (a natural 20): breath to spare, a
  dropped crown, a Lantern's blind eye (half a day of the Watch's cooling, on
  stealth or persuasion), an eel pie across the counter, the wax taking first
  time, a porter's nod (+2 standing, on nerve). `complications.yaml` (a
  natural 1): tallow on the step (−1 to checks for a day), a crown lighter,
  the long way round (−5 stamina), and a one-eyed jackdaw with opinions about
  buttons. The jackdaw is Pip, and flavour only: Pip is a pipeline agent with
  his own voice, so no die face makes him do anything. No complication
  touches the Law (a botched lift already has the Watch's consequences); the
  one boon that does only cools.
- **`scripts/simulate_labour.py`**, the cost-of-living harness v0.14's
  survival task left as scratch scripts. Four policies on the production
  channel — `porter` (the quay, then the lamps), `dipper` (the vats, then the
  errands), `careful` (simulate_law's pickpocket, goods sold to Marrow) and
  `scrounger` — each buying its own bread and bed, never fed by the harness;
  `--bed flophouse|bunk|rough`, `--agendas`.
- No trade or price change was needed: bread (1 cr) and pie (2 cr) already
  priced the day, and the porter's in-kind pay is Mag's own heel of bread.

Measured (simulate_labour, 40 seeds x 10 days, agendas off, flophouse beds;
"kept" is a day that ended fed and under a roof):

| policy | earned cr/day | food cr/day | bed cr/day | fed | roofed | kept | saved cr/day | min hp |
|---|---|---|---|---|---|---|---|---|
| porter | 2.38 | 1.21 | 0.97 | 99% | 97% | 97% | +0.20 | 12 |
| dipper | 3.09 | 1.98 | 0.89 | 95% | 89% | 89% | +0.22 | 0 |
| careful | 1.36 | 0.99 | 0.65 | 22% | 67% | 8% | −0.28 | 0 |
| scrounger | 1.14 | 0.18 | 0.97 | 98% | 97% | 95% | +0.04 | 14 |

An honest day covers bread and Old Nance's pallet on nearly every day with a
fifth of a crown over; a porter in the free guild bunk saves about 1.1 cr a
day. A reckless pickpocket lifts ~3.5 cr a day and a careful job fetches 7–10
at a fence, so thieving pays more, with its risk; a careful pickpocket on
purses alone keeps one day in twelve. Rejected by measurement: the porter's
wage priced by Honest Company standing (a neutral 0.85 floors 2 cr to 1: 1.66
cr a day, 84% kept, −0.32 a day, 0 hp) and candle-dipping at 3 cr (79% kept,
−0.31 a day). `tests/test_hue_and_cry.py` bounds the porter and the dipper
(8 seeds x 8 days).

**Restated:** the scrounging entry above says twelve hours in the gutters is
"nothing like a flophouse". That was measured sleeping rough. With a bed to
pay for, the same scrounger covers the 1-crown pallet on 97% of nights and
keeps 95% of days, saving nothing. It is a subsistence with a roof, and still
never a tool, a job or a crown put by (`forage.yaml`'s header says so too).

Boons and complications fire on every check in the city, so the v0.10–v0.12
harnesses were re-run with them at 40 seeds. Every bound holds, with drift
of a point or two:

| harness | measure | before | after |
|---|---|---|---|
| simulate_law | careful below `sought` (seed-days) | 100% | 100% |
| | reckless `wanted` by day 4 | 77.5% | 75% |
| | reckless / briber runs with an arrest | 80% / 80% | 82.5% / 82.5% |
| simulate_jobs | careful tier 1–2 carried out / caught | 83.3% / 0% | 80.8% / 0% |
| | blind tier 1–2 caught | 36.7% | 36.7% |
| | prepped Treasury carried out | 20% | 20% |
| simulate_agendas | idle `sought` by day 6 | 80% | 80% |
| | reckless net at its top band | 60% | 62.5% |
| simulate_scrounge | scrounger food/day, sold cr/day | 38.1, 0.97 | 38.4, 0.97 |

### Added — HUE & CRY: the streets at night (v0.14 task 4)

- **Night streets.** Every public street in Tallowmere now carries a
  `danger_dc` (its rougher end's: 6 for any street touching the Docks or the
  Snuffs, 4 for the rest of the low town, 2 on the Rise, Silk Row and the
  Hill); the three secret ways stay at 0, so the Undercroft and the roofs are
  how a thief keeps off the streets. `data/encounters/rules.yaml` gains the
  `trigger:` block (0.05 a point of danger, x0.15 by day, x0.3 at dawn, x0.5
  at dusk, x1.0 at night, less 0.02 a point of stealth), and
  `data/encounters/streets.yaml` ships five scenes: **cutpurses** who think
  you are easy (any street, any hour), a **press-gang** off the Fair Candace
  (arriving on the Docks, 22:00-04:00), a **drunk Lantern** (the watched
  streets, 21:00-02:00; hitting him commits `assault_watch` through the
  `deed` effect -- and, since he is no scheduled Lantern, the effect's new
  `report_precision: 0.6` has him tell the watch-house himself, blurred,
  when no Lantern on duty saw it, so the blow is never unfiled -- and losing
  to him is the cells), **old Wix the
  lamplighter's warning** (17:00-22:00; chestnuts, supper on the kerb, and a
  word about where not to walk) and **Silas Crook's toll-men** (the Snuffs,
  the Docks and Wickmarket, 20:00-03:00; paying the toll costs Honest
  Company standing, beating them earns it). Approaches through the existing
  skills and costs; outcomes through effects. Every scene has a way out that
  needs no roll, coin, item or hour (no soft-lock), no outcome takes more
  than 3 hp (no `death.yaml` until v0.17), and every arrest reveals the
  Undercroft, as the Lantern's stop does.
- **Engine: `on_roads: false`** (`engine/game/encounter.py::matches`). A row
  with no `triggers` matches every leg, and HUE & CRY's `watch_stop` has none
  because the Law's patrol opens it -- so the moment a street had danger it
  would have been drawn as a free Lantern stop out of nowhere. The key keeps a
  row off every road; `begin` still opens it. No other story writes it, and
  a test holds every flagship row matching exactly as before. docs/AUTHORING.md
  §3.7 documents road danger by the hour (the `trigger:` formula already had a
  `time_of_day` table, so no night-only edge key was needed) and the key.
- **`scripts/simulate_streets.py`**: a fresh thief walks one public street an
  hour, day and night, on the production channel, answering every scene with
  `run`; it reports the scene rate by daypart and by district, the scenes
  dealt, robberies, arrests and hp. The Law harness's thief
  (`simulate_law.Thief`, which the jobs, agendas, scrounge and labour
  harnesses share) now answers a street scene met on a walk the way it
  answers the Lantern (`run`, or the first way out needing no roll) instead
  of standing in it forever.

Measured (simulate_streets, 40 seeds x 3 days, 2537 legs):

| daypart | legs | a scene | | night, arriving at | a scene |
|---|---|---|---|---|---|
| dawn | 237 | 4.2% | | the Docks | 28.4% |
| day | 1031 | 0.3% | | the Snuffs | 28.6% |
| dusk | 357 | 9.0% | | Wickmarket | 22.2% |
| night | 912 | 19.7% | | Silk Row | 16.0% |
| | | | | Chandlers' Rise | 8.8% |
| | | | | Margrave's Hill | 7.2% |

A robbery in 23% of scenes, 0.09 cr lost per night leg, 0.44 arrests per 100
night legs, no hp lost to a scene. The first cut (cutpurses at weight 10 with
an easy `run`) robbed in 11% of scenes, 0.06 cr a night leg -- a night you
could ignore. A robbery takes two crowns: at three, the honest porter walking
home from the lamps through the Snuffs kept 92% of days, saved nothing, and
one run starved to 0 hp.

**Restated** (every v0.10-v0.14 harness at 40 seeds, before this task and
after; the harnesses walk at night):

| harness | measure | before | after |
|---|---|---|---|
| simulate_law | careful below `sought` (seed-days) | 100% | 100% |
| | reckless `wanted` by day 4 | 75% | 75% |
| | reckless / briber runs with an arrest | 82.5% / 82.5% | 82.5% / 82.5% |
| simulate_jobs | careful tier 1-2 carried out / caught | 80.8% / 0% | 80.6% / 0% |
| | blind tier 1-2 caught | 36.7% | 36.5% |
| | prepped Treasury carried out | 20% | 20% |
| simulate_agendas | idle `sought` by day 6 | 80% | 80% |
| | reckless net at its top band | 62.5% | 65% |
| simulate_scrounge | scrounger food/day, sold cr/day | 38.4, 0.97 | 37.3, 1.01 |
| simulate_labour | porter kept / saved cr a day / min hp | 97% / +0.20 / 12 | 94% / +0.05 / 12 |
| | dipper kept / saved cr a day | 89% / +0.22 | 87% / +0.10 |
| | scrounger kept | 95% | 93% |

Every asserted bound holds. The honest life moved most, and on purpose: the
porter's walk home at nine crosses the Snuffs, and one night in a few meets
someone. It still keeps 94% of days.

### Added — HUE & CRY: factions and the city's memory (v0.14 task 5)

- **Seven factions.** `data/world/factions.yaml` now declares the rest of
  the city beside the Honest Company: the Lantern Watch, the Worshipful
  Company of Chandlers, the Wickmarket stallholders, the Temple of the
  Everflame, the Margrave's household and the Silk Row houses. Each is wired
  only where something already in the story touches it -- a good shift at
  Marsh & Daughters is +1 with the Chandlers, Wickmarket's errands +1 with
  the stallholders, going round the lamps with Wren +1 with the Watch (the
  lamp ordinance is theirs), and striking a drunk Lantern -10 with the Watch.
  The Temple, the household and Silk Row are declared for Acts I-III and
  moved by nothing yet (recorded in CLAUDE.md, so they are not mistaken for
  finished). No wage or price is set by any standing; the labour harness
  numbers are unchanged.
- **Tallowmere's lore.** `paths.lore` / `paths.lore_db` and eight files in
  `data/lore/` (42 chunks): the city, the Everflame, the Magpie's legend,
  the Lantern Watch, the Honest Company, the Hanging Fair, the guilds and
  trade, and the hidden city. The secret places, the flame's heart and the
  Company's split are `gm_secrets` -- the narrator's, never Pip's -- and no
  sentence in the corpus puts a Magpie candidate beside the Magpie (asserted
  by test). `lore.db` is gitignored like every story's; build it with
  `CLOCKWORK_GAME=hue-and-cry python scripts/seed_lore.py`.

### Measured — HUE & CRY: the living city, all at once (v0.14 task 6)

Every harness re-run at 40 seeds on the finished v0.14 city (sleep, scrounging,
honest work and luck, night streets, factions, lore), on the production
channel. Every figure below reproduced the tables the earlier v0.14 tasks
recorded; no bound moved and none was restated.

**What a life in Tallowmere costs** (10 days, a flophouse bed; "kept" = fed
and under a roof that night; `scripts/simulate_labour.py`,
`scripts/simulate_scrounge.py`):

| way of getting by | earned / day | kept | saved / day | lowest hp |
|---|---|---|---|---|
| a porter for Dock Mag (two shifts) | 2.34 cr | 94% | +0.05 cr | 12 |
| a dipper at Marsh & Daughters | 3.10 cr | 87% | +0.10 cr | 0 on some seeds |
| a scrounger (full days) | 1.10 cr | 93% | -0.05 cr | 12 |
| a careful pickpocket (purses only) | 1.36 cr | 7% | -0.28 cr | 0 on some seeds |

An honest life is possible and thin; purses alone are not a living -- the
careful pickpocket needs jobs (`simulate_jobs`: tier 1-2 hauls 5.9 and 24.4 cr,
never caught) or honest work beside them. The reckless pickpocket earns about
3.5 cr a day and is wanted by day 4 on 75% of seeds (`simulate_law`). Where hp
reaches 0 there is still no respawn: `death.yaml` lands with v0.17.

**What the night costs** (`scripts/simulate_streets.py`, 2537 legs): a scene
on 19.7% of night legs (28% arriving at the Docks or the Snuffs, 7% on the
Hill), 9.0% at dusk, 4.2% at dawn, 0.3% by day; a robbery in 23% of scenes,
0.09 cr lost per night leg, 0.44 arrests per 100 night legs, no hp lost.

**The Law, jobs and agendas under the living city** (40 seeds): careful
thief below `sought` on 100% of seed-days; reckless `wanted` by day 4 on 75%,
arrested in 82% of runs; careful burglar caught on 0% of jobs; an idle player
`sought` by day 6 on 80% for the Magpie's work; Magpie robberies 9.8 a run;
the Magpie's roles over 90 seeds Wren 31, Silas 35, Imelda 24.

## [0.13.0] — 2026-09-25

**Engine seams for HUE & CRY's finish**, the first of the v1.0 stages: v1.0.0
no longer ships as one release at the end of the roadmap. From here it ships
as point releases — this release's engine seams, then living city, guild
economy, Acts I–II, Act III and its eight endings, the thief policy for
`simulate.py`, the bespoke UI plugin, and finally the art pack and live play —
tagged `v1.0.0` only once the last of those lands (owner, 2026-09-25; see the
spec's Goal section). This release closes the small seams the shipped systems
were still missing before content can be built on them: a secret place now
stays secret until something in play actually finds it; a custody predicate
and a jailbreak set-piece can free a held player; a declared world event can
force a scene and a deck can be dealt more than once; a death can end the run
in an ending with its epilogue shown, instead of a blank last screen; the
watch a death's hours bring no longer closes the arrest scene it just opened;
the wanted poster gets a word for how clearly the watch knows a face; and the
art generator now works for any story, not only the flagship.

### Fixed

- **A save already on THE LONG CON's cold-room stage can finish the case**
  (engine + content; `engine/game/locations.py::is_known`, `known_when:`,
  docs/AUTHORING.md §3.7). The drying room was revealed by a flag the
  `the_cold_room` stage set in its `on_enter` -- which a v0.12 save already
  on that stage had run under v0.12, with no reveal in it. Such a save could
  never be offered the room, and the stage's `complete_when` stands in it:
  the case could not finish. A secret place may now declare `known_when:`, a
  condition in the shared grammar that `is_known` asks afresh every time
  (derived, never stored), and the drying room declares the case at or past
  that stage; the one-shot flag is gone. `known_when` is checked at load --
  the loader logs and ignores a bad one, the validator reports it naming the
  graph file: known predicates, no combinator beside a sibling, not empty,
  only on a `secret: true` place, and none that needs a ledger or a quest
  (`disposition`, `days_in_stage`, `days_since_started`).
- **A terminal death's gate-skipping lock is its own, not the whole death's**
  (engine; `encounter.terminal_lock_in_progress`, `effects._e_ending`). The
  `ending_lock` effect honoured `terminal: true` for as long as any death was
  being handled -- including a respawn's hours, where an event, a card or a
  job tick could have written one and locked an ending nobody earned. It is
  now honoured only around the one lock `_terminal_ending_death` applies. A
  terminal death also closes the dying encounter now (a dead player is in no
  scene); custody stays, and a fall that killed mid-job closes the job
  `hurt`, as the docstring and AUTHORING §3.5 now say instead of "everything
  stays as it fell".
- **A finished run stops dying** (engine; `encounter._check_death_inner`). A
  terminal death leaves hp at the threshold, and every later hour re-ran it:
  another "You do not get up." and another refused lock, per hour. A run
  with `state.ended` set runs no death rules.
- **`clarity_words` refuses a digit or a repeated word** (engine;
  `law._load_clarity_words`). "Never a number" was only true of YAML
  numbers: `"2 witnesses"` loaded. Two thresholds sharing a word (case and
  edge spaces ignored) are a rise the player cannot hear. Both are load
  errors naming `law.yaml`.
- **Set-piece `requires:` refuses what it can never answer** (engine;
  `set_pieces._requires_problem`, `quests.condition_problem`).
  `is_available` evaluates with no ledger and no quest record, so
  `disposition`, `days_in_stage` and `days_since_started` there were unmet
  forever -- a piece that loads and is never offered. They are refused at
  load, as agendas already refused them. Set pieces, jobs' flashbacks,
  agendas, death.yaml's terminal and a location's `known_when` now share one
  public walker and check (`quests.condition_clauses`,
  `quests.condition_problem`) instead of four private copies reading the
  grammar's private keyword lists.
- **`generate_art.py`'s manifest editor refuses what it would get wrong**
  (tooling; `scripts/generate_art.py::merge_manifest_text`, `promote_plates`).
  A quoted key the entry finder missed (`"npc_brask":`) got a second, bare
  entry appended, and the re-parse -- where the last duplicate wins -- passed
  it; the re-parse now refuses duplicate keys. A manifest YAML cannot read
  raised a traceback past the CLI; it is a reported error now. A plate whose
  path would resolve outside `paths.art_root` is refused before any file is
  written. The flagship's `--promote --dry-run` said "promoted N"; it says it
  would, and promoted nothing.
- **The validator reads a reveal in `narrative_flags`** (engine;
  `validation.location_refs`). AUTHORING said a `location_known:<id>` listed
  in a stage's `narrative_flags` was checked as a location reference; only
  flag effects were. Both are now.
- **Generated art is cached per story** (engine;
  `engine/media/providers/base.py::ImageRequest.story`, `cache_key`). The
  disk-cache key was story-blind, so The Wicked Garden and Dev Story -- both
  with a `sophia` portrait -- shared one cached image, served to both at
  runtime and, through `generate_art.py --promote`, copyable into the wrong
  pack. A request now records the story running when it is made, and every
  story's key includes its slug except the flagship's, which keeps the
  original formula exactly so no image already cached for it is orphaned
  (asserted against known keys).
- **`art_missing.py` and the generator agree on what is missing** (tooling;
  `scripts/art_missing.py`). The brief counted a subject present the moment its
  id appeared in the manifest, whether or not the file existed, named the dawn
  plate `scenes/<id>.jpg` where the generator writes `scenes/<id>-dawn.jpg`,
  and printed a sizes table of 1280x720 for every story under a sentence saying
  it was read from `formats:` (NEON CITY's is 1344x768). It now briefs from
  `generate_art.plan_plates`, so both tools list the same plates at the same
  paths, and its paste block uses `times:`. The three committed briefs were
  regenerated; each lists the same subjects as before. `--out` writes the brief
  elsewhere.
- **The watch a death's hours bring stays at the door** (engine;
  `encounter._check_death_inner`, `encounter.resolve_approach`). A respawn's
  hours run `jobs.tick`, which can close an open job `caught` and open the
  arrest scene; the dying scene was ended AFTER those hours, so the same
  death closed the arrest scene it had just let open. The dying scene now
  ends before the hours, and `resolve_approach` clears only the scene its
  round played. Recorded as deferred in CLAUDE.md since v0.11.0.
- **A hidden path found by foraging is offered as travel** (engine;
  `foraging.shortcut_targets`). `intents._travel` read `to_id` from rows that
  carry `leads_to`, so a found path never offered the leg it opened to a
  place with no road -- `move_to` would walk it, nothing named it. The enum
  now offers it, labelled with what `move_to` charges (the shorter of road and
  path), and the map draws the same legs from the same function, so map and
  travel agree after foraging too. The flagship's options change only once a
  path is found; a fresh run's travel and map payload are unchanged.

### Added

- **Secret places stay secret until found** (engine;
  `engine/game/locations.py::is_known`, `KNOWN_FLAG_PREFIX`, docs/AUTHORING.md
  §3.7). `secret: true` was a promise only the map kept: `codex_places`
  withheld the place and its roads, while `intents._travel` built its enum
  from the raw graph -- so on turn one of HUE & CRY the model was offered
  "The Undercroft, 1h" by name, and THE LONG CON offered the drying room from
  the first visit to Harbour Road, three stages before the case sends anyone
  there. One predicate now decides whether a place is known -- not secret,
  stood in, visited, revealed, or the end of a discovered hidden path -- and
  the travel enum, the map payload and the resume choices all ask it. A story
  with no secret place is byte-identical (the flagship's travel options and
  map payload hash the same across all 20 locations before and after).
  `location_known:<id>` reveals a secret place, written by the ordinary
  `flag` effect from any hook, card or set piece, or raised by the narrator
  through a stage's `narrative_flags` -- a flag rather than a new effect
  kind, so it round-trips saves with the same prefix shape as foraging's
  `hidden_path_found:`; the validator reads its suffix as a location
  reference (a typo is a load error) and does not report a reveal as
  write-only (`ENGINE_READ_FLAG_PREFIXES`). A secret place may instead
  declare `known_when:` (see Fixed): THE LONG CON reveals the drying room
  that way, once the case reaches the `the_cold_room` stage. HUE & CRY's
  three secrets have no reveal yet (see CLAUDE.md, Deliberately deferred).
- **`move_to` refuses a secret place nobody has found** (engine;
  `GameEngine.move_to`). Any caller naming an unknown secret place gets an
  engine refusal ("You know of no way there." -- it does not name the place),
  which reaches the narrator as every refused move does, instead of a silent
  walk the travel enum would never have offered.
- **An art generator for any story: `generate_art.py --game <slug>`**
  (tooling; `scripts/generate_art.py::plan_plates`, `promote_plates`,
  `merge_manifest_text`, docs/AUTHORING.md §3.9). The script was
  flagship-shaped: no `--game`, five hardcoded Edgewood NPC ids, every
  location doubled across two evil phases, and `--promote` writing only item
  plates into the flagship's `things/`. Now any other story is planned from
  its own `paths.art_subjects` -- each location at every daypart its
  `times:` declares (one `base` plate if it declares none), every portrait,
  every item, nothing else -- and HUE & CRY plans 91 plates (19 locations x 4
  dayparts, 15 portraits). `--dry-run` lists kind, subject, daypart and target
  path and writes nothing; `--only locations:tallow_docks` / `--only
  portraits` and `--dayparts day,night` narrow it (an undeclared subject is an
  error, not an empty plan); `--missing` (default on) skips what
  `shipped.lookup` already resolves. `--promote` copies each generated plate
  from the cache under the story's `paths.art_root` as JPEG fitted to its
  `formats:` size, and writes it into `paths.art_manifest` as
  `locations.<id>.times.<daypart>`, `portraits.<id>` or `items.<id>` --
  editing only the lines of the entries it changes, so comments outside
  those entries survive, and re-parsing the result before writing anything. The
  flagship (the default, and `--game clockwork-dark`) keeps its plan: `--all
  --list` and `--all --prompts` print byte-identical output before and after,
  and nothing on its path activates a story.
- **Tests cannot launch the real Grok CLI** (tests;
  `tests/conftest.py::_no_real_grok_cli`). The model-server guard watches
  sockets; the Grok image provider shells out to a CLI that does its own
  networking, so an unstubbed test would have started a real generation (or,
  with no `grok` installed, passed quietly on a failed result). The
  provider's `subprocess` is now a refusing shim in every test not marked
  `live`, recorded and re-asserted at teardown like the socket guard; its
  canary is `test_the_conftest_guard_catches_a_real_cli_call`.
- **How clearly the watch knows your face, in words** (engine + authoring;
  `engine/world/law.py::clarity_word`, `best_precision`, docs/AUTHORING.md
  §3.11). The `law` payload gains `clarity` beside `wanted`: one word for the
  face worn, in the jurisdiction the player stands in, from the best
  precision among the live reports the watch there holds on it or on a face
  it links to it (a discharged or quashed deed draws nothing). It is what
  v1.0's wanted poster will sharpen its sketch by -- a word, never the
  number. `law.yaml` may author `clarity_words` (ascending, at least two
  strings); the default is "nothing", "a rumour", "a description", "a
  likeness" (no digit, no word twice), with the first meaning no live report and the rest splitting
  precision (0, 1] evenly, so the shipped hops 0.3 / 0.6 / 1.0 land one on
  each. The narrator's wanted line speaks the same word ("...: sought; it
  has a description of you."), so prose and poster cannot disagree.
  `recognition` now reads its precision through the same `best_precision`
  rather than its own loop. A story with no Law is unchanged: no `law` key,
  no line.
- **A death can end the story in an ending** (engine + authoring;
  `engine/game/encounter.py::_terminal_ending_death`, `endings.lock(...,
  terminal=True)`, docs/AUTHORING.md §3.5). `death.yaml` may declare
  `terminal: {when: <condition>, ending: <id>}`: a death that satisfies
  `when` (read before any respawn) ends the run, locks that ending and plays
  its module, so its epilogue shows -- the flagship's `phases`/`flag`
  terminal set `state.ended` and nothing else, a blank last screen. The lock
  skips the ending's own `requires`/`completable` (the death is its
  eligibility) through the `ending_lock` effect's `terminal: true`, which is
  refused anywhere but the death's own lock (see Fixed). A misspelt ending, an unknown
  predicate or a malformed `when` is a load error naming `death.yaml`, and
  the content validator reports the same (`check_death_rules`). The
  flagship's terminal and respawn and neon-city's respawn are byte-identical
  (sha256 of the death record and the full save, measured before and after).
- **A declared world event can force a scene** (engine + authoring;
  `engine/world/schedules.py::_declared_event`,
  `engine/game/clocks.py::event_forced_scene`, docs/AUTHORING.md §3.3 and
  §3.7). `forces_scene: <deck or card id>` on an entry of the
  `world_schedules` `events:` block rides the event's payload and is read by
  the same `clocks.forced_scenes` a clock beat's promise is answered through
  -- one path, not two. The promise stands only while the event is active.
  The validator (`check_declared_event_scenes`) requires the id to name a
  deck or card, and reports one declared in a story with no decks against
  the schedules file.
- **Decks can deal again: `repeatable: true`** (engine + authoring;
  `engine/content/director.py::rearm`, `Deck.repeatable`, docs/AUTHORING.md
  §3.3). A repeatable deck is still spent by its deal, and re-arms only once
  its trigger -- its `when:`, or an active world event forcing it -- has been
  seen false since: one deal per rising edge. A deck gated
  `{in_custody: true}` deals on each arrest and never twice in one stay. The
  fall is recorded by clearing the played flags through `apply_effect`, so it
  rides the save; it is read at the turn, so how the clock was cut between
  turns cannot change it. A clock-forced deck never re-arms (its promise is
  permanent). The validator reports a non-bool `repeatable`. No shipped deck
  or event opts in, and the-long-con, wicked-garden and dev-story deal
  byte-identically: a fixed 40-turn director walk of each, recorded before
  this change, replays to the same hands and played flags
  (`tests/test_forced_and_repeatable_decks.py`).
- **`in_custody` is a condition predicate** (engine + authoring;
  `engine/world/law.py::_p_in_custody`, docs/AUTHORING.md §3.11).
  `{in_custody: true}` holds exactly while the watch holds the player; the
  `arrest` effect writes the custody record and sets no flag, so nothing
  authored could ask it before. False in a story with no Law, whatever
  `state.law` carries. `engine.world.law` joins `quests._GRAMMAR_MODULES`, and
  the agendas validator counts it as a Law predicate.
- **Set-pieces take a `requires:` condition** (authoring;
  `engine/challenges/set_pieces.py`). Any shared-grammar condition, ANDed with
  the existing location and flag gates and evaluated only for a piece that
  declares one; its predicate names are checked at load (an unknown one, a
  sibling beside a group combinator, or one needing a ledger or a quest logs
  and skips the piece).
- **An authored set-piece may pay `release`** (engine;
  `engine/challenges/spec.py`, `AUTHORED_CHALLENGE_EFFECT_TYPES`). A
  break-out gated `requires: {in_custody: true}` is offered in the cell and
  its success frees the player -- custody cleared, nothing discharged, nothing
  else charged. `set_pieces.start` now validates with `authored=True`, which
  also admits the structural kinds (`ending_*`, `quash_reports`) as threads
  and deck gates already had; every magnitude clamp is unchanged. `release`
  is NOT structural: a model-composed challenge, a thread and a deck gate
  still drop it. The flagship's set-pieces bound identically on both paths
  (asserted), and no shipped set-piece declares `requires:`, so every story's
  turns are unchanged.

## [0.12.0] — 2026-09-25

**Agendas.** Tallowmere moves whether or not you do. A thief chosen by the
seed — one of three people, never revealed, never stored — robs the city's
shining houses by night, and the watch takes the Magpie for you: a player
who never steals a spoon is `noticed` in two days and `sought` in about
five. Captain Ardane hears the reports, reads the files, tightens her net
and, pushed far enough, swears out a warrant. Silas Crook works the guild
from inside, cleaning out the Honest Company's own ward and pouncing if you
rob Mother Gannet yourself. None of it is a model plan: every move and
reaction is authored data, evaluated deterministically on in-game hours,
replaying identically from the same seed and the same choices. The narrator
learns of it only the way the player could — a private sign where it was
left, a rumour once it is common talk — and never the number behind it.

### Added

- **Agendas: the data, the state and seed-chosen roles** (engine;
  `paths.agendas`, `engine/world/agendas.py`, effect kind `agenda_mark`,
  `GameState.agendas`). A story that declares `paths.agendas` names one file:
  `roles` -- hidden identities the seed chooses from a list of scheduled NPCs
  (`stable_rng(seed, "agenda:<role>")`, derived on every read and never
  stored, so a save neither changes nor reveals who the Magpie is), each with
  an optional `mask` (what agenda text calls the chosen NPC until
  `unmask_when` holds) -- and `agendas`, each an owner (an NPC or a role), a GM-facing goal,
  a clock the story declares `visibility: hidden` with a row in
  `paths.clocks`, moves on a cadence (`every_hours`, `start_hour`,
  `at_hours`, a `when` gate, a `premise`/`fence`/`witness` selector, effects,
  a clock `advance`, an optional `robs` and a `trace`) and edge-triggered
  reactions. Every content fault is a ValueError naming the file: an unknown
  owner or role member, an undeclared, untabled or non-hidden clock, an
  unknown predicate anywhere in a gate, a `disposition` gate (the agendas pass
  has no ledger), an unknown selector key, a `premise` selector without
  premises, a `witness` selector or Law predicate without a Law, a cadence
  below one hour, a bad `trace.where`. `agenda_mark` is the only writer of the
  pass's bookkeeping. A story without `paths.agendas` carries only an empty
  `agendas` in its save.
- **Agendas: moves on the clock** (engine; `agendas.Walk`/`begin`/`advance`,
  `candidates`/`select`, effect kinds `agenda_hit` and `agenda_trace`, rng
  stream `AGENDA`, moved-journal kind `agenda`). `advance_time` now opens the
  agendas pass. For each whole hour crossed, each due move fires when all of
  these hold:
  - its cadence has elapsed, or it has never fired and `start_hour` has passed;
  - `at_hours`, if given, includes the hour of day;
  - `when` holds;
  - its selector finds a target.

  Selectors pick from sorted candidates. One candidate draws nothing; several
  draw once on `AGENDA`. The `premise` selector filters on district, type,
  tier, loot tag and owner; with `not_robbed` it skips houses robbed by the
  player *or* by an agenda, and the house of the player's OPEN job (the
  Magpie could otherwise empty a strongroom under the thief's hands, mid-job).
  `fence` finds a vendor with `fence: true`.
  `witness` finds an NPC holding a live sighting of a face linked to `knows`.

  When a move fires:
  - its effects apply, with `{target}`, `{target_name}`, `{target_district}`,
    `{target_jurisdiction}` and `{owner}` filled in;
  - its hidden clock moves through `value`. A beat it crosses fires at the
    end of that hour, so a `reset_to` or a beat's flags are in place before
    the next hour's moves;
  - `robs: true` records the robbery through `agenda_hit`. It goes in the
    agenda's own `hits`, never in the player's `jobs.robbed`;
  - its trace is written through `agenda_trace` (ids `t<n>` from
    `state.agendas["trace_seq"]`). A `public: true` trace is also journalled
    as common talk.

  The pass is walked INSIDE the Law's pass, hour by hour (`law.propagate`
  gains an optional `each_hour` hook). A report a move files therefore cools
  and travels exactly as if it had come from a shorter call: twelve one-hour
  calls and one twelve-hour call leave `state.agendas` and the clocks
  identical, and `state.law` identical within a day (a Law row's `day` is the
  day the call ends, so a call that crosses midnight stamps a later `day`
  than hourly calls would; no agenda predicate reads it). The walk takes at
  most 48 hours per call, the Law's cap.
  The first call on a new state or an old save walks only the hours that call
  crosses, never the past.
- **Agendas: reactions** (engine; `agendas._try_reaction`, in `Walk`). At
  every hour the pass walks, after that hour's moves, each agenda (sorted)
  evaluates its reactions (declared order). A reaction fires when its `on`
  turns from false to true; the first evaluation of a condition already true
  counts, and `once: true` fires at most once ever, otherwise it fires again
  after falling and rising. Firing applies its effects (`{owner}` filled in)
  and its clock `advance`; a beat that crosses fires at the end of the hour
  with the moves' beats. `truth` is written through `agenda_mark` only when
  it changes, so a reaction that never held leaves nothing in the save.
  Because reactions follow the moves, one answers a move of the same hour --
  a lift's report raising `wanted`, the robbery as an `agenda_hit` -- and
  `reported_to npc_ardane` fires in the very hour the Law's talk carries the
  word to him. Twelve one-hour calls and one twelve-hour call still agree,
  with reactions that set a flag a later move reads and that wind a clock
  across a `reset_to` beat. No predicate an agenda may use reads a Law row's
  `day` stamp.
- **A house an agenda robbed is bare when you get there** (engine;
  `jobs.emptied`, `resolve_stage`, `job_stage`'s `emptied`). Before, a player
  job on a house the Magpie had already robbed drew its full take, and the
  prose contradicted the town talk. Now `burgle` still opens it (the thief
  need not know), but the score finds nothing: its receipt carries
  `emptied: true`, no loot is drawn and no `JOB` draw is spent on loot. The
  narrator is told in words -- the stage summary ("found it already bare:
  someone had been there first"), the JOB block while the job is open, and
  the close line. The job still counts as done: a clean or noisy getaway
  records the house in `jobs.robbed`, so Mother Gannet's Silk Row contract
  pays on a house the Magpie emptied.
- **A bribe that lost the only file silences the witness.** `reported_to` and
  the `witness` selector treated a deed as dead only if it was quashed in the
  jurisdiction where it was DONE. The Law files a report where the watchman
  HEARD it, so a lift up in town told to the captain in the village is filed
  in the village, and quashing the village's file left the captain acting on
  it. A sighting is now dead when its deed is discharged, or quashed
  somewhere with no report of it standing anywhere; filed in two houses and
  lost in one, it is still live.
- **The agendas loader rejects more inert shapes:**
  - `days_in_stage` and `days_since_started` gates (the pass evaluates no
    quest);
  - an `agenda_hit` naming an undeclared agenda, or a premise id no seed can
    lay out (`premises.possible_ids`);
  - a Law-writing effect (`report`, `witness`, `quash_reports`, ...) in a
    story with no Law;
  - any `agenda_*` bookkeeping effect written into a move;
  - a placeholder nothing can fill: a target placeholder without a `select`,
    an unknown name, or an id-valued placeholder in a trace's prose (a
    trace may use only `{target_name}`);
  - a trace (private or public) containing any role candidate's display name
    or any declared alias, of any candidate -- matched as the mask matches.
    The mask guards only the seed's chosen NPC; this makes "no sign names a
    candidate" a schema invariant, including a sign in an agenda a candidate
    owns outright;
  - a reaction YAML read with a bare `on:` key (the boolean true): the error
    says to quote it, `"on":`, instead of "a reaction needs an `on` trigger".
- **Condition predicates `wanted`, `reported_to`, `agenda_hit`**, and an
  `owner` filter on `premise_robbed`. `wanted {guise?, jurisdiction?, min}` is
  the Law's wanted band here at or above `min`; `reported_to {npc, guise?}` is
  a live (not discharged, not quashed) witness row held by that person for a
  face the watch links to `guise`; `agenda_hit {agenda?, premise?, district?}`
  reads the premises an agenda has robbed.
- **Premise owners.** An anchor premise may declare `owner: <scheduled npc>`
  (validated at load); `premises.owner(state, id)` answers the anchor's owner,
  else the first household member.
- **Agendas: the narrator sees only what the player could know** (engine;
  `prompts.agenda_block`, effect kind `agenda_trace_seen`,
  `agendas.signs_here`/`mask_text`/`masked_terms`/`revealed`).
  - **Signs where they were left.** A private trace waits at its location.
    Standing there, the narrator gets "SIGNS HERE (the world moved without
    you; work in what fits, never explain it):" with the unseen ones (at most
    five). They get the same two steps as the moved journal: prompt
    assembly records what it rendered, so an evaluator retry sees the same
    signs, and the turn records them seen through `agenda_trace_seen` once
    the narrator has written. A public trace is never a sign; it went to the
    moved journal, unlocated, as common talk.
  - **Progress** reaches the narrator only as the agenda clock's `label` and
    band in the GM-only `_clocks_block`. It never gets the goal, an id or a
    number.
  - **The secret is the link, not the name.** Until a role's `unmask_when`
    holds, no agenda-authored text (a sign, or a public trace in the moved
    journal) names the role's chosen NPC. Their display name, and any
    `mask.aliases` declared for THAT candidate, reads as `mask.instead`.
    Matching is word-bounded, and it is read from state every prompt. The
    name is case-sensitive, so "a wren on the sill" stays a bird. A leading
    "the"/"The" is not case-sensitive and is swallowed, so "The Wren" reads
    "The Magpie". An alias written with its article ("the lamplighter")
    requires that article. At a sentence start the replacement is
    capitalised. The other candidates are never touched. The cast block, the
    storyteller prompt, the client roster and the narration are not touched
    either, because masking one person's name everywhere would point at
    them.
  - **Once earned**, the GM-only line gains "WHO THE MAGPIE IS (the player has
    earned this; name them freely): Wren, the lamplighter.", and agenda text
    names them normally.
  - **The loader** now requires `unmask_when` on a `mask` (a mask that can
    never lift is a load error naming the file). It also accepts an optional
    `aliases: {<candidate>: [names]}`, keyed by candidate so that one
    person's nickname is never masked when the seed chose another.
  - **Unchanged without agendas.** A story with no `paths.agendas` builds the
    same prompt.
  - **NOT WIRED rows** in docs/GOVERNANCE.md:
    - agenda moves on the notice board;
    - `fence {most: hot_goods}`;
    - `disposition` and quest-progress predicates in agenda conditions;
    - the static spoiler table's narration half:
      `AwarenessGateInterceptor.run_post` has no production caller.
- **HUE & CRY: the city moves without you** (content; `games/hue-and-cry/`
  `data/rules/agendas.yaml`, `data/rules/clocks.yaml`, new `state.yaml`,
  anchor `owner`s, `prompts/storyteller.md`). Three agendas, each on a hidden
  clock:
  - **The Magpie** is one of Wren, Silas Crook and Lady Imelda Vessaline,
    chosen by the seed. Most nights between 01:00 and 03:00 it robs a
    tier-2 to tier-4 house with shining loot (never the Treasury: the
    Everflame is v1.0's). Each robbery files a half-seen burglary against the
    Magpie's face where the house stands, and the watch takes the Magpie for
    you (`law.yaml` `links`). So a player who never steals a spoon is
    `noticed` in two days and `sought` in about five. The robbery is town
    talk by breakfast: a public trace, "the Magpie had <house> in the night,
    and left a single black feather on the sill".
  - **Captain Ardane** winds `ardane_net` when:
    - a live sighting reaches her;
    - the Magpie's file first reaches `sought`, and later `hunted`, in the
      Wick wards or up the Rise;
    - the Magpie touches Margrave's Hill (fired in 36 of 40 idle runs within
    ten days, median day 4.5);
    - she reads the files every other morning, while the file stands at
      `wanted` anywhere;
    - she takes a statement every fourth day from someone who has seen the
      Magpie's face. The statement is her own half-seen report, and it leaves
      a watchman's chalk mark on a wall where the deed was seen.

    At 6 the Watch doubles its shifts. At 12 she swears out a warrant: a
    clear, sworn burglary on the Magpie's file in the Wick and the Rise.
  - **Silas Crook** has his people clean out a tier-1/2 house in the Snuffs
    every other night. Each one costs your standing with the Honest Company
    (-2), and the Snuffs ask where the Magpie was. Once his rise reaches 3,
    he goes for the strike fund in Mother Gannet's House. He pounces once,
    for -5 and two points of his clock, if you rob a house Gannet owns.
  - **No trace or effect names any of the three candidates, in any seed.**
    The mask (`instead: "the Magpie"`, with per-candidate aliases) guards
    the one place a name could slip in: a house's own name. The Wren alias
    is lower-case "the lamplighter" on purpose, because four taverns are
    "The ... Lamplighter". The unmask flag is `magpie_unmasked`, and
    **nothing sets it this release**: the reveal is v1.0's.
  - No forced scenes; there are no decks yet. The beats set flags and write
    to the moved journal.
  - Anchor owners: `gannets_house` npc_gannet, `vessaline_manor` npc_imelda,
    `captains_office` npc_ardane, `margraves_treasury` npc_steward_quill.
  - `storyteller.md` gains "THE CITY MOVES WITHOUT YOU". It covers warmth,
    real stakes and never explaining the machinery, and it points at no
    candidate.
- **`scripts/simulate_agendas.py`** (rule 10). A 40-seed x 10-day harness on
  the production channel: `simulate_jobs.Burglar`, which is
  `simulate_law.Thief`. Three policies:
  - `idle` never steals and measures the hook;
  - `careful` is the Law's careful thief, plus a cased burglary on days 3, 5,
    7 and 9;
  - `reckless` is the Law's reckless thief, plus a blind burglary at 23:00
    on even days.

  `--set <agenda>.<move>.<key>=N` patches a number for one process. Measured,
  final numbers:

  | | idle | careful | reckless |
  |---|---|---|---|
  | Magpie robberies / run | 9.8 (8..11) | 9.7 | 9.9 |
  | first noticed / sought (median day) | 2 / 5 | 2 / 5 | 1 / 2 |
  | `sought` by day 6 | 80% | 95% | 100% |
  | seed-days below `sought` | 42% | 40% | 16% |
  | player jobs; collision with the Magpie (any agenda) | -- | 127; 9% (16%) | 140; 7% (11%) |
  | Ardane top band (utmost, >= 10 of 12) reached by day 10 | 0% | 0% | 60% (median day 9) |
  | Ardane strong (>= 8) | 0% | 0% | 92% (median day 6) |
  | Ardane full (warrant) | 0% | 0% | 22% |
  | Silas moves / run; Company standing | 3.3; -6.9 | 3.1; -6.6 | 3.0; -6.3 |
  | traces / run (max), all unseen | 13.0 (15) | 12.8 (15) | 15.6 (17) |
  | runs with an arrest | 2% | 0% | 88% |

  Over 90 seeds the Magpie is Wren 31 times, Silas 35 and Imelda 24.
  Captain Ardane's `the_hill_is_touched` fires in 36 of 40 idle runs within
  ten days (median day 4.5).

  **Re-measured after the final fixes** (no mid-job theft; an emptied house
  draws nothing, so a seed's later `JOB` rolls shift). `idle` is unchanged.
  What moved, before -> after: careful robberies 9.8 -> 9.7, jobs 126 -> 127,
  collisions 10% (18%) -> 9% (16%), runs with an arrest 2% -> 0%; reckless
  Ardane top band median day 8 -> 9, warrant 25% -> 22%, Silas 3.1 -> 3.0
  moves and -6.6 -> -6.3 standing. Every bound in `tests/test_hue_and_cry.py`
  still holds; no constant changed.

  **First tuning.** Every Ardane reaction was level-edged, `reads_the_files`
  ran daily, `takes_a_statement` every two days, hunted gave +2 and the clock
  max was 10. A reckless thief filled the net by day 4 (top band day 4), and
  the clock counted the churn of bands dipping and recovering rather than
  the case. Now each reaction fires once, `hunted` gives +1, files are read
  every 48h, statements are taken every 96h and the max is 12. Traces are
  never pruned, and ten days leave at most 17.
- **The Law and jobs harnesses measure with agendas OFF** (`simulate_law.py`
  v0.3.0 `agendas_off()` / `--agendas`; `simulate_jobs.py` v0.2.0
  `--agendas`). With the Magpie on, a careful pickpocket is below `sought` on
  42% of seed-days, not 100%: the Magpie's robberies land on its name as they
  land on anyone's. That v0.10 bound measured the thief's OWN conduct, so it
  is still asserted with agendas off. It is RESTATED with them on
  (`test_with_the_magpie_on_a_careful_thief_is_sought_like_anyone`): careful
  is within ten points of a player who never steals (40% vs 42% over the
  harness's 40 seeds; the test's 12 seeds measure 39% vs 40%), and
  reckless stands out (16%). The other Law bounds hold either way (on:
  reckless wanted by day 4 70%, arrested 78%, briber 75%). Job outcomes
  barely move with agendas on, but they are not identical: `greedy` makes
  79 jobs rather than 80 (true before the final fixes too), and since a score
  on a house the Magpie emptied draws nothing (and spends no `JOB` draw),
  blind's haul falls 13.2 -> 12.4 and careful's 14.7 -> 13.2, with a point or
  two of drift in their outcome shares (40 seeds, `simulate_jobs.py
  --agendas`). `deeds_filed` would also count the Magpie's burglaries as the
  job's. The switch patches
  `agendas.declared`, because an empty `paths.*` overlay key is answered from
  the manifest (`engine/config.py`). A test guards that it really switches
  the pass off.

## [0.11.0] — 2026-09-24

**Jobs & flashbacks**, the third of the four v0.9 engine features, proven
against HUE & CRY: Tallowmere's houses can now be burgled. `burgle` opens a
job on any unrobbed premise and walks it stage by stage — approach, entry,
past whoever's inside, the strongroom, the getaway — its odds moved by what
was really cased and what is really carried, its failures raising a per-job
alarm that can wake the house and send for the Lantern Watch. A Blades-style
`flashback` mid-job may only claim a preparation the player's own history
makes plausible — a bribed servant, a planted tool, a rota learned in
advance — spending a veiled `prep` meter earned only by casing. Mother
Gannet's guild strikes its first contract on the back of it. The narrator
and the player's own screen see the same house, stage, obstacle and alarm
the engine does, in words, never a number.

### Added

- **Jobs: the data and opening a job** (engine; `paths.jobs`,
  `engine/world/jobs.py`, effect kinds `job_open` and `job_close`, verb
  `burgle` → skill `begin_job`). A story that declares `paths.jobs` names one
  file: five derived stages with their hours, the band each premise tier
  starts from, the entry approaches, what each security feature and carried
  tool does to a stage, the alarm and prep meters, flashbacks, and an anchored
  premise's own extra stages (spliced in after its `after` stage). The loader
  fails naming the file for an unknown band or skill, a feature no premise
  declares, a tool the registry lacks, an `anchors` key that is not an
  anchored premise, a flashback `requires` naming an unknown predicate, band
  lists that do not fit their meter, a tier some premise can have with no
  band, a jobs file in a story without premises, and — where a Law is
  declared — an `alarm.deed` the Law does not know. `burgle` offers the
  unrobbed premises of the player's district and opens a job held in the
  new saved `jobs` field; while a job is open it owns the turn
  (`intents.scene_owns_turn`), so ordinary verbs are withdrawn and the Law's
  patrol does not stop a player mid-burglary. Every refusal (no jobs, held,
  a job already open, a scene running, unknown house, wrong district,
  already robbed) spends no time. A closed job whose score was carried out
  (`clean`/`noisy`) marks the premise robbed. Three condition predicates join
  the shared grammar for flashbacks and contracts: `premise_cased`,
  `premise_robbed`, `job`. Stages, the alarm and flashbacks themselves land
  in the following changes. A story without `paths.jobs` is unchanged apart
  from an empty `jobs` field in its save.
- **Jobs: stages, the alarm, the score and the getaway** (engine;
  `jobs.resolve_stage`/`abort`/`tick`/`band_for`, `checks.shift_band`, effect
  kinds `job_stage` and `job_alarm`, RNG stream `job`, verbs `job` → skill
  `job_stage` and `abort` → skill `abort_job`). An open job now walks its
  stages one turn at a time: `job` offers the current stage's approaches (the
  story's ways in at the entry, else the stage's one approach) and `abort`
  walks away with nothing, spending no time. Each stage spends its in-game
  hours before it rolls, so the household inside is whoever is home by then.
  The band is the premise tier's, walked by the stage, every security feature
  that applies (a cased one at its known shift), every carried tool that
  applies and any banked flashback shift, and each step that moved it comes
  back as a reason in words. A success advances cleanly; a partial advances
  at a cost (the alarm rises a little); a failure does not advance, raises
  the alarm further, gets the thief SEEN by the household member in the way
  (a real Law witness) or, at an entry the story marks `hurts: true` (a new
  optional per-entry key), is a fall that costs hp under the story's death
  rules; a death while a job is open (a fall, or the stage's hours taking
  the last hp) closes it `hurt` beside the custody release in
  `encounter.check_death`, so the thief never wakes still offered the house.
  Inside, whoever is no longer at home by the roll is dropped from the queue
  first, so only someone present is rolled against or can see the thief. One
  stage turn files at most one Law deed, however many saw it. A
  full alarm wakes the house, which shouts for the watch; after the story's
  delay in further in-game hours -- the job's own stage hours, since the
  wall-clock world tick (`run_turn`'s background tick) does not run while a
  job is open and is re-stamped so no burst of hours arrives when it closes
  -- the job closes `caught` and the Law's arrest scene opens -- with no
  Law, it closes `aborted` and nothing is filed, and the narrator hears
  that the house woke, not that the player walked away (`job_close` stamps
  `by: player` only for `abort`). The score draws loot on the
  new stream and names the house's secret if casing found one; a good getaway
  carries the loot out hot (theft provenance written), marks the house robbed
  and commits the alarm's deed on the street. Anchored premises' extra stages
  roll their authored skill and band. No authored scene is dealt while a job
  is open, and none can take the turn from one.
- **Jobs: prep and flashbacks** (engine; `jobs.legal_flashbacks`/`flashback`/
  `prep_band`, effect kind `job_prep`, verb `flashback` → skill
  `call_flashback`, predicates `premise_cased`/`premise_robbed`/`job` proven
  in the shared grammar). The veiled `prep` meter is earned only by casing --
  `premises.case` pays `prep.per_case` into it, capped at `prep.max`, and only
  on a watch that actually learned something, never a refused one. Mid-job,
  `flashback <kind>` calls on something arranged beforehand: it spends prep
  (and coin, where named) through effects, banks its `effect` into the
  current stage -- a shift into the band, or the first obstacles gone from
  `inside`, initialised the same deterministic way a roll there would be --
  and marks the kind used for the rest of the job. `legal_flashbacks` is what
  the verb offers: a kind whose stage matches, not used yet, affordable, and
  whose `requires` (`{district}`/`{premise}` filled from the open job) the
  shared condition grammar accepts. `exposure: household` draws one member of
  the premise on the `JOB` stream and, only where a Law is declared, commits
  the alarm's deed with them `certain` -- a real, named witness; with no Law,
  nothing is drawn or filed. A flashback never calls `advance_time`: the
  present stage's odds and its costs change, but no hour passes. A story
  without `paths.jobs` pays nothing for any of this, casing included.
- **Jobs: the narrator and the player see the job** (engine;
  `prompts.job_block`, `jobs.stage_words`/`stage_labels`/
  `current_obstacle_label`/`flashback_label_this_turn`, `state.py`'s `job`
  payload, `evaluator.contradicts`). The world-state block gains a JOB
  section whenever one is open or closed this turn: the house by name, the
  stage in words (never its id or a difficulty band), the obstacle in the
  way (a household member by display name, a security feature by its own
  authored `text` -- never the bare id), the reasons moving this stage's
  odds (`band_for`'s own words), which flashback paid off -- by its label,
  on the turn it was called only -- and the alarm, as a word; a job that
  just closed says how. A security feature's reason ("cased already"/"not
  yet cased") now names it by the same authored `text` the obstacle line
  uses, rather than its id with underscores swapped, so the two lines never
  disagree. `to_client_dict` ships the same facts as `job`:
  `{"active": null | {premise_name, stage_label, stages, at, alarm},
  "prep": "<band>"}`, `prep` living ONLY at the top level (not duplicated
  inside `active`) since it is earned by casing whether or not a job is
  open. A story that declares no `paths.jobs` sees no `job` key at all, and
  the flagship's payload stays byte-identical. `contradicts` gains a fourth
  anchored opposite: a clean, silent entry claimed over an ENTRY `job_stage`
  receipt whose `outcome` is `noisy`/`seen` (undone by a contrastive
  "but"/"until"/"though"/"yet" later in the same sentence, so honest prose
  that owns up to the noise a clause later is not caught), and getting
  inside claimed over an ENTRY stage receipt whose `advanced` is `False` --
  both entry-only, since at every later stage the thief is already in: a
  failed roll there is honestly narrated as such, and noise at the maid or
  the strongroom says nothing about how quietly they got in.
  Anchored the same way as the Law's own `_CLAIMS_UNSEEN`. A flashback now
  stamps `active.last_flashback` (`{label, turn}`) through `job_stage`,
  mirroring the Law's `last_deed.turn`.
- **Jobs: authored jobs and guild contracts** (engine; `engine/world/jobs.py`'s
  `_load_features`/`_load_tools`, docs). A `features` or `tools` row may now
  name an anchor's own stage id (`anchors.<id>.stages[].id`), not only the
  five derived stages — a security feature or a carried tool on the vault
  floor is read exactly the same way as one on the front door: the feature's
  known shift once cased, the tool's shift, banked flashback shifts, summed
  and clamped once with the anchor's own authored band. Naming a stage that
  is neither of the five nor any anchor's own is still a load fault naming
  the file. Three rows that used to load and then do nothing (or worse) are
  now load faults naming the file too: a feature on an anchor's stage whose
  own anchor's `security` does not declare it (no premise that reaches that
  stage could carry it), `obstacle: true` on any stage but `inside` (it
  blocked `inside` while its shift applied nowhere), and `entries` on a
  feature or tool whose stage does not include `entry` (the filter binds only
  there). A guild contract needed **no new engine surface**: it is a plain
  `paths.threads` template whose `requires` gates where it can be struck,
  whose `discharge_requires` reads the existing `premise_robbed` predicate
  (filtering by premise, type and district together) so it cannot be settled
  until a job has actually robbed a matching house, whose `on_discharge` pays
  the fee net of the Guild's cut as one `gold` effect, and whose `on_break`
  sours the Guild as one `reputation` effect once `due_in_days` passes
  unpaid — `threads.expire_due`, already run on every day tick, breaks it
  exactly as it breaks any other bargain. `docs/AUTHORING.md` gains a
  `paths.jobs` section (§3.12) written against the loader as it actually is,
  with the contracts-as-threads recipe and a worked example.
- **HUE & CRY's jobs, measured** (content and a harness; `games/hue-and-cry`
  declares `paths.jobs` → `data/rules/jobs.yaml`, new
  `scripts/simulate_jobs.py`). Tallowmere's houses can be burgled: `burgle`
  opens a job on any unrobbed house in the district, and it is walked stage by
  stage — the approach, a way in (the door, a window, over the roof with a
  fall to pay for failing, or through the cellar), whoever is inside, the
  strongroom, the getaway. Every security row of all eight house types and
  four anchors now does something to a named stage, cased and uncased (the
  greasy step, the hanging tapers, the fat old mastiff, the Margrave's bell
  floor), and `tests/test_hue_and_cry.py` fails the suite if a new row ships
  without a line. The Treasury gains its own stage, `vault_floor` ("the vault
  floor on its springs"), carrying its `bell_floor` row; Vessaline House gets
  none (its French lock is a harder strongroom, which is what it is). The
  Treasury's household now lists its night guard first, so the one man a
  `bribed_servant` flashback can have bought is the one on the door. New
  items `lockpicks` (door, cellar and strongroom; kept) and `smoke_pellet`
  (one getaway; spent), sold by Marrow in the Snuffs at 15 and 4 crowns. The
  Law gains the `burglary` deed at severity 3. Mother Gannet's first contract
  (`gannet_silk_row`): struck at the Porters' Hall, any house on Silk Row
  inside three days, fifteen crowns once one has been robbed (twenty less the
  Company's quarter), and left undone it sours `honest_company`. It is struck
  only while no Silk Row house has been robbed (`requires`' `none:` group),
  since the discharge cannot tell a robbery done for the contract from one
  done before it. `bribed_servant` asks `premise_cased` (you watched this
  house), not `visited` its street. Any house,
  not only a townhouse: Silk Row's houses are drawn per seed and on 7 of the
  first 300 seeds it drew no townhouse, which made a townhouse contract one
  that could only break; every seed has Silk Row houses to rob (asserted over
  300 seeds). HUE & CRY now declares `paths.factions`
  (`data/world/factions.yaml`) with that one faction, so the break costs a
  standing the story owns instead of logging "Unknown faction" (asserted:
  breaking the contract logs no warning). No Tallowmere vendor declares a
  faction, so no price moves. The
  storyteller prompt gains a paragraph on how a job feels in Tallowmere.

  **Measured** (AGENTS.md rule 10) with `scripts/simulate_jobs.py`, 40 seeds,
  every action through `tool_dispatcher.execute_intent`: `blind` (tier-1/2,
  uncased, empty-handed, whenever, by the door, never walks away), `careful`
  (lockpicks, cases to two lines, waits for the empty hour, best way in,
  flashbacks, walks away from a roused house), `greedy` (the careful method
  plus a smoke pellet, fully cased, a tier-3+ house then the Treasury at
  23:00, never walks away) and `greedy_bare` (the Treasury the blind way).
  Share of jobs; "caught" is the watch at the door, "arrested" is losing the
  Lantern's stop after it; haul is the registry value carried out.

  First tuning (the plan's starting numbers):

  | policy / rows | clean | noisy | caught | aborted | mean alarm | flashbacks | prep at start | deeds filed | arrested | haul |
  |---|---|---|---|---|---|---|---|---|---|---|
  | blind tier 1 | 10% | 49% | 41% | 0% | 2.61 | 0 | 0 | 0.39 | 15% | 5.7 |
  | blind tier 2 | 2% | 20% | 79% | 0% | 3.66 | 0 | 0 | 0.79 | 10% | 25.1 |
  | careful tier 1 | 27% | 58% | 0% | 14% | 1.75 | 0.87 | 2.25 | 0.56 | 0% | 6.0 |
  | careful tier 2 | 11% | 44% | 0% | 45% | 2.84 | 2.17 | 2.3 | 0.77 | 0% | 22.8 |
  | greedy tier 3 | 0% | 29% | 71% | 0% | 3.54 | 2.92 | 3 | 1.25 | 8% | 97.1 |
  | greedy tier 4 | 0% | 0% | 100% | 0% | 4.0 | 2.6 | 3 | 0.93 | 20% | - |
  | greedy Treasury | 0% | 0% | 100% | 0% | 4.0 | 2.45 | 3 | 1.0 | 12% | - |
  | bare Treasury | 0% | 0% | 100% | 0% | 4.0 | 0 | 0 | 0.88 | 12% | - |

  Last tuning (what ships):

  | policy / rows | clean | noisy | caught | aborted | mean alarm | flashbacks | prep at start | deeds filed | arrested | haul |
  |---|---|---|---|---|---|---|---|---|---|---|
  | blind tier 1 | 16% | 62% | 22% | 0% | 2.71 | 0 | 0 | 0.41 | 7% | 5.8 |
  | blind tier 2 | 3% | 47% | 50% | 0% | 4.10 | 0 | 0 | 0.74 | 8% | 24.1 |
  | careful tier 1 | 23% | 70% | 0% | 7% | 1.82 | 0.84 | 2.23 | 0.46 | 0% | 5.8 |
  | careful tier 2 | 14% | 61% | 0% | 25% | 2.88 | 2.19 | 2.3 | 0.58 | 0% | 24.4 |
  | greedy tier 3 | 8% | 75% | 17% | 0% | 2.62 | 2.17 | 3 | 0.46 | 0% | 95.7 |
  | greedy tier 4 | 0% | 60% | 40% | 0% | 3.8 | 2.93 | 3 | 1.07 | 0% | 234.4 |
  | greedy Treasury | 0% | 20% | 80% | 0% | 4.78 | 2.92 | 3 | 0.8 | 18% | 780 |
  | bare Treasury | 0% | 0% | 100% | 0% | 5.0 | 0 | 0 | 0.88 | 12% | - |

  Runs ending `sought` or worse anywhere: blind 30%, careful 32%, greedy
  38%, bare 0%; `wanted` or worse 8% / 10% / 2% / 0%. (Re-measured after
  absent household members stopped being rolled against: only `blind`, which
  goes in whenever it arrives, moved -- tier 2 from 58% caught to 50%.) No run took the thief
  below full hp. What moved and why is in `jobs.yaml`'s header: `tier_band`
  3/4/5 from hard/severe/legendary to standard/hard/severe, `alarm.max` 4 → 5
  (a fifth word, "restless"), `score.shift` 0 → -1, `treasury_guards`
  `known_shift` 1 → 0, `vault_floor` severe → hard. `burglary` stayed at
  severity 3 (at 2, only 2–10% of runs reached `sought`; at 4 a careful burglar
  ended a quarter of its runs `wanted`), and `watch_delay_hours` stayed at 2.
  The Law's v0.10.0 table is untouched (no harness there burgles).

  **Not reached, and reported rather than bent:** the plan asked for a
  careful thief who finishes tier-1/2 jobs CLEAN most of the time. The engine
  closes a job clean only when every roll was a full success — a `partial`
  gets through but raises the alarm, and any alarm at the getaway is `noisy`
  — and an empty house is still four rolls. With every roll forced to
  `trivial` and the thief's best skill, careful measured 28–32% clean. What
  ships is a careful thief who carries the take out 83% of the time and is
  never caught — a roused house is walked away from (`aborted`, 7–25%) rather
  than pressed, and the quirk below is why that abort always beats the watch
  there — and a clean night that stays rare. `tests/test_hue_and_cry.py`
  asserts that shape (carried out ≥ 60%, caught ≤ 10%, blind caught ≥ 20%,
  the bare Treasury never, the prepped one sometimes) over the first 12 seeds.

  Engine quirks the measurement ran into, recorded (jobs.yaml header,
  AUTHORING §3.12) and not changed: the watch's delay counts whole in-game hours (`jobs.now_hour`
  floors), so a stage of fractional hours can bring it up to an hour late;
  and `abort` on a roused house ends the job before the watch arrives — the
  deed and its witnesses stand, but nobody comes to the door, which is
  exactly the door the careful thief's own "never caught" line above walks
  out of.

## [0.10.0] — 2026-09-24

**The Law**, the second of the four v0.9 engine features, proven against HUE
& CRY: Tallowmere gets a watch that sees, remembers, spreads word and can put
you in the cells. A lift, a casing or an unwelcome offer to a fence is now a
witnessed deed; word of it travels person to person; the watch adds it to a
wanted level per guise per district that cools with quiet days; a mask fools
the watch until it does not; and a Lantern who knows your face opens a stop
with five ways out, one of which is the cells and a charge sheet you can pay
off or serve out. The narrator and the player's own screen both see the same
facts the watch does, in the story's words, never a number.

### Added

- **Deeds and witnesses** (engine; `law.commit_deed`, effect kind `witness`,
  RNG stream `law`). In a story with a Law, a lift is a `pickpocket` deed,
  casing a house is `loitering` and offering hot goods to an honest vendor is
  `fencing`. Everyone awake where it happens may see it — less often at dusk
  and night, less often the better the stealth roll; a caught hand is always
  seen by its mark and a clean one never is. A witness who is the watch
  reports at once, a `reporters` role at its chance, and the refusing vendor
  always. Every witness and report of one deed shares a deed id, and the
  wanted score counts each deed once, at its clearest report, however many
  saw it. A deed inside a house is filed with its street's watch. Loitering
  is remembered and never reported on its own. The lift,
  case and sell receipts gain `seen_by` and `reported`; the narrator's receipt
  lines carry no ids (rendering who saw is a later task). Stories without a
  Law are unchanged.
- **Reports travel** (engine; `law.propagate`, called from
  `clock.advance_time`). In a story with a Law, what a witness saw moves person
  to person, one remove per in-game hour, between people awake in the same
  room through that hour: each deed a person holds may be told with
  `spread_per_hour` (default 0.3), at the next hop's precision, never past hop
  3 and never to anyone who already holds it. Reaching the watch files a
  report where that watchman stands, so a baker's sighting can raise the
  town's wanted level by nightfall. The watch's memory now cools on the clock
  too, hour by hour, so a report filed late in a long sleep is not forgiven by
  the hours before it. Both run on the hours that actually passed — twelve
  one-hour turns and one twelve-hour sleep leave the Law identical, and a long
  sleep carries talk two days at most. The `witness` effect accepts a told
  copy only if someone holds that deed one hop nearer and at that hop's
  precision, and the copy keeps the sighting's deed, severity, guise and
  place. Stories without a Law never enter the pass.
- **Wanted per guise per district** (engine; `paths.law`,
  `engine/world/law.py`). A story may declare one law file — jurisdictions,
  deeds and their severities, wanted bands and thresholds, guises, the watch's
  starting links, arrest — validated at load, every fault naming the file. The
  wanted level per guise per jurisdiction is Σ severity × precision over the
  reports filed there (each file cooling on its own), shared by guises the
  watch believes are one person, and spoken as a band word, never a number.
  New effect kinds `report`, `quash_reports` and `law_cool`; new saved field
  `GameState.law` (empty for a story with no Law, and for old saves). A quash
  lasts: the deeds it lost are remembered per jurisdiction (`law.quashed`)
  and that watch-house refuses to re-file them when a witness's gossip
  reaches one of its watchmen — another district's watch still can.
- **Guises** (engine; verb `guise`, skill `change_guise`, effect kinds
  `law_guise` and `law_link`, `law.change_guise`). In a story with a Law, the
  player may put on any guise whose item is carried, or their own face,
  costing no time. The verb offers exactly those, never the one already
  worn. If anyone present and available notices the change, the watch's
  belief updates — the old face and the new one are joined in `links`, from
  then on read together by `wanted_score` and `same_person` — the same roll
  `commit_deed` uses, on the same `law` stream. A committed deed always files
  whichever guise is worn at the time. `law_link` seeds `state.law["links"]`
  from the file's own starting belief the first time it writes, rather than
  replacing it with a set of one; both new effects are symmetric,
  deduplicated and independently validated. Stories without a Law never offer
  the verb.
- **Patrols, arrest and custody** (engine; `law.recognition`, `law.patrol`,
  effect kinds `arrest` and `release`, verbs `pay_fine` and `serve`, skills
  `pay_fine` and `serve_sentence`). Once a turn, after the chosen intent and
  before narration, each watchman present and awake rolls on the `law` stream
  to know the face the player wears: `recognise[band]` × the clearest report
  the watch holds on that face (or a linked one) in this jurisdiction. Bands
  the file does not list never roll, and nothing rolls while held or while a
  scene is open. A hit opens the story's `arrest.encounter` and tells the
  narrator who knew which face; a law file naming a missing encounter fails at
  load, naming the file, wherever the story declares `paths.encounters` (a
  scene that vanishes after load warns once). An `arrest` outcome moves the player to the gaol,
  confiscates every HOT unit carried (a mixed stack keeps its cool ones; the
  `provenance` effect gains `newest: true` for this) and sets custody: fine =
  `fine_per_severity` × S and days = `days_per_severity` × S (at least one
  when S > 0), where S is the severity charged here against that face and its
  linked faces, each deed once. While held, travel is neither offered nor
  accepted by `move_to`, and no house is offered to `case`; rest is still
  offered. `pay_fine` (offered only with
  the coin) and `serve` (days × 24 hours through `advance_time`, a meal at a
  time with the prisoner fed before each, so a sentence never starves anyone)
  close exactly the deeds the arrest charged — recorded in custody — through
  the new `law_discharge` effect, which drops their reports and witness rows
  and remembers them so neither `report` nor `witness` accepts them again.
  Deeds committed from the cell stay filed; a bare `release` (a story's
  break-out) closes nothing; a death's respawn ends custody. No roll happens
  while an encounter, a dealt card or a set-piece owns the turn
  (`intents.scene_owns_turn`, shared with the verb catalogue), nor on a turn
  that began inside one, so escaping a stop is not followed by the same stop.
  Stories without a Law never reach the patrol.
- **A deed from authored content** (engine; effect kind `deed`). `{type:
  deed, deed: <kind>}` commits a deed through `law.commit_deed`, so a
  scene's outcome can be a crime; `seen_by_watch: true` makes every awake
  law-role person present a certain witness. Refused for a kind the law file
  does not list. The watch_stop's fight uses it.
- **The narrator and the player see the Law** (engine; `prompts.law_block`,
  `evaluator.contradicts`, `to_client_dict`'s `law` key). In a story with a
  Law, the world-state block gains a `THE LAW:` section — never a score, a
  precision or an id — with only the lines that apply: who saw the deed
  committed THIS turn, by display name ("clearly" at precision 1.0, "only a
  glimpse" otherwise) — every deed, seen or not, updates `law.last_deed`
  (stamped with the turn when seen, cleared when not), so an unseen lift
  names nobody and a deed from an earlier turn
  says nothing; the wanted
  band for the guise currently worn, in this jurisdiction, once it is above
  the story's own floor band; the law-role people standing here; and
  custody, if held, as the story's own money and the days in words. The
  evaluator now catches a clean-getaway claim ("unseen", "no one noticed",
  "you slip away unnoticed"…) narrated over a receipt whose result carries
  `noticed: true` — `lift_purse`'s own word for a caught hand — alongside
  its existing checks, without flagging honest caught-prose. The player's
  own payload gains a `law` key (`guise_label`, `wanted` by jurisdiction
  label — an optional `labels:` map in the law file, else a humanised id —
  and `custody`), omitted entirely for a story with no Law so the flagship's
  payload stays byte-identical. Nothing renders it yet; see
  docs/GOVERNANCE.md's NOT WIRED table.
- **HUE & CRY's Law, measured** (story; `paths.law`, `paths.encounters`,
  `paths.threads` in `games/hue-and-cry/game.yaml`). Tallowmere gets its
  Lantern Watch: three watch-houses (the Quay, the Wick wards, up the Rise;
  the three secret places answer to none), the respectable city as reporters
  and the Low Town not, guises `self` / `magpie` / `porter` with the Watch
  believing from the first morning that you are the Magpie. A Lantern who
  knows your face opens `watch_stop`, the Lantern's stop, with five ways out
  in the story's register: run (stealth, easy), talk (persuasion, hard; a
  partial buys another sentence), bribe (three crowns a severity of the
  charge he would lay, no roll), surrender, and fight (nerve, hard) — which
  is `assault_watch` whether you win or lose.
  A failed run, a failed talk, surrender and a lost fight are the cells.
  Dock Mag, the first honest vendor, sells the porter's smock on the quay;
  Marrow sells a Magpie mask he swears is a fair-day copy. Sergeant Brask's
  price (`brask_bribe`): strike it at his desk in the Lantern House, then
  settle it with twelve crowns in the biscuit tin and every report the Wick
  holds against you — and against the Magpie while the Watch believes you
  are one — goes missing. An arrest costs three crowns a severity, at most
  30, or at most three days in the cells. The narrator's prompt gains
  a paragraph on how the Lanterns and being wanted feel in this city.
- **The Law's numbers, measured** (`scripts/simulate_law.py`, new; AGENTS.md
  rule 10). A headless harness that plays HUE & CRY through
  `execute_intent` and the real patrol: 40 seeds x 10 in-game days, a
  CAREFUL thief (one lift a night in the Snuffs in a porter's smock put on
  unseen) and a RECKLESS one (three lifts every afternoon in Wickmarket in
  its own face, lingering among the Lanterns), both running from every
  stop, and a BRIBER — the reckless thief paying every Lantern it can.
  `--set key=value` tries a number without editing the file. What moved
  from the plan's starting numbers: `wanted.cool_per_day` 1.5 -> 0.5,
  `wanted.thresholds` [0,2,5,9,14] -> [0,2,4,7,11], `recognise`
  0.25/0.5/0.8 -> 0.03/0.06/0.12 (it rolls per Lantern per turn, and
  Wickmarket at lunch holds four), `reporters` from two roles to the
  respectable city, the stop's `run` from `standard` to `easy`, and (fix
  round 1) the arrest from six crowns and one day a severity uncapped to
  three crowns a severity capped at 30 and three days, with the street bribe
  scaled at three a severity.
  `tests/test_hue_and_cry.py` asserts the floors over the first 12 seeds.

  First tuning — the plan's starting numbers:

  ```
  careful (40 seeds)
  | day | median band (wick) | witnessed | reported | s/day |
  |---|---|---|---|---|
  | 1 | unknown | 0.00 | 0.00 | 0.016 |
  | 2 | unknown | 0.85 | 0.00 | 0.022 |
  | 3 | unknown | 0.78 | 0.00 | 0.031 |
  | 4 | unknown | 0.78 | 0.00 | 0.034 |
  | 5 | unknown | 0.78 | 0.00 | 0.038 |
  | 6 | unknown | 0.88 | 0.00 | 0.040 |
  | 7 | unknown | 0.68 | 0.00 | 0.042 |
  | 8 | unknown | 0.85 | 0.00 | 0.043 |
  | 9 | unknown | 0.82 | 0.00 | 0.045 |
  | 10 | unknown | 0.85 | 0.00 | 0.046 |
  below sought on 100% of seed-days; wanted by day 4 on 0% of seeds; first sought median day None (40 never); arrests/run 0, runs with an arrest 0%; stops/run 0; min hp after a sentence None (0 served); slowest day 0.059s

  reckless (40 seeds)
  | day | median band (wick) | witnessed | reported | s/day |
  |---|---|---|---|---|
  | 1 | unknown | 0.95 | 0.78 | 0.052 |
  | 2 | noticed | 0.91 | 0.73 | 0.064 |
  | 3 | noticed | 0.97 | 0.82 | 0.070 |
  | 4 | unknown | 0.94 | 0.78 | 0.085 |
  | 5 | unknown | 0.81 | 0.71 | 0.069 |
  | 6 | unknown | 0.89 | 0.84 | 0.087 |
  | 7 | unknown | 1.00 | 0.62 | 0.080 |
  | 8 | unknown | 0.67 | 0.67 | 0.111 |
  | 9 | unknown | 0.50 | 0.50 | 0.376 |
  | 10 | unknown | 0.00 | 0.00 | 0.000 |
  below sought on 98% of seed-days; wanted by day 4 on 0% of seeds; first sought median day 4 (34 never); arrests/run 1, runs with an arrest 100%; stops/run 2.73; min hp after a sentence 20 (40 served); slowest day 0.376s
  ```

  Final tuning — as shipped (after review fix round 1: sentence caps, a
  scaled bribe, and a third policy, BRIBER, the reckless thief paying every
  Lantern it can afford and running otherwise):

  ```
  careful (40 seeds)
  | day | median band (wick) | witnessed | reported | s/day |
  |---|---|---|---|---|
  | 1 | unknown | 0.00 | 0.00 | 0.019 |
  | 2 | unknown | 0.85 | 0.00 | 0.024 |
  | 3 | unknown | 0.78 | 0.00 | 0.033 |
  | 4 | unknown | 0.78 | 0.00 | 0.036 |
  | 5 | unknown | 0.78 | 0.00 | 0.040 |
  | 6 | unknown | 0.88 | 0.00 | 0.041 |
  | 7 | unknown | 0.68 | 0.00 | 0.042 |
  | 8 | unknown | 0.85 | 0.00 | 0.045 |
  | 9 | unknown | 0.82 | 0.00 | 0.049 |
  | 10 | unknown | 0.85 | 0.00 | 0.048 |
  below sought on 100% of seed-days; wanted by day 4 on 0% of seeds; first sought median day None (40 never); arrests/run 0, runs with an arrest 0%; stops/run 0; min hp after a sentence None (0 served, longest None days; 0 fines paid); bribes/run 0, 0% of lifted income; slowest day 0.079s

  reckless (40 seeds)
  | day | median band (wick) | witnessed | reported | s/day |
  |---|---|---|---|---|
  | 1 | noticed | 0.95 | 0.83 | 0.057 |
  | 2 | sought | 0.90 | 0.77 | 0.071 |
  | 3 | sought | 0.93 | 0.85 | 0.085 |
  | 4 | wanted | 0.95 | 0.80 | 0.095 |
  | 5 | wanted | 0.90 | 0.76 | 0.094 |
  | 6 | noticed | 0.93 | 0.81 | 0.103 |
  | 7 | noticed | 0.90 | 0.85 | 0.101 |
  | 8 | noticed | 0.96 | 0.81 | 0.101 |
  | 9 | sought | 0.89 | 0.85 | 0.092 |
  | 10 | sought | 0.96 | 0.78 | 0.092 |
  below sought on 44% of seed-days; wanted by day 4 on 78% of seeds; first sought median day 2 (0 never); arrests/run 0.85, runs with an arrest 80%; stops/run 6.5; min hp after a sentence 20 (25 served, longest 3 days; 9 fines paid); bribes/run 0, 0% of lifted income; slowest day 0.18s

  briber (40 seeds)
  | day | median band (wick) | witnessed | reported | s/day |
  |---|---|---|---|---|
  | 1 | noticed | 0.95 | 0.83 | 0.055 |
  | 2 | sought | 0.90 | 0.77 | 0.070 |
  | 3 | sought | 0.93 | 0.85 | 0.084 |
  | 4 | wanted | 0.95 | 0.80 | 0.092 |
  | 5 | wanted | 0.91 | 0.75 | 0.097 |
  | 6 | wanted | 0.93 | 0.81 | 0.110 |
  | 7 | unknown | 0.91 | 0.85 | 0.098 |
  | 8 | unknown | 0.96 | 0.81 | 0.096 |
  | 9 | noticed | 0.91 | 0.85 | 0.092 |
  | 10 | sought | 0.95 | 0.79 | 0.093 |
  below sought on 45% of seed-days; wanted by day 4 on 78% of seeds; first sought median day 2 (0 never); arrests/run 0.82, runs with an arrest 80%; stops/run 6.45; min hp after a sentence 20 (27 served, longest 3 days; 6 fines paid); bribes/run 0.25, 19% of lifted income; slowest day 0.199s
  ```

  Careful stays below `sought` on 100% of seed-days (target >= 60%);
  reckless is `wanted` by day 4 on 78% of seeds (>= 60%) and arrested at
  least once in 10 days on 80% (50%..95%) — and so is the briber, whose
  bribes cost it 19% of what it lifted: coin is a choice, not a pass. No
  sentence is longer than three days (`arrest.max_days`); a quarter of the
  reckless arrests end in a paid fine (three crowns a severity, capped at
  30). A sentence never dropped hp (min 20 of 20); the slowest in-game day,
  with 98 people and rumour resolved hourly, took 0.2 s. Before the fix the
  same harness measured sentences up to 27 days and no fine ever paid.
- **A thread can require something to be settled** (engine;
  `discharge_requires` on a thread template, `threads.can_discharge`). A
  condition from the shared grammar; while it does not hold the `discharge`
  verb does not offer the thread and `threads.discharge` refuses, writing
  nothing — a bribe whose settlement pays the sergeant is not settled by an
  empty purse (the `gold` effect clamps at zero). Templates without the key
  seal threads of exactly the old shape.
- **A thread can require something to be struck** (engine; `requires` on a
  thread template, `threads.can_strike`). A condition from the shared
  grammar; while it does not hold the `bargain` verb does not offer the
  template and `strike_bargain` refuses, sealing nothing. HUE & CRY's
  `brask_bribe` requires `at_location: lantern_house` — Brask names his price
  at his desk — and quashes only the Wick's files.
- **Sentence caps** (engine; optional `arrest.max_days` and `arrest.max_fine`
  in a law file, integers of at least 1, applied last in
  `law.sentence_for`). HUE & CRY sets 3 days and 30 crowns.
- **An approach can cost more the more the Watch has on you** (engine;
  `cost_per_severity` on an encounter approach, `encounter.approach_cost`).
  Adds that many crowns per severity of `law.charged_severity` for the face
  worn in this jurisdiction — the charge an arrest would lay — to any flat
  `cost_gold`; checked for availability, reported as the approach's
  `cost_gold`, and paid on taking it. Nothing changes for an approach
  without the key. HUE & CRY's street bribe is 3 a severity.

### Fixed

Bugs in code that shipped in 0.9.0 or earlier. Faults found and fixed inside
this release's own new code are folded into the entries above rather than
listed as fixes to something no player ever had.

- **A thread's authored structural effects were silently dropped.** Thread
  hooks were bounded with the model-composed challenge allowlist, so an
  `ending_intent`, `ending_lock` or `ending_module` in a template's
  `on_seal`/`on_discharge`/`on_break` never ran. Thread hooks come only from
  the story's own `threads.yaml`, so they are now bounded as authored content
  (`_bound_effects`, `authored=True`); `quash_reports` joins the authored-only
  structural types, which is how Brask's bribe quashes anything at all. A
  model-composed challenge still cannot use any of them, and magnitude clamps
  are unchanged. Every other Law kind in a thread hook is still dropped, with
  a logged adjustment (docs/AUTHORING.md §3.11).
- **A struck thread was offered again forever.** `threads.offerable` looked
  for a `template_id` no sealed thread carries (it is `template`), so the
  "a template already sealed is not offered again" rule never held.
- **"Death rules missing" is logged once per path**, not after every
  encounter round in a story that ships no `death.yaml` (HUE & CRY's waits
  for v1.0; until then a lost fight can leave hp at zero with no respawn).

2406 passing, 3 skipped, plus 144 client tests (measured 2026-09-24).

## [0.9.0] — 2026-09-23

The first of the four v0.9 engine features, proven against HUE & CRY as it
grows: **Premises**, plus the skeleton the rest of v0.9 builds on. A thief
story now has a city to run in — houses to case, purses to lift, and fences
to sell to — and the casing board reaches the client. The Law, Jobs &
flashbacks and Agendas ship as their own releases (v0.10.0–v0.12.0); each
feature ships as its own release now rather than sitting unpushed for weeks
while the rest of v0.9 finishes (see the spec's release table).

### Added

- **HUE & CRY's premises, pockets and fences** (content; `games/hue-and-cry/`).
  The first story to declare `paths.premises`, `paths.thievery`, `paths.items`,
  `paths.tables` and `paths.economy` together, so every v0.9 thief mechanic
  now has a city to run in. Eight premise types (`data/premises/types/`:
  townhouse, chandlery, counting-house, tavern, warehouse, temple house,
  manor, palace wing), each with name patterns, tiers, a household whose
  routines keep real hours in real districts, security by tier, loot by tier
  and a pool of five or six secrets; four hand-written anchors -- Vessaline House
  (Silk Row), the Margrave's Treasury (Margrave's Hill), Mother Gannet's House
  (the Snuffs) and the Captain's Office (the Lantern House); eight districts
  holding houses, the three secret places holding none. The empty windows are
  DESIGNED per type, not emergent: a townhouse empties for three hours in the
  afternoon, a chandlery for three in the evening, a warehouse for four, a
  counting-house for five (and is never below tier two for it); a tavern and a
  temple house for two; manors, palace wings, Vessaline House and the Treasury
  never. `data/rules/thievery.yaml` gives alertness and a purse to every role
  the schedules and households use, `data/items/goods.yaml` forty-one goods valued
  in crowns (crests, seals, plate, letters and the mint's pieces carry `named`
  and stay hot), and `data/tables/trade.yaml` + `data/economy.yaml` make the
  two scheduled fences real: Pell Hollis (Wickmarket; good spread, mean hot
  cut) and Marrow (the Snuffs; scrap spread, but a crest is a lump of silver
  by morning, so he pays more for a hot signet). `trade.currency_format` is
  `"{n} cr"`. One art subject per premise type (`premise_<type>` under
  `locations:` in `data/art/subjects.yaml`, day and night); prompts only, and
  no reader asks for them yet -- they are the v1.0 art brief.

  **Measured across seeds 0-39** (40 runs, `premises.generate` through
  `new_game_state`, occupancy read through `premises._occupancy_text`):
  31 premises per run (27 generated + 4 anchors, every run); 81.2 household
  people per run (74-88); 1240 premise names generated, 663 distinct across
  all runs, and none repeated within a run; tiers T1 35.2% / T2 33.1% /
  T3 18.1% / T4 9.2% / T5 4.4%; mean empty window 2.46 h over every premise
  (2.92 h over the premises that ever empty); **637 of 1240 premises (51.4%)
  have an empty window of at least three hours**, the worst single seed
  32.3%; 192 (15.5%) are never empty. The crowd those households make, since
  every member is a real presence in a district: the busiest district-hour
  across the 40 seeds holds 16 household people (Chandlers' Rise), 21 people
  in all counting the scheduled cast -- which is why PEOPLE HERE is now
  capped (below). (Re-measured after review round 1: the new `craft` pool
  reshuffles every name a seed draws.) `tests/test_hue_and_cry.py`
  asserts the floors -- 50% in aggregate (the measured number rounded down)
  and 30% on every seed (the brief's line) -- and that every district that
  should hold houses holds at least three, every anchor stands where the spec
  puts it, the great houses are never empty, every loot and purse item exists
  with a real value, a signet is `named`, both fences buy a hot signet (Marrow
  for more), money reads "12 cr", and every type has a day-and-night art
  subject.

  **Review round 1.** Names that misread: a `craft` name-pattern field
  (`engine/world/premises.py::_PATTERN_FIELDS`) holds the candle city's
  workshop trades, so a chandlery signs "Wick-Twister" and never "Bargeman",
  and the palace's "{craft}s' Window" always pluralises; the one late
  Margravine's apartments are a fixed name, at most one per run. Canon: the
  Everflame Prism exists once, in the Treasury (dropped from palace loot; the
  palace secret now records it being carried there); the reliquary lamp and the
  master chandler's seal read as one-per-parish / one-per-master objects; the
  temple secret that had the Everflame go out is replaced with a house-local
  one; Vessaline House's secret is the butler's and gives Lady Imelda no
  motive, because the seed, not static content, picks the Magpie. Minors:
  palace guards stand two overlapping shifts and sleep, the mint-master
  sleeps, the spyglass is used at first light when Ardane is at the Lantern
  House, the steward carries a silver pencil rather than a merchant's signet,
  no purse rolls zero gold. `tests/test_hue_and_cry.py` gains a test for each;
  the fence test now quotes at an hour each fence's schedule has her at the
  counter.
- **PEOPLE HERE is capped for generated households**
  (`engine/agents/prompts.py::_npcs_present_block`). Every scheduled cast
  member is still listed individually; generated household people (a
  `premise` key on the procgen row) are listed up to
  `MAX_GENERATED_PRESENT` (4) and the rest become one "- and N more townsfolk
  about their business" line. The flagship's villagers carry no `premise` key,
  so a story without premises renders the byte-identical block
  (`tests/test_people_here_cap.py`).
- **The casing board** (client). `GameState.to_client_dict` gains a
  `premises` key -- `[{id, name, type_label, known, of, empty_now}]` for the
  houses in the player's current district -- but only when the running story
  declares `paths.premises`; the key is absent entirely otherwise, so the
  flagship's payload is unchanged. `known` carries the TEXTS a watch has
  already learned, in learning order, never an id and never a line nobody
  has watched for yet (`engine/game/state.py::GameState._premises_block`).
  `empty_now` reads the household against the live world clock this instant
  (new `engine/world/premises.py::empty_now`), a different question from the
  occupancy INTEL line's longest-empty-run-of-the-day. `ui/src/core/store.js`
  mirrors `world.premises` onto `state.premises` exactly as `metersOf`
  mirrors `world.meters`; the new `ui/src/core/parts/CasingBoard.jsx` renders
  it beside `NegotiationPanel` in `ui/src/core/screens/Play.jsx`, and renders
  nothing for a story or a district with none. `tests/test_casing_board_payload.py`
  and `ui/tests/casing-board.test.jsx` are new.

  **Review round 1** found `type_label` falling back to the raw type/anchor
  id when a premise type or anchor declared no `label` -- an id reaching the
  player's screen. Fixed at the source rather than papered over at read time:
  `label` is now REQUIRED on both a premise type and an anchor
  (`engine/world/premises.py::_load_type`/`_load_anchor`), raising the same
  `_fail(...)` ValueError naming the file as every other required key
  (`district`/`name`/`tier` on an anchor). **Data contract change**: an
  existing premises tree missing `label` on any type or anchor now fails to
  load; none ships yet, so nothing is broken by this. `_premises_block` reads
  `spec["label"]` with no fallback at all. `tests/test_premises.py` gains two
  fault tests (a type and an anchor missing `label`, each asserting the
  ValueError names its file).
- **The HUE & CRY skeleton** (`games/hue-and-cry/`), the story v0.9's four
  engine features will be built against. Tallowmere's eleven districts (three
  `secret: true`), fourteen scheduled people covering all 24 hours with the
  watch roles `captain`/`sergeant`/`watch`, two pipeline agents (the city and
  Pip the jackdaw) so every turn negotiates, three archetypes, an opening whose
  three choices each declare an intent (stealth check, persuasion check, travel
  to The Lantern House), and one ending reachable end to end —
  `honest_after_all`, locked by the evening-barge quest, with its epilogue. Art
  prompts for every district and person; no plates. The graph template's mill
  economy, forage, labour and encounter stubs were removed rather than
  reskinned. `tests/test_finales.py` and `tests/test_presence_every_story.py`
  carry hard-coded story lists and gain a `hue-and-cry` row; the new
  `tests/test_hue_and_cry.py` holds the skeleton's shape.
- **Routines and interiors for generated people** (`engine/world/npc_sim.py`).
  A procgen NPC dict may now carry `routine`/`home` in the same shape as a
  schedule row, so a generated household member follows an hour-by-hour
  routine instead of standing at their `location_id` forever; a schedule row
  still wins outright. New `npc_sim.interior_id(district_id, premise_id)` and
  `npc_sim.is_interior(location_id)` name a premise's interior as
  `"{district}/{premise_id}"` — a person home inside one resolves there and
  no longer appears in the district's public presence, with no special case
  needed in `npcs_at` (an interior id never string-equals its district's).
  Flagship procgen villagers carry no `routine` key and are unaffected.
  `tests/test_premise_households.py` is new.
- **The premises generator** (`engine/world/premises.py`). A story declaring
  `paths.premises` (a directory: `districts.yaml`, `names.yaml`, `types/`,
  `anchors/`) gets its districts filled at world generation with seeded
  premises — name, wealth tier, security features (tier N draws N), loot rows
  from the item registry, one secret — plus hand-written anchors, stored as
  `ProcgenResult.premises` and kept by a save round trip. Every household
  member becomes a procgen NPC whose `@home`/`@work` routine is resolved to
  real ids, so `npc_sim` places them with no new code. Draws come from a new
  `PREMISES` stream after every `PROCGEN` draw, so the flagship (which declares
  none) generates a byte-identical village. Unknown items, districts, types,
  anchors or routine locations, and a tier with too few security features,
  raise a `ValueError` naming the file. Lookups `premises.at/get/spec`.
  `tests/test_premises.py` is new.
- **`case` — watching a house** (`engine/world/premises.py::case`, skill
  `case_premise` in the new `engine/skills/builtin/thievery.py`). Offered in a
  district holding premises with something still unknown, labelled "watch
  <name>". Each watch spends `CASE_HOURS = 2` through `advance_time` and
  reveals the next intel line in an order seeded per run and premise:
  occupancy first ("empty from 10:00 to 16:00", the longest run of hours no
  household member resolves home; "never empty" if none), then each security
  feature, the most valuable loot by name, and that a secret exists. Refuses,
  spending no time, outside the house's district or once all is known. Learned
  ids live in the new `GameState.premise_intel`, written only by the new
  `intel` effect kind. The narrator gets a `PREMISES HERE (what you know):`
  block (`prompts.district_block`) listing known intel only, never ids, tiers
  or unlearned loot, and a one-sentence `case_premise` receipt. A story
  without `paths.premises` sees neither verb nor block. `tests/test_casing.py`
  is new.
- **`lift` and provenance** (`engine/world/thievery.py`, skill `lift_purse`).
  A story declaring `paths.thievery` (one YAML file: `alertness` bands by
  role, `purses` by role with a required `default`, `hot_days`) offers "lift
  <name>'s purse" for every present, awake person outside a premise interior.
  A lift rolls stealth at the mark's role's band and spends no time; success
  draws one purse row on the new `THIEVERY` stream (coin through `gold`, an
  item through `item`), a partial takes coin only, halved (min 1), and a
  failure takes nothing and reports `noticed: true` — narrated only; the Law
  release reads it. The receipt says the attempt happened under `ok` and how
  it went under `success`, so a caught hand is narrated rather than read as a
  refusal (the v0.8 `work` lesson); `lift_purse` joins the evaluator's
  `ROLLING_SKILLS` and gets a one-sentence receipt with the mark's name and no
  ids or rolls. The `item` effect accepts optional `stolen_from: {whom,
  where}` and appends one `{whom, where, day}` per unit to the new
  `GameState.provenance`; the new `provenance` effect kind consumes records
  oldest first, which is what a sale below consumes. `thievery.heat` is `hot`
  within `hot_days` or while the item is tagged `named`, `cool` after, `""`
  if never stolen. Unknown items or bands, or no `default` purse, raise a
  `ValueError` naming the file. A story without `paths.thievery` sees no verb
  and an unchanged prompt. `tests/test_thievery.py` is new.
- **Fences and honest vendors** (`engine/game/trade.py`, new
  `thievery.heat_split`). `trade.quote`/`trade.sell` now read, per unit
  rather than per item, how much of a carried stack is `clean` (never
  stolen), `cool` (stolen, aged past `hot_days`) or `hot` (stolen and still
  fresh, or `named`), through one shared helper (`trade._plan_sale`) so the
  two can never disagree about a mixed stack. An honest vendor (no
  `fence: true`) sells clean and cool units at the ordinary price and refuses
  the whole sale, in its own voice, only when it would have to reach into the
  hot ones (`"<vendor> won't touch it -- not this week"` when nothing clean
  is left, `"<vendor> will take the clean ones, not the rest"` when some
  is). A fence (`fence: true`, optional `fence_cut: {hot, cool}`, default
  0.5/0.8) sells hot units first, then cool, then clean, pricing each
  category at its own cut — a clean unit is never discounted, even at a
  fence. `sell` consumes one `provenance` record per STOLEN unit actually
  sold (never for a clean one), through the `provenance` effect kind, which
  is what a sale pays to launder — `remove_item` (a complication, not a
  sale) still never touches it. The `_sell` intent labels a target `(hot)`
  exactly when the single unit that target would move is a hot one, reading
  the same `unit_kind` `quote` computes. A story without `paths.thievery`
  sees an all-clean split for everything, so its sell path is unchanged, and
  a `quote` for more units than the ledger has any record of — the
  possession-free "what would this fetch" question `browse` and a bare price
  check have always been able to ask — prices the whole request as clean
  rather than refusing or discounting it. Fixed alongside: the `provenance`
  effect's receipt read `item_id.replace('_', ' ')` instead of the registry
  name, and `REFUSAL_KEY_FOR_ACTION["sell"]` named a key (`"ok"`)
  `trade.sell` has never returned, so a refused sale never reached the
  narrator as one — it now reads `"success"`, which is what the skill
  actually reports. `tests/test_fences.py` is new.

  **Review round 1** found the first cut of this read `thievery.heat` — the
  item's single, worst-case answer — and applied a refusal or a fence cut to
  an ENTIRE requested quantity: selling one clean ring and one stolen ring
  together had an honest vendor refuse both, and a fence discount both. The
  per-unit split above is the fix.

### Fixed

- **`REFUSAL_KEY_FOR_ACTION["buy"]` had the same latent bug `"sell"` did
  before this task** (v0.9.0 review, round 1): it named `"ok"`, a key
  `trade.buy` has never returned (it reports a refusal — can't afford it,
  not stocked — under `success`, same as `trade.sell`), so a refused
  purchase reached the narrator as a successful one, the same class of
  defect as v0.8's `work` mistake. Now reads `"success"`.
  `tests/test_fences.py` carries both a canary (the old key genuinely misses
  a real refusal) and an `execute_intent` end-to-end proof.

- **`crit_success` was unreachable in three stories.** The graph template's
  `min_margin: 10` over a `standard` DC 13 needs a total of 23; the best builds
  in HUE & CRY and NEON CITY roll 22 on a natural 20 and THE LONG CON's 21, so
  the band could not be rolled — the flagship's own old bug, copied by
  scaffolding. All three and the template now use the flagship's 6.
  `tests/test_checks.py::test_every_declared_degree_is_reachable_by_some_shipped_build`
  hardcoded the flagship, which is why nothing failed; it now parametrises over
  every discovered story with a skills table and reads the arithmetic from the
  engine (`apply_archetype`, `gather_modifiers`).

**Final-review fixes** (whole-branch review before release):

- **`trade.quote`'s `summary` writes money through `currency_label`** instead
  of a hardcoded `"c"` (`engine/game/trade.py`). Changes the flagship's quote
  summary text from "...c" to "...g", matching its `currency_format`; a
  content-only story tweak, not a behaviour change.
- **Lift offered the wrong people in a crowd** (`engine/game/intents.py::_lift`,
  `engine/world/thievery.py::marks`). Over `_MAX_OPTIONS` (8) marks, the verb
  kept the first eight in `known_npc_ids` order, which lists every procgen
  NPC ahead of the schedule — so a crowd could push named cast (Silas Crook,
  Pell Hollis, a Lantern) out of the `lift` options while PEOPLE HERE still
  named them standing right there. `marks()` now sorts scheduled NPCs first
  (`npc_sim.is_scheduled`, shared with `prompts._npcs_present_block`'s own
  scheduled/generated split so the two can never disagree) before truncating.
  `tests/test_thievery.py::test_the_named_cast_survives_a_crowd_over_the_option_cap`
  is new.
- **Lifting was free and unlimited — a real money exploit** (10 lifts on the
  same marks took a fresh character's gold 5 to 21 in one in-game hour,
  repeated indefinitely). Controller ruling: a mark the player has already
  attempted (success, partial or noticed) is not offered again the same
  in-game day. Recorded through `apply_effect`'s `flag` kind
  (`lifted_<npc_id>_d<day>`), read by `marks()` and refused by `lift()` in its
  own voice ("`<name>` is watching their purse now"); clears on the next
  day's `advance_time` and survives a save round trip, since `state.flags` is
  ordinary saved state. `tests/test_thievery.py` gains the same-day refusal,
  next-day availability and save-round-trip tests; `test_a_seed_replays` now
  exercises the same mark across a day boundary instead of twice in one day.
- **The `_sell` intent's label printed a bare price** (`"for 1"`) while
  `_buy`'s used `trade.currency_label` (`"6 cr"`) (`engine/game/intents.py`).
  `_sell` now reads the same helper.
  `tests/test_wired_verbs.py::test_the_sell_label_reads_the_storys_currency_like_buy_does`
  is new.

2174 passing, 3 skipped (measured 2026-09-24, after the final-review fixes above).

## [0.8.1] — 2026-09-23

Housekeeping: the files that describe the repo now agree with it, and a test
keeps them agreeing.

### Added

- **`AGENTS.md`**, the tool-neutral operating rules for any coding agent: the
  start-here reading list, all twelve critical rules, the working conventions
  (releases, the changelog, tests, time and randomness in new systems, the three
  audit questions, where debt is written down), verification and canon ids.
  Other agents read it directly; `CLAUDE.md` imports it with `@AGENTS.md`, so
  the rules exist once and cannot drift. Not to be confused with
  `docs/AGENTS.md`, which documents the in-game agents. The rule text was moved
  programmatically and diffed byte-identical, rule 12 included.
- **`tests/test_release_hygiene.py`.** Fails the suite when the CHANGELOG has no
  `[Unreleased]` section, when its newest release disagrees with
  `pyproject.toml` or `ui/package.json`, when releases are out of order, when
  `CLAUDE.md` does not state the current version, when `CLAUDE.md` stops
  importing `AGENTS.md`, when `AGENTS.md` loses any of the twelve rules, or when
  the declared Python floor is one the suite is not running on. Every one of
  those has been wrong before while the suite was green.

### Changed

- **`CLAUDE.md` is an instruction file again.** Its Status section had grown to
  ~370 lines of history. That history moved verbatim to
  `docs/DESIGN_REVIEW.md` ("Findings after the overhaul"); `CLAUDE.md` keeps the
  current release, the measured counts, what is in flight, what is deliberately
  deferred, a one-line index of the findings, and this machine's notes.
- **Rule citations point at `AGENTS.md`** across engine, tests, scripts and
  story YAML (34 in 24 files, plus the canon-id pins), because that is where
  the rules live now. History -- CHANGELOG, the moved findings, the spec and
  plan -- is left as written, and `ui/src` comments are left alone so the
  committed build is not made stale by a comment.
- **README.md** stopped hardcoding test counts (it claimed 2020 and 126), lists
  all five simulator policies instead of three, and its documentation table
  names every document including CHANGELOG, AUTHORING, GOVERNANCE, STATE and
  both AGENTS files.

### Fixed

- **The declared Python floor was false.** `pyproject.toml` said
  `requires-python = ">=3.13"` and the README said 3.13; the venv the entire
  suite runs on is 3.11.9. It says `>=3.11` now, which is the floor that is
  actually tested.

### Removed

- **Seven duplicate design-system export zips** from `Design_files/`, redundant
  with the extracted design system beside them. The design system itself stays
  tracked -- the flagship's UI plugin cites it -- and its top-level readme is
  `README.md` rather than `readme (3).md`. The `.gitignore` comment no longer
  claims nothing in that folder is committed.
- A stale local branch left by an earlier session's agent, already fully merged.

## [0.8.0] — 2026-09-23

The audit release. No new mechanics: every item is a place where the engine
knew something and the prose did not, or said one thing and did another. It is
also the groundwork for HUE & CRY (`docs/superpowers/specs/2026-09-23-hue-and-cry-design.md`),
whose whole game is who saw you -- which cannot be built on a narrator that does
not know who is in the room.

### Fixed

- **In four of five stories, nobody was ever present.** `present_npc_ids` and
  the PEOPLE HERE block returned early whenever `state.procgen.npcs` was empty,
  and only the flagship runs procgen. So in the Garden, NEON CITY, THE LONG CON
  and dev-story the narrator read *"PEOPLE HERE: (world not yet generated)"*
  while the buy intent offered a present vendor's stock; the cast gate then
  failed any prose naming her and the retry told the model to remove her; no
  dossier was built and nobody was ever met; and every fact the model filed
  against a person lost its subject, because `known_npc_ids` came from the same
  empty list -- so gossip had nothing to spread. Presence now comes from the
  schedules. One call, `npc_sim.display_name`, is where every narrator-facing
  name comes from, and it never returns an id: the dossier printed
  `npc_maris (npc_maris)` because `ledger.names` is keyed by proper noun and
  was being looked up by id.
- **The Wicked Garden's cast had no names.** Its eight schedule rows carried
  neither `name` nor `role`, so presence rendered `ashen_vale: ashen_vale
  (visitor)` -- and its own `role_defaults` for `bloomkin` and `court` could
  never match a row. A guard now fails any shipped story with a nameless
  scheduled person.
- **The evaluator could not tell success from failure.** Only `roll_dice` and
  `resolve_skill_check` counted as rolls, so a real `work` shift honestly
  narrated as a success scored mechanics 0.2 and forced a retry -- pushing the
  narrator AWAY from reporting outcomes. And nothing compared prose to receipt:
  "You succeed" over a failed check passed. Every rolling skill counts now, and
  a deliberately narrow check fails success-over-failure and
  arrival-over-a-refused-move, with a counter-control suite of honest failure
  prose it must not flag. `continuity` reaches the payload, which `to_dict` had
  dropped.
- **A shift worked badly was narrated as never having happened.** `work`
  reported how the shift WENT under `success`, which is the key the intent
  layer reads to decide whether it HAPPENED -- so the narrator was told "did
  NOT happen" while the hours and stamina were really spent. It says `worked`
  for the second question now.
- **Veiled numbers reached the narrator.** `narration_block` printed `name
  after` for every committed value, ignoring the receipt's `visibility` field;
  veiled values render as band words now and hidden ones not at all.
  `receipts_block` dumped any unrecognised result as a Python dict -- a forage
  receipt measured ~1,600 characters, DC and "stamina 94" included. Every
  receipt is one sentence now, and an unknown skill leaks nothing. The
  `scene_begin` receipt no longer lists the hand.
- **"Be merciful with consequences" went to every story on every turn.**
  `cruelty_bias` defaulted to 0.2, nothing ever wrote it, and 0.2 trips the
  merciful branch. The governance test proved it without meaning to: it had to
  set the knob to 0.35 by hand to get silence. Both knobs are optional story
  settings now (`storyteller.cruelty_bias`, `storyteller.reward_generosity`);
  a story that sets neither gets no disposition line. Patience, which only ever
  fell, recovers on a turn where the pressure comes down.
- **Vendors traded from wherever their counter was, whoever was standing
  there.** `vendors_at` read the static trade table, so the flagship offered
  "sell to Brindle" in the square at 11:00 while her schedule had her in the
  forest. A scheduled vendor trades at their counter, while there, awake.
  Measuring every vendor against its schedule found a shop that could never
  have opened honestly: Odran's counter was `tinker_caravan`, which no hour of
  his routine reaches -- he hawks off the cart tail in the square. A guard
  holds every shipped story to it.
- **An agent's choice was lost whenever the narrator wrote four.** The
  narrator's choices went first with a limit of four; a slot is reserved now.
- **Reputation had two writers and two clamps.** `economy.work` called
  `reputation.adjust` around `apply_effect` (rule 3), and the effect kind
  clamped to a global -100..100 while `adjust` used the faction's own bounds.
  One implementation now, reached only through `apply_effect`.
- **The director looped on promises it could not keep.** A deck that dealt
  nothing came due every turn, and a forced scene naming nothing logged a
  WARNING every turn forever.
- **One bad agent effect killed the whole turn.** `run_pipeline` re-raises a
  commit failure after rolling it back and nothing caught it. The negotiation
  is lost for that turn; the turn is not.
- **The objectives block named a tool the model cannot call**
  (`set_narrative_flag`) and listed flags already raised; its bare `except`
  hid quest bugs without a log line.
- **Money was always "g".** Currency is `trade.currency_format` per story --
  NEON CITY `₵`, THE LONG CON `$`. The sale receipt said "c".
- **The tone scorer rewarded the flagship's nouns**, and the negotiated-line
  instruction said "her words" of every agent.
- **A test that activated a story leaked it into the next file.** Nineteen
  files call `registry.activate`; most never undo it, and the suite passed only
  because alphabetical order ran flagship files first -- measured when a new
  file ending on NEON CITY failed 22 of `test_livelihood.py`'s 41 tests, each of
  which passes alone. An autouse fixture deactivates whatever a test changed,
  and only then (a blanket reset was measured once at 3m40s -> 6m35s).

### Added

- **The world moved** (`engine/game/moved.py`). A per-turn journal each system
  writes in its own words, rendered once as SINCE YOU LAST LOOKED: clock-beat
  and world-event `text:` (about fifteen authored lines that reached no
  narrator), clock rumours, promises broken, a veiled meter crossing a band,
  a faction band change, and gossip overheard in the player's own room. Marked
  when a prompt renders it and cleared once the narrator has written, so an
  evaluator retry sees the same lines. HAPPENING NOW prints the story's words,
  not `- briar_pulse at None (since day 1)`, and a forced scene no longer
  carries the fallback text *"The story owes you: D8_06_briar_threshold"*.
- **Story-declared world events.** An `events:` block in `world_schedules`:
  `on_day`, `every_days`/`first_day`, or a `when:` predicate. Fired from the
  day roll with no randomness, so they replay from the seed. Expiry runs on the
  day roll too. The flagship's procgen festival -- generated per seed, read by
  nothing -- now happens. Probabilistic events are NOT WIRED
  (`docs/GOVERNANCE.md`).

### Removed

- **The MEDIA governance phase**, `MediaGovernor`, `governance.media`, and the
  whole of `engine/media/interceptors.py`. The phase was built to replace a
  bypass and was then bypassed itself: the turn has always called
  `MediaPipeline.process_storyteller_turn` directly. Reached by tests alone,
  which the reachability gate does not see -- it sweeps skills and constants,
  not plain functions.
- **`npc_voices`, `mood` and `image_tag` from the turn schema.** Sampled every
  turn, read by nothing. The flagship's one `npc_voices` example was a copy of
  dialogue already in its narration.
- `engine/agents/turn_loop.py.bak`, `stack.wait_timeout_seconds`, an unused
  import, and an orphan comment from the removed layer -- deleted, not
  completed (rule 12). **`docs/AUTHORING.md` still told authors every template
  sets `governance.directives: [SafetyDirective, StorytellerMind]`**; the
  templates had been fixed and the sentence had not.

2016 passing, 3 skipped.

## [0.7.2] — 2026-09-23

### Changed

- **A rumour now finishes travelling inside a session.** v0.7.0 shipped the
  three-hop decay and the third form — "heard it going round" — almost never
  arrived. Measured over 40 runs of 80 tellings: a second hop in 37, a third in
  **12**. And raising `SPREAD_CHANCE` from 0.35 to 0.8 did not move it at all
  (9–13 of 40 across the whole sweep); it only made the same small number of
  tellings happen sooner. **The cast was the cap, not the dice.** Dedupe was
  keyed on the fact alone, so a listener who had heard something could never
  hear it again — and the flagship schedules five NPCs, which a fact saturates
  in about four tellings, leaving the third-hand version nowhere to go.

  Dedupe is keyed on the fact **and the hop** now: you may hear a story again
  if the version reaching you is further from its source than the one you hold.
  That is not a repeat — "someone was asking about the tinker", arriving after
  you were told who and when, is new information about how far the thing has
  travelled. Bounded three ways: strictly more degraded each time, `MAX_HOPS`
  overall, and `MAX_HEARD_PER_SUBJECT` on the record.

      third hop   12/40 -> 33/40 runs, median turn 38
      notes/80    7.6   -> 9.6 mean

  `SPREAD_CHANCE` is **unchanged at 0.35**. The sweep showed the dial was never
  the problem, and one thing changed at a time.

### Fixed

- **A raw NPC id could reach the narrator.** Gossip attributed a telling to
  `names.get(speaker) or speaker`, so an NPC the ledger had not named yet was
  written into the note as `npc_villager_3` — and these notes reach the prompt
  through `_dossier`, which means a prompt that can put that string on the
  player's screen. Same class as a choice rendering its own intent id (v0.6.2).
  The story's schedule name is used when it declares one, and "somebody"
  otherwise, which is safe and true: if nobody has named this person, nobody
  has named them. The fact TEXT is still carried verbatim — rewriting an
  authored fact would be a different and much worse bug.

## [0.7.1] — 2026-09-23

### Changed

- **THE LONG CON stopped selling mushrooms as cigarettes.** Its items and tables
  were the graph template's, and a veneer hid it: `economy.yaml` carried noir
  display names — `"Cigarettes, loose"`, `"A watch with the name filed off"` —
  over `hedge_berries` and `old_coin`. That `name:` key is **read by nothing**;
  `trade.py` takes every display name from `inventory.name_of(item_id)`, so the
  player browsing a 1940s fence was offered "Hedge Berries".
- **The goods are now levers, not groceries.** The story ships no
  `survival.yaml` — `rest_kinds()` is empty and nothing eats — so a registry of
  four food items was an economy with nothing to buy. Coin now buys the only two
  things this city sells: cigarettes hand around for `heat -4`, bonded rye left
  on a desk for `standing +6`, and somebody else's press pass for `standing +5`
  and `heat +7`, once a day. That is the counterplay the case lacked: every
  quest stage in `the_case/` adds heat and spends standing, and nothing spent
  the other way.
- **Work is work the city has.** The single job hauled sacks at a mill that does
  not exist here. It is nights on the weighbridge and the door at the Cadenza
  now, at locations with NPCs and hours. A job cannot move a meter —
  `economy.py` reads no `effects:` key — so the weighbridge pays partly in
  cigarettes and the *item* carries the effect. Wage into item into meter, with
  nothing invented in between.

### Fixed

- **The only vendor profile in the city described a man who is not in it.**
  `trade.yaml` declared `npc_miller`, "The Miller", who appears in no schedule,
  no quest and no stock table; `browse` answered *"Nobody trades here as
  npc_miller."* Meanwhile Georgie Pell, who has stock in `economy.yaml` and
  stands on the harbour road from 18:00, had no profile and traded on the global
  spread. `economy.yaml` and `trade.yaml` are both keyed on NPC ids and nothing
  made them agree.
- Two new tests hold that seam: a vendor profile must name an NPC the story
  **schedules**, and a vendor with stock must **have** a profile. Both were
  proved by putting `npc_miller` back and watching them fire.
- **`tests/test_livelihood_per_game.py` never ran against this story.** Its
  `GAMES` tuple held one entry, so a game declaring `paths.economy`,
  `paths.tables` and jobs was never driven through the file written to check
  exactly those. It holds two now, with foraging split out — THE LONG CON is a
  city with no ground to forage on.

### Removed

- `data/tables/forage.yaml` — 86 lines of leaf litter, hedge berries and
  seasonal yields in a story where no location carries a `forage` or `wild` tag,
  so the table could never fire, feeding a hunger mechanic the story does not
  have. Deleted rather than re-themed: scavenging could be written, but
  re-theming it would have produced content that still cannot run.

## [0.7.0] — 2026-09-20

### Added

- **Gossip travels, and gets further from its source as it goes.** A fact used
  to make exactly one hop — `spread` refuses when the listener already knows it,
  so a listener could never become a teller, and gossip was a star around the
  player rather than anything that moved. It can now pass onward, and each
  telling is worded for how far it has come:

      hop 1  heard from Maris: you asked about the tinker
      hop 2  heard from Corwin, who had it from Maris: they say you asked
             about the tinker
      hop 3  heard it going round: someone was asking about the tinker

  **The content never changes.** What decays is who vouches for it and how
  firmly, so a narrator can write somebody cagey about a source or
  overconfident about something they got third-hand — and the engine never
  records a falsehood a later turn might state as fact. A rumour allowed to go
  *wrong* would put claims in the ledger that the player can check against real
  state and catch out.
- `MAX_HOPS` is what makes onward telling safe to allow. Without a cap, letting
  a fact hop again turns the thing the module's own docstring insists must
  "feel like weather" into the broadcast network it says it must not be:
  everything reaches everybody, and the interesting state is the uneven one.
  `SPREAD_CHANCE` is untouched, so only one thing changed at a time.
- Nobody is told their own news. Once a rumour can travel more than one hop it
  can circle back — measured, and it read as "heard from Maris, who had it from
  Odran" sitting in *Odran's* own memory.

### Changed

- **The companion is held to its declared length.** `ASSISTANT_TURN_SCHEMA`
  exists to enforce the "1–3 sentences" rule — its own comment says prose alone
  "never reliably holds" it — and nothing ever passed it to a model; the v0.5.0
  audit found it as an unreferenced constant. It **cannot** be wired as written:
  a `response_format` forces the OpenAI-compatible transport, and the companion
  is on the native route because "156 of this call's 200 tokens went to
  REASONING and the reply was cut off mid-sentence" is measured at its call
  site. Wiring it would buy the cap and pay for it with a starvation somebody
  already fixed. The rule is enforced in code instead, at a sentence boundary —
  which a `maxLength` could never do, since a JSON string truncated at 240 stops
  mid-word. Its allowlist row now records a decision rather than debt.

### Notes

- **Measured, and not done:** flipping the flagship's companion to
  `pipeline: true`. The pipeline does engage with two participants — but the
  flagship declares **zero** negotiation rules, so every turn would fall through
  to the confidence fallback, which is a coin flip dressed as a rule. Its
  companion's persona is also written to react to *finished* prose, so its plans
  would be poorly grounded. The roster's own comment — "it leads no turns" — was
  right, and the audit suggestion that prompted this was not.

## [0.6.2] — 2026-09-20

### Fixed

- **Sophia had a painted portrait that had never once been shown.**
  `assistant_presence` resolved the companion's picture from `form` — the
  Assistant Mind's current face, one of The Clockwork Dark's five, defaulting to
  `"cat"`. A story whose companion is a named CHARACTER keys her portrait on her
  own id, so The Wicked Garden asked for a cat, got `""`, and drew its fallback
  wash over an unshown `portraits/sophia.jpg`. Resolved from the roster's
  declared character now, which covers the opening and resume frames too — the
  first frames a player sees. The flagship is unchanged: it declares no roster,
  so the lookup falls back to `form` exactly as before.

  Same disease `Companion.jsx` already documents for the `form` CAPTION —
  "the flagship's state leaking through a slot this story shares with it". The
  caption was fixed; nobody noticed the portrait had it too. Empty is a legal
  answer from a portrait lookup, which is why nothing ever failed.
- **A choice that echoes its own intent id is relabelled from the author's
  text.** Measured live on a 3B model: the Garden's choices rendered as
  `follow_the_scent`, `name_it_aloud`, `turn_away_hard` — the model had copied
  the intent enum's target ids into the display text, while the beats they came
  from carry authored prose and `legal_intents` had it all along. Showing the
  model's copy of an id while holding the author's sentence is the wrong way
  round for an engine whose premise is that it resolves and the model narrates.
  Only an exact id match; real writing is never second-guessed.
- **Schema field names leaked into the prose as tags.** Measured live and
  rendered on screen: `...this garden that is not yours.</narration>}<action>You
  examine the merchant's stall.` This is the same failure
  `strip_embedded_envelope` exists for, in tag notation instead of JSON — so
  that guard could not see it, and `strip_trailing_debris` leaves it because the
  tail is full of words. `strip_scaffold_tags` anchors on the turn schema's own
  key names rather than on "looks like a tag", because a story is allowed to
  contain `<`.
- **The build-freshness guard could not be satisfied.** Bumping
  `ui/package.json` in step with `pyproject.toml` put
  `test_the_committed_build_is_not_behind_its_source` into a state no rebuild
  could clear: the version string is not bundled, so `npm run build` produces
  byte-identical output, dist is never dirty, never committed, and the file
  stays permanently "ahead". A guard that cannot be satisfied is one somebody
  deletes. A version-only change is ignored now; a dependency change still
  fails exactly as before. Its `_git` helper also decoded git's output with the
  locale encoding — cp1252 here — which was harmless while it read only ASCII
  path names and turned `package.json`'s em-dash into U+FFFD the moment it read
  a file.

### Notes

- The Garden's scene art works everywhere it exists — 19 scene plates, all
  serving. `mortal_threshold` is one of six locations the manifest lists as
  having no plate *on purpose*, and it is both the entry location and where the
  10-card prologue plays out, so a new player sees no scene art until the
  prologue ends. That is content, not code, and it is the single most visible
  art gap in the repo.

## [0.6.1] — 2026-09-20

### Fixed

- **A model with no reasoning knob silenced an agent, and a two-agent story ran
  on one.** The starvation net switches to the native transport and sends
  `reasoning="off"` — and not every model accepts the parameter at all:

      Model 'lfm2.5-vl-3b-uncensored.gguf@q8_0' does not expose reasoning
      configuration.   (type=invalid_request, param=reasoning)

  Measured against the live server: **30 of 42 local LLMs publish no `reasoning`
  block**, so the net was guaranteed to fail for most of them. The 400 became an
  exception, the planner logged "No plan, treating as silent", and The Wicked
  Garden negotiated with one agent instead of two. Nothing failed anywhere.
- **Root cause was in the parser, two layers up.** `registry._capabilities`
  flattened the whole `capabilities.reasoning` block to its `default` string, so
  "exposes no reasoning at all" and "exposes it, defaulting to off" both arrived
  downstream as `""`. The fact needed to avoid the 400 was in a payload the
  engine already fetched, and was parsed away. `ModelInfo` now carries
  `reasoning_configurable` and the server's own `allowed_options`.
- `native.reasoning_for` omits the key for a model that cannot take it, and
  refuses a value outside `allowed_options` — gemma publishes `["off","on"]`, so
  `"low"` is a legal native level and an illegal value for that model. An
  unknown model is unchanged: an empty registry means the server was
  unreachable, and quietly dropping the parameter there would make a network
  outage look like a capability decision.
- **The retry now buys room instead of asking for less.** `wire_cap` returns the
  content budget *unchanged* when reasoning is off, so even without the 400 the
  second attempt would have carried 320 tokens where the attempt that starved
  carried 3,520. For a model that thinks whatever you ask it, the retry now
  sizes its ceiling from what the model *measurably just spent* thinking plus
  the full content budget — no magic multiplier. With no measurement it stands
  down rather than spend a player's turn on a coin flip.
- `ModelRegistry.cached` looks a model up without touching the network, because
  a lookup while building a request body must not put discovery inside the
  request it is about to send.

Verified live, not only against fixtures: the same Garden turn that previously
logged the 400 now logs `Planned (agent=gm)`, `Planned (agent=sophia)` and
`Turn negotiated (lead=gm, agents=2, resolutions=1)`.

## [0.6.0] — 2026-09-20

### Added

- **The narrator is told what the other side gave up.** `Resolution` exists to
  record "the companion wanted to interrupt and the world won", and its own
  docstring says that without it "the only evidence is prose that reads slightly
  differently" — but `narration_block` sent lead, beats, the speaker's verbatim
  line, receipts and the blocked flag, and never the resolutions. The prose
  could not read differently because it was never told. It now receives what
  yielded, to whom, and the reason the *author* wrote for that rule, with an
  instruction to SHOW it rather than report it. Only resolutions with a loser:
  the confidence fallback records a winner and nobody yielding, and dressing
  that as a concession would have the narrator dramatise a sacrifice that did
  not happen.
- **A margin mark on a contested turn** (`NarrativeLog.jsx`). State, not words —
  no engine-authored sentence goes into the log beside the narrator's prose.
  The store keeps `negotiation` per turn, deliberately not sticky, unlike
  `ending`.
- **A negotiation panel for the author** (`ui/src/core/parts/NegotiationPanel.jsx`),
  rendered by `Play.jsx` and silent unless a pipeline ran — so the flagship and
  any single-participant story never see it. Collapsed by default; prints lead,
  who yielded to whom, the rule's authored reason, beats, refusals and vetoes.
  Closes the `negotiation` half of a **NOT WIRED** row in `docs/GOVERNANCE.md`.

### Fixed

- **Every image in The Wicked Garden was invisible, and always had been.** Core
  ships `.paint__img { opacity: 0 }` and raises it on `.is-loaded`; the Garden's
  stage plate and Sophia's portrait both rendered bare `className="paint__img"`,
  so the art fetched, decoded, occupied its frame and never appeared. Nothing
  failed — the request was 200, `complete` was true, `naturalWidth` was 640 — so
  it read as "this story ships no art" rather than as a defect. Found by looking
  at the running game, which is the only thing that could have found it.
  `ui/tests/plugin-contract.test.js` now fails on any `<img class="paint__img">`
  with no way to raise it, across core and every plugin.

### Known gaps

- The companion column does **not** show a posture when the companion is the
  agent that gave way. `assistant_presence` ships no agent id, so the client
  cannot tell whether the yielding agent is the one in its column, and guessing
  was the wrong answer. Recorded as its own NOT WIRED row with what wiring it
  would take.

## [0.5.1] — 2026-09-20

### Fixed

- **The removed layer was still named in config, in four shipped games and in
  all three story templates.** `governance.directives` listed `SafetyDirective`
  and `governance.commit` listed `SafetyCeiling`, so every governance build
  logged two "Unknown interceptor named in config, skipping" warnings and every
  freshly scaffolded story inherited a dead name — the same
  templates-teach-the-bug shape that CLAUDE.md already records for the intent
  loop. Worse, `tests/test_story_surface.py` *asserted* the stale name was
  present, which locked it in: the suite would have failed if anyone removed it.
  Found from a log line while working on something else, because the earlier
  sweeps grepped for module paths and this was a bare string in YAML.
- `governance.commit` is now `[]`, which is what `_DEFAULT_CHAINS` in
  `engine/agents/governance.py` has always shipped. Config and code had
  disagreed about whether a pre-commit veto hook ships by default; the code was
  right, and says why.
- `tests/test_governance_commit.py`'s docstring claimed "the configured chain
  contains the ceiling", which stopped being true at v0.3.0.

## [0.5.0] — 2026-09-20

### Added

- **Sealed contracts reach the narrator.** `engine/game/threads.py` is 1,220
  lines and three shipped stories declare a `threads.yaml`; a sealed thread
  gates choices, charges its terms and comes due on a named day — and no
  narrator had ever been told one existed. `threads.summary` has said in its own
  docstring since it was written that it is "trimmed for a prompt block or a UI
  list"; only the UI half was built. There is now a `CONTRACTS YOU ARE UNDER`
  block, carrying terms, counterparty, seal, due day and cutters, and
  withholding the effect hooks exactly as `summary` already did.
- **Clocks reach the GM line.** `engine/game/clocks.py` is 844 lines and the
  narrator got none of it. A `WHAT IS CLOSING IN` block now reports each clock
  qualitatively, banded through the same `Spec.band` the client projects a
  veiled meter with, so GM and player never hold two vocabularies for one
  number. THE LONG CON's `the_frame` can now be felt filling instead of dealing
  an authored interrogation out of a clear sky.
- **The clock labels nobody read.** Every shipped clock table carries a
  `label:` — "How this ends up being your fault", "The roots are counting",
  "Winter, being patient" — eight across five games, and no engine module had
  ever loaded one. They are GM-facing by construction, saying what a clock
  *means*, which is what a narrator needs and what the player-facing label in
  `state.yaml` deliberately does not say. They are what the new block prints.
- **Pressure has a direction.** `story_pressure` reached the prompt as one of
  three words, so a story easing off after a crisis and a story winding toward
  one read identically. The GM line now says "restless, and rising" or "and
  easing". `story_pressure_prev` is written in exactly one place —
  `clock.advance_time`, the single writer of world time — because
  `update_story_pressure` runs several times per turn and a naive "remember the
  last value" would compare a turn against itself and report every story as
  steady.
- **`tests/test_reachability.py` now walks constants, not just calls.** v0.3.0
  left two orphans behind and nothing noticed: `rng.SAFETY_REDIRECT`, a seeded
  stream whose own comment said it was consumed by a module that no longer
  existed, and `storyteller.FADE_FALLBACK_LINE`, a canned line citing a deleted
  contract document. Neither failed anything, and both read to the next session
  exactly like a feature somebody had not finished wiring. The sweep is
  restricted to UPPER_CASE names on purpose — seven results instead of
  seventy-four — and carries a positive control plus an allowlist that rots if
  a row becomes read or disappears.

### Removed

- The last four remnants of the removed prompt layer: a 31-line comment block in
  `games/clockwork-dark/game.yaml` teaching the full `safety:` manifest syntax
  and pointing at three deleted files, an `## Intensity` section in
  `games/dev-story/README.md`, and the two orphan constants above. The manifest
  block was the sharpest of them — an authoring tutorial for a system that does
  not exist, sitting in a shipped game.
- Dead RNG streams `LOOT`, `LABOUR` and `TRADE`, and `ledger.SOURCE_PLAYER`.
  Nothing drew or wrote any of them. Work and trade price their outcomes from
  the tables outright, which is *why* neither has a stream; the comment claiming
  otherwise now says so.

### Fixed

- `CLAUDE.md`'s status line read "2020 passing, 18 skipped in 3m38s" for a month
  after v0.3.0 deleted three test files, in the same sentence that warns the
  reader it has been stale before. Measured: **1867 passing, 4 skipped**, and
  **127 client tests** against two different wrong numbers (126 and 95) in the
  same document.

## [0.4.0] — 2026-09-20

### Added

- **Accept one draft.** `POST /api/studio/draft/accept` promotes a single draft
  entry into the live tree, with `Author.promote_one` doing the placement so the
  studio and `scripts/author.py --promote` cannot disagree about where a file
  lands. `--promote` is all-or-nothing and refuses while any error stands; the
  review queue exists precisely so an author can keep one and discard the rest.
- **The notice board reaches the browser.** `GET /api/notices` has been served
  since Overhaul III and no player could see it. `Notices.jsx` is a
  clockwork-dark overlay (`n`) with its own pinned-paper mark. Closes a
  **NOT WIRED** row in `docs/GOVERNANCE.md`.
- **Challenge and scene framing.** `BeatFrame.jsx` draws the "step 2 of 4" /
  "card 3 of 7" line, so a gauntlet reads as one thing rather than four
  unrelated turns. It invents nothing: titles, cursors and lengths all come off
  the turn payload. The full panel remains unbuilt and stays in the table.
- **THE LONG CON gets its own ledger** and theme, instead of wearing the graph
  template's right column.

### Changed

- **Onboarding is remembered per story, not globally.** The flag was one key for
  the whole install, so meeting the flagship taught the client that you had met
  NEON CITY too, and four of the five games never introduced themselves.
- **NEON CITY says `NO FEED`** where a plate is missing, rather than rendering a
  gap. The game ships zero art plates against 75 subjects; this makes the
  absence read as the canon's own dead screen instead of as a broken image.
- **Core copy stopped speaking for the flagship.** The default player name was
  `Traveler` and the seed hint said "Same seed, same village" — one story's
  nouns in the engine's own neutral client. Now `You` and "same world".

### Fixed

- `engine/studio/api.py` inserted `scripts/` into `sys.path` inside its request
  handlers, so every scaffold and every accept pushed another copy of the same
  string onto a process-wide list that nothing popped. Both call sites now go
  through one idempotent `_script_module`.

## [0.3.1] — 2026-08-15

### Added

- The engine-scope rule in `CLAUDE.md` (rule 12), so that a later session
  finding the absence undocumented does not reintroduce what 0.3.0 removed.

## [0.3.0] — 2026-08-15

### Removed

- **Prompt composition is story-owned.** The engine no longer injects register
  or content-tier directives into the storyteller prompt or the story-drafting
  prompt. The package, config block, per-game blocks, settings dial and client
  card that carried them are gone — 40 files, 5,207 deletions. Register is set
  by `games/<slug>/prompts/storyteller.md` and by the model the owner has
  loaded, which is not the engine's business.

The governance commit chain keeps its veto: a hook can still block a turn, and
nothing is written when one does.

## [0.2.0] — 2026-08-15

Reconstructed from `git log`; see those commits for detail.

- **Overhaul III — reachability.** Three subsystems and eleven registered skills
  had no production caller: the deck system (so the Wicked Garden could not be
  finished by playing it), `clocks.forced_scenes`, `set_pieces` and `threads`.
  All wired, with `tests/test_reachability.py` walking the engine's own call
  graph so it stays that way. The suite dropped from 15m32s to a third of that
  once four paths that were reaching a live LM Studio from tests were closed.
- **THE LONG CON** — the first hybrid: a full graph city that also declares
  decks and a clock.
- **A studio** — author a story without a terminal.

## [0.1.0] — 2026-06-20 … 2026-08-14

Reconstructed from `git log`; see those commits for detail.

The engine and the first games: deterministic core (single writers for time and
state, seeded RNG streams), the two-agent turn, the multi-agent
plan → negotiate → govern → commit pipeline, quests, economy, survival,
encounters, endings and epilogues, the React client with per-story plugins,
and five shipped games.

[Unreleased]: https://github.com/nihilistau/clockwork-dark/compare/v0.18.0...HEAD
[0.18.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.17.0...v0.18.0
[0.17.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.16.0...v0.17.0
[0.16.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.15.1...v0.16.0
[0.15.1]: https://github.com/nihilistau/clockwork-dark/compare/v0.15.0...v0.15.1
[0.15.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.14.1...v0.15.0
[0.14.1]: https://github.com/nihilistau/clockwork-dark/compare/v0.14.0...v0.14.1
[0.14.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.13.0...v0.14.0
[0.13.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.12.0...v0.13.0
[0.12.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.11.0...v0.12.0
[0.11.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.10.0...v0.11.0
[0.10.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.9.0...v0.10.0
[0.9.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.8.1...v0.9.0
[0.8.1]: https://github.com/nihilistau/clockwork-dark/compare/v0.8.0...v0.8.1
[0.8.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.7.2...v0.8.0
[0.7.2]: https://github.com/nihilistau/clockwork-dark/compare/v0.7.1...v0.7.2
[0.7.1]: https://github.com/nihilistau/clockwork-dark/compare/v0.7.0...v0.7.1
[0.7.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.6.2...v0.7.0
[0.6.2]: https://github.com/nihilistau/clockwork-dark/compare/v0.6.1...v0.6.2
[0.6.1]: https://github.com/nihilistau/clockwork-dark/compare/v0.6.0...v0.6.1
[0.6.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.5.1...v0.6.0
[0.5.1]: https://github.com/nihilistau/clockwork-dark/compare/v0.5.0...v0.5.1
[0.5.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.4.0...v0.5.0
[0.4.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.3.1...v0.4.0
[0.3.1]: https://github.com/nihilistau/clockwork-dark/compare/v0.3.0...v0.3.1
[0.3.0]: https://github.com/nihilistau/clockwork-dark/compare/v0.2.0...v0.3.0
