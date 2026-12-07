"""THE LONG CON -- the story's own doors, decks, gates, threads, money and living city (v0.29.0 spec §12.2)."""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
STORY = REPO / "games" / "the-long-con"
SCENES = STORY / "data" / "scenes"
SLUG = "the-long-con"


@pytest.fixture()
def long_con():
    from engine.game import procgen
    from engine.games import registry

    registry.activate(SLUG)
    try:
        yield procgen.new_game_state(player_name="Ash", seed=7)
    finally:
        registry.deactivate()


def _edges() -> list[tuple[str, str, int]]:
    """Every directed edge of the story's map, with its danger."""
    from engine.game.locations import get_edge, load_locations

    out = []
    for a, row in load_locations().items():
        for b in (row.get("connections") or {}):
            edge = get_edge(a, b)
            out.append((a, b, int((edge or {}).get("danger_dc", 0) or 0)))
    return out


def test_hunger_stays_zero_over_72_hours(long_con) -> None:
    """The only guard on survival.yaml: no validator reads it (spec §5.6)."""
    from engine.agents import prompts
    from engine.game.clock import advance_time

    state = long_con
    for _ in range(72):
        advance_time(state, 1.0)
        assert state.hunger == 0
        block = prompts._condition_block(state)
        assert "hungry" not in block and "starving" not in block


def test_an_old_saves_hunger_falls_to_zero_on_its_first_hour(long_con) -> None:
    from engine.game import effects
    from engine.game.clock import advance_time

    state = long_con
    effects.apply_effect(state, {"type": "hunger", "delta": 100})
    assert state.hunger == 100
    advance_time(state, 1.0)
    assert state.hunger == 0


def test_the_office_bed_and_the_short_rest(long_con) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import survival
    from engine.game.engine import GameEngine

    state = long_con
    assert {"sleep_bed", "rest_short"} <= set(survival.rest_kinds())
    state.location_id = "the_office"
    state.stats.stamina = 10
    state.stats.hp = 5
    hp0 = state.stats.hp
    day0, hour0 = state.world_day, state.world_hour
    engine = GameEngine(state)
    (receipt,) = execute_intent({"action": "rest", "target": "sleep_bed"}, engine)
    assert receipt["success"] and not receipt.get("refused")
    assert state.stats.stamina == state.stats.max_stamina
    assert state.stats.hp == min(state.stats.max_hp, hp0 + 20) > hp0
    assert (state.world_day * 24 + state.world_hour) - (day0 * 24 + hour0) == 8

    state.location_id = "cadenza_bar"
    state.stats.stamina = 10
    before = state.world_day * 24 + state.world_hour
    (receipt,) = execute_intent({"action": "rest", "target": "sleep_bed"}, engine)
    assert receipt["success"] and not receipt.get("refused")
    assert state.stats.stamina == 30
    assert (state.world_day * 24 + state.world_hour) - before == 2

    from engine.game.locations import load_locations

    for place in load_locations():
        state.location_id = place
        state.stats.stamina = 5
        (receipt,) = execute_intent({"action": "rest", "target": "rest_short"}, engine)
        assert receipt["success"] and not receipt.get("refused"), place
        assert state.stats.stamina == 25, place


def test_a_leg_costs_stamina(long_con) -> None:
    from engine.game.engine import GameEngine

    state = long_con
    state.location_id = "the_office"
    before = state.stats.stamina
    result = GameEngine(state).move_to("the_ledger_offices")
    assert result.success, result
    assert before - state.stats.stamina == 5


@pytest.mark.parametrize("archetype,skill", [("gumshoe", "nerve"), ("fixer", "persuasion")])
def test_the_archetypes_signature_skills_roll_above_zero(archetype: str, skill: str) -> None:
    from engine.game import checks, procgen
    from engine.games import registry

    registry.activate(SLUG)
    try:
        state = procgen.new_game_state(player_name="Ash", archetype=archetype, seed=7)
        assert sum(d for _, d in checks.gather_modifiers(state, skill)) == 2
    finally:
        registry.deactivate()


def test_every_road_with_danger_has_a_nonzero_chance(long_con) -> None:
    from engine.game import encounter
    from engine.game.clock import advance_time

    state = long_con
    seen = 0
    for _ in range(2):  # a day hour, then a night hour
        for a, b, danger in _edges():
            chance = encounter.leg_chance(state, a, b)
            if danger > 0:
                assert chance > 0, (a, b, state.time_of_day)
                seen += 1
            else:
                assert chance == 0.0, (a, b)
        while state.world_hour != 23:
            advance_time(state, 1.0)
    assert seen


ROWS = {
    "a_car_that_keeps_pace": 30,
    "the_bulls_want_a_word": 20,
    "sarns_doorman": 15,
    "a_newsboy_with_your_name": 15,
    "the_rain_on_the_hill": 10,
}


def _both(a: str, b: str) -> set[str]:
    return {f"{a}>{b}", f"{b}>{a}"}


def _expected_edges() -> dict[str, set[str]]:
    harbour = {"cadenza_bar", "precinct_steps", "club_mirado", "hillcrest", "the_drying_room"}
    precinct = {"the_office", "the_ledger_offices", "harbour_road"}
    car: set[str] = set()
    for n in harbour:
        car |= _both(n, "harbour_road")
    bulls: set[str] = set()
    for n in precinct:
        bulls |= _both(n, "precinct_steps")
    return {
        "a_car_that_keeps_pace": car,
        "the_bulls_want_a_word": bulls,
        "sarns_doorman": _both("cadenza_bar", "club_mirado") | _both("club_mirado", "hillcrest"),
        "a_newsboy_with_your_name": _both("the_ledger_offices", "precinct_steps"),
        "the_rain_on_the_hill": _both("club_mirado", "hillcrest") | _both("harbour_road", "hillcrest"),
    }


def test_the_five_rows_their_edges_and_whens(long_con) -> None:
    from engine.game import effects, encounter

    state = long_con
    rows = {r["id"]: r for r in encounter.all_encounters()}
    assert set(rows) == set(ROWS)
    expected = _expected_edges()
    for rid, weight in ROWS.items():
        assert set(rows[rid]["triggers"]["edges"]) == expected[rid], rid
        assert rows[rid]["weight"] == weight, rid
        assert set(rows[rid]["approaches"]) and len(rows[rid]["approaches"]) == 3, rid
        for deg in ("crit_success", "success", "partial", "failure"):
            for eff in rows[rid]["outcomes"][deg].get("effects") or []:
                if eff.get("type") == "stamina":
                    assert eff["delta"] >= -5, rid
    assert rows["sarns_doorman"]["triggers"]["hours"] == [20, 21, 22, 23, 0, 1, 2, 3]

    def holds(rid: str, a: str, b: str) -> bool:
        return encounter.matches(state, rows[rid], a, b)

    # the car: heat 30 or the manifest seen
    assert not holds("a_car_that_keeps_pace", "cadenza_bar", "harbour_road")
    effects.apply_effect(state, {"type": "value", "name": "heat", "delta": 30})
    assert holds("a_car_that_keeps_pace", "cadenza_bar", "harbour_road")
    effects.apply_effect(state, {"type": "value", "name": "heat", "delta": -30})
    assert not holds("a_car_that_keeps_pace", "cadenza_bar", "harbour_road")
    state.flags["nf_saw_the_manifest"] = True
    assert holds("a_car_that_keeps_pace", "cadenza_bar", "harbour_road")

    # the bulls: heat 45
    assert not holds("the_bulls_want_a_word", "the_office", "precinct_steps")
    effects.apply_effect(state, {"type": "value", "name": "heat", "delta": 45})
    assert holds("the_bulls_want_a_word", "the_office", "precinct_steps")

    # the newsboy: the obituary read
    assert not holds("a_newsboy_with_your_name", "the_ledger_offices", "precinct_steps")
    state.flags["nf_read_the_obituary"] = True
    assert holds("a_newsboy_with_your_name", "the_ledger_offices", "precinct_steps")

    # the doorman: night hours only
    from engine.game.clock import advance_time

    while state.world_hour != 12:
        advance_time(state, 1.0)
    assert not holds("sarns_doorman", "cadenza_bar", "club_mirado")
    while state.world_hour != 22:
        advance_time(state, 1.0)
    assert holds("sarns_doorman", "cadenza_bar", "club_mirado")


def _walk_until_an_encounter(seed: int, a: str, b: str, flags: tuple[str, ...] = (), legs: int = 600):
    """Seeded, no patching: walk a<->b with the engine's own move until a scene is ACTIVE."""
    from engine.game import effects, encounter, procgen
    from engine.game.engine import GameEngine

    state = procgen.new_game_state(player_name="Ash", seed=seed)
    for flag in flags:
        state.flags[flag] = True
    effects.apply_effect(state, {"type": "value", "name": "heat", "delta": 50})
    effects.apply_effect(state, {"type": "value", "name": "standing", "delta": 50})
    state.location_id = a
    engine = GameEngine(state)
    for _ in range(legs):
        state.stats.stamina = 60
        target = b if state.location_id == a else a
        result = engine.move_to(target)
        assert result.success, result
        if encounter.active(state):
            return state, engine, state.location_id
    pytest.fail(f"no encounter in {legs} legs of {a}<->{b} (seed {seed})")


@pytest.mark.parametrize(
    "a,b,flags,expected",
    [
        ("cadenza_bar", "harbour_road", ("nf_saw_the_manifest",), {"a_car_that_keeps_pace"}),
        # The case taken (`nf_took_the_case`, v0.29.0 T5): the roads up to Hillcrest are gated on it.
        ("hillcrest", "harbour_road", ("nf_saw_the_manifest", "nf_took_the_case"),
         {"the_rain_on_the_hill", "a_car_that_keeps_pace"}),
        ("club_mirado", "hillcrest", ("nf_took_the_case",), {"the_rain_on_the_hill", "sarns_doorman"}),
    ],
)
def test_a_real_leg_opens_an_encounter_and_its_outcome_lands(a, b, flags, expected) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import effects, encounter
    from engine.games import registry

    registry.activate(SLUG)
    try:
        state, engine, _ = _walk_until_an_encounter(7, a, b, flags)
        opened = state.encounter["id"]
        assert opened in expected, opened
        row = next(r for r in encounter.all_encounters() if r["id"] == opened)
        store = effects._store(state)
        resolved = False
        for _ in range(4):
            if not encounter.active(state):
                break
            names = [str(x["id"]) for x in encounter.available_approaches(state)]
            heat0, standing0 = store.get("heat"), store.get("standing")
            (receipt,) = execute_intent({"action": "encounter", "target": names[0]}, engine)
            assert not receipt.get("refused"), receipt
            receipt = receipt["result"]
            assert receipt.get("ok"), receipt
            want = row["outcomes"][receipt["degree"]].get("effects") or []
            applied = receipt["effects"]
            assert len(applied) == len(want), (receipt["degree"], applied, want)
            for kind, name in (("heat", "heat"), ("standing", "standing")):
                delta = sum(e["delta"] for e in want if e.get("type") == "value" and e.get("name") == name)
                assert store.get(name) - (heat0 if name == "heat" else standing0) == delta, (receipt["degree"], name)
            if receipt["degree"] == "crit_success" and opened == "a_car_that_keeps_pace":
                assert any(i.id == "weighbridge_carbon" for i in state.inventory)
            resolved = bool(receipt["resolved"]) or resolved
        assert resolved and not encounter.active(state)
    finally:
        registry.deactivate()


BANNED = ("bracken", "the wood", "mill pond", "copper", "bread to mended wheels", "the ground got its share", "crossroads")


def test_no_template_text_survives() -> None:
    for path in sorted(STORY.rglob("*.yaml")):
        text = path.read_text(encoding="utf-8").lower()
        for word in BANNED:
            assert word not in text, (path.relative_to(REPO), word)


# ---------------------------------------------------------------------------
# T3: the manifest (spec §3.4, §5.5, §5.6, §5.8)
# ---------------------------------------------------------------------------


def test_the_run_opens_at_three_with_the_client_in_the_chair(long_con) -> None:
    """`entry.start_hour: 15` (E1, spec §3.4): Delphine's routine has her in the client chair at 14-16."""
    from engine.world import npc_sim

    state = long_con
    assert (state.world_day, state.world_hour) == (1, 15)
    delphine = npc_sim.resolve_npc(state, "npc_delphine")
    assert delphine is not None
    assert delphine.location_id == "the_office" and delphine.available


def test_a_turn_with_no_action_moves_no_clock(long_con) -> None:
    """`world.tick_hours: 0.0` (spec §1.10, §5.6): the wall-clock tick earns nothing however long the menu sat
    open (`last_sim_tick_at = 0.0` asks for one now), and a stub-narrated turn whose choice declares no intent
    leaves the calendar where it was."""
    import json

    from engine.scenes.default_state import SessionStore, _background_tick, run_turn

    state = long_con
    state.last_sim_tick_at = 0.0
    before = state.world_clock_hours
    assert _background_tick(state) == 0.0
    assert state.world_clock_hours == before
    session = SessionStore().create(seed=7, llm_fn=lambda m, **k: json.dumps(
        {"narration": "Rain finds the gap in the window frame, and the radiator knocks twice. " * 3,
         "choices": [{"id": "a", "text": "Go on"}]}))
    session.engine.state = state
    session.engine.state.last_sim_tick_at = 0.0
    run_turn(session, "The player chooses: Go on")
    assert session.engine.state.world_clock_hours == before


def _rest_to(state, engine, day: int) -> None:
    """Two-hour rests where the detective stands (`rest_short`, the hours spent by `advance_time`) until `day`,
    the director asked after each; any card dealt but Z9 answered by its first offered beat."""
    from engine.agents.tool_dispatcher import execute_intent
    from engine.content import director

    while state.world_day < day:
        (receipt,) = execute_intent({"action": "rest", "target": "rest_short"}, engine)
        assert receipt["success"] and not receipt.get("refused"), receipt
        director.ensure_scene(state)
        while director.active(state) and director.current_card(state).id != "Z9_the_inquest":
            director.resolve(state, chosen=director.options(state)[0]["id"])


def test_the_inquest_is_dealt_on_day_15_to_an_unended_run_only(long_con) -> None:
    """Door 8 (spec §5.8): the declared fire-once `the_inquest` forces `z9_the_inquest` from day 15, and the
    deck's own `when:` deals it only to a run no ending has locked."""
    import copy

    from engine.content import director
    from engine.game import effects, endings
    from engine.game.engine import GameEngine

    state = long_con
    locked = copy.deepcopy(state)
    engine = GameEngine(state)
    _rest_to(state, engine, 14)
    assert endings.locked(state) == endings.NONE_ID
    assert not (director.active(state) and director.current_card(state).id == "Z9_the_inquest")
    _rest_to(state, engine, 15)
    if not director.active(state):
        director.ensure_scene(state)
    assert director.current_card(state).id == "Z9_the_inquest"
    director.resolve(state)
    assert endings.locked(state) == "carrying_it"

    # Since T7 `clean_hands` asks for proof and whose sister she is before it will lock (spec §4.2).
    effects.apply_effect(locked, {"type": "item", "item_id": "the_dry_coat", "name": "A Dry Coat", "qty": 1})
    effects.apply_effect(locked, {"type": "flag", "flag": "nf_hyphen_named"})
    effects.apply_effect(locked, {"type": "ending_lock", "ending": "clean_hands"})
    assert endings.locked(locked) == "clean_hands"
    other = GameEngine(locked)
    _rest_to(locked, other, 16)
    director.ensure_scene(locked)
    assert not (director.active(locked) and director.current_card(locked).id == "Z9_the_inquest")


def test_the_bounds_let_the_money_and_the_frame_through() -> None:
    """The story's own word (spec §5.5, Revision 1 m1): gold 50 and the frame 2; heat keeps the schema's
    max(1, round(100 / 6)) = 17, which the cold room's +16 (`D1`, T6) sits under."""
    from engine.challenges import spec
    from engine.games import registry

    registry.activate(SLUG)
    try:
        ceilings = spec.effect_ceilings()
    finally:
        registry.deactivate()
    assert ceilings["gold"] == 50
    assert ceilings["the_frame"] == 2
    assert ceilings["heat"] == 17 >= 16


# ---------------------------------------------------------------------------
# T4: the book -- four threads, two items, the lamp at Pell (spec §5.5, §4.4)
# ---------------------------------------------------------------------------

TEMPLATES = ("the_retainer", "farrows_folder", "sarns_marker", "sonias_tab")


def _seal(state, template: str) -> dict:
    """A card's seal (`{type: thread, op: seal}`), which ignores the template's `requires:`."""
    from engine.game import effects, threads

    receipt = effects.apply_effect(state, {"type": "thread", "op": "seal", "template": template})
    assert receipt.get("ok"), (template, receipt)
    (live,) = [t for t in threads.active(state) if t.get("template") == template]
    return live


def _verb_targets(state, action: str) -> set[str]:
    from engine.game import intents

    return {t for verb in intents.legal_intents(state) if verb.action == action for t, _label in verb.options}


def test_every_template_is_sealed_only_by_its_card(long_con) -> None:
    import copy

    from engine.game import intents, threads

    state = long_con
    assert set(threads.templates()) == set(TEMPLATES)
    for template in TEMPLATES:
        assert threads.offer(state, template) is not None, template
        assert not threads.can_strike(state, template), template
        assert template not in {t for t, _ in intents.overlay_targets(state)["bargain"]}, template
        assert template not in _verb_targets(state, "bargain"), template
        sealed = copy.deepcopy(state)
        _seal(sealed, template)
        assert threads.struck(sealed, template), template


def test_the_books_terms(long_con) -> None:
    import copy

    from engine.game import effects, threads
    from engine.game.clock import advance_time, hours_until

    store = effects._store

    def at(state, place: str, hour: int) -> None:
        if state.world_hour != hour:
            advance_time(state, hours_until(state, hour))
        state.location_id = place

    base = long_con
    rules = threads.templates()
    assert {t: rules[t]["tags"] for t in TEMPLATES} == {
        "the_retainer": ["Debt"], "farrows_folder": ["Favour"], "sarns_marker": ["Debt"], "sonias_tab": ["Favour"]}
    assert {t: rules[t]["source"] for t in TEMPLATES} == {
        "the_retainer": "npc_delphine", "farrows_folder": "npc_farrow", "sarns_marker": "npc_sarn",
        "sonias_tab": "npc_sonia"}
    assert all(rules[t]["can_cut_with"] == [] for t in TEMPLATES)
    assert threads.cutters() == {}

    # the retainer: 7 days, +50 now, +50 and `reported_to_her` when she is here and the manifest seen
    state = copy.deepcopy(base)
    gold = state.stats.gold
    live = _seal(state, "the_retainer")
    assert state.stats.gold - gold == 50
    assert live["due_day"] == state.world_day + 7
    at(state, "the_office", 15)
    assert not threads.can_discharge(state, live)
    state.flags["nf_saw_the_manifest"] = True
    assert threads.can_discharge(state, live)
    at(state, "the_office", 12)
    assert not threads.can_discharge(state, live)  # she is on the hill
    at(state, "the_office", 15)
    gold = state.stats.gold
    out = threads.discharge(state, live["id"])
    assert out["ok"] and state.stats.gold - gold == 50 and state.flags.get("reported_to_her")
    assert threads.offer(base, "the_retainer").on_break == [
        {"type": "value", "name": "standing", "delta": -6, "why": "a client who says you took her money"}]

    # Farrow's folder: no due day, never settled
    state = copy.deepcopy(base)
    live = _seal(state, "farrows_folder")
    assert live["due_day"] is None and not threads.can_discharge(state, live)
    folder = threads.offer(base, "farrows_folder")
    assert not (folder.on_seal or folder.on_discharge or folder.on_break)

    # Sarn's marker: 5 days, +40 now, never settled
    state = copy.deepcopy(base)
    gold = state.stats.gold
    live = _seal(state, "sarns_marker")
    assert state.stats.gold - gold == 40 and live["due_day"] == state.world_day + 5
    assert not threads.can_discharge(state, live)
    assert threads.offer(base, "sarns_marker").on_break == [
        {"type": "value", "name": "heat", "delta": 15, "why": "he gives the Ninth a name"},
        {"type": "value", "name": "the_frame", "delta": 1}]

    # Sonia's tab: no due day, settled with her here and $15 in hand: -15, standing +4
    state = copy.deepcopy(base)
    live = _seal(state, "sonias_tab")
    assert live["due_day"] is None
    at(state, "cadenza_bar", 18)
    effects.apply_effect(state, {"type": "gold", "delta": 14 - state.stats.gold})
    assert state.stats.gold == 14 and not threads.can_discharge(state, live)
    effects.apply_effect(state, {"type": "gold", "delta": 1})
    assert threads.can_discharge(state, live)
    at(state, "cadenza_bar", 8)
    assert not threads.can_discharge(state, live)  # asleep behind the bar
    at(state, "cadenza_bar", 18)
    standing = store(state).get("standing")
    out = threads.discharge(state, live["id"])
    assert out["ok"] and state.stats.gold == 0
    assert store(state).get("standing") - standing == 4


def test_every_thread_hooks_money_arrives_at_its_authored_value(long_con) -> None:
    from engine.game import threads

    raw = yaml.safe_load((STORY / "data/rules/threads.yaml").read_text(encoding="utf-8"))
    assert set(raw["templates"]) == set(TEMPLATES)
    for template_id, body in raw["templates"].items():
        offer = threads.offer(long_con, template_id)
        assert offer is not None, template_id
        assert not offer.adjustments, (template_id, offer.adjustments)
        for hook in ("on_seal", "on_discharge", "on_break"):
            want = [e for e in body.get(hook) or [] if e.get("type") == "gold"]
            got = [e for e in getattr(offer, hook) if e.get("type") == "gold"]
            assert [e["delta"] for e in got] == [e["delta"] for e in want], (template_id, hook)
            assert not [e for e in body.get(hook) or [] if e.get("type") == "stat"], (template_id, hook)


@pytest.mark.parametrize("template,writes", [
    ("the_retainer", {"standing": -6}),
    ("sarns_marker", {"heat": 15, "the_frame": 1}),
])
def test_the_retainer_and_the_marker_break_on_their_due_days(long_con, template, writes) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import clocks, effects, threads
    from engine.game.engine import GameEngine

    state = long_con
    live = _seal(state, template)
    due = int(live["due_day"])
    read = {name: (clocks.value_of(state, name) if name == "the_frame" else effects._store(state).get(name))
            for name in writes}
    engine = GameEngine(state)
    while state.world_day <= due:
        assert threads.get(state, live["id"])["status"] == threads.STATUS_ACTIVE
        (receipt,) = execute_intent({"action": "rest", "target": "rest_short"}, engine)
        assert receipt["success"] and not receipt.get("refused"), receipt
    assert threads.get(state, live["id"])["status"] == threads.STATUS_BROKEN
    for name, delta in writes.items():
        now = clocks.value_of(state, name) if name == "the_frame" else effects._store(state).get(name)
        assert now - read[name] == delta, (template, name)


def test_the_lamp_is_on_pells_counter(long_con) -> None:
    from engine.game import inventory, trade
    from engine.game.clock import advance_time, hours_until

    state = long_con
    advance_time(state, hours_until(state, 18))
    state.location_id = "harbour_road"
    listed = {row["item_id"]: row for row in trade.browse(state, "npc_pell")["sells"]}
    assert "hand_lamp" in listed
    quote = trade.quote(state, "npc_pell", "hand_lamp")
    assert quote["ok"] and quote["unit_price"] == 8, quote
    assert inventory.name_of("hand_lamp") == "A Hand Lamp"
    assert inventory.name_of("the_dry_coat") == "A Dry Coat"
    # Pell names no buying price for either (Plan decision 12): the coat is evidence (value 0, never sold),
    # and the lamp goes back only at his spread, under what he asked for it.
    economy = yaml.safe_load((STORY / "data/economy.yaml").read_text(encoding="utf-8"))
    assert not {"hand_lamp", "the_dry_coat"} & set(economy["npc_pell"]["buys"])
    assert not trade.quote(state, "npc_pell", "the_dry_coat", trade.SELL).get("ok")
    back = trade.quote(state, "npc_pell", "hand_lamp", trade.SELL)
    assert back["unit_price"] < 8, back


def test_v1_reports_nothing_for_the_long_con() -> None:
    from engine.games import registry, validation

    issues = validation.validate_story(registry.get(SLUG))
    bad = [i for i in issues if i.code in (validation.BOUND_DROPPED, validation.BOUND_CLAMPED)]
    assert not bad, bad


# ---------------------------------------------------------------------------
# T5: Acts I-II carried by cards, the Hillcrest gates (spec §3.4, §4.4, §4.5, §4.6)
# ---------------------------------------------------------------------------

CASE = "the_dead_man_photographed"

#: The one deck whose id is not its card's id in lower case (spec §4.4): `the_interview` keeps its id for
#: `TI_01_the_small_room`, because the clock's `forces_scene` and every recording name it.
ID_EXCEPTIONS = {"the_interview"}


def _decks() -> dict[str, dict]:
    return {p.stem: yaml.safe_load(p.read_text(encoding="utf-8")) for p in sorted(SCENES.glob("*.yaml"))}


def _clauses(node) -> list:
    """Every clause dict in a condition, flattened through all/any/none."""
    out = []
    if isinstance(node, dict):
        out.append(node)
        for key in ("all", "any", "none"):
            for child in node.get(key) or []:
                out.extend(_clauses(child))
    return out


def test_every_deck_holds_one_card_whose_deck_when_is_its_whole_condition() -> None:
    decks = _decks()
    assert {"o1_the_retainer", "l1_the_morgue", "c1_who_dresses_a_man", "h1_pells_price", "h2_over_sarns_shoulder",
            "s1_sarns_table", "d2_the_hyphen", "d3_the_report", "c2_an_alibi", "r1_the_third_drawer",
            "d1_the_cold_room", *INTERVIEW_DECKS, *DOORS} <= set(decks)
    assert len(decks) == 22, sorted(decks)                              # spec §4.4: 22 decks, 22 cards
    for deck_id, deck in decks.items():
        assert deck["id"] == deck_id and deck.get("draw") == 1, deck_id
        (card,) = deck["cards"]
        if deck_id not in ID_EXCEPTIONS:
            assert card["id"].lower() == deck_id, (deck_id, card["id"])
        assert "when" not in card and card.get("required") is True, deck_id
        assert deck.get("when"), deck_id


#: Deck id -> the person its card is made by (spec §3.3, §4.3, §4.4), the four doors included; a deck keyed to a
#: person reads `npc_here` for exactly that person, and no other deck reads one.
PERSON_DECKS: dict[str, str] = {
    "o1_the_retainer": "npc_delphine", "l1_the_morgue": "npc_farrow", "c1_who_dresses_a_man": "npc_sonia",
    "h1_pells_price": "npc_pell", "h2_over_sarns_shoulder": "npc_sarn", "s1_sarns_table": "npc_sarn",
    "d2_the_hyphen": "npc_delphine", "d3_the_report": "npc_delphine", "c2_an_alibi": "npc_sonia",
    "r1_the_third_drawer": "npc_ruse",
    "x1_a_public_corridor": "npc_ruse", "x2_the_fourth_page": "npc_farrow", "x3_sarns_arithmetic": "npc_sarn",
    "x4_the_second_envelope": "npc_delphine",
}


def test_every_deck_naming_a_person_reads_npc_here() -> None:
    people = set(yaml.safe_load((STORY / "data/world/npc_schedules.yaml").read_text(encoding="utf-8"))["npcs"])
    assert set(PERSON_DECKS.values()) <= people
    for deck_id, deck in _decks().items():
        here = {c["npc_here"] for c in _clauses(deck.get("when")) if "npc_here" in c}
        assert here == ({PERSON_DECKS[deck_id]} if deck_id in PERSON_DECKS else set()), (deck_id, here)


def _force_checks(monkeypatch, success: bool = True) -> None:
    """Every card's skill check passes (or fails) with no die cast: no boon, no complication, so a beat's own
    price is all that moves."""
    from engine.game import checks

    def resolved(_state, skill, difficulty="standard", **_kw):
        return _forced(skill, difficulty, success)
    monkeypatch.setattr(checks, "resolve", resolved)


def _forced(skill: str, difficulty: str, success: bool):
    """A forced check result, with the `to_dict` a road scene's receipt reads."""
    from types import SimpleNamespace

    row = dict(skill=skill, difficulty=difficulty, dc=12, total=30 if success else 0,
               margin=18 if success else -12, degree="success" if success else "failure",
               summary="forced", success=success)
    return SimpleNamespace(**row, to_dict=lambda: dict(row))


def _to_the_harbour(answers: dict[str, str]):
    """A card-only walk from a new game to the harbour at 16:00 on day 2, the first two stages carried by `L1`
    `trade_for_it` and `C1` `make_her_laugh` (the caller forces the roll), the retainer taken at once (choice
    (c)'s staying deals `O1` at 15:00), the night at the office. Day 1's route cannot reach Pell's hours before
    the cot (Revision 1, M4), so the harbour is day 2's."""
    from tests.long_con_walks import Run

    run = Run(seed=7, answers={"O1_the_retainer": "take_her_money", "L1_the_morgue": "trade_for_it",
                               "C1_who_dresses_a_man": "make_her_laugh", **answers})
    assert (run.state.world_day, run.state.world_hour) == (1, 15)
    assert run.settle() == ["O1_the_retainer"]
    assert run.stage() == 0
    run.go("the_ledger_offices")
    assert "L1_the_morgue" in run.dealt and run.stage() == 1
    run.go("the_office")
    run.go("cadenza_bar")
    assert "C1_who_dresses_a_man" in run.dealt and run.stage() == 2
    run.go("the_office")
    run.rest("sleep_bed")
    while not (run.state.world_day == 2 and run.state.world_hour == 13):
        run.rest()
    run.go("cadenza_bar")
    run.go("harbour_road")
    assert (run.state.world_day, run.state.world_hour) == (2, 16)
    return run


def test_the_walker_answers_not_yet_by_default(monkeypatch, long_con) -> None:
    """Revision 1, I3: at the harbour at 16:00 with only `H1` scripted, `H2` (Sarn there 16-19) is dealt and
    declined, `the_harbour` stays open, and at 18:00 Pell's `H1` is dealt."""
    from tests.long_con_walks import no_narrator

    no_narrator(monkeypatch)
    _force_checks(monkeypatch)
    run = _to_the_harbour({"H1_pells_price": "pay_him"})
    assert ("H2_over_sarns_shoulder", "not_yet") in run.answered
    assert "H1_pells_price" not in run.dealt
    assert run.stage() == 2
    run.wait_for("H1_pells_price")
    assert run.state.world_hour == 18 and run.waits == [("H1_pells_price", 2)]
    assert ("H1_pells_price", "pay_him") in run.answered and run.stage() == 3


def test_the_first_three_stages_are_carried_by_cards(monkeypatch, long_con) -> None:
    """No narrator: `O1`, `L1`, `C1` and `H1` carry `check_the_morgue`, `ask_the_bar` and `the_harbour`, each
    meter price arriving on its beat (the harbour's standing -4 is the stage's own hook, the `H1` ruling)."""
    from tests.long_con_walks import no_narrator

    no_narrator(monkeypatch)
    _force_checks(monkeypatch)
    run = _to_the_harbour({"H1_pells_price": "pay_him"})
    assert run.moved("O1_the_retainer", "gold") == 50
    assert run.moved("L1_the_morgue", "heat") == 4 and run.moved("L1_the_morgue", "standing") == 0
    assert run.moved("C1_who_dresses_a_man", "heat") == 6 and run.moved("C1_who_dresses_a_man", "standing") == 0
    assert run.state.flags.get("nf_took_the_case")
    standing = run.value("standing")
    run.wait_for("H1_pells_price")
    assert run.moved("H1_pells_price", "gold") == -15 and run.moved("H1_pells_price", "heat") == 6
    assert run.moved("H1_pells_price", "standing") == 0
    assert run.value("standing") - standing == -4                     # the_harbour's on_complete
    assert any(i.id == "weighbridge_carbon" for i in run.state.inventory)
    assert run.stage() == 3 and not run.empty_deals
    assert (run.value("heat"), run.value("standing")) == (26, 41)

    quest = yaml.safe_load((STORY / "data/quests/the_case" / f"{CASE}.yaml").read_text(encoding="utf-8"))
    stages = {s["id"]: s for s in quest["stages"]}
    for sid in ("check_the_morgue", "ask_the_bar", "the_harbour"):
        assert not stages[sid].get("narrative_flags"), sid
    assert "on_complete" not in stages["check_the_morgue"] and "on_complete" not in stages["ask_the_bar"]
    assert stages["the_harbour"]["on_complete"]["effects"] == [
        {"type": "value", "name": "standing", "delta": -4, "why": "the harbour talks, and it talks about you"}]


EXPECTED = "The gates up here open for cars, not for men on foot, and nobody at the top of the hill is expecting you."


def test_the_hillcrest_roads_refuse_until_the_case_is_taken(monkeypatch, long_con) -> None:
    import copy

    from engine.game.engine import GameEngine
    from tests.long_con_walks import Run, no_narrator

    no_narrator(monkeypatch)

    def closed(state) -> bool:
        """Both roads into Hillcrest agree: absent from the travel intent and refused by `move_to` with the
        `expected` sentence, or offered and walked."""
        answers = set()
        for here in ("club_mirado", "harbour_road"):
            probe = copy.deepcopy(state)
            probe.location_id = here
            offered = "hillcrest" in Run(state=probe).roads()
            result = GameEngine(probe).move_to("hillcrest")
            if offered:
                assert result.success, (here, result)
            else:
                assert not result.success and result.message == EXPECTED, (here, result)
            answers.add(not offered)
        (shut,) = answers
        return shut

    def returns_open(state) -> None:
        probe = copy.deepcopy(state)
        probe.location_id = "hillcrest"
        assert {"club_mirado", "harbour_road"} <= set(Run(state=probe).roads())

    declined = Run(seed=7)
    assert declined.settle() == ["O1_the_retainer"] and declined.answered == [("O1_the_retainer", "not_yet")]
    assert closed(declined.state)
    returns_open(declined.state)
    declined.go("cadenza_bar")
    declined.until({"all": [{"min_day": 2}, {"hour_between": [14, 15]}]}, max_hours=30)
    declined.answer("O1_the_retainer", "take_her_money")
    declined.go("the_office")                                          # 15:00, Delphine in the chair again
    assert declined.answered[-1] == ("O1_the_retainer", "take_her_money")
    assert not closed(declined.state)
    returns_open(declined.state)

    taken = Run(seed=7, answers={"O1_the_retainer": "take_her_money"})
    taken.settle()
    assert taken.state.flags.get("nf_took_the_case") and not closed(taken.state)


def _to_stage(state, index: int) -> None:
    """The case's stages carried to ``index`` by their flags where each stands (a gate test, not a walk)."""
    from engine.game import effects
    from engine.game.quests import QuestEngine

    steps = [("the_ledger_offices", "nf_read_the_obituary"), ("cadenza_bar", "nf_sonia_named_the_tailor"),
             ("harbour_road", "nf_saw_the_manifest")]
    here = state.location_id
    for place, flag in steps[:index]:
        state.location_id = place
        effects.apply_effect(state, {"type": "flag", "flag": flag})
        QuestEngine.evaluate(state)
    state.location_id = here
    from tests.long_con_walks import Run

    assert Run(state=state).stage() == index


def _come_to(state, place: str, hour: int) -> str:
    """The next ``hour`` (today's or tomorrow's) at ``place``; the card dealt there, or "". A gate test: it
    skips the roads on purpose (the place is set, then the quest pass and the deal run, a turn's order), so
    the hours land on the person's and no road scene opens; the walks in `tests/long_con_walks.py` walk them."""
    from engine.content import director
    from engine.game.clock import advance_time, hours_until

    from engine.game.quests import QuestEngine

    advance_time(state, hours_until(state, hour) or 24)
    state.location_id = place
    QuestEngine.evaluate(state)
    director.ensure_scene(state)
    return director.current_card(state).id if director.active(state) else ""


def _walk_out(state, away: str) -> None:
    """Out of the card's place to ``away``, the quest pass and the deal run there (so a repeatable deck sees
    its `when:` fall and re-arms). A gate test: it skips the roads on purpose, as `_come_to` does."""
    from engine.content import director
    from engine.game.quests import QuestEngine

    QuestEngine.evaluate(state)
    state.location_id = away
    director.ensure_scene(state)
    assert not director.active(state), director.current_card(state).id


NOT_YET_CASES = {
    # card: (place, hour, away, the beat that answers it, setup)
    "O1_the_retainer": ("the_office", 15, "precinct_steps", "take_her_money", ()),
    "H1_pells_price": ("harbour_road", 21, "precinct_steps", "pay_him", ("stage2", "gold15")),
    "H2_over_sarns_shoulder": ("harbour_road", 16, "precinct_steps", "read_it_over_his_shoulder", ("stage2",)),
    "S1_sarns_table": ("club_mirado", 21, "precinct_steps", "take_his_money", ("manifest",)),
    "D2_the_hyphen": ("club_mirado", 18, "precinct_steps", "ask_about_the_hyphen", ("obituary", "retainer")),
    "D3_the_report": ("the_office", 15, "precinct_steps", "tell_her", ("retainer", "manifest")),
    "C2_an_alibi": ("cadenza_bar", 18, "precinct_steps", "ask_her_to_remember", ("frame2",)),
    "R1_the_third_drawer": ("precinct_steps", 10, "the_office", "ask_for_the_file", ("obituary", "standing50")),
}


def _setup(state, keys) -> None:
    from engine.game import effects

    for key in keys:
        if key == "stage2":
            _to_stage(state, 2)
        elif key == "manifest":
            effects.apply_effect(state, {"type": "flag", "flag": "nf_saw_the_manifest"})
        elif key == "obituary":
            effects.apply_effect(state, {"type": "flag", "flag": "nf_read_the_obituary"})
        elif key == "retainer":
            _seal(state, "the_retainer")
        elif key == "frame2":
            effects.apply_effect(state, {"type": "value", "name": "the_frame", "delta": 2})
        elif key == "gold15":
            effects.apply_effect(state, {"type": "gold", "delta": 15})
        elif key == "standing50":
            effects.apply_effect(state, {"type": "value", "name": "standing", "delta": 5})


@pytest.mark.parametrize("card_id", sorted(NOT_YET_CASES))
def test_not_yet_re_deals_after_a_walk_out(monkeypatch, long_con, card_id) -> None:
    """Spec §12.2, revision C2: a `not_yet` keeps the card; walked out and back at the person's hour it is
    dealt again; answered, walked out and back, it is not."""
    from engine.content import director

    _force_checks(monkeypatch)
    state = long_con
    place, hour, away, beat, setup = NOT_YET_CASES[card_id]
    _setup(state, setup)
    assert _come_to(state, place, hour) == card_id
    assert director.resolve(state, chosen="not_yet")["ok"]
    director.ensure_scene(state)
    assert not director.active(state)                                   # staying deals it no second time
    _walk_out(state, away)
    assert _come_to(state, place, hour) == card_id
    assert director.resolve(state, chosen=beat)["ok"]
    _walk_out(state, away)
    assert _come_to(state, place, hour) != card_id


@pytest.mark.parametrize("end", ["settled", "broken"])
def test_a_settled_or_broken_retainer_never_re_deals_o1(long_con, end) -> None:
    from engine.content import director
    from engine.game import effects, threads
    from engine.game.clock import advance_time

    state = long_con
    live = _seal(state, "the_retainer")
    if end == "settled":
        effects.apply_effect(state, {"type": "flag", "flag": "nf_saw_the_manifest"})
        assert threads.discharge(state, live["id"])["ok"]
        assert threads.get(state, live["id"])["status"] == threads.STATUS_DISCHARGED
    else:
        while threads.get(state, live["id"])["status"] == threads.STATUS_ACTIVE:
            advance_time(state, 24.0)
        assert threads.get(state, live["id"])["status"] == threads.STATUS_BROKEN
    _walk_out(state, "precinct_steps")
    for place, hour in (("the_office", 15), ("club_mirado", 18)):
        dealt = _come_to(state, place, hour)
        assert dealt != "O1_the_retainer", (place, dealt)
        while director.active(state):
            director.resolve(state, chosen="not_yet")
        _walk_out(state, "precinct_steps")


def test_d2_deals_at_mirado_without_the_retainer(monkeypatch, long_con) -> None:
    """Revision 1, I1: the hyphen does not wait on the retainer; Delphine is at Club Mirado 17-20."""
    from tests.long_con_walks import Run, no_narrator

    no_narrator(monkeypatch)
    _force_checks(monkeypatch)
    run = Run(seed=7, answers={"L1_the_morgue": "trade_for_it", "C1_who_dresses_a_man": "make_her_laugh"})
    run.settle()
    assert run.answered == [("O1_the_retainer", "not_yet")]
    run.go("the_ledger_offices")
    run.go("the_office")
    run.go("cadenza_bar")
    run.go("club_mirado")
    assert 17 <= run.state.world_hour <= 20
    assert not [t for t in run.state.threads if t.get("template") == "the_retainer"]
    assert "D2_the_hyphen" in run.dealt[run.arrived:]


def test_d3_and_the_books_settle_are_the_same_settlement(long_con) -> None:
    """`D3`'s `tell_her` and the book's Settle (`discharge`, `overlay=True`) are one settlement."""
    import copy

    from engine.agents.tool_dispatcher import execute_intent
    from engine.content import director
    from engine.game import effects, threads
    from engine.game.engine import GameEngine

    state = long_con
    live = _seal(state, "the_retainer")
    effects.apply_effect(state, {"type": "flag", "flag": "nf_saw_the_manifest"})
    card, book = copy.deepcopy(state), copy.deepcopy(state)
    gold = state.stats.gold

    director.ensure_scene(card)
    assert director.current_card(card).id == "D3_the_report"
    assert director.resolve(card, chosen="tell_her")["ok"]
    (receipt,) = execute_intent({"action": "discharge", "target": live["id"]}, GameEngine(book), overlay=True)
    assert receipt.get("success"), receipt

    for s in (card, book):
        assert s.flags.get("reported_to_her") and s.stats.gold - gold == 50
        assert threads.get(s, live["id"])["status"] == threads.STATUS_DISCHARGED

    def comparable(s) -> dict:
        out = s.to_save_dict()
        for key in ("scene", "journal"):
            out.pop(key, None)
        out["rng_counters"] = {k: v for k, v in (out.get("rng_counters") or {}).items() if k != "deck"}
        out["flags"] = {k: v for k, v in out.get("flags", {}).items()
                        if not k.startswith(("deck_played_", "scene_played_"))}
        return out

    a, b = comparable(card), comparable(book)
    # The one word that differs: the thread's history names a card's discharge "kept" and the book's Settle
    # "paid" (engine/game/threads.py's own words for the two callers); the record is otherwise one.
    (ka,), (kb,) = a["threads"], b["threads"]
    assert [h["detail"] for h in ka["history"]] == ["by word", "kept"]
    assert [h["detail"] for h in kb["history"]] == ["by word", "paid"]
    for thread in (ka, kb):
        thread["history"][-1].pop("detail")
    assert a == b


# ---------------------------------------------------------------------------
# T6: the cold room, the frame and the interview (spec §3.4, §4.4, §5.4, §5.7)
# ---------------------------------------------------------------------------

#: The interview's five decks (spec §4.4, Act III): the parked car, the answer, the statement, the open door
#: and the second car.
INTERVIEW_DECKS = ("the_interview", "ti_02_what_you_give_him", "ti_03_the_statement", "ti_04_he_lets_you_out",
                   "ar1_the_car_is_parked")
INTERVIEW_CARDS = ("TI_01_the_small_room", "TI_02_what_you_give_him", "TI_03_the_statement",
                   "TI_04_he_lets_you_out", "AR1_the_car_is_parked")

LIGHT = "Down there you take a light or you do not go down."


def _frame(state) -> float:
    from engine.game import clocks

    return float(clocks.value_of(state, "the_frame"))


def _give(state, **row) -> dict:
    from engine.game import effects

    receipt = effects.apply_effect(state, row)
    assert receipt.get("ok", True), (row, receipt)
    return receipt


def _rest(state) -> None:
    """Two hours where the detective stands, through the rest verb (`advance_time`, so the frame's rules and
    beats are asked)."""
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game.engine import GameEngine

    (receipt,) = execute_intent({"action": "rest", "target": "rest_short"}, GameEngine(state))
    assert receipt["success"] and not receipt.get("refused"), receipt


def _deal(state) -> dict:
    """The turn's deal (`ensure_scene`): its receipt, or {} when nothing was dealt."""
    from engine.content import director

    receipts = director.ensure_scene(state)
    return receipts[0]["result"] if receipts else {}


def _current(state) -> str:
    from engine.content import director

    return director.current_card(state).id if director.active(state) else ""


def _force_card_checks(monkeypatch, plan: dict[str, list[bool]]) -> dict[str, list[bool]]:
    """A card's skill check (the deck's gate, `deck._resolve_gate`) takes its outcome from ``plan[skill]`` in
    order, then passes; every other check (a road scene's) passes with no die cast (a plain test). Returns the
    queues: the caller asserts them drained, so a renamed or wrapped `_resolve_gate` cannot pass every card
    check silently."""
    import sys

    from engine.game import checks

    queues = {k: list(v) for k, v in plan.items()}

    def resolved(_state, skill, difficulty="standard", **_kw):
        success = True
        if sys._getframe(1).f_code.co_name == "_resolve_gate" and queues.get(skill):
            success = queues[skill].pop(0)
        return _forced(skill, difficulty, success)
    monkeypatch.setattr(checks, "resolve", resolved)
    return queues


def test_the_cold_room_is_carried_by_its_card(monkeypatch, long_con) -> None:
    """T5's walk on to the lamp: the drying room's road refuses without it (the `light` sentence; absent from
    travel, refused by `move_to`), Pell sells it, `D1` is dealt in the room and closes the case, which locks
    nothing (since v0.29.0 T7 the endings are locked at their doors)."""
    import copy

    from engine.game import endings
    from engine.game.engine import GameEngine
    from tests.long_con_walks import no_narrator

    no_narrator(monkeypatch)
    _force_checks(monkeypatch)
    run = _to_the_harbour({"H1_pells_price": "pay_him"})
    run.wait_for("H1_pells_price")
    assert run.stage() == 3

    assert "the_drying_room" not in run.roads()
    probe = copy.deepcopy(run.state)
    refused = GameEngine(probe).move_to("the_drying_room")
    assert not refused.success and refused.message == LIGHT, refused
    assert probe.location_id == "harbour_road"

    run.buy("npc_pell", "hand_lamp")
    assert "the_drying_room" in run.roads()
    run.go("the_drying_room")
    assert "D1_the_cold_room" in run.dealt[run.arrived:]                # a sequence: `take_a_light_down`
    assert run.moved("D1_the_cold_room", "heat") == 16 and run.moved("D1_the_cold_room", "standing") == -6
    assert any(i.id == "the_dry_coat" for i in run.state.inventory)
    assert run.state.flags.get("nf_opened_the_cold_room") and run.state.flags.get("the_case_closed")
    assert run.stage() == -1 and not run.empty_deals
    assert endings.locked(run.state) == endings.NONE_ID

    quest = yaml.safe_load((STORY / "data/quests/the_case" / f"{CASE}.yaml").read_text(encoding="utf-8"))
    cold = next(s for s in quest["stages"] if s["id"] == "the_cold_room")
    assert not cold.get("narrative_flags") and "on_complete" not in cold


def _unlucky_walk(monkeypatch, answers=None, *, h2_fails: int = 1, plan=None):
    """The unlucky route (spec §4.6, Revision 1 C1), card-only from a new game of seed 7: the retainer taken,
    `L1` failed then passed, `C1` failed then passed, `H2` failed ``h2_fails`` times (a day each, the frame +1
    each) then passed, and the report to Delphine at Club Mirado (`D3`, the next evening). Returns the run at
    Club Mirado just after the report, and the forced-check queues (each card check's outcome from ``plan``,
    then a pass)."""
    from tests.long_con_walks import Run, no_narrator

    no_narrator(monkeypatch)
    queues = _force_card_checks(monkeypatch, {"lore": [False], "persuasion": [False],
                                              "stealth": [False] * h2_fails, **(plan or {})})
    run = Run(seed=7, answers={"O1_the_retainer": "take_her_money", "L1_the_morgue": "read_it_yourself",
                               "C1_who_dresses_a_man": "make_her_laugh",
                               "H2_over_sarns_shoulder": "read_it_over_his_shoulder", "D3_the_report": "tell_her",
                               **(answers or {})})
    assert run.settle() == ["O1_the_retainer"]
    run.go("the_ledger_offices")                                        # 16:00: L1 failed
    assert run.stage() == 0
    run.go("the_office")
    run.go("the_ledger_offices")                                        # 18:00: L1 passed
    assert run.stage() == 1
    run.go("the_office")
    run.go("cadenza_bar")                                               # 20:00: C1 failed
    assert run.stage() == 1
    run.go("the_office")
    run.go("cadenza_bar")                                               # 22:00: C1 passed
    assert run.stage() == 2
    for day in range(2, 3 + h2_fails):
        run.go("the_office")
        run.rest("sleep_bed")
        while not (run.state.world_day == day and run.state.world_hour == 13):
            run.rest()
        run.go("cadenza_bar")
        run.go("harbour_road")                                          # 16:00: H2
        assert run.answered[-1] == ("H2_over_sarns_shoulder", "read_it_over_his_shoulder")
        if day < 2 + h2_fails:                                          # failed: the frame +1, the stage waits
            assert run.stage() == 2 and run.moved("H2_over_sarns_shoulder", "the_frame") == 1
            assert _frame(run.state) == day - 1
    assert run.stage() == 3
    run.go("club_mirado")                                               # 18:00: the report
    assert ("D3_the_report", "tell_her") in run.answered and run.state.flags.get("reported_to_her")
    return run, queues


def test_the_frame_fills_from_play_and_forces_the_interview(monkeypatch, long_con) -> None:
    """Spec §10.0's frame row (Revision 1, C1): the unlucky route plus the report fills the frame to 4 -- a
    failed `H2` +1, the report +1 (`frame_from_her_brother`; `frame_half` at 2), the cold room +1 and the heat
    +1 (46 -> 62 on `D1`) -- and on that turn the interview is forced and `TI_01` dealt; nothing resets it."""
    from engine.game import clocks

    run, queues = _unlucky_walk(monkeypatch)
    assert run.value("heat") == 46
    run.go("harbour_road")                                              # 20:00: frame_from_her_brother
    assert _frame(run.state) == 2 and run.state.flags.get("being_looked_at")
    run.buy("npc_pell", "hand_lamp")
    run.go("the_drying_room")                                           # D1
    assert run.value("heat") == 62 and _frame(run.state) == 2
    run._intent({"action": "rest", "target": "rest_short"})             # the next hours spent
    assert _frame(run.state) == 4
    assert "the_interview" in clocks.forced_scenes(run.state)
    assert run.turn() == ["TI_01_the_small_room"]
    assert _frame(run.state) == 4                                       # frame_full resets nothing
    assert not any(queues.values()), queues                             # every forced failure was a card's


def test_the_interview_is_not_dealt_at_two_or_three(long_con) -> None:
    """Revision 1, C1: the interview keys on `clock_beat_frame_full`, not on `being_looked_at` (written at
    2). With the frame at 2 and at 3 no interview deck's `when:` holds and the deal gives none of them."""
    from engine.content import deck
    from engine.game.clock import advance_time
    from engine.game.quests import evaluate_condition

    state = long_con
    state.location_id = "precinct_steps"
    for frame in (2, 3):
        _give(state, type="value", name="the_frame", delta=frame - _frame(state))
        advance_time(state, 1.0)
        assert _frame(state) == frame
        assert state.flags.get("being_looked_at") and not state.flags.get("clock_beat_frame_full")
        for deck_id in INTERVIEW_DECKS:
            assert not evaluate_condition(state, deck.load_deck(deck_id).when), (frame, deck_id)
        _deal(state)
        assert _current(state) not in INTERVIEW_CARDS, (frame, _current(state))


def test_a_beats_direct_fill_forces_at_the_next_hour_spent(monkeypatch, long_con) -> None:
    """Spec §5.4 (Revision 1, I3): a frame filled by a beat's direct writer (`H2` failed, 3 -> 4) fires
    `frame_full` at the next action that spends hours: not on the card's own turn, not on a talk turn."""
    import json

    from engine.game import clocks
    from engine.scenes.default_state import SessionStore, run_turn

    _force_checks(monkeypatch, success=False)
    state = long_con
    _to_stage(state, 2)
    _give(state, type="value", name="the_frame", delta=3)
    assert _come_to(state, "harbour_road", 16) == "H2_over_sarns_shoulder"
    assert _frame(state) == 3
    from engine.content import director

    assert director.resolve(state, chosen="read_it_over_his_shoulder")["ok"]
    assert _frame(state) == 4 and not state.flags.get("clock_beat_frame_full")
    _deal(state)
    assert _current(state) not in INTERVIEW_CARDS                       # the card's own turn

    session = SessionStore().create(seed=7, llm_fn=lambda m, **k: json.dumps(
        {"narration": "The trucks turn at the weighbridge and the rain keeps coming off the water. " * 3,
         "choices": [{"id": "a", "text": "Go on"}]}))
    session.engine.state = state
    run_turn(session, "The player chooses: Go on")                      # a talk turn: no hours
    state = session.engine.state
    assert not state.flags.get("clock_beat_frame_full") and _current(state) not in INTERVIEW_CARDS
    assert "the_interview" not in clocks.forced_scenes(state)

    _rest(state)
    assert state.flags.get("clock_beat_frame_full") and _frame(state) == 4
    assert _deal(state).get("source") == "forced"
    assert _current(state) == "TI_01_the_small_room"


def _at_ti_02(seed: int, setup=()):
    """A new game of ``seed`` at the precinct, the frame filled by apply_effect and the interview played to
    `TI_02` (dealt, not answered); ``setup`` then writes what a beat's `when:` reads."""
    from engine.content import director
    from engine.game import procgen
    from engine.game.clock import advance_time

    state = procgen.new_game_state(player_name="Ash", seed=seed)
    state.location_id = "precinct_steps"
    _give(state, type="value", name="the_frame", delta=4)
    advance_time(state, 1.0)                                            # frame_half, frame_full
    _deal(state)
    assert _current(state) == "TI_01_the_small_room"
    assert director.resolve(state)["ok"]
    assert state.flags.get("ti_small_room_done") and not director.active(state)
    _deal(state)
    assert _current(state) == "TI_02_what_you_give_him"
    offered = {o["id"] for o in director.options(state)}
    assert "TI_02_where_you_were" not in offered and "TI_02_the_coat" not in offered
    assert "TI_02_her_name" not in offered
    for key in setup:
        if key == "hyphen":
            _give(state, type="flag", flag="nf_hyphen_named")
        elif key == "hot":
            _give(state, type="value", name="heat", delta=61 - _give_read(state, "heat"))
        elif key == "coat":
            _give(state, type="item", item_id="the_dry_coat", name="A Dry Coat", qty=1)
        elif key == "cold_room":
            _give(state, type="flag", flag="nf_opened_the_cold_room")
    return state


def _give_read(state, name: str) -> float:
    from engine.game import effects

    return float(effects._store(state).get(name))


def _chance_seed(build, want: bool, chance: float):
    """Seed search (never a patched roll): the first seed 1-40 whose next `beat` draw passes (or fails) a
    gate of ``chance``, built by ``build(seed)``."""
    from engine.game.rng import peek_rng

    for seed in range(1, 41):
        state = build(seed)
        if (peek_rng(state, "beat", offset=1).random() < chance) == want:
            return state
    pytest.fail(f"no seed 1-40 {'passes' if want else 'fails'} a {chance} gate")


TI_02_CASES = {
    # (beat, outcome): (setup, frame moved, heat moved, standing moved, flags set)
    ("TI_02_the_photograph", "pass"): ((), -1, -8, 0, ("nf_showed_ruse_the_photograph",)),
    ("TI_02_the_photograph", "fail"): ((), 0, 0, -5, ("nf_showed_ruse_the_photograph",)),
    ("TI_02_her_name", "pass"): (("hyphen",), -1, 0, 6, ("nf_named_the_sister",)),
    ("TI_02_her_name", "fail"): (("hyphen", "hot"), 0, 15, 0, ()),
    ("TI_02_nothing", "pass"): ((), -1, 0, 2, ()),
    ("TI_02_nothing", "fail"): ((), 0, 6, 0, ()),
    ("TI_02_the_coat", "only"): (("coat",), -2, 0, 0, ()),
    ("TI_02_where_you_were", "only"): (("cold_room",), 0, -6, 0, ()),
}


@pytest.mark.parametrize("beat,outcome", sorted(TI_02_CASES), ids=["-".join(k) for k in sorted(TI_02_CASES)])
def test_each_ti_02_beat_moves_the_frame_as_written(monkeypatch, beat, outcome) -> None:
    from engine.content import director
    from engine.games import registry

    setup, frame, heat, standing, flags = TI_02_CASES[(beat, outcome)]
    registry.activate(SLUG)
    try:
        if beat == "TI_02_the_photograph":
            state = _chance_seed(lambda s: _at_ti_02(s, setup), outcome == "pass", 0.5)
        else:
            _force_checks(monkeypatch, success=outcome != "fail")
            state = _at_ti_02(7, setup)
        offered = {o["id"] for o in director.options(state)}
        assert beat in offered, offered
        assert ("TI_02_where_you_were" in offered) == ("cold_room" in setup)
        assert ("TI_02_the_coat" in offered) == ("coat" in setup)
        before = (_frame(state), _give_read(state, "heat"), _give_read(state, "standing"))
        assert director.resolve(state, chosen=beat)["ok"]
        after = (_frame(state), _give_read(state, "heat"), _give_read(state, "standing"))
        assert tuple(b - a for a, b in zip(before, after)) == (frame, heat, standing), (beat, outcome)
        assert state.flags.get("ti_answered")
        for flag in flags:
            assert state.flags.get(flag), flag
        if beat == "TI_02_the_coat":
            assert not any(i.id == "the_dry_coat" for i in state.inventory)
    finally:
        registry.deactivate()


def test_ti_04_lets_a_pre_cold_room_full_frame_out(monkeypatch, long_con) -> None:
    """Spec §4.2's pre-cold-room case under T7's gate (frame >= 4 and `inside`): the frame filled by the heat
    and standing rules and the report, no cold room; `TI_02` answered by a beat that moves nothing, then
    `TI_04` (never `TI_03`): the frame 3, `ruse_let_you_walk`."""
    from engine.content import director
    from engine.game.clock import advance_time

    _force_checks(monkeypatch, success=False)
    state = long_con
    state.location_id = "precinct_steps"
    _give(state, type="value", name="heat", delta=65)
    _give(state, type="value", name="standing", delta=-25)
    _give(state, type="flag", flag="reported_to_her")
    advance_time(state, 1.0)
    assert _frame(state) == 4 and not state.flags.get("nf_opened_the_cold_room")
    _deal(state)
    assert _current(state) == "TI_01_the_small_room"
    director.resolve(state)
    _deal(state)
    assert _current(state) == "TI_02_what_you_give_him"
    assert director.resolve(state, chosen="TI_02_nothing")["ok"]
    assert _frame(state) == 4
    _deal(state)
    assert _current(state) == "TI_04_he_lets_you_out"
    director.resolve(state)
    assert _frame(state) == 3 and state.flags.get("ruse_let_you_walk")
    for _ in range(4):
        _rest(state)
        _deal(state)
        assert _current(state) != "TI_03_the_statement"
        while director.active(state):
            director.resolve(state, chosen=director.options(state)[0]["id"])


def test_ti_03_deals_when_the_frame_holds(monkeypatch, long_con) -> None:
    """Door 5, through `D1` (Revision 1, I2): the unlucky route fills the frame after the cold room; the
    interview's `TI_02_where_you_were` (the drying room included) leaves it full, so `the_frame_holds` is
    eligible (`framed` and `inside`), `TI_03` is dealt, never `TI_04`, and `sign_it` locks `the_frame_holds`
    and plays its module."""
    from engine.content import director
    from engine.game import endings

    run, queues = _unlucky_walk(monkeypatch, {"TI_02_what_you_give_him": "TI_02_where_you_were"})
    run.go("harbour_road")
    run.buy("npc_pell", "hand_lamp")
    run.go("the_drying_room")                                           # D1: the case closes, nothing locks
    assert run.state.flags.get("the_case_closed") and endings.locked(run.state) == endings.NONE_ID
    run.rest()                                                          # the frame full: the interview
    assert [c for c in run.dealt if c in INTERVIEW_CARDS] == [
        "TI_01_the_small_room", "TI_02_what_you_give_him", "TI_03_the_statement"]
    assert ("TI_02_what_you_give_him", "TI_02_where_you_were") in run.answered
    assert _frame(run.state) == 4 and run.state.flags.get("nf_opened_the_cold_room")
    assert endings.locked(run.state) == "the_frame_holds"
    assert endings.module_ran(run.state) == "the_frame_holds"
    assert run.state.flags.get("ending_gallery_unlocked") and not director.active(run.state)
    assert not any(queues.values()), queues


def test_frame_full_again_forces_ar1_and_ti_03_never_follows(monkeypatch, long_con) -> None:
    """Door 6, through `D1` (Revision 1, I2, I3; the `the_frame_holds_car` shape): `H2` failed twice, the heat
    rule and the report fill the frame before the cold room; the interview's `TI_02_nothing` (nerve failed)
    leaves it full but `the_frame_holds` shut (no `inside`), so `TI_04` lets the detective out (the frame -1,
    `ruse_let_you_walk`). The frame refills and `frame_full_again` forces `AR1`, which waits for the cold room
    (its deck reads the ending's eligibility) and is dealt once `D1` opens it; `get_in` locks
    `the_frame_holds`. `TI_03` is never dealt."""
    from engine.content import director
    from engine.game import clocks, endings

    run, queues = _unlucky_walk(monkeypatch, {"TI_02_what_you_give_him": "TI_02_nothing"}, h2_fails=2,
                                plan={"nerve": [False]})
    run.go("harbour_road")                                              # the hours: the frame full
    assert [c for c in run.dealt if c in INTERVIEW_CARDS] == [
        "TI_01_the_small_room", "TI_02_what_you_give_him", "TI_04_he_lets_you_out"]
    assert run.state.flags.get("ruse_let_you_walk") and not run.state.flags.get("nf_opened_the_cold_room")
    assert endings.locked(run.state) == endings.NONE_ID
    run.buy("npc_pell", "hand_lamp")
    assert "AR1_the_car_is_parked" not in run.dealt
    at_d1 = len(run.dealt)
    run.go("the_drying_room")                                           # D1
    # Pinned (v0.29.0 T14, the parked T7 minor): on this seed `AR1` is dealt on the same visit as `D1`, after it,
    # with no rest between (the walk's step spends the hours that refill the frame).
    assert run.dealt[at_d1:] == ["D1_the_cold_room", "AR1_the_car_is_parked"], run.dealt[at_d1:]
    assert run.state.flags.get("clock_beat_frame_full_again")
    assert "D1_the_cold_room" in run.dealt[at_d1:] and "AR1_the_car_is_parked" in run.dealt[at_d1:]
    assert run.dealt.index("AR1_the_car_is_parked") > run.dealt.index("D1_the_cold_room")
    assert "ar1_the_car_is_parked" not in clocks.forced_scenes(run.state)
    assert "TI_03_the_statement" not in run.dealt
    assert endings.locked(run.state) == "the_frame_holds"
    assert endings.module_ran(run.state) == "the_frame_holds"
    assert not director.active(run.state) and not any(queues.values()), queues


def test_the_car_takes_the_carbon(long_con) -> None:
    """Spec §5.7 (Revision 1, I6): the car's scene failed with the carbon held takes the carbon, winds the
    frame +1 and heat +6. The failure found by seed search over real legs, never a patched roll."""
    import copy

    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import encounter, procgen
    from engine.game.engine import GameEngine

    for seed in range(1, 41):
        state = procgen.new_game_state(player_name="Ash", seed=seed)
        _give(state, type="item", item_id="weighbridge_carbon", name="Weighbridge Carbon", qty=1)
        _give(state, type="value", name="heat", delta=20)                 # heat 30: the car follows
        state.location_id = "cadenza_bar"
        engine = GameEngine(state)
        for _ in range(120):
            _give(state, type="stamina", delta=60 - state.stats.stamina)
            target = "harbour_road" if state.location_id == "cadenza_bar" else "cadenza_bar"
            assert engine.move_to(target).success
            if not encounter.active(state):
                continue
            assert state.encounter["id"] == "a_car_that_keeps_pace", state.encounter
            for approach in [str(a["id"]) for a in encounter.available_approaches(state)]:
                probe = copy.deepcopy(state)
                frame, heat = _frame(probe), _give_read(probe, "heat")
                (receipt,) = execute_intent({"action": "encounter", "target": approach}, GameEngine(probe))
                if receipt["result"].get("degree") != "failure":
                    continue
                assert not any(i.id == "weighbridge_carbon" for i in probe.inventory)
                assert _frame(probe) - frame == 1 and _give_read(probe, "heat") - heat == 6
                return
            break                                                       # this scene does not fail: next seed
    pytest.fail("no car scene failed on seeds 1-40")


def test_ti_04_moves_the_frame_by_a_delta_not_a_set() -> None:
    """Revision 1, I2: the bounder drops a beat's `set:` on a bounded name, so `TI_04` writes a delta."""
    from engine.content import deck
    from engine.games import registry, validation

    registry.activate(SLUG)
    try:
        (card,) = deck.load_deck("ti_04_he_lets_you_out").cards
        (beat,) = card.beats
        written = beat["gate"]["on_pass"]["effects"]
        assert {"type": "value", "name": "the_frame", "delta": -1} in [
            {k: e[k] for k in ("type", "name", "delta") if k in e} for e in written]
        assert not [e for e in written if "set" in e]
        issues = validation.validate_story(registry.get(SLUG))
        bad = [i for i in issues if i.code in (validation.BOUND_DROPPED, validation.BOUND_CLAMPED)]
        assert not bad, bad
    finally:
        registry.deactivate()


@pytest.mark.parametrize("card_id,place,hour,beat,setup", [
    ("H2_over_sarns_shoulder", "harbour_road", 16, "read_it_over_his_shoulder", ("stage2",)),
    ("D2_the_hyphen", "club_mirado", 18, "ask_about_the_hyphen", ("obituary",)),
])
def test_a_failed_h2_or_d2_winds_the_frame(monkeypatch, long_con, card_id, place, hour, beat, setup) -> None:
    """Spec §4.4, §5.4 (carried from T5's review): `H2`'s and `D2`'s failures write the frame +1 directly."""
    from engine.content import director

    _force_checks(monkeypatch, success=False)
    state = long_con
    _setup(state, setup)
    assert _come_to(state, place, hour) == card_id
    before = _frame(state)
    assert director.resolve(state, chosen=beat)["ok"]
    assert _frame(state) - before == 1


# ---------------------------------------------------------------------------
# T7: six endings at eight doors (spec §4.1-§4.3, §4.5, §4.7)
# ---------------------------------------------------------------------------

ENDINGS = ("clean_hands", "fourth_page", "sarns_arithmetic", "the_second_envelope", "the_frame_holds",
           "carrying_it")
FAIL_FORWARD = "carrying_it"

#: Spec §4.3's eight doors: deck -> (card, beat, ending).
DOORS: dict[str, tuple[str, str, str]] = {
    "x1_a_public_corridor": ("X1_a_public_corridor", "put_it_in_his_hands", "clean_hands"),
    "x2_the_fourth_page": ("X2_the_fourth_page", "give_her_the_story", "fourth_page"),
    "x3_sarns_arithmetic": ("X3_sarns_arithmetic", "sell_him_his_page", "sarns_arithmetic"),
    "x4_the_second_envelope": ("X4_the_second_envelope", "give_her_the_coat", "the_second_envelope"),
    "ti_03_the_statement": ("TI_03_the_statement", "sign_it", "the_frame_holds"),
    "ar1_the_car_is_parked": ("AR1_the_car_is_parked", "get_in", "the_frame_holds"),
    "z1_the_drawer_that_locks": ("Z1_the_drawer_that_locks", "turn_the_key", "carrying_it"),
    "z9_the_inquest": ("Z9_the_inquest", "the_ruling", "carrying_it"),
}

#: Doors 1-4: deck -> (place, person).
MENU_DOORS = {
    "x1_a_public_corridor": ("precinct_steps", "npc_ruse"),
    "x2_the_fourth_page": ("the_ledger_offices", "npc_farrow"),
    "x3_sarns_arithmetic": ("club_mirado", "npc_sarn"),
    "x4_the_second_envelope": ("hillcrest", "npc_delphine"),
}


def _effects(beat: dict) -> list[dict]:
    return list(((beat.get("gate") or {}).get("on_pass") or {}).get("effects") or [])


def _walk_yaml(node, visit) -> None:
    if isinstance(node, dict):
        visit(node)
        for value in node.values():
            _walk_yaml(value, visit)
    elif isinstance(node, list):
        for value in node:
            _walk_yaml(value, visit)


def _endings_body() -> dict:
    return yaml.safe_load((STORY / "data/rules/endings.yaml").read_text(encoding="utf-8"))["classes"]


def test_no_id_less_lock_remains() -> None:
    """Spec §4.1: every ending is locked by name, at its own door; the quest's id-less lock is gone."""
    found = []

    def visit(node):
        if node.get("type") == "ending_lock" and not node.get("ending"):
            found.append(node)

    for path in sorted((STORY / "data").rglob("*.yaml")):
        before = len(found)
        _walk_yaml(yaml.safe_load(path.read_text(encoding="utf-8")), visit)
        assert len(found) == before, (path.relative_to(STORY), found[before:])


def test_the_six_endings_and_their_doors_are_the_tables() -> None:
    """Spec §4.2's six ids and §4.3's eight doors: each lock by name sits on exactly its door's beat."""
    assert tuple(_endings_body()) == ENDINGS
    assert yaml.safe_load((STORY / "data/rules/endings.yaml").read_text(encoding="utf-8"))["fail_forward"] \
        == FAIL_FORWARD
    locks = []
    for deck_id, deck in _decks().items():
        (card,) = deck["cards"]
        for beat in card["beats"]:
            for e in _effects(beat):
                if e.get("type") == "ending_lock":
                    locks.append((deck_id, card["id"], beat["id"], e["ending"]))
                    assert {"type": "ending_module"} in _effects(beat), (deck_id, beat["id"])
    assert sorted(locks) == sorted((d, *row) for d, row in DOORS.items())


def test_every_door_beat_reads_its_own_eligibility() -> None:
    """Spec §4.1, §4.3: doors 1-4's door beat reads `{ending: {eligible: <id>}}` and so does its deck's
    `when:` (beside the place, the person, the case closed and nothing locked); each is repeatable and offers
    `not_yet`. Doors 5 and 6 are sequences whose decks read `the_frame_holds`' eligibility."""
    decks = _decks()
    for deck_id, (place, person) in MENU_DOORS.items():
        card_id, beat_id, ending = DOORS[deck_id]
        deck = decks[deck_id]
        assert deck.get("repeatable") is True, deck_id
        assert deck["when"] == {"all": [{"at_location": place}, {"npc_here": person},
                                        {"flag": "the_case_closed"}, {"ending": {"eligible": ending}},
                                        {"ending": {"locked": "none"}}]}, deck_id
        (card,) = deck["cards"]
        assert card["id"] == card_id and "menu" in card["tags"], deck_id
        beats = {b["id"]: b for b in card["beats"]}
        assert set(beats) == {beat_id, "not_yet"}, deck_id
        assert beats[beat_id]["when"] == {"ending": {"eligible": ending}}, deck_id
        written = _effects(beats[beat_id])
        assert [e["type"] for e in written] == ["ledger_fact", "ending_lock", "ending_module"], deck_id
        assert written[1] == {"type": "ending_lock", "ending": ending}, deck_id
        assert not _effects(beats["not_yet"]), deck_id
    for deck_id in ("ti_03_the_statement", "ar1_the_car_is_parked"):
        deck = decks[deck_id]
        assert {"ending": {"eligible": "the_frame_holds"}} in deck["when"]["all"], deck_id
        assert {"ending": {"locked": "none"}} in deck["when"]["all"], deck_id
        (card,) = deck["cards"]
        (beat,) = card["beats"]
        assert "sequence" in card["tags"] and "when" not in beat, deck_id
    # Every beat in the story that locks an ending other than the fail-forward, on a menu, reads that
    # ending's eligibility.
    for deck_id, deck in decks.items():
        (card,) = deck["cards"]
        if "menu" not in card["tags"]:
            continue
        for beat in card["beats"]:
            for e in _effects(beat):
                if e.get("type") == "ending_lock" and e["ending"] != FAIL_FORWARD:
                    assert beat.get("when") == {"ending": {"eligible": e["ending"]}}, (deck_id, beat["id"])


def test_no_beat_offers_the_fail_forward_beside_not_yet() -> None:
    """Spec §4.1 (v0.28.0 I5): the fail-forward is reached by a state, never by a coin: no menu card locks
    `carrying_it` and offers `not_yet`; its doors are the drawer and the inquest, each a one-beat sequence."""
    fail_doors = []
    for deck_id, deck in _decks().items():
        (card,) = deck["cards"]
        ids = {b["id"] for b in card["beats"]}
        fails = [b for b in card["beats"]
                 if any(e.get("ending") == FAIL_FORWARD for e in _effects(b) if e.get("type") == "ending_lock")]
        assert not (fails and "not_yet" in ids), deck_id
        if fails:
            fail_doors.append(deck_id)
            assert len(card["beats"]) == 1 and "sequence" in card["tags"], deck_id
    assert sorted(fail_doors) == ["z1_the_drawer_that_locks", "z9_the_inquest"], fail_doors


def _close_the_case(state) -> None:
    """The case closed by its stage flags where each stands and its `on_complete` (a gate test: the walks
    close it through the cards, `D1` last), so no stage card is left to deal; the detective back at the
    office."""
    from engine.game.quests import QuestEngine

    _to_stage(state, 3)
    state.location_id = "the_drying_room"
    _give(state, type="flag", flag="nf_opened_the_cold_room")
    QuestEngine.evaluate(state)
    assert state.flags.get("the_case_closed")
    state.location_id = "the_office"


def test_the_drawer_deals_only_with_the_case_closed_and_nothing_held(long_con) -> None:
    """Plan decision 13: `Z1` at the office with the case closed and neither the coat nor the carbon; not with
    either held; not before the case closes; not elsewhere. `turn_the_key` locks `carrying_it`."""
    import copy

    from engine.content import director
    from engine.game import endings

    state = long_con
    state.location_id = "the_office"
    _deal(state)
    assert _current(state) != "Z1_the_drawer_that_locks"            # the case still open
    while director.active(state):
        director.resolve(state, chosen="not_yet")
    _close_the_case(state)
    for item_id, name in (("the_dry_coat", "A Dry Coat"), ("weighbridge_carbon", "Weighbridge Carbon")):
        probe = copy.deepcopy(state)
        _give(probe, type="item", item_id=item_id, name=name, qty=1)
        _deal(probe)
        assert _current(probe) != "Z1_the_drawer_that_locks", item_id
    elsewhere = copy.deepcopy(state)
    elsewhere.location_id = "cadenza_bar"
    _deal(elsewhere)
    assert _current(elsewhere) != "Z1_the_drawer_that_locks"
    _deal(state)
    assert _current(state) == "Z1_the_drawer_that_locks"
    assert [o["id"] for o in director.options(state)] != ["not_yet"]
    assert director.resolve(state)["ok"]
    assert endings.locked(state) == FAIL_FORWARD and endings.module_ran(state) == FAIL_FORWARD
    assert state.flags.get("ending_gallery_unlocked")


def test_the_case_closing_locks_nothing(monkeypatch, long_con) -> None:
    """Spec §4.5: the case completed through its cards (`O1`, `L1`, `C1`, `H1`, the lamp, `D1`) writes
    `the_case_closed` and its ledger fact, and leaves the run unlocked: the doors are where it ends."""
    from engine.game import endings
    from tests.long_con_walks import no_narrator

    no_narrator(monkeypatch)
    _force_checks(monkeypatch)
    run = _to_the_harbour({"H1_pells_price": "pay_him"})
    run.wait_for("H1_pells_price")
    run.buy("npc_pell", "hand_lamp")
    run.go("the_drying_room")
    assert "D1_the_cold_room" in run.dealt[run.arrived:]
    assert run.state.flags.get("the_case_closed") and run.stage() == -1
    assert endings.locked(run.state) == endings.NONE_ID
    assert endings.module_ran(run.state) == endings.NONE_ID

    quest = yaml.safe_load((STORY / "data/quests/the_case" / f"{CASE}.yaml").read_text(encoding="utf-8"))
    written = quest["on_complete"]["effects"]
    assert {"type": "flag", "flag": "the_case_closed"} in written
    assert [e["type"] for e in written] == ["flag", "ledger_fact"]


#: Each menu door's gate setup (spec §4.2's first values; a new game, heat 10, standing 41 after the harbour): the case
#: closed and what its ending reads, by apply_effect (a gate test; T8 walks each door card-only). The hyphen at
#: Hillcrest only keeps `D2` from being due there first.
DOOR_SETUPS = {
    "x1_a_public_corridor": ("precinct_steps", 10, ("coat", "hyphen")),
    "x2_the_fourth_page": ("the_ledger_offices", 10, ("folder", "carbon")),
    "x3_sarns_arithmetic": ("club_mirado", 21, ("marker", "carbon")),
    "x4_the_second_envelope": ("hillcrest", 11, ("reported", "coat", "standing30", "hyphen")),
}


def _door_setup(state, keys, *, close: bool = True) -> None:
    if close:
        _close_the_case(state)
    for key in keys:
        if key == "coat":
            _give(state, type="item", item_id="the_dry_coat", name="A Dry Coat", qty=1)
        elif key == "carbon":
            _give(state, type="item", item_id="weighbridge_carbon", name="Weighbridge Carbon", qty=1)
        elif key == "hyphen":
            _give(state, type="flag", flag="nf_hyphen_named")
        elif key == "folder":
            _seal(state, "farrows_folder")
        elif key == "marker":
            _seal(state, "sarns_marker")
        elif key == "reported":
            _give(state, type="flag", flag="reported_to_her")
        elif key == "standing30":
            _give(state, type="value", name="standing", delta=30 - _give_read(state, "standing"))


@pytest.mark.parametrize("deck_id", sorted(MENU_DOORS))
def test_each_menu_door_keeps_not_yet_and_locks_its_ending(long_con, deck_id) -> None:
    """Revision 1, C2: a menu door answered `not_yet` is dealt again on the next visit in its person's hours;
    its door beat locks its own ending by name and plays the module, whose Seal opens the gallery."""
    from engine.content import director
    from engine.game import endings

    card_id, beat_id, ending = DOORS[deck_id]
    place, hour, setup = DOOR_SETUPS[deck_id]
    state = long_con
    _door_setup(state, setup)
    assert ending in endings.recompute(state).eligible, endings.recompute(state).locked.get(ending)
    assert _come_to(state, place, hour) == card_id
    assert {o["id"] for o in director.options(state)} == {beat_id, "not_yet"}
    assert director.resolve(state, chosen="not_yet")["ok"]
    assert endings.locked(state) == endings.NONE_ID
    _walk_out(state, "the_office" if place != "the_office" else "precinct_steps")
    assert _come_to(state, place, hour) == card_id
    assert director.resolve(state, chosen=beat_id)["ok"]
    assert endings.locked(state) == ending and endings.module_ran(state) == ending
    assert state.flags.get("ending_gallery_unlocked")


@pytest.mark.parametrize("deck_id", sorted(MENU_DOORS))
def test_a_menu_door_is_not_dealt_while_its_ending_is_shut(long_con, deck_id) -> None:
    """The deck's own `when:` reads the eligibility (Plan decision 18): with the case open, or with a
    gate clause unmet, the door is not dealt at its place in its person's hours."""
    import copy

    card_id, _beat, _ending = DOORS[deck_id]
    place, hour, setup = DOOR_SETUPS[deck_id]
    state = long_con
    unmet = copy.deepcopy(state)
    _door_setup(unmet, setup[1:])                                      # the first clause left unmet
    assert _come_to(unmet, place, hour) != card_id
    _door_setup(state, setup, close=False)                             # every clause met, the case open
    assert not state.flags.get("the_case_closed")
    assert _come_to(state, place, hour) != card_id


#: Words a tease may not carry (spec §4.7): a gate's meter, a person's hours, a number.
TEASE_BANNED = ("heat", "standing", "frame", "hour", "o'clock", "day ", "days", "until", "before", "after")


def test_the_ending_prose_agrees_with_the_doors() -> None:
    """Spec §4.7 (Revision 1, m6): the ending prose the new doors would contradict is rewritten."""
    body = _endings_body()

    def beat(ending: str, part: str) -> dict:
        (row,) = [b for b in body[ending]["beats"] if b["id"] == f"{ending}_{part}"]
        return row

    assert [b["id"] for e in ENDINGS for b in body[e]["beats"]] == [
        f"{e}_{p}" for e in ENDINGS for p in ("speak", "act", "seal")]
    assert "manifest" not in beat("carrying_it", "act")["text"].lower()            # door 7: no carbon held
    speak = beat("clean_hands", "speak")["text"]
    assert "Farrow" not in speak and "Bette" not in speak and "Ruse" in speak and "corridor" in speak
    seal = beat("clean_hands", "seal")["text"].lower()
    assert "coat" not in seal and "carbon" not in seal and "manifest" not in seal
    frame_speak = beat("the_frame_holds", "speak")["text"]
    assert "car" in frame_speak and "interview room" not in frame_speak
    assert "A. Ruse, Lieutenant, Ninth" in " ".join(beat("the_frame_holds", "seal")["text"].split())
    for ending in ENDINGS:
        assert {"type": "flag", "flag": "ending_gallery_unlocked"} in _effects(beat(ending, "seal")), ending
        tease = body[ending].get("tease") or ""
        assert tease, ending
        assert not any(ch.isdigit() for ch in tease), (ending, tease)
        assert not any(word in tease.lower() for word in TEASE_BANNED), (ending, tease)
    assert body["clean_hands"]["tease"] == "The truth, in a public corridor, where it cannot be taken back."
    assert body["the_frame_holds"]["lock_reasons"]["inside"] == "Nobody can put you in a room you have never been in."


def test_every_clause_has_its_lock_reason_and_the_spec_ids() -> None:
    """Spec §4.2: the sixteen clause ids, each with a `lock_reasons` sentence that names no number."""
    from engine.game.endings import _clause_list

    want = {
        "clean_hands": ["quiet", "vouched", "proof", "whose_sister", "not_framed", "not_bought"],
        "fourth_page": ["owed", "proof", "not_burned", "printable", "not_framed", "not_bought"],
        "sarns_arithmetic": ["marker", "his_page", "not_framed"],
        "the_second_envelope": ["reported", "her_coat", "nobody_else", "not_framed"],
        "the_frame_holds": ["framed", "inside"],
        "carrying_it": [],
    }
    body = _endings_body()
    for ending, ids in want.items():
        got = [c["id"] for half in ("requires", "completable") for c in _clause_list(body[ending].get(half))]
        assert got == ids, (ending, got)
        reasons = body[ending].get("lock_reasons") or {}
        assert set(reasons) == set(ids), ending
        for clause, reason in reasons.items():
            assert reason and not any(ch.isdigit() for ch in reason), (ending, clause)


def test_the_epilogues_name_six_endings_and_real_speakers() -> None:
    """Spec §4.2: three rows added, each with its gallery key; every `echo_speaker` a real id."""
    index = yaml.safe_load((STORY / "data/epilogues/epilogue_index.yaml").read_text(encoding="utf-8"))
    cards = yaml.safe_load((STORY / "data/epilogues/epilogue_cards.yaml").read_text(encoding="utf-8"))["cards"]
    people = set(yaml.safe_load((STORY / "data/world/npc_schedules.yaml").read_text(encoding="utf-8"))["npcs"])
    rows = {r["id"]: r for r in index["endings"]}
    assert set(rows) == set(ENDINGS) == set(cards)
    assert {k: (rows[k]["gallery_key"], rows[k]["echo_speaker"]) for k in rows} == {
        "clean_hands": ("office_window_rain", ["npc_ruse"]),
        "fourth_page": ("the_fourth_page", ["npc_farrow"]),
        "sarns_arithmetic": ("gold_leaf_arithmetic", ["npc_sarn"]),
        "the_second_envelope": ("hillcrest_gloves", ["npc_delphine"]),
        "the_frame_holds": ("interview_room_lamp", ["npc_delphine"]),
        "carrying_it": ("locked_drawer", []),
    }
    for row in rows.values():
        assert row["class"] == row["id"] and set(row["echo_speaker"]) <= people, row
        assert cards[row["id"]]["card_m"].strip() and cards[row["id"]]["card_g"].strip(), row["id"]


# ---------------------------------------------------------------------------
# v0.29.0 T8: the card-only paths, the case's prices and the deal's coverage (spec §4.6, §12.2)
# ---------------------------------------------------------------------------

EIGHT_PATHS = ("clean_hands", "fourth_page", "sarns_arithmetic", "the_second_envelope",
               "the_frame_holds_interview", "the_frame_holds_car", "carrying_it_drawer", "carrying_it_inquest")

#: Cards no path deals, each with the gate test that deals it (spec §12.2's coverage row).
GATE_TESTED = {
    # Ruse's third drawer wants standing 50, which no path to an ending holds (the case only costs standing).
    "R1_the_third_drawer": "test_not_yet_re_deals_after_a_walk_out",
}


def test_each_ending_is_reached_card_only() -> None:
    """Each of the six endings has a card-only path from a new game (`tests/long_con_walks.py`: card answers,
    roads, rests, labour and the book's verbs, the narrator's one write refused by the walk itself) and a door
    row in tests/test_finales.py's ENDING_DOORS, which plays it once to its lock and asserts the ending locked
    by name (v0.28.0 T8 review M1: the walk runs there, not twice); `long_con_walks.check` asserts each path's
    writers, its wait for a person, its cards dealt and that no deck was spent with nothing dealt."""
    from tests import long_con_walks as lw
    from tests.test_finales import ENDING_DOORS

    assert tuple(lw.PATHS) == EIGHT_PATHS
    assert set(lw.ENDING_OF.values()) == set(ENDINGS)
    rows = {(c.ending_id, c.door.label(), c.setup.__name__, c.seed) for c in ENDING_DOORS if c.slug == SLUG}
    assert len(rows) == len(EIGHT_PATHS)
    for path in EIGHT_PATHS:
        deck_id, card_id, beat = lw.DOORS[path]
        assert DOORS[deck_id] == (card_id, beat or DOORS[deck_id][1], lw.ENDING_OF[path]), path
        label = f"card:{deck_id}/{card_id}{'/' + beat if beat else ''}"
        assert (lw.ENDING_OF[path], label, f"walk_to_{path}", lw.SEEDS[path]) in rows, path
        assert lw.walk_to(path).check_as == path and lw.SEEDS[path] in range(1, 21)
        assert lw.WRITERS[path] and lw.DEALS[path], path


def _bound_beat(deck_id: str, card_id: str, beat_id: str) -> dict:
    from engine.content import deck

    card = next(c for c in deck.load_deck(deck_id).cards if c.id == card_id)
    return next(b for b in card.beats if b.get("id") == beat_id)


def _outcome_effects(deck_id: str, card_id: str, beat_id: str, passed: bool) -> list[dict]:
    gate = _bound_beat(deck_id, card_id, beat_id).get("gate") or {}
    return list((gate.get("on_pass" if passed else "on_fail") or {}).get("effects") or [])


#: Spec §4.6's three routes, each beat as the bound deck plays it, every check forced (True: passed).
HARBOUR_DONE = "the harbour completes"
ROUTES = {
    "careful": [("l1_the_morgue", "L1_the_morgue", "trade_for_it", True),
                ("c1_who_dresses_a_man", "C1_who_dresses_a_man", "make_her_laugh", True),
                ("h1_pells_price", "H1_pells_price", "pay_him", True), HARBOUR_DONE,
                ("d1_the_cold_room", "D1_the_cold_room", "take_a_light_down", True)],
    "quick": [("l1_the_morgue", "L1_the_morgue", "read_it_yourself", True),
              ("c1_who_dresses_a_man", "C1_who_dresses_a_man", "spend_a_favour", True),
              ("h2_over_sarns_shoulder", "H2_over_sarns_shoulder", "read_it_over_his_shoulder", True), HARBOUR_DONE,
              ("d1_the_cold_room", "D1_the_cold_room", "take_a_light_down", True)],
    "unlucky": [("l1_the_morgue", "L1_the_morgue", "read_it_yourself", False),
                ("l1_the_morgue", "L1_the_morgue", "read_it_yourself", True),
                ("c1_who_dresses_a_man", "C1_who_dresses_a_man", "make_her_laugh", False),
                ("c1_who_dresses_a_man", "C1_who_dresses_a_man", "make_her_laugh", True),
                ("h2_over_sarns_shoulder", "H2_over_sarns_shoulder", "read_it_over_his_shoulder", False),
                ("h2_over_sarns_shoulder", "H2_over_sarns_shoulder", "read_it_over_his_shoulder", True),
                HARBOUR_DONE, ("d1_the_cold_room", "D1_the_cold_room", "take_a_light_down", True)],
}

#: The pinned prices (spec §4.6, the `H1` ruling): heat and standing at the cold room's door, from 10 and 45.
PRICES = {"careful": (42, 35), "quick": (44, 27), "unlucky": (62, 25)}


def _route_values(route: str) -> dict[str, float]:
    """Heat and standing after ``route``'s beats, each value effect summed as the bound beat carries it, and
    the harbour stage's own completion price read from the quest."""
    values = {"heat": 10.0, "standing": 45.0, "the_frame": 0.0}
    quest = yaml.safe_load((STORY / "data/quests/the_case" / f"{CASE}.yaml").read_text(encoding="utf-8"))
    harbour = next(s for s in quest["stages"] if s["id"] == "the_harbour")
    for step in ROUTES[route]:
        rows = harbour["on_complete"]["effects"] if step == HARBOUR_DONE else _outcome_effects(*step)
        for row in rows:
            if row.get("type") == "value":
                values[row["name"]] += float(row["delta"])
    return values


@pytest.mark.parametrize("route", sorted(PRICES))
def test_the_case_price_table(long_con, route) -> None:
    """Spec §4.6's price table, through the bound beats: careful 42 / 35, quick 44 / 27, unlucky 62 / 25."""
    values = _route_values(route)
    assert (values["heat"], values["standing"]) == PRICES[route], values


def test_the_retainers_two_prices(long_con) -> None:
    """The retainer's report and its break (spec §4.6): on the careful route the report makes the frame 2 (the
    cold room's rule and `frame_from_her_brother`, one each), and the break leaves standing 29."""
    clocks = yaml.safe_load((STORY / "data/rules/clocks.yaml").read_text(encoding="utf-8"))["clocks"]["the_frame"]
    rules = {r["id"]: r for r in clocks["advance_when"]}
    threads = yaml.safe_load((STORY / "data/rules/threads.yaml").read_text(encoding="utf-8"))
    retainer = (threads.get("templates") or threads)["the_retainer"]
    careful = _route_values("careful")
    cold = [r for r in rules.values() if (r.get("when") or {}).get("flag") == "nf_opened_the_cold_room"]
    report = [r for r in rules.values() if (r.get("when") or {}).get("flag") == "reported_to_her"]
    assert len(cold) == 1 and len(report) == 1, sorted(rules)
    assert careful["the_frame"] + float(cold[0]["by"]) + float(report[0]["by"]) == 2
    broken = sum(float(r["delta"]) for r in retainer["on_break"] if r.get("name") == "standing")
    assert careful["standing"] + broken == 29


def test_every_card_is_dealt_by_some_path() -> None:
    """The union of what the eight paths deal (`long_con_walks.DEALS`, asserted of each walk by
    `long_con_walks.check`) and their doors (dealt by the driver) covers all 22 cards, but the ones
    `GATE_TESTED` names, each with the gate test that deals it."""
    from tests import long_con_walks as lw

    cards = {d["cards"][0]["id"] for d in _decks().values()}
    assert len(cards) == 22
    doors = {card for _deck, card, _beat in lw.DOORS.values()}
    walked = set().union(*map(set, lw.DEALS.values())) | doors
    assert walked <= cards, sorted(walked - cards)
    assert cards - walked == set(GATE_TESTED), sorted(cards - walked)
    assert all(callable(globals()[test]) for test in GATE_TESTED.values())


def test_no_deck_is_spent_with_nothing_dealt() -> None:
    """Spec §12.2's one-card-per-deck bullet: every path's `check` refuses a run in which a deck came due and
    dealt nothing (`run.empty_deals`), so each ENDING_DOORS row of THE LONG CON asserts it of its walk."""
    from types import SimpleNamespace

    from tests import long_con_walks as lw

    for path in EIGHT_PATHS:
        run = SimpleNamespace(answered=list(lw.WRITERS[path]), waits=[("x", 2.0)], at_door=True,
                              stop_at=lw.DOORS[path][0], dealt=list(lw.DEALS[path]), empty_deals=[])
        lw.check(run, path)
        run.empty_deals = ["c2_an_alibi"]
        with pytest.raises(AssertionError):
            lw.check(run, path)


def test_money_arrives_on_every_bound_beat(long_con) -> None:
    """Every card beat's `{type: gold}` effect on the BOUND beat (`deck.load_deck`) equals its authored delta,
    and the two the case is priced by arrive: `O1`'s fifty through the retainer's seal, `H1`'s fifteen paid."""
    from engine.content import deck
    from engine.game import effects

    authored: dict[tuple[str, str, str], list[float]] = {}
    bound: dict[tuple[str, str, str], list[float]] = {}
    for deck_id, body in _decks().items():
        for card in body["cards"]:
            for beat in card.get("beats") or []:
                rows = []
                _walk_yaml(beat, lambda n: rows.append(float(n["delta"])) if n.get("type") == "gold" else None)
                authored[(deck_id, card["id"], beat["id"])] = rows
        for card in deck.load_deck(deck_id).cards:
            for beat in card.beats:
                rows = []
                _walk_yaml(beat, lambda n: rows.append(float(n["delta"])) if n.get("type") == "gold" else None)
                bound[(deck_id, card.id, str(beat.get("id")))] = rows
    assert bound == authored
    assert authored[("h1_pells_price", "H1_pells_price", "pay_him")] == [-15.0]

    state = long_con
    gold = state.stats.gold
    for row in _outcome_effects("o1_the_retainer", "O1_the_retainer", "take_her_money", True):
        effects.apply_effect(state, row)
    assert state.stats.gold == gold + 50


# ---------------------------------------------------------------------------
# T12: the prompt says what runs (spec §3.1, §3.4, §3.6)
# ---------------------------------------------------------------------------

_PROMPT = STORY / "prompts" / "storyteller.md"


def test_the_storyteller_names_where_the_story_ends() -> None:
    text = _PROMPT.read_text(encoding="utf-8")
    for word in ("Ninth", "Ledger", "Mirado", "Hillcrest", "parked car", "drawer", "inquest"):
        assert word in text, word
    assert "under 12 words" in text


#: Where the README's cast table and the prompt find each person whose cards read `npc_here`.
_README_PLACES = {"the office": "the_office", "Club Mirado": "club_mirado", "Hillcrest": "hillcrest",
                  "The Ledger": "the_ledger_offices", "the Cadenza": "cadenza_bar",
                  "the harbour road": "harbour_road", "the Ninth": "precinct_steps"}
_README_PEOPLE = {"Delphine": "npc_delphine", "Bette Farrow": "npc_farrow", "Sonia": "npc_sonia",
                  "Georgie Pell": "npc_pell", "Vittorio Sarn": "npc_sarn", "Lt. Ruse": "npc_ruse"}
#: Each person as the prompt's cast list bolds them.
_PROMPT_NAMES = {"npc_delphine": "Delphine Ruse-Bellamy", "npc_farrow": "Bette Farrow", "npc_sonia": "Sonia Kell",
                 "npc_pell": "Georgie Pell", "npc_sarn": "Vittorio Sarn", "npc_ruse": "Lt. Aurelio Ruse"}


def _runs(hours: set[int]) -> list[tuple[int, int]]:
    """Maximal runs of ``hours`` round the clock, each ``(first, end)`` with ``end`` exclusive."""
    out = []
    for h in sorted(hours):
        if (h - 1) % 24 in hours and len(hours) < 24:
            continue
        end = h
        while (end + 1) % 24 in hours and (end + 1) % 24 != h:
            end = (end + 1) % 24
        out.append((h, (end + 1) % 24))
    return out


def _card_hours() -> dict[str, dict[str, set[int]]]:
    """For each person a card reads with `npc_here`, at each place such a card deals, the hours `npc_here` holds
    there (`npc_sim.resolve_npc` over a new game's day 1)."""
    from engine.game import procgen
    from engine.game.clock import set_clock
    from engine.games import registry
    from engine.world.npc_sim import resolve_npc

    places: dict[str, set[str]] = {}
    for deck in _decks().values():
        clauses = _clauses(deck.get("when"))
        for npc in {c["npc_here"] for c in clauses if "npc_here" in c}:
            places.setdefault(npc, set()).update(c["at_location"] for c in clauses if "at_location" in c)
    registry.activate(SLUG)
    try:
        state = procgen.new_game_state(player_name="Ash", seed=7)
        out: dict[str, dict[str, set[int]]] = {}
        for npc, where in places.items():
            for place in where:
                hours = set()
                for hour in range(24):
                    set_clock(state, day=1, hour=hour)
                    seen = resolve_npc(state, npc)
                    if seen is not None and seen.location_id == place and seen.available:
                        hours.add(hour)
                out.setdefault(npc, {})[place] = hours
        return out
    finally:
        registry.deactivate()


def test_the_cast_table_gives_the_hours_the_cards_deal() -> None:
    """v0.29.0 T14 review M2: the README's cast table names every place a person's card deals and exactly the hours
    it deals there (it said Sonia 16-02 and Sarn's table 20-02; both deal to 04:59)."""
    import re

    readme = (STORY / "README.md").read_text(encoding="utf-8")
    table: dict[str, dict[str, set[int]]] = {}
    for line in readme.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 3 or cells[0] not in _README_PEOPLE:
            continue
        where = re.sub(r"\([^)]*\)", "", cells[1])
        place = None
        for name, first, last in re.findall(r"([A-Za-z][A-Za-z .']*?)?\s*(\d{2})-(\d{2})", where):
            name = "" if name.strip() == "and" else name.strip()
            place = _README_PLACES[name] if name else place
            a, b = int(first), int(last)
            hours = {(a + i) % 24 for i in range((b - a) % 24 + 1)}
            table.setdefault(_README_PEOPLE[cells[0]], {}).setdefault(place, set()).update(hours)
    for npc, places in _card_hours().items():
        for place, hours in places.items():
            assert table.get(npc, {}).get(place) == hours, (npc, place, sorted(table.get(npc, {}).get(place, ())),
                                                            sorted(hours))


def test_the_prompt_gives_the_hours_the_cards_deal() -> None:
    """v0.29.0 T14 review M2 (and the parked T13 minors: the end hour asserted loosely, Sarn's harbour window not
    at all): each person's paragraph says "from HH:00 to HH:00" for every run of hours a card of theirs deals,
    at every place it deals."""
    text = _PROMPT.read_text(encoding="utf-8")
    paragraphs = [" ".join(p.split()) for p in text.replace(chr(13), "").split(chr(10) * 2)]
    for npc, places in _card_hours().items():
        paragraph = next(p for p in paragraphs if p.startswith(f"**{_PROMPT_NAMES[npc]}**"))
        for place, hours in places.items():
            for first, end in _runs(hours):
                assert f"from {first:02d}:00 to {end:02d}:00" in paragraph, (npc, place, first, end, paragraph)


def test_the_prompt_does_not_solve_the_case() -> None:
    text = _PROMPT.read_text(encoding="utf-8").lower()
    for phrase in ("bellamy hid", "delphine runs", "sarn's men killed", "identified the body for his sister"):
        assert phrase not in text, phrase


# ---------------------------------------------------------------------------
# T14: the whole-branch review's fixes
# ---------------------------------------------------------------------------


def test_the_spoiler_row_masks_only_marked_regions_and_never_the_narration(long_con) -> None:
    """Review I1: the drying-room row (`data/rules/spoilers.yaml`) masks a region wrapped in `mark_spoiler` until the
    place is known, and nothing else. The persona, the quest objectives and every unmarked line reach the model as
    written, no marked region names the room (so knowing it changes no byte of the gated prompt), and the narration
    is never gated (`run_post` is not in the POST chain: docs/GOVERNANCE.md's narration-half row). The prompt
    therefore claims no engine rewrite: the NEVER line is the whole instruction."""
    import copy

    from engine.agents import governance
    from engine.game.locations import KNOWN_FLAG_PREFIX, is_known
    from engine.game.quests import QuestProgress, _write
    from engine.lore.interceptors import SPOILER_OPEN, AwarenessGateInterceptor, mark_spoiler
    from engine.memory.budget import Budget
    from engine.memory.context import build_storyteller_messages
    from engine.memory.ledger import StoryLedger

    assert "rewrites" not in _PROMPT.read_text(encoding="utf-8")
    state = long_con
    state.location_id = "harbour_road"
    _write(state, QuestProgress(quest_id="the_dead_man_photographed", stage_index=2))
    assert not is_known(state, "the_drying_room")
    knowing = copy.deepcopy(state)
    knowing.flags[f"{KNOWN_FLAG_PREFIX}the_drying_room"] = True
    gate = AwarenessGateInterceptor()
    assert gate._below_threshold(state.awareness)

    # What the row does: a marked region reads the cover until the place is known.
    marked = "Then " + mark_spoiler("down to the drying room.")
    assert gate.run_pre(state, marked) == "Then down to a room under the bonded warehouse."
    assert gate.run_pre(knowing, marked) == "Then down to the drying room."

    # What it does not: the prompt the model is sent at stage 2.
    budget = Budget(context_tokens=32000, reserve_output=512)
    system = [m["content"] for m in build_storyteller_messages(state, StoryLedger(), "Look around.", budget=budget)
              if m["role"] == "system"]
    assert any(SPOILER_OPEN in c for c in system)                       # the GM line is marked
    for content in system:
        for region in content.split(SPOILER_OPEN)[1:]:
            assert "drying room" not in region.lower(), region[:200]
        assert gate.run_pre(state, content) == gate.run_pre(knowing, content)
    gated = " ".join(" ".join(gate.run_pre(state, c).split()) for c in system)
    assert "Never name the drying room, or what is in it, before the player has stood in it." in gated

    # The narration: nothing after the model is gated.
    assert "AwarenessGateInterceptor" not in governance._DEFAULT_CHAINS[governance.PHASE_POST]

    # The one text that names the room is the stage-3 objective, when `known_when` has already made it known.
    _write(state, QuestProgress(quest_id="the_dead_man_photographed", stage_index=3))
    assert is_known(state, "the_drying_room")
    assert gate.run_pre(state, marked) == "Then down to the drying room."


def test_a_frame_rule_that_fires_at_a_full_frame_is_spent(long_con) -> None:
    """Review M1, recorded (clocks.yaml's header, docs/GOVERNANCE.md's once-only row): with the frame full, a rule
    whose condition comes true inside `advance_time` winds nothing and is marked fired, so it is no longer a source
    for a refill after `TI_04`. An engine change would move other stories; this pins today's behaviour."""
    from engine.game import clocks, effects
    from engine.game.clock import advance_time

    state = long_con
    _give(state, type="value", name="the_frame", delta=4)
    assert _frame(state) == 4 and not clocks.has_fired(state, "frame_from_no_friends")
    _give(state, type="value", name="standing", delta=20 - float(effects._store(state).get("standing")))
    advance_time(state, 1.0)
    assert clocks.has_fired(state, "frame_from_no_friends") and _frame(state) == 4
    header = (STORY / "data/rules/clocks.yaml").read_text(encoding="utf-8")
    assert "a rule that fires at a full frame is" in header and "spent" in header


def test_the_inquest_speaks_of_today() -> None:
    """Review M3: the event and `Z9` share their first day (both `min_day: 15`), so the ruling is dealt on the turn
    the line is journalled, and the line may not say "tomorrow"."""
    events = yaml.safe_load((STORY / "data/world/schedules.yaml").read_text(encoding="utf-8"))["events"]
    inquest = events["the_inquest"]
    deck = _decks()["z9_the_inquest"]
    deck_day = next(c["min_day"] for c in _clauses(deck["when"]) if "min_day" in c)
    assert inquest["when"]["min_day"] == deck_day == 15
    assert inquest["forces_scene"] == "z9_the_inquest"
    assert "tomorrow" not in inquest["text"].lower() and "today" in inquest["text"]


def test_the_markers_lock_reason_is_true_after_it_breaks(long_con) -> None:
    """Review M4: `sarns_arithmetic`'s `marker` clause reads a LIVE marker, so a detective who took Sarn's $40 and
    let it break sees its reason too; the reason may not say the money was never taken."""
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import endings, threads
    from engine.game.engine import GameEngine

    state = long_con
    live = _seal(state, "sarns_marker")
    engine = GameEngine(state)
    while threads.get(state, live["id"])["status"] == threads.STATUS_ACTIVE:
        (receipt,) = execute_intent({"action": "rest", "target": "rest_short"}, engine)
        assert receipt["success"] and not receipt.get("refused"), receipt
    assert threads.get(state, live["id"])["status"] == threads.STATUS_BROKEN
    row = next(r for r in endings.to_client(state)["gallery"] if r["id"] == "sarns_arithmetic")
    assert row["tier"] == "locked"
    assert "Sarn has no page of yours left open in his book." in row["lock_reason"], row["lock_reason"]
    assert "never took" not in row["lock_reason"], row["lock_reason"]


def test_the_docs_say_what_was_measured() -> None:
    """Review M5 and M6, and the parked T10 minor: the counterfactual block is kept by T9's measurement (no
    "kept only if" left), THE LONG CON has one secret place, and the closer claims no "day away"."""
    repo = REPO
    governance = (repo / "docs/GOVERNANCE.md").read_text(encoding="utf-8")
    assert "kept only if T9 measures" not in governance
    assert "kept: T9 measured a line in every drifter run" in governance
    readme_row = next(line for line in (repo / "README.md").read_text(encoding="utf-8").splitlines()
                      if line.startswith("| **THE LONG CON**"))
    assert "secret places" not in readme_row and "a secret place" in readme_row
    index = (STORY / "data/epilogues/epilogue_index.yaml").read_text(encoding="utf-8")
    assert "Kept only if T9" not in index
    closer = yaml.safe_load(index)["counterfactuals"]["text"]["ending_closer"]
    assert "a day away" not in closer
