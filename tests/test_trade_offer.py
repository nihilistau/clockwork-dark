"""The barter screen's rows are the verbs' rows, priced as charged (spec 16.1, 16.7)."""

from __future__ import annotations

from engine.games import registry


#: The flagship's carried things (the item id is `road_bread`, `data/items/food.yaml`; "Stale road
#: bread" is only the wayfarer's display name, `data/rules/archetypes.yaml`).
CARRIED = {
    "road_bread": ("Stale road bread", ["food"]),
    "candle": ("Tallow candle", ["tool"]),
    "whetstone": ("Whetstone", ["tool"]),
}


def _square_at_noon(*items: str):
    from engine.game.clock import set_clock
    from engine.game.procgen import new_game_state
    from engine.game.state import InventoryItem
    from engine.memory.ledger import StoryLedger

    registry.activate("clockwork-dark")
    state = new_game_state(seed=3)
    state.location_id = "edgewood_square"
    set_clock(state, day=1, hour=12)
    state.inventory = [i for i in state.inventory if i.id not in items]
    for item in items:
        name, tags = CARRIED[item]
        state.inventory.append(InventoryItem(id=item, name=name, qty=1, tags=list(tags)))
    return state, StoryLedger()


def test_the_road_bread_odran_would_buy_is_listed() -> None:
    from engine.game import intents, trade
    from engine.scenes.default_api import trade_offer

    state, ledger = _square_at_noon("road_bread")
    odran = next(v for v in trade_offer(state, ledger)["vendors"] if v["role"] == "caravan master")
    quote = trade.quote(state, "npc_odran", "road_bread", side=trade.SELL)
    assert quote["ok"]
    assert [(b["id"], b["name"], b["price"]) for b in odran["buys"]] == [
        ("road_bread", "Stale road bread", int(quote["unit_price"]))]
    assert "npc_odran/road_bread" in {t for t, _ in intents.overlay_targets(state)["sell"]}


def test_every_sale_row_is_a_sell_target_and_back() -> None:
    from engine.game import intents, trade
    from engine.scenes.default_api import trade_offer, vendor_tokens

    state, ledger = _square_at_noon("road_bread", "candle", "whetstone")
    tokens = {npc: tok for npc, (tok, _l, _k) in vendor_tokens(state, ledger).items()}
    real = {tok: npc for npc, tok in tokens.items()}
    rows = {f"{real[v['npc_id']]}/{b['id']}" for v in trade_offer(state, ledger)["vendors"] for b in v["buys"]}
    sellable = {t for t, _ in intents.overlay_targets(state)["sell"]
                if trade.quote(state, *t.split("/"), side=trade.SELL).get("ok")
                and t.split("/")[0] in tokens}
    assert rows == sellable


def test_a_stock_row_is_priced_as_the_skill_charges() -> None:
    from engine.game import trade
    from engine.scenes.default_api import trade_offer, vendor_tokens

    state, ledger = _square_at_noon()
    real = {tok: npc for npc, (tok, _l, _k) in vendor_tokens(state, ledger).items()}
    for vendor in trade_offer(state, ledger)["vendors"]:
        npc = real[vendor["npc_id"]]
        for row in vendor["sells"]:
            quote = trade.quote(state, npc, row["id"], side=trade.BUY)
            if quote.get("ok"):
                assert row["price"] == int(quote["unit_price"]), row
