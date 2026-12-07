# THE LONG CON

Two rooms over a laundry, a name on the glass with one too many Vances in it,
and a client who has not taken off her gloves. The papers buried the man in her
photograph nine days before it was taken.

```powershell
.\.venv\Scripts\python.exe launcher.py --game the-long-con
```

```sh
.venv/bin/python launcher.py --game the-long-con   # Linux
```

What changed, release by release: [CHANGELOG.md](CHANGELOG.md).

## The shape: a graph city with a deck in the middle of it

**The first shipped story to declare both halves.** `locations`, `quests`,
`encounters`, `economy` and `tables` make it a graph you walk — eight places,
hours on every edge, `danger_dc` that is the bulls rather than muggers. And
`decks` plus `clocks` give it an authored set-piece: when `the_frame` fills,
`forces_scene` deals `the_interview`, the Ninth's car is parked outside the
laundry, and Ruse stops being your old partner.

That coupling is the whole trick, and it is two files that must agree:
`data/rules/clocks.yaml` names the deck by its **id**, and
`data/scenes/the_interview.yaml` carries it. A clock whose forced scene does
not exist is a promise with nothing behind it.

`dev-story` already proved decks and quests coexist. What is new here is decks
alongside a *full* graph — roads, road encounters, a shop.

Two meters, both `veiled` (`state.yaml`): **standing** and **heat**. The
client and the narrator get a band word, never the number. Every card that moves
the case adds heat or spends standing; the goods Georgie Pell sells (cigarettes,
bonded rye, somebody else's press pass) and the city's work (the
weighbridge, the Cadenza's door) push back. Money reads in dollars. There is
no hunger (`data/rules/survival.yaml`: nothing here is food), and you rest at the
office's cot or anywhere, for an hour or two on your feet; there is no ground
to forage on.

**The clock is the detective's.** A run opens at 15:00 on day 1 with the client
in the chair (`entry.start_hour: 15`), and the city moves only when you spend
hours -- a road, a shift, a rest, a card -- never on the wall clock
(`world.tick_hours` and `tick_max_hours` 0.0), so a run replays from its seed
and its choices. On day 15 the inquest sits (`data/world/schedules.yaml`): a run
no ending has locked by then is dealt `Z9_the_inquest`
(`data/scenes/z9_the_inquest.yaml`), and the ruling ends it at `carrying_it`.

**The book** (`data/rules/threads.yaml`) holds four bargains, each sealed only
by its card: the retainer, Farrow's folder, Sarn's marker and Sonia's tab. **The bounds** (`data/rules/challenge_bounds.yaml`) let an
authored beat move $50 and the frame by 2.

It ends in one of six endings, each locked by name at its own door (How it ends, below).

**Its own UI plugin** — `ui.plugin: the-long-con`
(`ui/src/stories/the-long-con/`): its own ledger and theme. It declares three
engine panels (`ui.panels`): the people strip on the stage, the encounter's
approaches and the roll card, drawn by core, over core's scene plate (`defaultStage`).

### The book (press B)

One overlay of its own, the book (`parts/BookOverlay.jsx`; `K` and `M` stay
core's clue board and map). **Pockets** lists what you can use now (cartons,
rye, the pass); **The counter** lists what the vendor in the room sells and buys,
priced in dollars; **Owed** lists each live bargain with its terms and due day
and a **Settle** where the engine would take it (the retainer, Sonia's tab).
Farrow's folder and Sarn's marker are paid at their doors, so they carry no
button. Every press is an intent the engine re-checks, and while a card or an
encounter owns the turn every button is held with the engine's own sentence.
The Ledger names the case's stage in one line ("The case: the harbour") under
the frame, and the ending screen draws the epilogue's gallery plate, or the
door's frosted glass until one is painted; the key is never printed.

## What it exercises

Built to use the engine's newer work rather than to describe it:

| Feature | Where you meet it |
|---|---|
| Subject memory | Sonia, Ruse, Farrow and Sarn remember what you said and what you owe |
| Gated roads | The two roads up to **Hillcrest** are closed to a detective nobody hired ("The gates up here open for cars, not for men on foot...") until Delphine's retainer is taken (`requires:` on the edge, `data/world/locations.yaml`); the way down is always open |
| `secret:` places | **The Drying Room** is not on the map, in the travel options or on the road to it until the case reaches its stage (`known_when:` in `data/world/locations.yaml`) |
| Roads that bite | Five road scenes (`data/encounters/road.yaml`): the car on the harbour road, the bulls on the precinct steps, Sarn's doorman at night, a newsboy with your name, the rain on the hill |
| The book (threads) | Four instruments in `data/rules/threads.yaml`, each sealed only by its card: Delphine's retainer ($50 now, $50 and the report when she is in the room and you have seen the manifest; seven days, or she says you took her money), Farrow's folder (one story, hers), Sarn's marker ($40; five days, or he gives the Ninth your name) and Sonia's tab ($15 across her bar). The folder and the marker are paid at their doors and never settle in the book |
| Somewhere to spend it | Georgie Pell sells cartons, rye, a press pass and a hand lamp ($8) under the third lamp; the dry coat (`data/items/goods.yaml`) is evidence and has no price |
| Derived map points | Active case stages and Georgie Pell's stock appear as pins; no map data is authored |
| Clue board | What you work out is yours — press `K` — and is not what is true |
| Gossip | Say something at the Cadenza and meet it again at the Mirado |
| Continuity guard | A scene that greets somebody you know as a stranger is rejected and rewritten |
| The engine's map | Press `M`. This story authors nothing for it |

## The cast

**Delphine Ruse-Bellamy**, the client, whose surname has a hyphen in it she has
not mentioned. **Sonia Kell** behind the Cadenza's bar, who treats remembering
what everybody drinks as a filing system. **Lt. Aurelio Ruse**, your partner
once, with your brother's file in his third drawer. **Bette Farrow** at The
Ledger, who trades a look at a folder for something she can print. **Vittorio
Sarn**, who owns Club Mirado the way weather owns a season. **Georgie Pell**
under the third lamp, selling what came off a boat.

Each of them carries the case's cards where their routine already has them
(`data/world/npc_schedules.yaml`; a card reads its person with `npc_here`):

| Who | Where, when | Cards |
|---|---|---|
| Delphine | the office 14-16, Club Mirado 17-20, Hillcrest 21-01 and 10-13 | `O1` the retainer, `D2` the hyphen, `D3` the report |
| Bette Farrow | The Ledger 09-18 | `L1` the morgue |
| Sonia | the Cadenza 13-04 (the delivery, the bar from 16, the stools up after 03) | `C1` who dresses a man, `C2` an alibi |
| Georgie Pell | the harbour road 18-03 | `H1` Pell's price; his counter |
| Vittorio Sarn | the harbour road 16-19, Club Mirado 20-04 | `H2` over Sarn's shoulder, `S1` Sarn's table |
| Lt. Ruse | the Ninth 08-17 | `R1` the third drawer; the interview |

No `agents.yaml`: every one of them is narrated. Giving one an agent would make
her a model call and a persona file, and this story's people work better as
things the narrator is *told about* than as voices arguing in the pipeline.

## The decks: the case carried by cards

`data/scenes/` holds one card a deck, and each deck's `when:` is its card's
whole condition (place, person, and where the case stands); a deck is dealt
the first turn its `when:` holds, and decks due at one place deal in id order,
one a turn. Every card that offers "Not yet", or whose failed check leaves its
stage waiting, is `repeatable: true`: it is dealt again on the next visit in
its person's hours. The first three stages of the case are carried by these
cards, each beat pricing its answer in heat and standing; the narrator can no
longer raise their flags.

| Deck / card | Where, who, when | Beats |
|---|---|---|
| `o1_the_retainer` | the office or Club Mirado, Delphine; the retainer never sealed | take her money (the retainer: $50; `nf_took_the_case`, which opens the roads up to Hillcrest), not yet |
| `l1_the_morgue` | The Ledger, Farrow; stage `check_the_morgue` | owe her a story (Farrow's folder, heat +4), somebody else's press pass (heat +8, standing +2), find it yourself (lore: heat +4, or heat +6 and the stage waits) |
| `c1_who_dresses_a_man` | the Cadenza, Sonia; stage `ask_the_bar` | a favour (standing -8, heat +6, Sonia's tab), the bonded rye (heat +6), make her laugh (persuasion: heat +6, or standing -4 and the stage waits) |
| `h1_pells_price` | the harbour road, Pell; stage `the_harbour` | pay him $15 (heat +6, the carbon), not yet |
| `h2_over_sarns_shoulder` | the harbour road, Sarn; stage `the_harbour` | read it over his shoulder (stealth: heat +8 and the carbon, or heat +12, standing -6, the frame +1), not yet |
| `s1_sarns_table` | Club Mirado, Sarn; the manifest seen; his marker never sealed | take his money (Sarn's marker: $40), not yet |
| `d2_the_hyphen` | Hillcrest or Club Mirado, Delphine; the obituary read | ask about the hyphen (persuasion: `nf_hyphen_named`, or heat +4 and the frame +1), not yet |
| `d3_the_report` | the office or Club Mirado, Delphine; the retainer live, the manifest seen | tell her (the retainer settled: $50, `reported_to_her`; the book's Settle is the same), not yet |
| `c2_an_alibi` | the Cadenza, Sonia; the frame at 2 or more | ask her to remember you (standing -6, the frame -1), not yet |
| `r1_the_third_drawer` | the Ninth, Ruse; standing 50 or more, the obituary read | ask for your brother's file (standing -4, a fact for the ledger), not yet |
| `d1_the_cold_room` | the drying room (its road needs the lamp); stage `the_cold_room` | take a light down (heat +16, standing -6, the dry coat, `nf_opened_the_cold_room`): the case closes |

Either harbour card closes `the_harbour`, and the stage itself takes standing
-4 when it does. The drying room is secret until the case reaches
`the_cold_room`, and its road from the harbour refuses a detective with no
light ("Down there you take a light or you do not go down."): Pell sells the
lamp under the third lamp, 18-03. `D1` is one-shot, and closing the case
(`the_case_closed`) ends nothing: it opens the doors. The inquest
(`z9_the_inquest.yaml`, day 15) is the backstop.

### The frame

`the_frame` (0-4, `state.yaml`) is filled by five rules in
`data/rules/clocks.yaml`, each firing once -- heat 55, heat 75, standing 20 or
less, the cold room opened, and the report to Delphine (`reported_to_her`: she
tells her brother where you have been) -- and by beats that write it directly:
a failed `H2` or `D2`, the car's failure on the harbour road (which also takes
the carbon from your inside pocket), Sarn's marker broken. `C2`, the interview's
answers and `TI_04` bring it down. Nothing resets it. At 2 the Ninth starts
asking the laundry about you (`frame_half`, `being_looked_at`); full, the car is
parked outside the laundry (`frame_full`, standing -6) and the interview is
forced. The rules are asked only when hours are spent, so a fill inside a clock
move forces the interview on that turn, and anything a card writes -- the frame
itself, or a rule's condition such as `D1`'s heat or the report -- forces it at
the next action that spends hours (a road, a rest, a shift; talk spends none).

### The interview

Five one-shot decks, dealt in order by their flags; the interview is held in the
back of the parked car (no effect moves you to the Ninth), so the prose and the
receipt agree.

| Deck / card | Dealt when | Beats |
|---|---|---|
| `the_interview` / `TI_01_the_small_room` | `frame_full` fired (`clock_beat_frame_full`), never at 2 or 3 | the folder (standing 35 or more and a 0.55 chance: standing +4; else heat +12, standing -6), your brother (judged, standing +1..+5), he waits (`ti_small_room_done`) |
| `ti_02_what_you_give_him` | `TI_01` played, not yet answered | the photograph (0.5: heat -8, the frame -1; or standing -5), her name (with the hyphen named; heat 60 or less: standing +6, the frame -1, `nf_named_the_sister`; or heat +15), nothing (nerve: standing +2, the frame -1; or heat +6), the coat (the frame -2), where you were (with the cold room opened: heat -6) |
| `ti_03_the_statement` | answered, the frame holds (`the_frame_holds` eligible: the frame full and the cold room opened), Ruse never let you walk | sign it (locks `the_frame_holds`, door 5) |
| `ti_04_he_lets_you_out` | answered, the frame does not hold | the door opens (the frame -1, `ruse_let_you_walk`) |
| `ar1_the_car_is_parked` | forced by `frame_full_again` when the frame fills again after he let you walk; dealt once `the_frame_holds` is eligible (a refill before the cold room waits for it) | get in (locks `the_frame_holds`, door 6) |

A frame filled before the cold room cannot hold (nobody can put you in a room
you have never been in), so the interview lets you out (`TI_04`) and the case
goes on.

## How it ends

Six endings (`data/rules/endings.yaml`; epilogues in `data/epilogues/`), each a
different answer to who gets the truth, each locked by name at its own door: no
score decides an ending, and closing the case locks nothing. Doors 1-4 are cards
beside "Not yet", dealt where their person is once the case is closed and the
ending is open (each repeatable, so "Not yet" keeps the door); doors 5-8 are
states, never a choice.

| # | Ending | Door (deck / beat) | Where, who | Open when |
|---|---|---|---|---|
| 1 | `clean_hands` | `x1_a_public_corridor` / put it in his hands | the precinct, Ruse there | heat 45 or less, standing 35 or more, the coat or the carbon, whose sister she is (`D2` or `TI_02`'s her name); the frame not full, no live marker of Sarn's |
| 2 | `fourth_page` | `x2_the_fourth_page` / give her the story | The Ledger, Farrow there | Farrow's folder, the coat or the carbon, heat 60 or less, standing 20 or more; the frame not full, no live marker |
| 3 | `sarns_arithmetic` | `x3_sarns_arithmetic` / sell him his page | Club Mirado, Sarn there | Sarn's marker live, the carbon held; the frame not full |
| 4 | `the_second_envelope` | `x4_the_second_envelope` / give her the coat | Hillcrest, Delphine there | the report made (`reported_to_her`), the coat held, standing 34 or less; the frame not full |
| 5 | `the_frame_holds` | `ti_03_the_statement` / sign it | the interview (forced) | the frame full and the cold room opened |
| 6 | `the_frame_holds` | `ar1_the_car_is_parked` / get in | the second car (forced) | the same, after Ruse let you walk |
| 7 | `carrying_it` | `z1_the_drawer_that_locks` / turn the key | the office | the case closed with neither the coat nor the carbon held |
| 8 | `carrying_it` | `z9_the_inquest` / the ruling | anywhere, day 15 (forced) | no ending locked by then |

Every gate clause has a sentence for the ending screen's closed rows
(`lock_reasons`), every ending a one-line tease that names its shape and never
its gate, and every Seal opens the ending's plate in the gallery
(`ending_gallery_unlocked`; `gallery_key` in `epilogue_index.yaml`).

Every door is walked from a new game card-only, by card answers, roads, rests,
shifts and the book alone (`tests/long_con_walks.py`), and locked by
`tests/test_finales.py`; every gate clause of the five earned endings but one
has a walk that leaves it alone unmet, standing where its door would deal, and
that door stays shut. The one is The Fourth Page's `not_framed`: a frame filled
anywhere but at the Ledger's door fires the interview on the walk there.

## What to edit for what

| You want to change | Edit |
|---|---|
| The first frame and its choices | `game.yaml` → `entry.opening` |
| The narrator's voice, the cast | `prompts/storyteller.md` |
| The city and what crossing it costs | `data/world/locations.yaml` |
| Who is where, hour by hour | `data/world/npc_schedules.yaml` |
| The case | `data/quests/the_case/` |
| What fills the frame, and what it deals | `data/rules/clocks.yaml` |
| The interview | `data/scenes/the_interview.yaml`, `ti_02_*`, `ti_03_*`, `ti_04_*`, `ar1_*` |
| Who gets the truth (the endings, their gates and doors) | `data/rules/endings.yaml`, `data/scenes/x1_*`-`x4_*`, `z1_*`, `z9_*` |
| What the city says afterwards | `data/epilogues/` |
| A card of the case, and when it is dealt | `data/scenes/<card id in lower case>.yaml` |
| Which roads are closed, and what they say | `data/world/locations.yaml` (an edge's `requires:` and `refusals:`) |
| Meters and the clock (what they ARE) | `state.yaml` |
| Who owes whom (the book) | `data/rules/threads.yaml` |
| What Pell sells, and for what | `data/items/goods.yaml`, `data/economy.yaml` |

## Art

Ships with **no plates**, and plays without them: the procedural silhouette
carries every location, which for a story this dark is closer to right than a
wrong painting would be. It declares its art paths (`art_subjects`,
`art_manifest`, `art_root`): `data/art/subjects.yaml` briefs 27 subjects (the
eight places, the six people, six ending plates by each epilogue's
`gallery_key`, seven items) in 1940s port-city noir, every figure an adult and
no lettering in any frame; `data/art/manifest.yaml` maps nothing yet, and
`data/art/MISSING-PLATES.md` (`scripts/art_missing.py --game the-long-con`)
says 27 and lists the 21 it has sections for (the six ending plates have none,
a docs/GOVERNANCE.md row). `generate_art.py --game the-long-con` plans from the
brief. v0.29.0's art pack (27 plates on Forge Neo) was deferred by the owner
on 2026-12-08.

## What is measured

`scripts/simulate.py --game the-long-con` runs the story's doors harness,
`scripts/simulate_case.py` (v0.29.0 T9): one policy per ending, the drifter,
the hothead and the wanderer, 40 seeds each, against the spec's bands (§10.2).
Every ending's policy reaches its own in 75-100% of runs but the fail-forward's
(67.5%), all six endings are reached, the drifter's most frequent ending is 35%
and its fail-forward 2.5%, the interview comes to a third of drifters, the car
takes the carbon from at most 40% of the runs whose ending reads it, and the
drifter keeps a counterfactual line in every run. No lever moved: the one
tried and kept at first (the cold room's heat, +16 to +14) took `clean_hands`'
carbon losses out of their band and was reverted. Missed and recorded (the
root CHANGELOG has every table, CLAUDE.md the deferred rows): `clean_hands`
locks another ending in 25% of runs, `the_second_envelope` in 17.5% and the
fail-forward's policy in 32.5% (the frame refilling, the second car after the
interview), the two shortest paths take 19-22 turns (band 25-100), the hothead
is interviewed in 77.5% (band 80%), and `R1` is never dealt by a policy (the
card-only walks deal it).

Not measured: live play. No model has narrated a LONG CON turn since its
overhaul (v0.29.0's live play was deferred by the owner on 2026-12-08).

## Sounds

Heard in the browser (v0.24.0, `data/sounds/sounds.yaml`; cards, chips and coin). The files are the engine's; each sound has a synthesised fallback. One action makes one sound.

| When | Sound | What |
|---|---|---|
| Press | Chip | engine chip file, pitched up |
| Choice | A card placed | engine card file |
| Turn arrives | Shuffle | engine card-slide file |
| Roll cast | Coins | engine coin file |
| The frame tightens (`con.frame`) | Shuffle | engine card-slide file |

It declares one story event, `con.frame`, played when the frame's band rises (the Ledger). Every sound is on the audition page (`/?sounds=1`).

## Tests

The story's own tests are `tests/test_long_con_doors.py` (the living city, the
roads, the opening hour, the clock, the inquest, the bounds, the book, the case's
cards, the Hillcrest and drying-room gates, the frame and the interview, the six
endings and their eight doors; its card-only
walks are `tests/long_con_walks.py`) and
`tests/test_long_con_saves.py` (a v0.28.0 save loads and plays). It also has a row
in the per-story tests, among them `tests/test_finales.py` (the case's close opens the doors and ends nothing),
`tests/test_secret_locations.py` (the drying room's reveal),
`tests/test_livelihood_per_game.py` (its vendor and work),
`tests/test_forced_and_repeatable_decks.py` (the interview's decks deal as recorded)
and `tests/test_presence_every_story.py`.
