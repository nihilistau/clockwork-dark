"""READ RECEIPTS' per-action caches (v0.26.0 T4, spec §10.2): each one equal to what it replaced, immutable, and
cleared by a story activation.

Each cache is a pure function of its full input (the key, plus the active story's data, which a story activation
resets through ``engine.games.caches.reset_all_caches``), so it cannot go stale. These tests hold every one to the
computation it replaced (written out here, as it read before T4), to an immutable memo (a caller cannot change what
the next caller is given), and to the reset (``reset_all_caches`` empties it, and the next call recomputes).
"""

from __future__ import annotations

import random
from typing import Any

import pytest

from tests.social_fixtures import matched, receipts_active, receipts_state  # noqa: F401


# -- the computations as they read before T4 ---------------------------------------------------------------------


def _label_scan(table: str, ident: Any) -> str:
    """apps._label_of before T4: a linear scan of the population table."""
    from engine.social import population

    for row in population.table(table):
        if isinstance(row, dict) and row.get("id") == ident:
            return str(row.get("label", ident))
    return ident


def _phrases_uncached(name: str) -> tuple[str, ...]:
    """agreement._phrases before T4: the list re-normalised on every call."""
    from engine import social
    from engine.social import agreement

    return tuple(p for p in (agreement._norm(str(x)) for x in (social.data("relationships").get(name) or ())) if p)


def _name_forms_uncached(name: str) -> set[str]:
    """agreement.name_forms before T4."""
    from engine.agents.cast import COMMON_WORDS
    from engine.social import agreement

    words = [w.strip(".,'") for w in agreement._norm(name).split()]
    if not words or words[0] == "the":
        return set()
    ordinary = set(_phrases_uncached("ordinary_names"))
    return {w for w in words if len(w) >= agreement.MIN_NAME_TOKEN and w not in COMMON_WORDS and w not in ordinary}


def _player_key_uncached(player: dict[str, Any]) -> str:
    """population._player_key before T4."""
    from engine.social import population

    discovery = player.get("discovery") or {}
    spec = population._filter_spec()
    mode = f"{spec.get('sex', 'opposite')}|{bool(spec.get('age_from_discovery', True))}"
    return f"{mode}|{player.get('sex', '')}|{discovery.get('age_min', '')}|{discovery.get('age_max', '')}"


def _order_uncached(state: Any, name: str, day: int) -> list[int]:
    """apps.order before T4: the whole day's pool reshuffled on every read."""
    from engine.game.rng import SOCIAL_MATCH, stable_rng
    from engine.social import population

    indices = list(population.pool(name)) + list(population.overlap(name))
    stable_rng(state.rng_seed, f"{SOCIAL_MATCH}:deck:{name}:{day}").shuffle(indices)
    return indices


def _people(state: Any, count: int = 60) -> list[Any]:
    """The first ``count`` people of every dating app's deck today (the profiles a card reads)."""
    from engine.social import apps, population

    out = []
    for name in apps.dating_apps():
        if apps.deck_kind(name) not in apps.DECKS:
            continue
        for index in apps.order(state, name, apps.deck_day(state.world_clock_hours))[:count]:
            out.append(population.profile(state, population.pid_for(index)))
    return out


# -- B1: the population tables' labels --------------------------------------------------------------------------


TABLES = ("jobs", "neighbourhoods", "photo_set", "hobbies")


def test_labels_equal_the_scan_for_every_person_on_the_decks(receipts_state, matched) -> None:
    from engine.social import apps, population

    matched("matchstick")
    people = _people(receipts_state)
    assert people
    for person in people:
        pairs = [("jobs", person.job), ("neighbourhoods", person.neighbourhood),
                 *(("photo_set", p) for p in person.photos), *(("hobbies", h) for h in person.hobbies)]
        for table, ident in pairs:
            assert apps._label_of(table, ident) == _label_scan(table, ident), (table, ident)
    for table in TABLES:
        assert apps._label_of(table, "no_such_id") == "no_such_id"
        rows = [r for r in population.table(table) if isinstance(r, dict)]
        assert len(apps._labels(table)) == len({r.get("id") for r in rows})


def test_labels_are_memoised_immutable_and_cleared_on_activation(receipts_active) -> None:
    from engine.games import caches
    from engine.social import apps

    first = apps._labels("jobs")
    assert first and apps._labels("jobs") is first
    with pytest.raises(TypeError):
        first["new"] = "x"  # type: ignore[index]
    assert apps._labels.cache_info().hits >= 1
    caches.reset_all_caches()
    assert apps._labels.cache_info().currsize == 0
    again = apps._labels("jobs")
    assert again == first and again is not first


def test_warming_builds_the_label_and_phrase_tables_for_read_receipts_only(receipts_active) -> None:
    from engine.games import caches
    from engine.social import agreement, apps

    caches.reset_all_caches()
    caches._warm_social_tables()
    assert apps._labels.cache_info().currsize == len(TABLES)
    assert agreement._phrases_table.cache_info().currsize == 1


# -- B2: the agreement check's phrases and name forms --------------------------------------------------------------


def test_phrases_equal_the_uncached_lists(receipts_active) -> None:
    from engine import social
    from engine.social import agreement

    table = agreement._phrases_table()
    names = set(agreement.PHRASE_LISTS) | {"meet_denials", "no_such_list"}
    names |= {k for k, v in social.data("relationships").items() if isinstance(v, list)}
    for name in sorted(names):
        assert agreement._phrases(name) == _phrases_uncached(name), name
        assert isinstance(agreement._phrases(name), tuple)
    assert all(isinstance(v, tuple) for v in table.values())
    with pytest.raises(TypeError):
        table["negations"] = ()  # type: ignore[index]


def test_phrases_table_is_cleared_on_activation(receipts_active) -> None:
    from engine.games import caches
    from engine.social import agreement

    first = agreement._phrases_table()
    assert agreement._phrases_table() is first
    caches.reset_all_caches()
    assert agreement._phrases_table.cache_info().currsize == 0
    assert agreement._phrases_table() == first


def test_name_forms_equal_the_uncached_forms(receipts_state, matched) -> None:
    from engine.social import agreement

    matched("matchstick")
    names = [p.name for p in _people(receipts_state)]
    names += ["The Archivist", "", "Kit Marlowe", "Dr. Max O'Neil", "Sam", "  ", "Ana-Maria   Lopez"]
    names += list(_phrases_uncached("ordinary_names"))[:5]
    for name in names:
        assert agreement.name_forms(name) == _name_forms_uncached(name), name


def test_name_forms_is_memoised_immutable_and_cleared_on_activation(receipts_active) -> None:
    from engine.games import caches
    from engine.social import agreement

    first = agreement.name_forms("Maya Okafor")
    assert isinstance(first, frozenset)
    assert agreement.name_forms("Maya Okafor") is first
    assert agreement.name_forms.cache_info().hits >= 1
    with pytest.raises(AttributeError):
        first.add("x")  # type: ignore[attr-defined]
    caches.reset_all_caches()
    assert agreement.name_forms.cache_info().currsize == 0
    assert agreement.name_forms("Maya Okafor") == first


# -- B3: the player's key for a person's draw ----------------------------------------------------------------------


PLAYERS = (
    {},
    {"sex": "female"},
    {"sex": "male", "discovery": {"age_min": 25, "age_max": 38}},
    {"sex": "female", "discovery": {"age_min": 30}},
    {"sex": "female", "discovery": {"age_max": 40, "distance": "near"}, "name": "Sam"},
)


def test_player_key_equals_the_uncached_key(receipts_state) -> None:
    from engine.social import population

    players = [*PLAYERS, receipts_state.social.get("player") or {}]
    for player in players:
        assert population._player_key(player) == _player_key_uncached(player), player


def test_player_key_is_memoised_and_pure_on_the_filter(receipts_active, monkeypatch) -> None:
    """B3 reads the filter fresh on every call and keys on it, so a filter changed in place is a new key
    (tests/test_social_population.py's F7 tests change it with no reset)."""
    from engine.social import population

    player = {"sex": "male", "discovery": {"age_min": 25, "age_max": 38}}
    key = population._player_key(player)
    assert isinstance(key, str)
    hits = population._player_key_of.cache_info().hits
    assert population._player_key(player) == key
    assert population._player_key_of.cache_info().hits == hits + 1
    monkeypatch.setitem(population._filter_spec(), "sex", "same")
    assert population._player_key(player) == _player_key_uncached(player) != key
    assert population._player_key_of.cache_info().maxsize == 256


def test_player_key_with_an_unhashable_value_still_answers(receipts_active) -> None:
    from engine.social import population

    player = {"sex": "female", "discovery": {"age_min": [25], "age_max": 38}}
    assert population._player_key(player) == _player_key_uncached(player)


# -- B4: the day's deck order -------------------------------------------------------------------------------------


def test_order_equals_the_reshuffle_on_every_app_and_day(receipts_state) -> None:
    from engine.social import apps

    for name in apps.dating_apps():
        if apps.deck_kind(name) not in apps.DECKS:
            continue
        for day in (0, 1, 7, 19, 60):
            assert apps.order(receipts_state, name, day) == _order_uncached(receipts_state, name, day), (name, day)


def test_order_indices_are_memoised_immutable_and_cleared_on_activation(receipts_state) -> None:
    from engine.games import caches
    from engine.social import apps

    name = next(n for n in apps.dating_apps() if apps.deck_kind(n) in apps.DECKS)
    first = apps.order(receipts_state, name, 3)
    info = apps._order_indices.cache_info()
    assert info.currsize >= 1
    assert apps.order(receipts_state, name, 3) == first
    assert apps._order_indices.cache_info().hits > info.hits
    # A caller may shuffle what it is given (matching's "Likes you" pick does): never the memo.
    random.Random(1).shuffle(first)
    assert apps.order(receipts_state, name, 3) == _order_uncached(receipts_state, name, 3)
    assert apps.order(receipts_state, name, 4) != apps.order(receipts_state, name, 3)
    memo = apps._order_indices(apps._story(), receipts_state.rng_seed, name, 3,
                               len(_order_uncached(receipts_state, name, 3)))
    assert isinstance(memo, tuple)
    assert sorted(memo) == list(range(len(memo)))
    caches.reset_all_caches()
    assert apps._order_indices.cache_info().currsize == 0


def test_order_indices_are_bounded() -> None:
    from engine.social import apps

    assert apps._order_indices.cache_info().maxsize == 64


def test_the_top_card_read_lazily_equals_the_scan_over_the_reshuffle(receipts_state, matched) -> None:
    """`_scan` maps the memoised positions one at a time (`apps._Mapped`): the same card the whole order gave."""
    from engine.social import apps, population

    matched("matchstick")
    for name in apps.dating_apps():
        if apps.deck_kind(name) not in apps.DECKS:
            continue
        current = apps.app_state(receipts_state, name)
        ordered = _order_uncached(receipts_state, name, int(current["day"]))
        expected = None
        for position in range(int(current.get("deck_pos", 0)), len(ordered)):
            pid = population.pid_for(ordered[position])
            if not apps.touched(receipts_state, pid, name) and apps.shows(receipts_state, population.profile(receipts_state, pid)):
                expected = (position, pid)
                break
        assert apps._scan(receipts_state, name) == expected, name


# -- B6: the catalogue's media asks ------------------------------------------------------------------------------


def test_app_capabilities_and_labels_are_memoised_and_cleared_on_activation(receipts_active) -> None:
    from engine import social
    from engine.games import caches
    from engine.social import apps

    rows = social.data("apps").get("apps") or {}
    for name, row in rows.items():
        assert apps.capabilities(name) == tuple(str(c) for c in row.get("capabilities") or ())
        assert apps.label(name) == str(row.get("label") or name)
        assert apps.capabilities(name) is apps.capabilities(name)
    assert apps.capabilities.cache_info().hits >= len(rows)
    caches.reset_all_caches()
    assert apps.capabilities.cache_info().currsize == 0 and apps.label.cache_info().currsize == 0
    caches._warm_social_tables()
    assert apps.capabilities.cache_info().currsize == len(rows) == apps.label.cache_info().currsize


def test_a_media_ask_refusal_names_them_only_when_too_soon(receipts_state, matched, monkeypatch) -> None:
    """`media.ask_refusal` looks their name up only for the "too soon" refusal (B6), and says the same words."""
    from engine.social import media, messaging, relationships

    tid = matched("matchstick")
    pid = receipts_state.social["threads"][tid]["pid"]
    looked: list[str] = []
    real = relationships._name
    monkeypatch.setattr(relationships, "_name", lambda state, who: looked.append(who) or real(state, who))
    reasons = {kind: media.ask_refusal(receipts_state, pid, tid, kind) for kind in messaging.MEDIA_KINDS}
    too_soon = [kind for kind, why in reasons.items() if why.startswith("It's too soon")]
    assert len(looked) == len(too_soon)
    for kind in too_soon:
        assert real(receipts_state, pid) in reasons[kind]
