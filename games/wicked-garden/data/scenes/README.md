# The Wicked Garden — day chapters

Ten days, `day_00_prologue.yaml` … `day_09_finale.yaml` (day 5 in two files),
the labyrinth's interior, and since v0.27.0 the doors at the eight grounds
(`the_gate_at_dawn.yaml`, `the_throne.yaml`, `the_soft_hours.yaml`, T6;
`the_deep.yaml`, `the_spindle.yaml`, `the_pools.yaml`, `the_glade.yaml`,
`the_ledger.yaml`, T7), the backstop (`the_garden_keeps_you.yaml`) and four
court visits (`the_night_market.yaml`, `the_aviary.yaml`,
`lior_at_the_water.yaml`, `the_gate_watch.yaml`, T7): small repeatable
`priority: 1` decks, each a second writer of a flag an ending reads
(`market_true_debt`, `mara_pact`, `met_lior`, `met_thornwake`), dealt on
arrival before the finale while their person is there. A visit's one card
carries no `when:` (a required card is dealt whatever its own says), so its
deck's `when:` holds the place, the window, the person and the card's gates.
They are the **ribcage** `Design_files/Wicked-Garden/docs/design/scenes/README.md:3`
asks for: authored bone, improvised flesh. Nothing here is dialogue. Sophia is
an agent with her own voice file and the day scripts tell her what the scene
*asks* of her, never what she says.

Source of truth, in order: `Design_files/Wicked-Garden/docs/design/scenes/DAY-*.md`
for the beats, `Design_files/Wicked-Garden/docs/design/agents/state-dictionary.json`
for every id, `games/wicked-garden/state.yaml` for every value and clock.

---

## The shape is a deck

Every file is a **deck** in the exact grammar `engine/content/deck.py` already
parses, the same one the labyrinth's `thorn_labyrinth.yaml`, beside them, is written in.
There is no second format and no new loader:

| Key | Meaning |
|-----|---------|
| `id` | Must equal the filename stem. `load_deck` resolves by stem. |
| `draw` | How many **pool** cards the day deals on top of its spine. |
| `cards[].required` | The spine. Dealt in authored order, always, and does not consume a draw slot. |
| `cards[].when` | Pool-card eligibility, in the shared predicate grammar. |
| `cards[].beats[].gate` | A hard threshold (`when:`) and/or a seeded check (`check:`). |
| `cards[].beats[].band` | `favor: +5..12` — engine owns the range, the agent picks inside it. |

A beat that declares neither is a **text beat**: narration, which
`resolve_beat` treats as a pass with no effects. That is a legal and common
thing for a beat to be here, because a lot of a day is atmosphere with a
declared intent and no arithmetic.

### `tags:` carries the resolution contract

`Card.to_dict()` publishes `tags`, so this is the one piece of authored
structure beyond gate/band that actually reaches the narrator. Every card
carries exactly one of:

- **`menu`** — the beats are *alternatives*. The runtime resolves **exactly
  one**, the one the player chose. Calling `resolve_card` on a menu card would
  apply every branch of a decision at once.
- **`sequence`** — the beats are *steps*. Resolve in authored order;
  `resolve_card` is correct.

Other tags are descriptive (`setpiece`, `toll`, `night`, `intimate`, `sophia`,
`gm`) and carry no mechanics.

### Numbers are bounded before you read them

`engine/challenges/spec.py` derives a per-scene ceiling from each value's own
scale, and `deck.py` applies it to every band and every gate branch. For this
story that is:

| Value | Ceiling per beat |
|-------|------------------|
| `favor` `autonomy` `corruption` `knowledge` `desire` | ±17 |
| `equality_seed` | ±2 |
| `ashen_route` `labyrinth_lost`, all four clocks | ±1 |
| `time_debt_mortal_days` | ±10 |

Also: **four effects per outcome branch, maximum** (`spec.MAX_EFFECTS`), and a
flag counts as one. Several design beats list five or six deltas; where that
happened the beat keeps the four that carry its meaning and the rest moved to a
neighbouring beat or were dropped, with a comment saying which.

`ashen_route` is the one that changes how content is written: its ceiling is 1,
so the route cannot jump 0 → 2 in a single beat. It climbs one step per day —
Day 3 hears the offer (1, *aware*), Day 4 bargains (2, *bargained*), Day 5 goes
north (3, *deep winter*) — which is exactly the ladder the state dictionary
describes. That is a happy accident, not a workaround.

---

## Enums are spelled as flags

The state dictionary files `entry_mode`, `labyrinth_result`, `act2_compass`,
`day7_sophia_terms` and `lior_memory_price` as enums, and the engine has a
`track` effect kind and a `track` predicate for exactly that. **A deck beat
cannot write one.** `spec.ALLOWED_EFFECT_TYPES` deliberately excludes `track`
("an ending intent set by a dice table is not a scene, it is a hijack"), so a
`{type: track}` inside a gate branch is dropped before it reaches the
dispatcher.

So the days spell an enum as one flag per value, `<enum>_<value>` —
`entry_mode_guest`, `act2_compass_love_and_door`,
`labyrinth_result_peer_attempt`. `thorn_labyrinth.yaml` already did this and
this follows it rather than inventing a second convention.

**One exception.** `day7_sophia_terms = will_discuss_leave` is written as
`sophia_will_discuss_leave`, because E1a's gate in `data/rules/endings.yaml`
already reads that name and the existing gates are not being changed. The other
four values of that enum use the ordinary `day7_sophia_terms_*` spelling.

`ending_intent` is **not** written by a card. It is the mirror overlay's
`swear` verb (v0.27.0 E4), open once `mirror_shown` holds (every way through
Day 8's mirror card writes it), which runs `endings.set_intent`: it refuses an
ineligible id — the honesty rule Day 8 exists to enforce — and writes the
ending's `closes:` as `ending_closed_*` flags, which E3a-E3c read. An ending is
locked only at its **door**: a beat of a door card at its ground, `{type:
ending_lock, ending: <id>}` then `{type: ending_module}`, offered only while
`{ending: {eligible: <id>}}` holds (v0.27.0 T6, below).

---

## Wiring

Every item in this list was unwired when these files were authored. All of
them are wired now, and they are recorded here rather than deleted because each
was a different way for authored content to be invisible.

1. **This directory is what `paths.decks` names.** It briefly was not:
   `game.yaml` pointed at `data/rules/decks`, so these ten files parsed,
   validated, and were dealt by nothing. The labyrinth's chamber deck moved in
   beside them rather than teaching `load_deck` to take a list of directories —
   to this engine a day chapter and a chamber deck are the same kind of thing.
   Since v0.27.0 T5 day 5 is three decks in order, each waiting for the one
   before it: `day_05_labyrinth` (the entry, and the threshold, whose answer
   writes `labyrinth_threshold_crossed`), `thorn_labyrinth` (the interior; dealt
   on that flag) and `day_05_heart` (the rest of the day, its toll and its
   night). `day_06_roots` follows `day_05_heart`.
   `tests/test_structural_systems.py` now reads the path from the manifest
   instead of repeating it, which is what let the drift go unnoticed.
2. **`menu` and `sequence` are honoured.** `deck.chosen_beats()` resolves
   exactly one beat on a `menu` card — the one the player picked — and all of
   them in order on a `sequence` card. Without it, Day 1's first morning applied
   every branch at once: the player both looked at their mortal home and refused
   to. With no choice supplied the first beat is taken and the fallback is
   logged, because a scene that resolves nothing leaves no trace to notice.
3. **The finale beats** in `data/rules/endings.yaml` (Speak · Act · Seal, per
   `DAY-09-FINALE.md:102`) now come through `endings.declared()`. It built its
   flattened view from a fixed key list and dropped them, so a renderer had to
   re-read the raw table — two readers of one file, free to disagree about it.
4. **Epilogues** load through `paths.epilogues` and `engine/game/epilogue.py`,
   which joins the index to the prose, substitutes the time line from state, and
   appends the hollow clause past the declared debt threshold.
5. **The doors end the run, and the epilogue reaches the screen** (v0.27.0 T6,
   spec §4). The finale hand (`day_09_finale`: dawn, approach, collision,
   declarations, the tenth toll, the empty rooms, and `F3_point_of_no_return`,
   now the threshold omen with no effect) locks nothing. Each ground is one
   repeatable `priority: 1` deck dealt on arrival once the finale has been
   played, holding one menu card whose beats are the endings that live there,
   the fail-forward E4e (only while none of that ground's endings is open) and
   `not_yet`: `the_gate_at_dawn` (E1a-E1d, E6c with Thornwake there, E6e with
   Mara Quill there), `the_throne` (E2a-E2c, E3b, E5a, E5b), `the_soft_hours`
   (E3a, E3c), and since v0.27.0 T7 `the_deep` (E4b and E5c, with Mother Briar
   there), `the_spindle` (E6a with Ashen Vale there, E4c), `the_pools` (E6b, with
   Lior there), `the_glade` (E4a, E4d) and `the_ledger` (E6d). A person-bound
   door's card gives that person's hours, never their presence. Each beat locks its ending BY NAME, so no score and no id order
   pick one. The backstop `the_garden_keeps_you` deals E4e from day 12 to a run
   that walked past every door. `epilogue.for_state()` fires once the lock's
   module has played (not on `resolve()`, which always answers and would have
   shown an epilogue on turn one), rides `turn_update` as an `ending` block, and
   the client swaps the play screen for `core/screens/Ending.jsx` or this
   story's `EpilogueCard`.

   The three effect kinds are **authored-content-only**. A model composing a
   challenge mid-turn cannot reach any of them — same argument the bounder
   already made about `track`, that an ending set by a dice table is not a scene
   but a hijack.
6. **Speak · Act · Seal plays on the door's own beat.** After its lock, each
   door beat declares `{type: ending_module}`; it reads the locked ending's own
   `beats:`, bounds them through the same clamps every other beat gets, and
   resolves each with `deck.resolve_beat`. The epilogue waits for it — the lock
   is the *decision* and the module is the *scene* — and every Seal writes the
   gallery key and the New Game+ seed (the finale's gallery card that did it
   for all twenty-three is gone).
7. **Both agents plan before either speaks.** `engine/agents/pipeline.py` runs
   plan → negotiate → commit ahead of narration, so this story's `negotiation:`
   table decides real turns: her private scene finishes over a world
   interruption, the world asserts over her, the correctly-invoked law holds.
   Her `writes_with_reason: [autonomy]` grant now reaches the store, which it
   did not — `state.yaml` named owners for two values and the roster granted
   thirteen.

## What is still not wired

Stated plainly, per AGENTS.md rule 9.

1. **Six of the fourteen locations have no art plate**, including the entry
   `mortal_threshold`, so the opening screen draws a procedural placeholder.
   The generation prompts are in `../art/MISSING-PLATES.md`.
2. **Every ending is reached, and measured.** The deck walker
   (`scripts/simulate_decks.py`) never reached 7 of the 23 endings (E2b, E2c,
   E3a, E3b, E3c, E4d, E5a) while the endings hung on one finale hand; since
   v0.27.0 each has a door, and it no longer measures this story (each chapter
   follows the one before it, which `deck.draw` cannot pass).
   `scripts/simulate_garden.py` plays it: every ending's policy reaches its
   own ending in 40 of 40 runs but E2a's and E6a's (35), and
   `tests/test_finales.py` walks each ending card-only. Four balance rows
   missed and stay deferred by data (CLAUDE.md).
3. **A clock's setpiece is a card of its own day** (v0.27.0 T2, and no longer
   a gap): `D8_06_briar_threshold`, `D8_06b_sophia_unmasked`,
   `D8_06c_ashen_collects` and `F5b_the_empty_rooms` are dealt in day 8's and
   day 9's hands in their authored places, whenever their clocks fill, and
   each day's deal keeps their promises (`day_09_finale` used to be dealt
   twice). A clock's beat fires only at a walk or a night, so each setpiece
   reads its clock (or the debt) as well as its beat's flag.
