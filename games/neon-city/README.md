# NEON CITY: THE CROSSING

The first story in the NeonCity canon: a survival/expedition on the engine's
graph shape. Somebody sold you forty seconds of your own death with a
corporate header and a timestamp twenty-one days out; the walk from Mira's
counter to the thing that filed it crosses every district of the Sprawl, and
every district is a debt you pay to pass.

The design doc is [BIBLE.md](BIBLE.md) — canon-checked against the NeonCity
project files; every name, price and gate number in this tree is checked
against it. What changed, release by release: [CHANGELOG.md](CHANGELOG.md).

```powershell
.\.venv\Scripts\python.exe launcher.py --game neon-city
```

```sh
.venv/bin/python launcher.py --game neon-city   # Linux
```

## The shape

Graph story, flagship-shaped, with the deck half's structural systems wired
in: fifteen locations across four altitudes (two of them secret: the
Colosseum Undercroft and the DeepState Bunker), 22 quests in four arcs
(`the_toll`, `the_count`, `the_file`, `the_gate`), a scavenge economy (forage
tables per district on fourteen nodes the procgen template deals,
`data/procgen_templates/sprawl.yaml`; seven vendors, nine jobs), survival and death rules
(`data/rules/survival.yaml`, and a `death.yaml` that respawns rather than
ending the run), a lore corpus (`data/lore/`), and the systems below, which
the flagship does not use:

| System | Where | What it does |
|---|---|---|
| The timestamp | `state.yaml` + `data/rules/clocks.yaml` (`timestamp`) | 0–21, wound one segment per world day past a slack ladder to day 28. Quests make it SLIP (negative value effects) — the doom_resistance-shaped reprieve, wired to a real clock. The world's days are action hours (`world.tick_hours: 0.0` since v0.28.0): the wall clock moves nothing. |
| Collections | same pair (`debt`) | debt escalation: reminder → visit → consequence, fed by an empty purse and the `debt_marker` flag. |
| Threads | `data/rules/threads.yaml` | the Sprawl's contracts: Collections' marker, the Grid's favour (sealed by the shard, the gift), Dita's fifteen percent, Dane's arrangement, Wren's invoice, and six commissions (tag `Patron`), one per faction. Each declares where it may be struck and what settling it takes (`discharge_requires:`), so no Settle is free; a forged ID is the one cutter, and a cut breaks. A commission never settles or cuts: its seal raises the patron's faction and charges the rivals. The paper lists them (`overlay_verbs: true`) and presses Settle, Renegotiate, Cut and Strike as intents, never typed text; the kit overlay (`k`) presses Use, Eat, Buy and Sell, vendors included (`settings: trade.scheduled_vendors`, v0.28.0 T11a). Their money is `{type: gold}` and arrives at its authored value under the story's effect bounds (`data/rules/challenge_bounds.yaml`, `paths.challenge_bounds`, v0.28.0). |
| The ladders | `data/tables/labour.yaml` | each job pays standing with its faction on the degrees that pay, once a day: BlackMarket at the yard, the Grid and the Anchor, Ghost_Net on Lyra's line, and since v0.28.0 OmniCorp (`plaza_courier`), NeoTech (`trial_subject`), SynthSec (`sweep_auxiliary`) and DeepState (`archive_shift`). The courier run also hands the `grid_errand_slip` that settles the Grid's favour. |
| The cards | `data/scenes/` (`paths.decks`) | since v0.28.0 the critical path is dealt, not narrated: one card a deck, and the deck's `when:` is the card's whole condition (its place, its person through `npc_here`, its quest stage, items and values), so a card rises when its person arrives or its stage moves and is never stranded. Acts I and II are 44 decks and Act III ten more (below): the shard (`F1`-`F3`), the render and the drops (`R1`, `D1`), Lyra's proxy and her coming in person (`X3`, `X4`), the courier and the provenance (`C1`-`C3`, `P1`, `P2`), the registry (`H1`, `H2`), the yard and the Anchor's ledger (`Y1`-`Y3`, `A1`-`A3`, `X1`), Dita and the undercroft (`T1`-`T3`), the paper (`N2`), Dane (`S1`-`S3`), the Plaza (`Z1`-`Z3`, NeoTech's trials `B2`, `B3`), Collections (`K1`, `K2`), the Bunker (`W1`), Mira (`M1`-`M3`) and five patrons' commissions (`O1`, `O2`, `O4`-`O6`). Act III (v0.28.0 T6): the wire (`G1` Dane's four seconds or his open gate, `G2` the forged ID by day, `V1` the manifest feed, `V2` the answer told, `B1` Bright's review desk, `O3` SynthSec's commission), the winch and the doors (`X2` two of four crews sworn, `L1` the walk away, dealt only while it is open) and the appointment (`AP1` at the lift, `AP2` forced wherever the file finds the runner: keep it, break the pattern, send the proxy or give it nothing). The doors (v0.28.0 T7): the pen (`C9`) in the Core Hall and Mira's closed counter (`Z0`), above. A card that completes a stage is a sequence; a card that spends, seals or moves a standing is a menu with a `not_yet`. A stage a card carries an effect for no longer offers its flags to the narrator. |
| The backstop | `data/scenes/n9_eleven_weeks.yaml` (`paths.decks`) | from day 29 the event `the_count_closes` (`data/world/schedules.yaml`) forces one card on a run no ending has locked: the file closes, A NAME THEY STOPPED SAYING. |
| Heat | `state.yaml` | a `veiled` meter: the client gets the rung of the heat ladder, never the number. Engine-written only since v0.28.0 (no agent owns it): quests, cards, threads, items and encounters move it. |
| Knockouts | `state.yaml` + `data/rules/death.yaml` | a hidden meter, 0-3: how many times the runner woke at Sable's. Each respawn counts one; the third knockout is terminal (`terminal:`, read at the moment of death before any respawn) and ends the run in A NAME THEY STOPPED SAYING. |

**Nine endings in six classes** from the bible (`data/rules/endings.yaml`,
epilogues in `data/epilogues/`), since v0.28.0 each locked BY NAME at its own
door (a card beat that reads its own ending's eligibility, or the terminal
death); no id-less lock and no score decides which ending happens, and
`who_holds_the_pen` locks nothing. The canon's three corporate pens are
variants of SIGN FOR IT, and its house rules a variant of PUBLISH IT:

| Ending | Its gate (what the run must hold) | Its door |
|---|---|---|
| The Quiet Floor (`quiet_floor`) | heat under Wanted, the appointment not missed, the crew not burned; OmniCorp's commission and OmniCorp at 40 | the pen, `sign_for_the_towers` |
| Beta City (`beta_city`) | the same, with NeoTech's | the pen, `hand_it_to_the_trial` |
| Standing Order (`standing_order`) | the same, with SynthSec's | the pen, `hand_it_to_the_desk` |
| House Rules (`house_rules`) | no DeepState account; the BlackMarket's commission and the BlackMarket at 40 | the pen, `price_it_by_the_query` |
| Open Signal (`open_signal`) | no DeepState account; Ghost_Net's commission, Ghost_Net at 40 and the render proven | the pen, `publish_it` |
| The Long Quiet (`long_quiet`) | DeepState's commission, DeepState at 30, the Bunker entered, no marker broken | the pen, `shelf_it` |
| Blackout (`blackout`) | heat under Hunted, the Shadow zone crossed, the render proven, no patron, no DeepState account | the pen, `cut_it` |
| The Walk Away (`walk_away`) | at the lift, the appointment broken, no patron, the crew not burned, the hall never entered | the doors, `L1`'s `walk_away` |
| A Name They Stopped Saying (`a_name_they_stopped_saying`, the fail-forward) | none | four: the pen when no pen is open (`let_it_finish`), Mira's closed counter (`Z0`: heat 90 or two broken debts), the third knockout, and the backstop on day 29 |

The pen (`C9_the_pen`, the Core Hall) offers only the pens the run has earned
and has no `not_yet` (the hall has no road out); the fail-forward is offered
only when no pen is. No card in the story offers the fail-forward beside
`not_yet`: a state reaches it, never a coin. A commission is not exclusive,
so a runner who holds two may be offered two pens.

**No doom clock** — `world.evil_base_rate_per_day: 0.0`; the pressure is
heat, debt, the weather and the file.

**Three agents, two in the pipeline** (`agents.yaml`): `gm` (the world) and
`ghost` (the signal) plan and negotiate every turn, which costs one extra
model call; `the_line`, the Grid's earpiece channel, is the companion and
leads no turns. Mira Vex is deliberately a scheduled vendor, not an agent.
Fourteen people keep hours (`data/world/npc_schedules.yaml`), each voiced by
`gm`; since v0.28.0 they include the three patrons the canon names, so each
faction's offer is made by somebody standing somewhere: Celine Dorr
(OmniCorp), Dr. Ifeoma Okonkwo (NeoTech) and Sgt. Odalys Bright (SynthSec).

**Its own UI plugin** — `ui.plugin: neon-city` (`ui/src/stories/neon-city/`):
black canvas, a #06b6d4 scene accent, gold mono prices (`₵`) and the heat
ladder as chrome (BIBLE.md §7.4), and `NO FEED` where a plate is missing.
Since v0.28.0 it also declares core's engine panels (`ui.panels: [people,
negotiation, rolls]`). Its contact strip numbers the approaches the narrator
offered (keys 1-9 press them while the choice row is empty) and draws the rest
unlit; the roads overlay says where each open ending is taken; core's map draws
a closed road dimmed with the reason; and the ending screen draws the
`gallery` plate (`NO FEED` without one) and never prints its key.

## What is deliberately not here yet

- **Art pack**: `data/art/manifest.yaml` maps nothing; the procedural
  silhouette carries the story. `data/art/subjects.yaml` is the complete
  brief for 76 subjects (the undercroft added in v0.28.0), the entry location
  `the_grid` included, and `data/art/MISSING-PLATES.md` (regenerate it with
  `scripts/art_missing.py --game neon-city`) gives ready prompts;
  `scripts/generate_art.py --game neon-city` renders them. The v0.28.0 art
  pack (T15, 88 plates) was deferred by the owner on 2026-12-05.
- **Balance measurements**: `scripts/simulate_crossing.py` (or
  `scripts/simulate.py --game neon-city`) plays the crossing headless, one
  policy per ending plus a drifter, a runner who runs hot and a wanderer
  (v0.28.0 T9, re-measured in T9b once the roads' encounters fired). Every
  ending is reached and every path policy reaches its own; the weather's
  rates are the measured lever (a storm in about half the runs); the roads
  bite on `data/encounters/rules.yaml`'s chance (a scene on about 7% of the
  low legs and 44% of the shadow ground); the rows still outside their bands
  (the drifter's fail-forward, days and turns at the lock, the storm wait,
  heat, Collections, card coverage) are measured and deferred, with the
  tables in the root CHANGELOG and the rows in CLAUDE.md.

## The gates, honestly

Since v0.28.0 a gate is a road's (`requires:` on an edge, refused in the
story's own words) and a secret a place's (`known_when`):

- **The undercroft** (`the_undercroft`, ring 1) replaces the old Ripper
  Street–Grid Point road. It is found through Dita (`nf_dita_recruited`) and
  reached from Ripper Street (1 h); its road out to the Shadow Crossing (3 h)
  opens once she has marked the window (`undercroft_mapped`) and no storm is
  over the Shadow zone. The road back in is never refused.
- **The Bunker** is found with the gate's intel, heat 40 or under and
  DeepState not hostile; its road from the Grid Point refuses anyone above
  heat 40 or resolved as hostile (DeepState under −30), whoever has been
  inside. Standing inside, the way out is open.
- **The wire** (the Grid Point's road to the Shadow Crossing) is refused
  outbound in three voices: no `wire_open` (written by a card: Dane's four
  seconds, Dane's open gate, or the forged ID shown by day), heat 70 or over
  (the mast reads faces) and a storm over the Shadow zone. The road back in
  is never refused, and the undercroft's own road (above) is the way round.
- **The descent** (the lift's road to the Core Hall, one way) wants the codes
  and the crew: `access_codes` held and `crew_committed` (two of four crew
  flags, sworn on `X2`'s card at the lift head). The crew are flags, not
  people standing at the lift.
- **The appointment** (`AP1`, `AP2`) writes `appointment_resolved` on any answer,
  but the quest `the_appointment` completes only on keep, break or proxy. After
  `give_it_nothing` its objective stays open in the quest log until the quest
  expires (up to nine days); the flags and the endings are already right.

## Saves from v0.27.0

A v0.27.0 run loads and plays (spec §11.1). It keeps the world it was
generated with: `state.procgen` rides the save, so it has no forage node and
is never offered the scavenge verb (the fourteen nodes of
`data/procgen_templates/sprawl.yaml` are dealt only to a new run). Such a run
cannot forage the render's three captures; the toll's other ways open (Mira,
Lyra or the BlackMarket at 15) remain. Pinned by `tests/test_neon_city_saves.py`.

## Sounds

Heard in the browser (v0.24.0, `data/sounds/sounds.yaml`; data and glitch). The files are the engine's; each sound has a synthesised fallback. One action makes one sound.

| When | Sound | What |
|---|---|---|
| Press | Blip | a square blip |
| Choice | Chirp | a rising glide |
| Turn arrives | Data | engine laser file |
| Error | Glitch | tremolo square and hiss; essential, so it speaks even when the alert bus is low |
| Encounter starts | A field hums up | engine force-field file; heard from the Stage |
| Watched (`neon.watched`) | Scan | a rising sawtooth sweep; when watching turns true in a turn you sent |

The hex mark and the Stage fire the cues in `ui/src/stories/neon-city/`. Every sound is on the audition page (`/?sounds=1`).

## Tests

`tests/test_neon_city_doors.py` holds the story's own decks, gates, threads and
money, and its card-only walks (`tests/neon_walks.py`: a runner who moves only
by roads, acts only by the engine's verbs and card answers, and is never handed
a flag): twelve paths, one to each door, every ending reached from a new game.
`tests/test_finales.py` drives each of the twelve doors and, for every gate clause
a walk can leave alone unmet, the same walk with that clause's writer avoided
(the door stays shut). `tests/test_neon_city_saves.py` loads v0.27.0's saves and
pins what each does under this version. It also has a row in the per-story tests, among them
`tests/test_presence_every_story.py`, `tests/test_quests.py` and
`tests/test_terminal_death_ending.py` (its respawn's recorded digest, re-recorded in
v0.28.0 for the knockout it counts).
