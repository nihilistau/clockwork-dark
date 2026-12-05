"""S33 -- `trade.scheduled_vendors`: a story whose vendors are scheduled NPCs lists them on `/api/trade` (v0.28.0 T11a)."""

from __future__ import annotations

import pytest


@pytest.fixture()
def neon():
    from engine.game import procgen
    from engine.game.clock import set_clock
    from engine.games import registry

    registry.activate("neon-city")
    try:
        state = procgen.new_game_state(player_name="Ash", seed=7)
        state.location_id = "the_grid"
        set_clock(state, day=1, hour=12)
        yield state
    finally:
        registry.deactivate()


def test_neon_city_opts_in(neon) -> None:
    from engine.config import get_config

    assert get_config().get("trade.scheduled_vendors") is True


def test_a_scheduled_vendor_is_listed_at_her_place_and_hour(neon) -> None:
    from engine.scenes import default_api

    offer = default_api.trade_offer(neon)
    assert [v["role"] for v in offer["vendors"]] == ["vendor"]
    vendor = offer["vendors"][0]
    assert vendor["name"] == "the vendor" and vendor["known"] is False
    assert vendor["npc_id"] == "v0"
    assert {r["id"] for r in vendor["sells"]} >= {"cooldown_spoof"}
    # her token is the one the overlay route's rows use
    assert default_api.vendor_tokens(neon)["mira_vex"][0] == "v0"


def test_she_is_not_listed_while_asleep_or_away(neon) -> None:
    from engine.game.clock import set_clock
    from engine.scenes import default_api

    set_clock(neon, day=1, hour=4)
    assert default_api.trade_offer(neon)["vendors"] == []


def test_with_the_key_false_no_scheduled_vendor_is_listed(neon, monkeypatch) -> None:
    from engine.config import get_config
    from engine.scenes import default_api

    monkeypatch.setitem(get_config()._data["trade"], "scheduled_vendors", False)
    assert default_api.trade_offer(neon)["vendors"] == []
    assert default_api.vendor_tokens(neon) == {}
