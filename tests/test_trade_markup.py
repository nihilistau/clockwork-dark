"""E3 -- a counter's markup by condition (v0.28.0 spec §6.3, §12.3)."""

from __future__ import annotations

import pytest


@pytest.fixture()
def neon():
    from engine.game import procgen
    from engine.games import registry

    registry.activate("neon-city")
    try:
        yield procgen.new_game_state(player_name="Ash", seed=7)
    finally:
        registry.deactivate()


def _heat(state, value: int) -> None:
    """Heat to ``value`` on a new state (every test gets a fresh one, at heat 0)."""
    from engine.game.effects import apply_effect

    if value:
        apply_effect(state, {"type": "value", "name": "heat", "delta": value, "why": "test"})


#: heat -> (the buy-side factor, its label); the clean quote is read first so the arithmetic has a known base.
TIERS = [(0, 11, None), (19, 11, None), (20, 12, "NOTICED +6%"), (45, 13, "WANTED +16%"),
         (70, 14, "HUNTED +30%"), (90, 17, "BURNED +50%"), (100, 17, "BURNED +50%")]


@pytest.mark.parametrize("heat, price, label", TIERS)
def test_the_first_matching_row_marks_up_the_buy_side(neon, heat: int, price: int, label) -> None:
    """Ines's `synth_beer` is listed at 10 and clean-quotes 11 at the opening (the neutral standing's
    1.10), so the clean price is pinned first; the marked prices are written out (11 x 1.06, 1.16, 1.30, 1.50)."""
    from engine.game import trade

    clean = trade.quote(neon, "ines_barbosa", "synth_beer")
    assert clean["unit_price"] == 11 and "markup" not in clean
    _heat(neon, heat)
    quote = trade.quote(neon, "ines_barbosa", "synth_beer")
    assert quote["unit_price"] == price
    assert quote.get("markup", {}).get("label") == label
    assert ("markup" in quote) is (label is not None)


def test_the_sell_side_is_untouched(neon) -> None:
    from engine.game import trade

    calm = trade.quote(neon, "mira_vex", "salvage_tech", side=trade.SELL)
    _heat(neon, 80)
    hot = trade.quote(neon, "mira_vex", "salvage_tech", side=trade.SELL)
    assert hot["unit_price"] == calm["unit_price"] and "markup" not in hot


def test_the_validator_reads_every_row(tmp_path) -> None:
    from engine.game import trade

    assert trade.markup_problem([{"when": {"flag": "x"}, "factor": 1.2, "label": "UP"}]) is None
    assert "factor" in trade.markup_problem([{"when": {"flag": "x"}, "factor": 3.5, "label": "UP"}])
    assert "label" in trade.markup_problem([{"when": {"flag": "x"}, "factor": 1.2}])
    assert "when" in trade.markup_problem([{"factor": 1.2, "label": "UP"}])
    assert "days_in_stage" in trade.markup_problem([{"when": {"days_in_stage": 1}, "factor": 1.2, "label": "UP"}])


def test_the_trade_payload_carries_the_label_only_when_marked(neon) -> None:
    """NEON CITY's `procgen.npcs` is empty, so `/api/trade` lists no vendor on its own (review I2, tried and
    reverted in fix round 1: listing the scheduled vendors moved HUE & CRY's `/api/trade` recording; T11a
    owns it); the test places Mira at the Grid as a procgen row would."""
    from engine.scenes import default_api

    neon.procgen.npcs = [{"id": "mira_vex", "location_id": "the_grid", "role": "fixer"}]
    neon.location_id = "the_grid"

    def spoof(state):
        rows = [r for v in default_api.trade_offer(state)["vendors"] for r in v["sells"] if r["id"] == "cooldown_spoof"]
        assert len(rows) == 1
        return rows[0]

    assert "markup" not in spoof(neon)
    _heat(neon, 45)
    assert spoof(neon)["markup"] == {"factor": 1.16, "label": "WANTED +16%"}


def test_rho_refuses_to_buy_from_the_hunted(neon) -> None:
    from engine.game import trade

    _heat(neon, 69)
    assert trade.quote(neon, "rho", "ice_fragment", side=trade.SELL)["ok"] is True
    _heat(neon, 1)
    refused = trade.quote(neon, "rho", "ice_fragment", side=trade.SELL)
    assert refused["ok"] is False
    assert refused["reason"] == "The Pit does not enjoy the company you attract."


def test_each_sells_row_is_quoted_once(neon, monkeypatch) -> None:
    """Review M6: `/api/trade` reads a row's price and markup from ONE buy quote."""
    from engine.game import trade
    from engine.scenes import default_api

    neon.procgen.npcs = [{"id": "mira_vex", "location_id": "the_grid", "role": "fixer"}]
    neon.location_id = "the_grid"
    real = trade.quote
    calls = []

    def spy(state, npc_id, item_id, side=trade.BUY, qty=1):
        calls.append((npc_id, item_id, side))
        return real(state, npc_id, item_id, side, qty)

    monkeypatch.setattr(trade, "quote", spy)
    default_api.trade_offer(neon)
    assert calls.count(("mira_vex", "cooldown_spoof", trade.BUY)) == 1, calls


def test_the_buy_receipt_names_the_markup_and_the_summary_says_so(neon) -> None:
    """Review M9 (audit question 2): the prose can attribute the price to the marked-up counter."""
    from engine.agents.prompts import summarise_receipt
    from engine.game import trade

    neon.stats.gold = 1000
    plain = trade.buy(neon, "ines_barbosa", "synth_beer")
    assert plain["success"] and "markup" not in plain
    assert "marked up" not in summarise_receipt({"skill": "trade", "result": plain, "success": True})
    _heat(neon, 45)
    marked = trade.buy(neon, "ines_barbosa", "synth_beer")
    assert marked["markup"] == {"factor": 1.16, "label": "WANTED +16%"}
    line = summarise_receipt({"skill": "trade", "result": marked, "success": True})
    assert "marked up" in line and "WANTED +16%" in line, line


def test_the_validator_reports_a_malformed_markup_in_a_story(tmp_path) -> None:
    """Review M5: `check_tables` reports `markup_problem` as an ERROR with ref `markup`."""
    import yaml

    from engine.games import validation
    from tests.test_story_content_integrity import _story

    tables = tmp_path / "tables"
    tables.mkdir()
    (tables / "trade.yaml").write_text(
        yaml.safe_dump({"version": 1, "markup": [{"when": {"flag": "x"}, "factor": 9.0, "label": "UP"}]}),
        encoding="utf-8")
    issues = validation.errors_only(validation.validate_story(_story(tmp_path, {"tables": str(tables)})))
    assert any("markup" in str(i) and "factor" in str(i) for i in issues), [str(i) for i in issues]
