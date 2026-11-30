"""Item 2 (spec section 4): over the cap the best eight survive in their original order; at or under it
nothing changes and no new lookup runs."""

from __future__ import annotations

import statistics
import time

import pytest

from engine.games import registry


def test_at_or_under_the_cap_nothing_moves() -> None:
    from engine.game.intents import OptionRow, _capped

    rows = [OptionRow(f"t{i}", f"l{i}", rank=(9 - i,)) for i in range(8)]
    assert _capped(rows) == tuple((f"t{i}", f"l{i}") for i in range(8))


def test_over_the_cap_the_best_eight_keep_their_order() -> None:
    from engine.game.intents import OptionRow, _capped

    rows = [OptionRow(f"t{i}", f"l{i}", rank=((0,) if i in (1, 3, 5, 7, 9, 10, 11, 0) else (1,))) for i in range(12)]
    assert [t for t, _ in _capped(rows)] == ["t0", "t1", "t3", "t5", "t7", "t9", "t10", "t11"]


def test_ties_go_to_walk_position() -> None:
    from engine.game.intents import OptionRow, _capped

    rows = [OptionRow(f"t{i}", "x") for i in range(10)]
    assert [t for t, _ in _capped(rows)] == [f"t{i}" for i in range(8)]


def test_no_rank_lookup_runs_at_or_under_the_cap() -> None:
    from engine.game.intents import OptionRow, _capped

    calls: list[int] = []
    rows = [OptionRow(f"t{i}", "x", rank=lambda i=i: calls.append(i) or (i,)) for i in range(8)]
    _capped(rows)
    assert calls == []
    _capped(rows + [OptionRow("t8", "x", rank=lambda: calls.append(8) or (8,))])
    assert sorted(calls) == list(range(9))


def _counter(place: str, hour: int):
    from engine.game import trade
    from engine.game.clock import set_clock
    from engine.game.state import GameState, InventoryItem

    state = GameState(rng_seed=1, location_id=place)
    set_clock(state, day=1, hour=hour)
    state.stats.gold = 999
    for npc in trade.vendors_at(place):
        for item in list(trade.vendor(npc).get("sells") or {})[:6]:
            state.inventory.append(InventoryItem(id=item, name=item, qty=1))
    return state


COUNTERS = [("clockwork-dark", "edgewood_square"), ("clockwork-dark", "tinker_caravan"),
            ("neon-city", "the_grid")]


@pytest.mark.parametrize("slug, place", COUNTERS)
@pytest.mark.parametrize("hour", [10, 12, 15])
def test_the_cap_biting_counters_keep_the_ranked_eight(slug: str, place: str, hour: int) -> None:
    from engine.game import intents, inventory

    registry.activate(slug)
    state = _counter(place, hour)
    rows = intents._buy_rows(state)
    verb = intents.find_verb(intents.legal_intents(state), "buy")
    if len(rows) <= 8:
        assert verb is None or verb.options == tuple((r.target, r.label) for r in rows)
        return
    kept = [t for t, _ in verb.options]
    assert len(kept) == 8
    order = [r.target for r in rows]
    assert kept == sorted(kept, key=order.index)          # original order
    dropped = [r.target for r in rows if r.target not in kept]
    assert not any(
        inventory.holds(state, k.split("/")[1]) and not inventory.holds(state, d.split("/")[1])
        for k in kept for d in dropped
    )


def _assert_ranked_eight(rows, verb) -> None:
    """Over the cap: eight kept, in walk order, and no dropped row ranks strictly better than a kept
    one. At or under it: the verb's options are the rows' pairs, unranked."""
    from engine.game import intents

    if len(rows) <= 8:
        assert verb is None or verb.options == tuple((r.target, r.label) for r in rows)
        return
    kept = [t for t, _ in verb.options]
    order = [r.target for r in rows]
    assert len(kept) == 8 and kept == sorted(kept, key=order.index)
    rank = {r.target: intents._rank_of(r) for r in rows}
    worst_kept = max(rank[t] for t in kept)
    assert all(rank[r.target] >= worst_kept for r in rows if r.target not in kept)


@pytest.mark.parametrize("slug, place", COUNTERS)
@pytest.mark.parametrize("hour", [10, 12, 15])
def test_the_cap_biting_counters_sell_by_tier_then_price_and_eat_the_most_filling(
        slug: str, place: str, hour: int) -> None:
    from engine.game import intents

    registry.activate(slug)
    state = _counter(place, hour)
    sells = intents._sell_rows(state)
    _assert_ranked_eight(sells, intents.find_verb(intents.legal_intents(state), "sell"))
    for row in sells:                                     # the rank is (tier, -price)
        assert len(intents._rank_of(row)) == 2 and intents._rank_of(row)[0] in (0, 1, 2), row
    eats = intents._eat_rows(state)
    _assert_ranked_eight(eats, intents.find_verb(intents.legal_intents(state), "eat"))
    for row in eats:                                      # the rank is the food's hunger (negative fills)
        assert len(intents._rank_of(row)) == 1, row


def test_sell_puts_a_fences_hot_goods_first() -> None:
    from engine.game import intents
    from engine.game.intents import OptionRow, _capped

    hot = [OptionRow(f"fence/hot{i}", "h", rank=(0, -5)) for i in range(3)]
    clean = [OptionRow(f"fence/clean{i}", "c", rank=(1, -9)) for i in range(5)]
    refused = [OptionRow(f"fence/no{i}", "n", rank=(2, -99)) for i in range(4)]
    kept = [t for t, _ in _capped(refused + clean + hot)]
    assert {f"fence/hot{i}" for i in range(3)} <= set(kept) and not any("no" in t for t in kept)
    assert intents._MAX_OPTIONS == 8


@pytest.mark.parametrize("slug", ["clockwork-dark", "hue-and-cry", "neon-city", "wicked-garden",
                                  "the-long-con", "dev-story"])
def test_overlay_targets_are_the_row_functions_pairs(slug: str) -> None:
    from engine.game import intents
    from engine.game.procgen import new_game_state

    registry.activate(slug)
    state = new_game_state(seed=7)
    out = intents.overlay_targets(state)
    for action, fn in intents._OVERLAY_ROWS.items():
        assert out[action] == [(r[0], r[1]) for r in fn(state)], action
        assert all(type(pair) is tuple and len(pair) == 2 for pair in out[action]), action


def test_the_validator_advises_on_a_nine_beat_menu_card() -> None:
    from engine.content import deck as deck_module
    from engine.games import validation

    card = {"id": "c", "tags": [deck_module.MENU_TAG],
            "beats": [{"id": f"b{i}", "text": "x"} for i in range(9)]}
    advisories = validation.option_overflow_for_cards("deck_x", [card])
    assert advisories and "c" in advisories[0] and "b8" in advisories[0]
    sequence = {"id": "s", "tags": [], "beats": card["beats"]}
    assert validation.option_overflow_for_cards("deck_x", [sequence]) == []


def test_sell_rows_on_a_forty_item_pack_is_measured(capsys) -> None:
    """Step 8: forty carried things at Marrow's counter; the median of five calls is printed (-s)."""
    from engine.game import intents, trade
    from engine.game.clock import set_clock
    from engine.game.state import GameState, InventoryItem

    registry.activate("hue-and-cry")
    state = GameState(rng_seed=1, location_id="the_snuffs")
    set_clock(state, day=1, hour=19)
    assert trade.vendors_at("the_snuffs", state=state)
    for i in range(40):
        state.inventory.append(InventoryItem(id=f"junk_{i}", name=f"junk {i}", qty=1))
    times = []
    for _ in range(5):
        start = time.perf_counter()
        rows = intents._sell_rows(state)
        times.append(time.perf_counter() - start)
    assert len(rows) <= 40
    with capsys.disabled():
        print(f"\n_sell_rows, 40 carried items: median {statistics.median(times) * 1000:.2f} ms of 5")


def test_the_floor_rows_do_not_move() -> None:
    """The floor (`_with_scene_choices`) is not ranked: the dog's approaches, the cell's ways out and
    the nine Edgewood Square roads S23 records come out as before item 2."""
    from engine.game import encounter, intents
    from engine.scenes.default_state import SessionStore, run_turn
    import re
    from pathlib import Path
    from tests import test_resume_open_encounter as resume

    talk = [{"id": "a", "text": "Seek work at the smithy"}, {"id": "b", "text": "Find food at the oven"}]
    session, approaches = resume._open_the_dog(talk)
    payload = run_turn(session, "The player chooses: Look at the dog")
    assert resume._intent_targets(payload["choices"], "encounter") == approaches

    held = resume._held_session(talk)
    from engine.content import director

    original = director.ensure_scene
    director.ensure_scene = lambda *a, **k: []
    try:
        payload = run_turn(held, "The player chooses: Find food at the oven")
    finally:
        director.ensure_scene = original
    assert resume._appended(payload, talk) == resume._ways_out(held.engine.state)

    registry.activate("clockwork-dark")
    roads = SessionStore().create(seed=3, llm_fn=resume._narrator(talk))
    roads.engine.state.location_id = "edgewood_square"
    payload = run_turn(roads, "The player chooses: Find food at the oven")
    state = roads.engine.state
    assert not intents.scene_owns_turn(state) and not encounter.active(state)
    got = {c["intent"]["target"] for c in payload["choices"] if str(c["id"]).startswith("road_")}
    # S23_ROADS's targets, read from the golden's source (importing that module needs the golden's pin).
    source = (Path(__file__).parent / "test_local_mode_golden.py").read_text(encoding="utf-8")
    block = source.split("S23_ROADS: list", 1)[1].split("S23_COUNTS", 1)[0]
    assert got == set(re.findall(r'\("([a-z_]+)", "\d+h", "', block)) and len(got) == 9


def test_craft_rows_load_recipes_only_over_the_cap(monkeypatch) -> None:
    """Review Important 1: at or under the cap `_craft_rows` adds no recipe lookup beyond `craftable_here`'s own."""
    from engine.game import intents
    from engine.game.state import GameState
    from engine.skills.builtin import mechanics

    registry.activate("clockwork-dark")
    state = GameState(rng_seed=1)
    calls: list[int] = []
    real = mechanics._load_recipes
    monkeypatch.setattr(mechanics, "_load_recipes", lambda *a, **k: calls.append(1) or real(*a, **k))
    monkeypatch.setattr(mechanics, "craftable_here",
                        lambda st: [(f"r{i}", f"R{i}") for i in range(8)])
    rows = intents._craft_rows(state)
    intents._capped(rows)
    assert calls == []                                   # eight rows: no rank ran, no lookup
    monkeypatch.setattr(mechanics, "craftable_here",
                        lambda st: [(f"r{i}", f"R{i}") for i in range(9)])
    intents._capped(intents._craft_rows(state))
    assert calls                                         # nine: the rank looks recipes up
