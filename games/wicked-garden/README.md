# The Wicked Garden

A garden between worlds, and a High Fae who has decided she wants you. One day
here is ten days at home, and the toll is charged whether you spend it well or
not. Please her, match her, escape her, or be consumed.

```powershell
.\.venv\Scripts\python.exe launcher.py --game wicked-garden
```

```sh
.venv/bin/python launcher.py --game wicked-garden   # Linux
```

The deck exemplar: no hp, no hunger, no dice rolls against a skill, no
vendors and no travel costs worth planning around. It exists to show the
engine is not one game with the nouns swapped. What changed, release by
release: [CHANGELOG.md](CHANGELOG.md).

Two longer notes live beside the content they describe:
[data/README.md](data/README.md) (the world: places, items, cast, lore
scopes, the art pack's sources) and
[data/scenes/README.md](data/scenes/README.md) (the day chapters: the deck
grammar, bounds, and what was wired when).

## The shape

| What | Where |
|---|---|
| Ten authored days, `day_00_prologue` to `day_09_finale` (day 5 in two decks), the thorn labyrinth's chamber deck, eight doors, the backstop and four court visits | `data/scenes/` |
| **The calendar is the chapters'**: each day follows the one before it (its played flag), and a chapter ends with a night -- the clock moves to 08:00 the next day -- after which the morning is yours, one turn of your own before the next chapter is dealt (v0.27.0; the labyrinth and the finale take no night, and the doors none) | `data/scenes/day_0*.yaml` (`when:`, `on_finish:`) |
| **Time debt**: `time_debt_mortal_days`, ten mortal days charged for each one spent inside | `state.yaml` |
| **Veiled meters**: `favor`, `autonomy`, `corruption`, `knowledge`, `desire`, `equality_seed`. The client gets a band word, never the number, and the suite enforces it | `state.yaml` |
| Four clocks: `briar_hunger`, `ashen_pressure`, `sophia_break`, `mortal_collapse` | `data/rules/clocks.yaml` |
| Threads: the bargains, which are this story's currency. Each is sealed by the card that strikes it (the gift and its three renegotiations on Day 1, hospitality and the three nights at the Gate, the winter service, the witness in the roots), and the three that fall due inside a run are kept by a card on the morning they come due (v0.27.0) | `data/rules/threads.yaml` |
| 23 endings in six classes (E1–E6), each with its epilogue. **The endings are at doors** (v0.27.0): the finale ends at the threshold and locks nothing; each ground is a card dealt when you arrive there after it, its beats the endings that live there and are open to you, each locked by name with its Speak · Act · Seal on the same beat. The Gate of Briars (`the_gate_at_dawn`: the four doors home, Thornwake's oath while he is there, Mara's hand while she is), the throne in the Heart Grove (`the_throne`: the peer endings, the public seal, the usurper's two), the Guest House (`the_soft_hours`: the two kept endings), Mother Briar's Deep (`the_deep`: rooted and the Garden's mouth, while she is there), the Winter Spindle (`the_spindle`: winter's consort while Ashen Vale is there, and the winter-kill), the Mirror Pools (`the_pools`: Lior's legion while he is there), the Feasting Glade (`the_glade`: the grief-feast and the feast table) and the Night Market (`the_ledger`: the true debt); everywhere, the fail-forward where nothing else of that ground is open, and "Not yet". From day 12 the Garden keeps a run that walked past every door (`the_garden_keeps_you`). Every clause of every gate has its own lock reason and every ending a tease, which the mirror shows | `data/rules/endings.yaml`, `data/scenes/`, `data/epilogues/` |
| **Four court visits** (v0.27.0), each dealt when you arrive while its person is there, before the finale, and each a second way to a thing an ending needs that once lived only on a lucky draw or one side of a fork: the Night Market's ledger (`the_night_market`, credit), Mara Quill in the Aviary (`the_aviary`, her plan), Lior at the water (`lior_at_the_water`, a memory paid) and Thornwake on his watch at the Gate (`the_gate_watch`, the way home asked honestly). "Not yet" moves nothing, and a visit comes round again on your next arrival | `data/scenes/` |
| The oath: once the mirror has been looked into (D8_03 writes `mirror_shown` on every way through it), the mirror overlay's Swear names an eligible ending, and an oath closes what it closes: swearing the tender release shuts the three kept endings' doors | `data/rules/endings.yaml` (`swear_when`, `closes:`) |
| Fourteen places (13 real, plus the `unknown` sentinel) in a demiplane whose door in is one-way; going home is an ending, not a road | `data/world/locations.yaml` |
| Eight scheduled people (Sophia is not one of them), seven factions, rumours in three awareness tiers | `data/world/` |
| 23 items in five reliquary sets | `data/items/garden.yaml`, `data/tables/collections.yaml` |
| A lore corpus with knowledge scopes: GM secrets and Sophia's private chunks | `data/lore/` |

It declares no quests, economy, encounters, recipes, challenges, procgen or
doom clock; `game.yaml` says why for each.

**Two agents in the pipeline** (`agents.yaml`): `gm` (the world) and `sophia`
(the High Fae, a character agent, not a scheduled NPC). Both plan before
either speaks, so every turn negotiates and costs one extra model call; each
is kept from the other's secrets by the lore scopes.

**Its own UI plugin** — `ui.plugin: wicked-garden`
(`ui/src/stories/wicked-garden/`): Sophia's portrait, the veiled meters and
the epilogue card, with the ending's plate above its two cards. The manifest
declares the engine's `people`, `negotiation` and `rolls` panels (who stands
here, the agents' argument, the roll card); a night shows one line under the log
("The Garden goes dark; ten days pass at home."); and the mirror pool names the
ground at which an open ending is taken.

## Art

`data/art/plates/`, mapped by `data/art/manifest.yaml`: eight location plates,
Sophia's portrait with her wardrobe states and expressions, the other
courtiers, 22 item plates and a still. `data/art/MISSING-PLATES.md` lists
what is missing, with prompts (`scripts/art_missing.py --game wicked-garden`
regenerates it).

The overhaul's 31-plate art pack was **not made** (the owner deferred it on
2026-12-01): the Garden keeps these plates and the procedural fallbacks.

## Sounds

Heard in the browser (v0.24.0, `data/sounds/sounds.yaml`; glints and paper). The files are the engine's; each sound has a synthesised fallback. One action makes one sound.

| When | Sound | What |
|---|---|---|
| Press | Glint | a high sine |
| Choice | Pluck | two triangle notes |
| Turn arrives | Garden chime | D6, A5, E6 |
| Roll cast | A card slides | engine card-slide file |
| Omen (`garden.omen`) | A hush | low-passed noise and a quiet sine; once per new omen id in a turn you sent |

The Toast slot fires the omen cue in `ui/src/stories/wicked-garden/index.jsx`. Every sound is on the audition page (`/?sounds=1`).

## Balance and tests

The deck walker (`scripts/simulate_decks.py`) does not measure this story
(it refuses it): each chapter waits for the one before it to be played, which
its `deck.draw` cannot pass. Since v0.27.0 T10 `scripts/simulate_garden.py`
(or `scripts/simulate.py --game wicked-garden`) plays it: one policy per
ending (its ending's writers preferred, every other choice uniform) and a
uniform `drifter`, over 40 seeds, through the director, the nights, the
mornings and the doors. Every ending's policy reaches its own ending in 40 of
40 runs but E2a's and E6a's (35); the drifter ends at the fail-forward in 65%
of its runs. The root CHANGELOG has every table, and CLAUDE.md the rows that missed.

`tests/test_wicked_garden_scenes.py` holds the decks and
`tests/test_wicked_garden_doors.py` the doors, the calendar and the visits; the
story has a row in every per-story test. `tests/test_finales.py` plays every
ending to its door from a new game through `tests/garden_doors.py`'s card-only
walks (since v0.27.0 T9), and walks each gate clause's door with that clause
alone unmet.

## Known gaps

From CLAUDE.md's "Deliberately deferred" list:

- **The doors harness's missed rows (v0.27.0 T10, measured, not widened).**
  The drifter ends at the fail-forward in 65% of 40 runs (band 25% or less):
  every door with nothing open offers "let it have you" beside "not yet", and
  a uniform player takes it about half the time. Her patience (`sophia_break`)
  fills in 2.5% of drifter runs (band 10-40%); a run takes 121-129 turns to its
  lock (band 130-240); and nothing ever cuts a thread with the mirror-glass
  knife. The story ships no `skills.yaml`, so its three `hard` checks play as
  `standard`. CLAUDE.md has each row.
- **No live play.** No model has narrated a Garden turn (the owner deferred
  it on 2026-12-01); the story's prose, night and morning lines and doors are
  verified by tests and the doors harness only. The 31-plate art pack is
  deferred too (see Art).
- **`mortal_threshold`, the entry location, has no plate on purpose.** It
  hosts the ten-card prologue, so a new player sees no scene art until the
  prologue ends. Six of the fourteen places have no plate.

- **Gate clauses no play can leave alone unmet** (v0.27.0 T9,
  `tests/garden_doors.py` `UNWALKABLE`). E1a-E1d's `e1_knowledge`: knowledge
  never stays under 40 to the Gate (the sequence cards alone teach about 30; a
  run that passes over every teaching beat reached 55-76 over seeds 1-20).
  E3b's and E3c's `not_forsworn`: an oath to the door home cannot sit with
  E3b's gate, and after one sworn at autonomy 55 E3c's 25 is out of reach.
  v0.27.0 T10 measures them.

(`day_09_finale` was dealt twice until v0.27.0 T2: a clock's forced card now
waits for its own day and is dealt in that day's hand.)
