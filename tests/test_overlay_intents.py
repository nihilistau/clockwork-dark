"""
The overlay intent path (v0.25.0 E2, spec §6.2, §7.1-§7.2; rule 1).

An overlay hands the server `{action, target}`. The server checks it against
an UNCAPPED legality list for a closed set of verbs (`overlay_targets`), under
the turn lock, runs the turn with it -- and refuses in words otherwise: before
the turn (`turn_error`, nothing ran) for a pair not on offer, in the PROSE for
a scene that owns the turn. The narrator's capped catalogue does not move.
"""

from __future__ import annotations

import json
from typing import Any, Iterator

import pytest

from engine.games import registry
from tests import flagship_overhaul_recorder as rec

PROMPTS: list[str] = []


@pytest.fixture
def flagship() -> Iterator[None]:
    registry.activate("clockwork-dark")
    try:
        yield
    finally:
        registry.deactivate()


def _state(seed: int = 7) -> Any:
    from engine.game.procgen import new_game_state

    return new_game_state(seed=seed)


def _at(state: Any, place: str, hour: int) -> None:
    """Stand somewhere at an hour (the clock moved by its one writer)."""
    from engine.game.clock import advance_time, hours_until

    state.location_id = place
    if state.world_hour != hour:
        advance_time(state, hours_until(state, hour))


def _grant(state: Any, item_id: str, qty: int = 1) -> None:
    """Through ``inventory.grant`` (the ``item`` effect, name and tags from the registry), so a
    thing edible by its tags alone is carried as food, as every real grant carries it."""
    from engine.game import inventory

    inventory.grant(state, item_id, qty)


def _run(state: Any, intent: dict, *, overlay: bool) -> dict:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game.engine import GameEngine, active_engine

    engine = GameEngine(state)
    with active_engine(engine):
        (receipt,) = execute_intent(intent, engine, overlay=overlay)
    return receipt


def _edible(n: int) -> list[str]:
    from engine.game import inventory

    return sorted(i for i in inventory.load_items() if inventory.is_edible(i))[:n]


def test_the_capped_catalogue_is_the_best_eight_uncapped_rows(flagship) -> None:
    from engine.game import intents

    state = _state()
    for item_id in _edible(10):
        _grant(state, item_id)
    rows = intents.overlay_targets(state)["eat"]
    assert len(rows) >= 10
    verb = intents.find_verb(intents.legal_intents(state), "eat")
    assert verb is not None and len(verb.options) == 8
    assert list(verb.options) == [r for r in rows if r in set(verb.options)]   # a subset, in order
    kept = set(verb.options)
    ranks = [intents._rank_of(r) for r in intents._eat_rows(state)]
    worst_kept = max(intents._rank_of(r) for r in intents._eat_rows(state) if (r.target, r.label) in kept)
    assert worst_kept <= sorted(ranks)[7]


def test_a_ninth_sellable_thing_is_legal_from_the_overlay_with_its_own_label(flagship, monkeypatch) -> None:
    from engine.game import intents, trade

    state = _state()
    _at(state, "edgewood_bakery", 9)
    monkeypatch.setattr(trade, "deals_in", lambda npc_id, item_id: True)
    monkeypatch.setattr(trade, "refusal_to_buy", lambda st, npc_id: "")
    monkeypatch.setattr(trade, "quote", lambda *a, **k: {"unit_price": 1, "unit_kind": "clean"})
    for item_id in _edible(10):
        _grant(state, item_id)
    rows = intents.overlay_targets(state)["sell"]
    verb = intents.find_verb(intents.legal_intents(state), "sell")
    assert verb is not None and len(verb.targets) == 8 and len(rows) >= 10
    assert list(verb.options) == rows[:8]
    ninth, label = rows[8]
    intent = {"action": "sell", "target": ninth}
    assert intents.describe_intent(state, intent) == ""
    assert intents.describe_overlay_intent(state, intent) == f"Sell: {label}"
    assert _run(state, intent, overlay=True)["skill"] == "trade_sell"
    assert _run(state, intent, overlay=False)["skill"] == "sell"          # a legality refusal


def _ten_rows(monkeypatch, state: Any, action: str) -> None:
    """Give ``buy``, ``work`` or ``craft`` ten legal rows here, past the narrator's eight: the
    flagship offers fewer than nine of each at any one place, so the source each row function
    reads is widened to ten (the rows themselves are still built by ``intents``)."""
    from engine.game import economy, trade
    from engine.skills.builtin import mechanics

    if action == "buy":
        monkeypatch.setattr(trade, "vendors_at", lambda *a, **k: ["npc_maris"])
        monkeypatch.setattr(trade, "browse", lambda st, npc_id: {
            "ok": True, "vendor": "Maris",
            "sells": [{"item_id": f"thing_{n:02d}", "name": f"Thing {n}", "price": 1, "affordable": True}
                      for n in range(10)]})
    elif action == "work":
        monkeypatch.setattr(economy, "available", lambda *a, **k: [
            {"id": f"shift_{n:02d}", "name": f"Shift {n}"} for n in range(10)])
    else:
        monkeypatch.setattr(mechanics, "craftable_here", lambda st: [
            (f"recipe_{n:02d}", f"Recipe {n}") for n in range(10)])


@pytest.mark.parametrize("action", ["buy", "work", "craft"])
def test_the_narrators_eight_are_the_first_eight_overlay_rows(flagship, monkeypatch, action: str) -> None:
    from engine.game import intents

    state = _state()
    _ten_rows(monkeypatch, state, action)
    rows = intents.overlay_targets(state)[action]
    verb = intents.find_verb(intents.legal_intents(state), action)
    assert len(rows) == 10
    assert verb is not None and list(verb.options) == rows[:8]
    ninth, label = rows[8]
    intent = {"action": action, "target": ninth}
    assert intents.describe_intent(state, intent) == ""
    assert intents.describe_overlay_intent(state, intent) == f"{intents.OVERLAY_WORDS[action]}: {label}"


def _first(items: dict, key: str, state: Any) -> str:
    from engine.game import inventory

    for item_id, row in sorted(items.items()):
        if isinstance(row.get(key), dict) and (key != "equip" or inventory.equip_spec(item_id)):
            _grant(state, item_id)
            if key != "use" or not inventory.use_refusal(state, item_id):
                return item_id
    raise AssertionError(f"no flagship item with a usable {key}: block")


def test_use_equip_and_unequip_pass_only_with_the_overlay_mark(flagship) -> None:
    from engine.game import intents, inventory

    state = _state()
    items = inventory.load_items()
    wear = _first(items, "equip", state)
    use = _first(items, "use", state)
    refused = _run(state, {"action": "equip", "target": wear}, overlay=False)
    assert refused["refused"] and refused["skill"] == "equip"
    worn = _run(state, {"action": "equip", "target": wear}, overlay=True)
    assert worn["skill"] == "equip_item" and worn["success"]
    assert wear in [t for t, _ in intents.overlay_targets(state)["unequip"]]
    off = _run(state, {"action": "unequip", "target": wear}, overlay=True)
    assert off["skill"] == "unequip_item" and off["success"]
    used = _run(state, {"action": "use", "target": use}, overlay=True)
    assert used["skill"] == "use_item"


@pytest.mark.parametrize("slug", rec.SEVEN)
def test_no_storys_grammar_offers_an_overlay_only_verb(slug: str) -> None:
    from engine.game import intents, procgen

    with rec.active(slug):
        state = procgen.new_game_state(player_name="Ash", seed=rec.OPENING_SEED)
        actions = {v.action for v in intents.legal_intents(state)}
    assert not actions & intents.OVERLAY_ONLY_ACTIONS


def test_a_press_while_an_encounter_is_open_is_refused_and_the_encounter_is_untouched(flagship) -> None:
    import copy

    from engine.game import encounter, intents

    state = _state()
    _grant(state, _edible(1)[0])
    encounter.begin(state, "lost_child_at_the_treeline")
    before = copy.deepcopy(state.encounter)
    target = intents.overlay_targets(state)["eat"][0][0]
    receipt = _run(state, {"action": "eat", "target": target}, overlay=True)
    assert receipt["refused"] and receipt["result"]["error"] == intents.OVERLAY_SCENE_REFUSAL
    assert state.encounter == before


def test_a_press_while_a_card_is_dealt_is_refused_and_the_card_is_untouched() -> None:
    import copy

    from engine.content import director
    from engine.game import intents

    with rec.active("dev-story"):
        from engine.content import deck as deck_module

        state = _state()
        deck_id = deck_module.deck_ids()[0]
        assert director.begin(state, deck_id, forced_card=deck_module.load_deck(deck_id).cards[0].id)["ok"]
        before = copy.deepcopy(state.scene)
        receipt = _run(state, {"action": "eat", "target": "anything"}, overlay=True)
    assert receipt["refused"] and receipt["result"]["error"] == intents.OVERLAY_SCENE_REFUSAL
    assert state.scene == before


# -- through the doors ----------------------------------------------------------------------------


def _stub_llm():
    from engine.agents.prompts import storyteller_persona

    def fake(messages, **_):
        persona = storyteller_persona().strip().splitlines()[0]
        if not any(persona in str(m.get("content", "")) for m in messages):
            return "Nothing is said, at length."
        PROMPTS.append(json.dumps(messages))
        return json.dumps({"narration": rec.NARRATION, "choices": [{"id": "a", "text": "Go on"},
                                                                   {"id": "b", "text": "Look about"}]})

    return fake


@pytest.fixture
def game(flagship, monkeypatch):
    from engine.scenes import default_scene, default_state

    PROMPTS.clear()
    monkeypatch.setattr(default_state, "_background_tick", lambda state: 0.0)
    scene, app = default_scene.create_app(testing=True, llm_fn=_stub_llm())
    http = app.test_client()
    body = http.post("/api/game/new", json={"seed": 7}).get_json()
    session = scene.store.require(body["session_id"])
    return scene, app, http, session


def test_the_route_lists_every_verb_and_whether_a_scene_owns_the_turn(game) -> None:
    from engine.game import intents

    _scene, _app, http, session = game
    answer = http.get("/api/intents/overlay", query_string={"session_id": session.session_id}).get_json()
    assert answer["scene_owns_turn"] is False
    assert set(answer["actions"]) == set(intents.OVERLAY_ACTIONS)
    assert http.get("/api/intents/overlay", query_string={"session_id": "000000000000"}).status_code == 404


def test_a_failed_offer_read_is_not_a_scene_owning_the_turn(game, monkeypatch) -> None:
    """T14 (review c-m5): a failed read answers nothing pressable, never `scene_owns_turn: true`, so no
    overlay says "Answer what is in front of you first" with nothing in front of the player."""
    from engine.scenes import default_api

    _scene, _app, http, session = game

    def broken(_state):
        raise RuntimeError("a half-moved world")

    monkeypatch.setattr(default_api, "overlay_offer", broken)
    answer = http.get("/api/intents/overlay", query_string={"session_id": session.session_id})
    assert answer.status_code == 200
    assert answer.get_json() == {"scene_owns_turn": False, "actions": {}}


def test_an_unknown_action_is_refused_before_any_turn(game) -> None:
    scene, app, _http, session = game
    sio = scene.socketio.test_client(app)
    turn = session.engine.state.turn_number
    sio.get_received()
    sio.emit("overlay_action", {"session_id": session.session_id, "intent": {"action": "dance", "target": "x"}})
    (event,) = [e for e in sio.get_received() if e["name"] == "turn_error"]
    assert event["args"][0]["busy"] is False and event["args"][0]["stale_choice"] is True
    assert session.engine.state.turn_number == turn and not PROMPTS


def test_an_overlay_pair_stale_before_the_turn_is_refused_with_nothing_run(game) -> None:
    _scene, _app, http, session = game
    gold = session.engine.state.stats.gold
    answer = http.post("/api/game/choice", json={
        "session_id": session.session_id, "overlay_intent": {"action": "buy", "target": "npc_maris/no_such_loaf"}})
    assert answer.status_code == 409 and answer.get_json()["stale_choice"] is True
    assert session.engine.state.stats.gold == gold and not PROMPTS


def test_a_pair_listed_a_turn_ago_and_gone_now_is_refused_with_nothing_run(game) -> None:
    """Review Focus 2, exactly (T14 review, d4): a pair the overlay list held, pressed after the world
    moved under it (the coin spent elsewhere), is refused before any turn: 409, stale, nothing run."""
    from engine.game import intents, inventory
    from engine.game.effects import apply_effect

    _scene, _app, http, session = game
    state = session.engine.state
    _at(state, "edgewood_bakery", 9)
    listed = http.get("/api/intents/overlay", query_string={"session_id": session.session_id}).get_json()
    target = listed["actions"]["buy"][0]["target"]
    from engine.scenes.default_api import vendor_tokens

    # A stranger's row carries the barter screen's token (spec 16.2): read the real id back.
    real = {tok: npc for npc, (tok, _l, _k) in vendor_tokens(state, session.ledger).items()}
    head, _, item_id = target.partition("/")
    assert head in real, head                                  # the stranger is a token, not an id
    assert f"{real.get(head, head)}/{item_id}" in [t for t, _ in intents.overlay_targets(state)["buy"]]
    apply_effect(state, {"type": "gold", "delta": -state.stats.gold})     # the coin spent since
    assert f"{real.get(head, head)}/{item_id}" not in [t for t, _ in intents.overlay_targets(state)["buy"]]
    carried, turn = inventory.quantity(state, item_id), state.turn_number
    answer = http.post("/api/game/choice", json={
        "session_id": session.session_id, "overlay_intent": {"action": "buy", "target": target}})
    assert answer.status_code == 409 and answer.get_json()["stale_choice"] is True
    assert state.stats.gold == 0 and inventory.quantity(state, item_id) == carried
    assert state.turn_number == turn and not PROMPTS


def test_a_pair_made_stale_under_the_lock_reaches_the_prose(game) -> None:
    from engine.game import intents
    from engine.game.effects import apply_effect
    from engine.scenes.default_state import run_turn

    _scene, _app, _http, session = game
    state = session.engine.state
    _at(state, "edgewood_bakery", 9)
    rows = intents.overlay_targets(state)["buy"]
    assert rows, "Maris sells at the bakery at nine"
    apply_effect(state, {"type": "gold", "delta": -state.stats.gold})     # the coin spent elsewhere
    run_turn(session, "The player chooses: buy", intent={"action": "buy", "target": rows[0][0]}, overlay=True)
    assert PROMPTS and intents.OVERLAY_STALE in PROMPTS[-1]      # the refusal, in the narrator's input


def test_a_press_while_an_encounter_is_open_reaches_the_prose_and_leaves_it_open(game) -> None:
    import copy

    from engine.game import encounter, intents
    from engine.scenes.default_state import run_turn

    _scene, _app, _http, session = game
    state = session.engine.state
    _grant(state, _edible(1)[0])
    encounter.begin(state, "lost_child_at_the_treeline")
    before = copy.deepcopy(state.encounter)
    target = intents.overlay_targets(state)["eat"][0][0]
    run_turn(session, "The player chooses: eat", intent={"action": "eat", "target": target}, overlay=True)
    assert intents.OVERLAY_SCENE_REFUSAL in PROMPTS[-1]
    assert encounter.active(state) and state.encounter["id"] == before["id"]


def test_a_legal_press_runs_its_skill_and_the_turn_carries_it(game) -> None:
    from engine.game import intents, inventory

    scene, app, _http, session = game
    state = session.engine.state
    _grant(state, _edible(1)[0])
    target = intents.overlay_targets(state)["eat"][0][0]
    carried = inventory.quantity(state, target)
    sio = scene.socketio.test_client(app)
    sio.emit("join_session", {"session_id": session.session_id})
    sio.get_received()
    sio.emit("overlay_action", {"session_id": session.session_id,
                                "intent": {"action": "eat", "target": target}, "label": "ignored"})
    names = [e["name"] for e in sio.get_received()]
    assert "turn_update" in names and "turn_error" not in names
    assert PROMPTS and "The player chooses: Eat:" in PROMPTS[-1]
    assert inventory.quantity(state, target) == carried - 1      # the eat skill ran: one eaten


def test_a_second_overlay_press_while_a_turn_runs_is_busy(game) -> None:
    """Review Focus 3 (T14 review, d5): a real listed purchase pressed while a turn holds the lock is
    answered busy and buys nothing; pressed again once the lock is free, it buys once."""
    from engine.game import intents, inventory

    scene, app, _http, session = game
    state = session.engine.state
    _at(state, "edgewood_bakery", 9)
    target = intents.overlay_targets(state)["buy"][0][0]
    item_id = target.split("/", 1)[1]
    gold, carried = state.stats.gold, inventory.quantity(state, item_id)
    press = {"session_id": session.session_id, "intent": {"action": "buy", "target": target}}
    sio = scene.socketio.test_client(app)
    sio.get_received()
    assert session.lock.acquire(blocking=False)
    try:
        sio.emit("overlay_action", press)
    finally:
        session.lock.release()
    (event,) = [e for e in sio.get_received() if e["name"] == "turn_error"]
    assert event["args"][0]["busy"] is True and not PROMPTS
    assert state.stats.gold == gold and inventory.quantity(state, item_id) == carried
    sio.emit("overlay_action", press)
    assert inventory.quantity(state, item_id) == carried + 1
    assert 0 < gold - state.stats.gold                  # one price paid, once


def test_typed_text_still_carries_no_intent(game) -> None:
    from engine.scenes.default_state import resolve_player_intent

    _scene, _app, _http, session = game
    assert resolve_player_intent(session, "custom", "I eat the loaf") == {}


def test_a_use_receipt_says_what_was_used_once() -> None:
    """An item with no authored ``text`` gets ``inventory.use``'s default line; the summary must not
    double it ("used the X: You use the X."). An authored line is kept after the name."""
    from engine.agents.prompts import summarise_receipt

    plain = {"skill": "use_item", "result": {"ok": True, "name": "Whetstone", "text": "You use the whetstone."}}
    assert summarise_receipt(plain) == "used the whetstone."
    authored = {"skill": "use_item", "result": {"ok": True, "name": "Poultice bandage",
                                                "text": "The wound closes under it."}}
    assert summarise_receipt(authored) == "used the poultice bandage: The wound closes under it."


def test_a_strangers_counter_can_be_pressed_and_is_not_named() -> None:
    from engine.game.procgen import new_game_state
    from engine.memory.ledger import StoryLedger
    from engine.scenes.default_api import overlay_offer, trade_offer

    registry.activate("clockwork-dark")
    state = new_game_state(seed=3)
    state.location_id = "edgewood_square"
    ledger = StoryLedger()                                     # nobody met yet
    offer = overlay_offer(state, ledger)["actions"]
    vendors = trade_offer(state, ledger)["vendors"]
    assert vendors and all(not v["known"] and v["npc_id"].startswith("v") for v in vendors)
    targets = {r["target"] for r in offer["buy"]} | {r["target"] for r in offer["sell"]}
    assert targets and all(t.split("/")[0].startswith("v") for t in targets)
    assert not any("Odran" in r["label"] for r in offer["buy"])
    for v in vendors:
        for row in v["sells"]:
            if row["price"] <= state.stats.gold:
                assert f"{v['npc_id']}/{row['id']}" in targets


def test_a_token_resolves_to_the_real_vendor_and_a_bad_one_is_stale() -> None:
    from engine.game import intents
    from engine.scenes.default_state import SessionStore, resolve_overlay_intent

    registry.activate("clockwork-dark")
    session = SessionStore().create(seed=3)
    session.engine.state.location_id = "edgewood_square"
    session.engine.state.stats.gold = 999
    intent, sentence, refusal = resolve_overlay_intent(session, {"action": "buy", "target": "v0/candle"})
    assert refusal == "" and intent["target"] == "npc_odran/candle" and sentence
    assert "Odran" not in sentence
    _i, _s, refusal = resolve_overlay_intent(session, {"action": "buy", "target": "v9/candle"})
    assert refusal == intents.OVERLAY_STALE


# -- v0.27.0 E4: five verbs for the contracts overlay and the oath ----------------------------------

NEW_VERBS = {"bargain", "discharge", "renegotiate", "cut", "swear"}


@pytest.fixture
def garden_state() -> Iterator[Any]:
    with rec.active("wicked-garden"):
        yield _state(seed=1)


@pytest.fixture
def garden_engine(garden_state) -> Iterator[Any]:
    from engine.game.engine import GameEngine, active_engine

    engine = GameEngine(garden_state)
    with active_engine(engine):
        yield engine


def _effect(state: Any, **effect: Any) -> dict:
    from engine.game.effects import apply_effect

    return apply_effect(state, effect)


@pytest.mark.parametrize("slug", rec.SEVEN)
def test_every_story_lists_the_five_new_verbs(slug: str) -> None:
    from engine.game import intents

    with rec.active(slug):
        rows = intents.overlay_targets(_state(seed=1))
    assert NEW_VERBS <= set(rows)
    if slug != "wicked-garden":
        # The opt-in (spec 6.4): a story without `overlay_verbs: true` or `swear_when:` lists no row.
        assert all(rows[verb] == [] for verb in NEW_VERBS), {v: rows[v] for v in NEW_VERBS}


def test_without_the_opt_in_no_thread_verb_lists_a_row(garden_state, monkeypatch) -> None:
    from engine.game import intents, threads

    _effect(garden_state, type="thread", op="seal", template="hospitality_dawn")
    _effect(garden_state, type="flag", flag="deck_played_day_01_guest", value=True)
    assert intents.overlay_targets(garden_state)["discharge"]
    monkeypatch.setattr(threads, "overlay_verbs_open", lambda: False)
    rows = intents.overlay_targets(garden_state)
    assert all(rows[v] == [] for v in ("bargain", "discharge", "renegotiate", "cut")), rows


def test_the_overlay_only_verbs_never_reach_any_grammar() -> None:
    from engine.game import intents

    assert {"renegotiate", "cut", "swear"} <= intents.OVERLAY_ONLY_ACTIONS
    assert "bargain" not in intents.OVERLAY_ONLY_ACTIONS and "discharge" not in intents.OVERLAY_ONLY_ACTIONS
    assert intents.OVERLAY_DURING_CARD == frozenset({"swear"})


def test_swear_is_unlisted_before_the_mirror_and_listed_after(garden_state) -> None:
    from engine.game import intents

    # On a new state only the fail-forward is eligible, and it is never swearable: make one real
    # ending eligible first (E6d reads only `market_true_debt`).
    _effect(garden_state, type="flag", flag="market_true_debt")
    assert intents.overlay_targets(garden_state)["swear"] == []
    _effect(garden_state, type="flag", flag="mirror_shown")
    swearable = {t for t, _ in intents.overlay_targets(garden_state)["swear"]}
    assert "E6d" in swearable and "E4e" not in swearable


def test_a_story_with_no_swear_when_lists_no_swear_row(garden_state, monkeypatch) -> None:
    from engine.game import endings, intents

    _effect(garden_state, type="flag", flag="market_true_debt")
    _effect(garden_state, type="flag", flag="mirror_shown")
    assert intents.overlay_targets(garden_state)["swear"]
    real = endings.load_rules
    monkeypatch.setattr(endings, "load_rules", lambda: {k: v for k, v in real().items() if k != "swear_when"})
    assert intents.overlay_targets(garden_state)["swear"] == []


def _deal_the_mirrors(state: Any) -> None:
    from engine.content import director

    _effect(state, type="flag", flag="market_true_debt")
    _effect(state, type="flag", flag="mirror_shown")
    # `day_08_mirrors` deals only once day 7 is played: without this nothing is dealt, no card owns
    # the turn, and the test would pass without the exemption.
    _effect(state, type="flag", flag="deck_played_day_07_reckoning", value=True)
    receipt = director.begin(state, "day_08_mirrors")
    assert receipt["ok"] and director.active(state), receipt


def test_swear_is_executed_while_a_card_owns_the_turn_and_the_card_is_unchanged(garden_engine) -> None:
    import copy

    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import endings, intents

    state = garden_engine.state
    _deal_the_mirrors(state)
    before = copy.deepcopy(state.scene)
    out = execute_intent({"action": "swear", "target": "E6d"}, garden_engine, overlay=True)
    assert not out[0].get("refused"), out
    assert endings.intent(state) == "E6d" and state.scene == before
    refused = execute_intent({"action": "discharge", "target": "anything"}, garden_engine, overlay=True)
    assert refused[0].get("refused")
    assert intents.OVERLAY_SCENE_REFUSAL in str(refused[0]), refused    # the scene guard, not staleness


def test_all_five_are_refused_while_an_encounter_owns_the_turn(flagship) -> None:
    import copy

    from engine.game import encounter, intents

    state = _state()
    encounter.begin(state, "lost_child_at_the_treeline")
    before = copy.deepcopy(state.encounter)
    for verb in sorted(NEW_VERBS):
        receipt = _run(state, {"action": verb, "target": "x"}, overlay=True)
        assert receipt["refused"] and receipt["result"]["error"] == intents.OVERLAY_SCENE_REFUSAL, verb
    assert state.encounter == before


def test_swear_is_refused_while_a_challenge_owns_the_turn(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import endings, intents

    state = garden_engine.state
    _effect(state, type="flag", flag="market_true_debt")
    _effect(state, type="flag", flag="mirror_shown")
    assert intents.overlay_targets(state)["swear"]
    state.challenge = {"id": "a_gauntlet", "kind": "gauntlet", "step": 0}
    out = execute_intent({"action": "swear", "target": "E6d"}, garden_engine, overlay=True)
    assert out[0].get("refused") and intents.OVERLAY_SCENE_REFUSAL in str(out[0]), out
    assert endings.intent(state) == endings.NONE_ID


def test_a_swear_before_the_mirror_is_refused_in_words(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent

    state = garden_engine.state
    _effect(state, type="flag", flag="market_true_debt")
    out = execute_intent({"action": "swear", "target": "E6d"}, garden_engine, overlay=True)
    assert out[0].get("refused") and "oath" in str(out[0]), out


def test_an_ineligible_ending_is_refused_and_nothing_is_sworn(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import endings

    state = garden_engine.state
    _effect(state, type="flag", flag="mirror_shown")
    out = execute_intent({"action": "swear", "target": "E1a"}, garden_engine, overlay=True)
    assert out[0].get("refused"), out
    assert endings.intent(state) == endings.NONE_ID


def test_refuse_is_never_a_renegotiation_of_a_live_thread(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import intents, threads

    state = garden_engine.state
    gift = _effect(state, type="thread", op="gift", item_id="collar_soft_thorns",
                   name="Collar of Soft Thorns", **{"from": "sophia"})
    thread_id = gift["thread"]["id"]
    assert f"{thread_id}/refuse" not in {t for t, _ in intents.overlay_targets(state)["renegotiate"]}
    out = execute_intent({"action": "renegotiate", "target": f"{thread_id}/refuse"}, garden_engine, overlay=True)
    assert out[0].get("refused")
    assert threads.get(state, thread_id)["status"] == "active"


def test_the_skill_refuses_a_refuse_variant_before_it_writes(garden_engine) -> None:
    import json

    from engine.game import threads
    from engine.skills.builtin.scenes import renegotiate_thread

    state = garden_engine.state
    gift = _effect(state, type="thread", op="gift", item_id="collar_soft_thorns",
                   name="Collar of Soft Thorns", **{"from": "sophia"})
    thread_id = gift["thread"]["id"]
    out = json.loads(renegotiate_thread(f"{thread_id}/refuse"))
    assert out["ok"] is False and "cut" in out["error"]
    assert threads.get(state, thread_id)["status"] == "active" and len(state.threads) == 1


def test_a_renegotiation_press_transforms_the_live_thread(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import intents, threads

    state = garden_engine.state
    gift = _effect(state, type="thread", op="seal", template="obligation_gift")
    thread_id = gift["thread"]["id"]
    assert f"{thread_id}/service_named" not in {t for t, _ in intents.overlay_targets(state)["renegotiate"]}
    _effect(state, type="value", name="knowledge", set=30, why="test")
    assert f"{thread_id}/service_named" in {t for t, _ in intents.overlay_targets(state)["renegotiate"]}
    out = execute_intent({"action": "renegotiate", "target": f"{thread_id}/service_named"},
                         garden_engine, overlay=True)
    assert not out[0].get("refused"), out
    assert threads.get(state, thread_id)["status"] == "transformed"
    fresh = [t for t in state.threads if t.get("parent_id") == thread_id]
    assert len(fresh) == 1 and fresh[0]["status"] == "active"
    assert state.flags.get("service_named_owed")


def test_a_cut_press_spends_the_knife_and_breaks_the_thread(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import intents, threads

    state = garden_engine.state
    gift = _effect(state, type="thread", op="seal", template="obligation_gift")
    thread_id = gift["thread"]["id"]
    assert intents.overlay_targets(state)["cut"] == []             # no knife carried
    _grant(state, "mirror_glass_knife")
    rows = dict(intents.overlay_targets(state)["cut"])
    assert f"{thread_id}/mirror_glass_knife" in rows
    out = execute_intent({"action": "cut", "target": f"{thread_id}/mirror_glass_knife"},
                         garden_engine, overlay=True)
    assert not out[0].get("refused"), out
    assert threads.get(state, thread_id)["status"] == "broken"
    assert not any(e.id == "mirror_glass_knife" and e.qty > 0 for e in state.inventory)


def test_a_stale_cut_or_renegotiation_pair_is_refused(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent

    state = garden_engine.state
    gift = _effect(state, type="thread", op="seal", template="obligation_gift")
    thread_id = gift["thread"]["id"]
    for action, target in (("cut", f"{thread_id}/mirror_glass_knife"),
                           ("renegotiate", f"{thread_id}/service_named"),
                           ("cut", "no_thread/law")):
        out = execute_intent({"action": action, "target": target}, garden_engine, overlay=True)
        assert out[0].get("refused"), (action, out)


def test_a_bargain_and_a_discharge_press_run_their_skills(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import intents, threads

    state = garden_engine.state
    _effect(state, type="flag", flag="entry_mode_guest")
    assert "hospitality_dawn" in {t for t, _ in intents.overlay_targets(state)["bargain"]}
    out = execute_intent({"action": "bargain", "target": "hospitality_dawn"}, garden_engine, overlay=True)
    assert not out[0].get("refused"), out
    (thread,) = threads.active(state)
    _effect(state, type="flag", flag="deck_played_day_01_guest", value=True)
    assert thread["id"] in {t for t, _ in intents.overlay_targets(state)["discharge"]}
    out = execute_intent({"action": "discharge", "target": thread["id"]}, garden_engine, overlay=True)
    assert not out[0].get("refused") and threads.get(state, thread["id"])["status"] == "discharged"


def _patched_garden(tmp_path: Any, key: str, edit: Any) -> Any:
    """The Garden's manifest with one of its rule files copied to tmp, edited and pointed at."""
    import shutil

    import yaml

    from engine.games import registry

    manifest = registry.get("wicked-garden")
    rules = tmp_path / f"{key}.yaml"
    shutil.copy(manifest.resolve(manifest.paths[key]), rules)
    doc = yaml.safe_load(rules.read_text(encoding="utf-8"))
    edit(doc)
    rules.write_text(yaml.safe_dump(doc), encoding="utf-8")
    return type(manifest)(**{**manifest.__dict__, "paths": {**manifest.paths, key: str(rules)}})


def test_the_validator_refuses_an_overlay_verbs_that_is_not_a_bool(tmp_path) -> None:
    from engine.games import validation

    patched = _patched_garden(tmp_path, "threads", lambda doc: doc.__setitem__("overlay_verbs", "yes"))
    errors = [f"{i.ref_id}|{i.message}" for i in validation.errors_only(validation.validate_story(patched))]
    assert any(e.startswith("overlay_verbs|threads_overlay_verbs_type") for e in errors), errors


def test_the_validator_checks_swear_when_against_the_condition_grammar(tmp_path) -> None:
    from engine.games import validation

    patched = _patched_garden(tmp_path, "endings",
                              lambda doc: doc.__setitem__("swear_when", {"no_such_predicate": 1}))
    errors = [f"{i.ref_id}|{i.message}" for i in validation.errors_only(validation.validate_story(patched))]
    assert any(e.startswith("swear_when|") for e in errors), errors


# -- T4 fix round 1 ---------------------------------------------------------------------------------


def test_a_live_service_bargain_is_not_settleable_until_its_moment(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import intents, threads

    state = garden_engine.state
    ashen = _effect(state, type="thread", op="seal", template="ashen_service_owed")["thread"]["id"]
    assert ashen not in {t for t, _ in intents.overlay_targets(state)["discharge"]}
    out = execute_intent({"action": "discharge", "target": ashen}, garden_engine, overlay=True)
    assert out[0].get("refused") and threads.get(state, ashen)["status"] == "active", out
    _effect(state, type="flag", flag="ashen_collection_due")
    assert ashen in {t for t, _ in intents.overlay_targets(state)["discharge"]}


@pytest.mark.parametrize("template,flag", [
    ("hospitality_dawn", "deck_played_day_01_guest"),
    ("three_nights_or_truths", "deck_played_day_03_heat"),
    ("briar_witness", "deck_played_day_09_finale"),
])
def test_each_garden_bargain_waits_for_its_own_moment(garden_state, template: str, flag: str) -> None:
    from engine.game import intents

    thread = _effect(garden_state, type="thread", op="seal", template=template)["thread"]["id"]
    assert thread not in {t for t, _ in intents.overlay_targets(garden_state)["discharge"]}
    _effect(garden_state, type="flag", flag=flag, value=True)
    assert thread in {t for t, _ in intents.overlay_targets(garden_state)["discharge"]}


def test_a_renegotiated_service_keeps_the_requirement(garden_state) -> None:
    from engine.game import intents

    _effect(garden_state, type="thread", op="seal", template="obligation_gift")
    _effect(garden_state, type="value", name="knowledge", set=30, why="test")
    thread = next(t for t, _ in intents.overlay_targets(garden_state)["renegotiate"] if t.endswith("/service_named"))
    from engine.game import threads
    tid = thread.split("/")[0]
    assert threads.transform(garden_state, tid, "service_named")["ok"]
    (new,) = threads.active(garden_state)
    assert garden_state.flags.get("service_named_owed")
    assert new["id"] not in {t for t, _ in intents.overlay_targets(garden_state)["discharge"]}


def test_an_already_sworn_ending_is_not_offered_and_says_so(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import intents

    state = garden_engine.state
    _effect(state, type="flag", flag="market_true_debt")
    _effect(state, type="flag", flag="mirror_shown")
    execute_intent({"action": "swear", "target": "E6d"}, garden_engine, overlay=True)
    assert "E6d" not in {t for t, _ in intents.overlay_targets(state)["swear"]}
    assert "already" in intents.overlay_refusal(state, {"action": "swear", "target": "E6d"}).lower()


def test_a_stale_renegotiation_gets_its_own_reason(garden_state) -> None:
    from engine.game import intents

    tid = _effect(garden_state, type="thread", op="seal", template="obligation_gift")["thread"]["id"]
    why = intents.overlay_refusal(garden_state, {"action": "renegotiate", "target": f"{tid}/service_named"})
    assert why != intents.OVERLAY_STALE and "table" in why
    why = intents.overlay_refusal(garden_state, {"action": "renegotiate", "target": f"{tid}/refuse"})
    assert "cut" in why


def test_the_cut_press_reads_cut_with_the_law(garden_state) -> None:
    from engine.game import intents

    _effect(garden_state, type="thread", op="seal", template="hospitality_dawn")
    _effect(garden_state, type="value", name="knowledge", set=60, why="test")
    (row,) = [r for r in intents.overlay_targets(garden_state)["cut"] if r[0].endswith("/law")]
    assert row[1].startswith("the law: ")
    tid = row[0].split("/")[0]
    assert intents.describe_overlay_intent(garden_state, {"action": "cut", "target": f"{tid}/law"}).startswith("Cut with the law: ")


# -- T14 (review finding 2): the three overlay-only thread and oath verbs reach the narrator in words --


def _narration_input(receipt: dict) -> str:
    from engine.agents.prompts import receipts_block

    return receipts_block([receipt])


def _no_ids(text: str, *ids: str) -> None:
    for raw in ("ending_intent", "_t", "obligation_gift", "service_named", "mirror_glass_knife", *ids):
        assert raw not in text, (raw, text)


def test_a_renegotiation_reaches_the_narrator_as_terms_not_ids(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent

    state = garden_engine.state
    old = _effect(state, type="thread", op="seal", template="obligation_gift")["thread"]
    _effect(state, type="value", name="knowledge", set=30, why="test")
    (receipt,) = execute_intent({"action": "renegotiate", "target": f"{old['id']}/service_named"},
                                garden_engine, overlay=True)
    assert not receipt.get("refused"), receipt
    text = _narration_input(receipt)
    _no_ids(text, old["id"])
    new = next(t for t in state.threads if t.get("parent_id") == old["id"])
    assert str(old["terms"]).rstrip(".") in text and str(new["terms"]) in text, text


def test_a_cut_reaches_the_narrator_as_the_cutters_words_and_the_terms(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import inventory

    state = garden_engine.state
    thread = _effect(state, type="thread", op="seal", template="obligation_gift")["thread"]
    _grant(state, "mirror_glass_knife")
    (receipt,) = execute_intent({"action": "cut", "target": f"{thread['id']}/mirror_glass_knife"},
                                garden_engine, overlay=True)
    assert not receipt.get("refused"), receipt
    text = _narration_input(receipt)
    _no_ids(text, thread["id"])
    assert inventory.name_of("mirror_glass_knife").lower() in text.lower() and str(thread["terms"]) in text, text


def test_an_oath_reaches_the_narrator_by_its_label(garden_engine) -> None:
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import endings

    state = garden_engine.state
    _effect(state, type="flag", flag="market_true_debt")
    _effect(state, type="flag", flag="mirror_shown")
    (receipt,) = execute_intent({"action": "swear", "target": "E6d"}, garden_engine, overlay=True)
    assert not receipt.get("refused"), receipt
    text = _narration_input(receipt)
    _no_ids(text, "E6d", *endings.declared())
    assert str(endings.declared()["E6d"]["label"]) in text, text


def test_each_verbs_refusal_in_the_skill_reaches_the_prose_in_words(garden_engine) -> None:
    """A pair that went stale under the lock: the skill's own "no", with no id in it (rule 1)."""
    from engine.agents.tool_dispatcher import execute_tool
    from engine.game import endings

    state = garden_engine.state
    thread = _effect(state, type="thread", op="seal", template="obligation_gift")["thread"]
    _effect(state, type="flag", flag="mirror_shown")
    for name, args in (("renegotiate_thread", {"target": f"{thread['id']}/service_named"}),
                       ("cut_thread", {"target": f"{thread['id']}/mirror_glass_knife"}),
                       ("cut_thread", {"target": "no_thread/law"}),
                       ("swear_ending", {"ending_id": "E1a"})):
        receipt = {**execute_tool(name, args, garden_engine), "refused": True}
        assert receipt["result"].get("ok") is False, (name, receipt)
        text = _narration_input(receipt)
        assert "REFUSED" in text and str(receipt["result"].get("error") or "").strip(), (name, text)
        _no_ids(text.replace(f"the {name} did NOT", "the skill did NOT"), thread["id"], "no_thread",
                *endings.declared())


def test_an_overlay_cut_refusal_names_no_cutter_id(garden_engine) -> None:
    from engine.game import intents

    state = garden_engine.state
    thread = _effect(state, type="thread", op="seal", template="obligation_gift")["thread"]
    reason = intents.overlay_refusal(state, {"action": "cut", "target": f"{thread['id']}/mirror_glass_knife"})
    _no_ids(reason, thread["id"])
