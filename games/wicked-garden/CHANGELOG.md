# Changelog — The Wicked Garden

What changed in **The Wicked Garden**'s own content: everything under
`games/wicked-garden/`, plus the story-specific pieces that live elsewhere
(its UI plugin in `ui/src/stories/wicked-garden/`). Engine changes, and each
release as a whole, are in the [root CHANGELOG](../../CHANGELOG.md). Version
numbers are the repo's releases, and a release is listed here only if it
changed this story. The root file is authoritative from 0.4.0; for anything
earlier, `git log -- games/wicked-garden` is the authority.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [Unreleased]

## [0.28.0] — 2026-12-05

### Changed

- **`m` opens the mirror pool, and the map has no key here (v0.28.0 T11a fix round 1).** The mirror overlay declares `m`, and core's map used to take it from the mirror (last declared won, so the mirror's shortcut was dead). Core now builds a map or clue-board entry with no key when a story's overlay claims it (`ui/src/core/overlayKeys.js`): `m` opens the mirror, and the map is opened from the footer button. The Menu's keymap and the map's footer title no longer advertise `M`.

- `data/rules/threads.yaml`: `hospitality_dawn`'s break is written as favour -17, the value the bounder has always applied to its -20 (favour 0-100, a sixth); found by V1 (v0.28.0 T3), which reports an authored effect the bounder clamps. No run moves: every save and every v0.27.0 measurement already carries -17.

## [0.27.0] — 2026-12-01

### Added

- **The people strip, the ending's plate, the night's line and the doors' grounds (v0.27.0 T12, spec §8.2-§8.5).** `game.yaml` declares `ui: {plugin: wicked-garden, panels: [people, negotiation, rolls]}`: the engine's people strip shows who stands here (the Gate's knight, the Pools' fae) beside the plugin's own Sophia portrait, with the agents' argument and the roll card. `EpilogueCard.jsx` draws the plate the `gallery` art kind resolves from the epilogue's `gallery_key` above the two cards, falling back to the frame's own wash when the pack has none, and never prints the key. A turn whose `resolve_scene_card` receipt carries a `night` (read from the turn's `tool_receipts`; the plugin's slice keeps it until the next turn) shows "The Garden goes dark; ten days pass at home." under the log, never a number (core has no log-line hook, so the plugin's `Toast` slot portals it into core's `.think-area`, the track between the log and the choices; on the stage it would hide with the plate on a short screen). `grounds.js` is the plugin's table of ending id to ground ("the Gate of Briars"); the mirror pool names the ground of an unlocked ending ("It is taken at ...") from it, and `tests/test_wicked_garden_doors.py` reads the table as text and holds it equal to the door decks' places and the locations' names. `ui/tests/wicked-garden-ending.test.jsx`; the layout check probes the court, contracts and mirror overlays on the `deck` and `play` runs at the four sizes; `dist` rebuilt.

### Changed

- The manifest `version` moves 0.1.0 -> 0.2.0 (v0.27.0 T17, golden sanction S29): the story's content moved. The 31-plate art pack and live play with a model were deferred by the owner on 2026-12-01.

- **The contracts overlay and the mirror pool press intents (v0.27.0 T11, spec §7).** `ContractsOverlay.jsx` reads `GET /api/intents/overlay` (core's `useOverlayIntents`) and each scroll draws **Settle** (`discharge`), one **Renegotiate** per variant the server lists (`thread_id/variant_id`, with its label) and one **Cut** per severance the thread admits (`thread_id/cutter`; the mirror-glass knife says it is spent in the cutting), each handed to `onAct` as `{action, target, label}`; a new **On offer** section lists the `bargain` rows to **Strike**. A move the server does not list is drawn disabled with its reason, and while a card owns the turn every one is held, with the engine's refusal sentence on the screen. "Accept" and the typed sentences are gone (a typed line declared no intent, so the prose could tell of a cut the save never made); `ContractScroll.jsx` takes `moves` and `onPress` and no longer picks a clause. `GalleryOverlay.jsx` presses `{action: "swear", target}` for a listed ending, and keeps Swear pressable while a card owns the turn (the engine lets it through); an unlisted ending shows its lock reason, "Already sworn.", or that the water will not take an oath yet (before `mirror_shown`). Looking stays local. Tests: `ui/tests/wicked-garden-overlays.test.jsx`. While a turn runs or before the list answers a held move says "Waiting for the turn to finish." and not a guess at why; when only the fail-forward can be sworn the mirror says nothing can be sworn toward now; a Renegotiate button shows the variant's label only, because the route sends no terms (docs/GOVERNANCE.md). `tests/test_wicked_garden_overlay_copy.py` holds the held sentence equal to the engine's.

- **Measured, and one clock wind moved (v0.27.0 T10 and its fix round 1, spec §10).** `scripts/simulate_garden.py` (the doors harness; `scripts/simulate.py --game wicked-garden` runs it) plays the story over seeds 0-39 with one policy per ending, preferring the writers of its ending's clauses and answering everything else uniformly, and a uniform `drifter`. `day7_toll`'s `the_clocks_advance` winds `ashen_pressure` alone, no longer `briar_hunger` (spec §10.3 lever 7; its INTENT and text say "the winter road, by one"): the drifter's `briar_hunger` was full in 42.5% of runs (band 10-40%) and is 22.5%, and no policy's run changed. Levers 1 (the narrow gates by 5) and 2 (`F2b`'s E2b favour) moved no run of 960 and were reverted; `F2`'s `hard` check plays as `standard` already (the story ships no `skills.yaml`), so moving it changes nothing; two `sophia_break` winds +1 to +2 moved nothing and were reverted. Before the kept lever and after (the root CHANGELOG has the levers and the carried items):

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

Missed and deferred by data (CLAUDE.md): the drifter's fail-forward share (the cause is the door's offer: on every door with nothing open, "let it have you" stands beside "not yet"), `sophia_break` in drifter runs, the turns to a lock, and the knife's cut.

- **Counterfactual echoes, opted in (v0.27.0 T8, spec §5.7).** `epilogue_index.yaml` gains v0.26.0's `counterfactuals:` block (`horizon_days: 1`, `max_alternatives: 2`, `max_shown: 2`) with templates for the `ending_closer`, `ending_further` and `thread` signals only, in the story's words ("Had you chosen “X” instead, the door called “E” would have stood nearer by day N."), and `counterfactuals` joins `render_order` after `echoes`. Open endings only: a locked door or the fail-forward is never named. A fork deals no card, so only a choice's own beat can show; T10 reports how many runs keep a line, and the block is removed if the answer is none. `tests/test_counterfactuals.py`: the Garden leaves `test_an_epilogue_with_no_block_has_no_key` and a Garden case joins the opted-in tests.
- **The other five doors, four court visits, and the prompt's two lines (v0.27.0 T7, spec §3.4, §4.2, §5.5).** Five more grounds, each as T6's (one repeatable `draw: 0`, `priority: 1` deck dealt on arrival once the finale is played, one menu card, each ending beat `when: { ending: { eligible: <id> } }` plus `npc_here` for a person's, `[ending_lock <id>, ending_module]`, E4e's `let_it_have_you` only while none of the ground's endings is open, and `not_yet`): `the_deep` (`R1_the_roots`: E4b `rooted` and E5c `the_gardens_mouth`, both with Mother Briar there), `the_spindle` (`W1_the_held_moths`: E6a `winter_consort` with Ashen Vale there, E4c `winter_kill`), `the_pools` (`M1_the_black_water`: E6b `the_mirrored_legion` with Lior there), `the_glade` (`B1_the_long_table`: E4a `grief_feast`, E4d `the_feast_table`) and `the_ledger` (`L1_the_counter`: E6d `true_debt`); every ending now has a door. The three person-bound cards give their person's hours (Mother Briar in the Deep from morning to evening, Ashen Vale at the Spindle in the late morning, Lior at the water from the small hours to the evening, and each at every hour on the two days after the last day) and say that outside them the person is not here; every new ending beat says the choice ends the story. Four court visits (repeatable, `draw: 0`, `priority: 1`, so one is dealt ahead of a due chapter on the morning the night leaves), each one required menu card with no card-level `when:`, its deck's `when:` holding the place, the window, the person (`npc_here`), the card's own gates and the until-flag, so a visit whose person is away is not due and spends no deal: `the_night_market` (`V1_the_ledger`, after day 2, knowledge 30: `buy_on_credit` writes `market_true_debt` with the day-7 pool beat's own effects; `read_and_leave`, `not_yet`), `the_aviary` (`V2_her_letter`, after day 3, Mara Quill there, `gift_refused` and `looked_home_d1`: `agree_to_it` writes `mara_pact`; `refuse_her`), `lior_at_the_water` (`V3_the_price_of_looking`, after day 2 until day 8, Lior there: `pay_a_memory` writes `met_lior`, knowledge +4; `not_yet`) and `the_gate_watch` (`V4_ask_the_way_home`, after day 2 until day 8, Thornwake there: `ask_it_honestly` writes `met_thornwake`, `law_hospitality` and `law_seat_vs_woman_partial`; `not_yet`). Each declining beat moves nothing, so a visit repeated on every arrival cannot be farmed. `prompts/storyteller.md` gains two lines under WHAT IS TRUE HERE: the eight grounds by name, and "A day ends with a night, and the toll is charged before morning." `tests/test_wicked_garden_scenes.py` (`GROUND_DECKS` eight, `PERSON_DOORS`, `VISIT_DECKS` and the visit tests), `tests/test_forced_and_repeatable_decks.py` (`SHIPPED_REPEATABLE`).
- **The endings at their doors: the Gate, the throne and the soft hours, and the backstop (v0.27.0 T6, spec §4).** The finale no longer picks the ending by a tied score: `day_09_finale` ends at the threshold and locks nothing. Its order is `F0`, `F1`, `F2`, `F2b`, `F5`, `F5b`, `F3`, then the pool; `F1_approach_vector` names eight grounds (`go_to_the_soft_hours` and `go_to_the_market` added, writing nothing; every beat labelled; naming a ground moves nobody); `F2`'s `the_court_rules_on_dual_standing` is offered only after the labyrinth's peer attempt (a beat-level `when: { flag: labyrinth_result_peer_attempt }`; before, its `on_fail` gave E2c's flag to anyone who picked it); `F5_epilogue_dual` is the tenth toll alone (its two text beats gone: the epilogue screen renders the cards); `F3_point_of_no_return` is the threshold omen, one beat, no effect; `F4_ending_module` and `F6_gallery_and_ng_plus` are removed. Four new decks: three grounds, each one repeatable `draw: 0`, `priority: 1` deck dealt on arrival once the finale is played, one menu card whose beats are its endings (each `when: { ending: { eligible: <id> } }`, and `npc_here` where the ending is a person's), E4e's `let_it_have_you` (only while none of that ground's endings is open) and `not_yet`, each ending beat `[ending_lock <id>, ending_module]`: `the_gate_at_dawn` (`G1_the_arch`: E1a `tender_release`, E1b `bargained_exit`, E1c `stolen_exit`, E1d `hollow_victory`, E6c `the_squires_oath` with Thornwake there, E6e `marras_hand` with Mara Quill there), `the_throne` (`T1_the_seat`: E2a `coronation`, E2b `wanderers`, E2c `bittersweet`, E3b `display`, E5a `rule_beside_her`, E5b `rule_alone`) and `the_soft_hours` (`S1_the_soft_hours`: E3a `soft_paradise`, E3c `dreaming`); and the backstop `the_garden_keeps_you` (`priority: 0`, from day 12 after the finale, `K1_the_garden_keeps_you`, E4e). `data/rules/endings.yaml`: every clause of every gate has an `id:` (`<ending>_<what>`; the old bare ids `autonomy`, `a_way_out` and the rest are renamed, and E1a's unmatched `sophia_will_discuss_leave` reason now matches `e1a_her_word`) and a `lock_reasons` sentence; every variant has a `tease:`; E3a, E3b and E3c read `ending_closed_<id>` in `completable:`, so swearing E1a (whose `closes:` writes them) shuts their doors; every Seal beat writes `ending_gallery_unlocked` and `ng_plus_seed_written` (thirteen gained the seed). `day_08_mirrors.yaml`: `mirror_shown` is the last effect of each of D8_03's three beats, and `she_is_at_the_edge_of_the_pool` writes it in a new `on_fail` too, so a pick with its gate false still opens the oath; stale RUNTIME comments rewritten. The canon dictionary gains `mirror_shown`. The Gate's card gives Thornwake's and Mara Quill's hours there (dawn and nightfall, the afternoons, every hour on the two days after the last day) and says that outside them neither is here; F2's `the_vale_claims_his_debt` no longer promises a hijack no door makes, and D8_03's `swear_the_reflection` says the oath is spoken to the mirror (fix round 1). The other five grounds' doors followed in T7. `tests/test_wicked_garden_scenes.py`, `tests/test_finales.py` (the E6e row moved to the Gate; T9 walks it there from a new game), `tests/test_forced_and_repeatable_decks.py` (the walk re-recorded: the backstop is dealt on day 12).
- **The labyrinth in its place, and the world's events (v0.27.0 T5, spec §5.4, §5.6).** Day 5 is three decks that deal in order, each waiting for the one before: `day_05_labyrinth` (`D5_00_entry_bias` and `D5_01_deal_the_interior` only; `draw: 0`; `D5_01`'s beat writes `labyrinth_threshold_crossed`), `thorn_labyrinth` (`when: all: [deck_played_day_05_labyrinth, labyrinth_threshold_crossed]`, so the interior is dealt between `D5_01` and `D5_03` in play, where before nothing dealt it) and the new `day_05_heart` (`when: deck_played_thorn_labyrinth`; `D5_03`..`D5_06`, `day5_toll` and the day's four pool cards, ids kept and text untouched; `draw: 1`; the night, `on_finish: advance_to_hour: 8`). `day_06_roots` deals on `deck_played_day_05_heart`, or on a v0.26.0 save's finished old day 5 (`deck_played_day_05_labyrinth` with no threshold flag, so no toll is paid twice). The flag, never the mortal debt, says the player went in: two Act I beats add mortal days before day 5. The three legacy wall-clock slots, which rolled only on a background tick a turn-based session never runs and so never fired, are declared `events:` (`caravan_arrival` 0.14 a day from day 2 and not once day 7 has been dealt, `tinker_camp` 0.04 a day, `militia_press` 0.06 a day from awareness 25; `goods` and `npc_id` gone, `npc_ids` carries the person), and four fire-once presence events (`the_gate_keeps_its_watch`, `winter_waits_at_the_spindle`, `the_water_holds_still`, `the_deep_comes_up`, each `when: day_08_mirrors played and min_day 10`, two days) hold Thornwake and Mara Quill at the Gate, Ashen Vale at the Spindle, Lior at the Pools and Mother Briar in the Deep on days 10 and 11, at every hour (an event's person is placed and available whatever their routine says). `caravan_arrival` stops at day 7's deal so no caravan is active on day 10 to hold Lior at the Market (plan review I3). `npc_schedules.yaml`'s `event_activities` names the four; the canon dictionary gains `labyrinth_threshold_crossed`. `tests/test_wicked_garden_scenes.py`.
- **The contracts overlay's verbs, and the oath (v0.27.0 T4, spec §4.4, §6.4).** `threads.yaml` declares `overlay_verbs: true`, so the overlay's `bargain`, `discharge`, `renegotiate` and `cut` list this story's bargains (`intel_only` and `service_named` are reachable on a live thread; `refuse` never is), and `endings.yaml` declares `swear_when: { flag: mirror_shown }`, so `swear` lists the eligible endings once the mirror has been looked into. Every way through D8_03 (the Mirror of Endings) sets `mirror_shown` (T6 adds the gated beat's `on_fail`). Every template (and the `service_named`, `costly_gift` and `intel_only` variants, which `threads.transform` does not carry the base's requirement into) declares `discharge_requires`, so Settle appears only at the bargain's own moment: the day's `deck_played_*` flag for the hospitality, the three nights, the service and the briar witness, `ashen_collection_due` for the Vale's errand (fix round 1). The narrator hears an oath, a renegotiation and a cut in words (T14): "swore an oath toward <the ending's label>" with the endings it shuts by label, the old terms and the new, and the cutter by name ("the Mirror-glass Knife") with the terms, never an ending, thread, variant or cutter id; a refused one gives its reason in the same words.

- **A chapter ends with a night; the morning is yours (v0.27.0 T1, spec §6.1).** Each day deck from `day_01_guest` to `day_09_finale` is now dealt after the chapter before it (`when: { flag: deck_played_<previous> }`), not on a day number (`min_day`); `day_00_prologue` keeps `min_day: 0`. Days 0-4 and 6-8 end with `on_finish: { advance_to_hour: 8 }`: when the hand finishes on its own, the clock moves to 08:00 the next day, and that turn deals nothing more, so the player has a turn of their own before the next chapter. `day_05_labyrinth` carries no night (T5 split it: the night belongs to `day_05_heart`), and `day_09_finale` none (it is the last chapter; since T6 it ends at the threshold). The comment above each `when:` and `game.yaml`'s day-advance comment say so.
- **The forced setpieces keep their chapter and show in the same hand (v0.27.0 T2, spec §6.2).** A clock that fills before day 8 or day 9 no longer deals its card alone and loses the chapter: `D8_06b_sophia_unmasked`, `D8_06c_ashen_collects`, `D8_06_briar_threshold` and `F5b_the_empty_rooms` wait for their own day and are dealt in its hand, in their authored places, and that day's deal keeps all their promises, so `day_09_finale` is dealt once and a clock that fills afterwards forces nothing (its flag, rumour and text still land). Because a clock's beat fires only at a walk or a night, never inside a hand, the setpieces read the clock (or the debt) as well as their beat's flag: `D8_06b`'s three beats `any: [sophia_mask_slipped, sophia_break full]` (the third keeps knowledge 40), `D8_06c`'s two `any: [ashen_collection_due, ashen_pressure full over an active Vale thread]`, `F5b`'s `any: [mortal_life_unrecoverable, time_debt_mortal_days 100]`. Each card's CONSTRAINT text and `data/rules/clocks.yaml`'s comments say so.
- **The bargains, wired (v0.27.0 T3, spec §5.3).** The cards seal what they promise, through the engine's new `thread` effect. P4's `enter_as_guest` seals `hospitality_dawn` and `bargain_at_the_threshold` seals `three_nights_or_truths`; D1_05's `accept_the_gift` hands over the Collar of Soft Thorns and seals the gift auto-thread (`obligation_gift`), `extract_a_costly_gift` seals the `costly_gift` renegotiation (on its fail-forward, the Thorn Ring with the auto-thread), `renegotiate` seals `service_named` (knowledge 25, refused in the receipt otherwise) and `refuse_cleanly_aftermath` seals `refuse` (no contract); D4_05's `outcome_take_the_passport` seals `ashen_service_owed`; D6_06's `feed_her_ambition` seals `briar_witness`. Every beat stays within four effects: the value a thread's own `on_seal` now pays left the beat. Three new required sequence cards, each first in its chapter, keep the bargains that fall due inside a run: `D1_00_dawn_keeps_its_word` (discharges `hospitality_dawn`), `D3_00_three_nights_kept` (`three_nights_or_truths`) and `D4_00_the_service_rendered` (the named service, read by the flag `service_named_owed` plus a live `obligation_gift`, because a renegotiated thread keeps its base template id); without the thread each resolves quietly. `data/rules/threads.yaml`: `three_nights_or_truths` and `briar_witness` declared (first values); a `requires:` on each card-sealed template reading its card's moment, so the narrator's `bargain` verb cannot strike it first; `obligation_gift.on_seal` favour +14 (was +6), `costly_gift.on_seal` knowledge +8, favour +12 and clears `service_named_owed` (was favour -2), `service_named.on_seal` adds `service_named_owed`, `refuse.on_seal` autonomy +8 (was autonomy +6, favour -8). `D8_04`'s `shatter_it_with_the_knife` cuts no thread, by ruling, and its text now says so (it cuts a reflection, not a promise, and the knife is kept); the knife cuts from the contracts overlay (T4). A refused seal (D1_05's `renegotiate` under knowledge 25) is told to the narrator as a REFUSED line. The canon dictionary gains `service_named_owed` and a note on which templates are declared. Every path's values, before and after (spec §10.4; first values, measured in T10):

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

- **Not walked by the deck walker any more**: `scripts/simulate_decks.py --game wicked-garden` exits 2 and points at `scripts/simulate_garden.py` (T10; `scripts/simulate.py --game wicked-garden` runs that harness): `deck.draw` cannot pass a chapter gated on a played flag. Its two simulate goldens (`tests/fixtures/simulate/garden.json`, `garden.txt`) and `tests/test_simulate_decks.py`'s Garden ratchet (`SHIPPED_DECK_ALLOWANCES`, 12 unreachable endings and 10 orphan cards at 8 runs) are gone with it.

- **An equal wears no collar (v0.27.0 T9 fix rounds 1 and 2, the controller's rulings).** E2's completable clause `e2_no_collar` (`data/rules/endings.yaml`) reads the gift itself, `none: [{has_item: collar_soft_thorns}, {has_item: thorn_ring}]`, where it read a live thread tagged `Body` that no bargain carried, so it could never fail. The clause is "you wear the collar": a collar kept after its bond is discharged or broken is still worn (the Garden's gift leaves its mark), a renegotiated bond keeps it bound, and only a cut takes it off; its lock reason now says so: "You still wear her gift, and an equal wears no collar. Only a blade of mirror-glass takes it off." `obligation_gift` is tagged `[Service, Body]` (`data/rules/threads.yaml`; true of it, read by nothing now). Asking the gift's price on day 1 (`extract_a_costly_gift`'s pass) gives a petal, not a collar. Every ending is still reached card-only on seeds 1-20. The ruling is in docs/GOVERNANCE.md.

### Tests

- **Every ending through its door, from a new game (v0.27.0 T9, spec §12).** `tests/garden_doors.py` plays the story as a player does (cards answered, one road step or overlay press each morning, the road to the ground after the finale) and reaches all 23 endings at their doors, E4e also by the backstop on day 12; each of 64 gate clauses has a walk that leaves it alone unmet at its door (`tests/test_finales.py`). Six clauses no such walk can leave alone unmet are known gaps (README). `tests/test_wicked_garden_doors.py` holds spec §12.2 (the calendar, the doors, the deal order, the oath, the labyrinth, the visits); `tests/test_wicked_garden_saves.py` what each v0.26.0 save does next.

## [0.24.0] — 2026-10-27

### Added

- Glints and paper sound palette (v0.24.0 T10, spec 9.3): the story declares `paths.sounds` (`games/wicked-garden/data/sounds/sounds.yaml`), reusing the engine's CC0 Kenney files by `engine:` with a synthesised fallback for each; the palette is in the README's Sounds table. The Toast slot fires the omen cue in `ui/src/stories/wicked-garden/index.jsx`.

## [0.21.0] — 2026-10-07

### Changed

- Rolls are now shown: core's roll card (v0.21.0) draws each check's roll
  in the top-right corner of the scene and the log (never over the choices
  or the compose box), beside the omen sting, for six seconds or until the
  next turn -- skill, die,
  modifiers (with the dice-breakdown preference), total against the bar and
  the degree.
- The negotiation panel is an engine panel in the shelf now, bounded with
  the rest of the current move (`--shelf-max`) instead of growing the main
  column; its heading is an `<h2>` and its toggle a 44px target.

### Fixed

- 44 menu beats carry a `label:`, the player's words for the choice: their
  text holds author notes the narrator reads ("Sets `resisted_call`, which
  is the only thing on this day..."), and the resumed card's chips and the
  hint under every card chip showed them (v0.21.0 final fix wave). The
  narrator's text is unchanged.
- A dealt card's header reads "Card 3 of 10 · <the card's title>", not the
  deck id ("day 00 prologue"); the plate's caption names the place ("The
  Gate of Briars"), not its id; an epilogue echo is shown under the
  speaker's name, and the epilogue's accessible name is its title.
- A resumed run's recap no longer repeats the line printed under it.

## [0.20.0] — 2026-10-06

- `saves:` removed from `game.yaml`; the engine owns where saves go (`storage.root`, v0.20.0), and runs still land in `data/saves/wicked-garden/`. No content change.

## [0.17.0] — 2026-09-28

### Fixed

- **Twenty cards and one beat reach the narrator whole** (v0.17; the
  engine's authored-text cap, root CHANGELOG). Card and beat text past 600
  characters had been cut off, unseen, before the narrator read it: in
  `day_01_guest` (`D1_05_gift_of_soft_thorns`), `day_02_laws`
  (`D2_T_thornwake`), `day_03_heat` (`D3_05_ashen_vale`), `day_04_ashen`
  (`D4_02`, `D4_05`, `D4_06`), `day_06_roots` (`D6_03`, `D6_06`, `D6_07`,
  `D6_08`), `day_07_reckoning` (`D7_01`, `D7_02`, `D7_06`),
  `day_08_mirrors` (`D8_03`, `D8_05`, `D8_06b`, `D8_06c`, and
  `D8_07_night_before`'s `the_asking_night` beat, 1097 characters) and
  `day_09_finale` (`F2b`, `F4`, `F5b`). The authored text was always
  there, but the engine now keeps authored text up to 1500 characters, so
  **what the narrator reads changes**: each of these cards' tails now
  reaches the prose. Among them, the "fires only where ... on every other
  run this card deals and stays silent" constraints of `D8_06b`, `D8_06c`
  and `F5b`, and several MENU lines.
- **Author's notes moved out of the narrator's text, into YAML comments**
  (v0.17 final review). Lifting the cap would also have handed the narrator
  notes written for the author or the engine, so they now sit as comments
  beside their card or beat, intact, where the loader never reads them:
  every `RUNTIME:` line (`D8_03` and its `swear_the_reflection`,
  `shatter_it_with_the_knife`, `D8_06c`, `the_gallery_opens`, `F0`, `F3`,
  `F4`, `F5`), the two "NOTE: the design..." lines (`enter_as_claimed`,
  `accept_the_gift`), `the_asking_night`'s design notes (why it is not on
  the war table; its two doors), `F2b`'s note that it runs before F3, and
  every instruction to open, discharge or break a thread "through the
  thread tool" (`D1_05` and its `renegotiate`, `bargain_at_the_threshold`,
  `D4_05`, `D6_06`, `answer_the_vale`, `D8_06c`,
  `the_vale_claims_his_debt`, and `E1b_act` in `rules/endings.yaml`) --
  those told the narrator to act, which AGENTS.md rule 1 forbids; the
  comments now say what is true, that the player's `bargain` and
  `discharge` verbs move a thread and no card does -- and, per AGENTS.md
  rule 9, which of the mechanisms those notes described are NOT WIRED (the
  renegotiations, the knife's cut, the gift auto-thread, and the undeclared
  `briar_witness` and `three_nights_or_truths`; docs/GOVERNANCE.md). Where a
  line mixed a note with a direction to the prose, the direction stays
  (`D1_05`'s throat-garland rename, `D4_05`'s "every price is collectable",
  `F3`'s "the finale should know that even though it must not say so",
  which went back into its text); `D5_01` no longer tells the narrator to
  deal `thorn_labyrinth`, which the director deals by itself. No id,
  gate, effect or number changed, and the deck-walk digests did not move.

## [0.15.1] — 2026-09-26

### Added

- **This CHANGELOG and a README** (`games/wicked-garden/README.md`) for the
  story, which had neither.

### Changed

- **`data/scenes/README.md`'s gap list is current.** It names the endings the
  deck walker never reaches (measured 2026-09-26: 7 of 23 in 1000 runs, 9 in
  200; no orphan cards) and `day_09_finale` being dealt twice, and no longer
  points at a `data/rules/decks/` directory that is gone.

### Removed

- From `data/README.md`: a paragraph, and a clause in the art section,
  describing a manifest setting and a Settings-screen control that do not
  exist; the layer they belonged to was removed in 0.3.0 (AGENTS.md rule 12).
  Also a sentence about a "Brass Coast" story that this repo has never
  shipped.
- **The rest of that layer's leftovers** (AGENTS.md rule 12, owner's
  decision). Rating tokens and references to a fade control, limits and a
  manifest ceiling are gone from the card and beat text of days 0, 1, 2, 3, 4,
  5, 6, 8 and 9 (text the narrator reads), and so are the bare "Suggestive"
  register labels there (days 3 and 4); likewise from the E3a ending beats in
  `data/rules/endings.yaml`, and from the comments in `epilogue_cards.yaml`,
  `data/art/manifest.yaml`, `data/art/subjects.yaml` and `agents.yaml` (which
  also named an engine "safety" negotiation rule that does not exist). The
  canon `state-dictionary.json` loses the boundaries, intensity, fade and
  aftercare fields and the rows that read or ranked them. No id, flag, gate or
  number changed.
- **The negative-prompt keyword lists** (owner's decision): `style.negative`
  and `style.variants.mortal.negative` in `data/art/subjects.yaml`, and every
  `NEGATIVE:` line of the regenerated `data/art/MISSING-PLATES.md`. The art
  prompts are positive-only; every figure is still stated as an adult in the
  positive prompt, and `data/README.md` now says so.

## [0.13.0] — 2026-09-25

### Fixed

- **Sophia's generated portrait was shared with Dev Story's.** Both stories
  have a `sophia` portrait, and the generated-art disk cache was keyed without
  the story, so one cached image served both. The cache key now includes the
  story.
- `data/art/MISSING-PLATES.md` was regenerated from the same plan the art
  generator uses, so the brief and `generate_art.py --game wicked-garden`
  list the same plates at the same paths. It lists the same subjects as
  before.

### Notes

- The engine's new repeatable decks change nothing here: a fixed 40-turn
  director walk of this story, recorded before the change, replays to the
  same hands and played flags.

## [0.8.1] — 2026-09-23

### Changed

- Rule citations in `data/items/garden.yaml` and `data/scenes/README.md`
  point at `AGENTS.md`, where the rules now live.

## [0.8.0] — 2026-09-23

### Fixed

- **The cast had no names.** The eight rows in
  `data/world/npc_schedules.yaml` carried neither `name` nor `role`, so
  presence rendered `ashen_vale: ashen_vale (visitor)` and the story's own
  `role_defaults` for `bloomkin` and `court` never matched a row. Every row
  is named now, and a guard fails any shipped story with a nameless scheduled
  person.
- **Nobody was ever present.** Presence came only from procgen, which this
  story does not run, so the narrator read "PEOPLE HERE: (world not yet
  generated)". Presence now comes from the schedules (an engine fix).

## [0.6.2] — 2026-09-20

### Fixed

- **Sophia's painted portrait was never shown.** The companion's picture was
  resolved from the flagship Assistant's `form` (defaulting to `"cat"`), so
  the Garden drew its fallback wash over an unshown `portraits/sophia.jpg`.
  It is resolved from the roster's declared character now, on the opening and
  resume frames too.
- **Choices that echoed their intent ids** (`follow_the_scent`,
  `name_it_aloud`, measured live on a 3B model) are relabelled from the
  author's beat text.

### Notes

- 19 scene plates serve. `mortal_threshold`, the entry location and home of
  the ten-card prologue, has no plate on purpose, so a new player sees no
  scene art until the prologue ends.

## [0.6.1] — 2026-09-20

### Fixed

- **The Garden negotiated with one agent instead of two** on any model that
  exposes no reasoning setting: the request was refused, the planner logged
  "No plan", and the turn went on without Sophia. Verified live afterwards:
  both `gm` and `sophia` plan, and the turn negotiates with two agents.

## [0.6.0] — 2026-09-20

### Fixed

- **Every image in the Garden was invisible.** The plugin's stage plate and
  Sophia's portrait rendered `paint__img` with no way to raise its opacity,
  so the art loaded and never appeared (`ui/src/stories/wicked-garden/`).
  A client test now fails on any such image in any plugin.

## [0.5.1] — 2026-09-20

### Fixed

- `game.yaml`'s `governance.directives` no longer names an interceptor
  removed in 0.3.0, which logged an "Unknown interceptor" warning on every
  governance build.

## [0.5.0] — 2026-09-20

### Changed

- **The story's clocks and contracts reach the narrator.** An engine change
  makes the authored clock `label:`s (for example "The roots are counting")
  and the sealed threads in `data/rules/threads.yaml` part of the GM prompt;
  before, neither had ever been read into it.
