# The Clockwork Dark — System Design Document

**Version:** 0.3.0  
**Status:** PR1–PR12 implemented; overhaul phases P1–P11 applied; the
engine/story separation (Overhaul II) landed  
**Last updated:** 2026-08-14

> **What this document is now.** It was written when there was one game and the
> engine *was* that game. There are four stories on disk today and the engine is
> a separate thing they run on, so read the sections below in two registers: the
> mechanics chapters describe **the engine**, and every path under
> `games/clockwork-dark/` is **the flagship's content** — one story's answer to
> a question the engine asks every story. Where a mechanism is only true of a
> story that declares it, the text says so. See
> [AUTHORING.md](AUTHORING.md) for the seam from the story author's side.

> **Reading this document.** Sections below describe systems that exist and run.
> Where something is designed but not wired, it is marked **NOT WIRED** with the
> file it lives in. That convention exists because this document previously
> described several mechanisms that were never called from any production path,
> and a design doc that describes a mechanism which does not run is how this
> codebase got into trouble. See [DESIGN_REVIEW.md](DESIGN_REVIEW.md) for the
> full record of what the overhaul found.

---

## Executive Summary

**The Clockwork Dark** is a local-first, AI-driven roleplaying game set on the frontier edge of a dying world. The player wakes in a forest beside **Edgewood**, the last comfortable village before the deep woods give way to the Marches and, further in, the Heartlands — where something called the **Clockwork Dark** is winding itself into the bones of civilization.

Unlike scripted RPGs, every scene is narrated in real time by autonomous local LLM agents. Unlike pure AI chat games, **mechanical truth lives in a deterministic engine**: dice land where the engine says they land, a choice that moves or spends anything is resolved by the engine before the next word is written, and the world's evil clock advances whether the player becomes a baker or a hero.

The game merges two proven architectures:

- **[Archives of Anubis](https://github.com/nihilistau/Achieves-Of-Anubis)** — hybrid hard engine + narrative council, RAG lore as source of truth, curse-phase escalation, speculative narrative decoding, ComfyUI/TTS integration.
- **[CosySim](https://github.com/nihilistau/CosySim)** — `AgentGovernor`, `@skill` decorator tools, SSE `StreamProcessor` tag injection, dual-agent scene pattern (`realm`), `WorldSim` background ticks, interceptor pipeline.

**Design pillars:**

| Pillar | Meaning |
|--------|---------|
| **Local-first** | A local model server (LM Studio by default; vLLM, llama-server, Ollama or any OpenAI-compatible one), ComfyUI/Grok, Voxtral TTS + ASR — no cloud dependency for core play, and every generative service off by default |
| **Engine is truth** | LLMs narrate; they do not adjudicate mechanics |
| **Agents have agency** | Storyteller and Assistant choose when to help, hinder, or stay silent |
| **Player freedom is real** | Quiet life is a valid complete experience; the main plot does not require the player |
| **The engine is not the story** | A story is a directory. Seven ship; none of them is compiled in |

**Seven stories ship** (six can be played to an ending; READ RECEIPTS is endless), chosen at launch with `launcher.py --game <slug>`. The four below are the engine's reference set; `hue-and-cry`, `the-long-con` and `read-receipts` are described in their own READMEs:

| Slug | What it is | Why it is in the repo |
|------|-----------|-----------------------|
| `clockwork-dark` | The flagship, described by the rest of this document | The story the engine was built for |
| `wicked-garden` | A fae-court bargain story, deck-shaped, meters and veils | The deck exemplar, and the second implementation of the UI plugin contract |
| `neon-city` | *NEON CITY: THE CROSSING* — a graph-shaped cyberpunk expedition on a 21-day timestamp | Proof the seam holds for a story with no doom clock and no recipes; since v0.28.0 it also carries gated roads, one-card decks and nine endings at doors |
| `dev-story` | The annotated bench | Every declaration commented, for reading rather than playing |

`drowned-carillon` was deleted. It was the flagship with different nouns, which
made it a poor proof of anything: it could not fail in a way the flagship would
not.

---

## Glossary

| Term | Definition |
|------|------------|
| **EvilTicker** | Background system that advances `evil_progress` and `evil_phase` on world ticks |
| **Awareness** | Hidden player stat (0–100) gating rumor quality, cutscenes, and spoiler filters |
| **plot_involvement** | Engine-tracked measure of how entangled the player is in the main story (0–100) |
| **story_pressure** | Storyteller-internal meter; rises with plot_involvement; unlocks harder events |
| **Storyteller** | GM agent (`clockwork_storyteller`) — narrates world, runs NPCs, tunes difficulty |
| **Assistant** | Companion agent (`clockwork_assistant`) — speaks to player; may help or withhold |
| **Hard Engine** | Deterministic Python game logic — sole authority on stats, dice, inventory, travel |
| **Soft Layer** | LLM agents, interceptors, media queue — probabilistic presentation |
| **Skill** | `@skill`-decorated function — the only way a mechanic is resolved |
| **Intent** | `{action, target}` a choice declares; the ENGINE executes it before narrating. Enums built per turn from what the engine will accept (`engine/game/intents.py`) |
| **Tag** | Inline stream token (`[IMAGE:…]`, `[STAT:…]`, etc.) parsed from LLM output |

**Evil phases (canonical):** `DORMANT` → `STIRRING` → `SPREADING` → `CONSUMING`

**Core location IDs:** `forest_clearing`, `edgewood_square`, `edgewood_bakery`, `tinker_caravan`, `millhaven_gate`

---

## World & Story Bible

### Setting: The Edgewood Margin

The known world is arranged in concentric rings of civilization and danger:

```
[Deep Forest] → [Edgewood Village] → [The Marches] → [Heartlands] → [The Wound]
     ↑                ↑                    ↑               ↑
  Player start    Quiet life arc      Whisper arc     Convergence arc
```

**Edgewood** is a scrappy frontier village: timber frames, a communal oven, a shrine to old saints nobody can name, and a road that traders use twice a season. Beyond the tree line, the forest is generous but not tame — mushrooms, game, herbs, and things that watch without moving.

**The Marches** are market towns, militia garrisons, toll roads. **The Heartlands** were once the seat of kingdoms. Now refugees speak of crops rotting in patterns, clocks running backward, and men who walk with tick-tick breath.

### Tone & Influences

| Source | What we take |
|--------|--------------|
| *The Name of the Wind* | Tinkers, oral lore, sympathy/naming as costly magic, mundane craft as dignity |
| *Dragonlance* | Mounting evil the world tries to ignore; reluctant involvement; companions with their own agendas |
| Archives of Anubis | Phase-based dread escalation; evaluator quality gate; echo of past runs |
| CosySim realm/tavern | Dual-agent banter; dice economy; living world ticks |

**Magic is grounded.** There are no fireball buttons. Magic costs Focus, material, and often a price in blood or memory. Naming something correctly matters more than shouting a spell name. The Clockwork Dark is not "a demon" — it is a **pattern** that converts living order into ticking, hungry mechanism.

### The Clockwork Dark (Antagonist)

The evil is a **metastasizing logic**: gears in wheat, brass filaments in nerves, militias that march in perfect time until they march into the sea. It does not announce itself in Edgewood. It **stains** the world inward.

The **EvilTicker** runs continuously:

| Phase | Progress | World signs (player may miss) | Agent behavior |
|-------|----------|-------------------------------|----------------|
| **DORMANT** | 0.0–0.2 | Odd dreams, one broken clock | Storyteller: pastoral; Assistant: absent or fleeting |
| **STIRRING** | 0.2–0.5 | Livestock stillborn with brass teeth; tinkers sell "ward charms" | Traders whisper; Assistant may appear as cat |
| **SPREADING** | 0.5–0.8 | Refugees, militia drafts, sympathy sickness | Forced world events rise; cutscenes unlock |
| **CONSUMING** | 0.8–1.0 | Heartlands lost; the pattern hunts names | Both agents intervene strongly |

`evil_progress` advances every world tick by a base rate modified by player inaction (slow) or proximity to Heartlands (fast). **The player is never required to stop it.**

### Story Arcs (Awareness-Gated)

Arcs and their gates live in `games/clockwork-dark/data/quests/arcs.yaml`; the gates are ordinary
quest predicates. Arcs are **monotonic** — they only ever open, never re-lock,
because the fiction cannot un-happen.

| Arc | Gate (as implemented) | Player experience |
|-----|-----------------------|-------------------|
| **Quiet Life** | default | Forest, bakery apprenticeship, festivals; Awareness stays <15 |
| **Whisper** | `caravan_arrival` seen **AND** 3 days since the FIRST one (`days_since_event` counts from the day the quest pass first recorded it, `quests["_meta"]["events_seen"]`, never from a later caravan) **AND** Awareness ≥15 | Maps sold, songs with wrong lyrics, child draws gears |
| **March** | visited `millhaven_gate` **OR** Awareness ≥25 | Militia, tolls, burned farmstead quests |
| **Convergence** | Awareness ≥50 **OR** evil_phase ≥ SPREADING | Name the wound, choose sacrifice, world-scale choices |

The caravan comes for everyone on a schedule that has nothing to do with the
player, so its arrival alone cannot be the Whisper gate — that would drag every
baker into the arc on a dice roll. What separates the two arcs is not that the
trader came, it is that the player **listened** to him.

26 quests: six in `march` and `convergence`, seven in `quiet_life` and `whisper` (`games/clockwork-dark/data/quests/<arc>/*.yaml`). Each arc is **valid**. The
game never punishes the baker for baking.

> **Caveat, measured.** Convergence's `min_phase: spreading` term is a timer, not
> a choice: it fires around in-game day 50 for every playstyle including the
> baker who never leaves the bakery. Arcs only open doors, so nothing is taken
> away — but "awareness-gated" is only half true. See DESIGN_REVIEW.md **R-06**.

### Key NPCs (Seed Roster)

| ID | Name | Role |
|----|------|------|
| `npc_maris` | Maris Hearth | Baker; quest hub for domestic arcs |
| `npc_odran` | Odran Cartwright | Caravan master; brings outward goods, inward rumors |
| `npc_ilya` | Ilya of the Nine Pins | Tinker; sells knowledge maps, sympathy charms |
| `npc_sera` | Sergeant Sera Venn | Millhaven militia; moral ambiguity |
| `npc_brindle` | Brindle | Cat that is sometimes the Assistant |

Four more people the lore already named, placed since v0.25.0. They are declared in
`games/clockwork-dark/data/world/npc_schedules.yaml` only, never in the procgen template (its
named list is drawn on the `PROCGEN` stream, so adding to it would regenerate every seed's village).
A routine is a list of hours, so each range below is inclusive ("06-18" is 06:00 to 18:59), and
each person covers the day exactly once:

| ID | Name | Where (hours) |
|----|------|---------------|
| `npc_hallam` | Hallam, the smith who mends anything but a clock | the forge 06-18; the square 19-20; asleep on Well Row 21-05 |
| `npc_nessa` | Nessa Fallow, nine, who draws gears she has never seen | the Fallow holding 06-08 and 17-20; the square 09-16; asleep at the holding 21-05 |
| `npc_wenna` | Old Wenna, eldest of the shrine's women | the shrine 06-07 and 18-21; Well Row 08-17; asleep there 22-05 |
| `npc_edrin` | Edrin Fallow, Nessa's father | the Fallow holding 05-19; asleep there 20-04 |

The doom clock moves people (`doom_effects.yaml` `npc_moves`): Ilya to the square at 0.50,
and at 0.88 Sera to the square and Edrin and Nessa to the ditch camp (`refugee_camp`). Since
v0.25.0 a move writes the override flag `npc_at_<id>` (through `apply_effect`), which outranks a
routine and stays below an event and a quest pin, and it accepts a person declared only in
`npc_schedules.yaml` (`engine/game/clocks.py::_apply_npc_moves`). Before, it rewrote only the
procgen row's `location_id`, which `npc_sim.resolve_npc` reads for a person with no routine slot,
so Ilya and Sera stayed where their routines put them, and a person with no procgen row was
skipped. An override moves a person; it does not wake them: their routine's `available` for the
hour still decides whether `npc_here` counts them. A v0.24.0 save already past 0.50 or 0.88 fired
those beats before a move placed anyone, so Ilya and Sera keep their routines there (no
migration; CLAUDE.md, deferred).

### Endings and their doors (v0.25.0)

Eight endings (`games/clockwork-dark/data/rules/endings.yaml`), each locked **by name** at its
own door and never by an id-less lock (spec §4.1; `tests/test_clockwork_dark.py` holds that no
id-less `ending_lock` remains). A door is a card in a repeatable, draw-one deck
(`games/clockwork-dark/data/scenes/`) whose `when:` stands where its person is (`npc_here`), so a
doom move or a pin moves the door with them; each door card is gated on its own ending's
eligibility, so a door and its gate cannot drift apart. The `score:` rows no longer pick an
ending; they feed only the gallery's closeness band. Each ending carries a one-sentence `tease`.

| Ending | Door (deck / card / beat) | State |
|---|---|---|
| The Hearth Holds | `the_morning_firing` / `H1_the_question` / `stay` (the bakery 04-09, Maris there) | wired (T6) |
| The Dark Keeps Its Hours | `H1_the_question` / `stay_anyway` (the Hearth's gate shut); the terminal death (`death.yaml`'s `terminal.ending`) | wired (T6; the death since T7) |
| The Long Witness | `the_count_kept` / `W1_the_list` / `give_it` (the shrine, Wenna there) | wired (T6) |
| The Counted March | `the_muster_roll` / `M1_strike_the_name` / `strike_it` (the gate or the square, Sera there) | wired (T6) |
| The Named Wound | `the_morning_firing` / `Q1_tell_her_or_dont` / `tell_her` or `say_nothing` (the bakery 04-09, Maris there; `not_yet` ends nothing, since T10) | wired (T6) |
| The Price Asked | `the_price` / `S2_pay_it` / the beat for the thing offered at `S1` (wherever Ilya is, the sacrifice open) | wired (T7) |
| The Pin and the Join | `the_join` / `J1_the_pin` / `set_it` (at the Join) | wired (T7; the pin since T8: taken on Ilya's felt, `the_ninth_pin` / `T3_take_it_or_dont` / `take_it`, which writes `nf_ninth_taken` and grants it, after `T2_pay_for_it` with the tinkers at 10; `leave_it` grants nothing; the same pin pays the price, `the_price` / `S2` / `pay_the_pin`) |
| The Stopped Wheel | `the_stopped_wheel` / `Z1_the_last_morning`, forced by the declared event `the_last_hour` (the reading at 1.0) | wired (T7) |

**The critical path** (v0.25.0 T8, spec §4.3-§4.4). Every quest stage on an ending's path that
completed on a narrative flag alone has a card that writes the flag, dealt where and when the
stage's other conditions hold: seven repeatable, draw-one decks, `the_bakehouse` (`B1`),
`nessas_drawings` (`N1`-`N3`), `the_naming` (`G1`-`G3`), `the_village_meeting` (`V1`-`V3`),
`the_levy_table` (`L1`-`L7`), `the_ninth_pin` (`T1`-`T3`) and `the_inward_road` (`R1`). Each
card is gated on its quest's stage (`quest_state` active, `stage_at_least` its index and not the
next), and every deck's `when:` ends in `any:` of its cards' own gates (plan decision 3), so a
deck is due only when a card can be dealt. `G1` also waits for `spreading` (T9 fix round 1):
`say_it_aloud`, the next stage, needs `spreading` and fails for good four days after it opens,
so a naming laid out earlier could only expire. The narrator may still raise the stages' flags; a
card-only run no longer needs it to. `the_ninth_pin`'s `pay_for_it` reads the tinkers' standing
(10), not Ilya's disposition, which only the model's patch writes.

**The levy and the press** (v0.25.0 T8, spec §5.1). Sergeant Sera Venn's levy is a hidden clock,
`the_levy` (0-6; `state.yaml` and `data/rules/clocks.yaml`): +1 the first time the militia press
is seen, then +1 at 3, 6, 9, 12 and 15 days after it. At 3 the "world moved" journal says the
clerk has started a second page; full, it forces `the_press` (not repeatable, dealt once in the
square 08:00-17:59; its `when:` names `forced_scene: the_press`, so it never schedules itself):
`P1_a_name_on_the_list`, a boy's name read off the list by a corporal of the militia (Sera herself is at the gate in those hours, so the card does not name her), answered by speaking for him
(persuasion, hard), getting him out of sight (stealth, standard) or letting it be, each moving
the militia's and Edgewood's standing. **Sergeant Venn's bargain** (`data/rules/threads.yaml`,
`seras_bargain`, a Contract) is struck at the gate 08:00-10:59 while the conscription list is
open: a night on the wall inside three days for one Edgewood name off the list. Discharged at the
gate 22:00-03:59 it pays militia +6, costs 20 stamina and writes `stood_the_wall`, which The
Counted March's `served` reads; unpaid on its day it breaks (militia -8). Every number was a first
value; v0.25.0's balance pass (T10, `scripts/simulate_doors.py`, seeds 0-39) measured the press
dealt to the `marcher` in 28 of 40 runs, median day 27.5, inside the levy's band (day 24-40,
written from the first measurement's median, day 32), and changed none of them.

### The Assistant (Lore)

The Assistant is **not** a UI tutorial. It is an entity (or entities) that the Storyteller also cannot fully control. In Edgewood folklore they are the **Grey Wanderer**, the **Cat Who Knows**, the **Tinker’s Shadow**. They may:

- Offer a true hint disguised as nonsense
- Withhold help to test the player
- Appear in a form suited to trust level and plot_involvement
- Contradict the Storyteller (rare; high drama)

Agency parameters live in engine state and drift over sessions.

---

## The Two Agents

> **Identity is declared, not compiled.** `clockwork_storyteller` and
> `clockwork_assistant` were Python literals for the project's whole life. They
> are now rows in the flagship's own `games/clockwork-dark/agents.yaml`, and the
> engine resolves an agent's id through
> `engine/agents/roster.py::agent_id_for_role`. The literals survive only as the
> fallback for a story that ships no roster — which no shipped story is, so the
> fallback path is exercised by tests and by nothing else. They remain canon ids
> and must not be renamed.
>
> A roster says more than a name: which voices an agent owns, what it may read,
> what it may write, what it may write *only with a reason*, and which model
> profile it runs on. That is what lets The Wicked Garden run a world agent
> holding ten voices beside a character agent holding three, each barred from
> the other's secrets — a cast no string constant could describe. The
> plan → negotiate → commit turn that arbitrates between them is
> `engine/agents/pipeline.py`.

### Storyteller (role `world`; the flagship declares it as `clockwork_storyteller`)

**Role:** Game Master, narrator, NPC chorus, difficulty tuner.

**Inherited from:**
- Anubis: Director + Proposer draft loop, Evaluator retry, RAG lore injection, curse-phase tone
- CosySim: `realm_director` JSON response contract, `AgentGovernor`, governance context

**Capabilities:**
- Describe scenes, voice NPCs, present 2–4 choices
- Request skill checks and combat via **required tools** (cannot fabricate outcomes)
- Adjust `story_pressure` — spawn harder encounters, grant mercy, trigger cutscenes
- Query full evil state via `query_evil_state` (player never sees raw numbers)

**Agency knobs** (stored in `GameState.storyteller_mind`):

```python
intervention_willingness: float  # 0-1: likelihood of forcing plot events
cruelty_bias: float              # 0-1: harsher consequences on failure
reward_generosity: float         # 0-1: loot, rep, mercy
patience: float                  # 0-100: low → more aggressive world events
```

**Output contract.** A **JSON Schema**, not a prose instruction — built per turn by
`engine/llm/schemas.py::storyteller_turn_schema` and sent as
`response_format: {"type": "json_schema"}`.

```json
{
  "narration": "Second-person prose, 220–1400 chars…",
  "choices": [
    {"id": "a", "text": "Follow the smoke toward Edgewood", "hint": "safe",
     "intent": {"action": "travel", "target": "edgewood_square"}},
    {"id": "b", "text": "Ask her what she meant by that"}
  ],
  "npc_voices": [{"npc_id": "npc_maris", "line": "…"}],
  "ledger_delta": {"facts": [], "names": {}, "npc_disposition": {}, "promises": []}
}
```

`npc_id` is an **enum built per turn from the NPCs actually present**, so voicing
someone who is not in the room is unsampleable. `minItems: 2` on `choices` makes
the zero-choice soft-lock unreachable. `minLength`/`maxLength` state the length
rubric the evaluator was scoring against silently.

### The mechanic lives in the choice

**`intent` is how a narration turn changes the world**, and it is the same trick
as `npc_id` applied to actions. `engine/game/intents.py::legal_intents` builds a
catalogue every turn from what the engine will *actually accept in this exact
state* — the roads that leave this location plus any hidden path foraging has
opened, the configured rest kinds, the food actually in the pack, the story's
declared skills, what a vendor standing here will sell and can be afforded, the
quest flags the current stage allows. A road may carry its own gate (v0.28.0:
`requires:` on a connection, one reader, `locations.road_refusal`): a road that
refuses is left out of the enum, and a stale choice to it is refused in the
road's own sentence. The schema turns that into one branch per
verb, discriminated by a `const` action, so **an unreachable destination is
unsamplable rather than merely wrong.** Branching matters: a flat `action` enum
beside a flat `target` enum would make `{"action": "travel", "target":
"persuasion"}` legal grammar.

A choice with no mechanical consequence declares no intent — pure conversation
stays pure — and `intent` is never required. A story the engine can honour
nothing for gets **no `intent` property at all**, so its grammar and its payload
are byte-for-byte what they were.

The order of a turn is what makes "never invent an outcome" achievable:

1. The player picks a choice. `resolve_player_intent` reads the intent off it.
   Typed text carries **no intent at the route**, for every story: nobody wrote
   an option for it, and the route never accepts a client's `intent`. A phone
   story (`paths.social`, v0.23.0 addendum 4 §3) reads the typed line LATER, on
   the server, in `default_scene._run_world_turn` -- the turnstile and the turn
   lock held, the inbox drained -- against what the engine offers at that
   moment (`engine/social/typed.py::intent_for`): one offered activity or room
   move by a conservative, closed matcher, or in a scene a topic move or
   `talk`, each re-checked against `legal_intents`, so it never comes back as a
   refusal; otherwise nothing, and the line is narrated only. It never infers a
   venue, a closer, a plan, a promise, an approach, work or a phone action. Its
   receipt carries `typed: true` and the narrator's line "The player said this;
   the engine read it as: ..." (`typed.mark`); the line itself is play text,
   never logged.
2. `run_turn` executes it **before anything plans or narrates**, through the
   ordinary skills (`GameEngine.move_to`, `checks.resolve`, `survival.rest`, …),
   so every write still funnels through `effects.apply_effect` and
   `clock.advance_time`.
3. The receipt goes into the **MECHANICAL RESULTS — AUTHORITATIVE** block of the
   narrator's first prompt. The model is *told* the outcome and asked to render
   it.

Legality is re-checked at execution against the live state, because an intent is
written on turn N and run on turn N+1 and the world moves in between. **A refusal
is engine-authored and reaches the prose**: it is rendered as an explicit "this
did NOT happen, and here is why", never as silence. The one sentence a player
must never read is that they walked somewhere they did not.

**Gone from the contract, deliberately:** `stat_changes`, `items_gained`,
`items_lost`, and `skill_check` with its `dc_mod`. The model used to be asked for
all four and the engine threw all four away, so the only thing they did was
create an incentive to try. The parser still tolerates the old keys on input
(`engine/agents/storyteller.py::parse_storyteller_response`) so a model trained
on the old prompt cannot crash a turn — but nothing reads them.

**`tool_calls` is not in the contract and never was reachable.** The schema sets
`additionalProperties: False` and declares no such property, so with the grammar
on a tool call cannot be sampled; nothing sent a tool manifest either. For most
of the project's life this was the *only* documented way for a turn to change
anything, which meant travel, dice, rest, food and trade were dead in real play —
a player chose "Follow the smoke toward Edgewood", the model narrated the walk,
and the save still read `forest_clearing` with the stamina untouched.
`scripts/simulate.py` never noticed because it calls engine methods directly, and
every mock LLM in the suite emitted a `tool_calls` key no real model could send.
The dispatcher survives (`execute_tool_calls`) for the Assistant, and because
the intent path shares its receipt shape; the channel a player's choice travels
is `intent`. **Narration executes no `tool_calls` on any config** (v0.19.0):
until then `run_turn` handed any array a reply carried to the dispatcher, which
the grammar made unsamplable but `structured_output: off` did not.

`structured_output` is a ladder (v0.19.0, docs/MODEL_SERVERS.md): the full
schema, valid JSON of any shape, or no grammar, in the server's own wire form;
`auto` probes once per process and caches the answer. Small quantized models
often ignore schemas entirely, so the brace-counting JSON scanner stays in
place as the fallback. Without the full schema on the wire the prompt carries
it as a format block, and `schemas.conform` holds the reply to it: a choice
whose intent the engine did not offer is dropped whole, so it is never offered
and never run. Rule 1's second half -- an intent gone illegal by the time it
runs is refused in the prose -- holds on every rung, at execution.

**Quality gate:** Lightweight Evaluator (Anubis pattern) scores tone, lore fit,
length, choice count, and — weighted heaviest — mechanical claims made without a
matching tool receipt. If score < 0.6, one retry with feedback. The retry rolls
back through `engine/game/transaction.py::StateTransaction` first: a draft the
player never saw must not keep its side effects.

### Assistant (role `companion`; the flagship declares it as `clockwork_assistant`)

**Role:** Player-facing companion; voice/text channel; optional STT listener.

**Reframed from** CosySim `realm_assistant` — **no fourth-wall**. The Assistant exists *in-world* as ambiguous folklore made real.

**Capabilities:**
- Short replies (1–3 sentences) via speech bubble UI
- `grant_hint`, `reveal_lore`, `change_form` as optional skills
- Push-to-talk STT → Assistant processes intent, may relay to Storyteller
- Emit `[VOICE:whisper]` / `[VOICE:urgent]` for TTS styling

**Agency knobs** (`GameState.assistant_mind`):

```python
trust_level: float           # 0-100: rises with player kindness, honesty
help_probability: float      # 0-1: roll each request for help
current_form: str            # cat | wanderer | child | tinker | reflection
appearance_schedule: str       # hidden | rare | common | desperate
```

**Information asymmetry:** Assistant never receives full `evil_progress`. It receives `hint_tier` derived from trust and plot_involvement — preserves mystery.

### Agent Interaction

```mermaid
sequenceDiagram
    participant P as Player
    participant E as Hard Engine
    participant S as Storyteller
    participant A as Assistant
    participant M as Media Queue

    P->>E: choice (id + its declared intent)
    E->>E: execute the intent — move_to / checks.resolve / rest / trade
    E->>S: GameState snapshot + MECHANICAL RESULTS receipts
    S-->>S: narrate the outcome it was handed
    S->>M: tags IMAGE VOICE CUTSCENE
    S-->>P: narration + choices (SSE stream)
    E->>A: optional context (trust tier)
    A-->>P: companion line (may be empty)
```

Both agents share the **CosySim interceptor pipeline** but use different model profiles and skill manifests.

---

## Player Experience Loop

```
1. SESSION START
   └─ ProcGen seed → forest_clearing → character creation (archetype, name)

2. TURN LOOP
   ├─ Player selects choice / free text / voice
   ├─ Engine: validate action, apply movement/craft/trade preconditions
   ├─ Storyteller turn:
   │    ├─ PRE interceptors inject lore, evil tone, state
   │    ├─ LLM streams narration (speculative draft → refine)
   │    ├─ REQUIRED tools resolve checks/combat
   │    ├─ POST interceptors: TTS, ComfyUI queue, stat tags
   │    └─ Evaluator quality gate
   ├─ Assistant turn (probability roll, drawn from the seeded ASSISTANT stream):
   │    └─ May speak, change form, grant hint — or stay silent
   ├─ Quest evaluation (every turn, idempotent, engine-only predicates):
   │    └─ observe → unlock arcs → start eligible → advance/fail/complete
   ├─ Ledger: record the turn, meet whoever is present, decay facts,
   │    expire promises, summarize anything evicted from the buffer
   └─ Autosave + append transcript

   The world tick (EvilTicker + schedules) runs at the TOP of the turn, and
   only when world.tick_interval_seconds of real time has passed. Everything
   else moves the clock through engine/game/clock.py::advance_time as a cost
   of the action that spent the hours.

3. MILESTONE EVENTS
   └─ evil phase shift, Awareness threshold, location first-visit
       → CUTSCENE tag → ComfyUI video → letterbox UI + captioned TTS
```

### The social system (v0.22.0)

A story that declares `paths.social` (READ RECEIPTS; docs/AUTHORING.md
§3.15) is played on a phone, and its people are the engine's, not the
model's. `engine/social/` holds the whole system, and a story without the
key imports none of it. **The population** (`population.py`) is lazy and
seeded: a person is a pure function of the seed and an index, drawn from
`population.yaml`'s tables (and their app's `culture`) whenever needed and
never stored; only what happens between them and the player is kept, per
person, in `state.social["people"]`. **Behaviour** (`behaviour.py`,
`messaging.py`) is an archetype's numbers -- reply, ghost and opener
chances, initiations, double texts -- run as events at exact in-game hours
on one queue (`events.py`) walked inside `clock.advance_time` (below), with
a `daily` event at 04:00 for every module's morning step. **Conversations**
(`convo.py`, v0.23.0) are episodes: while one is going a reply is due at the
minute the player's message was sent (no reply latency at all); a person who
is not available (their schedule and phone habits) reads at their next
available hour; the ghost and reply draws are made once per episode start;
and an episode ends at a natural point, nudged by its drawn length, the
person's energy and their next schedule boundary, never by a fixed gap.
Time moves only by what the player does (`wait`, and the world's actions).
**Matching** (`apps.py`, `matching.py`) is a deterministic compatibility
and one like-back draw per pair. **Relationships** (`relationships.py`) are
stages behind gates of willingness (`growth.yaml` `willing:`, which reads
depth, warmth and trust), exchanges and good meet-ups (no gate reads days),
closeness bands, interest, mood, cold spells, fading and arcs; the model
moves warmth and trust only within `regard.per_reply` and a day's cap, and
asks for anything else only as a **proposal** the engine re-checks.
**Media** (`media.py`), **plans and in-person scenes** (`plans.py`,
`scene.py`; v0.22's `meets.py` is gone since v0.23.0) and **the games**
(`games/`) are decided by the engine from budgets, the stage, willingness
and a draw;
the model words the message that carries them, and ComfyUI or a TTS server
renders them only if the owner turns one on (docs/MEDIA_SERVERS.md). Every
write is a `social_*` effect (rule 3), every draw a named `SOCIAL_*` stream
(rule 4), and the agreement checks (`agreement.py`) hold every voiced reply
to what the engine holds (the third audit question: does the prose agree
with the receipt).

### The phone turn (v0.22.0) and the world turn (v0.23.0)

**Two layers, one clock (v0.23.0, spec §8.2-§8.5).** A phone story's pacing
is the player's own: in-game time moves only by what they do -- a phone
action's cost, a `wait`, or a WORLD action. The world is the engine's
ordinary narrated turn (`player_choice`), opened for a phone story in v0.23.0
and refused only while the phone is up (`state.social["phone_up"]`: any phone
action picks it up, the phone verb `put_down` puts it down). Its own verbs
are `do {activity}` (`data/world/activities.yaml`: minutes, or until the
morning, the evening or the end of the player's work band) and `go {to}`
(the venues, homes and registry office, which have no edges: an action's
travel minutes, then the `social_go` effect), both system-only skills that
`execute_intent` resolves as the system (`intents.SOCIAL_WORLD_ACTIONS`). A
long activity (`interruptible`) advances event by event through
`clock.advance_time` and stops at the first notification that may wake the
player, so a promise into the work band lands mid-shift and the player may
text and carry on; asleep, only a promise or a late-night person's message
wakes them, and only with "wake me for messages" on. The narrator is told
where the player is and the buzz -- how many notifications and whose names,
never their words (`world.narration_block`, through the `SocialWorld`
directive).

A story declaring `paths.social` (READ RECEIPTS) is played on the phone
through phone actions: the player presses the phone, and each press is a
`phone_action` -- a structured `{action, target, args, text}` intent checked
against `engine/social/intents.py`'s catalogue, rebuilt from the live state,
and executed by a system-only `social_*` skill (rule 1; the typed words are
payload). Its turn has two parts. The MECHANICS part
(`engine/social/turn.py::run_mechanics`) runs under the run's turn lock,
held briefly, with no admission and no model call: it executes the action
(a receipt, or a refusal in the engine's words) and emits a `turn_update`
with no narration and the state's `phone` block (its first step applies
whatever waits in the run's inbox). The VOICING part -- the people's
replies, written by the model -- is a separate pass the player never waits
for (`engine/social/voicer.py`, v0.22.0 T14), requested once the action has
released its lock when anything is due. The call (`engine/social/voicing.py`,
T13): `snapshot_of` copies one person's thread under the lock, and `voice` --
pure over that snapshot, writing nothing -- composes the prompt
(`texter.md`'s persona section as the system message, then eight blocks from
stable to volatile, v0.23.0 T7: who they are now, your story together, what
they know, what is still open, you and them, this conversation, right now,
format), trimmed to a window derived per call (the binding's context less the
reply mode's cap, degraded under `social.voice.window_tokens`), calls the
`texter` profile with the mode's `max_tokens` and a per-call schema, checks
the reply (`agreement.check`), retries
once with a one-line correction, drops what still disagrees, or falls back
to the story's own seeded line, which proposes `regard.fallback`.

**The voicing pass** (`engine/social/voicer.py`, spec §16.2-16.5). A pass
is bound to the session OBJECT and its build (`GameSession.epoch`), never to
its id: before admission, before its snapshot and before every commit it
checks that this very object is still its store's live run, of that build,
and not ending -- and ends, committing and saving nothing, when it is not
(a resume, a sweep, an end). Since v0.23.0 (T8, spec §20.1) it works ONE
MODEL CALL AT A TIME, each holding the run's narration turnstile
(`GameSession.narration_turnstile`, `engine/social/turnstile.py`), which it
only TRIES: held or wanted by a world turn, the pass answers `deferred` --
not an attempt -- and is re-queued on `social.voice.commit_retry_ms`. Hosted,
each call is ADMITTED before it marks
anything (`admit_turn(label="voice", account=<owner>)`, a short
`social.voice.admit_wait_seconds`, a deadline and the pass's cancel); busy,
it is re-queued with backoff and dropped after `social.voice.max_attempts`
-- but an OPEN episode's due reply is then committed as its templated
fallback, never left silent (`commit_open_fallbacks`, also at the pass's
deadline). Under the turn lock (tried, never waited for) each call reads
the ONE next person by priority, up to `social.voice.max_per_pass` calls a
pass, copies their snapshot and MARKS those messages in `session.voicing`
-- in memory, never in state or a save, so a save reloads with them simply
due. It calls the model holding no lock (`session.typing` names the thread
meanwhile, read by every payload built then), and commits each reply under
the lock, re-validated against the live state: still wanted, proposals
legal now, the state-dependent agreement checks re-run; then one
transaction of effects (`social_voiced`, the regard -- a fallback's too --
the facts, each proposal), a save at the pass's last commit, and a
`phone_message` push through `FlaskScene.emit_to_session`, which runs the
hosted room check first. A commit that cannot get the lock parks its reply
in the run's inbox (`engine/social/inbox.py`, never saved) for the next
holder. The due messages of a person who left (unmatched, blocked, ended)
are withdrawn the first time the voicer sees them (`voiced: "withdrawn"`,
no words, out of the payload), so nothing is voiced into a closed or
reopened conversation. A hosted pass with nothing due or parked takes no
narration ticket. At most one memory job follows -- a closed conversation's
recap, or the fold of a person's oldest recap into their story -- written
off the lock (a pass with only that to do asks no ticket). The
scheduler is one per process: a bounded queue (`social.voice.queue_max`),
one entry per session object, `social.voice.workers` threads; the store's
release cancels a gone run's passes, a hosted drain cancels every pass and
waits for those still finishing, and hosted, a socket closing cancels the
passes of the runs whose room it leaves empty; a request that lands while a
cancelled pass is still in its call queues a fresh pass when that one ends. `voicer.run_until_quiet` runs the same pass on the caller's
thread with no scheduler and no admission, for harnesses.

**When the phone saves** (`engine/social/saves.py`, v0.22.0 T10). Every
phone save goes through `saves.save_now`, made holding the run's turn lock,
which refuses -- writing nothing -- a session an admin is ending (checked
FIRST, before anything is written, so a purged folder is never re-created)
and, hosted, an account `owner_open` says is closed: the two checks a
turn's save and `SessionStore.owner_write` make. Then it spills each
thread's messages past what it keeps (`archive.keep_for`, since v0.23.0 T9
fix round 2: the conversation going on in it, what the player has not read,
its last turn as far as a reply reads it, and one screen, `social.state_messages`, for the thread the player has open;
any other thread `social.closed_thread_tail`, 0) to the save directory's
`phone_archive.jsonl` (`engine/social/archive.py`: appended first, then
taken out of state through `social_message` `op: archive`; a crash between
leaves a duplicate line, dropped by id on read; a message still waiting for
its words never moves) -- and, since v0.22.0 T26, a dead or left-behind
thread's every message, a stamp of its last one kept for the readers --
cuts each swiped-only person to the swipe and forgets answered requests
past `social.requests_kept` (`saves.compact`), and calls
`default_state._autosave`, which writes a phone story's `save.json` compact, its
slice packed (`engine/social/packing.py`: a message's decision without its
default fields, a message's own `thread_id` and a media row's default fields
left out, each put back exactly on load). A save happens
at once inside the mechanics action after a match, a stage change or an
ending (the effect's result carries `save_reason`; the transcript line
names the phone action); otherwise the action marks the run dirty and the
dirty timer (`DirtySaver`, one thread and a heap per process) saves it
`social.autosave_seconds` later -- after checking liveness (the session's
own store still holds this very object, of the same build `epoch`, not
ending) and trying the turn lock without waiting (busy: again in a second),
with no transcript line. A run taken out of the store for good (the idle
sweep, hosted one-run-per-account) is flushed first (`flush_taken`), a
resume first flushes the live run of that save if its lock is free (so the
resumed run loads it; one mid-turn is skipped), a failed write leaves the
run dirty for the timer's retry, and
local shutdown (`atexit`) and a hosted drain flush every dirty run whose
lock is free (`flush_all`, which cancels the voicing passes first). A
voicing pass saves at its last commit, under that commit's lock. An admin's `end`/`end_owner` never flushes. A
harness store declaring `keeps_nothing` schedules nothing and writes
nothing. `engine.session.store.release_turn` is the one way a turn lock is
let go (it runs a waiting `end_after_turn`).

**Away and resume** (`engine/social/away.py`, v0.22.0 T16, spec §15).
Inside a session the phone's clock moves only by the player's actions (the
wall-clock tick is off; `wait` passes time on request). A new run is born at
19:00 on day 1 (`creation.yaml`'s `start_hour`, given to the new `GameState`
by `procgen.new_game_state`: a birth, no hour advanced; a story with no phone
may declare its own, as THE LONG CON's `entry.start_hour: 15` since v0.29.0,
and every other story keeps 08:00). Since v0.23.0 the default is `social.away.mode: none`
(spec §3.6): a returning player picks up at the same in-game minute, and
the lock screen shows what was waiting. Under `mode: real` (kept as an
option), when the player comes back -- `SessionStore.resume`, after
`_build` and before the resume frame, under the run's turn lock -- the time
they were gone passes as ONE `clock.advance_time`: the real seconds since
`state.social["last_active_wall"]` (stamped by every mechanics action and by
the advance itself) times `social.away.rate`, capped at
`social.away.max_hours` (72), fractional hours kept; `none` advances nothing. The advance is recorded in the transcript as
`{kind: away, hours, real_seconds}` and saved at once, so a second resume
of the same save adds only the minutes between, never the absence twice, and
a wall clock that went backwards adds nothing. The resume frame
(`default_state.resume_opening`'s phone branch) is the lock screen: no
narration, no choices, and what arrived after `away_since` (the in-game hour
the absence began, cleared by the next mechanics action) -- "While you were
away: 5 messages from 3 people, 1 new match, 1 match expired" -- with the
notifications. A resume or a socket's `join_session` requests a voicing pass
(`default_scene`), which enters the queue under its normal rules.

**Why the away advance does not break R-03.** R-03 (DESIGN_REVIEW.md) was a
world that moved on the wall clock, so what happened depended on how long a
menu sat open rather than on the player's choices. The away advance is one
recorded input at a defined moment -- the resume -- written to the
transcript with its hours; a replay from the inputs reproduces it, and its
events run inside `advance_time` exactly as a `wait` of the same length
would. Within a session nothing moves on the wall clock.

**Memory: one per person** (`engine/social/memory.py`, v0.22.0 T12; per
person, not per thread, since v0.23.0 T6, spec §7). The storyteller's
ledger is one memory per run; the phone keeps one per PERSON,
`people[pid]["memory"]`, whatever app the conversation is on, and nothing
crosses between people. It holds `current` (the open conversation, both
sides, every app, word for word: `note_spoken` from `social_message` and
`social_voiced`), `bridge` (how the last one ended), `episodes` (each closed
conversation's recap, at most `social.memory.episodes_kept`), `story` (the
oldest recaps folded in, at most `story_words`), `open` (follow-ups the
person will raise when due), and `canon` (what they shared about
themselves -- a reply's checked `shared` facts, an arc's reveal from
`behaviours.yaml`'s `canon:` -- bounded at `social.canon_max`, the oldest
folded into the story), `knows` (what they learned about the player,
bounded at `social.knows_max`), `told` (the player's contacts named to
them, recorded as messages leave state for the archive, read by
`agreement.view_from_state`) and `history`. A thread keeps only its
messages. A conversation that closes waits in `recap_due` until the
voicing pass recaps it: the view copied under the turn lock, the archive
read off it for the episode's messages the spill took, one
`summarizer.summarize_with` call -- the call the ledger's `summarize` also
makes, its own bytes unchanged -- over `prompts/episode_recap.md` on the
`small` profile (a utility call: hosted, a busy lane is the deterministic
fallback, built from the engine's facts), committed under the lock and
refused as stale if its row was recapped already. Every write is a
`social_memory` effect. `memory.budgeted` fits the voice prompt (§12.4).
The voicing pass writes both: a reply's facts at its commit, and at most
one recap or fold per pass, after its replies.

---

## Game Mechanics (Hard Engine)

All mechanics live in `engine/game/`. They are reached **only** through the
`@skill` registry — and in real play only through a choice's declared `intent`
(`engine/game/intents.py`), which the engine executes before narration. See
*The mechanic lives in the choice*, above.

### Player Stats

| Stat | Range | Notes |
|------|-------|-------|
| **HP** | 0–max | Death threshold only — see Death, below. Wounds carry the weight |
| **Stamina** | 0–cap | Travel and labour spend it; **only rest restores it** |
| **Focus** | 0–max | Sympathy, naming, craft precision |
| **Reputation** | per-faction | Edgewood, merchants, militia |
| **Craft** | 0–100 | Baking, herbalism, tinker repair |
| **Awareness** | 0–100 | **Hidden** until ≥20 (then "something feels wrong") |
| **Grit / Agility / Wits / Presence** | 3–18 | Core attributes; skill checks derive modifiers from these |
| **Hunger** | 0–100 | 2/hour. `peckish` 40, `hungry` 60 (−20 stamina cap), `starving` 85 (−1 hp/hour, −2 to checks) |

Stamina has an **effective cap** below `max_stamina` while hungry. A player at
100/100 whose real ceiling is 80 has no way to read that off the raw numbers, so
`hunger_stage` and `stamina_cap` are both in the client payload.

### Survival & Rest (`engine/game/survival.py`)

Awake stamina regeneration is **zero, on purpose**, and the knob is in
`games/clockwork-dark/data/rules/survival.yaml` so the decision is visible in data rather than implied
by an absent line of code. Rest is the only thing in the game that raises
stamina, and it costs hours — which is what the evil clock eats. Stopping to
sleep is the most expensive safe thing you can do, and it has to stay that way.

Rest never refuses. A bed you cannot reach downgrades to sleeping rough (a
survival check, worse outcome on a failure). **Any location gate on rest
rebuilds the soft-lock**; see DESIGN_REVIEW.md issue R-04.

Hunger is a story's to turn off. A story with its own `survival.yaml` sets
`hunger.per_hour` and `max` (THE LONG CON declares 0 and 0 since v0.29.0: nothing
there is food); a story with no such file still accrues the engine default of
2/hour (The Wicked Garden and Dev Story; docs/GOVERNANCE.md).

### Dice & Skill Checks (`engine/game/checks.py`)

- Standard: `d20 + itemised modifiers vs DC`
- **The model never supplies a DC.** It names a difficulty *band*; the engine
  derives the number from `games/clockwork-dark/data/rules/skills.yaml`:
  `trivial 8 · easy 10 · standard 13 · hard 16 · severe 19 · legendary 22`
- Skill taxonomy (seven): `persuasion`, `stealth`, `sympathy`, `lore`, `craft`,
  `survival`, `nerve`
- Modifiers are **itemised** in `CheckResult.modifiers` and the deltas sum to the
  number applied to the die: stat modifier, archetype affinity, situational rows
  (darkness, exhaustion, starvation, evil phase), open wounds, timed effects.
  The receipt shows the whole arithmetic, which is what makes an engine-resolved
  failure feel fair rather than arbitrary.
- Four degrees by margin: `crit_success` (+10), `success` (0), `partial` (−4),
  `failure`. **Partial is not success.**
- Natural 20 draws a boon, natural 1 a complication, both from
  `games/clockwork-dark/data/tables/*.yaml` — never LLM invention. Advantage reads the *kept* die, so
  it genuinely buys a second chance at the boon.

### Conflict as a scene, not a combat system (`engine/game/encounter.py`)

There is no initiative order, no armour class and no per-round turn loop —
those would contradict the "no fireballs, no MMO combat spam" pillar and turn
every roadside argument into a five-minute minigame. A conflict is a **scene**:
one to three contested checks against a threat's `resolve`. The player picks an
*approach* (talk, fight, sneak, pay, walk away) and the engine resolves it
through `checks.py` like everything else. `flee` is merged into every encounter
by `games/clockwork-dark/data/encounters/rules.yaml`, because a scene with no legal exit is a
soft-lock.

Approach availability is **engine-authored**: anything the player cannot pay for,
cannot reach at this hour, or lacks the item for is simply absent from the list,
so the narrator is never in a position to offer a choice the engine will refuse.

Consequences are **wounds**, not hit points: *"a knife-line across your forearm,
−2 to craft until day 9"* survives into the next scene and reads back into
narration for free.

### Death (`games/clockwork-dark/data/rules/death.yaml`)

Death is a **setback**, not a game over. You wake in Edgewood Square ten hours
later at 35% hp, half your purse gone, carrying a −2 wound that takes five days
to close — and the evil kept its own hours the whole time you were down.
`state.ended` is set in exactly one case: a *second* death while the world is
already `consuming`, when there is no longer anyone left to come out and fetch
you. Since v0.25.0 the legacy terminal locks the ending its story names
(`terminal: {phases, flag, ending}`), so that second death shows that ending's
epilogue; one that names none still shows no epilogue. The flagship names the
fail-forward: the second death in `consuming` locks The Dark Keeps Its Hours
and shows its card. A story whose terminal
death is some other condition declares `terminal: {when, ending}` instead —
docs/AUTHORING.md §3.5.

### Crafting & Professions

Recipes exist in `games/clockwork-dark/data/recipes/*.yaml` and items in `games/clockwork-dark/data/items/*.yaml`. Buying
and selling run through the `trade` skill against `games/clockwork-dark/data/economy.yaml`.
`craft_item(recipe_id)` is a real skill
(`engine/skills/builtin/mechanics.py`, `tests/test_craft.py`): refusals —
unknown recipe, wrong station, missing tool, short of inputs — come **before**
anything is spent; the hours and inputs are then consumed on the attempt, pass
or fail; the outcome is resolved by `checks.resolve` on the recipe's declared
band with degrees (a crit adds one to the batch, a partial wastes some, a
failure falls back to the recipe's declared salvage). `list_recipes` tells the
narrator what could be attempted here and what it needs. A player reaches it
through the `craft` intent verb (v0.15.0, `engine/game/intents.py`), whose enum
is `mechanics.craftable_here` — the recipes that pass `craft_item`'s own
refusal rule right now — and which is absent when nothing is craftable.

### Inventory schema (v0.1)

```python
{id: str, name: str, qty: int, tags: list[str]}
```

Stored as `InventoryItem` in `GameState.inventory`.

### Economy & Trade

- Each location has supply/demand tables
- `trade(action, item_id, npc_id)` — prices from engine, not narration
- Caravan events bring Odran and a rumour attributed to him (the legacy `goods:` list was read by nothing and is gone, v0.25.0)

### Travel

Location graph (not grid). Each edge has `travel_time_hours`, `danger_dc`, `awareness_delta`.

The flagship's map (`games/clockwork-dark/data/world/locations.yaml`), by ring,
with each road's `danger_dc` (0 is a door, which no encounter can come from):

```
Ring 0  the deep forest
  forest_clearing ─6─ deeper_forest ─10─ old_barrows ─10─ tunnel_entrance
        │  └─6─ herb_glen ─6─┘    └─6─ charcoal_burn
        └─12─ the_works          (SECRET: known once the sealed seam is solved)
Ring 1  Edgewood
  edgewood_square ─8─ forest_clearing, ─6─ charcoal_burn, ─6─ fallow_farm,
                  ─12─ millhaven_gate; doors (0): bakery, caravan, shrine,
                  forge, Well Row
Ring 2  the Marches
  millhaven_gate ─10─ toll_bridge ─10─ burned_farmstead ─10─ refugee_camp ─10─ millhaven_gate
                 doors (0): market, barracks
Ring 3  the heartland road
  toll_bridge ─14─ heartland_road ─14─ the_join   (SECRET: known once the road is measured)
```

Each edge carries `hours`, `danger_dc`, `awareness_delta`; the two directions may
differ (the return legs into the square and the gate carry their own numbers). Each
location carries `evil_multiplier` in three bands (hearth 0.25-0.4, mid 0.8-1.2, deep
1.6-2.2; the file's header). A secret place (`secret: true`, `known_when:`) is offered,
drawn and named only once `locations.is_known` holds; its spoiler row
(`data/rules/spoilers.yaml`) masks its name in the prose until then.

`move_to(location_id)` validates stamina, spends it, advances the clock through
`clock.advance_time`, applies `awareness_delta`, and rolls the encounter table
off the edge's `danger_dc`. Since v0.25.0 every road has a band in
`data/encounters/` (forest, road, village, marches, wood, barrows, toll_road,
heartland, works); the five new bands' numbers are first values, measured in
the release's balance pass. Measured before v0.25.0 on the one dangerous edge
then in the graph (`edgewood_square ↔ millhaven_gate`, `danger_dc: 12`):
**0.42–0.89 per leg** depending on hour and evil phase (`scripts/simulate.py`).

An unresolved scene is not overwritten by walking away from it. Travel always
completes; the road does not get to hand you a second problem while the first
is open.

### Awareness System

Awareness rises from:

| Source | Delta |
|--------|-------|
| Hear rumor (verified) | +3 to +8 |
| Witness anomaly event | +5 |
| Travel inward | +2 per ring |
| Assistant hint (true) | +2 |
| Ignore 3 consecutive anomaly hooks | -1 (denial) |

Gates:

- **Rumor quality:** low Awareness → vague unease; high → names, places, dates
- **Cutscenes:** `[CUTSCENE:…]` only if Awareness ≥ threshold
- **Assistant forms:** `reflection` form locked until Awareness ≥40

### The World Clock (`engine/game/clock.py`)

**One writer.** `advance_time(state, hours)` is the only function permitted to
move world time. `world_day`, `world_hour` and `time_of_day` are **derived
read-only properties** of a single float, `world_clock_hours`.

This is the most consequential correction in the project's history. Time used to
live in two independent ints advanced by `state.world_day += int(days_elapsed)`,
and the only production caller passed `0.25`. `int(0.25) == 0`, so the calendar
never moved and the evil ticker was multiplied by an elapsed time of zero for
the entire life of the codebase. Every system downstream of the clock — evil
progression, hunger, timed-effect expiry, wound healing, NPC schedules, quest
deadlines — was dead in the same way, and **no balance constant in this document
had ever been observed against a clock that runs.**

Everything that consumes elapsed time hangs off `advance_time`, so it cannot be
bypassed by a caller who forgets a step. Death handling re-enters the clock
(unconsciousness costs hours), which is why there is a thread-local re-entrancy
guard: unguarded, each nested call ran the death check again and the calendar
ran away — measured jumping day 2 to day 123 in a single 8-hour step.

The phone's exact-time events (v0.22.0) hang off it too: after every other
world pass and before the death check, a story declaring `paths.social` has
`engine/social/events.py::advance` apply every queued social event now due,
in `(at, seq)` order, each through `apply_effect`, bounded by
`social.max_events_per_advance`. A story without `paths.social` imports no
social submodule there; a declared story whose submodule fails to import
logs one ERROR (`engine.social.import_fault`) rather than passing silently.

### Forks (`engine/game/fork.py`, v0.26.0)

A fork is a headless copy of a run, stepped with no model, for the
counterfactuals (v0.26.0 item 4) and Studio's what-if. `fork.capture(state,
ledger)` serialises the state (`to_save_dict()`) and the ledger (`to_dict()`)
into a `PreTurn`; `fork.fork(pre)` rebuilds both (`GameState.from_dict`,
`StoryLedger.from_dict`) under a new session id (`fork-<hex>`), so a fork
carries its own ledger and never reads the live one. `fork.apply_intent` runs
one intent through `tool_dispatcher.execute_intent` on a `GameEngine(fork.state)`
and tags each receipt `projection: engine`: the intent alone, with no
`authored_choice.resolve`, no patrol, no deck dealt, no negotiation and no
narration. `fork.step(fork, days)` calls `clock.advance_time` in fixed cuts of
`world.tick_hours` clamped to [1, 24] (1 when a story ticks nothing,
`fork.cut_hours`), and runs `QuestEngine.evaluate` once for each in-game
midnight crossed; it never calls `WorldSim.on_tick`, so no wall-clock value is
read. `fork.diff(a, b)` compares two forks over a closed signal set (an
ending's score, for an ending fork A shows as open and not the fail-forward;
the phase; a faction's band; a thread's status; a clock beat's flag; a quest
stage completed; custody, or the face worn's wanted band in a jurisdiction, in a story with a Law;
`moved` lines), and `fork.score` weighs it as an int
sum. Everything runs inside `fork.forking()`, a `ContextVar` scope
(`engine/game/forkstate.py::FORKING`) under which: every session-reached side
effect raises `ForkEscaped` (`SessionStore.create`, `resume` and `_build`,
`default_state._autosave`, `SaveStore.save`, the phone's `mark_dirty`, the four
media submissions -- `MediaQueue.enqueue`, `ImageWorker.submit`,
`SpeechWorker.submit` and the phone's `MediaJobWorker.submit` --
`FlaskScene.emit_to_session`, and the model backend's `chat`, `chat_stream` and
`chat_probe`); `advance_time` holds survival
(`survival.tick`) and the death check, so the idle player neither starves nor
eats and two forks stepped alike measure the world, not a cut-dependent hunger
lump; and a dice roll with no world stream raises instead of falling back to
the unseeded generator. Outside `forking()` the clock pays one `ContextVar.get`
and every story's turns are byte-identical. Holding survival does not make the
rest of the world cut-invariant, so the cut is fixed per story, never tuned.
`FORKING` is a `ContextVar`, so these hold on the forking thread only: a
thread started inside `forking()` reads it false (a fork starts none). What a
fork does not run is NOT WIRED in docs/GOVERNANCE.md.

### The compliance record (`engine/telemetry/compliance.py`, v0.26.0)

Results the engine already computes, kept per model: one JSON line per model
call (`engine/llm/backend.py`: transport, rung, latency, tokens, finish, the
retry net, the outcome), per narrated turn (`default_state.run_turn`, after the
evaluator: its subscores and pass, each note as its rule code, the retries and
their reasons, the fallback, the governance rule ids, whether an intent was
declared and honoured, how many of the narrator's choices carried none), per
voiced reply (`voicing.voice` traces it; `voicer.run_pass` writes it once it holds nothing: attempts, failed check names, outcome) and per
scene prose check (`ProseCheck.record`), in `<storage.root>/telemetry/compliance.jsonl`
(one file per process in hosted mode), rotated by size
(`engine/persistence/jsonl.py`, the audit log's scheme). A `ContextVar` names
the role (`compliance_context`; `carrying` takes it into `pipeline._gather`'s
pool threads as the `planner`), and a call record leaves its provider, model
and profile on the live context so the turn, reply and scene records name the
model that produced them. Metadata only: every string is from a closed set or
reduced (a model id to its last path component, a finish reason to a closed
set, a dropped key named only when the turn schema knows it), the session a
salted hash, never play text (`tests/test_compliance_no_play_text.py`). It is
mechanical agreement, not a content judgement (rule 12). No request byte moves
(the LM Studio golden). `scripts/compliance_report.py` groups it by role,
profile and model and runs no model; `telemetry.compliance.enabled: false`
writes nothing, and `scripts/simulate_social.py` switches it off for its runs
(`compliance.switched_off`). docs/MODEL_SERVERS.md § The compliance report has
the columns.

### The turn journal and checkpoints (`engine/persistence/replay.py`, v0.26.0)

Beside each save, as flat files in the save's own folder (so `SaveStore.delete`,
`reindex` and the hosted purge delete them unchanged; a subfolder would make
`delete` raise, which `tests/test_checkpoints.py`'s canary shows):

- **`turns.jsonl`**: one row per narrated turn, written by
  `default_state._autosave(turn=...)` after the transcript line from a
  `default_state.TurnRecord` that `run_turn` builds beside the payload (never in
  it: the payload is unchanged). The row: turn, day, hour, place, the choices
  the player chose from (the previous payload's, label and intent), the chosen
  label and intent, `intent_resolved`, the receipts, the evaluation, the
  negotiation, the governance ids, the quest events, the finish reason,
  `llm_unavailable`, the retries, the narrator call's model and profile (item
  6's context), the background tick's hours, the rng counters before the
  choice, and `checkpoint`, `pivotal` and `counterfactual: {score}`. No
  narration (the transcript holds it). Rotated at `replay.journal.max_bytes`
  (8 MiB) keeping `replay.journal.keep` (2) files (`engine/persistence/jsonl.py`).
  A phone save (`record=False`) and a phone action (`entry=`) write none.
- **`checkpoint-<turn>.json.gz`**: the pre-intent capture of that turn
  (`fork.capture`: `to_save_dict()` and the ledger's `to_dict()`, taken after
  the background tick and before the choice runs, once: the counterfactual
  pass's own capture when it took one), gzipped with mtime 0 so equal content
  is equal bytes. Thinned at write time (`replay.kept_turns`): every turn of
  the last 50, every 10th back to turn n-500, every 50th before that, turn 1
  and every pivotal turn (a turn whose counterfactual pass classed a
  candidate, recorded in the flat `pivotal.json` beside the save, written
  atomically, read at each thinning), capped at
  `replay.checkpoints.max_files` (200) by dropping the oldest thinned turns.
  The cap never drops a protected turn (the last 50, turn 1, a pivotal one), so
  it is not a hard bound: pivotal turns can add to it, at most one non-door a
  day plus the doors (a flagship run past about 150 in-game days can keep more
  than 200).
  The thinning deletes one exact path at a time and never globs. A phone story
  checkpoints every `replay.checkpoints.every_phone`-th world turn.
- **The ceiling per save**: the journal at most 8 MiB x 3 files (24 MiB);
  checkpoints at most 200 plus pivotal turns (above), about 2 KB each for the flagship (about 0.4 MB),
  10-12 KB for HUE & CRY (about 2.4 MB) and 91 KB for READ RECEIPTS at day 60
  (about 18 MB, reached later at one every 5th world turn). Local only, and
  deleted with the save.

Written only while `replay.journal.enabled` (default true), never in hosted
mode (forced off with the checkpoints: nobody reads them there), and only into
a `SaveStore`: a harness store (`keeps_nothing`) writes neither and takes no
capture. A save from before v0.26.0 starts its journal at its next turn.

**Branch and what-if** (Studio's Runs tab, v0.26.0 T11, over these):
`replay.branch(store, save_id, turn)` writes a NEW save from a checkpoint (a new
save id and session id, the ledger as it stood at that turn), copies the
transcript and journal rows before that turn (rotated files included), and
records `branched_from: {save_id, turn}` in its index row
(`SaveStore.mark_branched`) and in a flat `branched_from.json` beside it, from
which `reindex`, and a save after the index bound pruned the row, restore it. The
original folder is only read. A branch keeps the checkpoint's
`last_sim_tick_at`, so its first resumed turn earns `tick_max_hours`, as any
resume does. `replay.whatif(store, save_id, turn, choice_index, horizon_days)`
forks the checkpoint twice, applies the taken intent and the chosen offered
one, steps both 1-14 days with no model (`fork.step`, under `forking()`), and
returns `fork.diff`'s deltas and three banners (decks, the patrol and NPC plans
are not projected; legacy event slots; a phone story's silent phone). Nothing
is saved. Both refuse a save of a story that is not active ("Activate <story>
first"), and both refuse in hosted mode ("Branching and what-if are local
only"); a branch of a phone story is refused (NOT WIRED, docs/GOVERNANCE.md).

### EvilTicker

> **The doom clock is a capability, not a given** (`engine/game/evil_ticker.py`).
> `doom_enabled()` asks the ACTIVE MANIFEST, and a story has one only if it
> declares `paths.doom_effects` or a nonzero `world.evil_base_rate_per_day`. The
> flagship declares both; NEON CITY declares neither and pins the phase at
> `dormant`, because its pressure is heat, debt, the weather and a date on a
> file, and a background apocalypse ticking under that would be a second
> unannounced antagonist. The state fields stay on `GameState` (zeroed, so the
> save shape is untouched); what stops is the tick. This existed as a bug first:
> every payload carried a phase line and every turn measured a doom delta for
> stories with no doom in them.

```python
# Units: evil_progress is dimensionless 0.0–1.0
# evil_base_rate_per_day from config (0 disables the clock entirely)

evil_progress += evil_base_rate_per_day * days_elapsed * location.evil_multiplier * engagement_factor
evil_phase = phase_from_progress(evil_progress)  # [0,0.2) DORMANT, [0.2,0.5) STIRRING, ...

plot_involvement = PlotFormula.compute(state)      # engine/game/plot.py
story_pressure = PlotFormula.update_story_pressure(state)  # on GameState
```

`engagement_factor` is `inaction_bonus × (1 − doom_resistance/100 ×
world.evil_engagement_slowdown_max)`, hard-floored at 0.25. Two terms, pulling
opposite ways:

- `inaction_bonus` is `1 + (1 − plot_involvement/100) * 0.35` — the world moves
  faster around a player who is not pushing back. (It previously compared
  `world_day` to `turn_number`, which once the clock was fixed would have grown
  without bound simply because days pass faster than turns.)
- `doom_resistance` (0–100, hidden, neutral at zero) is **earned**, only through
  the `doom_resistance` effect kind — quest rewards scaled by arc and set-piece
  victories — and it **decays** at `world.doom_resistance_decay_per_day` inside
  the same advance. Pushing back buys time; the reprieve is spent, not kept, and
  the floor means it never stops the clock.

That second term is the fix for R-06, and the floor is why it is a fix rather
than a cheat code.

`GameState` fields: `evil_progress`, `evil_phase`, `plot_involvement`, `story_pressure`, `awareness`, `procgen: ProcgenResult`.

Storyteller receives full snapshot via `query_evil_state`; player UI shows only diegetic signs.

**Measured pacing** — `scripts/simulate.py`, 200 turns per policy, seed 42, base
rate **0.028**. The clock runs at **3.0–5.6 in-game hours per turn** depending on
how the player lives. The largest term is the background world tick
(`world.tick_hours`, 2.0), which is proportional to the *real* time the player
spends on a turn, capped at `world.tick_max_hours`.

| Policy | h/turn | Effective rate/day | Evil at turn 200 | Projected CONSUMING | Deaths |
|--------|--------|-------------------|------------------|---------------------|--------|
| hero — pursues quests and set-pieces | 3.00 | 0.00704 | 0.176 (dormant) | day 114 | 4 |
| cautious — village circuit, road by daylight | 3.21 | 0.00678 | 0.183 (dormant) | day 118 | 3 |
| baker — never leaves Edgewood | 4.16 | 0.01432 | 0.501 (spreading) | day 56 | 0 |
| pauper — no gold ever spent | 3.56 | 0.01931 | 0.560 (spreading) | day 41 | 1 |
| reckless — Millhaven constantly | 5.62 | 0.01487 | 0.699 (spreading) | day 54 | 24 |

Read three things out of that table. First, the mechanism works and the numbers
are real. Second, **the clock answers to conduct**: the disengaged baker's world
falls 2.03× faster per in-game day than the engaged hero's, exposure still costs
on top of that (reckless ≥ baker), and the median 200-turn run now ends in
SPREADING rather than every playstyle parking in DORMANT. That spread was under
13% before the engagement work — see [DESIGN_REVIEW.md](DESIGN_REVIEW.md) issues
**R-03** (the clock) and **R-06** (the convergence it was masking); both are
closed, and the R-06 block carries the before/after side by side.

Third, **it is possible to survive without money**: the `pauper` policy works
no shifts, forages 93 of its meals, and takes **zero starvation deaths** in 200
turns, ending on 52 gold from a starting 5. It is not literally gold-free — it
makes one 12-gold purchase, through the bakery restock in `_common_upkeep` that
every policy shares — and the earlier claim that it spent nothing was true of an
older harness. What the canary actually proves is unchanged and is the thing
worth proving: food has a free tier, and starvation is no longer the price of
being broke. It is also the fastest world to fall, which is the doom mechanism
being consistent rather than a regression — a player who never engages is
exactly who the rate is aimed at.

Earlier revisions of this section blamed the 8-hour sleep for the pace. That was
measured and found wrong — sleep is 0.7–1.4 h/turn amortised, and was never
within a factor of four of the tick.

Reproduce with:

```powershell
.\.venv\Scripts\python.exe scripts\simulate.py --turns 200 --seed 42 --policy all
```

**Re-measured, v0.25.0 T10 (2026-11-02)**, after the overhaul's content, at seed 42 and as
the medians over seeds 42-81 (`scripts/simulate.py --policy all --turns 200 --seed 42 --seeds 40`;
deaths summed over the 40, then the median and most in one run). Spec §10.2 holds each row within
±25% of the table above:

| Policy | Seed 42: h/turn, doom, deaths | 40 seeds: h/turn, doom | Deaths (starved), median and most a run |
|--------|------|------|------|
| hero | 2.58, 0.178, 0 | 2.68, 0.160 | 33 (27), 0 and 7 |
| cautious | **4.57, 0.254, 14** (+42%, +39%: out) | 3.66, 0.206 | 249 (248), 7 and 14 |
| baker | 4.24, 0.511, 0 | 4.25, 0.511 | 0 (0) |
| pauper | 4.03, 0.530, 2 (none starved) | 3.85, 0.580 | 8 (0), 0 and 2 |
| reckless | 5.92, 0.694, 24 | 5.81, 0.652 | 942 (877), 24 and 27 |

Every 40-seed median is inside the band; `cautious` at seed 42 is not. It played 2.91 h/turn to
0.176 with no death at v0.24.0: the five policies never answer a dealt card, and v0.25.0 moved the
march's and the whisper's stage completions onto cards, so it finishes fewer quests (6, not 9, at
seed 42), earns less (17 gold, not 52) and starves between shifts. No §10.3 lever addresses a
policy that does not play cards; recorded (CLAUDE.md). The doors harness
(`scripts/simulate_doors.py`, `simulate.py --policy doors`) measures the policies that do, one per
ending; its table is in the root CHANGELOG.

---

## Procgen World

### Edgewood Village (seeded)

- 12 buildings, 8 NPCs (5 canon + 3 procedural), 1 festival per season
- **Bakery job day varies with the world seed** — `ProcgenResult.bakery_job_day`,
  read by the `procgen_day` quest predicate. It was generated on every run since
  PR7 and read by nothing at all until P7
- Shrine with incomplete mural (lore hook)
- NPCs run **hourly routines** with activity strings
  (`engine/world/npc_sim.py`, `games/clockwork-dark/data/world/npc_schedules.yaml`), so who is in the
  room depends on the hour rather than on a static location field

### Forest (seeded)

- 6 forage nodes, 2 hidden paths, 1 optional barrow dungeon
- Forage nodes are reachable through the `forage` skill
  (`engine/game/foraging.py`), which is what closed **R-05** — a repeatable,
  gold-free food source; the `pauper` simulator policy survives 200 turns
  spending zero gold
- Hidden paths are **discoverable while foraging** and act as travel
  shortcuts: `GameEngine.move_to` prices a discovered path's two ends at
  `SHORTCUT_HOURS` (`engine/game/foraging.py::shortcut_hours`,
  `tests/test_hidden_paths.py`)
- Encounter tables are banded by evil phase (`games/clockwork-dark/data/encounters/*.yaml`)

### Trader & Tinker Schedule

From `games/clockwork-dark/data/world/schedules.yaml`, declared `events:` since v0.25.0 (E1).
Each draws once per eligible in-game day crossed, on the day roll, from its **own named RNG
stream** (`event.<id>`), so they are independent of each other and replay from the save seed and
the days crossed, never from how the day was cut into background ticks. The per-day numbers are
the legacy rates MEASURED per eligible day (`scripts/simulate.py --event-rates`, 40 seeds, the
five policies' mean; the tables are in the schedules file's header and the CHANGELOG).

| Event | Probability | Effect |
|-------|-------------|--------|
| `caravan_arrival` | 0.768 per eligible day, from day 5, lasts 2 days | Odran at Edgewood Square + a rumour attributed to him |
| `tinker_camp` | 0.00465 per eligible day, lasts 3 days | Ilya at the caravan + knowledge trade |
| `militia_press` | 0.173 per eligible day, **only while Awareness ≥20**, lasts 1 day | Sergeant Sera visits the square |
| `the_last_hour` | none: a fire-once `when:` event, the first day rolled with the doom reading at 1.0, lasts 60 days | forces `the_stopped_wheel` (The Stopped Wheel's door) |

Measured after the conversion (T10, seeds 42-81): caravan 0.767, tinker 0.00557, press 0.180 per
eligible day, each within ±20% of the pre-change mean; the first caravan comes on day 5.

World events expire from `state.world_events` after their duration, so the quest
engine writes down the **day they were first seen** (`quests["_meta"]`) — the
Whisper gate needs "the caravan came on day six" three days later, by which time
the event itself is long gone from state.

Templates in `games/clockwork-dark/data/procgen_templates/`.

---

## Media & Presentation

### Visual

Images resolve through a **four-tier provider chain**
(`engine/media/providers/`), in this order:

1. **Shipped art pack** — `games/clockwork-dark/data/art/manifest.yaml`. Instant, and what a shipped
   example game should do.
2. **Disk cache** — keyed by `(subject_id, kind, time_of_day, evil_phase)`, plus
   the story's slug for every story but the flagship.
3. **Live generation** — `media.live_generation`, **off by default**. Grok
   Imagine or ComfyUI. Off because a Grok still takes 2–3 minutes, which cannot
   sit inside a real-time turn; ComfyUI is seconds and is the backend worth
   turning it on for. Use `scripts/generate_art.py` to fill gaps ahead of time
   rather than paying for them mid-turn.
4. **Deterministic procedural SVG** — the floor. A missing picture never blocks
   play and never shows an empty frame.

| Asset type | Trigger |
|------------|---------|
| Location still | scene change / `[IMAGE:location_id_mood]` |
| NPC portrait | first meeting |
| Enemy art | encounter `art:` key |
| Cutscene video | `[CUTSCENE:milestone_id]` |

`CutsceneBudgetInterceptor` enforces the phase-shift-only video budget.

### Audio

| Channel | Engine | Default |
|---------|--------|---------|
| Storyteller narration | Voxtral TTS (`:8123`) | **off** — measured ~21× slower than realtime |
| NPC lines | per-NPC voice profile | off with narration |
| Assistant | form-dependent voice, `tts.assistant_enabled` | **off**, but the only channel worth speaking live: 1–3 sentences |
| Player input | Voxtral ASR — a **CLI**, not a server; the adapter shells out | available |

Narration is split on sentence boundaries (`tts.max_chars: 400` is a hard server
limit, not a preference — longer input returns HTTP 400) and queued on a
background worker. **Audio crosses the socket as a URL to a file on disk, never
as bytes**; raw bytes in a turn payload take the whole turn down at `jsonify`.

### UI Layout

Core owns the frame; the story fills the slots. The frame is the same for every
story, which is what makes a story with no plugin at all a playable client.

```
┌─────────────────────────────────────────────────────────────┐
│  Mark  Location                        HeaderBadge  Day·Time │  ← chrome
├──────────────┬──────────────────────────────┬───────────────┤
│              │  stage   Stage / scene plate  │               │
│              │  frame   a live deck's line   │               │
│  Aside       │  log     Narrative (streamed) │  Ledger       │
│              │  think   Reasoning panel      │               │
│              │  shelf   bounded panels       │               │
│              │  choices                      │               │
│              │  compose + mic                │               │
├──────────────┴──────────────────────────────┴───────────────┤
│  Day·Time   status   [story overlays]  [mute][saves][⚙][⏸]  │  ← chrome
└─────────────────────────────────────────────────────────────┘
   Toast floats over the whole play screen.
```

The centre column is a grid of NAMED areas (v0.21.0, `ui/src/styles/index.css`
`.scene__col--main`): every area has a fixed wrapper in a fixed order
(`Play.jsx`), so what renders in one can never move another's row. The stage
and the log take the two flexible rows (`--row-visual`, `--row-log`: 60/40 by
default, 40/60 on the engine's skin); the shelf is capped (`--shelf-max`, 32vh,
16vh under 900px) and scrolls inside itself, so no panel paints over the
choices; the choice list is capped by `--choices-max` (34vh, 26vh under 900px).
Empty areas cost nothing: `row-gap: 0`, and a margin only between non-empty
areas. With no Stage the stage track is 0 (`data-stage="off"`).

**Engine panels and the five regions** (v0.21.0). The shared surfaces of the
play screen -- the wanted poster, the job panel, the casing board, the people
here, the encounter's approaches, the roll card, the negotiation panel -- are
engine panels (`ui/src/core/panels/`), drawn in five regions: the **header
chips** (the wanted poster's chip), the **stage area** (the people strip),
the **shelf** (the job, the encounter, the negotiation), the **ledger panels**
(a list under the sheet column's Ledger: the poster, the casing board) and the
**toast** (the roll card). A story turns them on in its manifest
(`ui.panels`), each in its default region or one it allows; a plugin that
draws one itself names it in `ownsPanels`. The rule that keeps the column
from breaking is that a child is placed BY NAME, into its area's wrapper,
never by its position among the column's children, so an empty or extra panel
cannot move another's row. The registry
(`ui/src/core/panels/registry.js`) is held equal to the manifest's
`UI_PANELS` by `tests/test_ui_panels_manifest.py`; the schema is
[AUTHORING.md](AUTHORING.md) section 2.5.

Defaults with no plugin: no Aside (the column collapses), no Stage (unless the
plugin sets `defaultStage`, for core's scene plate -- the engine's own plugin
does), no Toast, and `Ledger` falls back to the generic sheet drawn from the
story's declared meters. The flagship puts its companion, its scene still / encounter panel, its
hand-built character sheet and its dice rail into those slots; NEON CITY puts a
district plate and contact strip into `Stage` and a heat ladder into `Ledger`.
The contract, slot by slot, is the header comment of `ui/src/core/story.js`.

**The veiled-meter rule.** A `hidden` value never leaves the server. A `veiled`
value arrives as a band word with **no number**, and no client may reconstruct
one — no bar width, no percentage, no tooltip with the integer in it. The band
is the whole truth the player is allowed, and the shape of the payload row is
the permission. Enforced by `tests/test_ui_contract.py` and by `ui/tests/`.

### Sound (v0.24.0)

Sound is client-side data. The engine's `content/sounds/sounds.yaml` and a story's optional `paths.sounds` name events, sounds (a synth parameter set, or an `.ogg` file with a synth fallback) and which sound each event plays (`engine/games/sounds.py`; AUTHORING 3.16). The server only loads, checks and serves that data and its files; the browser plays it, and no game state or rule depends on a sound.

---

## Technical Architecture

### Stack

| Layer | Choice | Rationale |
|-------|--------|-----------|
| Runtime | Python 3.13 | Matches both parent repos |
| Scene server | Flask + Socket.IO (`FlaskScene` pattern), `engine/scenes/default_{scene,state,api}.py` | CosySim skills/MCP/interceptors. The default scene is the ENGINE's: it served every story already (title, opening frames and content all follow the active manifest), so in v0.3.0 it moved out of `content/scenes/clockwork/`, which kept only the shared client asset tree and shims |
| Client | Vite + React 18 in `ui/`, built into a committed `static/dist` | Real state management for a stateful game; committed build means no Node needed to play |
| Client per story | A plugin at `ui/src/stories/<plugin>/`, chosen by the manifest's `ui.plugin` | Core alone is a playable client; a plugin fills slots. Five stories ship their own (`clockwork-dark`, `wicked-garden`, `neon-city`, `the-long-con`, and `hue-and-cry`, a skin over the engine's panels since v0.21.0); `dev-story` uses `_engine`, the engine's own default skin |
| Inference | The **model backend** (`engine/llm/`), speaking the server `llm.provider` names (`engine/llm/providers.py`, [MODEL_SERVERS.md](MODEL_SERVERS.md)): LM Studio `:1234` by default, or vLLM, llama.cpp's `llama-server`, Ollama or any OpenAI-compatible server. Every one gets the strongest structured output it proves it enforces, its own reasoning-off patch and health check. On LM Studio the engine is deliberate about two sibling APIs: `POST /v1/chat/completions` (OpenAI-compat, the only route that takes tools and schemas), `POST /api/v1/chat` (native, the only one where `reasoning: "off"` is honoured) and `GET /api/v1/models` (the one model list — `engine/llm/routes.py`); Ollama is spoken on its native `/api/chat` | Local-first, server-agnostic |
| Speculative | `draft` model 0.5B–1B → `big` 8B refine | Anubis + CosySim profiles |
| Lore | SQLite FTS; Nexus KMS optional | Progressive enhancement |
| Media | Shipped pack → cache → Grok/ComfyUI (off) → procedural SVG | Instant by default, generative by choice |
| Persistence | Atomic JSON saves, backup recovery, forward migration chain, under one storage root (`storage.root`, `CLOCKWORK_DATA_DIR`) | Simple, inspectable, and survivable |
| Hosted mode (opt-in, v0.20.0) | `engine/hosting/`: operator-made accounts, Flask's signed cookie, one `before_request` gate and one socket wrapper; a supervisor, a worker per story and a front door; an admin panel; gunicorn and Docker. Off by default and then never imported ([Hosted mode](#hosted-mode), [HOSTING.md](HOSTING.md)) | A small group can play one machine's stories in a browser; local play pays nothing for it |

### Memory & Context (`engine/memory/`)

Narrative memory is engine-owned, not a chat transcript.

- **StoryLedger** — facts with decay and a salience ranking, pinned names, NPC
  relations and dispositions, promises with expiry, open threads kept in sync
  with the active quest list, plus a rolling verbatim turn buffer.
- **Rolling summary** — a record evicted from the turn buffer is folded into a
  running summary by a dedicated call on the `small` profile. Explicitly *not*
  the Storyteller's own callable: that one is prompted to produce game turns and
  answers a summarization request with narration JSON, which then became the
  summary verbatim. Falls back to deterministic compression when the model
  server is unreachable.
- **Token budget** — `Budget.available` is `context_tokens − reserve_output`
  less a 15% safety margin. Blocks are evicted in a fixed order
  (`turns → lore → threads → summary`); persona and world state are never
  evictable. No tiktoken: it is the wrong tokenizer for a llama or qwen GGUF.
  The budget is **asserted in tests, not defended at runtime**.
- **Stable-first block order** — persona, standing rules and few-shot examples
  are byte-identical every turn and come first, so the KV prefix cache survives
  between turns. The old prompt put HP and the current hour in the middle of the
  standing rules, so nothing cached and every turn reprocessed the whole prompt.

> **Fixed defect (R-01):** `StorytellerAgent._build_messages` used to run the
> PRE interceptors over the system blocks *after* `build_storyteller_messages`
> had fitted them, so `LoreInjectInterceptor` appended uncounted lore per
> system block — ~7.5k tokens sent against a 6,198 budget on a seeded lore DB.
> Lore retrieval now lives in `engine/memory/context.py`, inside the budget;
> only the awareness gate runs after fitting. The former `xfail` in
> `tests/test_vertical_slice.py` is now a regression guard
> (`test_the_prompt_that_is_sent_also_fits_the_budget`). See DESIGN_REVIEW.md
> **R-01** for the history.

### Directory Layout

See [CLAUDE_CODE_BRIEF.md](CLAUDE_CODE_BRIEF.md) for the full scaffold. The one
division that matters most is the engine/story seam:

| Tree | Owns | Rule |
|------|------|------|
| `engine/` | Every mechanism: clock, dice, effects, quests, encounters, memory, agents, and the default scene server | Must never import from a story |
| `games/<slug>/` | One story: `game.yaml` (the manifest), `state.yaml` (declared values), `agents.yaml` (the roster), `prompts/`, `data/` | Declares what it ships; **an undeclared `paths.*` key resolves to nothing** |
| `ui/src/core/` | The client shell: socket, reducer, screens, chrome | Must never import a story plugin |
| `ui/src/stories/<plugin>/` | One story's look: theme and slots | May import `@core`; the direction is one-way |
| `content/scenes/clockwork/` | The shared client asset tree (`static/`, `templates/`) and deprecated import shims | Pinned by `ui/vite.config.js`'s build output |

The undeclared-key rule is not a style preference; it is a bug that was live for
months. Every story that omitted a `paths.*` key silently read The Clockwork
Dark's content, and every story that omitted `paths.prompts` got a narrator who
introduced itself as the Storyteller of The Clockwork Dark. See
[AUTHORING.md](AUTHORING.md).

### Data Flow

```mermaid
flowchart LR
    subgraph hard [Hard Engine]
        GS[GameState]
        GE[GameEngine]
        ET[EvilTicker]
        PF[PlotFormula]
    end
    subgraph soft [Soft Layer]
        AG[AgentGovernor]
        SP[StreamProcessor]
        SK[Skills Registry]
    end
    subgraph ext [External]
        LMS[Model backend: llm.provider]
        CU[ComfyUI]
        TTS[TTS]
    end
    GS --> AG
    GE --> AG
    PF --> GS
    AG --> LMS
    LMS --> SP
    SP --> CU
    SP --> TTS
    SK --> GS
```

### Anti-Hallucination Rules

What actually runs, in the order a turn hits it:

1. **The model cannot express a mechanical OUTCOME.** `stat_changes`,
   `items_gained`, `items_lost` and `skill_check` are not in the output schema.
   What it can express is an *intent* on a choice — "this option is a walk to
   `edgewood_square`" — chosen from an enum the engine built this turn from what
   it will accept. The engine resolves it, and every resolution funnels through
   `engine/game/effects.py::apply_effect` and `clock.advance_time`.
2. **Skills are partitioned by an agent allowlist**
   (`engine/skills/registry.py::SkillDef.agents`, enforced in
   `engine/agents/tool_dispatcher.py`). Trigger/category metadata used to be
   decorative — the dispatcher executed anything present in the registry, so the
   unbounded system-only world tick was fully reachable from narration.
3. **The engine picks the DC.** The model names a difficulty band and nothing
   else; see Dice & Skill Checks.
4. **The engine decides quest progress.** Every `complete_when` predicate is
   engine-evaluable. The model's single lever is `set_narrative_flag`, and only
   for flags the *current* stage of an *active* quest has declared.
5. **Evaluator rejects mechanical prose without a tool receipt** — narration
   claiming "you rolled 18" scores 0.2 on the heaviest-weighted criterion and
   fails the gate. One retry, with the rejected draft's side effects rolled back.
6. **RAG lore** is canonical for world facts and is scored against the *same*
   chunks the model was shown.
7. **AwarenessGate interceptor** strips spoiler phrasing below the threshold.

> **`SceneRulesEngine` is wired** — via `RulesGovernor`
> (`engine/agents/governance.py`), which runs R001–R005 over every resolved
> turn: `StorytellerAgent.run_turn` calls `get_governance().run_post(...)`
> after `tx.commit()`, so the audit judges the state the player actually ends
> the turn in, and violations ride out on `StorytellerTurnResult.governance`.
> It spent five PRs as dead code with a passing test suite — see
> DESIGN_REVIEW.md **R-02** for that history. Items 1–4 above remain the
> primary guarantee, by construction; the governor is the second layer of
> defence, and R003 additionally counts a model's unearned stat claims through
> `Oracle.record_unearned_claim` because a model claiming fifty gold on one
> turn in three is a prompt defect you can only see by counting it.

### Inference Pipeline

```
1. Speculative pass (draft model, ~50ms skeleton)
2. Stream refine (big model, SSE to UI)
3. StreamProcessor extracts tags during stream
4. REQUIRED skills dispatched before JSON epilogue merge
5. Evaluator scores final packaged turn
```

### Hosted mode

`hosting.enabled` (default false) turns one game server into a small
multi-player one. Local mode never imports `engine/hosting/`:
`FlaskScene.__init__` imports it inside its hosted branch only, and
`tests/test_local_mode_golden.py` proves a local run loads none of it.

```
             browser (the flagship's client, unchanged)
                 |  clockwork_session cookie: {uid, epoch}
   +-------------v------------------------------------------------+
   | ForwardedHeaders  ProxyFix(trusted_proxies), or X-Forwarded-* |
   |                   deleted (and warned about once)             |
   | HostGuard         Host allowlist + hosting.public_origin's    |
   | engineio          /socket.io/: same origin (or public_origin) |
   | Flask             before_request gate (engine/hosting/gate):  |
   |                     Origin check, account re-read, open list  |
   |   /login /logout /account   (engine/hosting/auth, blueprint)  |
   |   the engine's routes, the story's blueprint, the scene's     |
   +---------------------------------------------------------------+
        |                                    |
   <root>/hosting/users.json           <root>/hosting/secret_key
   (engine/hosting/accounts: the one   (O_CREAT|O_EXCL, 32+ chars,
    writer, under an OS file lock)       0600)
```

`install(scene)` runs before any route exists: it validates the closed
`hosting:` schema, refuses what hosted mode does not run (the studio,
`llm.mcp.enabled`), warms every cache (`warm_all_caches()` and the process's
lazy singletons), sets the cookie, mounts the login blueprint and registers
the gate. One hook covers every HTTP route, a story's and any added later;
`tests/test_hosting_gate.py` walks the URL map to prove it. The settings
panel's `POST` and `/api/metrics` read `hosting.enabled` themselves and
refuse. Socket.IO has its own single door: every handler is registered
through `FlaskScene.on`, which in hosted mode wraps it in the socket guard
(`engine/hosting/sockets.py`: no connect without a login, the account re-read
on every event, the owner set for the body; a revoked login's sockets are
closed at once, by the accounts store's revocation listener and by a check
of the room's sockets before each emit to it), and
`tests/test_hosting_sockets.py` fails on any handler registered around it.
The owner is a `ContextVar` in the session package
(`engine/session/store.py::current_owner`), set by the gate and the guard;
`SessionStore.require`, `create` and `resume` and the save routes read it,
so another account's session or save is answered as a missing one, and an
unset owner in hosted mode is refused. Errors a player sees are generic with
a reference, the exception logged under it (`engine/hosting/errors.py`).
The players share one model server fairly (v0.20.0 T9, spec §5.3-§5.4):
hosted lanes are FIFO (`engine/llm/gate.py::FifoSemaphore`); `run_guarded`
admits a turn to the narration lane (`gate.admit_turn`) before `run_turn`
runs a mechanic, so a busy server refuses the turn untouched rather than
narrating stock prose over a turn that advanced, and every narration call
inside an admitted turn re-enters its ticket (carried into the pipeline's
planner threads); the utility lane degrades as any utility failure does. An
account has one live run (`SessionStore` releases the other, through the
same teardown, holding its turn lock so the old engine can never autosave,
and a release hook closes its room); the idle sweep is on, run on a
disconnect and on `require` at most once a minute; and an actions bucket
and the input caps (`engine/hosting/limits.py`) apply on both doors
(docs/HOSTING.md § Limits).

The box above is ONE worker. Around it, a hosted instance is three kinds of
process on one host (v0.20.0, spec §14.1):

```
              players' browsers (and the operator's)
                           |  scene.clockwork.port, behind the operator's TLS proxy
                 +---------v----------+
                 |     front door     |  login, story picker, the admin panel;
                 +--+--------------+--+  proxies HTTP, relays WebSockets to a worker
         127.0.0.1:<os-picked>   127.0.0.1:<os-picked>
          +--------v-------+   +--------v-------+
          | worker: story A|...| worker: story B|  the box above, one story each
          +--------+-------+   +--------+-------+
                   |  the bus (127.0.0.1, a token per child start)
          +--------v------------------v--------+
          | supervisor: children, health,      |  python -m engine.hosting.supervisor
          | restarts, operations, logs, the    |  (engine/hosting/supervisor/)
          | model server's one queue           |
          +------------------------------------+
```

The supervisor serves no HTTP and runs no turn. It starts one worker per
`hosting.stories` slug (under gunicorn on POSIX when it is installed, `-c
deploy/gunicorn.conf.py engine.hosting.wsgi:app`, else `python -m
engine.hosting.boot --role worker`; built from `sys.executable`, each in a
process group of its own), health-checks
each over the bus and over HTTP (a failed bus check restarts, a failed HTTP
check only marks the story `degraded`), restarts a crashed child with
backoff and holds a crash loop down, runs start, stop and restart as
operations one at a time on its own thread (a stop drains first: the story
takes no new turn and the stop waits for its admitted turns, bounded, both
through the queue below), captures every child's log, and on a signal
drains and stops everything within a bound. It also holds the model
server's lanes for every worker, one queue for every story
(`engine/hosting/supervisor/queue.py`, spec §14.4): each worker's gate takes
its tickets over the bus (`engine/hosting/lanes_remote.py::RemoteLanes`, the
gate's lane backend), grants go to the first eligible waiter in arrival
order, a connection's tickets die with it, an account holds one narration
ticket across stories, and a pause stops new turns but never an admitted
one's utility calls. Each worker ends every admitted turn by
`hosting.turn_deadline_seconds` (its model calls refused or cut, the turn
ending through the model-failure path), so the supervisor's
`max_hold_seconds` is only a backstop: a ticket held past it is reclaimed,
and its worker restarted only if it does not acknowledge. The bus (`engine/hosting/bus.py`)
is one loopback TCP connection per child: JSON lines capped at 64 KiB, a
single-use token per child start that the child reads from its environment
and deletes, a closed op table that says which role may call each op, and a
lifeline -- a child whose link drops exits. Why processes and not one process
with several stories: the active story is process-wide, and every content
cache is keyed by it. Local mode never starts the supervisor or imports any
of this.

The front door also serves **the admin panel** (`engine/hosting/admin/`,
server-rendered, no build step): a path-keyed guard (login, the admin role,
a re-auth, CSRF, Origin, its own rate) in front of Users, Sessions, Saves,
Stories, the Model server, the Queue, Metrics, Errors and Audit. Its
numbers come from the supervisor over the bus (a session list fanned out to
every worker, the queue's snapshot, story operations, the model apply that
writes the admin config layer and restarts the workers one at a time), and
everything it shows is metadata: **metrics** are a closed six-kind schema
(`engine/hosting/metrics_schema.py`) the supervisor alone keeps in SQLite
(`engine/hosting/supervisor/metrics.py`), sent by the children on a bounded,
never-blocking queue; the **audit log** (`engine/hosting/audit.py`) is
written first, before any change it records. No prompt, narration, choice,
typed text, player name or save content reaches any of it (spec §14.10,
`tests/test_admin_no_play_text.py`): it observes the service and moderates
nothing (AGENTS.md rule 12).

**Storage** has one root (`engine/persistence/storage.py`):
`CLOCKWORK_DATA_DIR`, else `storage.root` (default `data`, taken against the
repository, never the working directory). Under it are `saves/<slug>/` (the
local player), `media/` (generated images and audio, one shared cache),
and, hosted, `hosting/` (`users.json`, the cookie key, the admin layer,
logs, metrics, the audit log) and `users/<id>/saves/<slug>/` (each
account's own store, which `GameSession.saves` carries). A story no longer
names where its saves go.

### Many sessions, one process

One process serves many sessions, each turn on its own thread (hosted mode,
v0.20.0, runs one per story on gunicorn's threads; local play already shares
one between tabs). The active engine is a `ContextVar` and each session has its
own turn lock, so a turn never resolves against another player's state; what
remained was module-level state, and every piece of it now carries one of eight
verdicts in `tests/fixtures/module_state.yaml`. **Per context**: a per-call flag
is a `threading.local` (`clock._guard`, `inventory._evaluating_collections`) or
a `ContextVar` (`validation._RUN_DOCS`), set and cleared inside the call.
**Locked**: `get_config` builds under an `RLock`, double-checked so a built
config costs one read; the grammar's first load, the Oracle, the legacy save
migration, the save-store cache and every lazy getter (each double-checked
under its own lock). Every named lock has a place in ONE total order, written
in `engine/locks.py` (warming's lock first, the config lock last): a thread
holding one takes only a later one, so `reset_config` drops the instance under
the config lock and walks the cache resets after, and `tests/lock_order.py`
fails any test that takes a lock out of order. v0.22.0 added four to the
order, each held only while it builds or drops one thing: the social data
cache (`engine/social/__init__.py::_DATA_LOCK`), the phone's dirty saver
(`engine/social/saves.py`), the voicing scheduler (`engine/social/voicer.py`)
and the media job worker (`engine/media/comfy/jobs.py`). Twenty-two locks
are leaves (nothing is taken under them): twenty per-object locks --
among them READ RECEIPTS' dirty timer, its voicing scheduler's queue, each
run's inbox, each run's narration turnstile's condition, the media job
worker's queue and the speech worker's requests
(`engine/social/saves.py`, `voicer.py`, `inbox.py`, `turnstile.py`,
`engine/media/comfy/jobs.py`, `engine/media/tts.py`) -- and two module
locks, READ RECEIPTS' profile cache (`engine/social/population.py`) and
Tile Talk's word list (`engine/social/games/wordgame.py`). A turn lock is only ever taken
non-blocking (a result that cannot get one waits in the run's inbox, never
for the lock), and a lane semaphore is taken holding no other lock. Every
module lock is renewed in a forked child. A loader of a cache that a reset
nulls without a lock reads it once into a local and returns the local
(`tests/test_cache_reset_race.py`). **Warmed**: every per-story cache has a loader in
`engine/games/caches.py::WARMERS`, the grammar first, and `warm_all_caches()`
runs them all under its own lock so nothing is left for two first readers to
build at once (hosted mode's startup, `engine.hosting.install`, calls it
before serving, and hosted mode refuses the Settings save and the studio,
which reset caches). The other five
say why nothing is needed: `log_once`, `registration` (filled at import),
`constant`, `shared_by_design` (the session store, the save stores, the model
server's gate, the media workers) and `not_served_hosted` (MCP, the studio).
`tests/test_module_state_inventory.py` re-runs an AST scan of `engine/` and
fails on any global, class-level container, instance, `lru_cache`, thread or
pool it finds unclassified;
`tests/test_thread_safety.py` forces each fixed race with a barrier.

**The phone story's narration turnstile** (v0.23.0 T8, spec §20.1;
`engine/social/turnstile.py`). Under one account the supervisor refuses a
second narration ticket (`other_window`), so a READ RECEIPTS player's world
turn and their voicing pass must never both ask. Each such session gets a
`Turnstile` (`GameSession.narration_turnstile`, built by
`SessionStore._build` only when `paths.social` is declared, never saved;
every other story's session has none, pinned per story in
`tests/test_social_seam.py`), and only its holder may ask for the ticket.
The ORDER is turnstile, then turn lock, then every lock in the list: a
world turn waits for it (`acquire_world`, bounded by
`turnstile.world_wait_seconds`) holding NO lock, then tries the turn lock;
a voicing pass only ever TRIES it (`try_acquire_voice`), per model call, so
no scheduler thread waits on it and a world turn waits at most one call.
Nothing takes it under a turn lock. Its condition's lock is a leaf (the
twenty-second); `tests/lock_order.py` checks the hold as `TURNSTILE`
against the turn lock, `TURN`. The world side is `run_guarded`'s (v0.23.0
T11): a turn with no `runner` on a session that has a turnstile goes through
`default_scene._run_world_turn` -- the turnstile, then the turn lock tried,
the `phone_up` re-check, the inbox drained, the turn (`_run_locked`, the
body `run_guarded` always ran), the inbox drained again, the lock then the
turnstile released, and a voicing pass requested at once (`request(now=True)`
brings a deferred pass forward rather than leaving it to its backoff).

---

## Key Decisions

| # | Decision | Rationale |
|---|----------|-----------|
| 1 | **New repo** `clockwork-dark/` | Avoid CosySim cyberpunk coupling and Anubis dungeon grid assumptions |
| 2 | **Engine-authoritative mechanics** | Prevents LLM cheating; enables fair replay |
| 3 | **Dual agents** (not 5-agent council) | Intimacy + lower latency on 12GB VRAM; Evaluator retained |
| 4 | **CosySim `@skill` over raw AgentScope** | Decorator ergonomics, cooldowns, MCP alignment, proven interceptors |
| 5 | **FlaskScene over FastAPI-only** | Matches CosySim scene catalog; faster port of realm/tavern patterns |
| 6 | **Awareness as hidden stat** | Preserves "clock unknown" fantasy for quiet-life players |
| 7 | **Optional Nexus KMS** | Local vector store sufficient for v0.1; Nexus as upgrade |
| 8 | **Echo system deferred** | Anubis-style past-run ghosts. Still deferred; permadeath is now settled (see Open Questions) |
| 9 | **Video cutscenes milestone-only** | GPU budget control — max 1 video per 30 min session default |
| 10 | **Assistant in-world** | Raistlin/Gandalf tone requires removing fourth-wall meta humor |
| 11 | ~~**JSON save v1, no migration**~~ → **JSON saves with a forward migration chain** | **REVERSED.** See below. |
| 12 | **Speculative decode optional** | Falls back to single-model stream if draft model unavailable |
| 13 | **JSON parse failure** | Retry once with repair prompt; then template fallback choices. The scanner counts braces rather than matching a regex — the old `[^{}]*` fallback forbade nested braces, so it could never match the mandated payload and the player was shown raw JSON as narration |
| 14 | **Turn state is transactional** | A draft rejected by the Evaluator is rolled back before the retry. It used to keep its side effects: the player was moved and drained by a narration they never saw |
| 15 | **One mutation dispatcher** | Every state change — quest reward, boon, complication, encounter outcome, death — goes through `effects.apply_effect`, so it is validated, clamped and receipted identically wherever it came from |
| 16 | **Named, replayable RNG streams** | `world_rng(state, stream)`. Adding an encounter roll must not shift the caravan schedule. The world sim previously rebuilt `random.Random(seed + world_day * 9973)` every tick — and since the day never advanced, all three schedule rolls consumed the same frozen draw forever |

#### Decision 11, reversed: saves migrate

"JSON save v1, no migration" was already untrue by the time saves existed. The
overhaul changed the state schema several times over — derived world clock,
named RNG streams, survival fields, attributes, encounter and quest blocks —
and retrofitting a migration chain after three breaking changes costs far more
than carrying one from the start.

`CURRENT_SAVE_VERSION` is **2**. `engine/persistence/`:

- **Atomic writes** — temp file plus `os.replace`, so a crash mid-save cannot
  leave a truncated JSON where a run used to be.
- **Backup recovery** — the previous save is retained and loaded when the
  current one will not parse.
- **Forward migration chain** — `engine/persistence/migrations.py`. Each step is
  `v → v+1`, must be total, runs **in memory on load** (nothing is rewritten on
  disk until the next ordinary save, so a failed load never destroys the
  original), and is **never deleted**. `_v1_to_v2` folds the old
  `world_day`/`world_hour` int pair into `world_clock_hours`, seeds `rng_seed`
  from the procgen seed, and backfills the survival and attribute fields.
- **Unknown keys are ignored on load** (`GameState.from_dict`) rather than
  raising, so a save written by an older build still opens after new fields land.
  The old code splatted raw dicts into constructors, and a single added field
  made every existing save unloadable with a bare `TypeError`.
- **Autosave every turn**, plus an append-only transcript beside the save.
- **Resume on reconnect** — `SessionStore.resume(save_id)`. The client used to
  call `/api/game/new` on every reconnect, silently discarding the run.

Two serializers, never merged: `to_save_dict()` is complete and lossless and is
the only thing persistence writes; `to_client_dict()` is a redacted allowlist and
is the only thing the browser sees. The previous single
`to_dict(include_hidden=)` dropped both `AgentMind`s, so any round trip reset
evil progress, awareness and trust to defaults.

### Implementation decisions

| Topic | Decision |
|-------|----------|
| Save format | JSON in `data/saves/`, `save_version: 2`, atomic + migrated |
| FlaskScene | Ported in PR10 |
| Skill enforcement | Agent allowlist in the dispatcher + engine-owned DCs + Evaluator receipt check, plus `SceneRulesEngine` R001–R005 run post-turn by `RulesGovernor` (`engine/agents/governance.py`) |
| Lore | `LoreInject` is a no-op when the DB is empty; seed with `scripts/seed_lore.py` |
| Frontend | Vite + React in `ui/`, built into a **committed** `content/scenes/clockwork/static/dist` so the game runs without Node |

### The client sound module (v0.24.0)

`ui/src/core/sound/` plays the catalogue `GET /api/sounds` serves (engine/games/sounds.py merges it). It has no side effect at import, so the node-environment panel tests can import every panel; the engine installs lazily on the first API call. Sound parameters are data (rule 5): a sound is a synth description, or an `.ogg` with a synth `fallback`, never a number in code. Web Audio unlocks on the first gesture; a play before it is dropped, never queued; a file is fetched only after it. Three firing rules keep one action to one sound: (1) a `key` plays once, and `markSeen` hydrates keys that must not play (512 newest kept); (2) `useSoundOnChange` plays a changed value only while a turn THIS page sent is in flight (`turnSent`/`turnSettled`), so a reconnect or a resume is silent; (3) one capturing click listener (`installClickSounds`) gives `ui.press`/`ui.toggle`, deferred and skipped when anything else sounded in that click. `soundLog()` (and `?soundlog=1`) records every play and drop for tests. The triggers (v0.24.0 T6) are App's: `useTurnSounds` settles a sent turn in App's effect, which React runs AFTER its children's, so a panel's `useSoundOnChange` has already seen the turn as in flight; the narration `<audio>` volume is `narrationVolume(prefs)` (master x narration, 0 when muted). Sound settings are `clockwork_prefs` (`soundMaster`, `soundUi|Game|Alert|Phone|World`, `quietInterface`, `soundChoices`); nothing about sound is sent to the server.


---

## Skills & Tags Manifest

**35 registered skills**, partitioned by an **agent allowlist**
(`SkillDef.agents`). The allowlist — not the trigger, not the category — is what
the dispatcher enforces. A skill a given agent is not on cannot be called by it,
and the refusal comes back as a legible receipt so the model can correct itself.

Implementations: `engine/skills/builtin/mechanics.py` (14),
`engine/skills/builtin/livelihood.py` (10), `engine/skills/builtin/items.py`
(6), `engine/skills/builtin/assistant.py` (3),
`engine/skills/builtin/quests.py` (2). Verify with:

```powershell
.\.venv\Scripts\python.exe -c "import engine.skills.builtin, engine.skills.builtin.quests; from engine.skills.registry import SKILL_REGISTRY as R; tools = sorted(R.all_tools(), key=lambda s: (s.category, s.name)); print(len(tools)); [print(f'{s.name:20} {s.category:10} {s.trigger:9} {s.agents}') for s in tools]"
```

| Skill | Category | Trigger | Callable by |
|-------|----------|---------|-------------|
| `collections` | GAME | optional | storyteller |
| `craft_item` | GAME | optional | storyteller |
| `eat` | GAME | optional | storyteller |
| `encounter_approach` | GAME | required | storyteller |
| `equip_item` | GAME | optional | storyteller |
| `flee` | GAME | optional | storyteller |
| `forage` | GAME | optional | storyteller |
| `list_recipes` | GAME | optional | storyteller |
| `move_to` | GAME | required | storyteller |
| `query_equipment` | GAME | optional | storyteller |
| `query_forage` | GAME | optional | storyteller |
| `query_inventory` | GAME | optional | storyteller |
| `query_work` | GAME | optional | storyteller |
| `resolve_skill_check` | GAME | required | storyteller |
| `rest` | GAME | optional | storyteller |
| `roll_dice` | GAME | required | storyteller |
| `sleep_until` | GAME | optional | storyteller |
| `trade` | GAME | optional | storyteller |
| `trade_browse` | GAME | optional | storyteller |
| `trade_buy` | GAME | optional | storyteller |
| `trade_haggle` | GAME | optional | storyteller |
| `trade_quote` | GAME | optional | storyteller |
| `trade_sell` | GAME | optional | storyteller |
| `unequip_item` | GAME | optional | storyteller |
| `use_item` | GAME | optional | storyteller |
| `work` | GAME | optional | storyteller |
| `change_form` | NARRATIVE | optional | **assistant** |
| `grant_hint` | NARRATIVE | optional | **assistant** |
| `inspect_item` | NARRATIVE | optional | storyteller |
| `query_encounter` | NARRATIVE | required | storyteller |
| `query_evil_state` | NARRATIVE | required | storyteller |
| `query_quests` | NARRATIVE | optional | storyteller |
| `reveal_lore` | NARRATIVE | optional | **assistant** |
| `set_narrative_flag` | NARRATIVE | optional | storyteller |
| `advance_world_tick` | SYSTEM | system | **system only** |

`advance_world_tick` is deliberately unreachable from either agent. Exposed to
the model, an unbounded `days` argument is a time machine: negative values
rewound the calendar and large ones jumped the world straight to CONSUMING in a
single call. Time advances through play — travel, rest, work — or not at all.

| Tag | Effect | PR |
|-----|--------|-----|
| `[IMAGE:prompt]` | ComfyUI still | 9 |
| `[CUTSCENE:id]` | Video cutscene | 9 |
| `[VOICE:style]` | TTS style | 9 |
| `[STAT:name±val]` | Stat delta (requires tool receipt) | 5 |
| `[ACTION:x]` | Game event | 5 |
| `[MOOD:x]` | Tone metadata | 5 |

---

## PR Plan — complete

The original twelve-PR build plan, with t-shirt sizes. **All twelve shipped.**
It is kept as a record of how the game was assembled; what the code does *now*
is described in the sections above and in
[The Overhaul (P1–P11)](#the-overhaul-p1p11) below, which corrected a great deal
of it.

### PR1 — Repository Scaffold ✅ (S)
- **Files:** `pyproject.toml`, `requirements.txt`, `pytest.ini`, `config/default.yaml`, `engine/config.py`, `launcher.py`, `scripts/start.ps1`, `tests/conftest.py`
- **Dependencies:** none
- **Done when:** `pytest` runs; `python launcher.py --help` works

### PR2 — GameState + EvilTicker ✅ (M)
- **Files:** `engine/game/state.py`, `evil_ticker.py`, `locations.py`, `dice.py`, `plot.py`, `engine.py`, tests
- **Dependencies:** PR1
- **Done when:** serialize round-trip; evil monotonic; phase boundaries tested

### PR3 — Skills + Rules Engine ✅ (M)
- **Files:** `engine/skills/registry.py`, `builtin/mechanics.py`, `engine/mcp/scene_rules_engine.py`, `games/clockwork-dark/data/economy.yaml`, `content/scenes/clockwork/clockwork_skills.py`, `test_skill_enforcement.py`
- **Dependencies:** PR2
- **Done when:** SceneRulesEngine R001–R005 tests pass; **not** Evaluator (that's PR5)

### PR4 — LMSClient + StreamProcessor ✅ (L)
- **Files:** `engine/llm/client.py`, `events.py`, `profiles.py`, `speculative.py`, `engine/agents/stream_processor.py`
- **Dependencies:** PR1
- **Done when:** Mock SSE tests pass; `infer_processed()` extracts `[IMAGE:]`, `[CUTSCENE:]`, `[STAT:]`; speculative draft→refine fallback

### PR5 — Storyteller Agent ✅ (L)
- **Files:** `engine/agents/storyteller.py`, `evaluator.py`, `tool_dispatcher.py`, `prompts.py`
- **Dependencies:** PR3, PR4, **PR11 stub OK**
- **Done when:** JSON parse, tool_calls execution, Evaluator retry on hallucinated mechanics, mock LLM tests pass

### PR6 — Assistant Agent ✅ (M)
- **Files:** `engine/agents/assistant.py`, `engine/skills/builtin/assistant.py`, `engine/media/stt.py`
- **Dependencies:** PR4 minimum; full integration PR5
- **Done when:** Agency silent/help branches, form system, grant_hint/reveal_lore/change_form skills, STT stub, mock LLM tests pass

### PR7 — ProcGen Edgewood ✅ (M)
- **Files:** `engine/game/procgen.py`, `games/clockwork-dark/data/procgen_templates/edgewood.yaml`, extended `ProcgenResult`
- **Dependencies:** PR2
- **Done when:** Same seed yields identical NPCs/buildings/forest; 8 NPCs (5 canon + 3 procedural), 12 buildings, `new_game_state()` helper, tests pass

### PR8 — WorldSim + Traders ✅ (M)
- **Files:** `engine/world/world_sim.py`, `engine/world/schedules.py`, `games/clockwork-dark/data/world/schedules.yaml`
- **Dependencies:** PR2, PR7
- **Done when:** `WorldSim.on_tick` advances evil + schedules; forced `caravan_arrival` stores rumor/event; militia gated by awareness; tests pass

### PR9 — Media Pipeline ✅ (L)
- **Files:** `engine/media/comfyui.py`, `tts.py`, `cutscene.py`, `pipeline.py`, `interceptors.py`, `games/clockwork-dark/data/procgen_templates/comfyui.yaml`
- **Dependencies:** PR4
- **Done when:** ComfyUI queue receives image jobs (mock/placeholder), TTS text fallback, cutscene phase-shift budget, Storyteller turn emits `media` dict, tests pass

### PR10 — Frontend Scene ✅ (L)
- **Files:** `content/scenes/clockwork/*`, `engine/scenes/flask_scene.py`, `launcher.py`
- **Dependencies:** PR5, PR6, PR7, PR8, PR9
- **Done when:** Browser loads `:5573`; REST + Socket.IO `player_choice` emits `turn_update`; health/new/choice/state routes work; tests pass

### PR11 — RAG Lore Seed ✅ (M)
- **Files:** `engine/lore/manager.py`, `engine/lore/interceptors.py`, `scripts/seed_lore.py`, `games/clockwork-dark/data/lore/*.md`
- **Dependencies:** PR1
- **Done when:** `seed_lore.py` ingests markdown; FTS retrieval returns chunks; LoreInject + AwarenessGate wired to Storyteller; tests pass

### PR12 — Vertical Slice Playtest ✅ (S)
- **Files:** `tests/test_vertical_slice.py`, `scripts/simulate.py`
- **Dependencies:** PR1–PR11
- **Done when:** two ~40-turn scripted playthroughs (baker, Millhaven) against a
  deterministic mock LLM assert the clock advanced, evil rose with it, a
  mid-run save resumed identically, the prompt fit the budget, the ledger
  accumulated and the model saw prior turns, a quest completed, the baker never
  unlocked the Whisper arc, every payload was JSON-serializable, and stamina
  never pinned at zero.

---

## The Overhaul (P1–P11)

The PR plan above describes how the game was *built*. It is complete. What
followed was a correction pass, numbered P1–P11, which is where most of the
architecture in this document actually came from. The suite went from 97 tests
to 600+ during the overhaul; it stands at **1,707 passing (19 skipped)** now,
plus 86 client tests under `ui/tests/` run by `npm test`. Run them rather than
trusting this line — it has been stale before.

| Phase | What it did |
|-------|-------------|
| **P1** | State serializer split; `clock.py` and derived time; atomic saves + migrations; ContextVar session isolation; thread-safe lore; RNG isolation; skill agent allowlist; system-only time skills; session lock + autosave; TTS bytes → disk |
| **P2** | Narration streaming; `engine/memory/` (ledger, rolling summary, token budget, stable-first block order); LM Studio transaction/gate/JSON schema/tool calls; turn loop; stack config with `config/local.yaml` deep-merge; Voxtral TTS |
| **P3** | Vite + React UI: design tokens, socket store, components and screens; Jinja serves the built app; UI contract tests |
| **P4 / P5** | Survival (hunger, rest, the stamina soft-lock fix); the 7-skill taxonomy, difficulty bands, itemised modifiers, degrees; `effects.py` single mutation dispatcher; archetypes → starting kit; `skill_check`/`dc_mod` contract removed |
| **P6** | Encounters as contested scenes; edge `danger_dc` finally read; wounds; death rules |
| **P7** | Quest engine — 26 quests across 4 awareness-gated arcs, engine-only stage predicates, `set_narrative_flag` as the model's one lever |
| **P8** | Media providers: shipped art pack → cache → live generation (off by default) → deterministic procedural SVG |
| **P9** | Content pass: items registry, economy, recipes, art manifest, content-integrity tests |
| **P10** | Cutscene and settings UI; `engine/stack.py`, `launcher.py --stack/--check` |
| **P11** | Hardening: `scripts/doctor.py`, `tests/test_vertical_slice.py`, `scripts/simulate.py`, and this documentation correction |

### Overhaul II — the engine/story separation

Where P1–P11 fixed mechanisms, this pass answered a different question: *what is
the engine and what is one story's answer?* What landed:

| | What it did |
|---|---|
| **The manifest** | A story is `games/<slug>/`, declared by `game.yaml`. An undeclared `paths.*` key resolves to nothing instead of silently falling through to the flagship's content |
| **Declared state** | `state.yaml` — every value a story shows, with bounds, owners and a visibility (`public` / `veiled` / `hidden`). One declaration reaches the prompt, the sheet and the save |
| **The roster** | `agents.yaml` — the cast, its voices, and what each agent may read and write. The multi-agent turn (plan → negotiate → commit) is `engine/agents/pipeline.py` |
| **Declared capabilities** | Doom, decks, threads, endings, epilogues, recipes, challenges: each runs only for a story that declares it |
| **The director's four waits** | `director.ensure_scene` deals nothing while a hand is open, a job is under way, an encounter is open, or (a story declaring `paths.social`) an in-person social scene is open; the deal waits unspent |
| **The default scene** | Moved from `content/scenes/clockwork/` into `engine/scenes/`; it was serving every story already |
| **The UI plugin** | `ui.plugin` in the manifest picks a client plugin, so two stories can share one look. A borrowed plugin lends its look and not its voice |
| **The finale chain** | Ending eligibility → lock → Speak·Act·Seal → epilogue, all story-declared |
| **Three more stories** | `wicked-garden`, `neon-city`, `dev-story` — each shaped differently enough to fail where the flagship would not |

---

## Open Questions

| Question | Status |
|----------|--------|
| Permadeath? | **Settled.** Respawn in Edgewood Square: 10 hours lost, 35% hp, half the purse, a −2 wound for 5 days. `state.ended` only on a second death during `consuming`. See `games/clockwork-dark/data/rules/death.yaml` |
| Video cutscene budget | **Settled.** Phase shifts only (`media.cutscene_budget: phase_shift_only`) |
| Live image generation | **Settled: off by default.** A Grok Imagine still takes 2–3 minutes, which cannot sit inside a real-time turn. Shipped art pack first, then cache, then procedural SVG |
| Spoken narration | **Settled: off by default.** Measured at ~21× slower than realtime on the reference machine (73.9 s of compute for 3.44 s of audio) |
| Multiplayer | Deferred |
| Nexus KMS | Optional; local SQLite FTS is sufficient |
| Character creation depth | Archetype only — archetypes now carry stats and a starting kit |
| Repeatable income / food economy | **Settled.** Foraging (`engine/game/foraging.py`) is the repeatable, gold-free tier; the `pauper` simulator policy survives 200 turns spending zero gold. See DESIGN_REVIEW.md **R-05** |

---

## Related Documents

- **[AUTHORING.md](AUTHORING.md)** — How to write a story: the manifest, the declared state, the roster, the UI plugin. The document that replaces reading engine source for that job
- **[CLAUDE_DESIGN_BRIEF.md](CLAUDE_DESIGN_BRIEF.md)** — Art direction, UI, ComfyUI prompts for design agents
- **[CLAUDE_CODE_BRIEF.md](CLAUDE_CODE_BRIEF.md)** — Implementation spec for coding agents
- **[DESIGN_REVIEW.md](DESIGN_REVIEW.md)** — What the overhaul found, what it fixed, and what is still open
- **[GOVERNANCE.md](GOVERNANCE.md)** — The governance chain, and the **NOT WIRED** tables
- **[STATE.md](STATE.md)** — The declared-state system in full

## Tools for keeping this document honest

| Command | What it proves |
|---------|----------------|
| `.venv\Scripts\python.exe -m pytest tests/ -q` | The whole suite |
| `.venv\Scripts\python.exe -m pytest tests/test_vertical_slice.py -q` | Two long playthroughs; the properties that only break at length |
| `.venv\Scripts\python.exe scripts\simulate.py --policy all --turns 200` | Every balance number quoted above |
| `.venv\Scripts\python.exe launcher.py --check` | Which local services are up and what you lose without each |
| `.venv\Scripts\python.exe scripts\doctor.py` | Environment, config, content and data integrity |
| `npm test --prefix ui` | The client: the plugin contract across all five plugins (`_engine` included), the core reducer, and the veiled-meter rule |
| `npm run build --prefix ui` | Rebuilds the committed `static/dist` from `ui/src`, after `tools/check-styles.mjs` passes. Nothing detects a STALE dist — it is checked in, so a `ui/src` change that is not rebuilt and committed simply does not reach a player. `tests/test_ui_contract.py` proves the dist that is there is complete and offline-clean, not that it is current |

---

*End of design document.*