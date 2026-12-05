"""NEON CITY: THE CROSSING -- the story's own doors, decks, gates, threads and money (v0.28.0 spec §12.2)."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
SCENES = REPO / "games" / "neon-city" / "data" / "scenes"
SLUG = "neon-city"


@pytest.fixture()
def neon():
    from engine.game import procgen
    from engine.games import registry

    registry.activate(SLUG)
    try:
        yield procgen.new_game_state(player_name="Ash", seed=7)
    finally:
        registry.deactivate()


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
    for deck_id, deck in _decks().items():
        assert deck["id"] == deck_id and deck.get("draw") == 1, deck_id
        (card,) = deck["cards"]
        assert card["id"].lower() == deck_id, (deck_id, card["id"])
        assert "when" not in card and card.get("required") is True, deck_id
        assert deck.get("when"), deck_id


#: Deck id -> the person its card is made by (spec §4.4's "place and person" column). T5 and T6 fill it;
#: a deck keyed to a person reads `npc_here` for exactly that person, and no other deck reads one.
PERSON_DECKS: dict[str, str] = {
    # v0.28.0 T5: Acts I and II.
    "f2_lyra_reads_it": "lyra_vance", "r1_the_angle_nobody_stood_at": "lyra_vance",
    "d1_deliver_to_the_line": "lyra_vance", "x3_the_proxy": "lyra_vance", "x4_lyra_in_person": "lyra_vance",
    "o5_the_wire_commission": "lyra_vance",
    "f3_frankie_reads_it": "frankie", "h1_the_registry": "frankie", "h2_read_it": "frankie",
    "y1_the_crane_shift": "grease", "y2_haul_the_chassis": "grease", "y3_choose_the_buyer": "grease",
    "a1_ask_the_yard": "grease", "a2_the_north_face": "grease",
    "a3_tell_ines": "ines_barbosa", "x1_plan_it_in_a_bar": "ines_barbosa",
    "p2_return_or_resell": "rho", "o4_the_house_commission": "rho",
    "t1_say_the_number": "dita_halvorsen",
    "s1_drink_where_he_drinks": "ivo_dane", "s2_the_mast_reads_faces": "ivo_dane", "s3_the_care_plan": "ivo_dane",
    "z1_the_errand": "celine_dorr", "z2_paid_in_a_door": "celine_dorr", "z3_the_intake_office": "celine_dorr",
    "o1_the_quiet_floor_commission": "celine_dorr",
    "b2_the_trial": "ifeoma_okonkwo", "b3_the_second_protocol": "ifeoma_okonkwo",
    "o2_the_beta_commission": "ifeoma_okonkwo",
    "w1_on_account": "wren_solis", "o6_the_long_quiet_commission": "the_archivist",
    "m1_the_ten_seconds": "mira_vex", "m2_a_name_off_a_list": "mira_vex", "m3_the_favour_named": "mira_vex",
    # v0.28.0 T6: Act III.
    "g1_the_mast": "ivo_dane", "v2_bring_him_the_answer": "ivo_dane",
    "b1_the_review_desk": "odalys_bright", "o3_the_standing_order_commission": "odalys_bright",
    # v0.28.0 T7: the closed counter.
    "z0_the_closed_counter": "mira_vex",
}


def test_every_deck_naming_a_person_reads_npc_here() -> None:
    people = set(yaml.safe_load((REPO / "games/neon-city/data/world/npc_schedules.yaml")
                                .read_text(encoding="utf-8"))["npcs"])
    assert set(PERSON_DECKS.values()) <= people
    for deck_id, deck in _decks().items():
        here = {c["npc_here"] for c in _clauses(deck["when"]) if "npc_here" in c}
        assert here == ({PERSON_DECKS[deck_id]} if deck_id in PERSON_DECKS else set()), (deck_id, here)


def _fed(state) -> None:
    """Hunger to 0 and hp to max through `apply_effect`: a gate test is not a starvation test (`advance_time`
    runs survival, and from T7 the third knockout is terminal)."""
    from engine.game.effects import apply_effect

    if state.hunger > 0:
        apply_effect(state, {"type": "hunger", "delta": -state.hunger})
    if state.stats.hp < state.stats.max_hp:
        apply_effect(state, {"type": "hp", "delta": state.stats.max_hp - state.stats.hp})


def _a_day(state) -> None:
    """Six four-hour steps, fed between them, every dealt card but N9 answered with its first beat."""
    from engine.content import director
    from engine.game.clock import advance_time

    for _ in range(6):
        _fed(state)
        advance_time(state, 4.0)
        director.ensure_scene(state)
        while director.active(state) and director.current_card(state).id != "N9_eleven_weeks":
            director.resolve(state, chosen=director.options(state)[0]["id"])


def test_the_backstop_is_dealt_on_day_29_to_an_unended_run_only(neon) -> None:
    from engine.content import director
    from engine.game import endings

    state = neon
    while state.world_day < 28:
        _a_day(state)
        assert endings.locked(state) == endings.NONE_ID, state.world_day
    # `AP2` was forced at the date and `_a_day` answered it with its first beat (`keep_it`): only AP2 writes this
    assert state.flags.get("appointment_resolved") and state.flags.get("appointment_kept")
    assert not (director.active(state) and director.current_card(state).id == "N9_eleven_weeks")
    while state.world_day < 29:
        _a_day(state)
    if not director.active(state):
        director.ensure_scene(state)
    assert director.current_card(state).id == "N9_eleven_weeks"
    director.resolve(state)
    assert endings.locked(state) == "a_name_they_stopped_saying"


def test_every_thread_hooks_money_arrives_at_its_authored_value(neon) -> None:
    from engine.game import threads

    raw = yaml.safe_load((REPO / "games/neon-city/data/rules/threads.yaml").read_text(encoding="utf-8"))
    for template_id, body in raw["templates"].items():
        offer = threads.offer(neon, template_id)
        assert offer is not None, template_id
        for hook in ("on_seal", "on_discharge", "on_break"):
            want = [e for e in body.get(hook) or [] if e.get("type") == "gold"]
            got = [e for e in getattr(offer, hook) if e.get("type") == "gold"]
            assert [e["delta"] for e in got] == [e["delta"] for e in want], (template_id, hook)
            assert not [e for e in body.get(hook) or [] if e.get("type") == "stat"], (template_id, hook)


def test_the_bounds_reach_only_authored_content() -> None:
    """`paths.challenge_bounds` widens what AUTHORED decks and threads may carry; NEON CITY declares no
    model-composed challenges, so no model outcome reads the wider ceilings (spec §5.5)."""
    import ast

    from engine.games import registry

    assert "challenges" not in registry.get(SLUG).paths
    callers = set()
    for path in (REPO / "engine").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", "")) in (
                    "clamp_outcome", "effect_ceilings"):
                callers.add(path.relative_to(REPO).as_posix())
    assert callers == {"engine/challenges/spec.py", "engine/content/deck.py",
                       "engine/game/authored_choice.py", "engine/game/threads.py"}, callers


# ---------------------------------------------------------------------------
# v0.28.0 T4: threads, commissions, heat's writers, labour and the three people (spec §3.3, §4.6, §5.3-§5.5)
# ---------------------------------------------------------------------------

COMMISSIONS: dict[str, tuple[str, dict[str, int]]] = {
    "commission_omnicorp": ("celine_dorr", {"omnicorp": 5, "blackmarket": -8, "ghost_net": -8}),
    "commission_neotech": ("ifeoma_okonkwo", {"neotech": 5, "deepstate": -8}),
    "commission_synthsec": ("odalys_bright", {"synthsec": 5, "blackmarket": -8, "ghost_net": -8}),
    "commission_blackmarket": ("rho", {"blackmarket": 5, "omnicorp": -8, "synthsec": -8}),
    "commission_ghost_net": ("lyra_vance", {"ghost_net": 5, "omnicorp": -8, "synthsec": -8}),
    "commission_deepstate": ("the_archivist", {"deepstate": 5, "neotech": -8}),
}


def _at(state, place: str, hour: int) -> None:
    """Stand at ``place`` at ``hour`` (the clock moved by its one writer, the runner fed first)."""
    from engine.game.clock import advance_time, hours_until

    _fed(state)
    state.location_id = place
    if state.world_hour != hour:
        advance_time(state, hours_until(state, hour))
    _fed(state)
    state.location_id = place


def _value(state, name: str) -> float:
    from engine.state.active import store_for

    return store_for(state).get(name)


def _apply(state, effect: dict) -> None:
    from engine.game.effects import apply_effect

    apply_effect(state, effect)


def _sealed(state, template: str, *, source: str = "") -> dict:
    from engine.game import threads

    receipt = threads.seal(state, threads.offer(state, template, source=source))
    assert receipt["ok"], (template, receipt)
    return receipt["thread"]


def _verb_targets(state, action: str) -> set[str]:
    from engine.game import intents

    return {t for verb in intents.legal_intents(state) if verb.action == action for t, _label in verb.options}


def test_no_model_can_write_heat(neon) -> None:
    from engine.state.active import active_schema, reset_schema

    reset_schema()
    heat = active_schema().values["heat"]
    assert tuple(heat.owners) == ()
    for agent in ("gm", "ghost", "the_line"):
        assert not heat.writable_by(agent), agent


def test_only_forged_id_cuts(neon) -> None:
    from engine.game import threads

    assert set(threads.cutters()) == {"forged_id"}
    for template_id, body in threads.templates().items():
        assert set(body.get("can_cut_with") or []) <= {"forged_id"}, template_id
        for variant_id, variant in (body.get("renegotiations") or {}).items():
            assert set(variant.get("can_cut_with") or []) <= {"forged_id"}, (template_id, variant_id)
        want = ["forged_id"] if template_id in ("collections_marker", "grid_marker") else []
        assert threads.offer(neon, template_id).can_cut_with == want, template_id


def test_the_crews_threads_have_no_due_day(neon) -> None:
    from engine.game import threads

    for template_id in ("ditas_cut", "danes_arrangement"):
        assert threads.offer(neon, template_id).due_in_days is None, template_id
    twenty = threads.renegotiate(neon, threads.offer(neon, "ditas_cut"), "twenty_for_silence")
    assert twenty is not None and twenty.due_in_days is None


def test_every_commission_is_a_patron_that_never_settles_or_cuts(neon) -> None:
    from engine.game import intents, threads
    from engine.game.quests import evaluate_condition

    for template_id, (patron, _moves) in COMMISSIONS.items():
        offer = threads.offer(neon, template_id, source=patron)
        assert offer.due_in_days is None and offer.can_cut_with == [], template_id
        thread = threads.seal(neon, offer)["thread"]
        assert thread["tags"] == ["Patron"], (template_id, thread["tags"])
        assert evaluate_condition(neon, {"no_thread": {"tag": "Patron"}}) is False
        assert not threads.can_discharge(neon, thread), template_id
        overlay = intents.overlay_targets(neon)
        named = [t for t, _ in overlay["discharge"] + overlay["cut"] if t.partition("/")[0] == thread["id"]]
        assert named == [], (template_id, named)
        assert thread["id"] not in _verb_targets(neon, "discharge"), template_id


def test_each_commission_charges_its_rivals(neon) -> None:
    from engine.game import reputation

    for template_id, (patron, moves) in COMMISSIONS.items():
        before = {f: reputation.get(neon, f) for f in moves}
        _sealed(neon, template_id, source=patron)
        after = {f: reputation.get(neon, f) for f in moves}
        assert {f: after[f] - before[f] for f in moves} == moves, template_id


def test_a_settle_is_never_free(neon) -> None:
    from engine.game import inventory, reputation, threads

    state = neon
    # The Grid's favour: Mira at her counter AND the errand's slip.
    grid = _sealed(state, "grid_marker")
    _at(state, "the_grid", 10)
    assert not threads.can_discharge(state, grid)                     # Mira there, no slip
    inventory.grant(state, "grid_errand_slip", 1)
    _at(state, "the_grid", 3)
    assert not threads.can_discharge(state, grid)                     # the slip, Mira behind the curtain
    _at(state, "the_grid", 10)
    assert threads.can_discharge(state, grid)
    mira, market = _value(state, "standing_mira"), reputation.get(state, "blackmarket")
    assert threads.discharge(state, grid["id"])["ok"]
    assert not inventory.holds(state, "grid_errand_slip")
    assert _value(state, "standing_mira") - mira == 5
    assert reputation.get(state, "blackmarket") - market == 4

    # Dane's arrangement: only at the gate, only once his four seconds are used (`dane_window_used`, written by
    # `G1`'s `four_seconds` alone; `wire_open` is also written by the other two ways through, review m5).
    dane = _sealed(state, "danes_arrangement")
    state.location_id = "synthsec_gridpoint"
    assert not threads.can_discharge(state, dane)
    _apply(state, {"type": "flag", "flag": "wire_open"})
    assert not threads.can_discharge(state, dane)
    _apply(state, {"type": "flag", "flag": "dane_window_used"})
    state.location_id = "rusty_anchor"
    assert not threads.can_discharge(state, dane)
    state.location_id = "synthsec_gridpoint"
    assert threads.can_discharge(state, dane)

    # Dita's cut: at the lift, with the ₵300.
    dita = _sealed(state, "ditas_cut")
    assert state.stats.gold >= 300 and not threads.can_discharge(state, dita)   # before the lift
    _apply(state, {"type": "flag", "flag": "lift_reached"})
    _apply(state, {"type": "gold", "delta": -(state.stats.gold - 299)})
    assert not threads.can_discharge(state, dita)                    # the lift, ₵299
    _apply(state, {"type": "gold", "delta": 1})
    assert threads.can_discharge(state, dita)

    # Wren's price: ₵1500 on the counter, DeepState +12.
    wren = _sealed(state, "wrens_price")
    _apply(state, {"type": "gold", "delta": 1499 - state.stats.gold})
    assert not threads.can_discharge(state, wren)
    _apply(state, {"type": "gold", "delta": 1})
    deep = reputation.get(state, "deepstate")
    assert threads.discharge(state, wren["id"])["ok"]
    assert state.stats.gold == 0
    assert reputation.get(state, "deepstate") - deep == 12


def test_the_narrator_cannot_strike_the_gift(neon) -> None:
    from engine.game import intents
    from engine.game.clock import advance_time

    state = neon
    for day in range(1, 8):
        while state.world_day < day:
            _fed(state)
            advance_time(state, 6.0)
        _at(state, "the_grid", 10)
        assert state.world_day == day
        assert ("grid_marker" not in {t for t, _ in intents.overlay_targets(state)["bargain"]}
                and "grid_marker" not in _verb_targets(state, "bargain")), day


def test_the_ladders_pay_per_day(neon) -> None:
    from engine.game import economy

    jobs = economy.jobs()
    for job_id, (place, skill, difficulty, hours, wage) in {
        "plaza_courier": ("omnicorp_plaza", "survival", "standard", 3, 160),
        "trial_subject": ("omnicorp_plaza", "nerve", "standard", 4, 220),
        "sweep_auxiliary": ("synthsec_gridpoint", "nerve", "standard", 5, 180),
        "archive_shift": ("deepstate_bunker", "lore", "standard", 4, 120),
    }.items():
        job = jobs[job_id]
        assert (job["location_id"], job["skill"], job["difficulty"], job["hours"], job["base_wage"]) == (
            place, skill, difficulty, hours, wage), job_id
    assert jobs["archive_shift"]["when"] == {"hour_between": [9, 21]}
    paying = ["crit_success", "success", "partial"]
    for job_id, rows in {
        "crane_shift": [("blackmarket", 2)],
        "courier_run": [("blackmarket", 1)],
        "bar_shift": [("blackmarket", 1)],
        "data_scrub": [("ghost_net", 3)],
        "plaza_courier": [("omnicorp", 4)],
        "trial_subject": [("neotech", 5)],
        "sweep_auxiliary": [("synthsec", 5), ("ghost_net", -1)],
        "archive_shift": [("deepstate", 3)],
    }.items():
        got = [(r["faction"], r["delta"]) for r in jobs[job_id].get("reputation") or []]
        assert got == rows, job_id
        assert all(r["degrees"] == paying for r in jobs[job_id]["reputation"]), job_id
        assert jobs[job_id].get("faction") == rows[0][0], job_id
    slips = [r for r in jobs["courier_run"].get("in_kind") or [] if r["item_id"] == "grid_errand_slip"]
    assert slips == [{"item_id": "grid_errand_slip", "qty": 1, "degrees": ["crit_success", "success"]}]
    raw = yaml.safe_load((REPO / "games/neon-city/data/tables/labour.yaml").read_text(encoding="utf-8"))
    assert raw["labour"]["repeats_per_day"] == 1


def test_the_heat_work_is_usable_from_the_kit(neon) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import intents, inventory
    from engine.game.engine import GameEngine, active_engine

    state = neon
    kit = ("id_scrub", "cooldown_spoof", "burner_face", "ghost_protocol")
    for item_id in kit:
        inventory.grant(state, item_id, 1)
    assert set(kit) <= {t for t, _ in intents.overlay_targets(state)["use"]}
    _apply(state, {"type": "value", "name": "heat", "delta": 30 - _value(state, "heat")})
    assert _value(state, "heat") == 30
    engine = GameEngine(state)
    with active_engine(engine):
        (receipt,) = execute_intent({"action": "use", "target": "cooldown_spoof"}, engine, overlay=True)
    assert receipt.get("success"), receipt
    assert _value(state, "heat") == 5


def test_the_three_people_keep_their_hours(neon) -> None:
    from engine.game.quests import evaluate_condition

    state = neon

    def here(npc: str, place: str, hour: int) -> bool:
        _at(state, place, hour)
        return bool(evaluate_condition(state, {"npc_here": npc}))

    assert not here("celine_dorr", "omnicorp_plaza", 8)
    for hour in (9, 18):
        assert here("celine_dorr", "omnicorp_plaza", hour), hour
    assert here("celine_dorr", "club_noir", 19)
    for hour in range(10, 18):
        assert here("ifeoma_okonkwo", "omnicorp_plaza", hour), hour
    for hour in range(18, 23):
        assert here("ifeoma_okonkwo", "ripper_street", hour), hour
    for hour in (9, 23):
        assert not here("ifeoma_okonkwo", "omnicorp_plaza", hour), hour
    for hour in range(7, 19):
        assert here("odalys_bright", "synthsec_gridpoint", hour), hour
    for hour in range(19, 23):
        assert here("odalys_bright", "neon_strip", hour), hour
    for hour in (23, 6):
        assert not here("odalys_bright", "synthsec_gridpoint", hour), hour


def test_every_scheduled_person_is_voiced() -> None:
    """Review finding 12: `gm` voices every scheduled soul, and the negotiator enforces voice ownership."""
    agents = yaml.safe_load((REPO / "games/neon-city/agents.yaml").read_text(encoding="utf-8"))["agents"]
    voiced = {v for body in agents.values() for v in body.get("voices") or []}
    people = set(yaml.safe_load((REPO / "games/neon-city/data/world/npc_schedules.yaml")
                                .read_text(encoding="utf-8"))["npcs"])
    assert people <= voiced, sorted(people - voiced)
    assert {"celine_dorr", "ifeoma_okonkwo", "odalys_bright"} <= set(agents["gm"]["voices"])


def _set_gold(state, amount: int) -> None:
    _apply(state, {"type": "gold", "delta": amount - state.stats.gold})
    assert state.stats.gold == amount


def _transformed(state, template: str, variant: str) -> dict:
    """A live base turned into ``variant`` the way the paper's Renegotiate does (`threads.transform`)."""
    from engine.game import threads

    base = _sealed(state, template)
    receipt = threads.transform(state, base["id"], variant)
    assert receipt["ok"], (template, variant, receipt)
    return receipt["thread"]


def test_a_renegotiated_settle_is_never_free(neon) -> None:
    """Review I1: `threads.transform` rebuilds a live thread with no `discharge_requires`, so each variant
    repeats its own; a renegotiated contract on the paper is settled at its price, never for nothing."""
    from engine.game import inventory, reputation, threads

    state = neon
    # Collections, half tonight: ₵100 more settles it (₵200 at the seal, ₵300 in all).
    _set_gold(state, 400)
    half = _transformed(state, "collections_marker", "pay_half_now")
    assert state.stats.gold == 200
    _set_gold(state, 99)
    assert not threads.can_discharge(state, half)
    _set_gold(state, 100)
    assert threads.can_discharge(state, half)
    assert threads.discharge(state, half["id"])["ok"] and state.stats.gold == 0
    assert state.flags.get("marker_settled")

    # Collections, worked off: the errand is a Grid run's slip, spent by the settlement.
    state2 = _fresh()
    work = _transformed(state2, "collections_marker", "work_it_off")
    assert not threads.can_discharge(state2, work)
    inventory.grant(state2, "grid_errand_slip", 1)
    assert threads.can_discharge(state2, work)
    market = reputation.get(state2, "blackmarket")
    assert threads.discharge(state2, work["id"])["ok"]
    assert not inventory.holds(state2, "grid_errand_slip")
    assert reputation.get(state2, "blackmarket") - market == 6

    # Dita, twenty for silence: still at the lift, still ₵300.
    state3 = _fresh()
    twenty = _transformed(state3, "ditas_cut", "twenty_for_silence")
    assert twenty.get("due_day") is None
    assert not threads.can_discharge(state3, twenty)                  # before the lift
    _apply(state3, {"type": "flag", "flag": "lift_reached"})
    _set_gold(state3, 299)
    assert not threads.can_discharge(state3, twenty)
    _set_gold(state3, 300)
    assert threads.can_discharge(state3, twenty)


def _fresh():
    from engine.game import procgen

    return procgen.new_game_state(player_name="Ash", seed=7)


def _press(state, intent: dict, *, overlay: bool) -> dict:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game.engine import GameEngine, active_engine

    engine = GameEngine(state)
    with active_engine(engine):
        (receipt,) = execute_intent(intent, engine, overlay=overlay)
    return receipt


def test_danes_arrangement_is_never_struck_for_nothing(neon) -> None:
    """Review I2: the arrangement's ₵400 is paid at its seal, so a runner without it cannot strike it on
    the paper or by the narrator; the refusal is a receipt the prose is handed."""
    from engine.agents import prompts
    from engine.game import intents, threads

    state = neon
    _apply(state, {"type": "flag", "flag": "gate_intel"})
    _at(state, "rusty_anchor", 20)
    _set_gold(state, 399)
    assert not threads.can_strike(state, "danes_arrangement")
    assert "danes_arrangement" not in {t for t, _ in intents.overlay_targets(state)["bargain"]}
    assert "danes_arrangement" not in _verb_targets(state, "bargain")
    for overlay in (True, False):
        receipt = _press(state, {"action": "bargain", "target": "danes_arrangement"}, overlay=overlay)
        assert receipt.get("refused") and not receipt.get("success"), receipt
        assert receipt["result"]["error"] in prompts.receipts_block([receipt])
    assert not threads.by_tag(state, "Passage") and state.stats.gold == 399
    _set_gold(state, 400)
    assert "danes_arrangement" in {t for t, _ in intents.overlay_targets(state)["bargain"]}


def test_wrens_price_is_sealed_by_its_card_alone(neon) -> None:
    """Review I3 (ruling, as m7 for the gift): `W1` is the only seal, so a paper or narrator strike can
    never pre-empt the card that hands the codes over."""
    from engine.game import intents, threads

    state = neon
    _set_gold(state, 2000)
    for day in range(1, 13):
        while state.world_day < day:
            _fed(state)
            from engine.game.clock import advance_time

            advance_time(state, 6.0)
        _at(state, "deepstate_bunker", 12)
        assert not threads.can_strike(state, "wrens_price"), day
        assert "wrens_price" not in {t for t, _ in intents.overlay_targets(state)["bargain"]}, day
        assert "wrens_price" not in _verb_targets(state, "bargain"), day
    receipt = _press(state, {"action": "bargain", "target": "wrens_price"}, overlay=True)
    assert receipt.get("refused") and not threads.by_tag(state, "Provenance"), receipt


# ---------------------------------------------------------------------------
# v0.28.0 T5: Acts I and II on cards, the undercroft, the Bunker for the cool (spec §3.4, §4.4, §4.5)
# ---------------------------------------------------------------------------

#: The Act I-II decks (T5's table): deck id -> (kind, has a `not_yet`).
ACT_ONE_TWO: dict[str, tuple[str, bool]] = {
    "f1_forty_seconds": ("sequence", False), "f2_lyra_reads_it": ("sequence", False),
    "f3_frankie_reads_it": ("menu", True), "r1_the_angle_nobody_stood_at": ("sequence", False),
    "d1_deliver_to_the_line": ("sequence", False), "x3_the_proxy": ("menu", True),
    "x4_lyra_in_person": ("menu", True), "o5_the_wire_commission": ("menu", True),
    "c1_his_last_route": ("sequence", False), "c2_the_dead_drop": ("sequence", False),
    "c3_who_gets_the_manifest": ("menu", False), "p1_authenticate": ("sequence", False),
    "h1_the_registry": ("menu", False), "h2_read_it": ("sequence", False),
    "y1_the_crane_shift": ("sequence", False), "y2_haul_the_chassis": ("sequence", False),
    "y3_choose_the_buyer": ("menu", False), "a1_ask_the_yard": ("sequence", False),
    "a2_the_north_face": ("sequence", False), "a3_tell_ines": ("sequence", False),
    "x1_plan_it_in_a_bar": ("sequence", False), "p2_return_or_resell": ("menu", False),
    "o4_the_house_commission": ("menu", True), "t1_say_the_number": ("menu", True),
    "t2_the_rehearsal": ("sequence", False), "t3_the_window": ("sequence", False),
    "n2_test_the_paper": ("sequence", False), "s1_drink_where_he_drinks": ("sequence", False),
    "s2_the_mast_reads_faces": ("sequence", False), "s3_the_care_plan": ("menu", True),
    "z1_the_errand": ("sequence", False), "z2_paid_in_a_door": ("menu", False),
    "z3_the_intake_office": ("menu", True), "o1_the_quiet_floor_commission": ("menu", True),
    "b2_the_trial": ("menu", True), "b3_the_second_protocol": ("menu", True),
    "o2_the_beta_commission": ("menu", True), "k1_hear_the_terms": ("sequence", False),
    "k2_the_arrangement": ("menu", False), "w1_on_account": ("menu", True),
    "o6_the_long_quiet_commission": ("menu", True), "m1_the_ten_seconds": ("sequence", False),
    "m2_a_name_off_a_list": ("menu", True), "m3_the_favour_named": ("menu", True),
}

#: Every card beat's money (review C1): deck id -> the gold deltas its beats write.
CARD_MONEY: dict[str, list[int]] = {
    "f3_frankie_reads_it": [600], "h1_the_registry": [-400], "p2_return_or_resell": [330],
    "z2_paid_in_a_door": [1500], "b2_the_trial": [250], "b3_the_second_protocol": [250],
    "x3_the_proxy": [-600], "m2_a_name_off_a_list": [-500],
}


def test_the_act_one_and_two_decks_are_the_table() -> None:
    decks = _decks()
    assert set(ACT_ONE_TWO) <= set(decks), sorted(set(ACT_ONE_TWO) - set(decks))
    for deck_id, (kind, not_yet) in ACT_ONE_TWO.items():
        deck = decks[deck_id]
        (card,) = deck["cards"]
        assert ("menu" in card["tags"]) == (kind == "menu"), deck_id
        beats = [b["id"] for b in card["beats"]]
        assert ("not_yet" in beats) == not_yet, (deck_id, beats)
        if kind == "sequence":
            assert len(beats) == 1, (deck_id, beats)
        else:
            assert card["text"].rstrip().endswith("MENU -- resolve exactly the beat the player chose."), deck_id
            assert all(b.get("label") for b in card["beats"]), deck_id
        assert deck.get("repeatable", False) is (deck_id != "f1_forty_seconds"), deck_id
        for b in card["beats"]:
            for branch in ("on_pass", "on_fail"):
                assert len(((b.get("gate") or {}).get(branch) or {}).get("effects") or []) <= 4, (deck_id, b["id"])


def test_every_card_beats_money_arrives_at_its_authored_value(neon) -> None:
    from engine.content import deck

    for deck_id in _decks():
        loaded = deck.load_deck(deck_id)
        assert loaded is not None, deck_id
        (card,) = loaded.cards
        got = []
        for beat in card.beats:
            notes = [a for a in beat.get("adjustments") or [] if "dropped" in a or " clamped to " in a]
            assert not notes, (deck_id, beat["id"], notes)
            for branch in ("on_pass", "on_fail"):
                got += [e["delta"] for e in ((beat.get("gate") or {}).get(branch) or {}).get("effects") or []
                        if e.get("type") == "gold"]
        assert got == CARD_MONEY.get(deck_id, []), (deck_id, got)


# -- the walks (tests/neon_walks.py) --------------------------------------------------------------------

_BUILT: dict[str, object] = {}


def _opened(kind: str, answers: Optional[dict[str, str]] = None):
    """A deep copy of a seed-7 run walked to ``kind`` ('toll' or 'gate'), built once per process (per answers)."""
    import copy

    from tests import neon_walks

    key = (kind, tuple(sorted((answers or {}).items())))
    if key not in _BUILT:
        run = neon_walks.Run(seed=7, answers=answers)
        {"toll": neon_walks.open_the_toll, "gate": neon_walks.open_the_gate}[kind](run)
        _BUILT[key] = run
    return copy.deepcopy(_BUILT[key])


def _answer(run, card_id: str, beat: str) -> None:
    run.answers[card_id] = beat
    run.explicit = frozenset(run.explicit | {card_id})


def test_act_one_reads_the_shard_and_names_floor_87(neon, monkeypatch) -> None:
    from engine.game import inventory, threads
    from tests.neon_walks import Run, no_narrator

    no_narrator(monkeypatch)
    run = Run(seed=7)
    assert run.settle()[0] == "F1_forty_seconds"
    assert inventory.holds(run.state, "the_shard")
    (marker,) = [t for t in threads.active(run.state) if t["template"] == "grid_marker"]
    assert marker["created_day"] == 1 and marker["due_day"] == 8 and marker["sealed_by"] == "gift"
    assert run.holds({"quest_state": {"quest": "forty_seconds", "stage_at_least": 1}})
    run.go("ghost_alley")
    assert run.state.world_hour < 20
    run.wait_for("F2_lyra_reads_it")
    assert run.waits[-1][1] > 0
    assert run.holds({"flag": "shard_read"})
    run.go("club_noir")
    run.wait_for("H2_read_it")
    assert ("H1_the_registry", "buy_it") in run.answered
    assert run.moved("H1_the_registry", "credits") == -400
    assert run.holds({"flag": "floor87_named"})
    assert run.empty_deals == []


def test_frankie_reads_it_and_pays(neon, monkeypatch) -> None:
    from tests.neon_walks import Run, no_narrator

    no_narrator(monkeypatch)
    run = Run(seed=7, answers={"F3_frankie_reads_it": "let_him_read_it"})
    run.settle()
    run.go("club_noir")
    run.wait_for("F3_frankie_reads_it")
    assert run.holds({"flag": "nf_read_frankie"}) and run.holds({"flag": "shard_read"})
    assert run.moved("F3_frankie_reads_it", "credits") == 600
    assert run.moved("F3_frankie_reads_it", "heat") == 6
    assert run.empty_deals == []


def test_the_render_opens_the_toll(neon, monkeypatch) -> None:
    from tests.neon_walks import no_narrator

    no_narrator(monkeypatch)
    run = _opened("toll")
    assert "R1_the_angle_nobody_stood_at" in run.dealt
    assert run.holds({"flag": "render_proven"})
    assert run.value("standing_lyra") >= 15
    assert run.holds({"arc_unlocked": "the_toll"})
    assert run.empty_deals == []


def test_the_yard_and_the_anchor_open_the_gate_and_give_intel(neon, monkeypatch) -> None:
    from engine.game.locations import get_edge
    from tests.neon_walks import no_narrator

    no_narrator(monkeypatch)
    run = _opened("gate")
    assert get_edge("ripper_street", "synthsec_gridpoint") is None
    for card in ("Y1_the_crane_shift", "Y2_haul_the_chassis", "Y3_choose_the_buyer"):
        assert card in run.dealt, card
    assert ("Y3_choose_the_buyer", "sell_to_the_yard") in run.answered
    assert run.holds({"quest_completed": "yard_shift"})
    assert run.holds({"visited": "synthsec_gridpoint"}) and run.holds({"arc_unlocked": "the_gate"})
    s1 = run.dealt.index("S1_drink_where_he_drinks")
    assert run.dealt[s1 + 1:].count("S2_the_mast_reads_faces") == 1
    assert run.waits[-1][0] == "S1_drink_where_he_drinks"
    assert run.waits[-1][1] > 0                                           # a real wait for Dane, review M1
    assert run.arrival_hours[-1] < 20, run.arrival_hours                  # at the Anchor before 20:00
    assert run.holds({"flag": "gate_intel"})
    assert run.empty_deals == []


def test_the_tunnels_card_only(neon, monkeypatch) -> None:
    from engine.game import threads
    from engine.game.locations import is_known
    from tests.neon_walks import no_narrator

    no_narrator(monkeypatch)
    run = _opened("gate")
    _answer(run, "T1_say_the_number", "fifteen")
    assert not is_known(run.state, "the_undercroft")
    run.go("velvet_pit")
    run.wait_for("T1_say_the_number")
    assert [t for t in threads.active(run.state) if t["template"] == "ditas_cut"]
    assert run.holds({"flag": "dita_crewed"}) and run.holds({"flag": "nf_dita_recruited"})
    assert is_known(run.state, "the_undercroft")
    before = (run.state.world_day, run.state.world_hour)
    run.go("ripper_street")
    run.go("the_undercroft")
    dealt = run.dealt[-6:]
    assert "T2_the_rehearsal" in dealt and "T3_the_window" in dealt, dealt
    assert run.state.location_id == "the_undercroft"
    assert run.holds({"flag": "undercroft_mapped"}) and run.holds({"flag": "gate_option_tunnels"})
    assert before != (run.state.world_day, run.state.world_hour)
    assert run.empty_deals == []


#: The failed `N2` scans before one passes on the papers walk at seed 7 (v0.28.0 T9b fix round 1): pinned, so the
#: walk shows the fail-and-return path, not "eventually".
PAPER_RETRIES_AT_SEED_7 = 1


def test_the_papers_card_only(neon, monkeypatch) -> None:
    from tests.neon_walks import no_narrator

    no_narrator(monkeypatch)
    run = _opened("gate")
    run.go("velvet_pit")
    run.until({"npc_here": "rho"})
    run.buy("rho", "forged_id")
    run.go("neon_strip")
    assert ("N2_test_the_paper", "resolve") in run.answered
    # A failed check costs heat +6 and the stage waits for the next visit (the deck is repeatable). Since T9b the
    # roads' scenes roll checks on the same dice, and at this seed the first scan fails: the walk steps out and
    # back, and the fail-and-return path is pinned (the retries this seed takes, and each failure's price).
    retries = 0
    while not run.holds({"flag": "nf_id_tested"}):
        assert retries < 6, "the paper never passed its scan"
        run.go("the_grid")
        run.go("neon_strip")
        retries += 1
    scans = [(beat, moved) for card, beat, moved in run.log if card == "N2_test_the_paper"]
    assert retries == PAPER_RETRIES_AT_SEED_7, retries
    assert len(scans) == retries + 1, scans
    assert all(moved.get("heat") == 6 for _, moved in scans[:-1]), scans
    assert "heat" not in scans[-1][1], scans
    assert run.holds({"flag": "nf_id_tested"}) and run.holds({"flag": "gate_option_papers"})
    assert run.empty_deals == []


def test_collections_deals_k1_then_k2_without_a_walk(neon, monkeypatch) -> None:
    from engine.game import threads
    from tests.neon_walks import no_narrator

    no_narrator(monkeypatch)
    run = _opened("toll")
    _answer(run, "K2_the_arrangement", "take_the_marker")
    run.go("the_grid")
    run.until({"npc_here": "mira_vex"})
    while run.state.stats.gold >= 25:
        run.buy("mira_vex", "synth_food")
    assert run.state.stats.gold < 80
    place = run.state.location_id
    run.until({"flag": "collections_visited"}, max_hours=24 * 12)
    run.settle()
    assert run.state.location_id == place
    k1 = run.dealt.index("K1_hear_the_terms")
    assert run.dealt[k1 + 1:k1 + 2] == ["K2_the_arrangement"], run.dealt[k1:]
    (marker,) = [t for t in threads.active(run.state) if t["template"] == "collections_marker"]
    assert marker["due_day"] == marker["created_day"] + 4
    assert run.empty_deals == []


def test_the_courier_and_the_provenance(neon, monkeypatch) -> None:
    from tests.neon_walks import no_narrator

    no_narrator(monkeypatch)
    run = _opened("toll")
    _answer(run, "P2_return_or_resell", "resell_it")
    # C2's check is seed 7's: a fail costs heat +3 and the stage waits, its deck spent until the runner leaves
    # the alley and comes back ("once a visit", spec §4.4), so the walk steps out to Ripper Street and back.
    for _ in range(6):
        if "C3_who_gets_the_manifest" in run.dealt:
            break
        if run.state.location_id == "ghost_alley":
            run.go("ripper_street")
        run.go("ghost_alley")
    drops = [moved for card, _beat, moved in run.log if card == "C2_the_dead_drop"]
    assert all(moved.get("heat") == 3 for moved in drops[:-1]), drops    # each fail: heat +3, the stage waits
    assert "heat" not in drops[-1], drops                                 # the pass
    for card in ("C1_his_last_route", "C2_the_dead_drop", "C3_who_gets_the_manifest", "P1_authenticate"):
        assert card in run.dealt, card
    assert ("C3_who_gets_the_manifest", "to_synthsec") in run.answered
    assert run.moved("C3_who_gets_the_manifest", "rep:synthsec") == 10
    assert run.moved("C3_who_gets_the_manifest", "rep:ghost_net") == -5
    assert run.holds({"quest_completed": "the_dead_courier"})
    ghost = run.value("rep:ghost_net")
    run.go("velvet_pit")
    run.wait_for("P2_return_or_resell")
    assert run.moved("P2_return_or_resell", "credits") == 330
    assert run.moved("P2_return_or_resell", "rep:blackmarket") == 6
    assert run.holds({"quest_completed": "rho_settles_a_provenance"})
    assert run.value("rep:ghost_net") - ghost == 8                   # the quest's own, review m10
    assert run.empty_deals == []


def test_the_plaza_errand_the_door_and_the_intake_office(neon, monkeypatch) -> None:
    from engine.game import inventory
    from tests.neon_walks import no_narrator

    no_narrator(monkeypatch)
    run = _opened("toll")
    _answer(run, "Z2_paid_in_a_door", "the_door")
    _answer(run, "Z3_the_intake_office", "take_the_codes")
    run.go("omnicorp_plaza")
    if run.state.world_hour >= 9:
        run.until({"hour_between": [3, 9]})
    omni = run.value("rep:omnicorp")
    run.wait_for("Z1_the_errand")
    run.settle()
    assert ("Z2_paid_in_a_door", "the_door") in run.answered
    assert run.holds({"quest_completed": "plaza_wages"})
    assert run.value("rep:omnicorp") - omni == 21                    # +3, +4 and the quest's +14
    assert ("Z3_the_intake_office", "take_the_codes") in run.answered
    assert inventory.holds(run.state, "access_codes") and not inventory.holds(run.state, "floor87_pass")
    assert run.moved("Z3_the_intake_office", "heat") == 10
    assert run.empty_deals == []


def _slip_run(monkeypatch, answers=None):
    from engine.game import inventory
    from tests.neon_walks import Run, no_narrator

    no_narrator(monkeypatch)
    run = Run(seed=7, answers=answers)
    run.settle()
    run.until({"all": [{"npc_here": "mira_vex"}, {"hour_between": [10, 14]}]})
    for _ in range(6):                                                    # one run a day (repeats_per_day 1)
        receipt = run.work("courier_run")
        assert (receipt.get("result") or {}).get("worked"), receipt
        if inventory.holds(run.state, "grid_errand_slip") or "M3_the_favour_named" in run.dealt:
            return run
        run.until({"all": [{"min_day": run.state.world_day + 1}, {"npc_here": "mira_vex"},
                           {"hour_between": [10, 14]}]}, max_hours=30)
    raise AssertionError("no courier run handed over a slip in six days")


def test_mira_names_the_favour_only_with_the_slip(neon, monkeypatch) -> None:
    from engine.game import inventory, threads

    run = _slip_run(monkeypatch, {"M3_the_favour_named": "settle_it"})
    assert run.dealt.count("M3_the_favour_named") == 1                # dealt on the turn the slip arrived
    assert ("M3_the_favour_named", "settle_it") in run.answered
    assert not [t for t in threads.active(run.state) if t["template"] == "grid_marker"]
    assert not inventory.holds(run.state, "grid_errand_slip")
    assert run.moved("M3_the_favour_named", "standing_mira") == 5
    assert run.moved("M3_the_favour_named", "rep:blackmarket") == 4
    assert run.empty_deals == []


def test_m3_is_not_dealt_without_the_slip(neon) -> None:
    from engine.content import director
    from engine.game import inventory

    state = neon
    _sealed(state, "grid_marker")
    _at(state, "the_grid", 12)
    assert director.due(state)[0] != "m3_the_favour_named"
    inventory.grant(state, "grid_errand_slip", 1)
    assert director.due(state)[0] == "m3_the_favour_named"


def test_m2_lowers_heat_by_seven_for_500(neon) -> None:
    from engine.content import director

    state = neon
    _apply(state, {"type": "value", "name": "standing_mira", "delta": 15 - _value(state, "standing_mira")})
    _apply(state, {"type": "value", "name": "heat", "delta": 30 - _value(state, "heat")})
    _set_gold(state, 600)
    _at(state, "the_grid", 12)
    _apply(state, {"type": "value", "name": "heat", "delta": 30 - _value(state, "heat")})
    assert director.due(state)[0] == "m2_a_name_off_a_list"
    director.begin(state, "m2_a_name_off_a_list")
    assert director.resolve(state, chosen="pay_her")["ok"]
    assert _value(state, "heat") == 23 and state.stats.gold == 100


#: Patron deck -> (person, place, hour, faction, offer, commission).
PATRONS = {
    "o1_the_quiet_floor_commission": ("celine_dorr", "omnicorp_plaza", 12, "omnicorp", 25, "commission_omnicorp"),
    "o2_the_beta_commission": ("ifeoma_okonkwo", "omnicorp_plaza", 12, "neotech", 25, "commission_neotech"),
    "o3_the_standing_order_commission": ("odalys_bright", "synthsec_gridpoint", 12, "synthsec", 25,
                                         "commission_synthsec"),
    "o4_the_house_commission": ("rho", "velvet_pit", 20, "blackmarket", 25, "commission_blackmarket"),
    "o5_the_wire_commission": ("lyra_vance", "ghost_alley", 21, "ghost_net", 25, "commission_ghost_net"),
    "o6_the_long_quiet_commission": ("the_archivist", "deepstate_bunker", 12, "deepstate", 20,
                                     "commission_deepstate"),
}


def _due_here(state, deck_id: str) -> bool:
    from engine.game.quests import evaluate_condition
    from engine.content import deck

    return bool(evaluate_condition(state, deck.load_deck(deck_id).when))


@pytest.mark.parametrize("deck_id", sorted(PATRONS))
def test_each_patron_card_is_dealt_only_with_its_person_its_offer_and_floor_87(neon, deck_id: str) -> None:
    from engine.content import director
    from engine.game import reputation, threads

    state = neon
    person, place, hour, faction, offer, commission = PATRONS[deck_id]
    away = {"celine_dorr": 3, "ifeoma_okonkwo": 3, "rho": 8, "lyra_vance": 9, "odalys_bright": 3}

    def rep_to(score: int) -> None:
        _apply(state, {"type": "reputation", "faction": faction, "delta": score - reputation.get(state, faction)})

    _at(state, place, hour)
    rep_to(offer)
    assert not _due_here(state, deck_id)                              # Floor 87 unnamed
    _apply(state, {"type": "flag", "flag": "floor87_named"})
    assert _due_here(state, deck_id)
    rep_to(offer - 1)
    assert not _due_here(state, deck_id)                              # one under the offer
    rep_to(offer)
    if person in away:
        _at(state, place, away[person])
        assert not _due_here(state, deck_id)                          # the person away
        _at(state, place, hour)
        rep_to(offer)
    else:
        state.location_id = "synthsec_gridpoint"
        assert not _due_here(state, deck_id)
        state.location_id = place
    assert _due_here(state, deck_id)
    director.end(state)
    director.begin(state, deck_id)
    assert director.resolve(state, chosen="take_it")["ok"]
    assert [t for t in threads.active(state) if t["template"] == commission]
    assert not _due_here(state, deck_id)                              # the commission already held


def test_the_bunker_finds_the_cool_and_refuses_the_hot(neon, monkeypatch) -> None:
    from engine.game.engine import GameEngine
    from engine.game.locations import is_known, road_refusal
    from tests.neon_walks import Run, no_narrator

    cool_words = "The door that is not on any map does not open for anyone the city is still looking at."
    hostile_words = "DeepState has resolved you as a hostile variable."

    # A runner who has never been inside, at heat 41: no road, no place.
    stranger = Run(seed=7)
    assert not is_known(stranger.state, "deepstate_bunker")              # before gate_intel
    stranger.state.location_id = "synthsec_gridpoint"
    _apply(stranger.state, {"type": "flag", "flag": "gate_intel"})
    _apply(stranger.state, {"type": "value", "name": "heat", "delta": 41 - stranger.value("heat")})
    assert not is_known(stranger.state, "deepstate_bunker")
    assert "deepstate_bunker" not in stranger._roads()
    assert not GameEngine(stranger.state).move_to("deepstate_bunker").success

    no_narrator(monkeypatch)
    run = _opened("gate")
    run.go("synthsec_gridpoint")
    _apply(run.state, {"type": "value", "name": "heat", "delta": 40 - run.value("heat")})
    assert run.value("rep:deepstate") >= -30
    assert is_known(run.state, "deepstate_bunker")
    run.go("deepstate_bunker")
    assert run.holds({"quest_completed": "heat_forty"}) and run.holds({"flag": "bunker_entered"})
    # Review M2: standing inside, hot and hostile, the way out is open (spec §3.4).
    _apply(run.state, {"type": "value", "name": "heat", "delta": 41 - run.value("heat")})
    _apply(run.state, {"type": "reputation", "faction": "deepstate", "delta": -31 - run.value("rep:deepstate")})
    assert road_refusal(run.state, "deepstate_bunker", "synthsec_gridpoint") == ""
    run.go("synthsec_gridpoint")                                          # the way out is open
    _apply(run.state, {"type": "reputation", "faction": "deepstate", "delta": 0 - run.value("rep:deepstate")})

    _apply(run.state, {"type": "value", "name": "heat", "delta": 41 - run.value("heat")})
    assert road_refusal(run.state, "synthsec_gridpoint", "deepstate_bunker") == cool_words
    assert "deepstate_bunker" not in run._roads()
    refused = GameEngine(run.state).move_to("deepstate_bunker")
    assert not refused.success and refused.message == cool_words
    assert is_known(run.state, "deepstate_bunker")                       # visited: still known

    _apply(run.state, {"type": "value", "name": "heat", "delta": 40 - run.value("heat")})
    _apply(run.state, {"type": "reputation", "faction": "deepstate", "delta": -31 - run.value("rep:deepstate")})
    assert road_refusal(run.state, "synthsec_gridpoint", "deepstate_bunker") == hostile_words


def test_the_undercroft_window(neon) -> None:
    from engine.game.locations import road_refusal
    from engine.world.world_sim import WorldSim

    state = neon
    window = "Dita has not marked the window. The undercroft forgives nothing you have not walked."
    sky = "Storm over the Shadow zone. Nothing crosses until it clears."
    assert road_refusal(state, "the_undercroft", "shadow_crossing") == window
    assert road_refusal(state, "shadow_crossing", "the_undercroft") == ""
    _apply(state, {"type": "flag", "flag": "undercroft_mapped"})
    assert road_refusal(state, "the_undercroft", "shadow_crossing") == ""
    for event_id in ("rain", "acid_rain", "storm"):
        WorldSim.on_tick(state, hours=0.0, force=[event_id])
    assert {"rain", "acid_rain", "storm"} <= {str(e.get("event_id")) for e in state.world_events}
    assert road_refusal(state, "the_undercroft", "shadow_crossing") == sky
    assert road_refusal(state, "shadow_crossing", "the_undercroft") == ""
    _apply(state, {"type": "flag", "flag": "undercroft_mapped", "value": False})
    assert road_refusal(state, "the_undercroft", "shadow_crossing") == window
    assert road_refusal(state, "shadow_crossing", "the_undercroft") == ""


def test_the_undercroft_replaces_the_ripper_road() -> None:
    raw = yaml.safe_load((REPO / "games/neon-city/data/world/locations.yaml").read_text(encoding="utf-8"))
    places = raw["locations"]
    assert "synthsec_gridpoint" not in places["ripper_street"]["connections"]
    assert "ripper_street" not in places["synthsec_gridpoint"]["connections"]
    under = places["the_undercroft"]
    assert under["secret"] is True and under["ring"] == 1
    assert {k: (v["hours"], v["danger_dc"]) for k, v in under["connections"].items()} == {
        "ripper_street": (1, 12), "shadow_crossing": (3, 12)}
    assert (places["ripper_street"]["connections"]["the_undercroft"]["hours"],
            places["shadow_crossing"]["connections"]["the_undercroft"]["hours"]) == (1, 3)
    wire = yaml.safe_load((REPO / "games/neon-city/data/encounters/wire.yaml").read_text(encoding="utf-8"))
    rows = {r["id"]: r for r in wire["encounters"]}
    assert sorted(rows["undercroft_squatters"]["triggers"]["edges"]) == sorted([
        "ripper_street>the_undercroft", "the_undercroft>ripper_street",
        "the_undercroft>shadow_crossing", "shadow_crossing>the_undercroft"])
    assert {"the_undercroft>shadow_crossing", "shadow_crossing>the_undercroft"} <= set(
        rows["acid_bite"]["triggers"]["edges"])
    for path in (REPO / "games/neon-city/data/encounters").glob("*.yaml"):
        for row in yaml.safe_load(path.read_text(encoding="utf-8")).get("encounters") or []:  # rules.yaml: none
            edges = set((row.get("triggers") or {}).get("edges") or [])
            assert not edges & {"ripper_street>synthsec_gridpoint", "synthsec_gridpoint>ripper_street"}, row["id"]


def test_walking_into_noir_costs_nothing_until_the_runner_says_so(neon, monkeypatch) -> None:
    """Review M4 (ruling): F3 offers `not_yet`, so a runner at Noir with the shard unread is not made
    Frankie's reader by walking in; declined, it is dealt again on a later visit."""
    from tests.neon_walks import Run, no_narrator

    no_narrator(monkeypatch)
    run = Run(seed=7)
    run.settle()
    run.go("club_noir")
    run.wait_for("F3_frankie_reads_it")
    assert ("F3_frankie_reads_it", "not_yet") in run.answered
    assert run.moved("F3_frankie_reads_it", "heat") == 0 and run.moved("F3_frankie_reads_it", "credits") == 0
    assert not run.holds({"flag": "nf_read_frankie"}) and not run.holds({"flag": "shard_read"})
    first = run.dealt.count("F3_frankie_reads_it")
    run.settle()
    assert run.dealt.count("F3_frankie_reads_it") == first                # once a visit
    run.go("neon_strip")
    run.go("club_noir")
    run.wait_for("F3_frankie_reads_it")
    assert run.dealt.count("F3_frankie_reads_it") == first + 1            # dealt again on the next visit



# ---------------------------------------------------------------------------
# v0.28.0 T6: Decks II -- the wire, the descent, the appointment (spec §3.4, §4.3-§4.5)
# ---------------------------------------------------------------------------

#: The Act III decks (T6's table): deck id -> (kind, has a `not_yet`).
ACT_THREE: dict[str, tuple[str, bool]] = {
    "g1_the_mast": ("menu", True), "g2_show_the_paper": ("menu", True),
    "v1_the_manifest_feed": ("sequence", False), "v2_bring_him_the_answer": ("sequence", False),
    "b1_the_review_desk": ("menu", True), "o3_the_standing_order_commission": ("menu", True),
    "x2_hands_on_the_winch": ("sequence", False), "l1_the_doors": ("menu", True),
    "ap1_the_minute": ("menu", False), "ap2_wherever_you_stand": ("menu", False),
}


def test_the_act_three_decks_are_the_table() -> None:
    decks = _decks()
    assert set(ACT_THREE) <= set(decks), sorted(set(ACT_THREE) - set(decks))
    for deck_id, (kind, not_yet) in ACT_THREE.items():
        (card,) = decks[deck_id]["cards"]
        assert ("menu" in card["tags"]) == (kind == "menu"), deck_id
        beats = [b["id"] for b in card["beats"]]
        assert ("not_yet" in beats) == not_yet, (deck_id, beats)
        if kind == "sequence":
            assert len(beats) == 1, (deck_id, beats)
        else:
            assert card["text"].rstrip().endswith("MENU -- resolve exactly the beat the player chose."), deck_id
        assert decks[deck_id].get("repeatable", False) is (deck_id not in ("ap1_the_minute", "ap2_wherever_you_stand")), deck_id
        for b in card["beats"]:
            for branch in ("on_pass", "on_fail"):
                assert len(((b.get("gate") or {}).get(branch) or {}).get("effects") or []) <= 4, (deck_id, b["id"])
    appointment = [b["id"] for b in decks["ap1_the_minute"]["cards"][0]["beats"]]
    assert appointment == ["keep_it", "break_the_pattern", "send_the_proxy", "give_it_nothing"]
    assert [b["id"] for b in decks["ap2_wherever_you_stand"]["cards"][0]["beats"]] == appointment
    assert "place" not in str(decks["ap2_wherever_you_stand"]["when"]) and "at_location" not in str(
        decks["ap2_wherever_you_stand"]["when"])


def test_no_act_three_stage_is_left_to_the_narrator() -> None:
    """Spec §4.5: the stages the T6 cards carry lose their narrative flags (the card writes them)."""
    base = REPO / "games/neon-city/data/quests"
    for rel, stages in (("the_gate/what_the_trucks_carry.yaml", {"crack_a_manifest"}),
                        ("the_count/keys_and_hands.yaml", {"the_hands"}),
                        ("the_count/the_appointment.yaml", {"one_night_one_choice"}),
                        ("the_count/the_descent.yaml", {"the_doors"})):
        quest = yaml.safe_load((base / rel).read_text(encoding="utf-8"))
        seen = {s["id"] for s in quest["stages"] if "narrative_flags" not in s}
        assert stages <= seen, (rel, sorted(stages - seen))
    trucks = yaml.safe_load((base / "the_gate/what_the_trucks_carry.yaml").read_text(encoding="utf-8"))
    (answer,) = [s for s in trucks["stages"] if s["id"] == "bring_him_the_answer"]
    assert answer["narrative_flags"] == ["nf_dane_told"]                 # spec §4.1 keeps it: V2 adds no effect


def _gate_stands(state, *, heat: float, wire: bool = True) -> None:
    state.location_id = "synthsec_gridpoint"
    _apply(state, {"type": "value", "name": "heat", "delta": heat - _value(state, "heat")})
    _apply(state, {"type": "flag", "flag": "wire_open", "value": wire})


def test_the_wire_refuses_in_its_own_words(neon) -> None:
    from engine.game.engine import GameEngine
    from engine.game.intents import _travel
    from engine.game.locations import road_refusal
    from engine.world.world_sim import WorldSim

    papers = "The checkpoint passes paper, a corporal's four seconds, or nobody."
    mast = "The mast reads faces, and yours is on a list tonight."
    sky = "Storm over the Shadow zone. Nothing crosses until it clears."

    def refused(state, words: str) -> None:
        assert road_refusal(state, "synthsec_gridpoint", "shadow_crossing") == words
        assert "shadow_crossing" not in {t for t, _ in _travel(state).options}
        out = GameEngine(state).move_to("shadow_crossing")
        assert not out.success and out.message == words, out
        assert road_refusal(state, "shadow_crossing", "synthsec_gridpoint") == ""     # the way back is open

    state = neon
    _gate_stands(state, heat=0, wire=False)
    refused(state, papers)
    _gate_stands(state, heat=70)
    refused(state, mast)
    _gate_stands(state, heat=69)                                      # one under the mast's line (review m4)
    assert road_refusal(state, "synthsec_gridpoint", "shadow_crossing") == ""
    assert "shadow_crossing" in {t for t, _ in _travel(state).options}
    _gate_stands(state, heat=0)
    for event_id in ("rain", "acid_rain", "storm"):
        WorldSim.on_tick(state, hours=0.0, force=[event_id])
    refused(state, sky)


def test_the_descent_wants_codes_and_hands(neon) -> None:
    from engine.game import inventory
    from engine.game.engine import GameEngine
    from engine.game.intents import _travel
    from engine.game.locations import road_refusal

    state = neon
    state.location_id = "the_lift"
    codes = "The doors want codes."
    hands = "The winch wants three pairs of hands. Nobody descends alone."
    assert road_refusal(state, "the_lift", "core_hall") == codes
    inventory.grant(state, "access_codes", 1)
    assert road_refusal(state, "the_lift", "core_hall") == hands
    assert "core_hall" not in {t for t, _ in _travel(state).options}
    out = GameEngine(state).move_to("core_hall")
    assert not out.success and out.message == hands
    _apply(state, {"type": "flag", "flag": "crew_committed"})
    assert road_refusal(state, "the_lift", "core_hall") == ""
    assert "core_hall" in {t for t, _ in _travel(state).options}


def test_a_resumed_run_is_never_offered_a_refused_road(neon) -> None:
    """Review I3: `resume_opening`'s roads read `road_refusal`, so the Grid Point offers no way out through
    the wire to a run without `wire_open` (the Bunker, unknown here, leaves the plaza and the crossing)."""
    from engine.memory.ledger import StoryLedger
    from engine.scenes.default_state import resume_opening

    state = neon
    _gate_stands(state, heat=0, wire=False)
    targets = {(c.get("intent") or {}).get("target") for c in resume_opening(state, StoryLedger())["choices"]}
    assert "shadow_crossing" not in targets and "omnicorp_plaza" in targets
    _apply(state, {"type": "flag", "flag": "wire_open"})
    targets = {(c.get("intent") or {}).get("target") for c in resume_opening(state, StoryLedger())["choices"]}
    assert "shadow_crossing" in targets


def _forced_check(monkeypatch, passes: bool) -> None:
    """A check that comes out as the test says (a +/-100 circumstance on the engine's own roll)."""
    from engine.game import checks

    real = getattr(checks.resolve, "real", checks.resolve)

    def resolve(state, skill, difficulty="standard", **kw):
        return real(state, skill, difficulty, **{**kw, "extra_mod": 100 if passes else -100})
    resolve.real = real
    monkeypatch.setattr(checks, "resolve", resolve)


def _dealt(state, deck_id: str, beat: str) -> dict:
    from engine.content import director

    director.end(state)
    director.begin(state, deck_id)
    if "menu" in director.current_card(state).tags:
        return director.resolve(state, chosen=beat)
    return director.resolve(state)                                       # a sequence card's one beat


def _offered(state, deck_id: str) -> list[str]:
    from engine.content import director

    director.end(state)
    director.begin(state, deck_id)
    return [o["id"] for o in director.options(state)]


def _count_open(state) -> None:
    from engine.game.quests import QuestEngine

    _apply(state, {"type": "flag", "flag": "gate_option_tunnels"})
    QuestEngine.unlock_arcs(state)
    assert "the_count" in state.arcs_unlocked


def test_danes_arrangement_is_settled_only_by_four_seconds(neon) -> None:
    from engine.game import threads

    state = neon
    _count_open(state)
    dane = _sealed(state, "danes_arrangement")
    _at(state, "synthsec_gridpoint", 12)
    _apply(state, {"type": "value", "name": "heat", "delta": 30 - _value(state, "heat")})
    standing = _value(state, "standing_dane")
    assert _due_here(state, "g1_the_mast")
    assert not threads.can_discharge(state, dane)                       # before G1
    assert _offered(state, "g1_the_mast") == ["four_seconds", "not_yet"]
    assert state.flags.get("wire_open") is not True
    assert _dealt(state, "g1_the_mast", "four_seconds")["ok"]
    assert state.flags.get("wire_open") and state.flags.get("dane_window_used")
    (row,) = [t for t in state.threads if t["template"] == "danes_arrangement"]
    assert row["status"] == threads.STATUS_DISCHARGED                    # kept, not broken
    assert _value(state, "heat") == 24
    assert _value(state, "standing_dane") - standing == 8
    assert not _due_here(state, "g1_the_mast")                           # wire_open set: the deck falls


def test_holding_danes_arrangement_opens_the_count_and_deals_g1(neon) -> None:
    """The arrangement is a way through (the wire's refusal and the storyteller's law say so): a live one
    opens `the_count` with no gate option, and a settled one does not."""
    from engine.game import threads
    from engine.game.quests import QuestEngine

    state = neon
    QuestEngine.unlock_arcs(state)
    assert "the_count" not in state.arcs_unlocked
    _sealed(state, "danes_arrangement")
    QuestEngine.unlock_arcs(state)
    assert "the_count" in state.arcs_unlocked
    _at(state, "synthsec_gridpoint", 12)
    assert _due_here(state, "g1_the_mast")                               # B1 shares the gate and deals first
    assert _dealt(state, "g1_the_mast", "four_seconds")["ok"] and state.flags.get("wire_open")
    other = _fresh()
    _sealed(other, "danes_arrangement")
    _apply(other, {"type": "flag", "flag": "dane_window_used"})
    other.location_id = "synthsec_gridpoint"
    assert threads.discharge(other, [t for t in other.threads if t["template"] == "danes_arrangement"][0]["id"])["ok"]
    QuestEngine.unlock_arcs(other)
    assert "the_count" not in other.arcs_unlocked                        # a settled arrangement is no door


def test_the_other_two_ways_through_never_settle_danes_arrangement(neon, monkeypatch) -> None:
    """Review m5: `nothing_left_to_guard` and `show_it` write `wire_open` too, and neither settles the
    arrangement (only `four_seconds` writes `dane_window_used`)."""
    from engine.game import inventory, threads

    state = neon
    _count_open(state)
    dane = _sealed(state, "danes_arrangement")
    _apply(state, {"type": "flag", "flag": "gate_option_dane"})
    _at(state, "synthsec_gridpoint", 12)
    assert _offered(state, "g1_the_mast") == ["four_seconds", "nothing_left_to_guard", "not_yet"]
    assert _dealt(state, "g1_the_mast", "nothing_left_to_guard")["ok"]
    assert state.flags.get("wire_open") and not state.flags.get("dane_window_used")
    assert not threads.can_discharge(state, dane)

    other = _fresh()
    other_dane = _sealed(other, "danes_arrangement")
    _apply(other, {"type": "flag", "flag": "gate_option_papers"})
    inventory.grant(other, "forged_id", 1)
    _at(other, "synthsec_gridpoint", 12)
    _forced_check(monkeypatch, True)
    assert _due_here(other, "g2_show_the_paper")
    assert _dealt(other, "g2_show_the_paper", "show_it")["ok"]
    assert other.flags.get("wire_open") and not other.flags.get("dane_window_used")
    assert not threads.can_discharge(other, other_dane)


def test_g2_pays_for_the_paper_either_way(neon, monkeypatch) -> None:
    from engine.game import inventory

    for passes, heat in ((True, 3), (False, 12)):
        state = _fresh()
        _apply(state, {"type": "flag", "flag": "gate_option_papers"})
        inventory.grant(state, "forged_id", 1)
        _at(state, "synthsec_gridpoint", 12)
        before = _value(state, "heat")
        _forced_check(monkeypatch, passes)
        assert _offered(state, "g2_show_the_paper") == ["show_it", "not_yet"]
        assert _dealt(state, "g2_show_the_paper", "show_it")["ok"]
        assert bool(state.flags.get("wire_open")) is passes
        assert not inventory.holds(state, "forged_id")
        assert _value(state, "heat") - before == heat
    gone = _fresh()
    _apply(gone, {"type": "flag", "flag": "gate_option_papers"})
    inventory.grant(gone, "forged_id", 1)
    _at(gone, "synthsec_gridpoint", 22)                                  # the checkpoint is shut at night
    assert not _due_here(gone, "g2_show_the_paper")
    _at(gone, "synthsec_gridpoint", 12)
    assert _due_here(gone, "g2_show_the_paper")
    _apply(gone, {"type": "flag", "flag": "gate_option_papers", "value": False})
    assert not _due_here(gone, "g2_show_the_paper")


def test_the_manifest_feed_and_the_answer(neon, monkeypatch) -> None:
    from engine.game import inventory
    from engine.game.quests import QuestEngine

    state = neon
    _apply(state, {"type": "flag", "flag": "gate_intel"})
    state.arcs_unlocked.append("the_gate")                               # open since the yard (arcs.yaml)
    for _ in range(3):
        QuestEngine.evaluate(state)
    assert (state.quests.get("what_the_trucks_carry") or {}).get("status") == "active", state.quests
    inventory.grant(state, "patrol_log", 2)
    state.location_id = "synthsec_gridpoint"
    for _ in range(3):
        QuestEngine.evaluate(state)
    assert state.quests["what_the_trucks_carry"]["stage_index"] == 1
    assert _due_here(state, "v1_the_manifest_feed")
    before = _value(state, "heat")
    _forced_check(monkeypatch, False)
    assert _dealt(state, "v1_the_manifest_feed", "crack_the_feed")["ok"]
    assert _value(state, "heat") - before == 8 and not state.flags.get("nf_manifest_cracked")
    assert _due_here(state, "v1_the_manifest_feed")                      # the stage waits
    _forced_check(monkeypatch, True)
    assert _dealt(state, "v1_the_manifest_feed", "crack_the_feed")["ok"]
    assert state.flags.get("nf_manifest_cracked")
    for _ in range(3):
        QuestEngine.evaluate(state)
    assert inventory.holds(state, "truck_manifest")
    assert state.quests["what_the_trucks_carry"]["stage_index"] == 2
    _at(state, "synthsec_gridpoint", 12)
    assert _due_here(state, "v2_bring_him_the_answer")
    assert _dealt(state, "v2_bring_him_the_answer", "tell_him")["ok"]
    assert state.flags.get("nf_dane_told")
    for _ in range(3):
        QuestEngine.evaluate(state)
    assert (state.quests.get("what_the_trucks_carry") or {}).get("status") == "completed"


def test_the_review_desk_takes_one_statement(neon) -> None:
    from engine.game import reputation

    state = neon
    _at(state, "synthsec_gridpoint", 12)
    assert _due_here(state, "b1_the_review_desk")
    synth, ghost = reputation.get(state, "synthsec"), reputation.get(state, "ghost_net")
    assert _offered(state, "b1_the_review_desk") == ["give_a_statement", "not_yet"]
    assert _dealt(state, "b1_the_review_desk", "give_a_statement")["ok"]
    assert reputation.get(state, "synthsec") - synth == 8 and reputation.get(state, "ghost_net") - ghost == -3
    assert state.flags.get("synthsec_statement")
    assert not _due_here(state, "b1_the_review_desk")
    _at(state, "synthsec_gridpoint", 3)
    assert not _due_here(state, "b1_the_review_desk")


def test_o3_is_dealt_only_with_bright_her_offer_and_floor_87(neon) -> None:
    test_each_patron_card_is_dealt_only_with_its_person_its_offer_and_floor_87(
        neon, "o3_the_standing_order_commission")


def test_l1_is_dealt_at_the_lift_with_codes_and_hands(neon) -> None:
    """Plan decision 11: `L1` lands in T6; from T7 its deck also reads its door's gate (T6 review I1)."""
    from engine.game import endings, inventory

    state = neon
    _at(state, "the_lift", 12)
    for flag in ("lift_reached", "appointment_broken"):
        _apply(state, {"type": "flag", "flag": flag})
    assert not _due_here(state, "l1_the_doors")
    inventory.grant(state, "access_codes", 1)
    assert not _due_here(state, "l1_the_doors")                          # no crew
    _apply(state, {"type": "flag", "flag": "crew_committed"})
    assert _due_here(state, "l1_the_doors")
    assert _offered(state, "l1_the_doors") == ["walk_away", "not_yet"]
    assert _dealt(state, "l1_the_doors", "not_yet")["ok"]
    assert endings.locked(state) == endings.NONE_ID and not state.flags.get("nf_walk_away")
    state.location_id = "shadow_crossing"
    assert not _due_here(state, "l1_the_doors")


def test_x2_swears_the_crew_on_two_of_four(neon) -> None:
    flags = ("dita_crewed", "danes_arrangement", "anchor_family", "lyra_crewed")
    pairs = [(a, b) for i, a in enumerate(flags) for b in flags[i + 1:]]
    assert len(pairs) == 6
    for a, b in pairs:
        state = _fresh()
        state.location_id = "the_lift"
        _apply(state, {"type": "flag", "flag": "lift_reached"})
        _apply(state, {"type": "item", "item_id": "access_codes", "name": "Lift Access Codes", "qty": 1})
        from engine.game.quests import QuestEngine

        _count_open(state)
        for _ in range(3):
            QuestEngine.evaluate(state)
        assert state.quests["keys_and_hands"]["stage_index"] == 1, state.quests["keys_and_hands"]
        _apply(state, {"type": "flag", "flag": a})
        assert not _due_here(state, "x2_hands_on_the_winch"), (a, "alone")
        _apply(state, {"type": "flag", "flag": b})
        assert _due_here(state, "x2_hands_on_the_winch"), (a, b)
        assert _dealt(state, "x2_hands_on_the_winch", "hands_on")["ok"]
        assert state.flags.get("crew_committed") and state.flags.get("nf_crew_sworn"), dict(state.flags)
        for _ in range(3):
            QuestEngine.evaluate(state)
        assert (state.quests["keys_and_hands"] or {}).get("status") == "completed", (a, b)


def _the_four_answers(beat: str) -> dict[str, bool]:
    return {"keep_it": "appointment_kept", "break_the_pattern": "appointment_broken",
            "send_the_proxy": "appointment_proxy", "give_it_nothing": "appointment_missed"}[beat]


@pytest.mark.parametrize("deck_id", ["ap1_the_minute", "ap2_wherever_you_stand"])
def test_each_appointment_answer_writes_its_flag_and_resolves_it(neon, deck_id: str) -> None:
    from engine.game import inventory

    for beat in ("keep_it", "break_the_pattern", "send_the_proxy", "give_it_nothing"):
        state = _fresh()
        if deck_id == "ap1_the_minute":
            _apply(state, {"type": "flag", "flag": "lift_reached"})
            _at(state, "the_lift", 12)
        else:
            _apply(state, {"type": "flag", "flag": "timestamp_due"})
        assert _due_here(state, deck_id)
        assert "send_the_proxy" not in _offered(state, deck_id)         # only with the effigy
        inventory.grant(state, "proxy_effigy", 1)
        assert _offered(state, deck_id) == ["keep_it", "break_the_pattern", "send_the_proxy", "give_it_nothing"]
        assert _dealt(state, deck_id, beat)["ok"]
        assert state.flags.get(_the_four_answers(beat)) and state.flags.get("appointment_resolved"), beat
        assert inventory.holds(state, "proxy_effigy") is (beat != "send_the_proxy"), beat
        assert not _due_here(state, deck_id)
        assert not _due_here(state, "ap2_wherever_you_stand" if deck_id == "ap1_the_minute" else "ap1_the_minute")


def test_the_appointment_at_the_lift_and_wherever_the_file_finds_you(neon) -> None:
    from engine.content import director
    from engine.game.clock import advance_time
    from engine.game.quests import QuestEngine

    # At the lift: reaching it deals AP1 (the quest starts on `lift_reached`), and AP2 never follows it.
    state = neon
    _count_open(state)
    _apply(state, {"type": "flag", "flag": "lift_reached"})
    _at(state, "the_lift", 12)
    for _ in range(3):
        QuestEngine.evaluate(state)
    assert (state.quests.get("the_appointment") or {}).get("status") == "active"
    assert director.due(state)[0] == "ap1_the_minute"
    assert _dealt(state, "ap1_the_minute", "keep_it")["ok"]
    for _ in range(3):
        QuestEngine.evaluate(state)
    assert state.quests["the_appointment"]["status"] == "completed"
    for _ in range(60):
        if state.flags.get("timestamp_due"):
            break
        _fed(state)
        advance_time(state, 12.0)
    assert state.flags.get("timestamp_due")
    director.end(state)
    director.ensure_scene(state)
    assert not (director.active(state) and director.current_card(state).id.startswith("AP"))
    assert not _due_here(state, "ap2_wherever_you_stand")

    # Elsewhere: the clock's beat owes AP2 the turn `timestamp_due` is set, wherever the runner stands.
    other = _fresh()
    _count_open(other)
    other.location_id = "neon_strip"
    for _ in range(80):
        if other.flags.get("timestamp_due"):
            break
        _fed(other)
        advance_time(other, 12.0)
    assert other.flags.get("timestamp_due")
    assert any(str(e.get("event_id")) == "forced_scene:ap2_wherever_you_stand" for e in other.world_events)
    assert not other.flags.get("appointment_resolved")
    assert director.due(other) == ("ap2_wherever_you_stand", "", "forced")        # the force, not the schedule
    director.ensure_scene(other)
    assert director.current_card(other).id == "AP2_wherever_you_stand"
    assert "send_the_proxy" not in [o["id"] for o in director.options(other)]
    assert director.resolve(other, chosen="break_the_pattern")["ok"]
    assert other.flags.get("appointment_broken") and other.flags.get("appointment_resolved")


def test_act_three_card_only(neon, monkeypatch) -> None:
    """From the opened gate: two crew, the window, a ration, the codes, the dark ground, the lift; the winch,
    the minute and the doors on cards, then the road down."""
    from engine.game import endings, inventory
    from tests.neon_walks import no_narrator, open_the_lift

    no_narrator(monkeypatch)
    # The Plaza is on the road to the Grid Point, so the errand's door and the intake office are walked there.
    run = _opened("gate", {"Z2_paid_in_a_door": "the_door", "Z3_the_intake_office": "take_the_codes"})
    run.answer("AP1_the_minute", "keep_it")
    open_the_lift(run)
    assert run.state.world_day < 21, run.state.world_day
    assert run.holds({"flag": "dita_crewed"}) and run.holds({"flag": "anchor_family"})
    assert "T2_the_rehearsal" in run.dealt and "T3_the_window" in run.dealt
    assert "X1_plan_it_in_a_bar" in run.dealt and "Z3_the_intake_office" in run.dealt
    run.settle()
    at_lift = run.dealt[run.arrived:]
    # The appointment kept, so the walk away is shut and `L1` is not dealt (T6 review I1).
    assert at_lift == ["AP1_the_minute", "X2_hands_on_the_winch"], at_lift   # without leaving
    assert ("AP1_the_minute", "keep_it") in run.answered and "L1_the_doors" not in run.dealt
    assert run.holds({"flag": "crew_committed"}) and run.holds({"flag": "appointment_kept"})
    assert run.holds({"quest_completed": "keys_and_hands"}) and run.holds({"quest_completed": "the_appointment"})
    assert run.state.location_id == "the_lift" and not run.holds({"flag": "nf_walk_away"})
    run.go("core_hall")
    assert run.holds({"quest_completed": "the_descent"})
    assert run.holds({"quest_state": {"quest": "who_holds_the_pen", "status": "active"}})
    run.settle()                                                         # the quest opened on the turn's close
    # The pen (T7): this runner crossed the dark ground cool, proved the render and holds no patron, so the
    # one pen open is the cutter; the pen offers it alone (the fail-forward only when no pen is).
    assert run.dealt[-1] == "C9_the_pen" and run.answered[-1] == ("C9_the_pen", "cut_it")
    assert endings.locked(run.state) == "blackout" and endings.module_ran(run.state) == "blackout"
    assert run.holds({"flag": "nf_pen_cut"}) and run.holds({"quest_completed": "who_holds_the_pen"})
    assert inventory.holds(run.state, "access_codes")
    assert run.empty_deals == []


# -- v0.28.0 T7: nine endings, each at its own door (spec §4.1-§4.3, §4.7, §5.7) ------------------------

#: The seven pens on `C9_the_pen`: beat -> (the ending it locks, the journal flag it writes).
SEVEN_PENS = {
    "sign_for_the_towers": ("quiet_floor", "nf_pen_sign"),
    "hand_it_to_the_trial": ("beta_city", "nf_pen_sign"),
    "hand_it_to_the_desk": ("standing_order", "nf_pen_sign"),
    "price_it_by_the_query": ("house_rules", "nf_pen_broadcast"),
    "publish_it": ("open_signal", "nf_pen_broadcast"),
    "shelf_it": ("long_quiet", "nf_pen_shelf"),
    "cut_it": ("blackout", "nf_pen_cut"),
}
NINE = {"quiet_floor", "beta_city", "standing_order", "open_signal", "house_rules", "long_quiet", "blackout",
        "walk_away", "a_name_they_stopped_saying"}
FAIL_FORWARD = "a_name_they_stopped_saying"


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


def test_no_neon_lock_is_id_less() -> None:
    def visit(node):
        if node.get("type") == "ending_lock":
            assert node.get("ending"), node

    for path in (REPO / "games" / "neon-city" / "data").rglob("*.yaml"):
        _walk_yaml(yaml.safe_load(path.read_text(encoding="utf-8")), visit)


def test_the_pen_has_exactly_eight_beats_each_reading_its_own_door() -> None:
    (card,) = _decks()["c9_the_pen"]["cards"]
    beats = {b["id"]: b for b in card["beats"]}
    assert len(card["beats"]) == 8 and set(beats) == set(SEVEN_PENS) | {"let_it_finish"}
    for beat_id, (ending, pen_flag) in SEVEN_PENS.items():
        assert beats[beat_id]["when"] == {"ending": {"eligible": ending}}, beat_id
        assert _effects(beats[beat_id]) == [{"type": "flag", "flag": pen_flag},
                                            {"type": "ending_lock", "ending": ending},
                                            {"type": "ending_module"}], beat_id
    assert beats["let_it_finish"]["when"] == {"none": [{"ending": {"eligible": e}} for e, _ in SEVEN_PENS.values()]}
    assert _effects(beats["let_it_finish"]) == [{"type": "ending_lock", "ending": FAIL_FORWARD},
                                                {"type": "ending_module"}]
    assert "not_yet" not in beats


def test_every_door_beat_reads_its_own_eligibility() -> None:
    """Every beat in the story that locks an ending other than the fail-forward reads that ending's eligibility."""
    for deck_id, deck in _decks().items():
        (card,) = deck["cards"]
        for beat in card["beats"]:
            locks = [e for e in _effects(beat) if e.get("type") == "ending_lock"]
            assert len(locks) <= 1, (deck_id, beat["id"])
            if locks and locks[0]["ending"] != FAIL_FORWARD:
                assert beat["when"] == {"ending": {"eligible": locks[0]["ending"]}}, (deck_id, beat["id"])
                assert {"type": "ending_module"} in _effects(beat), (deck_id, beat["id"])


def test_no_beat_offers_the_fail_forward_beside_not_yet() -> None:
    """The Wicked Garden's lesson (its drifter ended at E4e in 65% of runs): no NEON card that can lock the
    fail-forward offers `not_yet`, so a uniform answer never takes it; a state reaches it."""
    fail_doors = []
    for deck_id, deck in _decks().items():
        (card,) = deck["cards"]
        ids = {b["id"] for b in card["beats"]}
        fails = [b for b in card["beats"] if any(e.get("ending") == FAIL_FORWARD
                                                 for e in _effects(b) if e.get("type") == "ending_lock")]
        assert not (fails and "not_yet" in ids), deck_id
        if fails:
            fail_doors.append(deck_id)
            # A sequence card (one beat), or the pen, where the fail-forward is offered only when no pen is:
            # its `when:` is exactly `none:` of every other beat's (T7 review m4), so the guard stands alone.
            if deck_id == "c9_the_pen":
                (finish,) = fails
                others = [b["when"] for b in card["beats"] if b is not finish]
                assert set(finish.get("when") or {}) == {"none"}, finish.get("when")
                assert sorted(map(repr, finish["when"]["none"])) == sorted(map(repr, others)), deck_id
            else:
                assert len(card["beats"]) == 1, deck_id
    assert sorted(fail_doors) == ["c9_the_pen", "n9_eleven_weeks", "z0_the_closed_counter"], fail_doors


def test_the_pen_never_offers_the_fail_forward_beside_a_pen(neon) -> None:
    """The pen offers the doors the run has earned and `let_it_finish` only when it has earned none (each beat's
    own `when:`, read as `director.options` reads it; the dealt card is walked in `test_act_three_card_only`)."""
    from engine.content import deck
    from engine.game import endings
    from engine.game.quests import evaluate_condition

    (card,) = deck.load_deck("c9_the_pen").cards

    def offered(state) -> list[str]:
        return [b["id"] for b in card.beats if evaluate_condition(state, b.get("when"))]

    state = neon
    state.location_id = "core_hall"
    _apply(state, {"type": "flag", "flag": "lift_reached"})
    assert offered(state) == ["let_it_finish"]
    _sealed(state, "commission_deepstate")
    _apply(state, {"type": "reputation", "faction": "deepstate", "delta": 30})
    _apply(state, {"type": "flag", "flag": "bunker_entered"})
    assert "long_quiet" in endings.eligible(state).eligible
    assert offered(state) == ["shelf_it"]
    _sealed(state, "commission_blackmarket")                             # commissions are not exclusive
    from engine.game import reputation

    _apply(state, {"type": "reputation", "faction": "blackmarket",
                   "delta": 40 - reputation.get(state, "blackmarket")})
    assert offered(state) == ["price_it_by_the_query", "shelf_it"]


def test_nine_endings_in_six_classes(neon) -> None:
    from engine.game import endings

    table = endings.declared()
    assert set(table) == NINE
    assert "sign_for_it" not in table and "publish_it" not in table
    assert endings.fail_forward_id() == FAIL_FORWARD
    classes = yaml.safe_load((REPO / "games/neon-city/data/rules/endings.yaml").read_text(encoding="utf-8"))["classes"]
    assert set(classes) == {"sign_for_it", "publish_it", "long_quiet", "blackout", "walk_away", FAIL_FORWARD}
    assert {e: table[e]["class"] for e in NINE if table[e]["class"] != e} == {
        "quiet_floor": "sign_for_it", "beta_city": "sign_for_it", "standing_order": "sign_for_it",
        "open_signal": "publish_it", "house_rules": "publish_it"}
    for ending_id, body in table.items():
        assert body["tease"], ending_id
        labels = body.get("lock_reasons") or {}
        for gate in ("requires", "completable"):
            for clause in endings._clause_list(body.get(gate)):
                assert isinstance(clause, dict) and clause.get("id"), (ending_id, clause)
                sentence = labels.get(clause["id"])
                assert sentence and sentence.strip().endswith("."), (ending_id, clause["id"])
                assert not any(ch.isdigit() for ch in sentence), (ending_id, clause["id"], sentence)
        beats = body["beats"]
        assert [b["id"].rsplit("_", 1)[1] for b in beats] == ["speak", "act", "seal"], ending_id
        assert {"type": "flag", "flag": "ending_gallery_unlocked"} in _effects(beats[-1]), ending_id
        assert all(len(_effects(b)) <= 4 for b in beats), ending_id
    for ending_id in ("beta_city", "standing_order", "house_rules"):
        assert table[ending_id]["score"], ending_id


def test_the_epilogues_cover_the_nine() -> None:
    root = REPO / "games/neon-city/data/epilogues"
    index = yaml.safe_load((root / "epilogue_index.yaml").read_text(encoding="utf-8"))["endings"]
    cards = yaml.safe_load((root / "epilogue_cards.yaml").read_text(encoding="utf-8"))["cards"]
    rows = {row["id"]: row for row in index}
    assert set(rows) == set(cards) == NINE
    assert rows["quiet_floor"]["class"] == rows["beta_city"]["class"] == rows["standing_order"]["class"] == "sign_for_it"
    assert rows["open_signal"]["class"] == rows["house_rules"]["class"] == "publish_it"
    assert (rows["quiet_floor"]["gallery_key"], rows["open_signal"]["gallery_key"]) == ("rating_desk", "tuesday_0400")
    assert {e: (rows[e]["gallery_key"], rows[e]["echo_speaker"]) for e in ("beta_city", "standing_order", "house_rules")} == {
        "beta_city": ("employee_zero", ["ifeoma_okonkwo"]),
        "standing_order": ("review_desk", ["odalys_bright"]),
        "house_rules": ("priced_by_the_query", ["rho"])}
    for ending_id in ("beta_city", "standing_order", "house_rules"):
        card = cards[ending_id]
        assert card["title"] and card["card_m"] and card["card_g"], ending_id
        assert [e["speaker"] for e in card["echoes"]] == rows[ending_id]["echo_speaker"], ending_id


def test_who_holds_the_pen_locks_nothing() -> None:
    quest = yaml.safe_load((REPO / "games/neon-city/data/quests/the_count/who_holds_the_pen.yaml")
                           .read_text(encoding="utf-8"))
    types = {e.get("type") for e in (quest.get("on_complete") or {}).get("effects") or []}
    assert not types & {"ending_lock", "ending_module"}, types
    (stage,) = [s for s in quest["stages"] if s["id"] == "the_choice"]
    assert not stage.get("narrative_flags")


def _at_the_doors(state, *, broken: bool = True) -> None:
    from engine.game import inventory

    _at(state, "the_lift", 12)
    inventory.grant(state, "access_codes", 1)
    for flag in ("crew_committed", "lift_reached") + (("appointment_broken",) if broken else ()):
        _apply(state, {"type": "flag", "flag": flag})


def test_l1_is_dealt_only_when_the_walk_away_is_open(neon) -> None:
    """T6 review I1: the deck's `when:` carries its door's gate, so a runner who kept the appointment, or holds a
    commission, is never dealt a card offering only `not_yet`."""
    state = neon
    _at_the_doors(state, broken=False)
    assert not _due_here(state, "l1_the_doors")                          # the pattern kept
    _apply(state, {"type": "flag", "flag": "appointment_broken"})
    assert _due_here(state, "l1_the_doors")
    _apply(state, {"type": "flag", "flag": "crew_burned"})
    assert not _due_here(state, "l1_the_doors")                          # the crew burned
    other = _fresh()
    _at_the_doors(other)
    assert _due_here(other, "l1_the_doors")
    _sealed(other, "commission_ghost_net")
    assert not _due_here(other, "l1_the_doors")                          # a patron


def test_l1_walks_away_when_the_pattern_is_broken(neon) -> None:
    from engine.game import endings, threads

    # No cut live: the discharge is refused harmlessly and the door still locks.
    state = neon
    _at_the_doors(state)
    assert _offered(state, "l1_the_doors") == ["walk_away", "not_yet"]
    assert _dealt(state, "l1_the_doors", "walk_away")["ok"]
    assert endings.locked(state) == "walk_away" and endings.module_ran(state) == "walk_away"
    assert state.flags.get("nf_walk_away") and state.flags.get("ending_gallery_unlocked")

    # A live cut whose settlement holds (at the lift, ₵300) is discharged by the same beat.
    state = _fresh()
    dita = _sealed(state, "ditas_cut")
    _at_the_doors(state)
    _apply(state, {"type": "gold", "delta": 300 - state.stats.gold})
    assert threads.can_discharge(state, dita)
    assert _dealt(state, "l1_the_doors", "walk_away")["ok"]
    assert threads.get(state, dita["id"])["status"] == "discharged"
    assert state.stats.gold == 0
    assert endings.locked(state) == "walk_away"


def _at_the_counter(state) -> None:
    _at(state, "the_grid", 12)
    assert evaluate_npc_here(state, "mira_vex")


def evaluate_npc_here(state, npc: str) -> bool:
    from engine.game.quests import evaluate_condition

    return bool(evaluate_condition(state, {"npc_here": npc}))


def test_z0_closes_the_counter_on_a_burn(neon) -> None:
    from engine.content import deck
    from engine.game import endings, threads

    state = neon
    _at_the_counter(state)
    _apply(state, {"type": "value", "name": "heat", "delta": 89 - _value(state, "heat")})
    assert not _due_here(state, "z0_the_closed_counter")
    _apply(state, {"type": "value", "name": "heat", "delta": 1})
    assert _due_here(state, "z0_the_closed_counter")
    (card,) = deck.load_deck("z0_the_closed_counter").cards
    assert card.required and [b["id"] for b in card.beats] == ["look_at_the_door"]
    assert _offered(state, "z0_the_closed_counter") == ["resolve"]                # a sequence: its one beat
    _at(state, "the_grid", 4)                                            # Mira behind the curtain
    assert not _due_here(state, "z0_the_closed_counter")
    _at(state, "the_grid", 12)
    assert _dealt(state, "z0_the_closed_counter", "look_at_the_door")["ok"]
    assert endings.locked(state) == FAIL_FORWARD and endings.module_ran(state) == FAIL_FORWARD

    # Two debts broken, heat cold.
    state = _fresh()
    _at_the_counter(state)
    assert _value(state, "heat") == 0
    first = _sealed(state, "collections_marker")
    assert threads.break_thread(state, first["id"])["ok"]
    assert not _due_here(state, "z0_the_closed_counter")                 # one is not two
    second = _sealed(state, "grid_marker")
    assert threads.break_thread(state, second["id"])["ok"]
    assert _due_here(state, "z0_the_closed_counter")
    state.location_id = "neon_strip"
    assert not _due_here(state, "z0_the_closed_counter")                 # only at her counter


def test_the_third_knockout_is_terminal(neon) -> None:
    from engine.game import encounter, endings
    from engine.game.quests import evaluate_condition

    for expected in (1, 2):
        neon.stats.hp = 0
        encounter.check_death(neon)
        assert endings.locked(neon) == endings.NONE_ID
        assert neon.location_id == "ripper_street"
        assert evaluate_condition(neon, {"value": {"name": "knockouts", "min": expected}})   # the respawn counts
        assert not evaluate_condition(neon, {"value": {"name": "knockouts", "min": expected + 1}})
    neon.stats.hp = 0
    encounter.check_death(neon)
    assert endings.locked(neon) == FAIL_FORWARD


def test_the_backstop_is_never_dealt_to_a_locked_run(neon) -> None:
    """T3 review M3: `N9` reads the lock, not the Seal's flag, so a run locked but not yet sealed is not dealt it."""
    from engine.game import endings

    state = neon
    _apply(state, {"type": "ending_lock", "ending": FAIL_FORWARD})
    assert endings.locked(state) == FAIL_FORWARD and not state.flags.get("ending_gallery_unlocked")
    while state.world_day < 29:
        _fed(state)
        from engine.game.clock import advance_time

        advance_time(state, 12.0)
    assert not _due_here(state, "n9_eleven_weeks")
    fresh = _fresh()
    while fresh.world_day < 29:
        _fed(fresh)
        from engine.game.clock import advance_time

        advance_time(fresh, 12.0)
    assert _due_here(fresh, "n9_eleven_weeks")


@pytest.mark.parametrize("deck_id", ["l1_the_doors", "z0_the_closed_counter", "n9_eleven_weeks"])
def test_a_locked_run_is_dealt_no_required_door(neon, deck_id: str) -> None:
    """T7 review m1: each required door's deck reads the lock, so a caller playing on past a lock (a harness,
    the API) is never dealt one whose lock would be refused (CLAUDE.md "A locked run is dealt no door")."""
    from engine.game import endings
    from engine.game.clock import advance_time

    state = neon
    if deck_id == "l1_the_doors":
        _at_the_doors(state)
    elif deck_id == "z0_the_closed_counter":
        _at_the_counter(state)
        _apply(state, {"type": "value", "name": "heat", "delta": 90 - _value(state, "heat")})
    else:
        while state.world_day < 29:
            _fed(state)
            advance_time(state, 12.0)
    assert _due_here(state, deck_id)
    _apply(state, {"type": "ending_lock", "ending": FAIL_FORWARD})
    assert endings.locked(state) == FAIL_FORWARD
    assert not _due_here(state, deck_id)


# -- v0.28.0 T8: every ending card-only, the standings, the file's clock, the cards dealt (spec §4.6, §12.2) ---

#: The nine endings, each by one card-only path (`tests/neon_walks.py`): the eight earned ones and the
#: fail-forward at the pen (its other three doors, the closed counter, the third knockout and the backstop, are
#: walked by tests/test_finales.py's ENDING_DOORS).
NINE_PATHS = ("quiet_floor", "beta_city", "standing_order", "house_rules", "open_signal", "long_quiet", "blackout",
              "walk_away", "core_unpenned")


def test_each_ending_is_reached_card_only() -> None:
    """Each of the nine endings has a card-only path from a new game (`tests/neon_walks.py`: card answers, roads,
    rests, labour and the kit's and paper's verbs, the narrator's one write refused by the walk itself) and a
    door row in tests/test_finales.py's ENDING_DOORS, which plays it once to its lock (T8 review M1: the walk
    runs there, not twice); `neon_walks.check` asserts each path's writers, wait and cards dealt."""
    from tests import neon_walks as nw
    from tests.test_finales import ENDING_DOORS

    assert set(NINE_PATHS) <= set(nw.PATHS)
    assert {nw.ENDING_OF[p] for p in NINE_PATHS} == NINE | {FAIL_FORWARD}
    rows = {(c.ending_id, c.door.label(), c.setup.__name__) for c in ENDING_DOORS if c.slug == SLUG}
    for path in NINE_PATHS:
        deck_id, card_id, beat = nw.DOORS[path]
        label = f"card:{deck_id}/{card_id}/{beat}"
        assert (nw.ENDING_OF[path], label, f"walk_to_{path}") in rows, path
        assert nw.walk_to(path).check_as == path and nw.SEEDS[path] in range(1, 21)


def _shift(state, job: str, place: str, hour: int) -> dict:
    """One shift of ``job`` at ``place`` from ``hour`` (the next such hour), through the work intent."""
    _at(state, place, hour)
    receipt = _press(state, {"action": "work", "target": job}, overlay=False)
    assert receipt.get("success") and (receipt.get("result") or {}).get("worked"), receipt
    return receipt


def _rep_of(state, faction: str) -> int:
    from engine.game import reputation

    return int(reputation.get(state, faction))


def _writers(state, faction: str, deltas: tuple[int, ...]) -> None:
    from engine.game import reputation

    _apply(state, {"type": "reputation", "faction": faction, "delta": -reputation.get(state, faction)})
    for delta in deltas:
        _apply(state, {"type": "reputation", "faction": faction, "delta": delta})


def _days(state, faction: str, shifts: tuple[tuple[str, str, int], ...], days: int) -> list[int]:
    """``days`` days of ``shifts`` (job, place, hour), the standing read after each day."""
    out = []
    for _ in range(days):
        for job, place, hour in shifts:
            _shift(state, job, place, hour)
        out.append(_rep_of(state, faction))
    return out


def test_the_standings_table(monkeypatch) -> None:
    """Spec §4.6's ladders as a table, not a walk: each faction's one-time writers applied through `apply_effect`,
    then its labour a shift a day with the check forced to pass (so the count is days, not luck), its patron
    card taken where its person stands, and the thresholds read day by day."""
    import copy

    from engine.game import procgen, threads
    from engine.games import registry

    _forced_check(monkeypatch, True)
    registry.activate(SLUG)
    try:
        def fresh():
            state = procgen.new_game_state(player_name="Ash", seed=7)
            _apply(state, {"type": "flag", "flag": "floor87_named"})
            _set_gold(state, 2000)
            return state

        # OmniCorp: plaza_wages +14, Z1 +3, Z2 `the_door` +4 = 21; `plaza_courier` +4 a day.
        s = fresh()
        _writers(s, "omnicorp", (14, 3, 4))
        assert _days(s, "omnicorp", (("plaza_courier", "omnicorp_plaza", 9),), 1) == [25]
        _at(s, "omnicorp_plaza", 12)
        assert _dealt(s, "o1_the_quiet_floor_commission", "take_it")["ok"] and _rep_of(s, "omnicorp") == 30
        assert _days(s, "omnicorp", (("plaza_courier", "omnicorp_plaza", 9),), 3) == [34, 38, 42]

        # NeoTech: B2 +8, B3 +8 = 16; `trial_subject` +5 a day.
        s = fresh()
        _writers(s, "neotech", (8, 8))
        assert _days(s, "neotech", (("trial_subject", "omnicorp_plaza", 10),), 2) == [21, 26]
        _at(s, "omnicorp_plaza", 12)
        assert _dealt(s, "o2_the_beta_commission", "take_it")["ok"] and _rep_of(s, "neotech") == 31
        assert _days(s, "neotech", (("trial_subject", "omnicorp_plaza", 10),), 2) == [36, 41]

        # SynthSec: C3 `to_synthsec` +10, B1 +8 = 18; `sweep_auxiliary` +5 a day.
        s = fresh()
        _writers(s, "synthsec", (10, 8))
        assert _days(s, "synthsec", (("sweep_auxiliary", "synthsec_gridpoint", 7),), 2) == [23, 28]
        _at(s, "synthsec_gridpoint", 12)
        assert _dealt(s, "o3_the_standing_order_commission", "take_it")["ok"] and _rep_of(s, "synthsec") == 33
        assert _days(s, "synthsec", (("sweep_auxiliary", "synthsec_gridpoint", 7),), 2) == [38, 43]

        # BlackMarket: yard_shift +8, the_anchor_ledger +8, P2 `resell_it` +6, grid_marker settled +4 = 26;
        # O4 +5; Dita's cut settled at the lift +6; `crane_shift` +2 and `courier_run` +1 a day.
        s = fresh()
        _writers(s, "blackmarket", (8, 8, 6, 4))
        _at(s, "velvet_pit", 20)
        assert _dealt(s, "o4_the_house_commission", "take_it")["ok"] and _rep_of(s, "blackmarket") == 31
        dita = _sealed(s, "ditas_cut")
        _apply(s, {"type": "flag", "flag": "lift_reached"})
        assert threads.discharge(s, dita["id"])["ok"] and _rep_of(s, "blackmarket") == 37
        assert _days(s, "blackmarket", (("crane_shift", "junkyard_sprawl", 8),
                                        ("courier_run", "the_grid", 15)), 1) == [40]

        # Ghost_Net: C3 `to_the_wire` +10, dead_drops +8, the provenance +8, P2 `return_it` +6 = 32; O5 +5;
        # `data_scrub` +3 a day.
        s = fresh()
        _writers(s, "ghost_net", (10, 8, 8, 6))
        _at(s, "ghost_alley", 21)
        assert _dealt(s, "o5_the_wire_commission", "take_it")["ok"] and _rep_of(s, "ghost_net") == 37
        assert _days(s, "ghost_net", (("data_scrub", "ghost_alley", 8),), 1) == [40]

        # DeepState: heat_forty +10, W1's seal +5 = 15; `archive_shift` +3 a day; O6 +5; `wrens_price` settled +12.
        s = fresh()
        _writers(s, "deepstate", (10,))
        _at(s, "deepstate_bunker", 10)
        assert _dealt(s, "w1_on_account", "on_account")["ok"] and _rep_of(s, "deepstate") == 15
        assert _days(s, "deepstate", (("archive_shift", "deepstate_bunker", 10),), 2) == [18, 21]
        assert _dealt(s, "o6_the_long_quiet_commission", "take_it")["ok"] and _rep_of(s, "deepstate") == 26
        other = copy.deepcopy(s)
        assert _days(s, "deepstate", (("archive_shift", "deepstate_bunker", 10),), 2) == [29, 32]
        price = next(t for t in threads.active(other) if t["template"] == "wrens_price")
        assert threads.discharge(other, price["id"])["ok"] and _rep_of(other, "deepstate") == 38
    finally:
        registry.deactivate()


def test_a_turn_with_no_action_moves_no_clock(neon) -> None:
    """`world.tick_hours: 0.0` (spec §1.7): the wall-clock tick earns nothing however long the menu sat open
    (`last_sim_tick_at = 0.0` asks for one now), and a stub-narrated turn whose choice declares no intent leaves
    the calendar where it was."""
    import json

    from engine.scenes.default_state import SessionStore, _background_tick, run_turn

    state = neon
    state.last_sim_tick_at = 0.0
    before = (state.world_day, state.world_hour)
    assert _background_tick(state) == 0.0
    assert (state.world_day, state.world_hour) == before
    session = SessionStore().create(seed=7, llm_fn=lambda m, **k: json.dumps(
        {"narration": "The Grid's tickers stutter, hold one frame too long, and resume. " * 3,
         "choices": [{"id": "a", "text": "Go on"}]}))
    session.engine.state = state
    session.engine.state.last_sim_tick_at = 0.0
    run_turn(session, "The player chooses: Go on")
    assert (session.engine.state.world_day, session.engine.state.world_hour) == before


#: Cards T5-T7's own walks above deal that no ending's path needs (each test names the walk).
WALKED_ELSEWHERE = {
    "F3_frankie_reads_it": "test_frankie_reads_it_and_pays",
    "N2_test_the_paper": "test_the_papers_card_only",
}

#: Cards no ending's path deals, each dealt by a gate test instead (a coverage row for T9): Dane's mast and the
#: trucks' answer belong to the wire's other two ways through (the twelve paths cross by Dita's window), the
#: paper shown at the wire only to the papers' (the `below_wanted` walks show it, for its heat), and the proxy to
#: a runner still short of the lift in the final week.
GATE_TESTED: dict[str, str] = {
    "G1_the_mast": "test_danes_arrangement_is_settled_only_by_four_seconds",
    "G2_show_the_paper": "test_g2_pays_for_the_paper_either_way",
    "V1_the_manifest_feed": "test_the_manifest_feed_and_the_answer",
    "V2_bring_him_the_answer": "test_the_manifest_feed_and_the_answer",
    "X3_the_proxy": "test_x3_sells_the_proxy_in_the_final_week",
}


def test_x3_sells_the_proxy_in_the_final_week(neon) -> None:
    """`X3` at Ghost Alley with Lyra there, in the final week, her standing 16 and the runner holding 600: the
    proxy bought for its price, and not offered again while one is carried."""
    from engine.game import inventory

    state = neon
    _apply(state, {"type": "flag", "flag": "timestamp_final_week"})
    _apply(state, {"type": "value", "name": "standing_lyra", "delta": 16 - _value(state, "standing_lyra")})
    _set_gold(state, 600)
    _at(state, "ghost_alley", 21)
    assert _due_here(state, "x3_the_proxy")
    assert _dealt(state, "x3_the_proxy", "buy_the_proxy")["ok"]
    assert inventory.holds(state, "proxy_effigy") and state.stats.gold == 0
    assert not _due_here(state, "x3_the_proxy")


def test_every_card_is_dealt_by_some_path() -> None:
    """The union of what the twelve paths deal (`neon_walks.DEALS`, asserted of each walk by
    `neon_walks.check`) and what T5-T7's walks deal covers all 57 cards, but the ones `GATE_TESTED` names, each
    with the gate test that deals it."""
    from tests import neon_walks as nw

    cards = {d["cards"][0]["id"] for d in _decks().values()}
    assert len(cards) == 57
    doors = {card for _deck, card, _beat in nw.DOORS.values() if card}       # dealt by the driver at the door
    walked = set().union(*map(set, nw.DEALS.values())) | set(WALKED_ELSEWHERE) | doors
    assert walked <= cards, sorted(walked - cards)
    assert cards - walked == set(GATE_TESTED), sorted(cards - walked)


# ---------------------------------------------------------------------------
# The roads overlay's table (v0.28.0 T11b, spec §8.5, §12.2)
# ---------------------------------------------------------------------------

ROADS_OVERLAY = REPO / "ui" / "src" / "stories" / "neon-city" / "parts" / "RoadsOverlay.jsx"

#: The words a door's place goes by in the overlay's sentence (the one fact the table repeats from the decks).
PLACE_WORDS = {"core_hall": "Core Hall", "the_lift": "lift", "the_grid": "Mira's counter"}


def _doors_table() -> dict[str, str]:
    """The JS table `DOORS` in RoadsOverlay.jsx, read as text: `id: "words",` rows between its braces."""
    import re

    text = ROADS_OVERLAY.read_text(encoding="utf-8")
    block = re.search(r"const DOORS = \{(.*?)\n\};", text, re.S)
    assert block, "RoadsOverlay.jsx declares no `const DOORS = {...};` table"
    return dict(re.findall(r'^\s*([a-z_0-9]+):\s*"([^"]*)",?\s*$', block.group(1), re.M))


def _door_endings(deck: dict) -> set[str]:
    return {
        str(effect["ending"])
        for card in deck.get("cards") or []
        for beat in card.get("beats") or []
        for effect in ((beat.get("gate") or {}).get("on_pass") or {}).get("effects") or []
        if effect.get("type") == "ending_lock" and effect.get("ending")
    }


def test_the_roads_overlay_names_each_doors_place() -> None:
    table = _doors_table()
    classes = yaml.safe_load(
        (REPO / "games" / "neon-city" / "data" / "rules" / "endings.yaml").read_text(encoding="utf-8")
    )["classes"]
    # the nine ending ids: a class with `variants:` flattens into its variant ids (`endings.declared`)
    nine: set[str] = set()
    for class_id, row in classes.items():
        variants = row.get("variants")
        nine |= set(variants) if variants else {class_id}
    assert len(nine) == 9
    assert set(table) == nine, "every one of the nine ending ids has a row, and no other"
    decks = _decks()
    for deck_id, place in (("c9_the_pen", "core_hall"), ("l1_the_doors", "the_lift"), ("z0_the_closed_counter", "the_grid")):
        deck = decks[deck_id]
        assert place in str(deck.get("when")), f"{deck_id} is dealt at {place}"
        endings = _door_endings(deck)
        assert endings, f"{deck_id} locks an ending"
        for ending in endings:
            assert PLACE_WORDS[place] in table[ending], f"{ending}: {table[ending]!r} must say {PLACE_WORDS[place]!r}"


# -- v0.28.0 T12: the prompts say what runs --------------------------------------------------------------

PROMPTS = REPO / "games" / "neon-city" / "prompts"


def test_the_storyteller_names_where_the_story_ends() -> None:
    text = (PROMPTS / "storyteller.md").read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if "Core Hall" in line]
    assert any("lift" in line and "Mira's counter" in line for line in lines), lines
    for name in ("Celine Dorr", "Ifeoma Okonkwo", "Odalys Bright"):
        assert name in text, name


def test_ghost_no_longer_claims_a_heat_write() -> None:
    import re

    text = (PROMPTS / "ghost.md").read_text(encoding="utf-8")
    sentences = re.split(r"(?<=[.!?])\s+", " ".join(text.split()))
    claims = [s for s in sentences if "heat" in s.lower() and re.search(r"\b(rise|raise|raises|cost|costs)\b", s.lower())]
    assert not claims, claims


def test_the_line_prompt_is_untouched() -> None:
    import subprocess

    try:
        done = subprocess.run(
            ["git", "show", "b8f0cfb:games/neon-city/prompts/the_line.md"],
            cwd=REPO, capture_output=True, timeout=30,
        )
    except (OSError, subprocess.SubprocessError):
        pytest.skip("git history cannot be read")
    if done.returncode != 0:
        pytest.skip("git history cannot be read")
    assert (PROMPTS / "the_line.md").read_bytes() == done.stdout
