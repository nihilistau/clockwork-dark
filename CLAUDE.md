# CLAUDE.md — The Clockwork Dark

@AGENTS.md

Everything above is imported from [AGENTS.md](AGENTS.md): the start-here reading
list, the twelve critical rules, the working conventions, verification and the
canon ids. They live there once, tool-neutral, so no second copy can drift.
**Change a rule in AGENTS.md, never here.** This file carries only what changes
release to release.

## Status

**v0.29.0** (THE LONG CON's overhaul: the run opens at 15:00 with the client in the chair (`entry.start_hour`), no hunger and a cot, roads that bite, the book's four threads and its overlay, 22 one-card decks carrying the case, the frame filled from play and the interview in the parked car, six endings locked at eight doors, the stage and people strip, a doors harness and balance pass, and a whole-branch review; its 27-plate art pack, T15, and live play, T16, were deferred by the owner on 2026-12-08, and T16b, their review, was skipped with them) is the current release, after **v0.28.0** (NEON CITY's overhaul: gated roads and roads that bite, heat-tiered encounters and markups, the story's own effect bounds and the V1 validator check, 44 one-card decks carrying the critical path, a secret undercroft and bunker, nine endings locked at twelve doors, the paper and the kit pressing engine intents, a contact strip, closed roads and an ending plate, a doors harness and balance pass, and T9b's encounter triggers, found by T11b's screens; its 88-plate art pack, T15, and live play, T16, were deferred by the owner on 2026-12-05, and T16b, their review, was skipped with them), **v0.27.0** (The Wicked Garden's overhaul: each day ends in a night and a morning of your own, forced cards that keep their chapter, the bargains struck and renegotiated by cards and the contracts overlay, the labyrinth dealt, all 23 endings locked at doors, four court visits, counterfactual echoes, a doors harness and balance pass, the overlays' verbs, and the people strip, ending plate and night line; its 31-plate art pack and live play were deferred by the owner on 2026-12-01), **v0.26.0** (engine correctness and tools, the owner's triage of an outside review: negations and third-party checks scoped to the clause, intent options ranked before the cap, a test suite that runs in 39.5 minutes where v0.25.0's took 93.0, counterfactual echoes in epilogues, the turn journal, checkpoints, branch and what-if with Studio's Runs tab, a per-model compliance record and report, and the barter screen, the no-session map and a respawn's open hand made to agree with the verbs), **v0.25.0** (The Clockwork Dark's overhaul: four people placed, two secret places, every road banded, the eight endings each locked at a door by a card dealt where its person is, fourteen decks and 34 cards carrying the critical path, Sera's levy and Sergeant Venn's bargain, overlays that press engine intents, a 47-plate art pack made on Forge Neo, the doors harness and its balance pass, and live play on LM Studio, T16), **v0.24.1** (a repair: the GOVERNANCE file check left the gitignored `config/local.yaml` out, found by CI on Linux) and **v0.24.0** (sound effects for the engine and every story, READ RECEIPTS' morning after and four more life-event decks, and v0.23.0's deferred tail); v1.0.0 (every story finished, each with its art and live play) is next (CHANGELOG.md has every release since 0.4.0;
each story's own changes are in `games/<slug>/CHANGELOG.md`).

**Windows, v0.29.0 (`scripts/run_tests.py full --limit-minutes 240`, measured 2026-12-08 at
the release): 10306 passed, 32 skipped, 0 failed in 48.6 min** (v0.28.0: 10064 passed, 32 skipped in 52.3 min;
parallel phase 9786 passed, 17 skipped in 34.7 min; serial phase 520 passed, 15 skipped in 13.9 min).
No test failed in either phase, so the run has no `FLAKY (passed on solo re-run)` line, and it printed no
`add to HEAVY_UNITS` advisory (`tests/tiers.py::HEAVY_UNITS` unchanged). The heaviest units: `tests/test_social_save_size.py`'s
day-180 attentive and bachelor saves 2030 s and 2021 s (devoted 663 s), `tests/test_social_turn_cost.py`'s day-60 pin
772 s, `tests/test_simulate_crossing.py`'s `three_seeds` fixture 394 s, `tests/test_simulate_thief.py::measured_living`
324 s, `tests/test_social_commit_scope.py`'s rollback pin 240 s, `tests/test_simulate_social.py`'s latency rows 167-244 s and
dead-server row 220 s, `measured_collisions` 157 s, `tests/test_simulate_crossing.py::test_a_drifter_run_replays_from_its_seed`
136 s. The three slow social files passed on this branch (their first run here). The 32 skips are the known set
(v0.28.0's list, unchanged): `tests/test_llm_live.py` (unless `CLOCKWORK_LIVE_LLM` names the configured model
server); the ten tests of `tests/test_docker_smoke.py` (opt-in); the stamina soft-lock test's stories with no rest verb; a story's choice-word-limit check where the story states none;
`tests/test_constraints.py`'s installed-version check for `faster-whisper` and `gunicorn`; the POSIX-only tests; one bus test
skipped by design; and `tests/test_media_xai.py::test_the_suite_never_resolves_the_repositorys_key_file` (it needs the owner's
gitignored `xai_api_key.txt`). Plus **1009 client tests** in 68 files under `ui/tests/` (`npm test --prefix ui`; `npm ci
--prefix ui` once first). **The layout check passed** for THE LONG CON, with no fix needed
(`scripts/screenshot_runs.py --root <scratch> --only the-long-con`, then `--serve the-long-con --exit-with-parent` and
`ui/tools/layout-check.mjs --story the-long-con`): the start, sounds, card, closed, encounter and play runs, 23 ok lines at
1366x768, 900x600, 390x844 and 844x390, one advisory (the encounter run at 1366x768: `logStarved`, the log shorter than the
shelf; an advisory, not a failure). `dist` was not rebuilt at the release and its committed check passed with the suite;
`scripts/doctor.py` was not re-run. The second `fast` run (T14, 2026-12-08): parallel 9601 passed, 17 skipped; serial 344 passed,
3 skipped; 12.3 min whole, green. **Not run for this release: live play** (THE LONG CON has never been narrated by a
model; T16, deferred by the owner on 2026-12-08), **the art pack** (T15's 27 plates on Forge Neo, deferred the same day;
T16b skipped) and the simulators beyond T9's doors harness (`scripts/simulate_case.py`, seeds 0-39, rows missed and recorded
under Deliberately deferred). **The hunger measurement (T0):** The Wicked Garden and Dev Story measure "hungry" on day 2 and
"starving" on day 3 by the raw clock (`engine/game/survival.py`); the owner was told, and the fix is a separate v0.29.x patch
with its own sanction. Sanctions S34 (T3, THE LONG CON's catalogue row) and S35 (this release's version, 0.1.0 to 0.2.0) were
issued; no S36 was. Re-measure and restate these at every release rather than trusting this line.
A bare `pytest` is the fast tier since v0.21.1 (`slow` and `process` left
out); the numbers above are `--full`.

**Live play, v0.25.0 T16 (2026-11-10, mid-release):** the flagship played live on the owner's
LM Studio with `gemma4-26b-a4b-qat-uncensored-hauhaucs-balanced` (the only model loaded), in the
browser pane, on a scratch storage root. `tests/test_llm_live.py` with `CLOCKWORK_LIVE_LLM=lmstudio`:
**6 passed** in 2.3 min. The run (21 turns in about two hours, seed 16) reached part of Act I:
the clearing, the dog encounter on the road, the bakehouse's `B1` card (Maris taking the player on),
the oven shift, the square, Odran and the snare-line encounter. Pressed live: eat, buy, use, a shift,
an encounter approach by click, a card, and a buy while a card was dealt (refused, and the prose
said so). What was not reached, what the model did and what was found: Deliberately deferred.

**Linux** (measured mid-release, not re-run at the release: T20 started no
container): in `python:3.11-slim-bookworm` (pinned by digest, docs/HOSTING.md
§ Linux) on a clone in a container volume, installed with `-c
constraints.txt`, **4641 passed, 8 skipped, 0 failed in 25m43s** (T4,
2026-09-30; the skips the owner's set, the Design_files-only Garden test and
two Windows-only `PATHEXT` tests); and under **gunicorn 23.0.0** the hosted
test files, **178 passed, 2 skipped** (T13, 2026-10-05), every real front
door and worker started as `-m gunicorn -c deploy/gunicorn.conf.py
<wsgi>:app`. The container's Node build matches the committed `dist` whole
(`ui/index.html` and its built copy are LF by `.gitattributes`). **CI**
(`.github/workflows/ci.yml`: `suite`, `client` and `image` on
`ubuntu-latest`) first ran on the v0.20.0 push (run 37420365350,
2026-10-06): `client` passed on Node 24 in 20 s; the suite took 40m01s,
**5790 passed, 22 skipped, 1 failed** (a drain-window timing margin in
`tests/test_admin_model.py`); `image` built but its container refused CI's
own random hex cookie key, fixed in v0.20.1. v0.20.1's run passed `image`
and `client`; its suite failed the same drain test on Linux alone, a test
that read gunicorn's refused respawn as the restarted worker (fixed in
v0.20.2, reproduced and re-run in `python:3.11-slim-bookworm` under gunicorn
23.0.0: `tests/test_admin_model.py` 32 passed). **v0.20.2's run (37429512117,
2026-10-06) was fully green**: `image` 33 s, `client` 19 s, the suite 40m22s.
The README carries the workflow's badge.

**Docker** (T18, 2026-10-06): `docker build -t clockwork-dark .` built a
327 MB image (110 MB of it the committed art) from the pinned base;
`tests/test_docker_smoke.py` (the real compose file, two stories, a stub
model server inside the container) **10 passed in 72 s**: uid 10001 under
tini, a read-only root with no capability, no secret in the image, every
child under gunicorn, two accounts each playing a streamed turn through the
front door's WebSocket relay without reaching each other's run, the admin
panel seeing both, a killed gunicorn master's orphan reaped, and `docker
compose stop` draining a turn in flight to its player and exiting 0.
`host.docker.internal` reached a server on the Windows host's loopback
(Docker Desktop, engine 29.8.1). No live model was called.

**vLLM** (T19, 2026-10-06): `vllm/vllm-openai:v0.31.0` under Docker
Desktop on the RTX 2060 (sm_75: the V1 engine, TRITON_ATTN, `--dtype
half`), Qwen/Qwen3-1.7B (Qwen3-4B's download declined),
`--gpu-memory-utilization 0.90` measured from `nvidia-smi`.
`tests/test_llm_live.py` with `CLOCKWORK_LIVE_LLM=vllm`: 6 of 6 with
`--reasoning-parser qwen3`; without it 5 of 6, the HUE & CRY turn looping on
whitespace under the grammar to the cap once, then 2 of 2 on a re-run. The
`vllm` row is verified against **vLLM 0.31.0** (bar `mcp_integrations`),
its fixtures recorded. Not run: the game container narrating through
`http://vllm:8000/v1`.

**Hosted mode** (v0.20.0; docs/HOSTING.md): `hosting.enabled` (off by
default, and then `engine/hosting/` is never imported) turns the game into a
small group's server. Operator-made accounts (`scripts/users.py`; the first
admin with `add <name> --admin`), a signed-cookie login, one HTTP gate and
one socket wrapper (`FlaskScene.on`) on every route and event, every run and
save owned by an account (another's id answers as a missing one), generic
errors with a logged reference, and the §6.7 refusals (the studio,
`llm.mcp.enabled`, the Settings save). **The supervisor** (`python -m
engine.hosting.supervisor`, or `launcher.py` with hosting on) runs a worker
process per `hosting.stories` slug and the front door, over a loopback bus
with a single-use token per child start: health checks, crash restarts with
backoff and a hold-down, drained start/stop/restart operations, per-process
logs, a bounded shutdown that stops the front door last. **One model-server
queue for every story** (`engine/hosting/supervisor/queue.py`): FIFO, a turn
admitted before any mechanic runs (busy = refused untouched), one live run
and one narration ticket per account, a wall-clock deadline per turn, a
reclaim backstop. **The front door** (`engine/hosting/frontdoor/`): one port,
one login, the story picker, HTTP proxied and the game's WebSocket relayed
to the chosen worker, the cookie's one writer, forwarded headers trusted by
the proxy token alone, long holds and turn slots capped so logins always
have threads. **gunicorn** on POSIX (`deploy/gunicorn.conf.py`, one
`gthread` worker), the development server elsewhere. **The admin panel**
(`/admin`, `engine/hosting/admin/`): Users, Sessions, Saves, Stories, Model
server (a drained, rolled-back apply to the admin layer), Queue, Metrics,
Errors and Audit, behind a role, a re-auth and CSRF; metadata only, never
play text (`tests/test_admin_no_play_text.py`); every change written first
to the audit log (`engine/hosting/audit.py`). **Metrics** in a closed
schema (`engine/hosting/metrics_schema.py`), kept by the supervisor in
SQLite. **Docker**: `Dockerfile`, `config/docker.yaml`, `docker-compose.yml`
(published on the host's loopback, a `vllm` profile).
Seven stories ship. READ RECEIPTS (`read-receipts`, v0.22.0, reworked in v0.23.0) is endless
(`endless: true`, no ending, by the owner's brief): a dating story played on
a phone, its cast run by the engine, and `tests/test_finales.py` holds that it
declares no ending. The other six can each be played to an ending
(`tests/test_finales.py`): `clockwork-dark` (the flagship), `wicked-garden`
(the deck exemplar), `neon-city` (NEON CITY: THE CROSSING), `the-long-con` (THE
LONG CON, the first graph/deck hybrid), `dev-story` (the annotated bench) and
`hue-and-cry` (HUE & CRY, now with jobs — `burgle` a house, stage by stage,
with flashbacks and a guild contract, on top of the Lantern Watch — and
agendas: a seed-chosen thief robs the city by night under the Magpie's name,
Captain Ardane hunts, Silas Crook works the guild, all of it authored and
deterministic, never a model plan — and, since v0.14, a living city: beds and
bread, scrounging, honest work, night streets, seven factions and the city's
lore, with its three secret places findable — and, since v0.15, a guild
economy: the `craft` verb at the Porters' Hall bench, the Magpie's Hoard,
four blackmail squeezes and the fences' credit — and, since v0.16, Acts I
and II: the barge opening's three choices made real, the Honest Company's
initiation deck, the Lantern House's interrogation deck on every arrest, the
Magpie's trail laid through the houses, and the front desk's alibi and
accusation — and, since v0.17, Act III: the Hanging Fair on Gallows Green
(days 10–12), the gallows for a thief held since before it, the jailbreak,
and `death.yaml` (hp 0 respawns in the Snuffs; dying held at the fair is The
Rope), with all eight endings, each through its own door and each earned:
Cleared, A Lantern, Honest After All, Partners, The Legend, Guildmaster, The
Dapper's City and The Rope, the fail-forward — and, since v0.18, burglary
pays (the owner's decision: the fences pay about half a hot haul's value)
and `scripts/simulate.py --game hue-and-cry` runs its thief policies.
HUE & CRY is finishable; its screens, art and live play are still to come). Pick one with
`launcher.py --game <slug>`.

Since v0.19.0 the engine is model-server agnostic (`engine/llm/`, the
`llm:` config block): LM Studio stays the default, and llama.cpp's
`llama-server`, Ollama, vLLM and any other OpenAI-compatible server can
narrate every story, each through its row of `engine/llm/providers.py`.
Which of those facts were verified live, and how to run each server, is
[docs/MODEL_SERVERS.md](docs/MODEL_SERVERS.md).

## In flight

**HUE & CRY**, approved 2026-09-23, re-cut per feature after v0.9.0 shipped so
nothing sits unpushed for weeks; re-cut again (owner, 2026-09-25) once the
four engine features shipped, so v1.0.0 no longer waits at the end of the
roadmap as one release -- it ships as its own run of point releases, tagged
only once the last of them lands:

| Release | What | State |
|---|---|---|
| v0.8 | The audit release: presence in every story, outcome-aware evaluator, the "world moved" journal, leaks, dead code | **shipped** |
| v0.9.0 | Premises, plus the HUE & CRY skeleton | **shipped** |
| v0.10.0 | The Law | **shipped** |
| v0.11.0 | Jobs & flashbacks | **shipped** |
| v0.12.0 | Agendas | **shipped** |
| v0.13.0 | Engine seams for HUE & CRY's finish: secret places, custody + jailbreak, forced/repeatable decks, a terminal death, the clarity word, `generate_art --game` | **shipped** |
| v0.14.0 | Living city: survival, forage + Rooftop Road's hidden paths, labour, boons, night encounters, factions, city lore | **shipped** |
| v0.15.0 | Guild economy: crafting, the Magpie's Hoard, blackmail and fence-credit threads, Brask's gate | **shipped** |
| v0.16.0 | Acts I–II: arcs, the opening, initiation deck, interrogation deck, the Magpie's trail, the reveal and the alibi beat | **shipped** |
| v0.17.0 | Act III + eight endings: the Hanging Fair event and fair-day deck, the jailbreak, The Rope via `death.yaml`, per-ending tests | **shipped** |
| v0.18.0 | `simulate.py`'s thief policy, agenda collisions measured, welshing's cost for a fencing burglar and the careful pickpocket's deaths measured; the fences made to pay (owner decision) and the lockpick money loop closed | **shipped** |
| v0.19.0 | Model-server agnostic: LM Studio plus vLLM, the llama.cpp server, Ollama and other OpenAI-compatible backends | **shipped** |
| v0.20.0 | Linux as a first-class platform, and a hosted/web-served mode: auth, per-user sessions and saves, a production server, Docker -- with the supervisor and front door, the admin panel and its audit log, metrics, and vLLM run live | **shipped** |
| v0.21.0 | UI/UX overhaul, together with HUE & CRY's screens: the wanted poster, job panel and casing board as generic engine panels, portraits | **shipped** |
| v0.21.1 | Patch: test speed -- tiers, pytest-xdist hybrid runs, bounded runs (`scripts/run_tests.py`), libyaml, a shared HTTP client | **shipped** |
| v0.22.0 | A new story: a dating simulation played through a phone of apps (dating apps, texts, instant messages, voice and video messages, two-player games), a populated cast the engine runs, no endgame (owner's brief: docs/superpowers/briefs/2026-09-30-dating-sim-brief.md) | **shipped** |
| v0.23.0 | READ RECEIPTS rework: growth (people who change at their own pace, conversations and willingness that ramp up), no set time on dating, phone numbers that work, places (the player's apartment and its rooms, 3-4 homes for the cast) with their art, and real-life events and meet-ups happening outside the phone; slice of life, no ending (owner's brief, with its addendum: docs/superpowers/briefs/2026-10-13-read-receipts-growth-brief.md). **Addendum 4 (2026-10-22, after the owner's playtest; docs/superpowers/specs/2026-10-22-v0.23.0-addendum4-world-interaction.md)** is part of it: the world's choices survive phone actions, a plan is kept where you stand (they arrive, the scene opens, `Wait for {name}`), the person is somewhere, a quiet phone while together, typing in the world (a typed line runs ONE offered choice or a scene move, or is narrated only), background people at venues and chance meetings with live contacts, T23A-T23H; replayed end to end in `tests/test_rr_playtest_replay.py` and `ui/tests/rr-playtest.test.jsx`, with the browser-pane walk (A4 §7.5, T31) deferred, and still not done (below) | **shipped** (its tail moved into v0.24.0: T29b ran as v0.24.0 T11, T32 as T13, T33 is T14; T31 was deferred again by the owner, 2026-10-26) |
| v0.24.0 | Sound effects for the engine and every story (owner's brief: docs/superpowers/briefs/2026-10-13-sound-effects-brief.md): sound as client-side data (`content/sounds/sounds.yaml` and a story's `paths.sounds`; twenty-five engine events; synth sounds, fifteen CC0 Kenney `.ogg` files with synth fallbacks, 216,524 of a 1 MiB budget), the server's two routes and file route, the client sound engine and triggers, the settings, the audition page (`/?sounds=1`) and a palette for each of the six played stories (dev-story hears the engine's set); READ RECEIPTS' morning scene after a stay-over, four more life-event decks (`lift_out`, `family_visit`, `wedding_invite`, `neighbour_party`), the lift fix and the news windows (moved from v0.23.0 at its checkpoint C1); and v0.23.0's deferred tail: the full balance pass (T11: 19 rows banded, 19 deferred by data, one data change), the docs pass (T13) and the whole-branch review (T14). **T12, live play with a model (the addendum-4 meet-up walk, listening to the sounds), was DEFERRED by the owner on 2026-10-26** (Deliberately deferred) | **shipped** |
| v0.25.0 | The Clockwork Dark overhaul (docs/superpowers/specs/2026-10-27-v0.25.0-clockwork-dark-overhaul-design.md): the eight endings at doors, the critical path on cards, Sera's levy and Venn's bargain, four people placed, two secret places, every road banded, overlays that press intents, the encounter and sheet screens, a 47-plate art pack (Forge Neo), the doors harness and balance pass (five rows missed, Deliberately deferred), live play on LM Studio in part (T16) | **shipped** |
| v0.26.0 | Engine correctness and tools (the owner's triage of an outside review, 2026-10-27): negation and third-party checks scoped to the clause, intent options ranked before the cap, the suite's runtime (39.5 min `full`, from 93.0), counterfactual echoes, the turn journal, checkpoints, branch and what-if, a replay inspector in Studio, a per-model compliance record and report, and the barter, no-session map and respawn fixes | **shipped** |
| v0.27.0 | The Wicked Garden overhaul (docs/superpowers/specs/2026-11-30-v0.27.0-wicked-garden-overhaul-design.md): the calendar's nights and mornings, forced cards that keep their chapter, the bargains wired (cards and overlay), the labyrinth dealt, all 23 endings at doors, four court visits, counterfactual echoes, a doors harness and balance pass, the overlays' verbs, the people strip, ending plate and night line, and the whole-branch review's fixes | **shipped** (2026-12-01; `run_tests.py full` 9682 passed, 39 skipped, 0 failed in 43.0 min; its 31-plate art pack, T15, and live play, T16, were **deferred by the owner on 2026-12-01**) |
| v0.28.0 | NEON CITY overhaul (docs/superpowers/specs/2026-12-04-v0.28.0-neon-city-overhaul-design.md): gated roads, heat-tiered encounters and markups, the story's own bounds and the V1 validator check, one-card decks carrying the critical path, nine endings at twelve doors, the paper and the kit on intents, a contact strip, closed roads and an ending plate, and T9b's encounter triggers | **shipped** (2026-12-05; `run_tests.py full` 10064 passed, 32 skipped, 0 failed in 52.3 min; sanctions S30-S33; its 88-plate art pack, T15, and live play, T16, were **deferred by the owner on 2026-12-05**, T16b skipped with them) |
| v0.29.0 | THE LONG CON overhaul (docs/superpowers/specs/2026-12-07-v0.29.0-the-long-con-overhaul-design.md): the opening at 15:00 (`entry.start_hour`, E1), no hunger and a cot, roads that bite, the book's four threads, 22 one-card decks carrying the case, the frame filled from play and the interview in the parked car, six endings at eight doors, the book overlay, the stage and people strip, a balance pass | **shipped** (2026-12-08; `run_tests.py full` 10306 passed, 32 skipped, 0 failed in 48.6 min; sanctions S34 and S35; its 27-plate art pack, T15, and live play, T16, were **deferred by the owner on 2026-12-08**, T16b skipped with them) |
| v1.0.0 | Every story finished, each with its art and live play -- `hue-and-cry`'s being a thief mistaken for "the Magpie" in the candle-port of Tallowmere, eight endings, a ~55-plate Grok art pack -- tagged only once this lands. `dev-story` is the engine's test bench, not a story, and is not overhauled | queued |

Re-cut once more by the owner on 2026-09-26: the platform releases (v0.19.0
backends, v0.20.0 Linux and hosting) land before v1.0.0, and the UI/UX
overhaul merges with what was HUE & CRY's own UI-plugin release into
v0.21.0, so the shared surfaces are built once, as engine panels.

Re-cut again by the owner on 2026-09-26 (during v0.16.0): after the UI/UX
overhaul, each of the other five stories gets the full HUE & CRY treatment,
one a release (now v0.25.0 and v0.27.0–v0.29.0, Dev Story excepted): a design spec, its story and characters,
the engine systems apt to it, every ending reachable and tested, measured
balance, reviews, UI screens and art. A large story may take two minors,
which shifts the later numbers. v1.0.0 now means all six stories finished,
with art and live play for each -- and READ RECEIPTS, the seventh, endless
story, counts too: it needs its art and live play like the others (owner,
2026-10-13, docs/superpowers/briefs/2026-10-13-read-receipts-growth-brief.md). The owner does not approve each
overhaul's design: write the spec, have it reviewed (opus), build it, and
keep going.

Re-cut again by the owner on 2026-09-30 (during v0.20.0): v0.22.0 is a
new story, a dating simulation, and the overhauls move up one, to
v0.23.0-v0.26.0. Dev Story leaves the overhaul list: it was only ever a
testing ground, not a story. The new story's brief is the owner's own,
kept verbatim in docs/superpowers/briefs/2026-09-30-dating-sim-brief.md;
its design follows the same rule (spec, opus review, build).

Re-cut again by the owner on 2026-10-13 (during v0.22.0): sound effects for
the engine and every story (alerts, ringtones, button presses; brief
verbatim in docs/superpowers/briefs/2026-10-13-sound-effects-brief.md) were
added after v0.22.0, and the four overhauls moved up one. Then, the same
day, after playing v0.22.0: v0.23.0 is READ RECEIPTS' rework (growth, no
set time on dating, places and their art, real-life events and meet-ups
outside the phone; brief and addendum verbatim in
docs/superpowers/briefs/2026-10-13-read-receipts-growth-brief.md), sound
effects are v0.24.0 and the overhauls v0.25.0-v0.28.0. Same rule: spec,
opus review, build.

Re-cut again by the owner on 2026-10-27 (during v0.25.0): v0.26.0 is an engine
release from the owner's triage of an outside review (agreement's negation scope,
ranked intent options, test runtime, counterfactual echoes, a replay inspector,
a per-model compliance report), and the overhauls move up one: The Wicked Garden
v0.27.0, NEON CITY v0.28.0, THE LONG CON v0.29.0.

**Roadmap note for the owner (2026-10-22, v0.23.0 addendum 4): strangers at
venues.** v0.23.0 puts the world's people where they live: staff on shift at
venues and, by chance, your live contacts. It does NOT let you meet someone you
have not matched with (main spec §21 keeps that a non-goal). If you want it, it
is a release of its own (no row yet; say where it goes): a way to meet a
non-contact, a place for them in the cast, and a path from a chance
conversation to a number.

**The README is kept current at every release through v1.0.0** (owner
instruction, 2026-09-26): status, features and roadmap each release; new
screenshots at v0.21.0's release (its T16); the backends (v0.19.0) and hosting
(v0.20.0) documented when they land.

Every change updates the docs it makes stale: the story's CHANGELOG/README,
the root CHANGELOG/README, this file and AGENTS.md (AGENTS.md "Docs move with
the change").

Spec: [docs/superpowers/specs/2026-09-23-hue-and-cry-design.md](docs/superpowers/specs/2026-09-23-hue-and-cry-design.md).
Plans live in `docs/superpowers/plans/`; each release is executed
subagent-driven, one fresh subagent per task with review between (v0.14.0's
last three tasks and its release were finished inline, at the owner's word).

## Deliberately deferred

Recorded rather than fixed, so nobody mistakes them for forgotten work:

- neon-city ships **zero** art plates against 76 subjects (v0.28.0 added the undercroft's), its entry location
  included. The v0.28.0 art pack (T15, 88 plates on Forge Neo) was **deferred by the owner on 2026-12-05**; `data/art/MISSING-PLATES.md` lists the 76 subjects missing.
- the-long-con ships **zero** art plates against 27 subjects (eight places, six people, six ending plates, seven items,
  `data/art/subjects.yaml`; `data/art/manifest.yaml` maps nothing). The v0.29.0 art pack (T15, 27 plates on Forge Neo) was **deferred by the owner on 2026-12-08**, and T16b, its review, was skipped with it; `data/art/MISSING-PLATES.md`
  says 27 and lists 21: `scripts/art_missing.py` has no section for the six `gallery` ending plates (a GOVERNANCE row; T3's review).
- THE LONG CON's car encounter has no screenshot run (v0.29.0 T11): the car fires at heat 30 or the manifest read, which a no-model walk of
  `scripts/screenshot_runs.py` cannot reach, so the `encounter` run is the night doorman's scene (`tests/test_screenshot_runs.py` pins it).
- **The engine's hunger default** (v0.29.0 spec §6.3; `engine/game/survival.py:180`, `per_hour` 2.0): a story with no `survival.yaml` still accrues
  hunger. THE LONG CON opts out by data; The Wicked Garden and Dev Story do not, and measured at v0.29.0 T0 (raw clock, normal play) both are hungry on
  day 2 and starving on day 3. Changing the default moves their recordings, so it went to the owner as a separate v0.29.x patch with its own sanction, not
  made in v0.29.0.
- **The Wicked Garden's balance pass (v0.27.0 T10 and its fix round 1; `scripts/simulate_garden.py`,
  seeds 0-39, cap 400, 24 policies, each preferring its ending's clause writers and answering everything
  else uniformly; the root CHANGELOG has every table and lever) left four rows missed, measured and
  deferred by data, never widened.** Every ending's policy reaches its own ending in 40 of 40 runs but
  E2a and E6a (35: five runs short of favour 70, five with neither passport nor debt, each taken by the
  backstop), and no run reaches the cap. The one lever kept is clock winds (`day7_toll`'s
  `the_clocks_advance` no longer winds `briar_hunger`: the drifter's 42.5% to 22.5%, band 10-40%, no
  policy's run changed). Levers 1 and 2 (E3's favour and desire, E5's knowledge, `F2b`'s E2b seed and
  favour, each by 5) moved no run of 960.
  - The drifter ends at the fail-forward E4e in 65% of runs (band: no ending over 35%, E4e 25% or
    less). The cause is the door's offer: every door with nothing open offers `let_it_have_you` beside
    `not_yet`, as a peer, so a uniform player takes it about half the time at the first empty door,
    and nothing else is open to it (none of its runs is one clause short of an ending the levers reach).
  - `sophia_break` fills in 2.5% of drifter runs (band 10-40%); two winds +1 to +2 (`D7_06`
    `terms_will_discuss_leave`, `D7_02` `crisis_delta_seat_challenge`) moved nothing.
  - Turns to the lock: median 121-129 for every policy (band 130-240). The ten chapters hold about 120
    cards and the walks to a ground are short; no §10.3 lever reaches it.
  - No run cuts a thread with the mirror-glass knife (the law cuts 55). A policy presses a cut only
    when it helps its ending; a knife cut breaks the gift's thread (favour -12) and helps only by taking
    off a worn collar or ring, which no E2 policy wore, and the drifter's uniform morning press never
    met the knife (`DX_lior_in_the_water`, a day-5 pool card) with a knife-cuttable thread live.
  Measured and left: E2's `e2_no_collar` was the one clause shutting its ending in 40 runs of six
  policies (11 the drifter's; the T9 ruling); `hospitality_dawn` is settled by `D1_00` in every run
  that sealed it. (The three gate clauses that never decide a door alone are the row below.)
- **NEON CITY's balance pass (v0.28.0 T9, its fix round 1 and T9b; `scripts/simulate_crossing.py`, seeds
  0-39, cap 600, twelve policies; the root CHANGELOG has every table, lever and harness choice) left these
  rows missed, measured and deferred by data, never widened.** Re-measured in T9b with the roads biting (an
  encounter `trigger:` block, `data/encounters/rules.yaml`; before it no NEON road ever opened a scene): a
  scene on 7.3% of low legs, 21.5% of medium, 31.6% of the wire and 44.1% of the shadow ground. Every ending's
  policy reaches its own (the eight pens and the lift 40 of 40, the fail-forward 31), all nine endings are
  reached, the eight path policies stand at the lift by day 21 in every run, the labour ladders take §4.6's
  days, the person-keyed wait median is 6.0 h (in band since T9b), the hunted runner crosses by the undercroft
  (100%), the drifter is never knocked down (only the wanderer, 0.05 a run, never terminally), and every
  drifter run keeps a counterfactual line (T10's block stays). One lever is kept, the weather
  (`data/world/schedules.yaml`: rain 0.30, acid 0.50, storm 0.60 a day, from 0.20, 0.35, 0.40). Five were
  screened over seeds 0-19 and reverted (the pens' gates +5 moved `house_rules`' labour days 2 to 8; the
  offers -5 moved nothing into band; the critical path's stage heat doubled, in T9 and again in T9b, left
  `hunted` at 15% and 45%; T9b's tier encounters' weights doubled left it at 10% and pushed the wait row out).
  - The fail-forward's policy locks another ending in 20% of runs (band 15% or less): it pursues uniformly
    until it burns, and a uniform pursuit takes a commission or a crossing first.
  - The drifter ends at the fail-forward in 57.5% of runs (band 35%), the backstop alone 27.5% (band 15%): the
    core's `let_it_finish` 12, the backstop 11 (T7 m6: it stands at the lift with no pen open in 42.5% of
    runs; a `requires` on the descent road refusing an unpenned runner would retire door 9 and needs a spec
    ruling), the counter and the knockout 0. Blackout, the cheapest pen, is 0%. The wanderer reaches the lift
    in 5% of runs.
  - Days at the lock: median 6-13 for the eight path policies, 28 for the fail-forward (band 14-24); turns:
    median 119-146.5 for the five that miss (band 180-400; `quiet_floor` 180.5, `beta_city` 181,
    `standing_order` 205.5 and the fail-forward 375 are in band). The paths are short: no §10.3 lever that
    keeps the labour row reaches them.
  - Storms: the median storm wait 24.2 h (band a day; 23.9 h in T9): a storm lasts its declared day, waited
    out in two-hour rests, so the median sits on the band's edge and the scenes' hours tip it 0.2 h over.
    Storms come in 54.4% of runs (met), none blocking the crossing past day 25.
  - Heat: no drifter day ends at Hunted (0% of days, band 10-35%), though 5% of drifter runs (2 of 40) touch
    heat 70 within a day (median peak 41), and `hunted` reaches Hunted in 12.5% of runs (band 80%): the road
    scenes add heat only on a failure (+2 to +6), and no lever in §10.3's order brings the row into band (the
    critical path's stage heat at four times T9's first values took `hunted` to 45%, and `open_signal` to
    Hunted in 80% of its runs). No drifter run burns.
  - Collections: no drifter's purse falls to the debt clock's ₵80-150 floors, so the marker is never sealed
    (band 20-60% of drifter runs; the wanderer seals it in 7.5%).
  - Card coverage 55 of 57 (51 before the roads bit): never `G2`, `N2` (no policy carries papers); both are
    dealt by the card-only walks (`tests/test_neon_city_doors.py`).
  The harness's three choices (controller rulings, v0.28.0 T9 review): a clause that must stay false is kept
  by the beat that does not write it (measured the Garden's way, `walk_away` falls to 77.5% with 22.5% other,
  out of band, and Blackout to 85%); the drifter's pool adds the stand-somewhere quest objectives (without
  them it never crosses); its free action is uniform over verbs.
- **THE LONG CON's balance pass (v0.29.0 T9 and its fix round 1; `scripts/simulate_case.py`, seeds 0-39, cap
  400, nine policies; the root CHANGELOG has every table and lever) left these rows missed, measured and
  deferred by data, never widened.** No lever is kept. `D1`'s heat +16 to +14 (lever 1) brought
  `the_second_envelope`'s other-ending share 17.5% to 15% but took `clean_hands`' carbon losses 40% to 42.5%,
  out of the judged carbon row, so fix round 1 reverted it with every price and walk it moved. Screened and
  reverted: `clean_hands`' `quiet` 45 to 50 (25% to 20%, nothing into band), the frame's heat rule 55 to 60
  (nothing into band), the car's failure writing no frame +1 (lever 3b, seeds 0-19: the fail-forward's own and
  other shares into band, but its days 15, turns 172.5 and inquest 11 runs, two other policies' inquest runs and
  both interview rows out), Pell's price $15 to $18 (turns unmoved), `per_danger_dc` 0.03 to 0.02 and to 0.025
  (each pushed the fail-forward's days and turns and another row out). Every other row is in band, the drifter
  keeping a counterfactual line in every run (T10's block stays).
  - `clean_hands` locks another ending in 25% of runs and `the_second_envelope` in 17.5% (band 15%), all
    `the_frame_holds`: the frame fills before their doors (`clean_hands` declines the retainer, works the
    weighbridge and walks the car's roads longest).
  - The fail-forward's policy reaches its own in 67.5% (band 70%) and `the_frame_holds` in 32.5% (band 15%): it
    must lose the carbon to the car, each car failure writes the frame +1, and a frame full again after `TI_04`
    forces `AR1`. Its slowest walks reach the inquest (6 runs; its own ending by the backstop door, but the
    inquest row asks that no ending policy's run reaches day 15).
  - Turns to the lock: `fourth_page` 22 and `sarns_arithmetic` 19 (band 25-100); their days are 2, in band. The
    paths are short, and a price lever does not lengthen them (both take the retainer's $50).
  - `hothead` is interviewed in 77.5% of runs (band 80%: 31 of 40, one short); lever 6 (`TI_02`) decides what
    follows the interview, not whether it is dealt.
  - Card coverage 21 of 22: `R1` (standing 50 at the Ninth) is never dealt by a policy; the card-only walks
    deal it (`tests/test_long_con_doors.py`).
  Met at the band's edge, so a content change that moves either by one run is not a regression of a
  comfortable band: the carbon row (judged on the endings that read the carbon, `CARBON_ENDINGS`:
  `clean_hands` 40%, `fourth_page` 25%, `sarns_arithmetic` 22.5%; every policy reported, the fail-forward 92.5%,
  `the_frame_holds` 57.5%, the wanderer 82.5%) and `sarns_arithmetic`'s other-ending share (15%).
  The harness's choices (its header; the first two ruled by the controller): the fail-forward's policy keeps
  heat under 70 and standing over 25 before walking the harbour roads after `TI_04`; the living routine walks
  home before the road home would leave it at stamina 25 or under; a card answered `not_yet` is not pursued
  for 6 hours; the fail-forward answers `D2` `not_yet` and `C2` `ask_her_to_remember`, three policies answer
  `C2` `not_yet` (its standing price).
- The Wicked Garden ships no `skills.yaml` (v0.27.0 T10 fix round 1), so `checks.difficulty_dc` plays
  its three `hard` checks (`day_09_finale.yaml` `F2`'s dual standing, `day_05_heart.yaml`,
  `thorn_labyrinth.yaml`) as `standard`, logging "Unknown difficulty band ... using=standard" on every
  one, and `lore` and `persuasion` resolve against a fallback stat. So §10.3 lever 2's "`F2`'s check
  difficulty" cannot move anything until the story declares its difficulty table, a content change for
  a later task or a ruling.
- The Garden's bargains are sealed by its cards since v0.27.0 T3 (the authored
  `thread` effect: the gift auto-thread, the `costly_gift`, `service_named` and
  `refuse` renegotiations, `briar_witness` and `three_nights_or_truths`
  declared, three discharge cards). A LIVE thread is renegotiated or cut by
  the overlay's `renegotiate` and `cut` verbs since v0.27.0 T4 (`overlay_verbs:
  true`; `intel_only`, the knife and `law` are reachable), and the client
  presses them since v0.27.0 T11; `sovereign_word` never cuts
  (it reads an undeclared `rank` track; docs/GOVERNANCE.md).
- The Wicked Garden's gate clauses that no card-only walk can leave alone unmet at their door
  (v0.27.0 T9; `tests/garden_doors.py` `UNWALKABLE`, held in `tests/test_finales.py`'s
  `UNFAILABLE`, each with its reason): E1a-E1d's `e1_knowledge` (the walk that skips every teaching
  beat reached knowledge 55-76 over seeds 1-20; never the binding clause in T10's 960 runs),
  and E3b's and E3c's `not_forsworn` (an oath to E1a cannot coexist with E3b's gate; after one
  sworn at autonomy 55 E3c's 25 is out of reach). Every one of the 23 endings is reached card-only.
- THE LONG CON's one gate clause no card-only walk leaves alone unmet at its door (v0.29.0 T8 fix round 1;
  `tests/long_con_walks.py` `UNWALKABLE`, held in `tests/test_finales.py`'s `UNFAILABLE`): The Fourth Page's
  `not_framed`. A full frame stands at a door only when its last segment came with no hour after it (`frame_full`
  is read when hours pass and forces the interview), and nothing writes the frame at the Ledger: `D2` deals only
  at Mirado and Hillcrest, `H2` only on the harbour road before the cold room, the car rides only the harbour roads, and
  Sarn's marker breaks on the first step past its due day, near midnight, when Farrow is gone. The other three `not_framed` clauses are walked.
- **THE LONG CON's whole-branch review (v0.29.0 T14) left these recorded, not changed** (each a rule T9's harness
  measures, or a test's design; the rest of the review was fixed, the root CHANGELOG's T14 entry):
  - The car's crit (`data/encounters/road.yaml`, `crit_success`) hands the weighbridge carbon to a detective at heat
    30 before the case has shown the manifest, and a detective can hold two carbons (`H1` or `H2`, then a crit). No
    receipt disagrees (docs/GOVERNANCE.md's carbon row names the crit a source), but it is a shortcut past the
    harbour stage's story. Gating the crit's carbon on `nf_saw_the_manifest` moves T9's carbon row, judged at its
    band's edge (`clean_hands` 40%), so it waits for the story's next balance pass.
  - A frame rule that fires at a full frame is spent (docs/GOVERNANCE.md's once-only row,
    `tests/test_long_con_doors.py::test_a_frame_rule_that_fires_at_a_full_frame_is_spent`): skipping a `once` rule
    while its clock is at its maximum is an engine change that would move other stories, and would move T9's
    fail-forward and `the_frame_holds` rows.
  - `tests/test_long_con_systems_fire.py`'s car row finds its failing seed by search (`Miss` on drift, by design:
    a seed whose dice drift is skipped, never a patched roll), and each row has one canary point (one data switch
    per system), so a second way a system could go dead is not canaried.
- `mortal_threshold`, the Garden's entry location, has no plate on purpose (it
  hosts the ten-card prologue), so a new player sees no scene art until the
  prologue ends.
- **The Wicked Garden's art pack was not made** (v0.27.0 T15, owner decision 2026-12-01): the spec's
  31 plates (on Forge Neo) are deferred, so the Garden keeps the plates it had (eight location plates,
  Sophia's portrait states, the courtiers, 22 item plates and a still, `data/art/manifest.yaml`) and the
  procedural fallbacks for every subject without one. `data/art/MISSING-PLATES.md` lists what is missing.
  Beside the `mortal_threshold` row, which stays true on its own.
- The studio review queue can keep one draft but does not draft from the
  browser.
- A failed overlay read says "Waiting for the turn to finish." (v0.27.0 T14 review, finding 4):
  `ui/src/core/hooks/useOverlayIntents.js` maps a failed `GET /api/intents/overlay` to no actions, which
  the Garden's `ContractsOverlay.jsx` and `GalleryOverlay.jsx` and NEON CITY's `PaperOverlay.jsx` and `KitOverlay.jsx` (v0.28.0 T11a) and THE LONG CON's `BookOverlay.jsx` (v0.29.0 T11) read as "not loaded", so a server restart
  while the contracts overlay is open leaves every move held with that line, and nothing re-fetches until
  the turn key changes. The fix is core's (the hook returning `loading | ok | failed`, the Garden saying
  the bargains could not be read on `failed`), so not this release.
- What is left of the deck re-read on each `director.due()`/`rearm()` (v0.27.0 T14 review finding 6; the
  parse is memoised since v0.28.0 T8 fix round 1, `engine/content/deck.py::_parsed_deck`, and the YAML cache
  held 256 files, where NEON CITY's 57 decks had overflowed its 32 and every call re-read every file, and holds 512 since v0.29.0 C1, `DECK_CACHE_SIZE`, for THE LONG CON's 22 decks): each
  `load_deck` still stats its file and builds its bounds key, and `deck_ids()` still globs the folder each
  call. Not measured on its own; a NEON CITY door walk fell from 24.9 s to 7.7 s with the memo. The lever left:
  pass one `{id: deck}` map through `due`.
- HUE & CRY's Temple of the Everflame is moved since v0.17 T6 (the heart
  taken off the palace steps, -10) and READ by nothing yet but the save and
  the `reputation` predicate (`data/world/factions.yaml`'s header): no
  ending, price or card asks the Temple's opinion.
- A generated premise's secret, carried out of a job, is HELD (the
  `secret_held:<premise>:<secret>` flag and a `secret` ledger fact) and opens
  no thread: only the four anchors' secrets name a blackmail (`thread:`).
  Nothing reads a generated secret: none of v0.16's decks does, and v0.17's
  endings read only an anchor's (Guildmaster, Mother Gannet's IOUs).
- `survival.sleep_until` looks only for a rest entry named `sleep_bed`, so in
  HUE & CRY (whose beds have their own names) it always sleeps rough.
- A HUE & CRY save from before v0.14 keeps the world it was generated with,
  so it never gains the rooftop and grating hidden paths; only the arrest
  reveal of the Undercroft reaches it.
- Likewise a NEON CITY save from before v0.28.0 keeps zero forage nodes (v0.28.0 T5, S32): the
  forage nodes come from `games/neon-city/data/procgen_templates/sprawl.yaml` at a new game, and
  `state.procgen` rides the save, so such a run is never offered the scavenge verb and cannot forage
  the render's three captures (`R1`); the toll's other ways stay open. Pinned by
  `tests/test_neon_city_saves.py::test_a_v0270_neon_save_keeps_its_world_and_gains_no_forage_ground`.
- Likewise a HUE & CRY save from before v0.16 has no Magpie's trail: its
  premises carry no `clue`, so casing never hints and no job finds one
  (`engine/world/clues.py::row_for`; loads and plays, asserted).
- The Magpie's trail reads slowly, measured and left (v0.16 T8,
  `scripts/simulate_acts.py`): a house gives its clue up only on the LAST
  watch, so a clue costs ~3 houses cased to the end and a deliberate
  investigator carries out ~2.5 by day 12. 40% of such runs have not
  unmasked the Magpie by day 12, and a retry after a wrong naming almost
  never lands in time (1 run in 40). The evidence bar was set to the lead -- two
  clues that agree (agree, not necessarily true: two herrings can open a
  wrong naming) -- not to a count. v0.17's endings harness kept it against
  the fair (`scripts/simulate_endings.py`: Cleared open for 68-73% of
  investigators, locked on 27-29 of 40); the levers, should the reveal need
  to come sooner, are the hint's place in casing (`premises._ordered_ids`)
  and the trail's density (`clues.yaml` `trail`/`herrings`).
- Hired hands (spec §4): explicitly optional there and not built. A job is
  walked solo, start to getaway.
- An engine quirk a job's own measurement ran into and left alone
  (`jobs.yaml`'s header, AUTHORING §3.12): the watch's delay counts whole
  in-game hours (`jobs.now_hour` floors), so a stage of fractional hours can
  bring it up to an hour late.
- Some agenda clock beats set flags no scene or ending reads yet:
  `ardane_warrant_sworn`, `ardane_doubles_the_watch`, `magpie_spree_full`
  and `magpie_emboldened` (clocks.yaml). `silas_splits_the_company` is read
  since v0.17 T6 (The Dapper's City, Guildmaster, the fair's F4). (The
  reveal is no longer on this list: since v0.16 the Lantern House front
  desk's accusation sets `magpie_unmasked`; catching the thief in the act is
  not built.)
- Ardane's `takes_a_statement` move can only file her OWN report at a fixed
  deed (`pickpocket`): a move has no way to name the deed a witness actually
  saw, so it cannot upgrade that row directly -- it adds a second, lesser
  one instead.
- Agenda moves are never posted to the notice board, and no `fence {most:
  hot_goods}` selector exists (fences hold no stock to count) -- both rows in
  docs/GOVERNANCE.md's NOT WIRED table.
- The Magpie's Hoard's `magpies_hoard_complete` is read since v0.17 T6 only
  by The Legend's closeness `score` and its Seal beat's text
  (`data/rules/endings.yaml`): it opens no door and gates no ending, so a
  thief who carries the Hoard but never lifts the heart gets the Company's
  +8 and the reward line, and nothing else.
- The fences' credit (v0.15, `pell_advance`, `marrow_slate`) is repaid in
  coin, not in goods: nothing in the condition grammar can say "carrying hot
  goods worth V" and no effect can hand over unnamed goods, so the debt is
  counted in crowns (threads.yaml's header). Selling the fence the goods is
  how a thief raises it.
- A craft roll's `crit_failure` pays the recipe's full output
  (`engine/skills/builtin/mechanics.py::_craft_yield` reads only `failure`
  as a failed batch; pre-existing, found in v0.15's review). Latent: no
  shipped story's `skills.yaml` degree table has a `crit_failure` row, so
  a story that adds one would pay a fumbled batch in full.
- A recipe that goes illegal between the menu and its execution (the station
  left, an input spent) gets the dispatcher's generic "not a legal craft
  target" refusal (`engine/agents/tool_dispatcher.py`), which lists raw
  recipe ids, rather than `_craft_refusal`'s own reason. Still a refusal
  that reaches the prose (rule 1), only a less specific one.
- A `spoilers.yaml` row's `location:` naming a place that is not secret (no
  hidden path, known from the start) lifts the row on turn one, so it masks
  nothing; `check_spoilers` (`engine/games/validation.py`) refuses an
  unknown place but gives no warning for a known, non-secret one.
- Every intent verb still shows the narrator at most eight options (`intents._MAX_OPTIONS`),
  but since v0.26.0 T2 over the cap the BEST eight survive (`intents._capped`, ranked per verb:
  `buy` the uncarried first, `sell` a fence's hot goods then the higher price, `eat` the most
  filling, `work` the better wage, and so on), in their original order. The authored-order verbs
  (a menu card's beats, a place's set-pieces) keep the first eight and the validator advises
  (`validation.check_option_overflow`). The overlays are uncapped. HUE & CRY's counters are held
  to eight by `test_every_counter_offers_all_of_its_stock`.
- Some of the reveal's and the alibi's flags still wait for endings:
  `wrongly_accused_<suspect>` and `alibi_proven` are read by nothing but the
  desk, interrogation and (since v0.17 T6) confrontation decks' own gates. (Since v0.17 T5 Cleared and A
  Lantern read `magpie_unmasked`, and Cleared `magpie_named_wrongly`.) The
  interrogation's reserved `Q3_the_evidence` slot was released unfilled
  (the accusation lives at the front desk).
- The Lantern House front desk (`lantern_house_desk.yaml`) is a repeatable
  deck, re-armed only when its `when:` is seen false: a card that becomes
  eligible while the thief is already standing in the Lantern House (the
  captain coming on duty, say, or A Lantern's badge right after a right
  naming at the same desk) waits until they walk out and back in
  (`director.rearm`).
- HUE & CRY's Act III arc, D4 (Cleared after the fair, v0.17 T5),
  Guildmaster's `the_fair_has_come` and Partners' `the_last_job` (v0.17 T8
  fix round 1) read `event_seen: hanging_fair`, which the quests pass
  records only at a turn that ends while the fair is on. A single action
  that began before day 10 and ended after day 12 would miss it; none exists today (the longest, a
  served sentence, is stopped by the gallows at nine on day 12).
- `clues_favour {excluding: [...]}` accepts ids that are not candidates of
  the role and ignores them, and `clues.yaml`'s `fresh_flag` accepts any
  flag name but a `clue_found:` one (`engine/world/clues.py`); neither is
  cross-checked against the story.
- The casing board's `of` count (`premises` casing receipt, `"of"`) is one
  higher on a house holding a clue, as it is on one holding a secret: it
  shows that a house holds something more, never whose (accepted in v0.16
  T6's review).
- A bed's `requires`/`cost`/`fallback`/`refusals` (a `survival.yaml` rest
  entry) and an arc's `narrate:` are read at run time and checked by
  neither `validate_content.py` nor `doctor.py`: a misspelt fallback or a
  malformed refusal row is skipped, and `narrate` is read truthily.
- Every story's opening payload now carries `frame: "opening"`
  (`default_state.opening`, the authored-choice gate): its turns are
  unchanged, but the opening payload is not byte-identical to v0.15's.
- `scripts/simulate_decks.py` builds a bare `GameState`, so its walks start
  on the flagship's phantom `quiet_life` arc, not the story's default arcs
  (`quests.seed_default_arcs` runs only in `procgen.new_game_state`).
  Judged harmless in v0.16 T1's review. The Wicked Garden is refused there since v0.27.0
  (`GARDEN_REFUSAL`: its chapters follow played flags and end in a night the deck walker never
  passes); `scripts/simulate_garden.py` plays it.
- HUE & CRY's careful pickpocket still starves, by the owner's v0.14
  decision (deliberate pressure, not tuned). Measured in v0.18 T3 at 40
  seeds x 14 days (`simulate.py --game hue-and-cry --policy living`): it
  dies 2.90 times a run, and every death is hunger -- none in the street,
  the cells or at the fair -- at 05:00 in bed or at 21:00 waiting for the
  night's purse, first on day 6.2, never before day 5. It keeps 4.33 of 14
  days. The fences' new pay (below) barely reaches it: its marks' goods
  are cheap, and it banks the extra coin rather than eating it. A careful thief who takes a porter's shift when hungry
  (`careful_porter`) keeps 11.9 (the honest porter 13.1) and dies once in
  40 runs, so a living exists for one who adapts. Measured and kept.
- Welshing on a fence's credit still nets a purses-only pickpocket kept
  days: +3.1 on Pell's line and +1.2 on Marrow's over 10 days, unchanged
  by the fences' new pay. The owner accepted that in v0.15 because the cost
  falls on a burglar. v0.18 T3 measured it there, after the fences were
  made to pay (v0.18 T3 fix round 1, `data/tables/trade.yaml`: a hot haul
  now fetches about 0.53 of its value at Pell's and 0.63 at Marrow's, not
  0.25 and 0.28). Over 14 days the fencing burglar who welshes:
  - keeps fewer days (-0.62, -0.60);
  - dies 0.7 more a run;
  - ends 9.5-11 crowns poorer;
  - fences about 30 crowns less, because neither fence buys again.

  Over 10 days the advance still buys it +0.4-0.5 kept days. The credit is
  unchanged (CHANGELOG [0.18.0]).
- The fencing burglar still dies 0.7 times a run, all hunger, while
  keeping 7.25 of 14 days (the careful pickpocket 4.33, the porter 13.05)
  and ending with 13 crowns on average. Its death log (gold and place,
  v0.18 T3 fix round 2) says why: 17 of its 28 deaths over 40 runs came
  with no coin in hand, and 17 came at 04:00-06:00 in its Snuffs bed
  before the quay's breakfast. The 11 with coin held 1-12 crowns, 9 of
  them in that same pre-dawn bed, when its two carried meals (`STOCK`,
  every labour policy's rule) were gone and no counter was open. So it
  mostly starves on the lean nights between hauls. Recorded, no policy
  changed.
- A fence pays slightly more than an honest counter for a CLEAN thing:
  Pell 0.75 and Marrow 0.7 of value, against Dock Mag's and the city's 0.5.
  The engine has one sell spread per vendor and no separate clean rate,
  and v0.18 T3 raised the fences' spreads so that stolen goods pay
  (`data/tables/trade.yaml`). It is at most a crown more on a scrounged
  find, and no policy exploits it.
- A death in the cells during HUE & CRY's Hanging Fair is The Rope, whatever
  took hp to 0. The hanging itself has a scene since v0.17 T3 (the gallows
  deck, `data/scenes/the_gallows.yaml`, dealt at nine on the fair's last
  morning to a thief held since before it), but hunger inside a stretch of
  hours still gives that turn's prose no death receipt (a card beat's death
  does get one, v0.17 T1), so a thief who starves in the cell goes straight
  to the ending module's beats (AUTHORING §3.5). Narrowed, not closed: a
  prisoner serving a sentence is fed, so only one who sat unfed in the cell
  reaches it; flagged in `death.yaml`'s header.
- The bounders still CLAMP rather than reject (right for a model's output
  mid-turn): text past its cap and an outcome's effects past four are cut
  at load. Authored text has its own cap (`spec.MAX_AUTHORED_TEXT`, 1500,
  v0.17 T8 fix round 3; model text keeps `MAX_TEXT`, 400). Every cut is
  recorded in the bounder's adjustments and
  `validation.check_truncated_content` reports it as an ERROR for decks
  (card title and text, beats, outcomes), ending modules, thread templates,
  opening choices and set-pieces. Not covered: quest, encounter, epilogue
  and lore text, which pass through no bounder.
- A thief who names the Magpie to the captain (`magpie_unmasked`) is never
  dealt HUE & CRY's `F4_silas_makes_his_move` (it is The Dapper's City's
  door, and that ending shuts on the naming), so cannot stand against Silas
  at the fair either: if Silas's rise has won, Guildmaster stays shut for
  that thief (v0.17 T6, `data/rules/endings.yaml`).
- A locked run is dealt no door -- but only POOL doors (`deck.eligible_cards`,
  v0.17 T6): a REQUIRED card that locks an ending is still dealt (the Garden's
  finale no longer locks since v0.27.0 T6, but the rule stands). HUE & CRY's
  `the_gallows` `G1_the_last_morning` is required and locks `the_rope`, and the
  Garden's backstop `the_garden_keeps_you` `K1_the_garden_keeps_you` is required
  and locks `E4e`, so each could still be dealt to a locked run (its lock
  refused). And a deck whose `when:` reads an ending's eligibility (HUE &
  CRY's `porters_hall`, the desk's badge branch) still comes due after the
  lock and deals nothing (spent, "no cards were eligible"). Both reachable
  only by an API or harness caller that plays on past an ending.
- `validation.check_law_effects` checks a `report`'s deed, guise and
  jurisdiction, a `wanted` condition and a `committed_deed` only against a
  law file: in a story with no `paths.law` it checks none of them, though at
  runtime such a report is refused ("no watch to report to") and such a
  condition is false. Only the engine-only effects are reported there.
- Survival's hunger/death is not cut-invariant (pre-existing).
- Two tabs can drive one local session (spec finding 7, recorded, not fixed
  in local mode): `session_id` is persisted in the save, so a second `resume`
  of the same save rebuilds a session under the SAME id and replaces the
  `_sessions` entry (`engine/session/store.py::_build`); a turn already in
  flight on the old engine can then autosave over the new session's state,
  and both tabs sit in the room and drive the new engine. Returning the live
  session instead would change the frame a reconnecting local player gets.
  Hosted mode closes it per account: one live run per account, the other
  released holding its turn lock so the old engine never autosaves over a
  resume (`SessionStore`, spec §5.4).
- A Settings panel save rewrites `config/local.yaml` whole through
  `yaml.safe_dump` and drops its comments (pre-existing;
  `engine/api/settings.py::apply_settings`). Keeping them needs a
  round-trip YAML parser. Since v0.19.0 a file that does not parse is
  refused rather than overwritten.
- Provider cells verified live: LM Studio's (the golden, recorded on
  v0.18.0, and `tests/test_llm_live.py` re-run against it at the v0.19.0
  release on `nvidia/nemotron-3-nano-4b`), llama-server's
  (v0.19.0 T8, `llama.cpp server b7966`, the Windows Vulkan build) and
  Ollama's (T8, `Ollama 0.34.4`, the portable Windows build), with their
  fixtures `recorded` -- bar `mcp_integrations` on both and Ollama's
  proxy pass-through `auth`, which no run had. Ollama's authored three-model
  discovery server, a `format`-ignoring probe answer, a proxy's 401 and a
  leading inline `<think>` stay `authored`: no live Ollama could give them
  (`PROVENANCE.yaml` notes say why).
- vLLM was verified live in v0.20.0 T19 on ONE card and ONE small model:
  vLLM 0.31.0's Docker image on an RTX 2060 (sm_75) with Qwen/Qwen3-1.7B.
  Not run: Qwen3-4B (declined), a newer GPU, a bare-metal Linux `pip`
  install, `mcp_integrations`, and the game container narrating through the
  compose network (`http://vllm:8000/v1`). Three fixtures stay `authored`,
  each with a `PROVENANCE.yaml` note (a 200 error body on the list, the
  `[IMAGE:]`-in-thinking stream). A generic OpenAI-compatible server has no
  one server to verify against.
- vLLM's structured outputs allow any whitespace between JSON tokens
  (`disable_any_whitespace=False`, its default): once in six live narration
  turns Qwen3-1.7B wrote its narration and then newlines to the 4400-token
  cap (T19, HUE & CRY, no `--reasoning-parser`); the engine salvaged the
  narration and offered the fallback choices. Recorded, not tuned: the
  lever is the server's (`--structured-outputs-config
  '{"disable_any_whitespace": true}'`) or a larger model
  (docs/MODEL_SERVERS.md § vLLM).
- Ollama's thinking models think BEFORE its `format` grammar binds (measured,
  T8): `qwen3:4b` spent 4881 tokens on the probe's one-line question and
  over 16,000 characters on a narration turn, starving the `big` profile's
  4400-token cap; the turn is recovered by `think: false` on the same
  `format`, which binds at once, so each such turn pays one wasted think.
  llama-server binds the grammar from the first token instead. Recorded, not
  tuned: `llm.profiles.big.reasoning: "off"` is the owner's lever
  (docs/MODEL_SERVERS.md § Ollama).
- `backend._retry_with_room` stands down on servers that report no
  reasoning-token count: llama-server (`usage` has no
  `completion_tokens_details`, b7966) and Ollama (`eval_count` is thinking
  and answer together, 0.34.4), measured in T8. A request that starved with
  the reasoning-off patch on stops after one request there: measured room
  needs a count, and the patch is the whole net.
- `llama-server --reasoning-format none` with a model whose template opens
  `<think>` in the prompt (Qwen3-4B-Thinking-2507) sends the thinking with
  no opening tag. A whole answer is split at the orphan `</think>`; a
  STREAM is not (holding it would show the player nothing until it ended),
  unless it carried an untrusted patch, so its thinking reaches the player.
  Documented as a flag not to run (docs/MODEL_SERVERS.md § Inline
  `<think>`); the default reasoning format splits it server-side.
- `llm.mcp` (Phase A) is LM Studio-only: on any other provider
  `llm.mcp.enabled` turns it OFF, with one ERROR and a doctor FAIL row
  (`engine/agents/mechanics.py::mechanics_enabled`). No engine-side tool
  loop exists (a GOVERNANCE NOT WIRED row), nor more than one model server
  per process (another).
- The golden's legacy scenario 23 differs from its v0.18 recording by one
  URL, sanctioned (v0.19.0 T6): v0.18 health-checked a fixed
  `localhost:1234` whatever `lmstudio.base_url` said, and the probe is now
  derived from `llm.base_url` (`tests/test_llm_golden_lmstudio.py`,
  `SANCTIONED_URL`). The shipped variant is byte-identical.
- Ollama's gpt-oss-style models (`think: "low" | "medium" | "high"`,
  ignoring `true`/`false`) are handled only when declared
  (`llm.declared_models.<id>.reasoning`, docs/MODEL_SERVERS.md § Ollama).
  **Not live-verified**: the owner declined the 14 GB `gpt-oss:20b`
  download in v0.19.0 T8, so the effort strings and
  `reasoning_off_trusted: false` stay as Ollama's docs describe them.
- An UNTRUSTED reasoning-off patch keeps the full cap (spec §5.2): on vLLM,
  llama-server and (since T8) Ollama, an `off` request for a model with no
  `declared_models` `reasoning` listing `off` sends the patch
  (`enable_thinking: false`, `think: false`) but still pays the reasoning
  budget, so turns are slower than they need be on a template that honours
  it, until the owner declares it. Chosen over starving every turn on one
  that does not. Measured on both servers (T8): a template that ignores it
  (Qwen3-4B-Thinking-2507, Ollama's own `qwen3:4b`) thinks anyway and the
  thinking arrives inside the answer, closed by an orphan `</think>`; the
  client moves it to the reasoning channel
  (`client.InlineThinkSplitter(forced_open=True)`, both transports), reads
  an unclosed answer cut at the cap as starved (unless the request carried
  a grammar and it starts as JSON: with no grammar a cut answer, prose or
  JSON, from a model that honoured the patch is lost, the accepted
  trade-off, T9), and warns once per model. Such a stream is held until it is
  decided only when the request carried no grammar (fix round 1): an
  ungrammared `off` stream to an undeclared model -- rung 3 narration under
  `reasoning: off` -- reaches the player all at once, not as it streams. A verified `reasoning_off` cell, or
  Ollama's `thinking` capability, no longer makes the patch trusted.
  Declaring `reasoning: ["on"]` for such a model is worse, not better
  (measured on Ollama: the probe starves, rung 3), and the docs say so.
- LM Studio gains the format block only under `structured_output: off`:
  its `json_object` rung and the turn after a failed `auto` probe carry no
  shape in the prompt, because the golden pins both requests to v0.18's
  bytes (scenarios 05 and 08; `backend.format_block_due`). Every other
  provider gets the block on rungs 2 and 3. The reply is conformed on
  every rung, LM Studio's included.
- A choice whose TEXT promises an action but whose reply carries no
  `intent` survives on every rung, rung 1 included: `intent` is optional
  in the turn schema, so "Follow the smoke toward Edgewood" can be offered
  with no mechanic behind it, and picking it moves nobody and refuses
  nothing -- the prose may then narrate a walk that did not happen.
  Pre-existing (v0.3.0's intent design), not introduced by v0.19.0's
  `conform`, which can only judge an intent that is there. A GOVERNANCE
  NOT WIRED row names the gap.
- llama-server's multi-model router mode (per-model `status` in
  `/v1/models`, `/props?model=`) is not supported: discovery treats every
  listed model as loaded and sizes them all from one `/props`
  (`engine/llm/discovery.py`; docs/MODEL_SERVERS.md). One server per
  model.
- LM Studio passes inline `<think>` through untouched when its reasoning
  split (the Developer setting that sends `reasoning_content`) is off, so an
  ungrammared compat reply (a tools request, or the native route
  unavailable) can carry the model's thinking -- and any `[IMAGE:]` tag
  written in it -- into the prose. Pre-existing since v0.18. The `lmstudio`
  row's `inline_think` stays `pass` (`engine/llm/providers.py`) because
  stripping would change LM Studio's parsed responses, which the golden
  pins; the owner's lever is LM Studio's reasoning-split setting
  (docs/MODEL_SERVERS.md § Inline `<think>`).
- Local mode's Socket.IO still RECORDS `cors_allowed_origins="*"`
  (`engine/scenes/flask_scene.py`), but no longer honours it for another
  site: the guard in front of it (`engine/scenes/host_guard.py`, v0.20.0)
  refuses a DNS-rebinding page's Host, and any request on the Socket.IO path
  or WebSocket upgrade, whatever its method, whose `Origin` (or, with no
  `Origin`, its `Referer`, as JSONP polling sends) names another host -- the
  polling handshake, its POSTs and the upgrade, on the path read off the
  constructed server -- as well as any other state-changing request whose
  `Origin` or `Referer` does. So cross-site WebSocket hijacking by a page
  the local player visits is refused, and the loopback bind keeps everyone
  else out. What is left is only the recorded `"*"` value itself: setting
  it to same-origin changes the local-mode golden's recorded
  `cors_allowed_origins`, so it waits for a sanctioned change (hosted mode
  sets its own: same-origin, or `[hosting.public_origin]`). The guard
  compares hosts, not ports, so a page on loopback at another port counts as
  the same site (documented in the module).
- CI runs the suite as ONE job, `run_tests.py full --workers 2 --limit-minutes
  240` (the hybrid, every tier), in a 270-minute job (v0.24.0 T14; it was the
  default 120-minute limit in a 150-minute job). READ RECEIPTS' slow pins alone
  measured about 120 minutes on the owner's desktop at v0.24.0 T11
  (`tests/test_social_save_size.py`'s three day-180 full-session saves about 100,
  `tests/test_simulate_social.py` 16, `tests/test_social_commit_scope.py` 4), so
  the old budget could not hold the release's run; `run_tests.py`'s own `full`
  default is 240 too (`tests/test_ci_workflow.py` holds the pair). Not yet
  measured on CI: v0.24.0's first push is the measurement, and its time belongs
  in Status. Each save-size param still has its own 3600 s pytest limit, which a
  slow runner could reach. The suite's first run, on the v0.21.1 push (run
  37657972199, 2026-10-07), was green in 10m29s (the serial-run suite took
  40 min on v0.20.2); `image` 32 s, `client` 25 s.
- Locally the suite is xdist-safe since v0.21.1: `run_tests.py full` and
  `fast` are hybrids -- every test but the `process`, `mcp_server` and
  `loopback` ones on 6 workers (`--dist loadgroup`), then those serially,
  by design (the expressions are `tests/tiers.py`'s; `fast` limits both
  phases to its tier). `loopback` (an in-process server bound on loopback)
  is enforced by `tests/tier_plugin.py`'s bind recorder. Under xdist the
  controller runs no test and is not sandboxed (it drops the marker before
  the workers start), holds the guarded model ports and compares the
  owner's storage once at the end; each worker is a whole suite with its
  own marker, basetemp `popen-gwN`, storage root, audit hook and nested Job
  Object. Left open:
  - a storage change seen by the controller names only SUSPECTS (the tests
    running when each changed file's mtime fell), not the writer;
  - this workstation's loopback stalls now fail tests in the SERIAL phase,
    a single process with nothing beside it. Measured 2026-10-08 (fix
    round 2, final marks): the parallel phase green 4 of 4 (`full` 4.7 min
    twice, `fast` 2.1 min twice); the serial phase green 1 of 4 (`full`
    13.8 and 14.2 min with 10 and 3 failures, `fast` 3.7 min green then
    10.7 min with 6). Whole `full` 18.5-18.9 min, `fast` 5.8-12.8 min,
    against 28.9 serially. Every failure passed when its files were re-run
    alone (262 of 262), but for `test_hosting_secrets.py`'s front-door
    crawl, which failed 1 of 3 solo runs the same way (the bus's story
    table "timeout"). The fully parallel runs before the split lost 5-30
    hosted tests each; the stalls are the machine's, not xdist's;
  - `test_survival.py::test_travel_alone_drains_stamina_to_zero` failed once
    in a parallel phase (fix round 1: its first leg refused, 0 legs, not 5)
    and passed alone, after every later file, and with its own file
    reversed; not seen again in six later runs. Not root-caused.
- Change-based test selection (pytest-testmon) was not built (v0.21.1, an
  owner scope cut); `run_tests.py files <paths>` runs the affected files.
- The front door's WebSocket relay: `_Link.abort` does not wake a blocked
  send on Windows, so a stuck client makes the front door wait twice
  `RELAY_JOIN_SECONDS` before it lets go (slow hosted shutdown of a stuck
  client; found in v0.21.1).
- The CI workflow (`.github/workflows/ci.yml`) is held to its shape by
  `tests/test_ci_workflow.py` (parsed; no `actionlint` on this machine), and
  has run: green on v0.20.2 (above). Node 24 on Linux is therefore measured
  (`client`, 19 s). A run on a later push is the check for anything this
  release changed, `ui/` included.
- `engine/hosting/boot.py::stop_master`'s re-parented branch (never signal
  a master whose worker was re-parented) is unit-tested but was not reached
  under real gunicorn: in T18's smoke test a SIGKILLed master's worker was
  ended both times by gunicorn's own parent check ("Parent changed,
  shutting down"), once even when frozen until the supervisor had restarted
  the story. No process was signalled in the dead master's name either way.
- "The front door last" holds for a shutdown the supervisor runs (a
  signal, Ctrl+C, a fatal error in `__main__`): a supervisor killed outright
  (SIGKILL, a crash past `__main__`) takes the front door and every worker
  down at once through the bus lifeline, with no order. And a worker that
  overruns its stop by up to a second eats into the front door's 10 s
  reserve (`engine/hosting/supervisor/server.py::shutdown`), shortening only
  the door's graceful stop, never past `shutdown_seconds`. Accepted (T18
  re-review).
- **The LM Studio skills server's own uvicorn (v0.20.0 T9) is not
  live-verified with a model loaded.** `llm.mcp` now starts its own
  `uvicorn.Server` over fastmcp's SSE app so `SkillsServer.stop` can end it;
  the suite covers start, stop and the `mcp.json` entries against the temp
  root, but at the release (2026-10-06) LM Studio was not running and no
  model was loaded (the check never loads one), so no flagship turn has
  called a tool through it. The check, when a model is already loaded:
  `llm.mcp.enabled` in a temporary config layer only, one flagship turn
  using a tool, the owner's `mcp.json` byte-identical to its pre-run copy,
  the server stopped cleanly.
- The Docker image is 327 MB, 110 MB of it the committed art under
  `content/`, which every story's container carries whether or not it
  serves that story. Measured, left.
- The session snapshot of the owner's storage
  (`tests/conftest.py::_real_storage_is_untouched`) cannot tell the suite
  from two other writers: the owner's own game left running (an autosave, a
  generated plate), and LM Studio itself rewriting its `mcp.json` when the
  owner edits its servers. Either fails the session's last test; the message
  says so and lists each change's size and mtime before and after. It also
  proves only "net unchanged": a file made and removed within the session
  leaves no trace (the in-process audit hook covers "never touched").
- The child sandbox's residual gap (`tests/conftest.py::pytest_configure`,
  `engine/config.py::child_sandbox`): a child started by a route that
  bypasses the `Popen` wrapper (`os.execve`, `os.spawnve`, `posix_spawn`,
  `_winapi.CreateProcess`, ctypes) AND with an explicit environment that
  drops the marker is not sandboxed. Every other route inherits the marker
  (it lives in the suite's own `os.environ` from the top of the conftest)
  or has it re-injected by the wrapper whatever its `env=`. The AST scan
  (`tests/test_subprocess_sandbox.py`) bans the `os.*` spellings of those
  routes in first-party code but does not see `getattr(os, ...)`, which
  matters only together with a dropped marker (a `getattr(os, "system")`
  child still inherits it).
- A sandboxed child's `llm.base_url` is the discard port
  unless the SANDBOX LAYER's own `llm.base_url` is loopback on the port the
  test registered (`tests/conftest.py::sandbox_model_stub(port)`, which
  sets both, via `CLOCKWORK_TEST_MODEL_STUB_PORT`;
  `engine/config.py::_sandbox_model_url`). A supervisor child reaches its
  stub model server that way, not through a `CLOCKWORK_CONFIG` of the
  test's own, whose `llm.base_url` is always overridden (spec §3.5's
  CURRENT note).
- `scripts/start.ps1` was not given `start.sh`'s dangling-`.venv`-link
  refusal (v0.20.0 T5): PowerShell's `Test-Path` on a broken link was not
  measured here, so the Windows twin is unchanged.
- The owner's Windows `.venv` carries a stale `fastmcp` 3.4.7 /
  `fastmcp-slim` 3.4.7 record beside the `fastmcp` 3.2.4 whose files are
  installed (and which imports). `constraints.txt` pins 3.2.4 and leaves
  `fastmcp-slim` out; the record itself is left alone, because uninstalling
  `fastmcp-slim` would delete files the two share. A fresh `.venv` installed
  with `-c constraints.txt` has no such record.
- `engine/games/caches.py::warm_all_caches()` (v0.20.0 T6) is called by
  hosted mode's startup (`engine.hosting.install`, T7) and never in local
  mode. (The loaders a config reset raced -- every `NULLED_ATTRIBUTES` site
  -- read their cache once into a local since T6 fix round 2, pinned by
  `tests/test_cache_reset_race.py`; a store a reset drops shares its save
  folder's one index lock with its replacement since T8,
  `saves.index_lock_for`.)
- Turn payload opening choices may label a present NPC the player has not met
  (an intent's label or `npc_id`). The opening's prose introduces those
  present, and withholding the label would move the turn goldens (controller
  ruling, v0.21.0).
- The summarizer model's input (`engine/memory/summarizer.py::_render_turns`)
  still sends `[day N, <location_id>]`, so a model may echo an id into the
  recap. Unchanged because it would move the LM Studio golden (controller
  ruling, v0.21.0; the fallback summary no longer prints ids).
- Every shipped overlay that acts presses intents (`GET /api/intents/overlay`,
  `overlay_action`): the flagship's four since v0.25.0 T11, The Wicked Garden's
  contracts and mirror since v0.27.0 T11, NEON CITY's paper and kit since
  v0.28.0 T11a, THE LONG CON's book since v0.29.0 T11 (a GOVERNANCE row, closed). The flagship's barter buys one thing
  a press (no multi-item bargain, a GOVERNANCE row).
- A fire-once `when:` declared event inside one multi-day step:
  `engine/world/schedules.py::declared_events_due` evaluates a fire-once `when:` event
  against a multi-day step's end and appends it once per day crossed, `apply_events`
  keeping the last and journalling its text each time; not changed, other stories'
  saves would move (v0.25.0 spec §14; the flagship's `the_last_hour`; a GOVERNANCE row).
- The doom beats' moves and old saves (v0.25.0 Plan decision 1,
  `engine/game/clocks.py::_apply_npc_moves`): a v0.24.0 save already past 0.50 or 0.88
  fired those beats before a doom move placed anyone, so Ilya and Sera keep their
  routines there. No migration.
- HUE & CRY's threads still find their person by place and hour, not `npc_here`
  (v0.25.0 T3 removed the GOVERNANCE `npc_present` row when the predicate landed):
  `brask_bribe` (`games/hue-and-cry/data/rules/threads.yaml`) can be struck while Brask is
  out, and the squeezes and the fences' credit use the `hour_between` proxy of their
  person's schedule. Content debt, recorded in docs/AUTHORING.md's threads paragraph.
- Under 640px tall, with the people strip in the stage, the scene plate gives
  way to the strip entirely (HUE & CRY at 900x600 and 844x390), so the log
  keeps three lines and the choices two rows (v0.21.0 final fix wave).
- At 844x390, scrolled to the choices, the roll card covers the job panel's
  chevron for its 6 s (no clicks are taken there; v0.21.0).
- Under 900px the shelf is drawn above the log while the log comes first in
  reading order (visual and DOM order differ; v0.21.0).
- Core's panels print a few words of their own ("Wanted", "Held", "Casing",
  "Prep") and a story of another register cannot rename them: a label
  override is not built (`ui/src/core/panels/`; docs/GOVERNANCE.md).
- Not drawn or told, v0.21.0, each a docs/GOVERNANCE.md row: the companion
  in the people strip (`PeopleStrip.jsx`), which jurisdiction the poster
  stands in (`_law_block`), the prose of a turn finished across a server
  restart, a story switched in another tab then a reconnect, a player's
  place in the queue. (The encounter's look, unlit approaches and digit keys, is wired for the flagship
  since v0.25.0 T12 and for NEON CITY since v0.28.0 T11b.) Since v0.25.0 T12 also
  the endings block below `unlocked` (`endings.py::to_client` ships every tier;
  the flagship's "The ways it ends" hides them in the client only).
- The `process` guard (`tests/tier_plugin.py`, v0.21.1) sees only the
  suite's direct `subprocess.Popen` children. A grandchild interpreter (an
  `sh`, or on Windows a `cmd /c`, that starts python) and a start that
  bypasses Popen (`os.system`, `multiprocessing` spawn,
  `_winapi.CreateProcess`, and the sandbox test's repatched-Popen route)
  are not recorded, so such a test is marked by hand
  (`test_subprocess_sandbox.py`'s any-route test is). A child started from a
  background thread is charged to whichever test is running then. Closing
  it needs the child to report itself through the sandbox marker, which is
  its own work.
- This workstation's loopback fails in bursts while the hosted tests run
  (measured in v0.21.1 by a monitor beside `tests/test_admin_model.py`: none
  in 1424 fresh connects at idle; during runs, spells of one to three
  minutes in which most fresh connects time out -- never refused, so the bus
  connect's refused-means-no-supervisor rule stands -- and a kept bus link
  can be aborted, while MsMpEng and WmiPrvSE carry heavy CPU). The owner's
  Windows Defender exclusions (2026-10-07 20:29: the repository, the
  Claude temp root, both `python.exe`) did NOT end them: the monitor, started
  after, still saw spells at 20:36-20:39, 20:46-20:47 and 20:50-20:51,
  shorter than before. The bus connect, the test relay and the hosted test
  clients now ride out short spells (5 of 5 runs passed across two of them);
  a long one can still fail a hosted test. Cause unknown and outside the
  repository.
- `scripts/validate_content.py` (and `engine/games/validation.py::validate_story`,
  which it runs) does not run `engine/games/registry.py::validate`'s manifest
  checks, so it can report 0 errors on a story the registry marks unplayable
  and refuses to activate: found in v0.22.0 T2, where READ RECEIPTS without
  `entry.archetypes` validated clean but could not be activated. Recorded,
  not fixed.
- READ RECEIPTS' balance pass on full sessions (v0.24.0 T11, the v0.23.0 T29b deferred to it;
  `scripts/simulate_social.py`: 40 real minutes a session, the phone capped at `PHONE_SHARE` 60%, then
  the world day). The OWNER's scale (2026-10-24): 10 seeds x 60 sessions, `--no-companion`, neutral
  model; all ten policies at 15 model seconds, `attentive` at 6, 15 and 30 s (and under the romantic,
  cold, zero and no-model voices, reported only). So an `attentive` row is banded only at all three
  latencies, and a `devoted`, `bachelor` or `flaky` row at 15 s ONLY; the 40-seed confirmation the plan
  named was not run. One lever group changed: `scenes.yaml` `end_bands` 0.72 / 0.56 / 0.42 / 0.3 to
  0.92 / 0.70 / 0.55 / 0.40 (round 1's `scene_band.great` was 45-48%), measured again with it. Banded
  (`tests/test_simulate_social.py` `FULL_BANDS`, with their values in `FULL_MEASURED`, which the suite
  does not replay): `end_reason.player`, `ghosted_per_episode.d0` and `.d2plus`,
  `chat_minutes_to_numbers.mid`, `real_hours_to_depth.fast.2` and `.fast.3`, `scene_band.great`,
  `.good`, `.fine` and `.bad`, both `player_promises_kept` rows, `life_events.person_per_month_d2plus`,
  `devoted.living_together_20h` (20%, at its band's floor: 2 runs of 10) and `devoted.married_40h` (30%,
  at its ceiling), and `events_per_jump_morning_day60`; `person_promises_kept` is asserted 1.0. The
  T11's figures predate T14's `waking` fix (`engine/social/windows.py`): night-shift and student players
  and people of those shapes were measured waking at the wrong hour, so their rows are re-measured at
  the next balance pass. The
  phone-only replay (T9's shape, `world=False`) still holds `ghosted_per_episode.d0` and
  `player_promises_kept.attentive` in the suite. Every other row misses and is deferred by data, never
  widened:
  - READ RECEIPTS' `exchanges_per_episode.d0` (spec §17.2, band 6-14) measures 7 / 6 / 5, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `exchanges_per_episode.d2plus` (spec §17.2, band 12-30) measures 10 / 9 / 5, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `end_reason.schedule` (spec §17.2, band 30-55%) measures 14.4% / 13.6% / 15.1%, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `end_reason.energy` (spec §17.2, band 25-50%) measures 16.9% / 14.4% / 11.2%, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `cold_unanswered_1h.d0` (spec §17.2, band 15-35%) measures 68.7% / 67.2% / 73.6%, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `chat_minutes_to_numbers.fast` (spec §17.2, band 6-15 real minutes) measures 11.0 / 11.93 / 16.42, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `chat_minutes_to_numbers.slow` (spec §17.2, band 25-60 real minutes) measures 18.08 / 19.8 / 25.35, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `numbers_within_session` (spec §17.2, band 40-70%) measures 0.7% / 1.1% / 0.8%, attentive at 6 / 15 / 30 s (phone-only 11.0% / 10.5% / 8.3%) (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `sessions_to_first_scene` (spec §17.2, band 1-3) measures 15 / 14.5 / 16.5, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `real_hours_to_depth.fast.4` (spec §17.2, band 6-10) measures 5.23, devoted at 15 s only (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `real_hours_to_depth.slow.2` (spec §17.2, band 3-6) measures 2.39, devoted at 15 s only (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `real_hours_to_depth.slow.3` (spec §17.2, band 7-12) measures 3.78, devoted at 15 s only (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `real_hours_to_depth.slow.4` (spec §17.2, band 14-24) measures 5.47, devoted at 15 s only (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `scene_band.awkward` (spec §17.2, band 10-20%) measures 21.2% / 15.4% / 15.1%, attentive at 6 / 15 / 30 s, after the one end-bands round (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `full_replies_in_long_episodes` (spec §17.2, band 60% or more) measures 59.9% / 57.9% / 57.9%, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `life_events.player_per_week` (spec §17.2, band 1-3) measures 0.90 / 0.92 / 0.93, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `devoted.together_10h` (spec §17.2, band 40-70%) measures 10%, devoted at 15 s only (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `active_relationships_20h.bachelor` (spec §17.2, band 3-8) measures 10, bachelor at 15 s only (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  - READ RECEIPTS' `active_relationships_20h.attentive` (spec §17.2, band 3-8) measures 12 / 10.5 / 9, attentive at 6 / 15 / 30 s (v0.24.0 T11's full sessions: 10 seeds x 60 sessions, neutral model, the owner's scale), so the row is deferred by data (`tests/test_simulate_social.py` `DEFERRED_ROWS`), not retuned or widened.
  A fallback reply costs no model seconds, so with no model the player gets more exchanges into a
  session and out-paces the neutral model at a real latency (T9's first pass); priced alike it is
  slower (`test_a_dead_model_server_progresses_slowly`, phone-only). Accepted as a harness artefact
  (T9 ruling), no change.
  The day-180 save on full sessions (seed 7, romantic voice; `--day-save 180`): attentive 843,415,
  bachelor 809,272, devoted 304,829 bytes, all under the 1 MB budget, pinned per policy at x1.25
  (`tests/test_social_save_size.py` `SAVE_SIZE_MEASURED`); no compaction lever was needed. At v0.26.0 T4's day-180 attentive
  run measured 864,175 bytes, 20,760 over the 843,415 pin (still inside the bound, which is x1.25 and capped at the budget; the full run's xdist
  capture does not print the size, so the pin is left as measured). Seed-7 romantic-voice attentive day-60 saves at v0.25.0, before T1, after T1
  and at the release head are 651,332, 651,332, 651,333 and 651,332 bytes (a real-clock float's repr; archives identical), so the gap predates
  v0.25.0: v0.24.0 T11's figures predate T14's `waking` fix (`engine/social/windows.py`). It is re-pinned at READ RECEIPTS' next balance pass.
- READ RECEIPTS' `negations` (`games/read-receipts/data/social/relationships.yaml`) lacks "doesn't", "cannot",
  "aren't", "couldn't", "wouldn't", "shouldn't" and the bare "doesnt", "arent", "couldnt", "wouldnt",
  "shouldnt": since v0.26.0 T1 a negation reaches a claim anywhere in its own clause
  (`engine/social/agreement.py::_negated`), but a long negation with one of these still fails agreement (the
  scope corpus's C4, `known_miss`, asserted as today's result). The list is in `FULL_MEASURED_DATA`: deferred to
  READ RECEIPTS' next balance pass (owner, 2026-10-27), which adds the words and re-pins
  `FULL_MEASURED_DATA_SHA256` (a docs/GOVERNANCE.md row).
- READ RECEIPTS' backlog after a long absence is opt-in since v0.23.0 (T3):
  a resume moves the clock by 0 by default (`social.away.mode: none`, spec
  R9), so no default player meets it. Under `mode: real` a 72-hour absence
  still queues what the cast would have said; v0.22.0 measured 47 due
  messages for the first voicing pass at the p95 (54 with a warm model; 20
  seeds x 60 days, attentive) on its per-exchange model, and that is NOT
  re-measured on v0.23's episode model (the harness's `Phone.away` row can
  run it). `social.voice.max_per_pass` stays 3: passes run back to back and
  each reply commits as it lands (config/default.yaml's comment).
- The player's life-event decks are six since v0.24.0 T2: `boiler`, `parcel`,
  `neighbour_party`, `lift_out`, `family_visit` and `wedding_invite`.
- READ RECEIPTS' `meeting` stage gate was dead data (v0.23.0 T13: a scene's end
  moves a relationship from `numbers` to `meeting` whatever the band,
  `engine/social/scene.py::_end`) and v0.23.0 T18 REMOVED it: `relationships.yaml`'s
  `meeting` row carries no gate, a gate on a stage reached by `meet` or `event`
  refuses to load (`relationships.GATED_TRIGGERS`,
  `tests/test_social_long_term.py::test_no_stage_row_carries_an_unread_gate`), and
  the fixtures and `scripts/screenshot_runs.py` set warmth and trust 70 as their own
  values. v0.22.0's "meet-ups come late" and "numbers to meet" rows no longer
  describe the game; v0.23's report has no numbers-to-meet row: the nearest,
  `sessions_to_first_scene`, is deferred by data (v0.24.0 T11, above).
- READ RECEIPTS' whole-state serialisation on every phone save (v0.22.0
  T15, deferred): a save (`engine/social/saves.py::save_now`, at once on a
  match, a stage change, an away advance, and from the dirty timer)
  serialises the WHOLE state under the turn lock. Re-measured at the release
  after T26's compaction (seed 7, attentive, warm stub, 30 days on disk:
  1,201 people, 160 threads, 1,043 messages in state, `save.json` 598 KB):
  `GameState.to_save_dict` 60 ms (median; 220 ms before the compaction),
  the store's whole save 112 ms, `compact` 2.4 ms. Cut again in v0.23.0 T29a,
  with every save byte-identical (`state._plain_copy`, and `write_json_atomic`
  writing `json.dumps`' text): at a day-60 run (1,691 people rows,
  `tests/test_social_turn_cost.py`) `to_save_dict` 114 to 13 ms and the
  `save.json` write 88-94 to 17-18 ms. A world turn pays the copy twice (its
  transaction snapshot and its autosave): 366-375 ms a turn before, 101-105 ms
  after. Still whole-state, and in hosted mode still GIL time every account on
  the worker shares. The lever left: a save that writes only the slices an
  action dirtied. (The voicing pass's own commit no longer pays it: T26's
  `voicer.ScopedTransaction`.)
- READ RECEIPTS' phone block and catalogue are rebuilt per action (v0.22.0
  T15, deferred): `engine/social/payload.py::phone_block` (14 ms at day 30)
  and `engine/social/intents.py::legal_phone_intents` (10 ms) walk every
  thread on every action, O(threads), with nothing cached between actions.
  Re-measured at day 60 in v0.23.0 T29a, untouched by it: `phone_block`
  25-31 ms (now the largest single part of a world turn's ~100 ms; its
  threads, contacts and deck sections, each spread over many small refusal
  and name reads), `legal_phone_intents` 17-21 ms. v0.26.0 T4 cached what
  the block reads (the population tables' labels, the phrase lists, name
  forms, the player's key, the deck shuffle, each app's capabilities and
  label) but not the block itself: B5 (one build shared within an action)
  was measured and dropped. Over the save-size harness's first 5 days
  (seed 7, attentive, 474 phone actions, 1,121 builds), the one in-action
  pair (`turn._run_mechanics`' build, then the harness's `_rebuild` after
  voicing) gave equal payloads in 354 of 474 actions and had no
  `apply_effect` between in 166, so no pair is provably equal. A day-20 run
  after T4: `phone_block` still 45% of the harness's time (59 of 132 s
  profiled), `messaging._offered_asks` 19%.
- READ RECEIPTS' texter latency is not measured live (v0.22.0 T14): the
  voicing pass was built and tested with scripted voices only, and no live
  model was called during the release, so the `llm.profiles.texter` call's
  p50/p95 and how often `reasoning_budget: 0` starves on the owner's model
  are open (docs/MODEL_SERVERS.md § The texter profile).
- READ RECEIPTS' media servers are not verified live (v0.22.0 T19-T21):
  no ComfyUI was listening during T17-T20, so the phone's `photo` and
  `video` workflows (`config/comfyui/video_wan.json`: node types, model file
  names, `SaveWEBM`'s history shape) have run only against the stub; and no
  Voxtral TTS server was run in T21 (`tts.enabled` stays off), so voice notes
  have been spoken only by the in-process stub. Off, every picture is a
  procedural tile and every voice note its transcript tile
  (docs/MEDIA_SERVERS.md § Verified; GOVERNANCE rows).
- READ RECEIPTS' phone-action cadence was measured by an agent, not a person
  (v0.22.0 T30): driving the pane at 1366x768, 77 actions over 552 s reached
  p95 32 and at most 36 actions in a minute (a dedicated swipe minute: 36 in
  54 s, p95 34), so `hosting.rate_limits.phone_actions_per_minute` stays 90
  (p95 under 0.75 x 90). A fast human thumb may approach the spec's 60 a
  minute, still inside 90 (docs/HOSTING.md).
- **Addendum 4's NOT WIRED rows (v0.23.0, A4 §8; docs/GOVERNANCE.md):**
  - Typed text never infers leaving, a closer, a plan, a promise, an approach, work or a phone action
    (`engine/social/typed.py`): it may run ONE offered `do` or room `travel`, and in a scene a topic move or
    `talk`; the narrator offers every other choice.
  - Meeting a STRANGER in person is not built (main spec §21, kept; `engine/social/presence.py` reads live
    contacts only). **For the owner:** the cast you can meet on the street, at a bar or at a home is your live
    contacts and the venues' staff; a person you have not matched with never appears in the world. This wants a
    roadmap row of its own (a release after the overhauls, or earlier if you say so), because it needs a way to
    meet someone who is not yet a contact and a place for them in the cast.
  - Background people (the staff, `games/read-receipts/data/world/npc_schedules.yaml`) are not datable and have no
    thread and no portrait. There is NO people strip in READ RECEIPTS, matching dev-story (A4 ruling A5): the
    world layer shows an "Also here" line of names.
  - There is no chance presence on the street, at homes or in the flat (`engine/social/presence.py`): only at
    venues.
  - The replay (`tests/test_rr_playtest_replay.py`) drives the engine with the stub narrator; the real model's
    words, the 80-200 word length and the pane's layout were to be played by hand in
    live play, which is deferred (above).
- **Live play with a model: the flagship's in part (v0.25.0 T16); The Wicked Garden never (v0.27.0 T16,
  deferred by the owner on 2026-12-01: no model has narrated a Garden turn, so its night and morning
  lines, the card beats' prose, the bargains and the doors are test- and harness-verified only);
  NEON CITY never (v0.28.0 T16, deferred by the owner on 2026-12-05: no model has narrated a NEON CITY turn, so T12's prompts, the gates' refusals in prose and the
  roads' scenes are test- and harness-verified only); THE LONG CON never (v0.29.0 T16, deferred by the owner on 2026-12-08, T16b skipped with it: no model has narrated a LONG CON turn, so T12's prompt, the cards' prose, the book's refusals and the interview in the car are test- and harness-verified only); READ RECEIPTS' scripted walk never
  done (v0.23.0's T31, v0.24.0's T12; the owner deferred it again on 2026-10-26).** v0.23.0 shipped
  without its last four tasks, moved to the end of v0.24.0: T29b ran there as T11 (above, at the
  owner's 10-seed scale, not the 40-seed confirmation), T32 as T13 (the docs pass) and T33 is T14;
  T31 did not run. One live world turn was played: on 2026-10-30 the owner played a
  READ RECEIPTS world turn on a live model (ad hoc, not T31's walk), which found the
  narrator's choices carrying no intent ("Open Natter", "Check Matchstick"), fixed by
  6510adc (`engine/social/away.py::with_world_choices`; root CHANGELOG, v0.25.0).
  v0.25.0's T16 (2026-11-10) played THE FLAGSHIP live on LM Studio with
  `gemma4-26b-a4b-qat-uncensored-hauhaucs-balanced` (Status has the reach; the root CHANGELOG's
  T16 entry names the seven turns whose prose missed its receipt). It did not touch READ
  RECEIPTS, so nothing below about READ RECEIPTS moved.
  Never verified live:
  - no live model has narrated a READ RECEIPTS scene or typed line, and beyond that one world
    turn READ RECEIPTS' world narration, scene prose checks and the `xai` image
    provider are stub- and test-verified only; the addendum-4 meet-up walk was not
    played in the browser pane;
  - nobody has LISTENED to the sounds (every palette, the audition page; T16 drove the
    pane but heard nothing);
  - the flagship past T16's reach: the caravan and the first wrong thing, Act II (Nessa's
    drawings, the press, Sera's levy), Act III,
    any door walked by hand (the morning firing's `H1` was not reached), and the overlays'
    wear, take off, sell and recipe presses (T16 found no wearable or recipe, and the barter
    screen offered no sale the engine would take, fixed in v0.26.0 T8 and not pressed live; the road floor came after the
    run, so no road it adds was pressed live), and an approach by digit key (the
    approaches take the digits only when every choice is one, `ui/src/core/screens/Play.jsx`
    `bindDigits`, and this model's talk choices always stood beside them);
  - one click giving exactly one sound is shown by jsdom tests only: jsdom cannot show
    the click deferral's ordering in a real browser;
  - the order of a READ RECEIPTS rejoin frame and the `openSeq` bump on a real socket;
  - whether NEON CITY's `neon.data` suits the story (T16 deferred 2026-12-05; its `laserretro_000.ogg` stands in
    for the over-budget `computerNoise_000`, a taste call);
  - the world and scene `REAL_SECONDS` (35 s a choice, 40 s a moment) against a person
    (they are estimates; an agent's pane latency is not a person's, and a re-run at a
    person's numbers is the cost if they are wrong).
  So the world layer, scenes, chance meetings, life events and the long-term stages
  have been measured by the harness and reviewed task by task, and `scenes.yaml`'s,
  `life_events.yaml`'s and `growth.yaml`'s values are measured only against the
  harness's neutral model.
- **What v0.25.0 T16's live play found (LM Studio, `gemma4-26b-a4b-qat-uncensored-hauhaucs-balanced`).**
  Fixed in T16 and its fix round 1 (`engine/scenes/default_state.py::_with_scene_choices`,
  `_floor_rows`; sanctions S22 and S23): a narrated turn now ends with the engine's floor -- an open
  scene's own choices when the narrator offered none of them, a cell's ways out (`pay_fine`, `serve`,
  a set-piece that requires custody) one by one, and otherwise every legal road when the narrator
  offered none. This model never declared an intent (three choices a turn, every turn, all talk,
  though the grammar offered `travel`, `eat`, `work` and the rest): `intent` is optional in the
  schema (`engine/llm/schemas.py::storyteller_turn_schema`), so before the floor the player could
  move only by the overlays and a reload. Recorded, not fixed:
  - **A scene's floor is all or nothing** (the controller's ruling, T16 fix round 1): a narrator that
    offers one approach of four leaves the other three "not offered this turn" on the panel. Not
    stranded; the cell and the roads fill row by row, as `with_world_choices` does.
  - **A dead chip can stand beside a live one with the same words**: an intentless narrator choice
    ("Take the hare") beside the floor's "Take the hare and reset the wire behind you" or a road.
    Pressing the dead one is talk, narrated without a mechanic (the intentless-choice row above).
  - **The evaluator passed prose that left the receipt out or contradicted it.** The road into
    Edgewood started the dog encounter and the prose never named the dog, nor the snare line on the
    road back to the clearing; the failed sympathy roll (the dog bolts, "you jump harder than the
    dog did") was narrated as sitting quietly beside Nessa Fallow; the snare line's partial ("you
    get the hare free but leave the line a mess") was narrated as the line left set and waiting; a
    bought candle was lit with "flint to steel" the player does not carry; 19:00 was narrated as
    "the early light". Each scored `no_hallucinated_mechanics` 1 and passed
    (`engine/agents/evaluator.py` checks success over a failed check and arrival over a refused
    move, not an omitted receipt). Never fixed by prompt rules (rule 12's reasoning).
  - **A typed line narrated a walk that did not happen**: "I get up and follow the hearth smoke to
    Edgewood Square" was narrated as arriving while the player stayed in the clearing. Typed text
    declares no intent by design (`default_state.resolve_player_intent`), the same gap as the
    intentless choice above.
  - **The world tick outruns a slow model**: at `world.tick_hours` 2.0 a minute of wall clock and
    two to three minutes a turn, each turn moved the clock four to six hours. An overlay buy
    offered at 20:00 ran at 23:00, Maris asleep, and was refused ("That is not on offer here and
    now"), the refusal reaching the prose. By design (R-03); measured, left.
  - A reload showed the last narration twice in the log (the resumed frame's narration under the
    same paragraph). Cosmetic; not traced.
- A READ RECEIPTS world turn with an injected model function still probes the
  model server's loaded models: `engine/memory/context.py::default_budget` calls
  `Budget.for_profile("big")`, which asks the server even when the turn's `llm_fn`
  is a stub (found in v0.24.0 T11 phase 1, its concern 6). The balance harness
  blocks it (`scripts/simulate_social.py::_quiet_summaries`). Deferred (v0.24.0
  T14: the review left it; play always has a server or none, and the probe's
  answer only sizes the context).
- READ RECEIPTS' world and scene choice row overflows horizontally with 13 or more
  choices (scrollable; `npm run layout-check --prefix ui` passes). Found in
  v0.23.0 T30; deferred (v0.24.0 T14 ruling: a layout change for the READ
  RECEIPTS overhaul, not this release).
- `scripts/generate_art.py --promote` writes a plate's time only, so READ
  RECEIPTS' art manifest's base rows were added by hand in v0.23.0 T27. Deferred
  (v0.24.0 T14 ruling: not this release). (`turnstile.report_share`'s silent
  swallow, parked beside it, is fixed: it logs at warning since v0.24.0 T14.)
- A room-by-room walk through READ RECEIPTS' `bldg_lift` with core `travel`
  pays none of the lift-out minutes; only the world verb `go` does, for a move
  between the flat upstairs and anywhere else (v0.24.0 T14). Charging the walk
  would put a social hook in `Engine.move_to`, every story's walk; a
  docs/GOVERNANCE.md NOT WIRED row.
- A READ RECEIPTS save from a test earlier in the same xdist worker reached `tests/test_simulate_thief.py::test_the_hue_run_keeps_no_save` in v0.24.0 T15's full run (a `SaveStore.save` on another thread, `popen-gw1/guards/.../saves/read-receipts`): a thread some READ RECEIPTS test leaves running (the dirty saver or the world thread). The test now counts only its own thread's saves, which closes it; the leaking test was NOT found, so a test's leftover thread can still write a save into a later test's window. A hunt would start from `tests/social_fixtures.py::_stop_dirty_saver` and `receipts_active`'s teardown.
- `tests/test_admin_no_play_text.py`'s scripted phone run is timing-sensitive (found in v0.26.0 T7):
  which due messages share one voiced burst depends on when the hosted voicing pass snapshots them, and
  a few milliseconds at the pass's start (T7's first build read the compliance salt there) put the
  person's voice note in a burst with a one-bubble reply, so `social_voiced` withdrew it and the fixture's
  "both voice notes' transcripts" wait timed out. T7 fix round 1 writes the compliance `reply` record
  after the pass lets go (`voicer._write_reply_records`), so nothing of T7's runs in that window; the
  race itself (an ask and a voice note ordering that a few ms can flip, `engine/social/voicer.py`
  `snapshot`, `_e_voiced`'s withdrawal) is not fixed, so a slow runner can still meet it. Not a T7
  regression if seen again.
- The quest predicates `event_seen`, `days_since_event` and `visited` read through
  `engine/game/quests.py::_meta`, which get-or-creates `state.quests["_meta"]`: a read
  writes an empty bookkeeping block outside `apply_effect` (rule 3). Pre-existing (every
  quest pass does it first); since v0.25.0 T8 the flagship's levy clock reads `event_seen`
  on every `advance_time`, so a run that advances before its first quest pass carries the
  empty block (`tests/test_social_seam.py`'s S20). Left: a read-only `_meta` would move
  other stories' recordings.
  A gated road's `requires:` (v0.28.0 E1, `locations.road_refusal`) that reads one of these
  does the same from the map's GET; no gate does today.
- A gated road's way round is costed as the road (v0.28.0 T1 review M2;
  `engine/game/engine.py::GameEngine.move_to`): when a found hidden path reaches the far end
  of a closed road, `move_to` walks the edge with its `danger_dc`, `awareness_delta`,
  `minutes` and its encounter table (`engine/game/encounter.py` reads `get_edge`), and only
  the hours shorten, as every shortcut already did. No story combines a gate with a hidden
  path (NEON CITY declares none). The lever, if a story wants a quiet way round: walk the
  quiet edge (`{"hours": shortcut, "danger_dc": 0, "awareness_delta": 0}`) when the road
  refuses and a shortcut exists.
- **The Clockwork Dark's balance pass (v0.25.0 T10; `scripts/simulate_doors.py`, seeds 0-39, cap 1,000;
  the root CHANGELOG has every table and lever) left five rows missed, measured and deferred by data,
  never widened:**
  - The Pin and the Join: the `pinner` reaches it in 57.5% of runs (band 80%+) and another ending in 40%
    (band 10% or less), after T10's fix rounds: the harness's pinner buys bread before the road to the
    gate (12.5% -> 37.5%), `walk_the_join` names midday and gives 5 days, not 3 (a kept lever; 42.5%),
    and the Named Wound's dawn card `Q1` gained a `not_yet` that ends nothing (57.5%). All 17 lost runs
    are in `consuming` (16 the fail-forward). Tried and reverted: the convergence gate widened to
    awareness 100 (pinner 25%, but the witness's turns left their band), the convergence stages'
    `doom_resistance` doubled (no move). Lever 3 would take the heartland's encounter rate (0.475, in
    band) out of its band.
  - The Counted March: the `marcher` reaches its own in a median 186.5 turns (band 200-400); its
    other-locks are 10% since fix round 1's provisioning (band 10% or less, met). Lever 2 (`counted` 20
    -> 16) was reverted: it moved the local-mode golden (the gate text rides every turn payload), and
    took the turns further below the band.
  - The Stopped Wheel's `drifter`: 491 turns (band 500-900); the doom's pace is a non-goal.
  - `simulate.py`'s `cautious` at seed 42: 4.57 h/turn and 0.254 doom (+42%, +39% of DESIGN.md's
    table; 0 deaths at v0.24.0, 14 now): the five policies answer no card, and v0.25.0 moved stage
    completions onto cards. Its 40-seed medians are in band.
  - The barrows' encounter rate is unmeasured: no scripted policy walks them.
  Also measured and left: a card whose stage waits is dealt again on each visit, and `S1_choose_what`,
  dealt to a player at `choose_what` carrying none of the three things, offers only "Not yet" (in the final
  measurement `H1_the_question` up to 24 times in one namer run, `S1_choose_what` up to 3 in one pinner
  run, `Q1_tell_her_or_dont` up to 14 in one payer run since its `not_yet`; the first measurement, before
  the fix rounds, had H1 at 34 and S1 at 11); two decks due at one place deal by deck id
  (no run lost to it); a wayfarer reaches the batch's craft 11 only through all three quiet-life craft
  quests. And `scripts/simulate.py` without `--game` builds no state schema, so the levy clock's
  `value` effects are logged as unknown and ignored there (no number moves; `--game clockwork-dark`
  measures the same).
- A dealt hand open across a move that is not a respawn (pre-existing, every story): a hand
  lives in `state.scene` (`engine/content/director.py`). Since v0.26.0 T9 a survival respawn closes it
  (`director.abandon`, called by `encounter._check_death_inner`: a hand with no card answered is un-spent so
  its deck is dealt again by its own rule, one with an answered card ends spent; a card's own death keeps its
  path, `check_death(keep_hand=True)`). A hand left by a plain move (`Engine.move_to`, social `world.py`) is
  still open where the player stands, and an `arrest` effect on a card's beat carries the hand to the gaol by
  design. A docs/GOVERNANCE.md NOT WIRED row; the fix moves recorded turns.
- Counterfactual echoes (v0.26.0 T6; the flagship, The Wicked Garden since v0.27.0 T8, where every
  drifter run keeps at least one line, NEON CITY since v0.28.0 T10, kept in every drifter run by v0.28.0 T9's measurement, and THE LONG CON since v0.29.0 T10, kept in every drifter run by v0.29.0 T9's measurement) often keep nothing at a flagship door: a fork deals no card,
  and locking an ending against a beat that locks nothing moves no signal over seven days (measured over the
  doors harness's seeds 0-39: `W1_the_list`, `J1_the_pin` and `Q1_tell_her_or_dont` scored 0 every time,
  `H1_the_question` in 50 of 80; 103 of 259 door candidates kept a line, every one of the 46 structural ones
  did). So the ending screen of a run closed at such a door shows only lines kept at earlier standing moves,
  or none. The levers: a signal that reads the lock itself (the taken fork locked X, the other did not), or a
  fork that deals the cards due. The weights are the spec's first values, kept (root CHANGELOG). Phone
  stories, stories with legacy event slots and HUE & CRY cannot opt in (docs/GOVERNANCE.md rows).
- The NOT WIRED tables: [docs/GOVERNANCE.md](docs/GOVERNANCE.md),
  [docs/STATE.md](docs/STATE.md), [docs/AGENTS.md](docs/AGENTS.md).

## What the passes found

The full accounts -- measured, with the reasoning -- are in
[docs/DESIGN_REVIEW.md § Findings after the overhaul](docs/DESIGN_REVIEW.md#findings-after-the-overhaul).
The one-line index, because each is a mistake worth not repeating:

- **A test IS a caller.** Three subsystems and eleven skills had no production
  caller and full test coverage; `tests/test_reachability.py` now walks the
  engine's own call graph, constants included.
- **Reached is not narrated.** Threads, clocks and -- in four of five stories --
  presence itself were enforced and invisible to the prose.
- **Narrated is not agreed.** The evaluator asked whether a roll existed, never
  whether the prose matched it; `work` reported how a shift went under the key
  meaning whether it happened.
- **Tests were talking to LM Studio** while believing they were mocked; the
  conftest guard asserts at teardown because the pipeline's forgiveness
  swallowed a raise.
- **State outlived its test** twice: a module memo (`_DOOM_DECLARED`) and a story
  activation. Both have autouse fixtures now.
- **A veneer hid a template.** THE LONG CON sold "Hedge Berries" as cigarettes
  through a `name:` key nothing read.

## Machine notes (this workstation)

- The default pytest temp directory is unreadable here (WinError 5, environmental).
  `scripts/run_tests.py` makes a fresh basetemp per run under
  `%TEMP%\claude\clockwork-tests` (set `CLOCKWORK_TEST_BASETEMP_ROOT` to move
  it), because pytest wipes its basetemp at start and two runs sharing one
  destroy each other's trees. A bare `pytest` still needs `--basetemp=` here
  (`ptmp-<agent>`, one per parallel run).
- Every test has a limit (pytest-timeout: 300 s, 900 s in a tier,
  ×`CLOCKWORK_TIMEOUT_SCALE`), and `run_tests.py` puts a wall-clock limit on
  the whole run, stopping the whole process tree (a Job Object here). A bare
  `pytest` is safe here too: the conftest puts the session in a
  kill-on-close job, so a timed-out test's children (the thread method's
  `os._exit` skips finalizers) end with the session (v0.21.1 T2 fix round 1).
- Windows Defender exclusions (the repo, `Temp\claude`, the `.venv` and base
  Python `python.exe`) were added by the owner on 2026-10-07; the import
  baseline fell sharply. Loopback stall bursts remain, cause unknown.
- Loopback TCP connects here sometimes stall: in a plain Python loop of
  3000 listen/connect/accept pairs (2026-10-07, nothing else running), 13
  were never accepted and many more arrived 1-16 s late, in bursts. Every
  hosted test's socket wait is bounded (the bus's wake pair since
  v0.21.0), so a stall fails a test rather than hanging the run; a lone
  connect timeout in the hosted files is worth one re-run before a hunt.
  Under xdist (the parallel phase of `run_tests.py fast` and `full`) the
  stalls come oftener and in bursts that fail a whole hosted module at
  once. `run_tests.py fast`/`full` re-run each serial-phase (loopback,
  process, mcp_server) failure once, alone, and pass the run when all pass,
  listing them as `FLAKY (passed on solo re-run)`; a test that fails twice
  is a bug to hunt, and so is any parallel-phase failure. An idle probe of 1000 pairs
  here (2026-10-08) had 1-5 over 1 s, worst 3 s. A local `llama-server`
  holding ~22 GB was running during the 2026-10-07 xdist measurements (4-5
  GB of 31.5 free); it was gone by the 2026-10-08 hybrid re-measure (17.7
  GB free at its end).
- Heredocs and `python -c` strings lose backticks to shell command
  substitution; write commit messages and patch scripts to a file first.
