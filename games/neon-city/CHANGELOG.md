# Changelog — NEON CITY: THE CROSSING

What changed in **NEON CITY: THE CROSSING**'s own content: everything under
`games/neon-city/`, plus the story-specific pieces that live elsewhere (its UI
plugin in `ui/src/stories/neon-city/`). Engine changes, and each release as a
whole, are in the [root CHANGELOG](../../CHANGELOG.md). Version numbers are
the repo's releases, and a release is listed here only if it changed this
story. The root file is authoritative from 0.4.0; for anything earlier,
`git log -- games/neon-city` is the authority.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.29.0] — 2026-12-08

- `data/rules/spoilers.yaml`'s header no longer claims it masks the narration: the table rewrites only prompt regions wrapped in `mark_spoiler`, and the narration half is NOT WIRED (docs/GOVERNANCE.md). Comment only; no behaviour changes (v0.29.0 T14, found by THE LONG CON's whole-branch review).

## [0.28.0] — 2026-12-05

### Deferred

- **T15 (the 88-plate art pack on Forge Neo) and T16 (live play with a model) were deferred by the owner on 2026-12-05, and T16b, their review, was skipped with them; NEON CITY ships no plates and no model has narrated it.**

### Fixed

- **The contact strip keeps four log lines on a phone (v0.28.0 T17).** At 390px wide the encounter run (a real walk since T9b) left three whole log lines and a cut fourth; the narrow rule in `ui/src/stories/neon-city/theme/neon-city.css` sets `--log-min` to 10.5rem. The layout check passes at all four sizes.
- **`bounty_team` lists only the legs it can be drawn on (v0.28.0 T14, review m5).** `data/encounters/streets.yaml`: the row's `edges:` drop `synthsec_gridpoint>deepstate_bunker` (the road's `cool` gate refuses heat over 40, and the row needs heat 70) and `the_lift>core_hall` (danger 0, so the descent rolls no encounter); a comment says why. Neither leg could draw the row, so no draw moves: the crossing harness's goldens (`tests/test_simulate_thief.py`'s `crossing_doors.*`) and `tests/test_simulate_crossing.py` are unchanged. `tests/test_encounter_when.py::test_no_neon_row_lists_a_leg_it_can_never_be_drawn_on` holds every row.

- **The roads bite (v0.28.0 T9b).** No encounter file declared a `trigger:` block and no row a `min_chance`, so every road's chance was 0.0 and no walk ever met a toll, a tail, a compliance stop, a bounty team, the wire's squatters or the shadow ground's patrols, from v0.1.0 until now. `data/encounters/rules.yaml` (new) gives the roads their chance on `locations.yaml`'s danger ladder (`per_danger_dc` 0.025; dawn 1.0, day 0.9, dusk 1.1, night 1.3; no doom term, the story's doom rate being 0.0; stealth 0.01 a point; floor 0.02, ceiling 0.50: measured, a scene on about 7% of the low legs, 21% of the medium, 32% of the wire and 44% of the shadow ground), the scene shape (a failure ends the scene, its price paid once) and the degree fallbacks, and no merged "back away" (each row keeps its own three ways through). The header says why each value.

### Changed

- **The prompts and the codex say what runs (v0.28.0 T12).** `prompts/storyteller.md`'s cast gains Celine Dorr, Dr. Ifeoma Okonkwo and Sgt. Odalys Bright, and its STANDING LAWS are the gates as built: the wire refuses without paper, four seconds or the undercroft's marked window, to a hunted runner and in a storm; the Bunker's door refuses anyone the city is still looking for; the lift wants codes and three pairs of hands; heat moves only by what the engine records, the street's attention rising with it; and the pen is held in the Core Hall, the doors are refused at the lift, a counter closes at the Grid. `prompts/ghost.md` no longer claims its traffic raises the player's heat (the world notices it, and it says so plainly). `prompts/the_line.md` is untouched. `spoilers.yaml` gains two place rows (`the Undercroft`, `the Bunker`, each lifting when its place is known); `rumors.yaml` gains one tier-2 rumour for each of the three people; `data/lore/the_patrons.md` is new, and `oxghost.md` loses its heat sting; `BIBLE.md`'s map and gates sections now describe the roads that run (the undercroft, the gated roads, the Bunker by road and by `known_when`, `tick_hours: 0.0`, Dane's price at the ₵400 the thread charges).

- **The contact strip, the roads' grounds and the ending plate (v0.28.0 T11b, spec §8.2, §8.5-§8.7).** `parts/Stage.jsx`: an approach the narrator did not offer is drawn unlit (a dashed one-pixel border, the muted ink, no number, "not offered this turn"); the offered ones are numbered and keys 1-9 press them while the choice row is empty (the flagship's rule), never during a turn or a dialog. `parts/RoadsOverlay.jsx` names where each unlocked road is taken from a `DOORS` table keyed by ending id (the seven pens "taken in the Core Hall", `walk_away` "refused at the lift", `a_name_they_stopped_saying` "in the Core Hall, or at Mira's counter, or wherever the file closes"), held equal to the door decks' places by `tests/test_neon_city_doors.py::test_the_roads_overlay_names_each_doors_place`. `parts/EndingPlate.jsx` and an `Ending` screen in `index.jsx` draw the `gallery` plate for the epilogue's `gallery_key` above core's epilogue, the canon's `NO FEED` without one, and never print the key. The theme gives the contact strip its own scroller and the play screen a three-line log floor on short windows; `ui/tools/layout-check.mjs` probes the paper, kit and roads overlays (`OVERLAY_PROBES`) and `scripts/screenshot_runs.py` builds the `encounter`, `card` and `closed` runs: layout-check passes at 1366x768, 900x600, 390x844 and 844x390.

- **The paper and the kit press intents (v0.28.0 T11a, spec §7).** `ui/src/stories/neon-city/parts/PaperOverlay.jsx` reads `GET /api/intents/overlay` through core's `useOverlayIntents` and presses `{action, target, label}` through `onAct`: Settle (`discharge`), one Renegotiate per listed variant, one Cut per cutter ("with the paper", spent in the closing; on the Grid's marker, "the shard goes with it") and an On the table section of `bargain` rows. No sentence is typed any more (LET IT STAND, REOPEN and BREAK IT are gone, and with them the `paid_in_full` and `miras_word` cutter words T4 removed from the data). A pair the server does not list is drawn held with its reason (Settle's: the engine's own refusal, "The terms of that bargain cannot be met yet.", because `discharge_requires` is a condition and carries no words of its own), a `Patron` commission is an instrument with no buttons, and while a card or an encounter owns the turn every press is held under the engine's refusal sentence. New: the kit overlay (`KitOverlay.jsx`, key `k`, "The kit", gated on the pack, `state.world.inventory`; the first build read `state.inventory`, which core never sets, so the kit never opened, found by fix round 2's App-mounted test): Use and Eat rows from the overlay route, and with a vendor at the place a Counter of Buy rows (gold mono ₵, with the heat markup's label, e.g. `WANTED +16%`) and Sell rows. `k` is now the kit's, not "What you know"'s (a story's key outranks core's, and the clue board is built with no key there; it stays in the footer). `game.yaml` sets `trade.scheduled_vendors: true` (sanction S33): the barter screen and the overlay's buy and sell rows now list NEON CITY's scheduled vendors (Mira at the Grid and the rest), which procgen does not hold. `ui/tests/neon-city-overlays.test.jsx`, `tests/test_trade_scheduled_vendors.py`.

- **Counterfactual echoes (v0.28.0 T10, spec §5.8).** `data/epilogues/epilogue_index.yaml` opts in on the Garden's shape: a `counterfactuals:` block (`horizon_days` 1, `max_alternatives` 2, `max_shown` 2, three line templates) and `counterfactuals` in `render_order`, after `echoes`. An ending screen shows up to two lines of the road not taken at a door. T9 measured the band (kept in 30% or more of `drifter` runs, else the block is removed): kept in 40 of 40, so the block stays. `tests/test_counterfactuals.py`.

- **`AP2` never deals to a missed appointment (v0.28.0 T8 fix round 1, review M2).** `ap2_wherever_you_stand`'s `when:` adds `{flag: appointment_missed}` to its `none:`, so a v0.27.0 save whose appointment expired (v0.27.0's `on_fail` wrote only `appointment_missed`) is not dealt a second chance whose `break_the_pattern` would open the walk away. Pinned by `tests/test_neon_city_saves.py::test_past_the_date_with_the_appointment_expired_is_not_dealt_it_again`.

- **Nine endings, each at its own door (v0.28.0 T7, spec §4.1-§4.3, §4.7, §5.7).** `data/rules/endings.yaml`: six classes, nine endings. SIGN FOR IT (`sign_for_it`: heat 44 or under, the appointment not missed, the crew not burned) has three variants, one per corporate patron: `quiet_floor` (kept: OmniCorp's commission and OmniCorp at 40), `beta_city` (NeoTech's) and `standing_order` (SynthSec's). PUBLISH IT (`publish_it`: no DeepState account) has `open_signal` (kept: Ghost_Net's commission, Ghost_Net at 40, the render proven) and `house_rules` (the BlackMarket's). `long_quiet` (DeepState's commission, DeepState at 30, the Bunker entered, no marker broken), `blackout` (heat 69 or under, the Shadow zone crossed, the render proven, no patron, no DeepState account), `walk_away` (at the lift, the appointment broken, no patron, the crew not burned, the hall never entered) and the fail-forward `a_name_they_stopped_saying`. Every clause has an `id` and a `lock_reasons` sentence (no number, hour or schedule in any), every ending a `tease:`; the new three have Speak · Act · Seal beats and a closeness `score:`. The pen flags and `nf_walk_away` are journal facts now, read by no gate. `data/epilogues/`: `quiet_floor` and `open_signal` change class, and `beta_city` (`employee_zero`, Okonkwo's echo), `standing_order` (`review_desk`, Bright's) and `house_rules` (`priced_by_the_query`, Rho's) join, each with two cards. The doors: `data/scenes/c9_the_pen.yaml` (the Core Hall, while `who_holds_the_pen` is active: seven pens, each `when: {ending: {eligible: <id>}}` writing its `nf_pen_*` flag, locking its ending by name and playing its module, and `let_it_finish` for the fail-forward when no pen is open; no `not_yet`, the hall has no road out); `L1_the_doors`' `walk_away` (its deck's `when:` now also reads `walk_away`'s eligibility, so it is never dealt with `not_yet` alone); `data/scenes/z0_the_closed_counter.yaml` (Mira's counter, Mira there, heat 90 or two broken `Debt` threads: one beat, `look_at_the_door`); the third knockout (`data/rules/death.yaml`: the respawn adds 1 to `knockouts`, and `terminal:` at `knockouts` 2 locks the fail-forward before any respawn); and the backstop `N9`; all three required doors (`L1`, `Z0`, `N9`) are dealt only while no ending is locked (`ending: {locked: none}`). `data/quests/the_count/who_holds_the_pen.yaml`: `the_choice` has no narrative flags and `on_complete` no `ending_lock` or `ending_module`. No card in the story offers the fail-forward beside `not_yet`. `tests/test_neon_city_doors.py`, `tests/test_terminal_death_ending.py` (`neon_respawn` re-recorded).

- **Act III on cards: the wire, the descent and the appointment (v0.28.0 T6, spec §3.4, §4.3-§4.5).** Ten decks under `data/scenes/`, one card each, on T5's shape. The wire: `G1` (Dane at the Grid Point, the count open and the wire shut: `four_seconds` with his arrangement, `nothing_left_to_guard` once the trucks' answer is told, `not_yet`; the first writes `wire_open`, then `dane_window_used`, then discharges the arrangement, heat -6, in that order), `G2` (the forged ID shown to the checkpoint by day, a stealth check: a pass writes `wire_open` and heat +3, a fail heat +12, the paper spent either way), `V1` (two patrol logs, a craft check: pass `nf_manifest_cracked`, fail heat +8 and the stage waits), `V2` (the manifest told to Dane, `nf_dane_told`), `B1` (Sgt. Bright's review desk: a statement once, SynthSec +8, Ghost_Net -3, `synthsec_statement`) and `O3` (SynthSec's commission). The lift: `X2` (two of the four crew flags, `dita_crewed`, `danes_arrangement`, `anchor_family`, `lyra_crewed`, writes `nf_crew_sworn` and `crew_committed`), `L1` (the doors: `walk_away`, offered only while the ending is eligible; its gate is T7's, above), and the appointment, four answers and no `not_yet`: `AP1` at the lift once `lift_reached`, `AP2` forced by the timestamp clock's `timestamp_due` beat (`data/rules/clocks.yaml` `forces_scene: ap2_wherever_you_stand`) wherever the runner stands, each writing its flag (`appointment_kept`, `_broken`, `_proxy` with the `proxy_effigy` spent, `_missed`) and `appointment_resolved`, and neither dealt once it is written. The gated roads: `synthsec_gridpoint` -> `shadow_crossing` is refused in three voices (`wire`: no `wire_open`; `mast`: heat 70 or over; `sky`: a storm) and `the_lift` -> `core_hall` in two (`codes`, `hands`), outbound only, the way back never. Quests: `crack_a_manifest`, `the_hands` and `the_doors` lose their narrative flags; `the_hands` completes on `crew_committed` (its `on_complete` no longer writes it), `the_doors` on `visited: core_hall` or `nf_walk_away`; `the_appointment` starts on `timestamp_final_week` or `lift_reached` and its expiry writes `appointment_resolved`. `data/rules/threads.yaml`: Dane's arrangement settles on `dane_window_used`, which only `four_seconds` writes (it settled on `wire_open`, which two other ways through write too; T4 review m5). `data/quests/arcs.yaml`: `the_count` also opens on a live (sealed, unsettled) `danes_arrangement`, so the arrangement is a way through the wire on its own, as the wire's refusal and the storyteller's law say. `data/canon/state-dictionary.json`: `dane_window_used`, `synthsec_statement`; `nf_descend` leaves (nothing writes or reads it). `data/rules/clocks.yaml`'s header no longer says it forces nothing. `tests/neon_walks.py` (`Run.answer`, `Run.clear_sky`, `open_the_lift`), `tests/test_neon_city_doors.py`.

- **Acts I and II on cards, the undercroft, the Bunker for the cool (v0.28.0 T5, spec §3.4, §4.4, §4.5).** 44 decks under `data/scenes/`, one card each, the deck's `when:` the card's whole condition (its place, its person by `npc_here`, its quest stage as three `quest_state` clauses, items and values), every deck `repeatable: true` but `f1_forty_seconds`: the shard (`F1`; `F2` with Lyra; `F3` with Frankie, who pays ₵600 and tells the room, heat +6, a menu with a `not_yet` so walking into Noir is not the choice of reader, dealt again on a later visit), the render (`R1`, three captures held), the drops (`D1`), Lyra's proxy (`X3`, ₵600, in the final week at standing 16) and Lyra in person (`X4`, standing 24, `lyra_crewed`), the courier (`C1`; `C2` a craft check whose fail costs heat +3 and waits for the next visit; `C3` three answers that move SynthSec and Ghost_Net), the provenance (`P1`; `P2` with Rho, return for Ghost_Net +6 or resell for BlackMarket +6 and ₵330), the registry (`H1` with Frankie, buy for ₵400 or lift on a stealth check, heat +8 on a fail; `H2`), the yard (`Y1`-`Y3`), the Anchor's ledger (`A1`-`A3`) and the crossing planned with food carried (`X1`), Dita (`T1`: fifteen out loud, or twenty for silence through `ditas_cut`'s renegotiation; `not_yet`) and the undercroft (`T2`, `T3`), the paper (`N2`, a stealth check at the Strip, heat +6 on a fail), Dane (`S1`, `S2` and the care plan `S3`, whose seal charges the ₵400), the Plaza (`Z1` OmniCorp +3; `Z2` ₵1500 or the Floor 87 pass and OmniCorp +4; `Z3` the intake office: the codes for the pass, heat +10), NeoTech's two trials (`B2` NeoTech +8, hp −2, ₵250; `B3` NeoTech +8, ₵250), Collections (`K1`, then `K2` on the next turn wherever the runner stands: the marker, half tonight, work it off, or refuse for heat +6), the Bunker (`W1`: the codes on account, sealing `wrens_price`), Mira (`M1`; `M2` a name off a list for ₵500, heat −7; `M3` the favour settled with an errand slip) and five commissions (`O1`, `O2`, `O4`, `O5`, `O6`). A card that completes a stage is a sequence (but `F3`); one that spends, seals or moves a standing is a menu with a `not_yet` (`C3`, `H1`, `Y3`, `P2`, `Z2` and `K2` keep only the spec's beats). Quests: `forty_seconds`' `on_start` hands the shard over through the `thread` effect's `gift` op (so `grid_marker` is sealed on day 1 with its 7-day favour), and eight stages a card carries an effect for lose their narrative flags (`walk_it_to_a_reader`, `who_gets_the_manifest`, `get_the_registry`, `return_or_resell`, `paid_in_a_door`, `the_arrangement`, `test_its_limit`, `recruit_her`); `plaza_wages.paid_in_a_door` no longer pays (`Z2` carries the payment); `the_tunnels.rehearse_it_empty` is walked in the undercroft. `data/world/locations.yaml`: a new secret place, `the_undercroft` (The Colosseum Undercroft, ring 1), found through Dita (`nf_dita_recruited` or `undercroft_mapped`), Ripper Street 1 h and the Shadow Crossing 3 h, both `danger_dc` 12; its road out is gated (`window`: `undercroft_mapped`; `sky`: no storm), the road back never; the Ripper Street–Grid Point road is removed both ways; the Bunker is secret (found with `gate_intel`, heat ≤ 40 and DeepState ≥ −30) and its road from the Grid Point refuses heat over 40 (`cool`) and DeepState under −30 (`not_hostile`); the header says what runs. `data/encounters/wire.yaml`: `undercroft_squatters` rides the undercroft's four legs and `acid_bite` its two legs to the Crossing; `data/encounters/streets.yaml`: `bounty_team` loses the removed road and gains every wire leg (spec §5.3): the undercroft's four and the lift approach `shadow_crossing` <-> `the_lift` (danger 12); only the shadow band's two danger-15 roads, the Grid Point <-> Shadow Crossing, stay without it. `data/procgen_templates/sprawl.yaml` (`paths.procgen_templates`, S32): fourteen forage nodes and nothing else, so the scavenge verb has ground (without it no place was dealt a node and the forage tables did nothing); a v0.27.0 save keeps the world it was generated with, so it gains no node (README, Saves). `data/art/subjects.yaml`: a `the_undercroft` location subject (no plate). `data/canon/state-dictionary.json`: `lyra_crewed`, `neotech_trial_one`, `neotech_trial_two`. `tests/neon_walks.py`, `tests/test_neon_city_doors.py`.

- **The bargains rewired, six commissions, heat engine-written, the ladders and three people (v0.28.0 T4, spec §3.3, §4.6, §5.3-§5.5, §5.7).** `data/rules/threads.yaml`: `overlay_verbs: true` (the paper lists Strike, Settle, Renegotiate and Cut rows), `Patron` joins the tags, and `forged_id` is the one cutter (`paid_in_full` and `miras_word` are gone; paying is the paper's Settle). Every template declares when it may be struck (`requires:`) and what settling it takes (`discharge_requires:`): `collections_marker` (struck after the visit, settled at ₵300, cut with a forged ID), `grid_marker` (never struck by verb or paper, `max_day: -1`, so the shard is its only seal; settled at Mira's counter with a `grid_errand_slip`, which the settlement spends beside Mira +5 and BlackMarket +4), `ditas_cut` (at the Pit with Dita, once recruited; settled at the lift with ₵300; no due day, nor on `twenty_for_silence`), `danes_arrangement` (at the Anchor with Dane, after the gate intel, holding the ₵400 its seal pays, refused in Dane's words otherwise; settled only at the gate once `wire_open`; no due day), `wrens_price` (never struck by verb or paper, `max_day: -1`, so its card is its only seal and cannot be pre-empted; its seal DeepState +5, its settlement ₵1500 and DeepState +12). A renegotiated variant repeats its base's settle condition (`threads.transform` does not carry it over): `pay_half_now` takes ₵200 at its seal and ₵100 at its settlement (₵300 in all, with the base's heat −3 and `marker_settled`); `work_it_off`'s errand is a Grid run's slip, spent by its settlement. Six commissions, one per faction (`commission_omnicorp`, `_neotech`, `_synthsec`, `_blackmarket`, `_ghost_net`, `_deepstate`), offered by their patron where they stand to a runner who has named Floor 87 and whom the faction rates at 25 (DeepState 20): each is tagged `Patron`, raises its faction +5 and costs its canon rivals -8, and never settles, lapses or cuts. Their cards are T5's and T6's. `agents.yaml`: heat is engine-written (`gm` loses `writes: [heat]`, `ghost` its `writes_with_reason: [heat]`; 0xGH0ST's canon heat sting is not carried, a NOT WIRED row); `gm` voices the three new people. `state.yaml`: `heat.owners: []`, and a hidden `knockouts` meter (0-3, owners `[]`), written by the respawn (T7, above). `data/tables/labour.yaml`: the four jobs pay standing (crane shift BlackMarket +2, courier run +1 and a `grid_errand_slip` on a success, bar shift +1, data scrub Ghost_Net +3), and four new jobs: `plaza_courier` (the Plaza, survival, 3 h, ₵160, OmniCorp +4), `trial_subject` (the Plaza, nerve, 4 h, ₵220, NeoTech +5), `sweep_auxiliary` (the Grid Point, nerve, 5 h, ₵180, SynthSec +5, Ghost_Net -1), `archive_shift` (the Bunker, lore, 4 h, ₵120, DeepState +3, 09:00-21:00). `data/items/keys.yaml`: `grid_errand_slip`. `data/world/npc_schedules.yaml`: Celine Dorr (the Plaza 09-18, Club Noir 19-23), Dr. Ifeoma Okonkwo (the Plaza 10-17, Ripper Street 18-22), Sgt. Odalys Bright (the Grid Point 07-18, the Neon Strip 19-22). `data/canon/state-dictionary.json`: `wire_open`. `tests/test_neon_city_doors.py`.

- **The manifest, the bounds and the backstop (v0.28.0 T3, spec §1.7, §4.3, §5.5, §8.2).** `game.yaml` declares `paths.decks` (`data/scenes/`), `paths.challenge_bounds` (`data/rules/challenge_bounds.yaml`: `ceilings` gold 1500, reputation 15, standing_dita 40, standing_dane 30, so a card beat or thread hook arrives at its authored value; the story declares no challenges, so no model-composed outcome reads them), `world.tick_hours: 0.0` (the date on the file counts action hours, never the wall clock; it also stops the NPC ledger's per-turn decay, `ledger.decay(days=nominal_tick_hours() / 24.0)`, as in the Garden, READ RECEIPTS and dev-story) and `ui.panels: [people, negotiation, rolls]`; the "ships none of" block loses `decks`. `data/rules/threads.yaml`: every money hook is `{type: gold}` (it was `{type: stat, stat: gold}`, which the bounder dropped, so no marker, cut or arrangement ever moved a credit): `collections_marker` settles for -300, `pay_half_now` seals for -200, `ditas_cut` settles for -300, `danes_arrangement` seals for -400; `wrens_price`'s break is DeepState -15 (was -25, clamped to the ceiling); the `paid_in_full` comment says what a cut does. The backstop: `data/scenes/n9_eleven_weeks.yaml` (one card, `N9_eleven_weeks`, one beat `it_closes`, which locks and plays A NAME THEY STOPPED SAYING), forced by the new fire-once event `the_count_closes` (`data/world/schedules.yaml`, from day 29) and dealt only to a run whose ending has not played (its Seal writes `ending_gallery_unlocked`; a run locked but not yet sealed can still be dealt it). `tests/test_neon_city_doors.py`.

- **Heat tiers on the street and the counter, the weather, half-hour roads (v0.28.0 T2).** `data/encounters/streets.yaml`: `a_tail` reads `triggers.when: heat >= 20` and `patrol_stop` heat 45; new rows `bounty_team` (weight 15, heat 70, failure hp -4; every edge but the two shadow legs, spec §5.3, T5 adds the undercroft legs) and `kill_order` (weight 10, heat 90, failure hp -8), each with no `edges:` so they can be drawn on any leg. `data/encounters/wire.yaml`: new `acid_bite` (weight 20, while `acid_rain` is on, on the Junkyard's, the Plaza's and the wire roads; failure hp -2 and stamina -10, no heat). `data/encounters/shadow.yaml`: `storm_front` needs the `rain` event, `the_unattended` is not met by a player carrying `shadow_map`. `data/tables/trade.yaml`: a `markup:` list (heat 20 +6%, 45 +16%, 70 +30%, 90 +50%, the buy side only) and Rho's `refuses_to_buy` from heat 70. `data/world/schedules.yaml`: a `rain` -> `acid_rain` -> `storm` event chain (0.20, 0.35, 0.40 a day at T2; 0.30, 0.50, 0.60 since T9's weather lever). `data/world/locations.yaml`: the four half-hour roads (eight rows) are `minutes: 30` instead of `hours: 0.5`.

### Measured

- **The crossing measured (v0.28.0 T9, its fix round 1 and T9b, spec §10).** `scripts/simulate_crossing.py` (`scripts/simulate.py --game neon-city`) plays the story over seeds 0-39, cap 600 turns, twelve policies; the root CHANGELOG has every table. One lever is kept: `data/world/schedules.yaml`'s weather, rain 0.20 -> 0.30, acid rain 0.35 -> 0.50, storm 0.40 -> 0.60 a day (at least one storm in 54.4% of runs, from 22.7%). Every ending's policy reaches its own ending (the eight pens and the lift in 40 of 40 runs, the fail-forward in 31), all nine endings are reached, every path policy stands at the lift by day 21, and the labour ladders take the days §4.6 counts. Missed and deferred, never widened: the fail-forward policy's other endings (20%), the drifter's fail-forward (57.5%, the backstop 27.5%), days and turns at the lock (the paths end on days 6-13), the storm wait (median 24.2 h, 0.2 h over a day), heat (no drifter day ends at Hunted, though 2 of 40 drifter runs touch heat 70 within a day; `hunted` reaches Hunted in 12.5% of runs), Collections (no drifter's purse falls to it) and card coverage (55 of 57). Re-measured in T9b once the roads bit (above): the person-keyed wait median came into band (6.0 h), the fail-forward policy reaches its own in 31 runs, and `K1`, `K2`, `X3` and `Z0` are dealt; T9b re-screened lever 3 (the tier rows' weights doubled; the critical path's heat doubled) and reverted both. Three more levers were screened in T9 (the pens' gates, the offers, the critical path's heat) and each reverted.

### Tests

- **Every ending through its door, from a new game (v0.28.0 T8, spec §12).** `tests/neon_walks.py` plays the story as a runner does (cards answered, roads walked, rests, a shift a day at a posting, the kit's spoofs, the paper's Settle) and reaches all nine endings at their twelve doors: the seven pens on `C9`, `L1`'s walk away, and the fail-forward at the pen with nothing open, at Mira's closed counter (two Debts broken), on the third knockout (two hunger deaths, then the driver's) and by the backstop on day 29. Each of the 29 gate clauses a walk can leave alone unmet has a walk that does (`tests/test_finales.py` `UNEARNED_DOORS`); the six that cannot (`crew_kept` three times and `crew_squared`: no crew thread has a due day or a cutter; `bunker`: `O6` deals only inside, at heat 40 or under; `crossed`: the hall is reached only from the lift) are `UNFAILABLE`, each with its reason. The v0.27.0 saves' outcomes under v0.28.0 are pinned per fixture (`tests/test_neon_city_saves.py`).

## [0.24.0] — 2026-10-27

### Added

- Data and glitch sound palette (v0.24.0 T10, spec 9.4): the story declares `paths.sounds` (`games/neon-city/data/sounds/sounds.yaml`), reusing the engine's CC0 Kenney files by `engine:` with a synthesised fallback for each; the palette is in the README's Sounds table. The hex mark and the Stage fire the cues in `ui/src/stories/neon-city/`.

## [0.21.0] — 2026-10-07

### Changed

- The contact strip's approach buttons are `aria-disabled` while a turn runs
  or the connection is down (they read core's `controlsOff`), not
  `disabled`, so a focused one keeps focus; one not offered this turn takes
  the same dimmed look (it kept the live colour before).
- The contact strip's approach buttons now resolve through their intent:
  each presses the narrator's choice that carries it, so the engine takes the
  approach before the turn is narrated (it used to send the approach's words
  as typed text, which resolved nothing). An approach not offered this turn
  says so and cannot be pressed, and only the choices the buttons press are
  hidden: any other choice stays on screen. The strip's look is otherwise
  unchanged.
- Rolls are now shown: core's roll card (v0.21.0) draws each check's roll
  in the top-right corner of the scene and the log, never over the choices
  or the compose box, for six seconds or until the next turn -- skill, die,
  modifiers (with the dice-breakdown preference), total against the bar and
  the degree.
- The negotiation panel is an engine panel in the shelf now, bounded with
  the rest of the current move (`--shelf-max`) instead of growing the main
  column; its heading is an `<h2>` and its toggle a 44px target.
- Its plugin declares `ownsPanels: ["encounter"]`: its stage draws the
  encounter's approaches, so core's encounter panel stands down.

### Fixed

- The plate's caption names the place, not its id, and the empty left
  column is gone at desktop widths (v0.21.0 final fix wave).
- The title screen's archetypes (Runner, Ex-Corpo, Wirehead) no longer run
  off the card at 1366x768: core lets their descriptions wrap, and the
  theme widens the start card to 800px on a short window at least 1000px
  wide, so each takes two lines and "Take the shard" stays on screen.
- The paper's comment no longer says the engine renegotiates or cuts a
  thread from it: its buttons send typed text, which runs no skill. Recorded
  as NOT WIRED (docs/GOVERNANCE.md); the intent path is the v0.25.0
  overhaul's.

- Two activities named their own person, and v0.21.0's people strip shows
  an unmet person's activity: Frankie DeLuca's daytime one at Club Noir
  ("gone up to wherever Frankie goes") now reads "gone up to wherever he
  goes by day", and Rho's absence from the Velvet Pit ("nobody saw Rho
  leave") reads "nobody saw them leave".
  `tests/test_activity_names_nobody.py` holds every story to it.

## [0.20.0] — 2026-10-06

- `saves:` removed from `game.yaml`; the engine owns where saves go (`storage.root`, v0.20.0), and runs still land in `data/saves/neon-city/`. No content change.

## [0.16.0] — 2026-09-27

### Fixed

- **A run opens on this story's own first arc**, `the_file` (`default:
  true` in `data/quests/arcs.yaml`), not on the flagship's `quiet_life`,
  which the journal carried for the whole run before (an engine fix,
  `quests.seed_default_arcs`; root CHANGELOG). A save from before still
  loads, and its journal lists only this story's arcs.

## [0.15.1] — 2026-09-26

### Added

- **This CHANGELOG**, linked from the story's README.

### Removed

- `BIBLE.md` §8 "SAFETY & RATING", with its suggested rating ceiling: a
  leftover of the layer removed in 0.3.0 (AGENTS.md rule 12, owner's
  decision). It was the last numbered section, so nothing is renumbered.
- **The negative-prompt keyword list** (owner's decision): `style.negative`
  in `data/art/subjects.yaml`, and every `NEGATIVE:` line of the regenerated
  `data/art/MISSING-PLATES.md`. The art prompts are positive-only.

### Changed

- **README audit.** It now names the story's three agents and its pipeline,
  its `death.yaml`, `survival.yaml` and lore corpus, and says where the six
  ending classes and the 75-subject art brief live.

## [0.15.0] — 2026-09-26

### Changed

- **The README said the story wore the Garden's skin.** It has drawn with its
  own plugin (`ui.plugin: neon-city`) since before 0.4.0; the README says so
  now.

## [0.13.0] — 2026-09-25

### Fixed

- `data/art/MISSING-PLATES.md` printed a sizes table of 1280x720 under a
  sentence saying it was read from `formats:`, where this story declares
  1344x768. It is regenerated from the generator's own plan, so the brief and
  `generate_art.py --game neon-city` list the same plates, at the story's
  size and at the same paths.

## [0.9.0] — 2026-09-23

### Fixed

- **A critical success could never be rolled.** `data/rules/skills.yaml`
  kept the graph template's `crit_success` margin of 10; a `standard` DC 13
  then needs a 23, and the best build here makes 22 on a natural 20. The
  margin is 6, the flagship's number, and a test now fails any story whose
  degree band no shipped build can reach.

## [0.8.0] — 2026-09-23

### Changed

- **Money reads in credits.** `data/tables/trade.yaml` declares
  `currency_format: "₵{n}"`, so receipts and quotes match the plugin's gold
  mono prices instead of the engine's "g".

### Fixed

- **Nobody was ever present.** Presence came only from procgen, which this
  story does not run, so the narrator was told nobody was in the room while
  the buy intent offered a present vendor's stock. Presence now comes from the
  schedules (an engine fix).

## [0.5.1] — 2026-09-20

### Fixed

- `game.yaml`'s `governance.directives` no longer names an interceptor
  removed in 0.3.0, which logged an "Unknown interceptor" warning on every
  governance build.

## [0.5.0] — 2026-09-20

### Changed

- **The timestamp and Collections reach the narrator.** An engine change
  makes the story's clocks (`timestamp`, `debt`) and its sealed threads part
  of the GM prompt; before, the narrator was never told either.

## [0.4.0] — 2026-09-20

### Changed

- **`NO FEED` where a plate is missing.** The story ships no plates, and the
  plugin's stage now draws the canon's dead screen instead of a gap.
- Onboarding is remembered per story, so meeting the flagship no longer
  counts as having met this story.
