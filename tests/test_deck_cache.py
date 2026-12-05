"""
The deck caches (v0.28.0 T8 fix round 1, review I2). `director.due()` and `rearm()` read every deck the story
ships on every call; NEON CITY's 57 decks overflowed `_read_deck`'s LRU of 32, so every call re-read and
re-parsed every file (0 hits in 2394). The YAML cache now holds every shipped story's decks, and the parsed
`Deck` is memoised beside it on the file, its mtime and the bounds that clamped it.
"""

from __future__ import annotations

import copy
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]


def _story_decks() -> dict[str, int]:
    out = {}
    for manifest in sorted((REPO / "games").glob("*/game.yaml")):
        paths = (yaml.safe_load(manifest.read_text(encoding="utf-8")) or {}).get("paths") or {}
        rel = str(paths.get("decks") or "").strip()
        if rel:
            out[manifest.parent.name] = len(list((REPO / rel).glob("*.yaml")))
    return out


def test_the_caches_hold_every_shipped_storys_decks() -> None:
    from engine.content import deck

    counts = _story_decks()
    assert counts["neon-city"] == 57
    for cache in (deck._read_deck, deck._parsed_deck):
        assert sum(counts.values()) * 2 <= cache.cache_info().maxsize, (cache, counts)


@pytest.fixture()
def neon():
    from engine.games import registry

    registry.activate("neon-city")
    try:
        yield
    finally:
        registry.deactivate()


def test_a_second_due_reads_and_parses_nothing(neon) -> None:
    from engine.content import deck, director
    from engine.game.procgen import new_game_state

    state = new_game_state(player_name="Ash", seed=7)
    director.due(state)
    read, parsed = deck._read_deck.cache_info(), deck._parsed_deck.cache_info()
    director.due(state)
    director.rearm(state)
    assert deck._read_deck.cache_info().misses == read.misses
    assert deck._parsed_deck.cache_info().misses == parsed.misses


def test_a_deck_is_parsed_once_for_its_file_and_bounds(neon) -> None:
    from engine.challenges import spec
    from engine.content import deck

    first = deck.load_deck("c9_the_pen")
    assert deck.load_deck("c9_the_pen") is first
    # Another story's bounds (the validator's scope) clamp afresh: the memo is keyed on them too.
    with spec.bounds_of({"gold": 1}, spec.allowed_effect_types()):
        other = deck.load_deck("x3_the_proxy")
    assert other is not deck.load_deck("x3_the_proxy")


def test_play_changes_no_parsed_deck(neon, monkeypatch) -> None:
    """The memo hands one `Deck` to every caller (and, hosted, every session on the worker): nothing in play
    may write into a deck, a card or a beat. A walk through act one, the toll and the gate deals and answers
    menus, sequences and checks; every deck afterwards equals its deep copy from before."""
    from engine.content import deck
    from tests import neon_walks as nw

    before = {d: copy.deepcopy(deck.load_deck(d)) for d in deck.deck_ids()}
    run = nw.Run(seed=7)
    nw.no_narrator(monkeypatch)
    nw.open_the_gate(run)
    assert len(set(run.dealt)) > 15
    for deck_id, snapshot in before.items():
        assert deck.load_deck(deck_id) == snapshot, deck_id
