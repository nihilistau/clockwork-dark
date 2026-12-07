"""
THE LONG CON's card-only walks (v0.29.0 spec §4.6, §12.2; Plan decision 5): a run from a new game in which no
narrative flag is raised by the narrator (`no_narrator` patches `QuestEngine.set_narrative_flag` to raise),
the detective moves only by roads through the travel intent (so the Hillcrest gates are walked, not skipped),
acts only by the engine's verbs (`execute_intent`; the book's through `overlay=True`) and card answers, and is
kept on their feet only by rest: hunger is 0 in this story (`data/rules/survival.yaml`), and the walk takes
the office's cot (`sleep_bed`, a short rest anywhere else) before a road when stamina is under 30. Never a
flag, a standing, an item, money or heat by hand.

A turn here is the game's own order around the narration: quests, the deal, the dealt card answered, quests
again. One deck deals a turn (`director.ensure_scene`), so a place where several decks are due deals them on
successive turns, in deck-id order; `settle()` takes those turns without moving the clock. Every card answer
is recorded with what it moved (`moved(card_id, name)`), so a walk can tell a card's own price from the
stage hook the same turn ran.

THE DEFAULT ANSWER (Revision 1, I3): a dealt card the walk did not script is answered `not_yet` where it
offers one, and its first offered beat only where it does not (`L1`, `C1`, `TI_02`, and the sequences `D1`,
`TI_01`, `TI_03`, `TI_04` and `AR1`, whose one offered answer is `resolve`: every beat in order). The interview's
decks deal one a turn in their flags' order (`the_interview`, `ti_02_what_you_give_him`, then `ti_03_the_statement`
or `ti_04_he_lets_you_out`), so `settle()` plays a forced interview through. NEON CITY's walker answers the
first beat everywhere; here that would let `H2` (dealt 16-19 at the harbour, `h1` before `h2` by id) close
`the_harbour` while a walk waits for `H1`, and take another ending's chain by accident. A walk that meets `L1` or `C1` unscripted meets it deliberately.

Version: v0.2.0 [2026-12-08]
"""

from __future__ import annotations

from collections import deque
from typing import Any, Optional

#: The beat a walk gives a card it did not script, where the card offers it.
NOT_YET = "not_yet"

#: The office, where the cot is (`sleep_bed`'s `locations:`); a short rest anywhere else.
OFFICE = "the_office"

#: Under this stamina the walk rests before it takes a road (`sleep_bed`; `rest_short` away from the office).
TIRED = 30

#: The money, read beside the story's declared values.
GOLD = "gold"

#: The case (`data/quests/the_case/the_dead_man_photographed.yaml`).
CASE = "the_dead_man_photographed"


def no_narrator(monkeypatch) -> None:
    from engine.game.quests import QuestEngine

    def refuse(*_a, **_k):
        raise AssertionError("a card-only walk raised a narrative flag")
    monkeypatch.setattr(QuestEngine, "set_narrative_flag", staticmethod(refuse))


class Run:
    def __init__(self, seed: int = 7, answers: Optional[dict[str, str]] = None, *,
                 state: Any = None) -> None:
        """A walk on a new game of ``seed``, or on ``state`` when one is passed."""
        from engine.game.procgen import new_game_state
        from engine.memory.ledger import StoryLedger

        self.state = state if state is not None else new_game_state(player_name="Ash", seed=seed)
        self.ledger = StoryLedger()
        #: A deck the walk leaves undealt (its door): ``turn`` stops when it is due.
        self.stop_at = ""
        #: True once ``stop_at`` came due on a turn.
        self.at_door = False
        self.answers = dict(answers or {})
        self.explicit = frozenset(answers or {})
        self.dealt: list[str] = []
        self.answered: list[tuple[str, str]] = []
        #: (card id, hours waited) for every ``wait_for``; 0 when the card was already due.
        self.waits: list[tuple[str, float]] = []
        self.empty_deals: list[str] = []
        #: Where in ``dealt`` the present stay began (set on each arrival).
        self.arrived = 0
        #: card id -> (before, after) snapshots of every value and the money, around its own answer.
        self.records: dict[str, tuple[dict[str, float], dict[str, float]]] = {}
        #: Every answer in order: (card id, beat, {name: change} for each value it moved).
        self.log: list[tuple[str, str, dict[str, float]]] = []
        #: Where the walk goes to wait (the office's cot; a walk carrying neither the coat nor the carbon waits
        #: at the harbour, since the office would deal it the drawer that locks).
        self.home = OFFICE

    # -- reading -------------------------------------------------------------------------------------

    def value(self, name: str) -> float:
        """A declared value (`heat`, `standing`, `the_frame`) or the money (`gold`)."""
        from engine.state.active import store_for

        if name == GOLD:
            return float(self.state.stats.gold)
        return float(store_for(self.state).get(name))

    def _snapshot(self) -> dict[str, float]:
        from engine.state.active import active_schema

        return {n: self.value(n) for n in list(active_schema().values) + [GOLD]}

    def moved(self, card_id: str, name: str) -> float:
        """What answering ``card_id`` (its last answer) moved ``name`` by."""
        before, after = self.records[card_id]
        return after[name] - before[name]

    def holds(self, condition: Any) -> bool:
        from engine.game.quests import evaluate_condition

        return bool(evaluate_condition(self.state, condition, ledger=self.ledger))

    def stage(self) -> int:
        """The case's open stage index (0 `check_the_morgue` .. 3 `the_cold_room`), or -1 once it is not
        active."""
        from engine.game import quests

        record = quests.progress_records(self.state).get(CASE)
        if record is None or record.status != "active":
            return -1
        return int(record.stage_index)

    # -- the turn ------------------------------------------------------------------------------------

    def _intent(self, intent: dict, *, overlay: bool = False) -> dict:
        from engine.agents.tool_dispatcher import execute_intent
        from engine.game.engine import GameEngine, active_engine

        engine = GameEngine(self.state)
        with active_engine(engine):
            receipts = execute_intent(intent, engine, overlay=overlay)
        assert receipts, (intent, "no receipt")
        return receipts[0]

    def _answer_encounter(self) -> None:
        from engine.game import encounter, intents

        for _ in range(8):
            if not encounter.active(self.state):
                return
            verbs = {v.action: v for v in intents.legal_intents(self.state)}
            assert "encounter" in verbs, ("an encounter with no approach", self.state.encounter)
            self._intent({"action": "encounter", "target": verbs["encounter"].options[0][0]})
        assert not encounter.active(self.state), self.state.encounter

    def _choose(self, card_id: str, offered: list[str]) -> str:
        chosen = self.answers.get(card_id, "")
        if card_id in self.explicit:
            assert chosen in offered, f"{card_id}: the walk's answer {chosen!r} is not offered: {offered}"
            return chosen
        return NOT_YET if NOT_YET in offered else offered[0]

    def turn(self) -> list[str]:
        """Quests, one deal, its cards answered, quests: the card ids dealt this turn."""
        from engine.content import director
        from engine.game.quests import QuestEngine

        self._answer_encounter()
        QuestEngine.evaluate(self.state, self.ledger)
        dealt: list[str] = []
        if self.stop_at and not director.active(self.state) \
                and director.due(self.state, ledger=self.ledger)[0] == self.stop_at:
            self.at_door = True
            return dealt
        for receipt in director.ensure_scene(self.state, ledger=self.ledger):
            result = receipt.get("result") or {}
            if result.get("error") == "no cards were eligible":
                self.empty_deals.append(str(result.get("deck_id")))
        while director.active(self.state):
            card = director.current_card(self.state)
            offered = [o["id"] for o in director.options(self.state)]
            chosen = self._choose(card.id, offered)
            before = self._snapshot()
            out = director.resolve(self.state, chosen=chosen, ledger=self.ledger)
            assert out.get("ok"), out
            after = self._snapshot()
            self.records[card.id] = (before, after)
            self.log.append((card.id, chosen, {k: after[k] - before[k] for k in after if after[k] != before[k]}))
            self.answered.append((card.id, chosen))
            self.dealt.append(card.id)
            dealt.append(card.id)
        QuestEngine.evaluate(self.state, self.ledger)
        if self.state.encounter:
            self._answer_encounter()
            dealt += self.turn()
        return dealt

    def settle(self, limit: int = 20) -> list[str]:
        """Turns without moving the clock until nothing more is dealt (several decks due at once)."""
        dealt: list[str] = []
        for _ in range(limit):
            got = self.turn()
            if not got:
                return dealt
            dealt += got
        raise AssertionError(f"still dealing after {limit} turns: {dealt[-8:]}")

    # -- moving --------------------------------------------------------------------------------------

    def roads(self) -> list[str]:
        """The places the travel intent offers from here (a closed road is never one)."""
        from engine.game import intents

        verb = next((v for v in intents.legal_intents(self.state) if v.action == "travel"), None)
        return [t for t, _ in verb.options] if verb else []

    def _route(self, place: str) -> list[str]:
        """Breadth-first over the open roads from here, neighbours in id order."""
        from engine.game.locations import get_edge, is_known, neighbours, road_refusal

        start = self.state.location_id
        seen, queue = {start: [start]}, deque([start])
        while queue:
            here = queue.popleft()
            for there in sorted(neighbours(here)):
                if there in seen or not is_known(self.state, there):
                    continue
                if get_edge(here, there) is None or road_refusal(self.state, here, there):
                    continue
                seen[there] = seen[here] + [there]
                queue.append(there)
        assert place in seen, f"no open road from {start} to {place}"
        return seen[place][1:]

    def go(self, place: str) -> list[str]:
        """Walk to ``place`` road by road (the fewest legs; name a waypoint to choose the way)."""
        dealt: list[str] = []
        while self.state.location_id != place:
            if self.state.stats.stamina < TIRED:
                dealt += self.rest("sleep_bed")
            leg = self._route(place)[0]
            assert leg in self.roads(), (leg, self.roads())
            receipt = self._intent({"action": "travel", "target": leg})
            assert receipt.get("success"), receipt
            self.arrived = len(self.dealt)
            dealt += self.settle()
        return dealt

    def rest(self, target: str = "rest_short") -> list[str]:
        """Two hours off the feet (`rest_short`), or the night (`sleep_bed`: the cot at the office)."""
        receipt = self._intent({"action": "rest", "target": target})
        assert receipt.get("success") and not receipt.get("refused"), receipt
        return self.settle()

    def wait_for(self, card_id: str, *, max_hours: int = 24) -> None:
        """Rest where the detective stands until ``card_id`` is dealt on this stay, recording the hours
        waited (0 when it was dealt on arrival or is dealt without a rest)."""
        day, hour = self.state.world_day, self.state.world_hour
        hours = 0.0
        self.settle()
        while card_id not in self.dealt[self.arrived:]:
            assert hours < max_hours, f"{card_id} never dealt in {max_hours} h (dealt {self.dealt[-8:]})"
            self.rest()
            hours = (self.state.world_day - day) * 24 + (self.state.world_hour - hour)
        self.waits.append((card_id, hours))

    def until(self, condition: Any, *, max_hours: int = 24 * 10) -> None:
        """Short rests where the detective stands until ``condition`` holds."""
        day, hour = self.state.world_day, self.state.world_hour
        while not self.holds(condition):
            hours = (self.state.world_day - day) * 24 + (self.state.world_hour - hour)
            assert hours < max_hours, f"never held in {max_hours} h: {condition}"
            self.rest()

    def answer(self, card_id: str, beat: str) -> None:
        """Name the beat the detective gives ``card_id`` (asserted offered when it is dealt)."""
        self.answers[card_id] = beat
        self.explicit = frozenset(self.explicit | {card_id})

    def forget(self, card_id: str) -> None:
        """Back to the default answer for ``card_id`` (`not_yet` where offered)."""
        self.answers.pop(card_id, None)
        self.explicit = frozenset(self.explicit - {card_id})

    def now(self) -> float:
        """Hours since the run's first midnight."""
        return (self.state.world_day - 1) * 24.0 + float(self.state.world_hour)

    def holding(self, item_id: str) -> bool:
        from engine.game import inventory

        return bool(inventory.holds(self.state, item_id))

    def wait_door(self, *, max_hours: int = 36) -> None:
        """Rest where the detective stands until ``stop_at`` comes due (the door, left undealt for the driver),
        recording the hours waited for it beside ``wait_for``'s."""
        assert self.stop_at, "no door to wait for"
        start = self.now()
        self.settle()
        while not self.at_door:
            assert self.now() - start < max_hours, f"{self.stop_at} never due in {max_hours} h (dealt {self.dealt[-8:]})"
            self.rest()
        self.waits.append((self.stop_at, self.now() - start))

    # -- the verbs -----------------------------------------------------------------------------------

    def _verb(self, intent: dict, *, overlay: bool = False) -> dict:
        receipt = self._intent(intent, overlay=overlay)
        assert receipt.get("success"), receipt
        self.settle()
        return receipt

    def work(self, job_id: str) -> dict:
        return self._verb({"action": "work", "target": job_id})

    def buy(self, npc_id: str, item_id: str) -> dict:
        """Through the book's counter rows (``overlay=True``), which list every row a vendor keeps."""
        return self._verb({"action": "buy", "target": f"{npc_id}/{item_id}"}, overlay=True)

    def use(self, item_id: str) -> dict:
        return self._verb({"action": "use", "target": item_id}, overlay=True)

    def press(self, intent: dict) -> dict:
        """An overlay verb (`discharge`, `bargain`, ...) pressed from the book."""
        return self._verb(intent, overlay=True)


# =====================================================================================================================
# v0.29.0 T8: the eight card-only paths to the six endings, and the walks that leave one clause unmet (spec §4.6,
# §12.1, §12.2). Every pass or failure a walk needs comes from its seed (SEEDS, UNEARNED_SEEDS), never a patched
# roll: a walk that needs a check to fail tries it and asserts it failed, so a seed on which it passed is not one
# the walk is pinned to. Where a walk needs a road scene's failure (the car's), it walks the harbour roads until
# one comes, bounded: roads, not a shortcut.
# =====================================================================================================================

LEDGER = "the_ledger_offices"
CADENZA = "cadenza_bar"
PRECINCT = "precinct_steps"
MIRADO = "club_mirado"
HILL = "hillcrest"
HARBOUR = "harbour_road"
DRYING = "the_drying_room"

CARBON = "weighbridge_carbon"
COAT = "the_dry_coat"
LAMP = "hand_lamp"
CARTON = "carton_of_cigarettes"
RYE = "bonded_rye"

#: Pell's prices (`data/economy.yaml`), read by the walks that shop.
PRICE = {LAMP: 8, CARTON: 9, RYE: 21}


def here(person: str) -> dict:
    return {"npc_here": person}


def _stage_at_least(index: int) -> dict:
    return {"quest_state": {"quest": CASE, "stage_at_least": index}}


def frame(run: Run) -> float:
    return run.value("the_frame")


# -- time -------------------------------------------------------------------------------------------------------------

def office_until(run: Run, hour: int) -> None:
    """Home to the office and off the feet until the next ``hour`` (or up to two hours short of it: rests come
    in twos and eights), the long stretches slept on the cot (``run.home``: a walk that must not stand in the
    office waits elsewhere, on short rests)."""
    run.go(run.home)
    gap = (hour - float(run.state.world_hour)) % 24
    target = run.now() + gap
    while target - run.now() >= 2:
        run.rest("sleep_bed" if target - run.now() >= 8 else "rest_short")


def _again(run: Run, place: str, person: str, done: Any, *, away: str, tries: int = 4) -> None:
    """Back to ``place`` (by way of ``away``) in ``person``'s hours until ``done`` holds: a repeatable card whose
    check failed re-arms when the walk leaves, and is dealt again on the next return."""
    for _ in range(tries):
        if run.holds(done):
            return
        run.go(away)
        run.go(place)
        if not run.holds(here(person)):
            run.until(here(person), max_hours=40)
    assert run.holds(done), (place, done, run.log[-6:])


# -- the spine (spec §4.6) --------------------------------------------------------------------------------------------

def take_the_case(run: Run, take: bool = True) -> None:
    """15:00 at the office, Delphine in the chair: `O1` dealt on the first turn."""
    run.answer("O1_the_retainer", "take_her_money" if take else NOT_YET)
    assert run.settle() == ["O1_the_retainer"], run.dealt


def morgue(run: Run, beat: str = "trade_for_it") -> None:
    """`L1` at the Ledger (Farrow 09-18); a failed `read_it_yourself` leaves the stage waiting, so the walk goes
    out and back until it passes."""
    run.answer("L1_the_morgue", beat)
    run.go(LEDGER)
    if not run.holds(here("npc_farrow")):
        run.until(here("npc_farrow"), max_hours=40)
    _again(run, LEDGER, "npc_farrow", _stage_at_least(1), away=OFFICE)


def bar(run: Run, beat: str = "make_her_laugh") -> None:
    """`C1` at the Cadenza (Sonia from 16:00); a failed `make_her_laugh` costs standing 4 and waits."""
    run.answer("C1_who_dresses_a_man", beat)
    run.go(CADENZA)
    if not run.holds(here("npc_sonia")):
        run.until(here("npc_sonia"), max_hours=40)
    _again(run, CADENZA, "npc_sonia", _stage_at_least(2), away=OFFICE)


def ask_the_hyphen(run: Run, *, tries: int = 2) -> bool:
    """`D2` at Club Mirado with Delphine there (17-20): `ask_about_the_hyphen` until it passes, at most
    ``tries`` evenings (each failure is heat +4 and the frame +1). True when the hyphen is named."""
    run.answer("D2_the_hyphen", "ask_about_the_hyphen")
    for attempt in range(tries):
        if attempt:
            run.go(CADENZA)
        run.go(MIRADO)
        if not run.holds(here("npc_delphine")):
            run.until(here("npc_delphine"), max_hours=40)
        assert ("D2_the_hyphen", "ask_about_the_hyphen") in run.answered, run.dealt[-6:]
        if run.holds({"flag": "nf_hyphen_named"}):
            break
    run.forget("D2_the_hyphen")
    return bool(run.holds({"flag": "nf_hyphen_named"}))


def to_the_harbour(run: Run, arrive: int) -> None:
    """The next ``arrive`` o'clock at the harbour: home, off the feet, then the three hours' walk down."""
    office_until(run, arrive - 3)
    run.go(HARBOUR)


def pay_pell(run: Run) -> None:
    """The careful harbour: there at 16:00, Sarn's `H2` declined, and the wait for Pell's 18:00 (spec §12.2's
    `H1` wait), fifteen dollars for the carbon."""
    assert run.state.stats.gold >= 15, run.state.stats.gold
    to_the_harbour(run, 16)
    run.answer("H2_over_sarns_shoulder", NOT_YET)
    run.answer("H1_pells_price", "pay_him")
    run.wait_for("H1_pells_price")
    assert run.stage() == 3, run.log[-4:]
    run.forget("H2_over_sarns_shoulder")


def read_the_carbon(run: Run, *, tries: int = 3, then_pell: bool = False) -> int:
    """The quick harbour: there by 14:00 and the wait for Sarn's 16:00 (an `H2` wait), the carbon read over his
    shoulder; a failure (heat +12, standing -6, the frame +1) leaves the stage waiting, and the walk comes back
    the next afternoon, or (``then_pell``) waits for Pell's `H1` that evening. Returns the failures."""
    run.answer("H2_over_sarns_shoulder", "read_it_over_his_shoulder")
    if then_pell:
        run.answer("H1_pells_price", "pay_him")
    fails = 0
    for _ in range(tries):
        to_the_harbour(run, 14)
        run.wait_for("H2_over_sarns_shoulder")
        if run.stage() == 3:
            break
        fails += 1
        if then_pell:
            run.wait_for("H1_pells_price")
            break
    assert run.stage() == 3, run.log[-6:]
    run.forget("H2_over_sarns_shoulder")
    run.forget("H1_pells_price")
    return fails


def shop(run: Run, *items: str) -> None:
    """At the harbour, Pell's counter (18-03): each of ``items`` bought through the book."""
    assert run.state.location_id == HARBOUR
    if not run.holds(here("npc_pell")):
        run.until(here("npc_pell"), max_hours=30)
    for item in items:
        assert run.state.stats.gold >= PRICE[item], (item, run.state.stats.gold)
        run.buy("npc_pell", item)


def cold_room(run: Run) -> None:
    """Down the lamp's road (`D1` closes the case and gives the coat), and back up to the harbour."""
    if not run.holding(LAMP):
        shop(run, LAMP)
    run.go(DRYING)
    assert "D1_the_cold_room" in run.dealt[run.arrived:], run.dealt[-6:]
    assert run.holds({"flag": "the_case_closed"})
    run.go(HARBOUR)


def report(run: Run) -> None:
    """`D3`'s `tell_her`: Delphine at Club Mirado (17-20), the manifest seen, the retainer live."""
    run.answer("D3_the_report", "tell_her")
    run.go(MIRADO)
    if not run.holds(here("npc_delphine")):
        run.until(here("npc_delphine"), max_hours=40)
    assert ("D3_the_report", "tell_her") in run.answered, run.dealt[-6:]
    assert run.holds({"flag": "reported_to_her"})


def earn(run: Run, gold: int, *, days: int = 4) -> None:
    """Shifts until the purse holds ``gold``: the Cadenza's door, then the weighbridge (a carton on success),
    each once a day (`data/tables/labour.yaml`), the cot between days."""
    from engine.game import economy

    for _ in range(days):
        for job, place in (("cadenza_door", CADENZA), ("weighbridge_nights", HARBOUR)):
            if run.state.stats.gold >= gold:
                return
            if economy.shifts_worked(run.state, job) == 0 and economy.shifts_worked(run.state) < 2:
                run.go(place)
                run.work(job)
        if run.state.stats.gold < gold:
            office_until(run, 8)
    assert run.state.stats.gold >= gold, run.state.stats.gold


def cool(run: Run, ceiling: float) -> None:
    """Cartons handed round (the book's `use`, heat -4 each) until heat is at or under ``ceiling``."""
    while run.value("heat") > ceiling:
        assert run.holding(CARTON), ("no carton left", run.value("heat"))
        run.use(CARTON)


def vouch(run: Run, floor: float) -> None:
    """Bonded rye left on a desk (the book's `use`, standing +6 each) until standing is at least ``floor``."""
    while run.value("standing") < floor:
        assert run.holding(RYE), ("no rye left", run.value("standing"))
        run.use(RYE)


def cartons_for(run: Run, ceiling: float, *, spare: float = 0) -> int:
    """How many cartons bring heat (plus ``spare``) to ``ceiling``, less those carried."""
    from engine.game import inventory

    need = max(0, int(-(-(run.value("heat") + spare - ceiling) // 4)))
    return max(0, need - int(inventory.quantity(run.state, CARTON)))


def harbour_legs(run: Run, done: Any, *, legs: int = 12, via: str = CADENZA) -> None:
    """Up and down the harbour road (to ``via`` and back: every leg in or out of `harbour_road` is the car's,
    spec §5.7) until ``done`` holds, wherever that leaves the detective; bounded."""
    for _ in range(legs):
        if done(run):
            break
        run.go(via)
        if done(run):
            break
        run.go(HARBOUR)
    assert done(run), ("the harbour roads never gave it", run.log[-4:])


def until_interview(run: Run, *, legs: int = 12) -> None:
    """The harbour roads walked until the frame fills and the car outside the laundry deals the interview."""
    harbour_legs(run, lambda r: "TI_01_the_small_room" in r.dealt, legs=legs)


def at_door(run: Run, deck_id: str, place: str, *, max_hours: int = 36) -> None:
    """To ``place`` and wait there until the door's deck comes due (left undealt for the driver)."""
    run.stop_at = deck_id
    run.go(place)
    run.wait_door(max_hours=max_hours)


# -- the paths --------------------------------------------------------------------------------------------------------

def stand(run: Run, deck_id: str, place: str, person: str, *, door: bool, max_hours: int = 36) -> None:
    """The walk's last step: at ``place`` in ``person``'s hours. With ``door`` the door's deck is waited for and
    left undealt for the driver; without it (an UNEARNED walk, whose door never comes due) the walk stands
    there with the door's person in."""
    if door:
        at_door(run, deck_id, place, max_hours=max_hours)
        return
    run.go(place)
    if not run.holds(here(person)):
        run.until(here(person), max_hours=max_hours)


def careful_case(run: Run, *, retainer: bool, laugh: bool = True, hyphen: bool = False) -> None:
    """The careful route to the harbour's door (spec §4.6): `L1` traded for, `C1` laughed (or the favour spent),
    `D2` asked at Mirado that evening (``hyphen``), money earned where the retainer was declined, and `H1` paid
    on day 2 after the 16:00-18:00 wait."""
    take_the_case(run, retainer)
    morgue(run, "trade_for_it")
    bar(run, "make_her_laugh" if laugh else "spend_a_favour")
    if hyphen:
        assert ask_the_hyphen(run), "the hyphen was never named"
    if run.state.stats.gold < 15 + PRICE[LAMP]:
        earn(run, 15 + PRICE[LAMP])
    pay_pell(run)


def lose_the_proof(run: Run) -> None:
    """Neither the coat nor the carbon (an UNEARNED walk's `proof`): the harbour roads walked until the frame
    fills and the interview comes, `TI_02_the_coat` (Ruse keeps it, the frame -2) and `TI_04` (-1), then the
    harbour roads until the car has taken the carbon. The frame stays under full."""
    run.answer("TI_02_what_you_give_him", "TI_02_the_coat")
    if run.state.location_id != HARBOUR:
        run.go(HARBOUR)
    until_interview(run)
    assert not run.holding(COAT) and "TI_04_he_lets_you_out" in run.dealt, run.dealt[-6:]
    harbour_legs(run, lambda r: not r.holding(CARBON))
    assert frame(run) < 4, frame(run)
    run.home = HARBOUR
    if run.state.location_id != HARBOUR:
        run.go(HARBOUR)


def fill_with_the_car(run: Run, *, cool_to: float = 0, legs: int = 16, to: int = 4) -> None:
    """The frame wound to ``to`` on the harbour roads. To full (4), the last car failure lands it on a road's far
    end with no hour spent after it, so `frame_full` (a clock beat, read only when hours pass) has not fired and
    the interview is not dealt. With ``cool_to`` heat is brought to it by cartons before each leg (the car's
    failure is heat +6)."""
    for _ in range(legs):
        if frame(run) >= to:
            break
        if cool_to:
            cool(run, cool_to)
        run.go(CADENZA if run.state.location_id == HARBOUR else HARBOUR)
    assert frame(run) >= to and "TI_01_the_small_room" not in run.dealt, (frame(run), run.dealt[-6:])


def car_into(run: Run, place: str, hours: tuple[int, int], *, quiet: float = 45, legs: int = 12) -> None:
    """T8 fix round 1 (review I1): the frame filled by the car on the road INTO ``place``, arriving in
    ``hours`` (``[start, end)``), so the walk ends at a door's place with its person in and no hour spent after
    the fill. The frame is wound to 3 first (anywhere); then the detective waits at the harbour until the leg
    would land in ``hours``, heat cooled so the car's +6 leaves it at ``quiet`` or under, and walks in, back
    out to the harbour and in again until a car fails on an inbound leg. A failure on the way OUT lands the
    frame at the harbour, and the walk asserts that never happened (a seed on which it does is not pinned)."""
    fill_with_the_car(run, to=3)
    assert frame(run) == 3, frame(run)
    leg = 2.0                                                           # every harbour road into ``place``'s here
    for _ in range(legs):
        if run.state.location_id != HARBOUR:
            run.go(HARBOUR)
            assert frame(run) < 4, ("the car filled the frame on the way out", run.dealt[-6:])
        while not (hours[0] <= (run.now() + leg) % 24 < hours[1]):
            run.rest()
        cool(run, quiet - 6)
        run.go(place)
        if frame(run) >= 4:
            break
    assert frame(run) >= 4 and "TI_01_the_small_room" not in run.dealt, (frame(run), run.dealt[-6:])


def flip_the_hour(run: Run) -> None:
    """An odd number of hours spent on roads that carry no car (the office, the Ledger and the precinct's
    triangle, an hour a side), back where the detective stood: the one way here to change the parity of the
    hour, since a rest and every round trip are even."""
    start = run.state.location_id
    for place in (OFFICE, LEDGER, PRECINCT, OFFICE, start):
        run.go(place)


def arrive_in(run: Run, place: str, hour: int, *, wait: str = CADENZA, leg: float = 1.0) -> None:
    """Walk to ``place`` from ``wait`` (one ``leg`` away), landing in the hour ``hour`` (``[hour, hour + 1)``):
    rested where ``wait`` is, the parity turned by ``flip_the_hour`` when two-hour rests cannot land it. The
    detective is rested first, so no road is preceded by the cot (which would move the hour)."""
    run.go(wait)
    while run.state.stats.stamina < TIRED + 10:
        run.rest()

    def gap() -> float:
        return (hour - leg - run.now()) % 24

    if 2 * -(-gap() // 2) - gap() >= 1:
        flip_the_hour(run)
        while run.state.stats.stamina < TIRED + 10:
            run.rest()
    assert 2 * -(-gap() // 2) - gap() < 1, gap()
    for _ in range(int(-(-gap() // 2))):
        run.rest()
    run.go(place)
    assert int(run.now() % 24) == hour, (run.now() % 24, hour)


def fill_with_the_hyphen(run: Run, place: str, *, tries: int = 4, to: int = 4) -> None:
    """The frame wound to ``to`` by `D2` failing (heat +4, the frame +1, at the card, no hour spent): asked of
    Delphine at ``place`` until it is there, out and back between askings. A seed on which she names the hyphen
    first is not one this walk is pinned to."""
    run.answer("D2_the_hyphen", "ask_about_the_hyphen")
    away = CADENZA if place == MIRADO else MIRADO
    for attempt in range(tries):
        if frame(run) >= to:
            break
        assert not run.holds({"flag": "nf_hyphen_named"}), "the hyphen was named before the frame filled"
        if attempt or run.state.location_id == place:
            run.go(away)
        run.go(place)
        if not run.holds(here("npc_delphine")):
            run.until(here("npc_delphine"), max_hours=40)
    assert frame(run) >= to and "TI_01_the_small_room" not in run.dealt, (frame(run), run.log[-4:])


def hyphen_at(run: Run, place: str, hour: int, *, days: int = 4) -> None:
    """T8 fix round 1 (review I1): the frame's last segment from `D2` failing on arrival at ``place`` in the hour
    ``hour`` (``arrive_in``), so the walk ends there, at that hour, with no hour spent after the fill. One
    asking a day, the deck re-armed by the walk out to the Cadenza."""
    run.answer("D2_the_hyphen", "ask_about_the_hyphen")
    for _ in range(days):
        if frame(run) >= 4:
            break
        assert not run.holds({"flag": "nf_hyphen_named"}), "the hyphen was named before the frame filled"
        arrive_in(run, place, hour)
    assert frame(run) >= 4 and "TI_01_the_small_room" not in run.dealt, (frame(run), run.log[-4:])


def shop_for(run: Run, *, heat: float = 999, standing: float = -999) -> None:
    """Cartons and rye from Pell (earned for where the purse is short) and handed round until heat is at or under
    ``heat`` and standing at least ``standing``."""
    from engine.game import inventory

    cartons = cartons_for(run, heat)
    rye = max(0, int(-(-(standing - run.value("standing")) // 6))) - int(inventory.quantity(run.state, RYE))
    rye = max(0, rye)
    cost = cartons * PRICE[CARTON] + rye * PRICE[RYE]
    if run.state.stats.gold < cost:
        earn(run, cost, days=6)
    if cartons or rye:
        to_the_harbour(run, 20)
        shop(run, *([CARTON] * cartons), *([RYE] * rye))
    cool(run, heat)
    vouch(run, standing)


def clean_hands(run: Run, *, laugh: bool = True, hyphen: bool = True, cartons: bool = True,
                marker: bool = False, proof: bool = True, framed: bool = False, door: bool = True) -> None:
    """Door 1 (spec §4.6): `O1` declined (the money is the Cadenza door's and the weighbridge's), the careful
    route, the hyphen asked at Mirado on the first evening, heat held to 45 by cartons from Pell, no `S1`, and
    the wait on the precinct steps for Ruse's 08:00. The UNEARNED walks: no cartons (``cartons``), the favour
    spent (``laugh``), the hyphen never asked (``hyphen``), `S1` taken (``marker``), the coat and the carbon lost
    (``proof``: the retainer taken and reported for the money), the frame filled by the car on the road into the
    precinct steps in Ruse's hours (``framed``, ``car_into``)."""
    careful_case(run, retainer=not proof, laugh=laugh, hyphen=hyphen)
    if not proof:
        report(run)
        run.go(HARBOUR)
    need = cartons_for(run, 45, spare=16) if cartons else 0
    money = (0 if run.holding(LAMP) else PRICE[LAMP]) + need * PRICE[CARTON]
    if run.state.stats.gold < money:
        earn(run, money)
        to_the_harbour(run, 20)
    shop(run, *([] if run.holding(LAMP) else [LAMP]), *([CARTON] * need))
    cold_room(run)
    if marker:
        run.answer("S1_sarns_table", "take_his_money")
        run.go(MIRADO)
        run.until({"thread": {"template": "sarns_marker"}}, max_hours=30)
    if not proof:
        lose_the_proof(run)
        shop_for(run, heat=45, standing=35)
    if framed:
        shop_for(run, heat=45 - 6 * (4 - frame(run)), standing=35)
        car_into(run, PRECINCT, (8, 18))                                # the steps, in Ruse's hours
        return
    office_until(run, 6)
    run.go(PRECINCT)
    if cartons:
        cool(run, 45)
    stand(run, "x1_a_public_corridor", PRECINCT, "npc_ruse", door=door)


def fourth_page(run: Run, *, morgue_beat: str = "trade_for_it", marker: bool = False, laugh: bool = True,
                proof: bool = True, unlucky: bool = False, door: bool = True) -> None:
    """Door 2: the retainer taken for its money, `L1` traded for (the folder), the careful harbour, the cold
    room, and the Ledger in Farrow's hours. The UNEARNED walks: `L1` read (``morgue_beat``), `S1` taken
    (``marker``), the coat and the carbon lost (``proof``), the unlucky case (``unlucky``: `L1` read and failed
    before the trade, `H2` failed once before it passed: heat 62), the favour spent and the retainer let break,
    with `C2`'s alibi (``laugh``). No walk fills the frame here (UNWALKABLE)."""
    take_the_case(run, True)
    if unlucky:
        run.answer("L1_the_morgue", "read_it_yourself")
        run.go(LEDGER)
        if not run.holds(here("npc_farrow")):
            run.until(here("npc_farrow"), max_hours=40)
        assert run.stage() == 0, "the morgue file read first time"
    morgue(run, morgue_beat)
    bar(run, "make_her_laugh" if laugh else "spend_a_favour")
    if unlucky:
        assert read_the_carbon(run, tries=2) == 1, "the carbon not read at the second try"
    else:
        pay_pell(run)
    cold_room(run)
    if marker:
        run.answer("S1_sarns_table", "take_his_money")
        run.go(MIRADO)
        run.until({"thread": {"template": "sarns_marker"}}, max_hours=30)
    if not proof:
        lose_the_proof(run)
    if not laugh:
        office_until(run, 8)
        run.until({"value": {"name": "standing", "max": 25}}, max_hours=24 * 6)
        harbour_legs(run, lambda r: frame(r) >= 2)
        run.answer("C2_an_alibi", "ask_her_to_remember")
        run.go(CADENZA)
        run.until({"flag": "sonias_alibi"}, max_hours=30)
    if not proof:
        shop_for(run, heat=60, standing=20)
    office_until(run, 8)
    if run.home != OFFICE:
        run.go(PRECINCT)                                                # the Ledger by the precinct, not the office
    stand(run, "x2_the_fourth_page", LEDGER, "npc_farrow", door=door)


def sarns_arithmetic(run: Run, *, take: bool = True, his_page: bool = True, framed: bool = False,
                     door: bool = True) -> None:
    """Door 3: the careful harbour (the carbon bought), the cold room, then Club Mirado from 18:00 and the wait
    for Sarn's 20:00 (`S1`'s `take_his_money`), the carbon still held. The UNEARNED walks: `S1` declined
    (``take``), the carbon lost to the car after it (``his_page``), the report and `D2` failing at Mirado, the
    last time at 20:00 with Delphine and Sarn both in (``framed``, ``hyphen_at``)."""
    take_the_case(run, True)
    morgue(run, "trade_for_it")
    bar(run, "make_her_laugh")
    pay_pell(run)
    cold_room(run)
    if framed:
        run.answer("D3_the_report", "tell_her")
    office_until(run, 16)
    run.go(MIRADO)
    run.answer("S1_sarns_table", "take_his_money" if take else NOT_YET)
    if door:
        run.stop_at = "x3_sarns_arithmetic"
    run.wait_for("S1_sarns_table")
    if framed:
        assert run.holds({"flag": "reported_to_her"})
        fill_with_the_hyphen(run, MIRADO, to=3)
        hyphen_at(run, MIRADO, 20)                                      # Delphine's last hour, Sarn's first
        return
    if not his_page:
        run.go(HARBOUR)
        harbour_legs(run, lambda r: not r.holding(CARBON))
        office_until(run, 17)
    if door:
        run.wait_door(max_hours=8)
    else:
        stand(run, "x3_sarns_arithmetic", MIRADO, "npc_sarn", door=False)


def the_second_envelope(run: Run, *, report_it: bool = True, coat: bool = True, careful: bool = False,
                        framed: bool = False, door: bool = True) -> None:
    """Door 4: `O1` taken, the quick route (`L1` read, `C1`'s favour, `H2` over Sarn's shoulder after the 14:00-16:00
    wait), the report at Mirado that evening (`D3`: the frame +1 by `frame_from_her_brother`), the lamp and the
    cold room, then Hillcrest's gate to Delphine's 21:00-01:00 window with the coat. The UNEARNED walks: no report
    (``report_it``), the coat given to Ruse (``coat``), the careful route (``careful``: standing 35), `D2` failing
    at Hillcrest until the frame is full (``framed``)."""
    take_the_case(run, True)
    if careful:
        morgue(run, "trade_for_it")
        bar(run, "make_her_laugh")
        pay_pell(run)
    else:
        morgue(run, "read_it_yourself")
        bar(run, "spend_a_favour")
        read_the_carbon(run, tries=1)
    if report_it:
        report(run)
    run.go(HARBOUR)
    cold_room(run)
    if not coat:
        run.answer("TI_02_what_you_give_him", "TI_02_the_coat")
        until_interview(run)
        assert not run.holding(COAT) and frame(run) < 4, (frame(run), run.dealt[-6:])
    if framed:
        fill_with_the_hyphen(run, HILL)
        return
    stand(run, "x4_the_second_envelope", HILL, "npc_delphine", door=door)


def the_frame_holds_interview(run: Run, *, ti_02: str = "TI_02_where_you_were", door: bool = True) -> None:
    """Door 5: `O1` taken, `L1` traded for, `C1` laughed, `H2` read until it passes (each failure the frame +1),
    the report at Mirado (the frame +1), the cold room (`inside`, and the frame +1), heat past 55 (+1): the frame
    full after the cold room forces the interview, whose `TI_02_where_you_were` leaves it full, so `TI_03` is
    dealt. Where the frame is short of full the harbour roads fill it (the car's failure +1)."""
    take_the_case(run, True)
    morgue(run, "trade_for_it")
    bar(run, "make_her_laugh")
    read_the_carbon(run, tries=3)
    report(run)
    run.go(HARBOUR)
    run.answer("TI_02_what_you_give_him", ti_02)
    if door:
        run.stop_at = "ti_03_the_statement"
    cold_room(run)
    assert "TI_01_the_small_room" not in run.dealt[:run.dealt.index("D1_the_cold_room")], "full before the cold room"
    until_interview(run)
    if door:
        assert run.at_door, run.dealt[-6:]


def the_frame_holds_car(run: Run, *, ti_02: str = "TI_02_nothing", inside: bool = True) -> None:
    """Door 6: the frame full before the cold room (`hothead`'s writers: `C1`'s favour, `H2` read until it passes,
    the report, and the harbour roads' car until the interview comes), so `TI_04` lets the detective out; then
    the cold room and the frame refilled, and `frame_full_again` forces `AR1`. (``inside``: the UNEARNED walk
    that never opens the cold room.)"""
    take_the_case(run, True)
    morgue(run, "trade_for_it")
    bar(run, "spend_a_favour")
    read_the_carbon(run, tries=3)
    report(run)
    run.go(HARBOUR)
    run.answer("TI_02_what_you_give_him", ti_02)
    if not inside:
        # The UNEARNED walk: the frame full, the cold room never opened, and the walk stopped as `TI_02` leaves
        # the frame full, before `TI_04` (dealt next) takes a point off it.
        run.stop_at = "ti_04_he_lets_you_out"
        until_interview(run)
        assert run.at_door and frame(run) >= 4, (frame(run), run.dealt[-6:])
        assert not run.holds({"flag": "nf_opened_the_cold_room"})
        return
    until_interview(run)
    assert "TI_04_he_lets_you_out" in run.dealt and run.holds({"flag": "ruse_let_you_walk"}), run.dealt[-6:]
    assert not run.holds({"flag": "nf_opened_the_cold_room"})
    run.stop_at = "ar1_the_car_is_parked"
    if run.state.location_id != HARBOUR:
        run.go(HARBOUR)
    cold_room(run)
    harbour_legs(run, lambda r: r.at_door)


def carrying_it_drawer(run: Run) -> None:
    """Door 7: the carbon read off Sarn's sill, the report, the cold room, the frame full after it (the harbour
    roads where the writers fall short), the interview's `TI_02_the_coat` (Ruse keeps the coat, the frame -2)
    and `TI_04`; the car takes the carbon on a harbour road; home to the office with neither, where the drawer
    is dealt."""
    take_the_case(run, True)
    morgue(run, "trade_for_it")
    bar(run, "make_her_laugh")
    read_the_carbon(run, tries=3)
    report(run)
    run.go(HARBOUR)
    run.answer("TI_02_what_you_give_him", "TI_02_the_coat")
    cold_room(run)
    until_interview(run)
    assert ("TI_02_what_you_give_him", "TI_02_the_coat") in run.answered and not run.holding(COAT)
    assert "TI_04_he_lets_you_out" in run.dealt, run.dealt[-6:]
    harbour_legs(run, lambda r: not r.holding(CARBON))
    run.stop_at = "z1_the_drawer_that_locks"
    run.go(OFFICE)
    run.wait_door(max_hours=2)


def carrying_it_inquest(run: Run) -> None:
    """Door 8: no door taken. `O1` declined, the next afternoon's chair declined again (the wait for Delphine's
    14:00), and the cot until the coroner sits on day 15. The case never opens past its first stage, so no
    door's deck can come due."""
    take_the_case(run, False)
    run.rest("sleep_bed")
    run.rest("sleep_bed")
    run.go(CADENZA)
    run.go(OFFICE)
    run.wait_for("O1_the_retainer")
    run.stop_at = "z9_the_inquest"
    for _ in range(60):
        if run.at_door:
            break
        run.rest("sleep_bed")
    assert run.at_door, (run.state.world_day, run.dealt[-4:])


PATHS: dict[str, Any] = {
    "clean_hands": clean_hands,
    "fourth_page": fourth_page,
    "sarns_arithmetic": sarns_arithmetic,
    "the_second_envelope": the_second_envelope,
    "the_frame_holds_interview": the_frame_holds_interview,
    "the_frame_holds_car": the_frame_holds_car,
    "carrying_it_drawer": carrying_it_drawer,
    "carrying_it_inquest": carrying_it_inquest,
}

FAIL_FORWARD = "carrying_it"

#: path -> the ending it locks.
ENDING_OF: dict[str, str] = {
    "clean_hands": "clean_hands",
    "fourth_page": "fourth_page",
    "sarns_arithmetic": "sarns_arithmetic",
    "the_second_envelope": "the_second_envelope",
    "the_frame_holds_interview": "the_frame_holds",
    "the_frame_holds_car": "the_frame_holds",
    "carrying_it_drawer": FAIL_FORWARD,
    "carrying_it_inquest": FAIL_FORWARD,
}

#: path -> its door (deck, card, beat): spec §4.3's eight rows (a sequence card's beat is "").
DOORS: dict[str, tuple[str, str, str]] = {
    "clean_hands": ("x1_a_public_corridor", "X1_a_public_corridor", "put_it_in_his_hands"),
    "fourth_page": ("x2_the_fourth_page", "X2_the_fourth_page", "give_her_the_story"),
    "sarns_arithmetic": ("x3_sarns_arithmetic", "X3_sarns_arithmetic", "sell_him_his_page"),
    "the_second_envelope": ("x4_the_second_envelope", "X4_the_second_envelope", "give_her_the_coat"),
    "the_frame_holds_interview": ("ti_03_the_statement", "TI_03_the_statement", ""),
    "the_frame_holds_car": ("ar1_the_car_is_parked", "AR1_the_car_is_parked", ""),
    "carrying_it_drawer": ("z1_the_drawer_that_locks", "Z1_the_drawer_that_locks", ""),
    "carrying_it_inquest": ("z9_the_inquest", "Z9_the_inquest", ""),
}

#: ending -> its first door's path (the door every UNEARNED walk of that ending stands at).
FIRST_DOOR: dict[str, str] = {
    "clean_hands": "clean_hands", "fourth_page": "fourth_page", "sarns_arithmetic": "sarns_arithmetic",
    "the_second_envelope": "the_second_envelope", "the_frame_holds": "the_frame_holds_interview",
}

#: path -> the seed its walk is pinned to: the first of 1-20 on which it reaches its door (measured v0.29.0 T8:
#: `clean_hands` misses at 1 and 2, its standing under 35 after a laugh that failed, or Ruse never due).
SEEDS: dict[str, int] = {"clean_hands": 3, "fourth_page": 1, "sarns_arithmetic": 1, "the_second_envelope": 1,
                         "the_frame_holds_interview": 1, "the_frame_holds_car": 1, "carrying_it_drawer": 1,
                         "carrying_it_inquest": 1}

#: path -> the (card, beat) answers that write its ending's clauses (a sequence card's answer is `resolve`).
WRITERS: dict[str, list[tuple[str, str]]] = {
    "clean_hands": [("D1_the_cold_room", "resolve"), ("D2_the_hyphen", "ask_about_the_hyphen")],
    "fourth_page": [("L1_the_morgue", "trade_for_it"), ("D1_the_cold_room", "resolve")],
    "sarns_arithmetic": [("H1_pells_price", "pay_him"), ("S1_sarns_table", "take_his_money")],
    "the_second_envelope": [("C1_who_dresses_a_man", "spend_a_favour"), ("D3_the_report", "tell_her"),
                            ("D1_the_cold_room", "resolve")],
    "the_frame_holds_interview": [("H2_over_sarns_shoulder", "read_it_over_his_shoulder"),
                                  ("D3_the_report", "tell_her"), ("D1_the_cold_room", "resolve"),
                                  ("TI_02_what_you_give_him", "TI_02_where_you_were")],
    "the_frame_holds_car": [("H2_over_sarns_shoulder", "read_it_over_his_shoulder"), ("D3_the_report", "tell_her"),
                            ("TI_04_he_lets_you_out", "resolve"), ("D1_the_cold_room", "resolve")],
    "carrying_it_drawer": [("D1_the_cold_room", "resolve"), ("TI_02_what_you_give_him", "TI_02_the_coat"),
                           ("TI_04_he_lets_you_out", "resolve")],
    "carrying_it_inquest": [("O1_the_retainer", NOT_YET)],
}

#: path -> the cards its walk deals on the seed it is pinned to (asserted by `check`); their union, with the
#: doors and T5-T7's walks, is tests/test_long_con_doors.py::test_every_card_is_dealt_by_some_path.
DEALS: dict[str, tuple[str, ...]] = {
    "clean_hands": ("O1_the_retainer", "L1_the_morgue", "C1_who_dresses_a_man", "D2_the_hyphen", "H1_pells_price",
                    "H2_over_sarns_shoulder", "D1_the_cold_room", "C2_an_alibi"),
    "fourth_page": ("O1_the_retainer", "L1_the_morgue", "C1_who_dresses_a_man", "H2_over_sarns_shoulder",
                    "H1_pells_price", "D1_the_cold_room"),
    "sarns_arithmetic": ("O1_the_retainer", "L1_the_morgue", "C1_who_dresses_a_man", "H2_over_sarns_shoulder",
                         "H1_pells_price", "D1_the_cold_room", "D3_the_report", "D2_the_hyphen", "S1_sarns_table"),
    "the_second_envelope": ("O1_the_retainer", "L1_the_morgue", "C1_who_dresses_a_man", "H2_over_sarns_shoulder",
                            "D2_the_hyphen", "D3_the_report", "D1_the_cold_room"),
    "the_frame_holds_interview": ("O1_the_retainer", "L1_the_morgue", "C1_who_dresses_a_man",
                                  "H2_over_sarns_shoulder", "D2_the_hyphen", "D3_the_report", "D1_the_cold_room",
                                  "C2_an_alibi", "TI_01_the_small_room", "TI_02_what_you_give_him"),
    "the_frame_holds_car": ("O1_the_retainer", "L1_the_morgue", "C1_who_dresses_a_man", "H2_over_sarns_shoulder",
                            "D2_the_hyphen", "D3_the_report", "C2_an_alibi", "TI_01_the_small_room",
                            "TI_02_what_you_give_him", "TI_04_he_lets_you_out", "D1_the_cold_room"),
    "carrying_it_drawer": ("O1_the_retainer", "L1_the_morgue", "C1_who_dresses_a_man", "H2_over_sarns_shoulder",
                           "D2_the_hyphen", "D3_the_report", "D1_the_cold_room", "C2_an_alibi",
                           "TI_01_the_small_room", "TI_02_what_you_give_him", "TI_04_he_lets_you_out"),
    "carrying_it_inquest": ("O1_the_retainer",),
}


def check(run: Run, path: str) -> None:
    """What every path asserts before its door (spec §12.2)."""
    missing = [w for w in WRITERS[path] if w not in run.answered]
    assert not missing, f"{path}: its writers were never answered: {missing}"
    assert any(hours > 0 for _card, hours in run.waits), (path, run.waits)
    assert run.empty_deals == [], run.empty_deals
    assert run.at_door, (path, run.stop_at, run.dealt[-6:])
    assert set(DEALS.get(path, ())) <= set(run.dealt), sorted(set(DEALS.get(path, ())) - set(run.dealt))


class Walk:
    """A path as a driver setup (``Callable[[GameState], None]``): the run it played is kept on ``.run``."""

    def __init__(self, name: str, play: Any, *, check_as: str = "", door: str = "",
                 excused: tuple = ()) -> None:
        self.__name__ = name
        self.play = play
        self.check_as = check_as
        #: An unearned walk's door deck: every part of its `when:` but the ending clauses must hold at the end.
        self.door = door
        #: Parts of that `when:` the walk is known not to meet, each with its reason (``door_holds``).
        self.excused = excused
        self.run: Optional[Run] = None

    def __call__(self, state: Any) -> None:
        from unittest import mock

        from engine.game.quests import QuestEngine

        def refuse(*_a: Any, **_k: Any) -> None:
            raise AssertionError("a card-only walk raised a narrative flag")

        self.run = Run(state=state)
        # The narrator's one write refused by the walk itself (v0.28.0 T8 review M1's shape), so every caller --
        # the finales' doors and unearned rows included -- walks with it refused.
        with mock.patch.object(QuestEngine, "set_narrative_flag", staticmethod(refuse)):
            self.play(self.run)
        if self.check_as:
            check(self.run, self.check_as)
        if self.door:
            door_holds(self.run, self.door, excused=self.excused)


def door_holds(run: Run, deck_id: str, *, excused: tuple = ()) -> None:
    """T8 fix round 1 (review I1): an unearned walk stands where its door would deal but for the one clause it
    leaves unmet -- every part of the door deck's `when:` (place, person, case state, flags) holds at its end
    but the `ending:` parts and those named in ``excused``. Without it a walk that ended at the wrong place or
    hour would be refused for that, and the row would prove nothing about its clause."""
    from engine.content import deck as deck_module

    when = deck_module.load_deck(deck_id).when
    parts = when["all"] if isinstance(when, dict) and "all" in when else [when]
    missing = [part for part in parts
               if not (isinstance(part, dict) and "ending" in part) and part not in excused
               and not run.holds(part)]
    assert not missing, (deck_id, missing, run.state.location_id, run.now() % 24, run.dealt[-6:])


def walk_to(name: str) -> Walk:
    """The card-only setup that earns ``name``'s ending and stands at its door, undealt."""
    return Walk(f"walk_to_{name}", PATHS[name], check_as=name)


def _with(play: Any, **options: Any) -> Any:
    def walk(run: Run) -> None:
        play(run, **options)
    walk.__name__ = play.__name__ + "".join(f"_{k}_{v}" for k, v in sorted(options.items()))
    return walk


#: (ending, clause) -> the walk that leaves that clause, and only it, unmet at the ending's first door (spec
#: §12.1). Each is its path with the clause's writer avoided or undone, by cards, roads, rest and the book.
_UNEARNED_PLAYS: dict[tuple[str, str], Any] = {
    ("clean_hands", "quiet"): _with(clean_hands, cartons=False, door=False),
    ("clean_hands", "vouched"): _with(clean_hands, laugh=False, door=False),
    ("clean_hands", "proof"): _with(clean_hands, proof=False, door=False),
    ("clean_hands", "whose_sister"): _with(clean_hands, hyphen=False, door=False),
    ("clean_hands", "not_framed"): _with(clean_hands, framed=True, door=False),
    ("clean_hands", "not_bought"): _with(clean_hands, marker=True, door=False),
    ("fourth_page", "owed"): _with(fourth_page, morgue_beat="read_it_yourself", door=False),
    ("fourth_page", "proof"): _with(fourth_page, proof=False, door=False),
    ("fourth_page", "not_burned"): _with(fourth_page, unlucky=True, door=False),
    ("fourth_page", "printable"): _with(fourth_page, laugh=False, door=False),
    ("fourth_page", "not_bought"): _with(fourth_page, marker=True, door=False),
    ("sarns_arithmetic", "marker"): _with(sarns_arithmetic, take=False, door=False),
    ("sarns_arithmetic", "his_page"): _with(sarns_arithmetic, his_page=False, door=False),
    ("sarns_arithmetic", "not_framed"): _with(sarns_arithmetic, framed=True, door=False),
    ("the_second_envelope", "reported"): _with(the_second_envelope, report_it=False, door=False),
    ("the_second_envelope", "her_coat"): _with(the_second_envelope, coat=False, door=False),
    ("the_second_envelope", "nobody_else"): _with(the_second_envelope, careful=True, door=False),
    ("the_second_envelope", "not_framed"): _with(the_second_envelope, framed=True, door=False),
    ("the_frame_holds", "framed"): _with(the_frame_holds_interview, ti_02="TI_02_the_coat", door=False),
    ("the_frame_holds", "inside"): _with(the_frame_holds_car, inside=False),
}

#: The clauses no card-only walk leaves alone unmet at their door (each with its reason). A full frame stands at a
#: door only when its last segment came with no hour spent after it: `frame_full` is a clock beat, read when hours
#: pass (`clocks.resolve` in `clock.advance_time`), and it forces the interview, which is dealt on the next turn
#: wherever the detective stands. So the last writer must land at the door's own place, in its person's hours:
#: `D2` (dealt only at Mirado and Hillcrest), the car (only on the harbour roads' legs), or Sarn's marker breaking
#: (at the day's rollover, after the clocks are read). The other winds (`advance_when`) fire `frame_full` in the
#: hour that winds them. Measured v0.29.0 T8 fix round 1: three of the four `not_framed` clauses have such a walk
#: (`D2` at Hillcrest for the second envelope and at Mirado at 20:00 for Sarn, the car on the road into the
#: precinct steps for Clean Hands); the Ledger has none.
UNWALKABLE: dict[tuple[str, str], str] = {
    # The Ledger is reached by no `D2` and no car road (its roads are the office's and the precinct's); Sarn's
    # marker breaks on the first step past its due day, near midnight, when Farrow is gone (22-08); `H2` deals
    # only on the harbour road before the cold room. A frame
    # filled anywhere else fires `frame_full` in the hour spent walking to the Ledger, and the interview is
    # dealt on arrival, before `X2`; after it the frame is under full (every `TI_02` answer winds it back), and
    # refilled it forces `AR1`, which locks `the_frame_holds`.
    ("fourth_page", "not_framed"): (
        "no frame writer lands at the Ledger with no hour after it: D2 deals only at Mirado and Hillcrest, H2 only on "
        "the harbour road, the car rides only the harbour roads, and Sarn's marker breaks near midnight, when "
        "Farrow is gone"),
}

UNEARNED: list[tuple[str, str]] = [key for key in _UNEARNED_PLAYS if key not in UNWALKABLE]

#: (ending, clause) -> the seed its walk is pinned to, where it differs from the ending's first door's: the first
#: of 1-20 on which the walk leaves that clause, and only it, unmet, standing at its door (measured v0.29.0 T8;
#: the two `not_framed` walks re-measured in T8 fix round 1: Clean Hands' car into the steps first lands on an
#: inbound leg at 18, its earlier seeds losing the frame on the way out or never naming the hyphen; Sarn's `D2` at
#: 20:00 first lands at 7).
UNEARNED_SEEDS: dict[tuple[str, str], int] = {
    ("clean_hands", "vouched"): 1, ("clean_hands", "proof"): 2, ("clean_hands", "not_framed"): 18,
    ("fourth_page", "proof"): 10, ("fourth_page", "not_burned"): 7,
    ("sarns_arithmetic", "his_page"): 2, ("sarns_arithmetic", "not_framed"): 7,
    ("the_second_envelope", "nobody_else"): 3,
}


#: (ending, clause) -> the path whose door the walk stands at, where it is not the ending's first. The frame that
#: never filled (`the_frame_holds`' `framed`, `TI_02` answered with the coat) ends with Ruse letting the detective
#: walk (`ruse_let_you_walk`), which is `TI_03`'s `none:` and `AR1`'s own flag: so the walk stands at AR1's door,
#: the car parked, where every part of the `when:` but the ending holds (T8 fix round 1, review M1).
UNEARNED_DOOR: dict[tuple[str, str], str] = {("the_frame_holds", "framed"): "the_frame_holds_car"}

#: (ending, clause) -> parts of its door deck's `when:` the walk is allowed not to meet, each with its reason. None.
EXCUSED: dict[tuple[str, str], tuple] = {}


def door_of(ending: str, clause: str) -> str:
    """The path whose door ``ending``'s walk without ``clause`` stands at."""
    return UNEARNED_DOOR.get((ending, clause), FIRST_DOOR[ending])


def unearned(ending: str, clause: str) -> Walk:
    """The card-only setup that leaves only ``clause`` of ``ending`` unmet, standing at its door (``door_of``):
    every other part of that door's `when:` holds at the walk's end (``door_holds``)."""
    return Walk(f"{ending}_without_{clause}", _UNEARNED_PLAYS[(ending, clause)],
                door=DOORS[door_of(ending, clause)][0], excused=EXCUSED.get((ending, clause), ()))


__all__ = ["DEALS", "DOORS", "ENDING_OF", "FIRST_DOOR", "NOT_YET", "PATHS", "Run", "SEEDS", "UNEARNED",
           "UNEARNED_DOOR", "UNEARNED_SEEDS", "UNWALKABLE", "WRITERS", "Walk", "check", "door_holds", "door_of",
           "no_narrator", "unearned", "walk_to"]
