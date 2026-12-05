"""
NEON CITY's card-only walks (v0.28.0 spec §4.6, §12.2): a run from a new game in which no narrative
flag is raised by the narrator (`no_narrator` patches `QuestEngine.set_narrative_flag` to raise), the
runner moves only by roads through the travel intent (so E1's gates are walked, not skipped), acts only
by the engine's verbs (`execute_intent`; the kit's and paper's through `overlay=True`) and card answers,
and is kept fed by `fed()` (hunger, hp and stamina through `apply_effect`: survival is not what a door
walk measures; Plan decision 19). Never a flag, a standing, an item, credits or heat by hand.

A turn here is the game's own order around the narration: quests, the deal, the dealt card answered,
quests again. One deck deals a turn (`director.ensure_scene`), so a place where several decks are due
deals them on successive turns; `settle()` takes those turns without moving the clock. Every card answer
is recorded with what it moved (`moved(card_id, name)`), so a walk can assert a card's own price apart
from the quest hooks the same turn ran.

Version: v0.1.0 [2026-12-04]
"""

from __future__ import annotations

from collections import deque
from typing import Any, Optional

#: Answers a walk gives when it names none: never a price, and never a lock a card could decline. Every
#: menu card with a `not_yet` declines (the doors' `L1` included); a menu card without one (C3, H1, Y3, P2,
#: Z2, K2) takes its first offered beat. So do the doors that cannot be declined (v0.28.0 T7): the pen
#: (`C9`, no `not_yet` in a hall with no road out), the closed counter (`Z0`) and the backstop (`N9`),
#: each of which locks; a walk that must not end keeps the runner out of their states.
DEFAULT_ANSWERS: dict[str, str] = {
    card: "not_yet" for card in (
        "F3_frankie_reads_it", "X3_the_proxy", "X4_lyra_in_person", "O5_the_wire_commission", "O4_the_house_commission",
        "T1_say_the_number", "S3_the_care_plan", "Z3_the_intake_office", "O1_the_quiet_floor_commission",
        "B2_the_trial", "B3_the_second_protocol", "O2_the_beta_commission", "W1_on_account",
        "O6_the_long_quiet_commission", "M2_a_name_off_a_list", "M3_the_favour_named",
        "G1_the_mast", "G2_show_the_paper", "B1_the_review_desk", "O3_the_standing_order_commission",
        "L1_the_doors",
    )
}

#: The story's six factions, read into each answer's record.
FACTIONS = ("omnicorp", "neotech", "synthsec", "blackmarket", "ghost_net", "deepstate")


def no_narrator(monkeypatch) -> None:
    from engine.game.quests import QuestEngine

    def refuse(*_a, **_k):
        raise AssertionError("a card-only walk raised a narrative flag")
    monkeypatch.setattr(QuestEngine, "set_narrative_flag", staticmethod(refuse))


class Run:
    def __init__(self, seed: int = 7, answers: Optional[dict[str, str]] = None, *,
                 state: Any = None) -> None:
        """A walk on a new game of ``seed``, or on ``state`` when one is passed (``tests/endings_driver.py``
        builds the door's state itself and hands it to the walk)."""
        from engine.game.procgen import new_game_state
        from engine.memory.ledger import StoryLedger

        self.state = state if state is not None else new_game_state(player_name="Ash", seed=seed)
        self.ledger = StoryLedger()
        #: A deck the walk leaves undealt: its door, which the driver deals (``turn`` stops when it is due).
        self.stop_at = ""
        #: True once ``stop_at`` came due on a turn (the walk stands at its door).
        self.at_door = False
        #: False while a walk lets hunger take the runner down (the third knockout's path).
        self.feeding = True
        #: Which stay (one per arrival) each entry of ``dealt`` was dealt on.
        self.stays: list[int] = []
        self.stay = 0
        #: Every shift worked: (job, day, receipt).
        self.labour_log: list[tuple[str, int, dict]] = []
        self.answers = {**DEFAULT_ANSWERS, **(answers or {})}
        self.explicit = frozenset(answers or {})
        self.dealt: list[str] = []
        self.answered: list[tuple[str, str]] = []
        self.waits: list[tuple[str, float]] = []
        self.empty_deals: list[str] = []
        #: Where in ``dealt`` the runner's present stay began (set on each arrival).
        self.arrived = 0
        #: The clock hour of every arrival, in order (a leg's end).
        self.arrival_hours: list[float] = []
        #: card id -> (before, after) snapshots of every value and faction, around its own answer.
        self.records: dict[str, tuple[dict[str, float], dict[str, float]]] = {}
        #: The hours each wait for a clear sky took (`clear_sky`).
        self.sky_waits: list[float] = []
        #: Every answer in order: (card id, beat, {name: change} for each value or faction it moved).
        self.log: list[tuple[str, str, dict[str, float]]] = []

    # -- reading -------------------------------------------------------------------------------------

    def value(self, name: str) -> float:
        """A declared value (`heat`, `credits`, `standing_lyra`) or a faction (`rep:<id>`)."""
        from engine.game import reputation
        from engine.state.active import store_for

        if name.startswith("rep:"):
            return float(reputation.get(self.state, name[4:]))
        return float(store_for(self.state).get(name))

    def _snapshot(self) -> dict[str, float]:
        from engine.state.active import active_schema

        names = list(active_schema().values) + [f"rep:{f}" for f in FACTIONS]
        return {n: self.value(n) for n in names}

    def moved(self, card_id: str, name: str) -> float:
        """What answering ``card_id`` (its last answer) moved ``name`` by."""
        before, after = self.records[card_id]
        return after[name] - before[name]

    def holds(self, condition: Any) -> bool:
        from engine.game.quests import evaluate_condition

        return bool(evaluate_condition(self.state, condition, ledger=self.ledger))

    # -- keeping the runner on their feet ------------------------------------------------------------

    def fed(self) -> None:
        from engine.game.effects import apply_effect

        if not self.feeding:
            return
        state = self.state
        if state.hunger > 0:
            apply_effect(state, {"type": "hunger", "delta": -state.hunger})
        if state.stats.hp < state.stats.max_hp:
            apply_effect(state, {"type": "hp", "delta": state.stats.max_hp - state.stats.hp})
        if state.stats.stamina < state.stats.max_stamina // 2:
            apply_effect(state, {"type": "stamina", "delta": state.stats.max_stamina - state.stats.stamina})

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
            target = verbs["encounter"].options[0][0]
            self._intent({"action": "encounter", "target": target})
            self.fed()
        assert not encounter.active(self.state), self.state.encounter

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
            chosen = self.answers.get(card.id, "")
            if card.id in self.explicit:
                assert chosen in offered, f"{card.id}: the walk's answer {chosen!r} is not offered: {offered}"
            elif chosen not in offered:
                chosen = offered[0]
            before = self._snapshot()
            out = director.resolve(self.state, chosen=chosen, ledger=self.ledger)
            assert out.get("ok"), out
            after = self._snapshot()
            self.records[card.id] = (before, after)
            self.log.append((card.id, chosen, {k: after[k] - before[k] for k in after if after[k] != before[k]}))
            self.answered.append((card.id, chosen))
            self.dealt.append(card.id)
            self.stays.append(self.stay)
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

    def _roads(self) -> list[str]:
        from engine.game import intents

        verb = next((v for v in intents.legal_intents(self.state) if v.action == "travel"), None)
        return [t for t, _ in verb.options] if verb else []

    def _route(self, place: str) -> list[str]:
        """Breadth-first over the roads the travel intent offers from here (a closed road is never one)."""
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
        dealt: list[str] = []
        while self.state.location_id != place:
            leg = self._route(place)[0]
            assert leg in self._roads(), (leg, self._roads())
            receipt = self._intent({"action": "travel", "target": leg})
            assert receipt.get("success"), receipt
            self.arrived = len(self.dealt)
            self.stay += 1
            self.arrival_hours.append(self.state.world_hour)
            self.fed()
            dealt += self.settle()
        return dealt

    def rest(self, target: str = "rest_short") -> list[str]:
        """An hour or two off the feet (`rest_short`), or a night (`sleep_bed`, rough where there is no bunk)."""
        receipt = self._intent({"action": "rest", "target": target})
        assert receipt.get("success"), receipt
        self.fed()
        return self.settle()

    def wait_for(self, card_id: str, *, max_hours: int = 24) -> None:
        """Rest where the runner stands until ``card_id`` is dealt on this stay, recording the hours waited
        (0 when it was dealt on arrival)."""
        day, hour = self.state.world_day, self.state.world_hour
        hours = 0.0
        self.settle()
        while card_id not in self.dealt[self.arrived:]:
            assert hours < max_hours, f"{card_id} never dealt in {max_hours} h (dealt {self.dealt[-8:]})"
            self.rest()
            hours = (self.state.world_day - day) * 24 + (self.state.world_hour - hour)
        self.waits.append((card_id, hours))

    def answer(self, card_id: str, beat: str) -> None:
        """Name the beat the runner gives ``card_id`` (asserted offered when it is dealt)."""
        self.answers[card_id] = beat
        self.explicit = frozenset(self.explicit | {card_id})

    def clear_sky(self, event: str = "storm", *, max_hours: int = 24 * 4) -> None:
        """Rest where the runner stands until ``event`` is no longer active, recording the hours waited
        (0 when the sky was already clear)."""
        day, hour = self.state.world_day, self.state.world_hour
        hours = 0.0
        while self.holds({"event_active": event}):
            assert hours < max_hours, f"{event} never cleared in {max_hours} h"
            self.rest()
            hours = (self.state.world_day - day) * 24 + (self.state.world_hour - hour)
        self.sky_waits.append(hours)

    def until(self, condition: Any, *, max_hours: int = 24 * 10, nights: bool = False) -> None:
        """Rest where the runner stands until ``condition`` holds (``nights``: a night's sleep at a time, for a
        wait counted in days that no person's hour can be missed by)."""
        day, hour = self.state.world_day, self.state.world_hour
        while not self.holds(condition):
            hours = (self.state.world_day - day) * 24 + (self.state.world_hour - hour)
            assert hours < max_hours, f"never held in {max_hours} h: {condition}"
            self.rest("sleep_bed" if nights else "rest_short")

    # -- the verbs -----------------------------------------------------------------------------------

    def work(self, job_id: str) -> dict:
        receipt = self._intent({"action": "work", "target": job_id})
        self.fed()
        self.settle()
        return receipt

    def forage(self) -> dict:
        from engine.game import intents

        verb = next((v for v in intents.legal_intents(self.state) if v.action == "forage"), None)
        assert verb is not None, f"nothing to forage at {self.state.location_id}"
        receipt = self._intent({"action": "forage", "target": verb.options[0][0]})
        self.fed()
        self.settle()
        return receipt

    def _verb(self, intent: dict, *, overlay: bool = False) -> dict:
        receipt = self._intent(intent, overlay=overlay)
        assert receipt.get("success"), receipt
        self.settle()
        return receipt

    def buy(self, npc_id: str, item_id: str) -> dict:
        """Through the kit (``overlay=True``): the narrator's ``buy`` offers a vendor's best eight
        (``intents._capped``), the kit every row, and a walk names the row it wants."""
        return self._verb({"action": "buy", "target": f"{npc_id}/{item_id}"}, overlay=True)

    def sell(self, npc_id: str, item_id: str) -> dict:
        return self._verb({"action": "sell", "target": f"{npc_id}/{item_id}"}, overlay=True)

    def eat(self, item_id: str) -> dict:
        return self._verb({"action": "eat", "target": item_id})

    def use(self, item_id: str) -> dict:
        return self._verb({"action": "use", "target": item_id}, overlay=True)

    def press(self, intent: dict) -> dict:
        return self._verb(intent, overlay=True)


# -- the shared openings ---------------------------------------------------------------------------

def act_one(run: Run, *, reader: str = "lyra", registry: str = "buy_it") -> None:
    """F1 on the first turn, Lyra's read at Ghost Alley (or Frankie's at Noir: he pays, and tells the room),
    the registry bought (or lifted, which a failed check pays for in heat and leaves for the next visit) at
    Club Noir: Floor 87 named."""
    run.settle()
    assert "F1_forty_seconds" in run.dealt, run.dealt
    if reader == "lyra":
        run.go("ghost_alley")
        run.wait_for("F2_lyra_reads_it")
    else:
        run.answer("F3_frankie_reads_it", "let_him_read_it")
        run.go("club_noir")
        run.wait_for("F3_frankie_reads_it")
    assert run.holds({"flag": "shard_read"})
    if registry == "buy_it":
        run.go("club_noir")
        run.wait_for("H2_read_it")
    else:
        run.answer("H1_the_registry", registry)
        for _ in range(8):
            if run.holds({"flag": "floor87_named"}):
                break
            if run.state.location_id == "club_noir":
                run.go("neon_strip")
            run.go("club_noir")
            run.until({"npc_here": "frankie"}, max_hours=30)
            run.settle()
    assert run.holds({"flag": "floor87_named"}), run.dealt


def open_the_toll(run: Run) -> None:
    """Act I, three captures off the Strip, Lyra's proof: `the_toll` unlocked (standing_lyra 16)."""
    act_one(run)
    run.go("neon_strip")
    for _ in range(12):
        if run.holds({"has_item": {"id": "camera_capture", "qty": 3}}):
            break
        run.forage()
    assert run.holds({"has_item": {"id": "camera_capture", "qty": 3}})
    run.go("ghost_alley")
    run.wait_for("R1_the_angle_nobody_stood_at")
    assert run.holds({"flag": "render_proven"})
    assert run.holds({"arc_unlocked": "the_toll"}), run.value("standing_lyra")


def open_the_gate(run: Run) -> None:
    """The yard's shift sold at yard rate, the Grid Point visited by the Plaza, Dane's two cards: intel."""
    open_the_toll(run)
    run.go("junkyard_sprawl")
    run.until({"quest_state": {"quest": "yard_shift", "status": "completed"}}, max_hours=48)
    run.go("synthsec_gridpoint")
    assert run.holds({"arc_unlocked": "the_gate"})
    # Dane drinks at the Anchor 20:00-22:59: arrive in the two hours before, so the wait is a real one.
    run.go("the_grid")
    run.until({"hour_between": [17, 19]})
    run.go("rusty_anchor")
    run.wait_for("S1_drink_where_he_drinks")
    run.settle()
    assert "S2_the_mast_reads_faces" in run.dealt
    assert run.holds({"flag": "gate_intel"})


def open_the_lift(run: Run) -> None:
    """From `open_the_gate` (name `Z2` -> `the_door` and `Z3` -> `take_the_codes` on the run for the codes to come
    from the Plaza on the way to the Grid Point): Dita's number and Ines's ledger (two crew), the window and the count arc, a ration,
    the intake office's codes, the undercroft's road and the dark ground to the lift head. `lift_reached`."""
    run.answer("T1_say_the_number", "fifteen")
    run.answer("Z2_paid_in_a_door", "the_door")
    run.answer("Z3_the_intake_office", "take_the_codes")
    run.go("velvet_pit")
    run.wait_for("T1_say_the_number")
    if not run.holds({"flag": "anchor_family"}):
        # The yard's shift and the Anchor's visits usually deal Marek's ledger on the way; if not, ask now.
        if "A1_ask_the_yard" not in run.dealt or "A2_the_north_face" not in run.dealt:
            run.go("junkyard_sprawl")
            if "A1_ask_the_yard" not in run.dealt:
                run.wait_for("A1_ask_the_yard")
            if "A2_the_north_face" not in run.dealt:
                run.wait_for("A2_the_north_face")
        run.go("rusty_anchor")
        if "A3_tell_ines" not in run.dealt:
            run.wait_for("A3_tell_ines")
    assert run.holds({"flag": "anchor_family"}) and run.holds({"flag": "dita_crewed"})
    run.go("ripper_street")
    run.go("the_undercroft")
    assert run.holds({"flag": "undercroft_mapped"}) and run.holds({"arc_unlocked": "the_count"})
    run.go("the_grid")
    run.until({"npc_here": "mira_vex"})
    run.buy("mira_vex", "synth_food")
    run.go("rusty_anchor")
    run.wait_for("X1_plan_it_in_a_bar")
    if not run.holds({"has_item": "access_codes"}):
        # The way to the Grid Point passes the Plaza, so a run opened with `Z2` -> `the_door` and `Z3` ->
        # `take_the_codes` named already has them; otherwise walk the errand now.
        assert "Z1_the_errand" not in run.dealt, "the errand was walked without the door and the codes"
        run.go("omnicorp_plaza")
        if run.state.world_hour >= 9:
            run.until({"hour_between": [3, 9]})
        run.wait_for("Z1_the_errand")
        run.settle()
    assert run.holds({"has_item": "access_codes"}), [a for a in run.answered if a[0][0] in "ZB"]
    run.go("the_undercroft")
    run.clear_sky()
    run.go("shadow_crossing")
    run.go("the_lift")
    assert run.holds({"flag": "lift_reached"})


# -- v0.28.0 T8: every ending's card-only path (spec §4.6, §12.1, §12.2) ------------------------------
#
# The spine (§4.6) is the walks above, cut into steps so a path can put its own between them: act one, the
# toll (Lyra's render, or BlackMarket's labour where a path must not prove the render), the gate, the crew,
# the window, the codes, a ration and `X1`, the crossing, the lift. A path's own steps are cards answered
# and the engine's verbs (labour, the kit, the paper); nothing is written by hand. Each path ends standing
# at its door with the door's deck due and undealt (`Run.stop_at`): the driver (`tests/endings_driver.py`)
# deals it, as `director.due` would, and answers the door's beat.

#: Each place's labour posting, read off `labour.yaml` (`economy.jobs()`), cached per process.
_JOB_PLACES: dict[str, str] = {}

#: The hours a job takes a runner (`archive_shift` keeps Wren's; the rest any hour).
_JOB_HOURS: dict[str, list[int]] = {"archive_shift": [9, 18]}


def _job_place(job_id: str) -> str:
    if job_id not in _JOB_PLACES:
        from engine.game import economy

        _JOB_PLACES.update({j: str(row["location_id"]) for j, row in economy.jobs().items()})
    return _JOB_PLACES[job_id]


def _rep(faction: str) -> str:
    return f"rep:{faction}"


def labour(run: Run, jobs: tuple[str, ...], until: Any, *, max_days: int = 12) -> int:
    """Work each of ``jobs`` once a day (`repeats_per_day: 1`) at its posting until ``until`` holds; the days
    worked. A shift's standing comes on the degrees that pay, so the count is days, not one roll."""
    days = 0
    while not run.holds(until):
        assert days < max_days, f"{jobs} for {max_days} days and still not {until}"
        day = run.state.world_day
        for job in jobs:
            if run.holds(until):
                break
            run.go(_job_place(job))
            if job in _JOB_HOURS:
                run.until({"hour_between": _JOB_HOURS[job]}, max_hours=26)
            run.labour_log.append((job, run.state.world_day, run.work(job)))
        days += 1
        if not run.holds(until):
            run.until({"min_day": day + 1}, max_hours=30, nights=True)
    return days


def cool(run: Run, ceiling: float, *, carry: int = 0) -> None:
    """Heat at or under ``ceiling`` through the kit: a Cooldown Spoof bought from Mira and used (−25), as
    often as it takes; ``carry`` more bought for later (the far side has no counter)."""
    from engine.game import inventory

    if run.value("heat") <= ceiling and inventory.quantity(run.state, "cooldown_spoof") >= carry:
        return
    run.go("the_grid")
    run.until({"npc_here": "mira_vex"})
    while run.value("heat") > ceiling:
        if not inventory.holds(run.state, "cooldown_spoof"):
            run.buy("mira_vex", "cooldown_spoof")
        run.use("cooldown_spoof")
    while inventory.quantity(run.state, "cooldown_spoof") < carry:
        run.buy("mira_vex", "cooldown_spoof")


def cool_here(run: Run, ceiling: float) -> None:
    """Use what the runner carries while heat is over ``ceiling`` (at the lift, where nobody sells)."""
    from engine.game import inventory

    while run.value("heat") > ceiling and inventory.holds(run.state, "cooldown_spoof"):
        run.use("cooldown_spoof")


def settle_thread(run: Run, template: str) -> dict:
    """The paper's Settle on the newest live thread of ``template`` (``discharge``, through the overlay)."""
    from engine.game import threads

    live = [t for t in threads.active(run.state) if t.get("template") == template]
    assert live, f"no live {template!r} to settle"
    return run.press({"action": "discharge", "target": str(live[-1]["id"])})


def courier(run: Run) -> None:
    """Halloran's route, drop and manifest at Ghost Alley (`C1`-`C3`). `C2`'s check failing leaves its deck
    spent for the visit ("once a visit", spec §4.4), so the walk steps out to Ripper Street and back."""
    for _ in range(10):
        if run.holds({"quest_completed": "the_dead_courier"}):
            return
        if run.state.location_id == "ghost_alley":
            run.go("ripper_street")
        run.go("ghost_alley")
    assert run.holds({"quest_completed": "the_dead_courier"}), run.dealt[-8:]


def slip_and_favour(run: Run) -> None:
    """A Grid courier run a day until one hands over the errand's slip, and `M3` settles Mira's favour with
    it (the gift's `grid_marker`, due on day 8: settled, it never breaks)."""
    run.answer("M3_the_favour_named", "settle_it")
    run.go("the_grid")
    for _ in range(6):
        if "M3_the_favour_named" in run.dealt:
            break
        run.until({"all": [{"npc_here": "mira_vex"}, {"hour_between": [10, 18]}]}, max_hours=30)
        day = run.state.world_day
        run.work("courier_run")
        if "M3_the_favour_named" in run.dealt:
            break
        run.until({"min_day": day + 1}, max_hours=30)
    assert ("M3_the_favour_named", "settle_it") in run.answered, run.dealt[-8:]


def toll_by_render(run: Run) -> None:
    """Three captures off the Strip and Lyra's proof (`R1`): the toll by her standing."""
    run.go("neon_strip")
    for _ in range(12):
        if run.holds({"has_item": {"id": "camera_capture", "qty": 3}}):
            break
        run.forage()
    assert run.holds({"has_item": {"id": "camera_capture", "qty": 3}})
    run.go("ghost_alley")
    run.wait_for("R1_the_angle_nobody_stood_at")
    assert run.holds({"flag": "render_proven"})
    assert run.holds({"arc_unlocked": "the_toll"}), run.value("standing_lyra")


def toll_by_labour(run: Run) -> None:
    """No render (spec §4.6, `core_unpenned`): Mira's favour settled with the slip, then the yard's cranes and
    the Grid's packages until BlackMarket reads 15 and the toll opens."""
    slip_and_favour(run)
    labour(run, ("crane_shift", "courier_run"), {"arc_unlocked": "the_toll"})
    assert not run.holds({"flag": "render_proven"})


def gate(run: Run) -> None:
    """The yard's shift sold at yard rate, the Grid Point by the Plaza, Dane's two cards at the Anchor."""
    run.go("junkyard_sprawl")
    run.until({"quest_state": {"quest": "yard_shift", "status": "completed"}}, max_hours=48)
    run.go("synthsec_gridpoint")
    assert run.holds({"arc_unlocked": "the_gate"})
    run.go("the_grid")
    run.until({"hour_between": [17, 19]})
    run.go("rusty_anchor")
    run.wait_for("S1_drink_where_he_drinks")
    run.settle()
    assert "S2_the_mast_reads_faces" in run.dealt
    assert run.holds({"flag": "gate_intel"})


def crew(run: Run) -> None:
    """Dita's number at the Pit and Ines's ledger (two crew)."""
    run.answer("T1_say_the_number", "fifteen")
    run.go("velvet_pit")
    run.wait_for("T1_say_the_number")
    if not run.holds({"flag": "anchor_family"}):
        if "A1_ask_the_yard" not in run.dealt or "A2_the_north_face" not in run.dealt:
            run.go("junkyard_sprawl")
            if "A1_ask_the_yard" not in run.dealt:
                run.wait_for("A1_ask_the_yard")
            if "A2_the_north_face" not in run.dealt:
                run.wait_for("A2_the_north_face")
        run.go("rusty_anchor")
        if "A3_tell_ines" not in run.dealt:
            run.wait_for("A3_tell_ines")
    assert run.holds({"flag": "anchor_family"}) and run.holds({"flag": "dita_crewed"})


def window(run: Run) -> None:
    """The undercroft: `T2` then `T3` on one stay, the window marked."""
    run.go("ripper_street")
    run.go("the_undercroft")
    assert run.holds({"flag": "undercroft_mapped"}) and run.holds({"arc_unlocked": "the_count"})


def intake(run: Run) -> None:
    """The errand's door and the intake office at the Plaza: the codes, from Celine's floor."""
    run.answer("Z2_paid_in_a_door", "the_door")
    run.answer("Z3_the_intake_office", "take_the_codes")
    if run.holds({"has_item": "access_codes"}):
        return
    run.go("omnicorp_plaza")
    if "Z1_the_errand" not in run.dealt:
        if run.state.world_hour >= 9:
            run.until({"hour_between": [3, 9]})
        run.wait_for("Z1_the_errand")
    else:
        run.until({"npc_here": "celine_dorr"})
    run.settle()
    assert run.holds({"has_item": "access_codes"}), [a for a in run.answered if a[0][0] == "Z"]


#: What `X1` asks the runner to carry (any one).
FOOD = {"any": [{"has_item": "sealed_ration"}, {"has_item": "synth_food"}, {"has_item": "protein_paste"}]}


def provision(run: Run) -> None:
    """A food brick off Ines's counter and her plan (`X1`), at the Anchor (no walk past Mira's counter, where a
    burned runner is shown the door)."""
    run.go("rusty_anchor")
    if not run.holds(FOOD):
        run.until({"all": [{"npc_here": "ines_barbosa"}, {"hour_between": [10, 22]}]})     # her counter's hours
        run.buy("ines_barbosa", "synth_food")
    run.wait_for("X1_plan_it_in_a_bar")


def cross(run: Run, *, reached: bool = True) -> None:
    """Out through the undercroft's window, over the dark ground, to the lift head (`lift_reached`, unless the
    crossing was never planned)."""
    run.go("the_undercroft")
    run.clear_sky()
    run.go("shadow_crossing")
    run.go("the_lift")
    assert run.holds({"flag": "lift_reached"}) is reached


def descend(run: Run) -> None:
    """The road down, standing in the hall with the pen due and undealt (the driver's door)."""
    run.stop_at = "c9_the_pen"
    run.go("core_hall")
    run.settle()
    assert run.at_door, run.dealt[-6:]
    assert run.holds({"quest_completed": "the_descent"})


def spine(run: Run, *, via: str = "tunnels", render: bool = True, codes: str = "intake",
          appointment: str = "keep_it", reader: str = "lyra", registry: str = "buy_it",
          provisioned: bool = True, hooks: Optional[dict[str, Any]] = None) -> None:
    """§4.6's spine to the lift, card-only. ``hooks`` are a path's own steps, each run after the step it is
    named for: ``act_one``, ``toll``, ``gate``, ``crew`` (before the window), ``codes`` and ``lift``."""
    assert via == "tunnels", via          # the twelve paths cross by Dita's window (spec §4.6's table)
    hooks = dict(hooks or {})
    for card in ("AP1_the_minute", "AP2_wherever_you_stand"):
        run.answer(card, appointment)
    if codes == "intake":
        run.answer("Z2_paid_in_a_door", "the_door")
        run.answer("Z3_the_intake_office", "take_the_codes")
    act_one(run, reader=reader, registry=registry)
    hooks.pop("act_one", lambda _r: None)(run)
    (toll_by_render if render else toll_by_labour)(run)
    hooks.pop("toll", lambda _r: None)(run)
    gate(run)
    hooks.pop("gate", lambda _r: None)(run)
    crew(run)
    hooks.pop("crew", lambda _r: None)(run)
    window(run)
    if codes == "intake":
        intake(run)
    hooks.pop("codes", lambda _r: None)(run)
    assert run.holds({"has_item": "access_codes"})
    if provisioned:
        provision(run)
    hooks.pop("provision", lambda _r: None)(run)
    cross(run, reached=provisioned)
    hooks.pop("lift", lambda _r: None)(run)
    assert not hooks, sorted(hooks)


# -- what a path may spend or raise -------------------------------------------------------------------

#: A counter's rows a walk may spend down on, dearest first (canon prices; the quote's markup on top).
_SPEND = {
    "mira_vex": ("cooldown_spoof", "medkit", "stim_patch", "synth_food"),
    "wren_solis": ("shadow_map", "patrol_log"),
}


def spend_to(run: Run, most: int, vendor: str = "mira_vex") -> None:
    """Credits down to ``most`` or under at ``vendor``'s counter (the runner standing at it), dearest row
    first: the purse a debt collector reads (`clocks.yaml` `debt`), emptied the way a runner empties one."""
    from engine.game import trade

    rows = _SPEND[vendor]
    for _ in range(80):
        gold = run.state.stats.gold
        if gold <= most:
            return
        quotes = {item: int(trade.quote(run.state, vendor, item)["total"]) for item in rows}
        affordable = [i for i in rows if quotes[i] <= gold]
        assert affordable, (vendor, gold, quotes)
        over = gold - most
        item = next((i for i in affordable if quotes[i] <= over), affordable[-1])
        run.buy(vendor, item)
    raise AssertionError(f"still holding {run.state.stats.gold} at {vendor}")


def papers_shown(run: Run, floor: float) -> None:
    """The papers' test on the Strip (`N2`, a runner's start kit carries a Forged ID) and the paper shown at the
    wire (`G2` `show_it`: +3 passed, +12 failed and the paper kept, a new one bought from Rho), until heat reads
    ``floor`` or the wire is open."""
    from engine.game import inventory

    run.answer("G2_show_the_paper", "show_it")
    for _ in range(8):
        if run.holds({"flag": "gate_option_papers"}) or run.value("heat") >= floor:
            break
        if not inventory.holds(run.state, "forged_id"):
            run.go("velvet_pit")
            run.until({"npc_here": "rho"}, max_hours=30)
            run.buy("rho", "forged_id")
        if run.state.location_id == "neon_strip":
            run.go("club_noir")
        run.go("neon_strip")
    for _ in range(6):
        if run.holds({"flag": "wire_open"}) or run.value("heat") >= floor:
            break
        if not inventory.holds(run.state, "forged_id"):
            run.go("velvet_pit")
            run.until({"npc_here": "rho"}, max_hours=30)
            run.buy("rho", "forged_id")
        run.go("synthsec_gridpoint")
        run.until({"hour_between": [6, 19]}, max_hours=30)
        run.settle()
        if not run.holds({"flag": "wire_open"}):
            run.go("omnicorp_plaza")


def trucks_told(run: Run, floor: float) -> None:
    """What the trucks carry: two patrol logs from the approach ditches, the manifest feed cracked at the Grid
    Point (`V1`; a failed crack costs heat +8 and waits for the next visit), the answer brought to Dane (`V2`),
    until heat reads ``floor`` or Dane has his answer."""
    for _ in range(10):
        if run.holds({"has_item": {"id": "patrol_log", "qty": 2}}) \
                or run.holds({"quest_state": {"quest": "what_the_trucks_carry", "stage_at_least": 1}}):
            break
        run.go("synthsec_gridpoint")
        run.forage()
    for _ in range(8):
        if run.holds({"quest_completed": "what_the_trucks_carry"}) or run.value("heat") >= floor:
            break
        if run.state.location_id == "synthsec_gridpoint":
            run.go("omnicorp_plaza")
        run.go("synthsec_gridpoint")
        if run.holds({"quest_state": {"quest": "what_the_trucks_carry", "stage_at_least": 2}}):
            run.until({"npc_here": "ivo_dane"}, max_hours=30)
            run.settle()


def heat_up(run: Run, floor: float) -> None:
    """No heat-work, and the cards that cost heat taken until it reads ``floor`` or more: the papers shown at the
    wire, then the trucks' manifest."""
    for step in (papers_shown, trucks_told):
        if run.value("heat") >= floor:
            return
        step(run, floor)
    assert run.value("heat") >= floor, run.value("heat")


# -- the twelve paths ---------------------------------------------------------------------------------

def _sign_for_it(run: Run, ladder: Any, *, cooled: bool = True, appointment: str = "keep_it",
                 reader: str = "lyra") -> None:
    """A corporate pen's walk: heat 44 or under at the core (the kit's spoofs, one carried over the wire), or,
    ``cooled`` False, no heat-work and heat 45 or over (`heat_up`)."""
    hooks: dict[str, Any] = {"gate": ladder}
    if cooled:
        hooks.update({"provision": lambda r: cool(r, 44, carry=1), "lift": lambda r: cool_here(r, 44)})
    else:
        hooks["gate"] = lambda r: (heat_up(r, 45), ladder(r))
    spine(run, appointment=appointment, reader=reader, hooks=hooks)
    descend(run)


def _patron(run: Run, card: str, place: str, take: bool) -> None:
    """The patron card at its person's place, taken (`take_it`) or declined (`not_yet`): the answer is named
    when the path starts (`_offers`), so the card is answered so whenever its offer first comes due; waited for
    here if the ladder's labour has not dealt it yet."""
    beat = "take_it" if take else "not_yet"
    assert run.answers.get(card) == beat, (card, run.answers.get(card))
    for _ in range(3):
        if (card, beat) in run.answered:
            return
        if run.state.location_id == place:
            run.go(run._roads()[0])                  # "once a visit": out and back in
        run.go(place)
        run.wait_for(card, max_hours=30)
    assert (card, beat) in run.answered, (card, run.dealt[-6:])


def _offers(run: Run, take: bool, *cards: str) -> None:
    for card in cards:
        run.answer(card, "take_it" if take else "not_yet")


def quiet_floor(run: Run, *, commission: bool = True, gate: int = 40, cooled: bool = True,
                appointment: str = "keep_it") -> None:
    _offers(run, commission, "O1_the_quiet_floor_commission")

    def omnicorp(r: Run) -> None:
        intake(r)                                    # Z1, Z2 `the_door`, Z3: OmniCorp 21
        labour(r, ("plaza_courier",), {"reputation": {"faction": "omnicorp", "min": 25}})
        if "O1_the_quiet_floor_commission" not in r.dealt:
            r.go("omnicorp_plaza")
            if r.state.world_hour >= 9:
                r.until({"hour_between": [3, 9]})
            r.wait_for("O1_the_quiet_floor_commission")       # Celine's desk opens at 09:00
        _patron(r, "O1_the_quiet_floor_commission", "omnicorp_plaza", commission)
        labour(r, ("plaza_courier",), {"reputation": {"faction": "omnicorp", "min": gate}})
    _sign_for_it(run, omnicorp, cooled=cooled, appointment=appointment, reader="lyra" if cooled else "frankie")


def beta_city(run: Run, *, commission: bool = True, gate: int = 40, cooled: bool = True,
              appointment: str = "keep_it") -> None:
    _offers(run, commission, "O2_the_beta_commission")

    def neotech(r: Run) -> None:
        r.answer("B2_the_trial", "take_the_trial")
        r.answer("B3_the_second_protocol", "take_the_protocol")
        r.go("omnicorp_plaza")
        if "B3_the_second_protocol" not in r.dealt:
            r.until({"npc_here": "ifeoma_okonkwo"})
            r.settle()
        labour(r, ("trial_subject",), {"reputation": {"faction": "neotech", "min": 25}})
        _patron(r, "O2_the_beta_commission", "omnicorp_plaza", commission)
        labour(r, ("trial_subject",), {"reputation": {"faction": "neotech", "min": gate}})
    _sign_for_it(run, neotech, cooled=cooled, appointment=appointment, reader="lyra" if cooled else "frankie")


def standing_order(run: Run, *, commission: bool = True, gate: int = 40, cooled: bool = True,
                   appointment: str = "keep_it") -> None:
    run.answer("C3_who_gets_the_manifest", "to_synthsec")
    _offers(run, commission, "O3_the_standing_order_commission")

    def synthsec(r: Run) -> None:
        r.answer("B1_the_review_desk", "give_a_statement")
        courier(r)
        r.go("synthsec_gridpoint")
        if "B1_the_review_desk" not in r.dealt:
            r.wait_for("B1_the_review_desk")
        labour(r, ("sweep_auxiliary",), {"reputation": {"faction": "synthsec", "min": 25}})
        _patron(r, "O3_the_standing_order_commission", "synthsec_gridpoint", commission)
        labour(r, ("sweep_auxiliary",), {"reputation": {"faction": "synthsec", "min": gate}})
    _sign_for_it(run, synthsec, cooled=cooled, appointment=appointment, reader="lyra" if cooled else "frankie")


def house_rules(run: Run, *, commission: bool = True, rated: bool = True, codes: str = "intake") -> None:
    run.answer("P2_return_or_resell", "resell_it")
    _offers(run, commission, "O4_the_house_commission")

    def the_house(r: Run) -> None:
        r.go("ghost_alley")
        if "P1_authenticate" not in r.dealt:
            r.wait_for("P1_authenticate")
        r.go("velvet_pit")
        if "P2_return_or_resell" not in r.dealt:
            r.wait_for("P2_return_or_resell")
        _patron(r, "O4_the_house_commission", "velvet_pit", commission)
        if rated:
            # Dita's cut is settled at the lift (+6): the cranes and the packages carry the rest to 34.
            labour(r, ("crane_shift", "courier_run"), {"reputation": {"faction": "blackmarket", "min": 34}})

    hooks: dict[str, Any] = {"act_one": slip_and_favour, "crew": the_house}
    if codes == "account":
        hooks["gate"] = on_account
    if rated:
        hooks["lift"] = lambda r: settle_thread(r, "ditas_cut")
    spine(run, codes=codes, hooks=hooks)
    descend(run)


def open_signal(run: Run, *, commission: bool = True, rated: bool = True, render: bool = True,
                codes: str = "intake") -> None:
    run.answer("C3_who_gets_the_manifest", "to_the_wire")
    run.answer("P2_return_or_resell", "return_it")
    _offers(run, commission, "O5_the_wire_commission")

    def the_wire(r: Run) -> None:
        if codes == "account":
            on_account(r)
        courier(r)                                    # C3 `to_the_wire`: Ghost_Net +10
        if render:
            # The line's seams: two dead-drop shards foraged in the alley, delivered to Lyra (`D1`).
            r.go("ghost_alley")
            for _ in range(16):
                if r.holds({"quest_state": {"quest": "dead_drops", "stage_at_least": 1}}):
                    break
                r.forage()
            if "D1_deliver_to_the_line" not in r.dealt:
                r.wait_for("D1_deliver_to_the_line")
        if "P1_authenticate" not in r.dealt:
            r.go("ripper_street")
            r.go("ghost_alley")
        assert "P1_authenticate" in r.dealt
        r.go("velvet_pit")
        if "P2_return_or_resell" not in r.dealt:
            r.wait_for("P2_return_or_resell")
        labour(r, ("data_scrub",), {"reputation": {"faction": "ghost_net", "min": 25}})   # the offer, unproven
        _patron(r, "O5_the_wire_commission", "ghost_alley", commission)
        if rated:
            labour(r, ("data_scrub",), {"reputation": {"faction": "ghost_net", "min": 40}})
    spine(run, render=render, codes=codes, hooks={"gate": the_wire})
    descend(run)


def on_account(run: Run) -> None:
    """The codes taken on account at Wren's counter in the Bunker (`W1`: `wrens_price`, `deepstate_account`)."""
    run.answer("W1_on_account", "on_account")
    cool(run, 20)
    run.go("deepstate_bunker")
    if not run.holds({"has_item": "access_codes"}):
        run.wait_for("W1_on_account")
    assert ("W1_on_account", "on_account") in run.answered


def long_quiet(run: Run, *, commission: bool = True, gate: int = 30, lapse: bool = False) -> None:
    _offers(run, commission, "O6_the_long_quiet_commission")

    def the_bunker(r: Run) -> None:
        if lapse:
            # The ration for the crossing bought while there is money for it (the purse is emptied below).
            r.go("the_grid")
            r.until({"npc_here": "mira_vex"})
            r.buy("mira_vex", "synth_food")
        on_account(r)
        assert r.holds({"flag": "bunker_entered"})
        labour(r, ("archive_shift",), {"reputation": {"faction": "deepstate", "min": 20}})
        _patron(r, "O6_the_long_quiet_commission", "deepstate_bunker", commission)
        if r.state.stats.gold >= 1500 and r.value(_rep("deepstate")) < gate:
            settle_thread(r, "wrens_price")                          # +12 (spec §4.6: 26 -> 38)
        labour(r, ("archive_shift",), {"reputation": {"faction": "deepstate", "min": gate}})
        if lapse:
            # Collections' marker taken and left to lapse: the purse emptied at Wren's counter, then a wait
            # in the Bunker for the collector's third reading (`debt` at 3: day 9 and under 150).
            r.answer("K2_the_arrangement", "take_the_marker")
            spend_to(r, 70, "wren_solis")
            r.until({"flag": "collections_visited"}, max_hours=24 * 12, nights=True)
            r.settle()
            assert ("K2_the_arrangement", "take_the_marker") in r.answered

    hooks: dict[str, Any] = {"gate": the_bunker}
    if lapse:
        hooks["lift"] = lambda r: r.until({"flag": "marker_broken"}, max_hours=24 * 6, nights=True)
    spine(run, codes="account", hooks=hooks)
    descend(run)


def blackout(run: Run, *, render: bool = True, codes: str = "intake", hunted: bool = False,
             patron: str = "") -> None:
    hooks: dict[str, Any] = {}
    if codes == "account":
        hooks["gate"] = on_account
    if hunted:
        hooks["codes"] = lambda r: heat_up(r, 70)
    if patron:
        hooks["gate"] = PATRON_SHORT[patron]
    spine(run, render=render, codes=codes, reader="frankie" if hunted else "lyra",
          registry="lift_it" if hunted else "buy_it", hooks=hooks)
    descend(run)


def walk_away(run: Run, *, appointment: str = "break_the_pattern", patron: str = "") -> None:
    run.stop_at = "l1_the_doors"
    spine(run, appointment=appointment, hooks={"gate": PATRON_SHORT[patron]} if patron else None)
    run.settle()
    assert run.state.location_id == "the_lift", run.dealt[-6:]
    if appointment == "break_the_pattern" and not patron:
        assert run.at_door, run.dealt[-6:]


def _omnicorp_short(run: Run) -> None:
    """One commission held, its standing short of its gate: the Quiet Floor's, taken at 25 and left at 30."""
    run.answer("O1_the_quiet_floor_commission", "take_it")
    intake(run)
    labour(run, ("plaza_courier",), {"reputation": {"faction": "omnicorp", "min": 25}})
    _patron(run, "O1_the_quiet_floor_commission", "omnicorp_plaza", True)
    assert run.value(_rep("omnicorp")) < 40


#: The commission a `no_patron` walk holds short of its gate.
PATRON_SHORT: dict[str, Any] = {"omnicorp": _omnicorp_short}


def core_unpenned(run: Run) -> None:
    spine(run, render=False)
    descend(run)


def burned(run: Run) -> None:
    """Collections' marker taken and left, Mira's favour left: both Debts broken, then Mira's counter."""
    run.answer("K2_the_arrangement", "take_the_marker")
    act_one(run)
    toll_by_render(run)
    run.go("the_grid")
    run.until({"npc_here": "mira_vex"})
    spend_to(run, 70)
    run.go("ripper_street")                         # away from her counter while the two Debts run out
    run.until({"flag": "collections_visited"}, max_hours=24 * 14, nights=True)
    run.settle()
    assert run.state.location_id == "ripper_street"
    run.until({"thread": {"tag": "Debt", "status": "broken", "min_count": 2}}, max_hours=24 * 10, nights=True)
    run.stop_at = "z0_the_closed_counter"
    run.go("the_grid")
    if not run.at_door:
        run.until({"npc_here": "mira_vex"})
        run.settle()
    assert run.at_door, run.dealt[-6:]


def third_knockout(run: Run) -> None:
    """Twice knocked down by hunger (each respawn on Ripper Street counts one); the third is the driver's."""
    from engine.game.quests import evaluate_condition

    act_one(run)
    for knocked in (1, 2):
        run.feeding = False
        while not evaluate_condition(run.state, {"value": {"name": "knockouts", "min": knocked}}):
            run.rest("sleep_bed")
        assert run.state.location_id == "ripper_street"
        run.feeding = True
        run.fed()
    assert not run.state.ended


def eleven_weeks(run: Run) -> None:
    """Nothing taken: away from the Grid (and Mira's counter) to day 29, where the backstop is due."""
    act_one(run)
    run.stop_at = "n9_eleven_weeks"
    run.go("ripper_street")
    while not run.at_door:
        assert run.state.world_day <= 29, run.state.world_day
        run.rest("sleep_bed")


PATHS: dict[str, Any] = {
    "quiet_floor": quiet_floor, "beta_city": beta_city, "standing_order": standing_order,
    "house_rules": house_rules, "open_signal": open_signal, "long_quiet": long_quiet, "blackout": blackout,
    "walk_away": walk_away, "core_unpenned": core_unpenned, "burned": burned,
    "third_knockout": third_knockout, "eleven_weeks": eleven_weeks,
}

FAIL_FORWARD = "a_name_they_stopped_saying"

#: path -> the ending it locks.
ENDING_OF: dict[str, str] = {
    **{p: p for p in ("quiet_floor", "beta_city", "standing_order", "house_rules", "open_signal",
                      "long_quiet", "blackout", "walk_away")},
    **{p: FAIL_FORWARD for p in ("core_unpenned", "burned", "third_knockout", "eleven_weeks")},
}

#: path -> its door (deck, card, beat): spec §4.3's twelve rows (`third_knockout` is `Door.death()`).
DOORS: dict[str, tuple[str, str, str]] = {
    "quiet_floor": ("c9_the_pen", "C9_the_pen", "sign_for_the_towers"),
    "beta_city": ("c9_the_pen", "C9_the_pen", "hand_it_to_the_trial"),
    "standing_order": ("c9_the_pen", "C9_the_pen", "hand_it_to_the_desk"),
    "house_rules": ("c9_the_pen", "C9_the_pen", "price_it_by_the_query"),
    "open_signal": ("c9_the_pen", "C9_the_pen", "publish_it"),
    "long_quiet": ("c9_the_pen", "C9_the_pen", "shelf_it"),
    "blackout": ("c9_the_pen", "C9_the_pen", "cut_it"),
    "walk_away": ("l1_the_doors", "L1_the_doors", "walk_away"),
    "core_unpenned": ("c9_the_pen", "C9_the_pen", "let_it_finish"),
    "burned": ("z0_the_closed_counter", "Z0_the_closed_counter", "look_at_the_door"),
    "third_knockout": ("", "", ""),
    "eleven_weeks": ("n9_eleven_weeks", "N9_eleven_weeks", "it_closes"),
}

#: path -> the seed its walk is pinned to: the first of 1-20 on which it reaches its door.
SEEDS: dict[str, int] = {path: 1 for path in PATHS}

#: path -> the (card, beat) answers that write its ending's clauses (the table's cards).
WRITERS: dict[str, list[tuple[str, str]]] = {
    "quiet_floor": [("Z1_the_errand", "resolve"), ("Z2_paid_in_a_door", "the_door"),
                    ("O1_the_quiet_floor_commission", "take_it"), ("AP1_the_minute", "keep_it")],
    "beta_city": [("B2_the_trial", "take_the_trial"), ("B3_the_second_protocol", "take_the_protocol"),
                  ("O2_the_beta_commission", "take_it")],
    "standing_order": [("C3_who_gets_the_manifest", "to_synthsec"), ("B1_the_review_desk", "give_a_statement"),
                       ("O3_the_standing_order_commission", "take_it")],
    "house_rules": [("P1_authenticate", "resolve"), ("P2_return_or_resell", "resell_it"),
                    ("M3_the_favour_named", "settle_it"), ("O4_the_house_commission", "take_it")],
    "open_signal": [("C3_who_gets_the_manifest", "to_the_wire"), ("D1_deliver_to_the_line", "resolve"),
                    ("P1_authenticate", "resolve"), ("P2_return_or_resell", "return_it"),
                    ("O5_the_wire_commission", "take_it"), ("R1_the_angle_nobody_stood_at", "resolve")],
    "long_quiet": [("W1_on_account", "on_account"), ("O6_the_long_quiet_commission", "take_it")],
    "blackout": [("R1_the_angle_nobody_stood_at", "resolve"), ("Z3_the_intake_office", "take_the_codes")],
    "walk_away": [("AP1_the_minute", "break_the_pattern"), ("X2_hands_on_the_winch", "resolve")],
    "core_unpenned": [("M3_the_favour_named", "settle_it"), ("X2_hands_on_the_winch", "resolve")],
    "burned": [("K1_hear_the_terms", "resolve"), ("K2_the_arrangement", "take_the_marker")],
    "third_knockout": [("F2_lyra_reads_it", "resolve")],
    "eleven_weeks": [("F2_lyra_reads_it", "resolve")],
}

#: path -> the pairs of cards it takes on one stay, the second dealt by the first's change (spec §12.2).
ONE_STAY: dict[str, list[tuple[str, str]]] = {
    **{p: [("T2_the_rehearsal", "T3_the_window")] for p in PATHS
       if p not in ("burned", "third_knockout", "eleven_weeks")},
    "burned": [("K1_hear_the_terms", "K2_the_arrangement")],
}


#: path -> the cards its walk deals on every seed it is pinned to (asserted by `check`); their union, with
#: T5-T7's own walks, is tests/test_neon_city_doors.py::test_every_card_is_dealt_by_some_path.
DEALS: dict[str, tuple[str, ...]] = {
    "quiet_floor": (
        "A1_ask_the_yard", "A2_the_north_face", "A3_tell_ines", "AP1_the_minute", "B1_the_review_desk",
        "B2_the_trial", "C1_his_last_route", "C2_the_dead_drop", "C3_who_gets_the_manifest", "F1_forty_seconds",
        "F2_lyra_reads_it", "H1_the_registry", "H2_read_it", "M1_the_ten_seconds", "M2_a_name_off_a_list",
        "O1_the_quiet_floor_commission", "P1_authenticate", "R1_the_angle_nobody_stood_at",
        "S1_drink_where_he_drinks", "S2_the_mast_reads_faces", "S3_the_care_plan", "T1_say_the_number",
        "T2_the_rehearsal", "T3_the_window", "X1_plan_it_in_a_bar", "X2_hands_on_the_winch", "Y1_the_crane_shift",
        "Y2_haul_the_chassis", "Y3_choose_the_buyer", "Z1_the_errand", "Z2_paid_in_a_door", "Z3_the_intake_office",
    ),
    "beta_city": (
        "A1_ask_the_yard", "A2_the_north_face", "A3_tell_ines", "AP1_the_minute", "B1_the_review_desk",
        "B2_the_trial", "B3_the_second_protocol", "C1_his_last_route", "C2_the_dead_drop",
        "C3_who_gets_the_manifest", "F1_forty_seconds", "F2_lyra_reads_it", "H1_the_registry", "H2_read_it",
        "M1_the_ten_seconds", "M2_a_name_off_a_list", "O2_the_beta_commission", "P1_authenticate",
        "R1_the_angle_nobody_stood_at", "S1_drink_where_he_drinks", "S2_the_mast_reads_faces", "S3_the_care_plan",
        "T1_say_the_number", "T2_the_rehearsal", "T3_the_window", "X1_plan_it_in_a_bar", "X2_hands_on_the_winch",
        "Y1_the_crane_shift", "Y2_haul_the_chassis", "Y3_choose_the_buyer", "Z1_the_errand", "Z2_paid_in_a_door",
        "Z3_the_intake_office",
    ),
    "standing_order": (
        "A1_ask_the_yard", "A2_the_north_face", "A3_tell_ines", "AP1_the_minute", "B1_the_review_desk",
        "B2_the_trial", "C1_his_last_route", "C2_the_dead_drop", "C3_who_gets_the_manifest", "F1_forty_seconds",
        "F2_lyra_reads_it", "H1_the_registry", "H2_read_it", "M1_the_ten_seconds", "M2_a_name_off_a_list",
        "O3_the_standing_order_commission", "P1_authenticate", "R1_the_angle_nobody_stood_at",
        "S1_drink_where_he_drinks", "S2_the_mast_reads_faces", "S3_the_care_plan", "T1_say_the_number",
        "T2_the_rehearsal", "T3_the_window", "X1_plan_it_in_a_bar", "X2_hands_on_the_winch", "Y1_the_crane_shift",
        "Y2_haul_the_chassis", "Y3_choose_the_buyer", "Z1_the_errand", "Z2_paid_in_a_door", "Z3_the_intake_office",
    ),
    "house_rules": (
        "A1_ask_the_yard", "A2_the_north_face", "A3_tell_ines", "AP1_the_minute", "B1_the_review_desk",
        "B2_the_trial", "C1_his_last_route", "C2_the_dead_drop", "C3_who_gets_the_manifest", "F1_forty_seconds",
        "F2_lyra_reads_it", "H1_the_registry", "H2_read_it", "M1_the_ten_seconds", "M2_a_name_off_a_list",
        "M3_the_favour_named", "O4_the_house_commission", "P1_authenticate", "P2_return_or_resell",
        "R1_the_angle_nobody_stood_at", "S1_drink_where_he_drinks", "S2_the_mast_reads_faces", "S3_the_care_plan",
        "T1_say_the_number", "T2_the_rehearsal", "T3_the_window", "X1_plan_it_in_a_bar", "X2_hands_on_the_winch",
        "Y1_the_crane_shift", "Y2_haul_the_chassis", "Y3_choose_the_buyer", "Z1_the_errand", "Z2_paid_in_a_door",
        "Z3_the_intake_office",
    ),
    "open_signal": (
        "A1_ask_the_yard", "A2_the_north_face", "A3_tell_ines", "AP1_the_minute", "B1_the_review_desk",
        "B2_the_trial", "C1_his_last_route", "C2_the_dead_drop", "C3_who_gets_the_manifest",
        "D1_deliver_to_the_line", "F1_forty_seconds", "F2_lyra_reads_it", "H1_the_registry", "H2_read_it",
        "M1_the_ten_seconds", "M2_a_name_off_a_list", "O5_the_wire_commission", "P1_authenticate",
        "P2_return_or_resell", "R1_the_angle_nobody_stood_at", "S1_drink_where_he_drinks",
        "S2_the_mast_reads_faces", "S3_the_care_plan", "T1_say_the_number", "T2_the_rehearsal", "T3_the_window",
        "X1_plan_it_in_a_bar", "X2_hands_on_the_winch", "X4_lyra_in_person", "Y1_the_crane_shift",
        "Y2_haul_the_chassis", "Y3_choose_the_buyer", "Z1_the_errand", "Z2_paid_in_a_door", "Z3_the_intake_office",
    ),
    "long_quiet": (
        "A1_ask_the_yard", "A2_the_north_face", "A3_tell_ines", "AP1_the_minute", "B1_the_review_desk",
        "B2_the_trial", "C1_his_last_route", "C2_the_dead_drop", "C3_who_gets_the_manifest", "F1_forty_seconds",
        "F2_lyra_reads_it", "H1_the_registry", "H2_read_it", "M1_the_ten_seconds", "M2_a_name_off_a_list",
        "O6_the_long_quiet_commission", "P1_authenticate", "P2_return_or_resell", "R1_the_angle_nobody_stood_at",
        "S1_drink_where_he_drinks", "S2_the_mast_reads_faces", "S3_the_care_plan", "T1_say_the_number",
        "T2_the_rehearsal", "T3_the_window", "W1_on_account", "X1_plan_it_in_a_bar", "X2_hands_on_the_winch",
        "Y1_the_crane_shift", "Y2_haul_the_chassis", "Y3_choose_the_buyer", "Z1_the_errand", "Z2_paid_in_a_door",
    ),
    "blackout": (
        "A1_ask_the_yard", "A2_the_north_face", "A3_tell_ines", "AP1_the_minute", "B1_the_review_desk",
        "B2_the_trial", "C1_his_last_route", "C2_the_dead_drop", "C3_who_gets_the_manifest", "F1_forty_seconds",
        "F2_lyra_reads_it", "H1_the_registry", "H2_read_it", "M1_the_ten_seconds", "M2_a_name_off_a_list",
        "P1_authenticate", "P2_return_or_resell", "R1_the_angle_nobody_stood_at", "S1_drink_where_he_drinks",
        "S2_the_mast_reads_faces", "S3_the_care_plan", "T1_say_the_number", "T2_the_rehearsal", "T3_the_window",
        "X1_plan_it_in_a_bar", "X2_hands_on_the_winch", "Y1_the_crane_shift", "Y2_haul_the_chassis",
        "Y3_choose_the_buyer", "Z1_the_errand", "Z2_paid_in_a_door", "Z3_the_intake_office",
    ),
    "walk_away": (
        "A1_ask_the_yard", "A2_the_north_face", "A3_tell_ines", "AP1_the_minute", "B1_the_review_desk",
        "B2_the_trial", "C1_his_last_route", "C2_the_dead_drop", "C3_who_gets_the_manifest", "F1_forty_seconds",
        "F2_lyra_reads_it", "H1_the_registry", "H2_read_it", "M1_the_ten_seconds", "M2_a_name_off_a_list",
        "P1_authenticate", "P2_return_or_resell", "R1_the_angle_nobody_stood_at", "S1_drink_where_he_drinks",
        "S2_the_mast_reads_faces", "S3_the_care_plan", "T1_say_the_number", "T2_the_rehearsal", "T3_the_window",
        "X1_plan_it_in_a_bar", "X2_hands_on_the_winch", "Y1_the_crane_shift", "Y2_haul_the_chassis",
        "Y3_choose_the_buyer", "Z1_the_errand", "Z2_paid_in_a_door", "Z3_the_intake_office",
    ),
    "core_unpenned": (
        "A1_ask_the_yard", "A2_the_north_face", "A3_tell_ines", "AP1_the_minute", "B1_the_review_desk",
        "B2_the_trial", "C1_his_last_route", "C2_the_dead_drop", "F1_forty_seconds", "F2_lyra_reads_it",
        "H1_the_registry", "H2_read_it", "M3_the_favour_named", "O4_the_house_commission",
        "S1_drink_where_he_drinks", "S2_the_mast_reads_faces", "S3_the_care_plan", "T1_say_the_number",
        "T2_the_rehearsal", "T3_the_window", "X1_plan_it_in_a_bar", "X2_hands_on_the_winch", "Y1_the_crane_shift",
        "Y2_haul_the_chassis", "Y3_choose_the_buyer", "Z1_the_errand", "Z2_paid_in_a_door", "Z3_the_intake_office",
    ),
    "burned": (
        "C1_his_last_route", "C2_the_dead_drop", "C3_who_gets_the_manifest", "F1_forty_seconds", "F2_lyra_reads_it",
        "H1_the_registry", "H2_read_it", "K1_hear_the_terms", "K2_the_arrangement", "P1_authenticate",
        "R1_the_angle_nobody_stood_at",
    ),
    "third_knockout": (
        "C1_his_last_route", "C2_the_dead_drop", "F1_forty_seconds", "F2_lyra_reads_it", "H1_the_registry",
        "H2_read_it",
    ),
    "eleven_weeks": (
        "AP2_wherever_you_stand", "C1_his_last_route", "C2_the_dead_drop", "F1_forty_seconds", "F2_lyra_reads_it",
        "H1_the_registry", "H2_read_it",
    ),
}


#: path -> the person-keyed card it arrives early for and rests until it is dealt (spec §12.2, review C3; T8
#: review I1: a wait of hours, not a card dealt on arrival): Dane at the Anchor from 18:00 on the spine,
#: Lyra in Ghost Alley before 20:00 on the three paths that play act one alone.
WAITED_FOR: dict[str, str] = {
    **{p: "S1_drink_where_he_drinks" for p in PATHS if p not in ("burned", "third_knockout", "eleven_weeks")},
    **{p: "F2_lyra_reads_it" for p in ("burned", "third_knockout", "eleven_weeks")},
}


def same_stay(run: Run, first: str, second: str) -> bool:
    """``second`` dealt after ``first`` on the stay ``first`` was dealt on (no road between them)."""
    if first not in run.dealt or second not in run.dealt:
        return False
    i, j = run.dealt.index(first), run.dealt.index(second)
    return i < j and run.stays[i] == run.stays[j]


def check(run: Run, path: str) -> None:
    """What every path asserts before its door (spec §12.2; review C3)."""
    missing = [w for w in WRITERS[path] if w not in run.answered]
    assert not missing, f"{path}: its writers were never answered: {missing}"
    waited = WAITED_FOR[path]
    assert any(card == waited and hours > 0 for card, hours in run.waits), (path, waited, run.waits)
    for first, second in ONE_STAY.get(path, []):
        assert same_stay(run, first, second), (path, first, second, run.dealt)
    if path == "walk_away":
        x2 = run.dealt.index("X2_hands_on_the_winch")
        assert run.stays[x2] == run.stay and run.at_door, "X2 then L1, without leaving the lift"
    assert run.empty_deals == [], run.empty_deals
    assert set(DEALS.get(path, ())) <= set(run.dealt), sorted(set(DEALS.get(path, ())) - set(run.dealt))


class Walk:
    """A path as a driver setup (``Callable[[GameState], None]``): the run it played is kept on ``.run``."""

    def __init__(self, name: str, play: Any, *, check_as: str = "") -> None:
        self.__name__ = name
        self.play = play
        self.check_as = check_as
        self.run: Optional[Run] = None

    def __call__(self, state: Any) -> None:
        from unittest import mock

        from engine.game.quests import QuestEngine

        def refuse(*_a: Any, **_k: Any) -> None:
            raise AssertionError("a card-only walk raised a narrative flag")

        self.run = Run(state=state)
        # The guard `no_narrator` installs, carried by the walk itself (T8 review M1), so every caller -- the
        # finales' doors and unearned rows included -- walks with the narrator's one write refused.
        with mock.patch.object(QuestEngine, "set_narrative_flag", staticmethod(refuse)):
            self.play(self.run)
        if self.check_as:
            check(self.run, self.check_as)


def walk_to(name: str) -> Walk:
    """The card-only setup that earns ``name``'s ending and stands at its door, undealt."""
    return Walk(f"walk_to_{name}", PATHS[name], check_as=name)


def _with(play: Any, **options: Any) -> Any:
    def walk(run: Run) -> None:
        play(run, **options)
    walk.__name__ = play.__name__ + "".join(f"_{k}_{v}" for k, v in sorted(options.items()))
    return walk


def _at_the_lift_uncrossed(run: Run) -> None:
    """`walk_away` with `at_the_door` alone unmet: nothing carried to eat, so Ines never plans the crossing
    (`X1`) and the crossing quest never records it (`lift_reached` is its last stage); the appointment broken
    wherever the date finds the runner (`AP2`), then the dark ground walked to the lift head regardless."""
    run.stop_at = "l1_the_doors"
    spine(run, appointment="break_the_pattern", provisioned=False,
          hooks={"codes": lambda r: r.until({"flag": "appointment_resolved"}, max_hours=24 * 20, nights=True)})
    assert run.state.location_id == "the_lift" and not run.holds({"flag": "lift_reached"})
    assert ("AP2_wherever_you_stand", "break_the_pattern") in run.answered
    assert not run.at_door


#: (ending, clause) -> the walk of that ending with only that clause's writer avoided (spec §12.1's table).
UNEARNED: dict[tuple[str, str], Any] = {
    **{(ending, "below_wanted"): _with(play, cooled=False)
       for ending, play in (("quiet_floor", quiet_floor), ("beta_city", beta_city),
                            ("standing_order", standing_order))},
    **{(ending, "survived"): _with(play, appointment="give_it_nothing")
       for ending, play in (("quiet_floor", quiet_floor), ("beta_city", beta_city),
                            ("standing_order", standing_order))},
    **{(ending, "commissioned"): _with(play, commission=False)
       for ending, play in (("quiet_floor", quiet_floor), ("beta_city", beta_city),
                            ("standing_order", standing_order), ("house_rules", house_rules),
                            ("open_signal", open_signal), ("long_quiet", long_quiet))},
    **{(ending, "rated"): _with(play, gate=25)
       for ending, play in (("quiet_floor", quiet_floor), ("beta_city", beta_city),
                            ("standing_order", standing_order))},
    ("house_rules", "rated"): _with(house_rules, rated=False),
    ("open_signal", "rated"): _with(open_signal, rated=False),
    ("long_quiet", "rated"): _with(long_quiet, gate=20),
    ("house_rules", "not_owned"): _with(house_rules, codes="account"),
    ("open_signal", "not_owned"): _with(open_signal, codes="account"),
    ("blackout", "not_owned"): _with(blackout, codes="account"),
    ("open_signal", "proven"): _with(open_signal, render=False),
    ("blackout", "proven"): _with(blackout, render=False),
    ("long_quiet", "record_intact"): _with(long_quiet, lapse=True),
    ("blackout", "below_hunted"): _with(blackout, hunted=True),
    ("blackout", "no_patron"): _with(blackout, patron="omnicorp"),
    ("walk_away", "no_patron"): _with(walk_away, patron="omnicorp"),
    ("walk_away", "pattern_broken"): _with(walk_away, appointment="keep_it"),
    ("walk_away", "at_the_door"): _at_the_lift_uncrossed,
}

#: (ending, clause) -> the seed an UNEARNED walk is pinned to when its ending's own (SEEDS) does not hold it.
UNEARNED_SEEDS: dict[tuple[str, str], int] = {}

#: (ending, clause) -> why no card-only walk can leave that clause alone unmet at its door (each tried on
#: seeds 1-20). tests/test_finales.py's UNFAILABLE holds these beside the clauses that cannot fail.
UNWALKABLE: dict[tuple[str, str], str] = {}


def unearned(ending: str, clause: str) -> Walk:
    return Walk(f"{ending}_without_{clause}", UNEARNED[(ending, clause)])


__all__ = ["DEFAULT_ANSWERS", "DOORS", "ENDING_OF", "FACTIONS", "PATHS", "Run", "SEEDS", "UNEARNED",
           "UNEARNED_SEEDS", "UNWALKABLE", "WRITERS", "Walk", "act_one", "check", "no_narrator", "open_the_gate", "open_the_lift",
           "open_the_toll", "spine", "unearned", "walk_to"]
