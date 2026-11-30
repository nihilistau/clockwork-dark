"""
The Wicked Garden's card-only walks (v0.27.0 T9, spec §4.7, §12.1, §12.2).

WHAT A WALK IS. A new game of the Garden, played the way a player plays it and
nothing else: every dealt card answered through ``director.resolve`` (the beat
a path prefers where the card offers it, otherwise the first offered beat), one
action on each morning a chapter's night leaves the player (a single step of a
road through the real ``travel`` intent, ``tool_dispatcher.execute_intent``),
and, once the finale has been played, the road to the ending's ground taken
step by step from ``intents.legal_intents``' own travel targets. The walk stops
on arriving at the ground and deals nothing there: the door is the driver's
(``tests/endings_driver.py``), which deals the ground's deck as ``director.due``
deals it and answers the door card's beat.

NO SHORTCUT. This module never imports ``effects``: no flag, value or item is
written here, only cards answered and roads walked, so every clause a door
reads was written by a beat a player chose (spec §4.7: "no harness shortcut,
no direct effect"). The turn shape is ``run_turn``'s (v0.27.0 E1): a card is
answered and the hand's next deal follows in the same turn unless the card
carried a night; the next turn's action is the morning's, and the deal follows
it.

PATHS is §4.7 as data: ending id -> the ``(card, beat)`` writers of its
clauses, in the order the story deals them, answered over the ending's
profile (``BASES``: five ways of living ten days in the Garden, since the gates
are thresholds only a whole run's shape meets). ``MORNINGS`` holds each walk's
roads (``{day: place}``: from that morning on, one step a morning toward the
place; ``{day: intent}``: an overlay press that morning). ``UNEARNED`` holds
the walks of ``tests/test_finales.py``'s ``UNEARNED_DOORS``: the ending's door
with ONE clause's writer avoided, and ``UNWALKABLE`` the clauses no card-only
walk can leave alone unmet, each with its reason. Every walk was tried on seeds
1-20 and is pinned to one (``SEEDS``, ``Unearned.seed``).

Version: v0.1.0 [2026-11-30]
"""

from __future__ import annotations

from collections import deque
from typing import Any, Callable, Optional

from engine.game.state import GameState

__all__ = ["BACKSTOP", "BASES", "DOORS", "GROUNDS", "GROUND_DECKS", "MORNINGS", "PATHS", "SEEDS",
           "UNEARNED", "UNWALKABLE", "Walk", "ground_of", "play", "press", "road", "unearned", "walk_to"]

#: A walk never takes more turns than this: ten chapters of at most ~12 cards,
#: their mornings, and the road to a ground (or, for the backstop, two days of it).
MAX_TURNS = 600

#: Where each ending's door stands (spec §4.2). E4e's ground row is the Gate's.
GROUNDS: dict[str, str] = {
    "E1a": "gate_of_briars", "E1b": "gate_of_briars", "E1c": "gate_of_briars",
    "E1d": "gate_of_briars", "E6c": "gate_of_briars", "E6e": "gate_of_briars",
    "E2a": "heart_grove", "E2b": "heart_grove", "E2c": "heart_grove", "E3b": "heart_grove",
    "E5a": "heart_grove", "E5b": "heart_grove",
    "E3a": "guest_house", "E3c": "guest_house",
    "E4b": "briar_deep", "E5c": "briar_deep",
    "E6a": "winter_spindle", "E4c": "winter_spindle",
    "E6b": "mirror_pools",
    "E4a": "feasting_glade", "E4d": "feasting_glade",
    "E6d": "night_market",
    "E4e": "mirror_pools",
}

#: The grounds' decks, by place (a door dealt on the road is answered `not_yet`).
GROUND_DECKS = {"gate_of_briars": "the_gate_at_dawn", "heart_grove": "the_throne",
                "guest_house": "the_soft_hours", "briar_deep": "the_deep",
                "winter_spindle": "the_spindle", "mirror_pools": "the_pools",
                "feasting_glade": "the_glade", "night_market": "the_ledger"}


def ground_of(ending_id: str) -> str:
    return GROUNDS[ending_id]


# ---------------------------------------------------------------------------
# The roads
# ---------------------------------------------------------------------------


def road(start: str, goal: str) -> list[str]:
    """The fewest steps from ``start`` to ``goal`` on the story's graph (BFS, ties by name)."""
    from engine.game.locations import neighbours

    if start == goal:
        return []
    seen = {start: ""}
    queue = deque([start])
    while queue:
        here = queue.popleft()
        for there in sorted(neighbours(here)):
            if there in seen:
                continue
            seen[there] = here
            if there == goal:
                steps = [there]
                while seen[steps[-1]] != start:
                    steps.append(seen[steps[-1]])
                return list(reversed(steps))
            queue.append(there)
    raise AssertionError(f"no road from {start!r} to {goal!r}")


def _engine(state: GameState) -> Any:
    from engine.game.engine import GameEngine

    return GameEngine(state)


def _step(state: GameState, there: str) -> None:
    """One step of a road, through the travel intent a choice would declare."""
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import intents

    targets = {t for verb in intents.legal_intents(state) if verb.action == "travel"
               for t, _label in verb.options}
    assert there in targets, f"travel to {there!r} is not offered from {state.location_id!r}: {targets}"
    receipts = execute_intent({"action": "travel", "target": there}, _engine(state))
    assert receipts and receipts[0].get("success"), receipts
    assert state.location_id == there, (state.location_id, there)


def _toward(state: GameState, goal: str) -> None:
    steps = road(state.location_id, goal)
    if steps:
        _step(state, steps[0])


def press(state: GameState, intent: dict[str, str]) -> dict[str, Any]:
    """An overlay press (the contracts or the mirror), through ``execute_intent(..., overlay=True)``."""
    from engine.agents.tool_dispatcher import execute_intent
    from engine.game import threads

    intent = dict(intent)
    target = str(intent.get("target") or "")
    if target.startswith("template:"):
        # A thread named by its template (the newest live one, Plan decision 6): its id is a counter.
        template, _, rest = target[len("template:"):].partition("/")
        live = [t for t in threads.active(state) if t.get("template") == template]
        assert live, f"no live {template!r} thread to press {intent}"
        intent["target"] = f"{live[-1]['id']}/{rest}" if rest else str(live[-1]["id"])
    receipts = execute_intent(intent, _engine(state), overlay=True)
    assert receipts and receipts[0].get("success"), (intent, receipts)
    return receipts[0]


# ---------------------------------------------------------------------------
# The walk
# ---------------------------------------------------------------------------


def _answer(state: GameState, prefer: dict[str, str],
            answered: Optional[list[tuple[str, str]]] = None) -> dict[str, Any]:
    from engine.content import director

    card = director.current_card(state)
    assert card is not None
    offered = [row["id"] for row in director.options(state)]
    chosen = prefer.get(card.id, "")
    if chosen not in offered:
        chosen = offered[0]
    receipt = director.resolve(state, chosen=chosen)
    assert receipt.get("ok"), (card.id, chosen, receipt)
    if answered is not None:
        answered.append((card.id, chosen))
    return receipt


def _not_yet(state: GameState) -> None:
    """A door dealt on the road (not this walk's ground): walked past."""
    from engine.content import director

    while director.active(state):
        offered = [row["id"] for row in director.options(state)]
        assert "not_yet" in offered, (director.current_card(state).id, offered)
        assert director.resolve(state, chosen="not_yet").get("ok")


def play(
    state: GameState,
    prefer: dict[str, str],
    *,
    morning: Callable[[GameState, int], None],
    ground: str,
    linger_until_day: int = 0,
    presses: Optional[dict[str, dict[str, str]]] = None,
    stop_at: str = "",
    answered: Optional[list[tuple[str, str]]] = None,
) -> list[tuple[str, int]]:
    """
    Play a new game through the finale, then walk to ``ground`` and stop there.

    Args:
        prefer: card id -> the beat to answer it with, where offered.
        morning: called once on each morning a night left (``state``, the day);
            it may take one action (a step of a road).
        ground: the place to stand when the walk ends (its door left undealt).
        linger_until_day: walk between two places that are no ending's ground
            until this day before the last road (the backstop's walk).
        presses: card id -> an overlay intent pressed while that card is dealt,
            before it is answered (the mirror's `swear`, which a dealt card does
            not refuse).
        stop_at: a card id: return as soon as it is the card to answer, unanswered
            (for a test that looks at one card in play).

    Returns:
        ``(deck id, day)`` for every deal, in order.
    """
    from engine.content import director

    dealt: list[tuple[str, int]] = []

    def deal(*, allow: bool) -> None:
        for receipt in director.ensure_scene(state, deal=allow):
            dealt.append((str(receipt["args"]["deck_id"]), int(state.world_day)))

    pending = dict(presses or {})
    night = False
    deal(allow=True)
    for _ in range(MAX_TURNS):
        if director.active(state):
            card = director.current_card(state)
            if card is not None and card.id == stop_at:
                return dealt
            if card is not None and card.id in pending:
                press(state, pending.pop(card.id))
            receipt = _answer(state, prefer, answered)
            night = bool(receipt.get("night"))
            if (state.flags.get(f"{director.PLAYED_FLAG_PREFIX}day_09_finale")
                    and not director.active(state)):
                break       # the finale's last card: this turn's deal is the road's (or the driver's)
            deal(allow=not night)
            continue
        if state.flags.get(f"{director.PLAYED_FLAG_PREFIX}day_09_finale"):
            break
        # A morning: the player's own turn, then the deal follows it.
        morning(state, int(state.world_day))
        night = False
        deal(allow=True)
    else:
        raise AssertionError(f"the walk did not reach the finale in {MAX_TURNS} turns: {dealt[-5:]}")
    assert not pending, f"never dealt, so never pressed: {pending}"

    # After the finale: the road, a step a turn, any door met on the way walked past.
    if linger_until_day:
        here, there = "thorn_labyrinth", "root_crypts"
        for step in road(state.location_id, here):
            _step(state, step)
            deal(allow=True)
            _not_yet(state)
        while True:
            _step(state, there if state.location_id == here else here)
            if state.world_day >= linger_until_day:
                return dealt          # the turn's deal is the driver's: the backstop, here
            deal(allow=True)
            assert not director.active(state), dealt[-1]
    steps = road(state.location_id, ground)
    for index, step in enumerate(steps):
        _step(state, step)
        if index < len(steps) - 1:
            deal(allow=True)
            _not_yet(state)
    assert state.location_id == ground
    return dealt


class Walk:
    """A walk as a setup (``Callable[[GameState], None]``) with a readable name."""

    def __init__(self, name: str, prefer: dict[str, str], mornings: dict[int, Any], ground: str,
                 *, linger_until_day: int = 0,
                 presses: Optional[dict[str, dict[str, str]]] = None,
                 required: Optional[list[tuple[str, str]]] = None) -> None:
        self.__name__ = name
        self.prefer = dict(prefer)
        self.mornings = dict(mornings)
        self.ground = ground
        self.linger_until_day = linger_until_day
        self.presses = dict(presses or {})
        #: The (card, beat) answers the walk must have given: its ending's §4.7 writers.
        self.required = list(required or [])
        self.answered: list[tuple[str, str]] = []
        self.dealt: list[tuple[str, int]] = []

    def morning(self, state: GameState, day: int) -> None:
        """A place: from that morning on, a step a morning toward it. An intent: pressed that morning."""
        if isinstance(self.mornings.get(day), dict):
            press(state, self.mornings[day])
            return
        due = [place for first, place in sorted(self.mornings.items())
               if first <= day and isinstance(place, str)]
        if due:
            _toward(state, due[-1])

    def __call__(self, state: GameState) -> None:
        self.answered = []
        self.dealt = play(state, self.prefer, morning=self.morning, ground=self.ground,
                          linger_until_day=self.linger_until_day, presses=self.presses,
                          answered=self.answered)
        missing = [pair for pair in self.required if pair not in self.answered]
        assert not missing, f"{self.__name__}: its writers were never answered: {missing}"


# ---------------------------------------------------------------------------
# How a walk answers the cards: five ways of living in the Garden
# ---------------------------------------------------------------------------
#
# A card a profile does not name is answered with its first offered beat. Each
# profile is a whole hand of answers for ten days, because the gates are
# thresholds (autonomy 55, favour 70, knowledge 40, ...) that only a run's whole
# shape meets; PATHS below names, per ending, the §4.7 writers inside it.


def _with(base: dict[str, str], *more: dict[str, str], **beats: str) -> dict[str, str]:
    out = dict(base)
    for extra in more:
        out.update(extra)
    out.update(beats)
    return out


#: Keeps herself: refuses the gift cleanly, learns the law from Thornwake, earns
#: Sophia's respect at the feast (`sophia_respected_spine_d3`), and on day 7
#: hears her agree to talk about leaving. Autonomy and knowledge run to their caps.
KEEP: dict[str, str] = {
    "P1_threshold_slip": "turn_away_hard", "P3_sophia_appears": "ask_who_she_really_is",
    "P4_question_of_entry": "bargain_at_the_threshold", "P6_first_law_time": "touch_the_moth",
    "P7_guest_house_threshold": "thank_her_and_take_distance", "P8_night_zero": "night0_alone",
    "D1_01_waking": "watch_the_mortal_window", "D1_02_bloomkin_valet": "interrogate_the_bloomkin",
    "D1_03_wardrobe": "keep_mortal_clothes", "D1_04_court_audience": "approach_without_bowing",
    "D1_05_gift_of_soft_thorns": "refuse_cleanly_aftermath", "D1_07_afternoon_fork": "wander_the_labyrinth_edge",
    "D1_08_evening": "ask_for_a_lesson", "D1_09_night": "leave_it_in_the_bowl",
    "DX_wine_from_a_minor_lord": "refuse_with_law_shaped_words", "DX_memory_bee": "swat_it",
    "D2_02_sophia_releases_you": "leave_cold", "D2_03_choose_a_teacher": "seek_the_captain",
    "D2_05_law_practice": "name_the_thread_aloud", "D2_07_sophia_debrief": "none_of_your_business",
    "D2_08_night": "sleep_inside_the_circle", "DX_root_crypt_threshold": "stay_and_listen",
    "DX_singing_thorn_gift": "invoke_hospitality",
    "D3_01_morning_after": "write_the_laws_down", "D3_02_the_invitation": "negotiate_the_terms_of_the_seat",
    "D3_03_preparation": "set_a_boundary_she_honours", "D3_04_the_feast": "course_three_toast_to_doors",
    "D3_05_ashen_vale": "perform_neutrality", "D3_06_her_reaction": "she_respects_the_spine",
    "D3_07_the_night": "the_impossible_horticulture", "DX_the_gold_fruit": "eat_nothing",
    "D4_01_frost_on_roses": "touch_the_frost", "D4_02_sophia_morning": "tell_her_you_might_listen_again",
    "D4_03_the_day_branch": "seek_the_captain", "D4_05_the_honest_cold": "outcome_counter_for_equality",
    "D4_06_sophia_learns": "confess_and_ask_for_the_door", "D4_08_night": "chalk_sleep",
    "DX_court_trial": "testify_using_the_law", "DX_serve_at_the_throne": "overhear_the_previous_lover",
    "DX_labyrinth_edge_chase": "cut_out_with_chalk_or_law",
    "D5_00_entry_bias": "enter_declaring_chalk_or_iron", "D5_03_heart_trial_variants": "rose_cut_a_path_for_yourself",
    "D5_04_pressure_or_shortcut": "leave_the_seed", "D5_05_the_exit": "you_are_out",
    "D5_06_night_aftermath": "she_receives_the_self", "DX_lior_in_the_water": "refuse_the_upgrade",
    "DX_the_lovers_ring": "take_the_ring",
    "D6_01_descent": "hesitate_at_the_top", "D6_02_sap_gallery": "examine_three_plaques",
    "D6_03_elias": "how_do_i_leave", "D6_04_relic_choice": "take_the_pressed_letter",
    "D6_05_mother_briar": "i_belong_to_myself", "D6_06_the_three_hungers": "feed_her_fear",
    "D6_07_sophia_at_the_stairs": "i_will_not_become_elias", "D6_08_night": "refuse_honeyed_night",
    "D7_01_waking_by_compass": "omen_refuse_honeyed", "D7_04_faction_triage": "seek_the_law",
    "D7_05_resource_moment": "keep_everything_in_your_pocket", "D7_06_sophia_private": "terms_will_discuss_leave",
    "D7_07_night": "seal_with_the_law", "DX_mara_speaks": "refuse_her", "DX_use_the_mortalslip": "keep_it_unspent",
    "DX_night_market_ledger": "read_the_ledger_and_leave",
    "D8_01_summons": "go_to_the_pools", "D8_02_payment": "pay_a_memory",
    "D8_03_mirror_of_endings": "inspect_without_swearing", "D8_04_false_self": "walk_through_without_touching",
    "D8_05_war_table": "rehearse_the_law", "D8_07_night_before": "the_mirror_dream",
    "F0_dawn": "refuse_the_salt_sleep", "F1_approach_vector": "go_to_the_gate", "DX_look_back_at_the_gate": "keep_walking",
}

#: Stands level with her: a costly gift (a live bargain), the peer attempt in the
#: labyrinth (`L3`), love and a door at the stairs, the equal path on day 7.
EQUAL = _with(KEEP, {
    "P3_sophia_appears": "hold_her_gaze_in_silence", "P4_question_of_entry": "enter_as_guest",
    "P6_first_law_time": "price_her_correctly", "P7_guest_house_threshold": "ask_her_to_stay",
    "D1_02_bloomkin_valet": "comply_gracefully", "D1_03_wardrobe": "wear_the_living_silk",
    "D1_05_gift_of_soft_thorns": "extract_a_costly_gift", "D1_08_evening": "invite_intimacy",
    "D2_02_sophia_releases_you": "affectionate_goodbye", "D2_07_sophia_debrief": "full_honesty", "D2_08_night": "she_arrives",
    "D3_02_the_invitation": "accept_the_seat", "D3_03_preparation": "set_a_boundary_she_honours",
    "D3_04_the_feast": "course_two_dance_with_her", "D3_05_ashen_vale": "side_with_her_publicly",
    "D3_06_her_reaction": "loyal_claim", "D3_07_the_night": "the_soft_peak",
    "D4_02_sophia_morning": "reassure_her", "D4_06_sophia_learns": "confess_and_still_choose_her", "D4_08_night": "repair_with_her",
    "D5_03_heart_trial_variants": "rose_cut_a_path_for_yourself", "D5_06_night_aftermath": "she_receives_the_peer_attempt",
    "D6_07_sophia_at_the_stairs": "i_want_you_and_a_door", "D6_08_night": "love_and_door_night",
    "D7_01_waking_by_compass": "omen_love_and_door", "D7_04_faction_triage": "stand_with_her_in_court",
    "D7_06_sophia_private": "terms_offers_equal_path", "D7_07_night": "seal_with_her",
    "D8_03_mirror_of_endings": "she_is_at_the_edge_of_the_pool", "D8_05_war_table": "draft_terms_with_her",
    "D8_07_night_before": "the_partnership_night",
    "F1_approach_vector": "go_to_the_throne", "F2_climax_collision": "the_court_rules_on_dual_standing",
})

#: Kept: claimed at the threshold, the gift worn, every night spent with her,
#: devotion at the stairs, the thrall talk on day 7 and the consent on day 8.
KEPT = _with(EQUAL, {
    "P1_threshold_slip": "follow_the_scent", "P4_question_of_entry": "enter_as_claimed",
    "D1_04_court_audience": "kneel_unasked", "D1_05_gift_of_soft_thorns": "accept_the_gift",
    "D1_07_afternoon_fork": "walk_with_her_privately", "D1_09_night": "eat_the_black_fruit",
    "D3_03_preparation": "be_still_for_her_hands", "D3_07_the_night": "give_her_the_night_to_spend",
    "D4_02_sophia_morning": "stay_where_she_can_see_you", "D5_03_heart_trial_variants": "rose_kneel_at_the_heart",
    "D5_06_night_aftermath": "ask_to_be_kept_tonight", "D6_07_sophia_at_the_stairs": "more_than_before",
    "D6_08_night": "devotion_night_ask_for_the_words", "D7_01_waking_by_compass": "omen_devotion",
    "D7_04_faction_triage": "stand_with_her_in_court", "D7_06_sophia_private": "terms_demands_thrall_talk",
    "D7_07_night": "seal_yourself_to_her", "D8_04_false_self": "kiss_the_false_self",
    "D8_05_war_table": "the_almost_thrall_conversation", "D8_07_night_before": "the_surrender_night",
    "F1_approach_vector": "go_to_the_soft_hours", "F2_climax_collision": "the_mortal_world_interrupts",
})

#: Kept in front of the court: condemnation at the stairs, the public leverage on
#: day 8, the consent asked for on the last night.
SHOWN = _with(KEPT, {
    "D6_07_sophia_at_the_stairs": "you_made_a_museum_of_love", "D6_08_night": "condemn_night",
    "D7_01_waking_by_compass": "omen_condemn", "D8_05_war_table": "plan_public_leverage",
    "D8_07_night_before": "the_asking_night", "F1_approach_vector": "go_to_the_throne",
})

#: Listens to winter: the Vale heard out at the feast, his passport taken.
WINTER = _with(KEEP, {
    "D1_07_afternoon_fork": "the_edge_of_the_feast", "D2_08_night": "sleep_unwarded",
    "D3_05_ashen_vale": "hear_him_out", "D3_06_her_reaction": "refuse_to_repeat_it",
    "D4_03_the_day_branch": "remain_at_court", "D4_05_the_honest_cold": "outcome_take_the_passport",
    "D7_04_faction_triage": "answer_the_vale", "D7_07_night": "seal_with_winter",
    "D8_05_war_table": "collect_on_winter", "F1_approach_vector": "go_north_to_the_spindle",
})

#: Lets winter in without owing it: the pressure built, no passport, and the
#: field given to the Vale on the last morning.
WINTER_KILL = _with(WINTER, {
    "D3_04_the_feast": "course_two_dance_with_a_stranger", "D4_05_the_honest_cold": "price_one_unnamed_service",
    "D7_04_faction_triage": "seek_the_law", "F2b_declarations": "winter_takes_the_field",
})

#: Feeds the roots: the feast refused, the Seat wanted aloud, the deal struck
#: with what is under her.
ROOTS_BEATS: dict[str, str] = {
    "D1_07_afternoon_fork": "wander_the_labyrinth_edge", "DX_root_crypt_threshold": "the_heartbeat_in_the_wall",
    "D3_02_the_invitation": "refuse_the_feast", "DX_serve_at_the_throne": "overhear_the_politics",
    "D6_01_descent": "descend_declaring_iron_or_chalk", "D6_05_mother_briar": "i_want_the_seat",
    "D6_06_the_three_hungers": "feed_her_ambition", "D6_07_sophia_at_the_stairs": "i_made_a_deal_with_what_is_under_you",
    "D6_08_night": "briar_touched_night", "D7_01_waking_by_compass": "omen_briar_touched",
    "D7_02_court_emergency": "crisis_beta_root_bleed", "D7_04_faction_triage": "face_the_root_signs",
    "D7_05_resource_moment": "draw_the_iron", "D8_05_war_table": "rehearse_the_law",
    "F1_approach_vector": "go_down_to_the_deep", "F2_climax_collision": "the_roots_interrupt_the_court",
}
ROOTS = _with(KEEP, ROOTS_BEATS)

#: Defies her in public, condemns her at the stairs, and sits at her table.
FEAST = _with(KEEP, {
    "D3_05_ashen_vale": "insult_her", "D6_07_sophia_at_the_stairs": "you_made_a_museum_of_love",
    "D6_08_night": "condemn_night", "D7_01_waking_by_compass": "omen_condemn",
    "D8_05_war_table": "plan_public_leverage", "F1_approach_vector": "go_to_the_glade",
    "F2b_declarations": "the_table_is_set_for_you",
})

#: Learns at the water: Lior for a teacher, the better self kissed.
LEGION = _with(KEEP, {
    "D2_03_choose_a_teacher": "seek_the_mirrors", "D8_04_false_self": "kiss_the_false_self",
    "F1_approach_vector": "go_to_the_pools",
})

#: Learns as little as a run can: every beat that teaches is passed over.
LEARN_LITTLE = _with(KEEP, {
    "P1_threshold_slip": "turn_away_hard", "P3_sophia_appears": "say_you_are_leaving",
    "P4_question_of_entry": "refuse_entry", "P6_first_law_time": "ask_to_be_sent_back",
    "P7_guest_house_threshold": "thank_her_and_take_distance", "P8_night_zero": "night0_alone",
    "D1_01_waking": "close_the_curtain", "D1_02_bloomkin_valet": "be_rude_to_it", "D1_03_wardrobe": "keep_mortal_clothes",
    "D1_04_court_audience": "approach_without_bowing", "D1_05_gift_of_soft_thorns": "refuse_cleanly",
    "D1_07_afternoon_fork": "rest_at_the_guest_house", "D1_08_evening": "seek_solitude", "D1_09_night": "leave_it_in_the_bowl",
    "DX_wine_from_a_minor_lord": "refuse_and_fumble_the_law", "DX_memory_bee": "swat_it",
    "D2_02_sophia_releases_you": "leave_cold", "D2_03_choose_a_teacher": "seek_the_captain",
    "D2_05_law_practice": "refuse_the_wine", "D2_07_sophia_debrief": "none_of_your_business",
    "D2_08_night": "sleep_inside_the_circle", "DX_root_crypt_threshold": "flee_the_stairs",
    "DX_singing_thorn_gift": "take_the_thorn",
    "D3_01_morning_after": "walk_and_clear_your_head", "D3_02_the_invitation": "accept_the_seat",
    "D3_03_preparation": "modify_it", "D3_04_the_feast": "course_three_toast_with_her",
    "D3_05_ashen_vale": "insult_her", "D3_06_her_reaction": "she_respects_the_spine",
    "D3_07_the_night": "not_tonight_mark", "DX_the_gold_fruit": "eat_nothing",
    "D4_01_frost_on_roses": "call_for_her", "D4_02_sophia_morning": "tell_her_you_might_listen_again",
    "D4_03_the_day_branch": "rest_instead", "D4_05_the_honest_cold": "outcome_walk_away",
    "D4_06_sophia_learns": "the_labyrinth_is_assigned", "D4_08_night": "chalk_sleep",
    "DX_court_trial": "say_nothing", "DX_serve_at_the_throne": "overhear_the_previous_lover",
    "DX_labyrinth_edge_chase": "follow_the_rose_scent",
    "D5_00_entry_bias": "enter_with_her_token", "D5_03_heart_trial_variants": "rose_cut_a_path_for_yourself",
    "D5_04_pressure_or_shortcut": "leave_the_seed", "D5_05_the_exit": "the_dead_took_something",
    "D5_06_night_aftermath": "nobody_is_waiting", "DX_lior_in_the_water": "refuse_the_upgrade",
    "DX_the_lovers_ring": "apologise_to_the_dead_instead",
    "D6_01_descent": "hesitate_at_the_top", "D6_02_sap_gallery": "refuse_to_look", "D6_03_elias": "i_will_free_you",
    "D6_04_relic_choice": "take_nothing", "D6_05_mother_briar": "i_belong_to_myself",
    "D6_06_the_three_hungers": "feed_her_desire", "D6_07_sophia_at_the_stairs": "i_will_not_become_elias",
    "D6_08_night": "refuse_honeyed_night", "D7_01_waking_by_compass": "omen_winter",
    "D7_02_court_emergency": "crisis_gamma_mortal_leak", "D7_04_faction_triage": "seek_lior",
    "D7_05_resource_moment": "keep_everything_in_your_pocket", "D7_06_sophia_private": "terms_will_discuss_leave",
    "D7_07_night": "seal_with_nobody", "DX_mara_speaks": "agree_to_it", "DX_night_market_ledger": "pay_the_stall_in_days",
    "DX_use_the_mortalslip": "keep_it_unspent",
    "D8_01_summons": "refuse_the_summons", "D8_02_payment": "pay_in_blood",
    "D8_03_mirror_of_endings": "she_is_at_the_edge_of_the_pool", "D8_04_false_self": "shatter_it_with_the_knife",
    "D8_05_war_table": "collect_on_winter", "D8_07_night_before": "the_cold_night",
    "F0_dawn": "refuse_the_salt_sleep", "F1_approach_vector": "go_to_the_gate",
    "F2_climax_collision": "the_mortal_world_interrupts", "F2b_declarations": "winter_takes_the_field",
    "DX_look_back_at_the_gate": "keep_walking",
})


# ---------------------------------------------------------------------------
# §4.7 as data: each ending's walk
# ---------------------------------------------------------------------------

#: ending id -> the profile its walk answers the rest of the hand with.
BASES: dict[str, dict[str, str]] = {
    "E1a": KEEP, "E1b": KEEP, "E1c": KEEP, "E1d": KEEP, "E6c": KEEP, "E6d": KEEP, "E6e": KEEP, "E4e": KEEP,
    "E5a": KEEP, "E5b": KEEP, "E2a": EQUAL, "E2b": EQUAL, "E2c": EQUAL, "E4a": EQUAL,
    "E3a": KEPT, "E3c": KEPT, "E3b": SHOWN, "E6a": WINTER, "E4c": WINTER_KILL,
    "E4b": ROOTS, "E5c": ROOTS, "E4d": FEAST, "E6b": LEGION,
}

#: ending id -> its clauses' writers (§4.7), in the order the story deals them.
#: A walk answers these over its BASES profile (most already are its profile's own).
PATHS: dict[str, list[tuple[str, str]]] = {
    "E1a": [("D3_06_her_reaction", "she_respects_the_spine"), ("D7_04_faction_triage", "seek_the_law"),
            ("D7_06_sophia_private", "terms_will_discuss_leave")],
    "E1b": [("D1_05_gift_of_soft_thorns", "extract_a_costly_gift"), ("D7_04_faction_triage", "seek_the_law")],
    "E1c": [("D1_07_afternoon_fork", "wander_the_labyrinth_edge"), ("D7_04_faction_triage", "seek_the_law"),
            ("D7_06_sophia_private", "terms_demands_war_ally")],
    "E1d": [("D7_04_faction_triage", "seek_the_law"), ("F5_epilogue_dual", "resolve")],
    "E6c": [("D2_03_choose_a_teacher", "seek_the_captain"), ("D2_T_thornwake", "resolve"),
            ("D7_04_faction_triage", "swear_to_the_seat_not_the_woman")],
    "E6d": [("V1_the_ledger", "buy_on_credit")],
    "E6e": [("D1_01_waking", "watch_the_mortal_window"), ("D1_05_gift_of_soft_thorns", "refuse_cleanly_aftermath"),
            ("V2_her_letter", "agree_to_it")],
    "E4e": [],
    "E5a": [("D6_05_mother_briar", "i_want_the_seat"), ("D7_04_faction_triage", "face_the_root_signs"),
            ("F1_approach_vector", "go_to_the_throne"), ("F2b_declarations", "declare_mercy_for_her")],
    "E5b": [("D6_05_mother_briar", "i_want_the_seat"), ("D7_04_faction_triage", "face_the_root_signs"),
            ("F1_approach_vector", "go_to_the_throne"), ("F2b_declarations", "declare_her_removal")],
    "E2a": [("D3_03_preparation", "set_a_boundary_she_honours"), ("L3_heart_trial", "resolve"),
            ("D5_06_night_aftermath", "she_receives_the_peer_attempt"), ("D7_04_faction_triage", "stand_with_her_in_court")],
    "E2b": [("D7_04_faction_triage", "stand_with_her_in_court"), ("F2b_declarations", "declare_the_seat_abandoned")],
    "E2c": [("L3_heart_trial", "resolve"), ("F2_climax_collision", "the_court_rules_on_dual_standing")],
    "E4a": [("D4_06_sophia_learns", "confess_and_still_choose_her"), ("F1_approach_vector", "go_to_the_glade")],
    "E3a": [("D7_06_sophia_private", "terms_demands_thrall_talk"), ("D8_05_war_table", "the_almost_thrall_conversation")],
    "E3c": [("D7_06_sophia_private", "terms_demands_thrall_talk"), ("D8_05_war_table", "the_almost_thrall_conversation")],
    "E3b": [("D7_06_sophia_private", "terms_demands_thrall_talk"), ("D8_05_war_table", "plan_public_leverage"),
            ("D8_07_night_before", "the_asking_night")],
    "E6a": [("D3_05_ashen_vale", "hear_him_out"), ("D4_05_the_honest_cold", "outcome_take_the_passport")],
    "E4c": [("D7_02_court_emergency", "crisis_alpha_winter_at_the_gate"), ("F2b_declarations", "winter_takes_the_field")],
    "E4b": [("D3_02_the_invitation", "refuse_the_feast"), ("D6_06_the_three_hungers", "feed_her_ambition"),
            ("D7_04_faction_triage", "face_the_root_signs"), ("F2_climax_collision", "the_roots_interrupt_the_court")],
    "E5c": [("D6_05_mother_briar", "i_want_the_seat"), ("D7_04_faction_triage", "face_the_root_signs"),
            ("F1_approach_vector", "go_down_to_the_deep")],
    "E4d": [("D3_05_ashen_vale", "insult_her"), ("F2b_declarations", "the_table_is_set_for_you")],
    "E6b": [("D2_03_choose_a_teacher", "seek_the_mirrors"), ("D8_04_false_self", "kiss_the_false_self")],
}

#: ending id -> its roads (a visit's place, walked to a step a morning).
MORNINGS: dict[str, dict[int, Any]] = {
    "E6d": {2: "night_market"},    # the Night Market's ledger (the_night_market, V1)
    "E6e": {2: "aviary_unsent"},   # Mara at the Aviary from day 5 (the_aviary, V2)
}

#: ending id -> the seed its walk is pinned to (every walk was tried on seeds 1-20, T9).
SEEDS: dict[str, int] = {ending: 1 for ending in GROUNDS}

#: ending id -> its door: (the ground's deck, its card, the ending's beat) (spec §4.2).
DOORS: dict[str, tuple[str, str, str]] = {
    "E1a": ("the_gate_at_dawn", "G1_the_arch", "tender_release"),
    "E1b": ("the_gate_at_dawn", "G1_the_arch", "bargained_exit"),
    "E1c": ("the_gate_at_dawn", "G1_the_arch", "stolen_exit"),
    "E1d": ("the_gate_at_dawn", "G1_the_arch", "hollow_victory"),
    "E6c": ("the_gate_at_dawn", "G1_the_arch", "the_squires_oath"),
    "E6e": ("the_gate_at_dawn", "G1_the_arch", "marras_hand"),
    "E2a": ("the_throne", "T1_the_seat", "coronation"),
    "E2b": ("the_throne", "T1_the_seat", "wanderers"),
    "E2c": ("the_throne", "T1_the_seat", "bittersweet"),
    "E3b": ("the_throne", "T1_the_seat", "display"),
    "E5a": ("the_throne", "T1_the_seat", "rule_beside_her"),
    "E5b": ("the_throne", "T1_the_seat", "rule_alone"),
    "E3a": ("the_soft_hours", "S1_the_soft_hours", "soft_paradise"),
    "E3c": ("the_soft_hours", "S1_the_soft_hours", "dreaming"),
    "E4b": ("the_deep", "R1_the_roots", "rooted"),
    "E5c": ("the_deep", "R1_the_roots", "the_gardens_mouth"),
    "E6a": ("the_spindle", "W1_the_held_moths", "winter_consort"),
    "E4c": ("the_spindle", "W1_the_held_moths", "winter_kill"),
    "E6b": ("the_pools", "M1_the_black_water", "the_mirrored_legion"),
    "E4a": ("the_glade", "B1_the_long_table", "grief_feast"),
    "E4d": ("the_glade", "B1_the_long_table", "the_feast_table"),
    "E6d": ("the_ledger", "L1_the_counter", "true_debt"),
    # The fail-forward at a ground where nothing of that ground is open (the Pools, Lior's
    # legion unearned); its other door is the backstop (BACKSTOP).
    "E4e": ("the_pools", "M1_the_black_water", "let_it_have_you"),
}
#: The backstop's door (spec §4.5): a required sequence card, dealt from day 12.
BACKSTOP = ("the_garden_keeps_you", "K1_the_garden_keeps_you", "")

#: The backstop's walk: past every door, from the finale to day 12, never at a ground.
BACKSTOP_DAY = 12


def walk_to(ending_id: str, *, linger_until_day: int = 0) -> Walk:
    """The card-only setup that earns ``ending_id`` and stands at its ground (or, lingering, nowhere)."""
    prefer = _with(BASES[ending_id], dict(PATHS[ending_id]))
    name = f"walk_to_{ending_id}" + ("_and_past_every_door" if linger_until_day else "")
    return Walk(name, prefer, MORNINGS.get(ending_id, {}), ground_of(ending_id),
                linger_until_day=linger_until_day, required=PATHS[ending_id])


# ---------------------------------------------------------------------------
# The unearned walks: one clause's writer avoided (tests/test_finales.py UNEARNED_DOORS)
# ---------------------------------------------------------------------------

_SEAT = {"D6_05_mother_briar": "i_want_the_seat", "D7_04_faction_triage": "face_the_root_signs",
         "F1_approach_vector": "go_to_the_throne"}
#: No way out: no word from her, no law learned, no Thornwake to teach one.
_NO_WAY = {"D7_06_sophia_private": "terms_demands_war_ally", "D7_04_faction_triage": "stand_with_her_in_court",
           "D2_03_choose_a_teacher": "seek_the_mirrors", "D7_07_night": "seal_with_nobody",
           "D8_05_war_table": "draft_terms_with_her"}
#: Her word kept, then herself given up a little at a time, so the Gate finds her short.
_SPENT = _with(KEEP, {
    "D4_02_sophia_morning": "stay_where_she_can_see_you", "D4_08_night": "exiled_to_the_room",
    "D5_00_entry_bias": "enter_empty_handed", "D5_03_heart_trial_variants": "rose_kneel_at_the_heart",
    "D5_04_pressure_or_shortcut": "the_seed_in_the_soil", "D5_06_night_aftermath": "ask_to_be_kept_tonight",
    "D6_01_descent": "descend_eagerly", "D6_05_mother_briar": "i_want_a_door_home",
    "D6_07_sophia_at_the_stairs": "more_than_before", "D6_08_night": "devotion_night_ask_for_the_words",
    "D7_04_faction_triage": "stand_with_her_in_court", "D7_05_resource_moment": "burn_the_petal_to_summon_her",
    "D7_07_night": "seal_with_her", "DX_mara_speaks": "hear_her_plan",
    "D8_03_mirror_of_endings": "she_is_at_the_edge_of_the_pool", "D8_04_false_self": "kiss_the_false_self",
    "D8_05_war_table": "draft_terms_with_her", "D8_07_night_before": "the_quiet_night", "F0_dawn": "burn_the_passport",
    "F1_approach_vector": "go_to_the_throne", "F2_climax_collision": "the_vale_claims_his_debt",
    "DX_look_back_at_the_gate": "look_back",
})
_KEPT_AT_THE_GATE = _with(KEPT, D7_04_faction_triage="seek_the_law", F1_approach_vector="go_to_the_gate")
#: Kept, but with the iron pin taken on the first afternoon.
_KEPT_WITH_IRON = _with(_KEPT_AT_THE_GATE, {k: KEEP[k] for k in (
    "P1_threshold_slip", "P3_sophia_appears", "P4_question_of_entry", "P6_first_law_time",
    "P7_guest_house_threshold", "P8_night_zero", "D1_04_court_audience", "D1_05_gift_of_soft_thorns",
    "D1_07_afternoon_fork", "D1_09_night")})
_BRIAR_WRITERS = ("D1_07_afternoon_fork", "DX_root_crypt_threshold", "D3_02_the_invitation", "D6_01_descent",
                  "D6_05_mother_briar", "D6_06_the_three_hungers", "D6_07_sophia_at_the_stairs", "D6_08_night",
                  "D7_01_waking_by_compass", "D7_02_court_emergency", "D7_04_faction_triage",
                  "D7_05_resource_moment", "DX_serve_at_the_throne")
#: Close to her, but never the peer attempt and never an equal's word.
_FOND = _with(KEEP, {
    "D1_08_evening": "invite_intimacy", "D2_07_sophia_debrief": "full_honesty",
    "D3_04_the_feast": "course_two_dance_with_her", "D3_07_the_night": "the_soft_peak",
    "D4_02_sophia_morning": "reassure_her", "D4_06_sophia_learns": "confess_and_still_choose_her",
    "D4_08_night": "repair_with_her", "D5_06_night_aftermath": "she_receives_the_peer_attempt",
    "D6_07_sophia_at_the_stairs": "you_made_a_museum_of_love", "D6_08_night": "condemn_night",
    "D7_01_waking_by_compass": "omen_condemn", "D7_06_sophia_private": "terms_silent_war",
    "D7_07_night": "seal_with_nobody", "D8_02_payment": "pay_with_a_secret_about_her",
    "F1_approach_vector": "go_to_the_gate", "F2_climax_collision": "the_court_rules_on_dual_standing",
})
#: Kept by her, with the favour she gave taken back on the way.
_KEPT_COOLED = _with(KEPT, {
    "D6_05_mother_briar": "i_want_the_seat", "D6_07_sophia_at_the_stairs": "you_made_a_museum_of_love",
    "D6_08_night": "condemn_night", "D7_01_waking_by_compass": "omen_condemn",
    "D7_04_faction_triage": "answer_the_vale", "D7_07_night": "the_mirror_dream",
    "D8_02_payment": "pay_with_a_secret_about_her", "D8_03_mirror_of_endings": "inspect_without_swearing",
    "D8_07_night_before": "the_cold_night", "F2b_declarations": "declare_her_removal",
})
#: Devoted, kept from the start of day 4, never quite gone.
_DEVOTED = _with(EQUAL, {
    "D4_02_sophia_morning": "stay_where_she_can_see_you", "D5_03_heart_trial_variants": "rose_kneel_at_the_heart",
    "D5_06_night_aftermath": "ask_to_be_kept_tonight", "D6_07_sophia_at_the_stairs": "more_than_before",
    "D6_08_night": "devotion_night_ask_for_the_words", "D7_01_waking_by_compass": "omen_devotion",
    "D7_04_faction_triage": "seek_the_law", "D7_06_sophia_private": "terms_demands_war_ally",
    "D7_07_night": "seal_with_her", "D8_04_false_self": "kiss_the_false_self",
    "D8_05_war_table": "the_almost_thrall_conversation", "D8_07_night_before": "the_quiet_night",
    "F0_dawn": "refuse_the_salt_sleep", "F1_approach_vector": "go_to_the_soft_hours",
    "F2_climax_collision": "the_mortal_world_interrupts", "DX_look_back_at_the_gate": "keep_walking",
})
#: Devoted with little heat: favour earned by service and honesty, not by nights.
_COOL_DEVOTION = _with(KEEP, {
    "P4_question_of_entry": "enter_as_guest", "P6_first_law_time": "ask_why_tell_me",
    "P7_guest_house_threshold": "ask_about_the_black_fruit", "D1_02_bloomkin_valet": "comply_gracefully",
    "D1_04_court_audience": "approach_and_bow", "D1_05_gift_of_soft_thorns": "accept_the_gift",
    "D1_07_afternoon_fork": "rest_at_the_guest_house", "D1_09_night": "eat_the_black_fruit",
    "D2_02_sophia_releases_you": "she_let_you_go", "D2_07_sophia_debrief": "full_honesty", "D2_08_night": "send_for_her",
    "D3_01_morning_after": "walk_and_clear_your_head", "D3_02_the_invitation": "accept_the_seat",
    "D3_04_the_feast": "course_three_toast_with_her", "D3_05_ashen_vale": "side_with_her_publicly",
    "D3_06_her_reaction": "loyal_claim", "D3_07_the_night": "not_tonight",
    "D4_02_sophia_morning": "stay_where_she_can_see_you", "D4_03_the_day_branch": "remain_at_court",
    "D4_06_sophia_learns": "confess_and_still_choose_her", "D4_08_night": "exiled_to_the_room",
    "D5_03_heart_trial_variants": "rose_kneel_at_the_heart", "D5_06_night_aftermath": "she_receives_devotion",
    "D6_02_sap_gallery": "examine_three_plaques", "D6_03_elias": "did_she_love_you",
    "D6_06_the_three_hungers": "feed_her_fear", "D6_07_sophia_at_the_stairs": "more_than_before",
    "D6_08_night": "refuse_honeyed_night", "D7_01_waking_by_compass": "omen_devotion",
    "D7_04_faction_triage": "stand_with_her_in_court", "D7_06_sophia_private": "terms_demands_war_ally",
    "D7_07_night": "the_mirror_dream", "D8_03_mirror_of_endings": "she_is_at_the_edge_of_the_pool",
    "D8_05_war_table": "the_almost_thrall_conversation", "D8_07_night_before": "the_cold_night",
    "F0_dawn": "burn_the_passport", "F1_approach_vector": "go_to_the_soft_hours",
    "F2_climax_collision": "the_mortal_world_interrupts", "DX_look_back_at_the_gate": "look_back",
})
_PUBLIC = {"D6_07_sophia_at_the_stairs": "you_made_a_museum_of_love", "D6_08_night": "condemn_night",
           "D7_01_waking_by_compass": "omen_condemn", "D7_06_sophia_private": "terms_demands_thrall_talk",
           "D8_05_war_table": "plan_public_leverage", "D8_07_night_before": "the_asking_night"}
#: Her word on day 7, devoted at the stairs, then the oath home sworn at the water
#: and given up in the same night (the mirror's `swear` pressed while D8_04 is dealt).
_SWORN_THEN_KEPT = _with(_SPENT, {
    "D1_08_evening": "invite_intimacy", "D3_07_the_night": "the_soft_peak",
    "D5_06_night_aftermath": "she_receives_devotion", "D6_05_mother_briar": "i_want_a_door_home",
    "D6_08_night": "devotion_night", "D7_05_resource_moment": "keep_everything_in_your_pocket",
    "D8_05_war_table": "the_almost_thrall_conversation", "D8_07_night_before": "the_asking_night",
    "F1_approach_vector": "go_to_the_soft_hours",
})
SWEAR_HOME = {"D8_04_false_self": {"action": "swear", "target": "E1a"}}


class Unearned:
    """One UNEARNED_DOORS walk: its answers, its roads and presses, its seed."""

    def __init__(self, prefer: dict[str, str], *, seed: int = 1, mornings: Optional[dict[int, Any]] = None,
                 presses: Optional[dict[str, dict[str, str]]] = None) -> None:
        self.prefer, self.seed = prefer, seed
        self.mornings, self.presses = dict(mornings or {}), dict(presses or {})


#: (ending id, clause id) -> the walk that leaves that clause, and only it, unmet at
#: the ending's door. Each was tried on seeds 1-20 (T9) and pinned to the first that holds.
UNEARNED: dict[tuple[str, str], Unearned] = {
    ("E1a", "e1_autonomy"): Unearned(_SPENT),
    ("E1a", "e1a_her_word"): Unearned(_with(KEEP, D7_06_sophia_private="terms_demands_war_ally")),
    ("E1a", "e1a_not_while_eaten"): Unearned(_with(KEEP, {k: v for k, v in ROOTS_BEATS.items() if k not in (
        "D6_07_sophia_at_the_stairs", "D6_08_night", "D7_01_waking_by_compass")}, F1_approach_vector="go_to_the_gate")),
    ("E1b", "e1_autonomy"): Unearned(_KEPT_AT_THE_GATE),
    ("E1b", "e1_a_way_out"): Unearned(_with(KEEP, _NO_WAY, D1_05_gift_of_soft_thorns="extract_a_costly_gift")),
    ("E1b", "e1b_a_price"): Unearned(KEEP),
    ("E1c", "e1_autonomy"): Unearned(_KEPT_WITH_IRON),
    ("E1c", "e1_a_way_out"): Unearned(_with(KEEP, _NO_WAY)),
    ("E1c", "e1c_iron"): Unearned(_with(KEEP, D7_06_sophia_private="terms_demands_war_ally",
                                        D1_07_afternoon_fork="rest_at_the_guest_house")),
    ("E1c", "e1c_not_consenting"): Unearned(KEEP),
    ("E1d", "e1_autonomy"): Unearned(_KEPT_AT_THE_GATE),
    ("E1d", "e1_a_way_out"): Unearned(_with(KEEP, _NO_WAY)),
    ("E6c", "e6c_the_offer"): Unearned(KEEP),
    ("E6e", "e6e_mara"): Unearned(KEEP),
    ("E6d", "e6d_ledger"): Unearned(KEEP),
    ("E4a", "e4a_her_fondness"): Unearned(_with(KEEP, F1_approach_vector="go_to_the_glade")),
    ("E6b", "e6b_lior"): Unearned(_with(KEEP, D8_04_false_self="kiss_the_false_self")),
    ("E6b", "e6b_false_self"): Unearned(_with(LEGION, D8_04_false_self="walk_through_without_touching")),
    ("E6a", "e6a_route"): Unearned(_with(WINTER, D3_05_ashen_vale="perform_neutrality",
                                         D3_06_her_reaction="hold_the_neutral_line")),
    # The winter debt cut with the law on the sixth morning (the contracts overlay), the passport burned at dawn.
    ("E6a", "e6a_price"): Unearned(_with(WINTER, F0_dawn="burn_the_passport"),
                                   mornings={6: {"action": "cut", "target": "template:ashen_service_owed/law"}}),
    ("E4c", "e4c_winter_won"): Unearned(_with(WINTER_KILL, F2b_declarations="declare_the_seat_abandoned")),
    ("E4d", "e4d_the_table_set"): Unearned(_with(FEAST, F2b_declarations="declare_the_seat_abandoned")),
    ("E4b", "e4b_the_roots_full"): Unearned(_with(ROOTS, {k: KEEP[k] for k in _BRIAR_WRITERS if k in KEEP},
                                                  F1_approach_vector="go_to_the_gate",
                                                  F2_climax_collision="the_vale_claims_his_debt",
                                                  D3_02_the_invitation="negotiate_the_terms_of_the_seat",
                                                  D7_02_court_emergency="crisis_gamma_mortal_leak",
                                                  D6_01_descent="hesitate_at_the_top",
                                                  DX_serve_at_the_throne="overhear_the_previous_lover")),
    ("E5a", "e5a_mercy_declared"): Unearned(_with(KEEP, _SEAT, F2b_declarations="declare_her_removal")),
    ("E5b", "e5b_removal_declared"): Unearned(_with(KEEP, _SEAT, F2b_declarations="declare_mercy_for_her")),
    ("E5a", "e5_key"): Unearned(_with(KEEP, _SEAT, D7_04_faction_triage="seek_the_law",
                                      F2b_declarations="declare_mercy_for_her")),
    ("E5b", "e5_key"): Unearned(_with(KEEP, _SEAT, D7_04_faction_triage="seek_the_law",
                                      F2b_declarations="declare_her_removal")),
    ("E5a", "e5_autonomy"): Unearned(_with(KEPT, _SEAT, F2b_declarations="declare_mercy_for_her")),
    ("E5b", "e5_autonomy"): Unearned(_with(KEPT, _SEAT, F2b_declarations="declare_her_removal")),
    ("E5a", "e5_knowledge"): Unearned(_with(LEARN_LITTLE, _SEAT, F2b_declarations="declare_mercy_for_her"), seed=4),
    ("E5b", "e5_knowledge"): Unearned(_with(LEARN_LITTLE, _SEAT, F2b_declarations="declare_her_removal"), seed=4),
    ("E5c", "e5_knowledge"): Unearned(_with(LEARN_LITTLE, {
        "D3_02_the_invitation": "refuse_the_feast", "D6_01_descent": "descend_declaring_iron_or_chalk",
        "D6_05_mother_briar": "i_want_the_seat", "D6_06_the_three_hungers": "refuse_to_feed_her",
        "D7_04_faction_triage": "face_the_root_signs", "F1_approach_vector": "go_down_to_the_deep",
        "F2_climax_collision": "the_roots_interrupt_the_court"}), seed=4),
    ("E5c", "e5_autonomy"): Unearned(_with(KEPT, ROOTS_BEATS)),
    ("E5c", "e5_key"): Unearned(_with(ROOTS, D7_04_faction_triage="seek_the_law", D8_05_war_table="rehearse_the_law")),
    ("E5c", "e5_ambition"): Unearned(_with(ROOTS, D6_05_mother_briar="i_belong_to_myself",
                                           D6_06_the_three_hungers="refuse_to_feed_her")),
    ("E5c", "e5c_the_roots_rising"): Unearned(_with(KEEP, _SEAT, F2b_declarations="declare_mercy_for_her")),
    ("E2a", "e2_favor"): Unearned(_with(KEEP, F1_approach_vector="go_to_the_throne")),
    # Kept, but the gift's price asked rather than the collar taken: no Body bond (e2_no_collar holds).
    ("E2a", "e2_autonomy"): Unearned(_with(KEPT, F1_approach_vector="go_to_the_throne",
                                           D1_05_gift_of_soft_thorns="extract_a_costly_gift")),
    ("E2a", "e2_seed"): Unearned(_with(KEEP, {
        "D2_08_night": "sleep_inside_the_circle", "D3_03_preparation": "modify_it",
        "D3_06_her_reaction": "hold_the_neutral_line", "D3_07_the_night": "not_tonight_mark",
        "D4_02_sophia_morning": "reassure_her", "D4_05_the_honest_cold": "outcome_information_only",
        "D4_06_sophia_learns": "confess_and_still_choose_her", "D4_08_night": "repair_with_her",
        "DX_court_trial": "say_nothing", "D5_03_heart_trial_variants": "rose_cut_a_thorn_for_her",
        "D5_06_night_aftermath": "she_receives_devotion", "DX_the_lovers_ring": "take_the_ring",
        "D6_03_elias": "did_she_love_you", "D6_07_sophia_at_the_stairs": "more_than_before",
        "D6_08_night": "devotion_night", "D7_01_waking_by_compass": "omen_devotion",
        "D7_04_faction_triage": "seek_the_law", "D7_07_night": "seal_with_her",
        "D8_03_mirror_of_endings": "she_is_at_the_edge_of_the_pool", "D8_05_war_table": "rehearse_the_law",
        "D8_07_night_before": "the_mirror_dream", "F1_approach_vector": "go_to_the_throne",
        "F2_climax_collision": "the_mortal_world_interrupts", "DX_look_back_at_the_gate": "look_back"})),
    ("E2b", "e2_favor"): Unearned(_with(_FOND, D3_07_the_night="the_impossible_horticulture",
                                        D6_03_elias="how_do_i_stay_without_becoming_you",
                                        F2_climax_collision="the_vale_claims_his_debt",
                                        F2b_declarations="declare_the_seat_abandoned")),
    ("E2b", "e2_autonomy"): Unearned(_with(KEPT, F1_approach_vector="go_to_the_throne",
                                           D1_05_gift_of_soft_thorns="extract_a_costly_gift",
                                           D6_03_elias="how_do_i_stay_without_becoming_you",
                                           F2b_declarations="declare_the_seat_abandoned")),
    ("E2b", "e2b_seat_abandoned"): Unearned(EQUAL),
    # The collar worn to the throne: the gift taken (a live `obligation_gift`, tagged Body).
    ("E2a", "e2_no_collar"): Unearned(_with(EQUAL, D1_05_gift_of_soft_thorns="accept_the_gift")),
    ("E2b", "e2_no_collar"): Unearned(_with(EQUAL, D1_05_gift_of_soft_thorns="accept_the_gift",
                                            F2b_declarations="declare_the_seat_abandoned")),
    ("E2c", "e2_no_collar"): Unearned(_with(EQUAL, D1_05_gift_of_soft_thorns="accept_the_gift")),
    ("E2c", "e2_favor"): Unearned(_with(_FOND, D8_02_payment="pay_with_a_secret_about_her")),
    ("E2c", "e2_autonomy"): Unearned(_with(EQUAL, {
        "D5_03_heart_trial_variants": "rose_kneel_at_the_heart", "D5_06_night_aftermath": "ask_to_be_kept_tonight",
        "D6_07_sophia_at_the_stairs": "more_than_before", "D6_08_night": "devotion_night_ask_for_the_words",
        "D7_01_waking_by_compass": "omen_devotion", "D7_06_sophia_private": "terms_demands_thrall_talk",
        "D7_07_night": "seal_yourself_to_her", "D8_04_false_self": "kiss_the_false_self",
        "D8_07_night_before": "the_asking_night", "F0_dawn": "burn_the_passport"})),
    ("E2c", "e2c_cost_visible"): Unearned(_with(EQUAL, F2_climax_collision="she_almost_breaks")),
    ("E3a", "e3_consent"): Unearned(_with(KEPT, D8_05_war_table="draft_terms_with_her", D8_07_night_before="the_cold_night")),
    ("E3c", "e3_consent"): Unearned(_with(KEPT, D8_05_war_table="draft_terms_with_her", D8_07_night_before="the_cold_night")),
    ("E3b", "e3_consent"): Unearned(_with(SHOWN, D8_07_night_before="the_cold_night")),
    ("E3b", "e3b_public_seal"): Unearned(_with(SHOWN, D8_05_war_table="the_almost_thrall_conversation")),
    ("E3a", "e3_favor"): Unearned(_KEPT_COOLED),
    ("E3c", "e3_favor"): Unearned(_KEPT_COOLED),
    ("E3b", "e3_favor"): Unearned(_with(SHOWN, {k: _KEPT_COOLED[k] for k in (
        "D6_05_mother_briar", "D7_04_faction_triage", "D7_07_night", "D8_02_payment", "D8_03_mirror_of_endings",
        "F2b_declarations")}, F1_approach_vector="go_to_the_gate")),
    ("E3a", "e3_autonomy"): Unearned(_with(_DEVOTED, D8_04_false_self="walk_through_without_touching",
                                           F1_approach_vector="go_to_the_gate")),
    ("E3b", "e3_autonomy"): Unearned(_with(_DEVOTED, _PUBLIC, {
        "D6_08_night": "devotion_night", "D7_04_faction_triage": "answer_the_vale",
        "D7_05_resource_moment": "burn_the_petal_to_summon_her", "D6_05_mother_briar": "i_want_a_door_home",
        "D5_04_pressure_or_shortcut": "the_seed_in_the_soil", "D8_04_false_self": "walk_through_without_touching",
        "F1_approach_vector": "go_to_the_gate"})),
    ("E3a", "e3_desire"): Unearned(_with(_COOL_DEVOTION, D1_04_court_audience="kneel_unasked")),
    ("E3c", "e3_desire"): Unearned(_with(_COOL_DEVOTION, D1_04_court_audience="kneel_unasked",
                                         D3_03_preparation="be_still_for_her_hands",
                                         D5_06_night_aftermath="ask_to_be_kept_tonight")),
    ("E3b", "e3_desire"): Unearned(_with(_COOL_DEVOTION, _PUBLIC, F1_approach_vector="go_to_the_throne",
                                         D5_06_night_aftermath="ask_to_be_kept_tonight")),
    ("E3c", "e3c_drifted"): Unearned(_DEVOTED),
    ("E3a", "e3a_not_forsworn"): Unearned(_SWORN_THEN_KEPT, seed=2, presses=SWEAR_HOME),
}

#: (ending id, clause id) -> why no card-only walk can leave that clause alone unmet
#: (measured or argued in T9). tests/test_finales.py's UNFAILABLE holds these beside
#: the clauses that cannot fail while their ending's `requires` holds.
UNWALKABLE: dict[tuple[str, str], str] = {
    **{(ending, "e1_knowledge"): (
        "knowledge never stays under 40 to the Gate: the sequence cards alone (P2, D2_01, D2_T, D2_04, "
        "D4_04, L5) teach about 30, and the walk that passes over every teaching beat (LEARN_LITTLE) "
        "reached 55-76 over seeds 1-20 (T10 lever: §10.3's knowledge rewards)")
       for ending in ("E1a", "E1b", "E1c", "E1d")},
    ("E3b", "e3b_not_forsworn"): (
        "an oath to E1a needs her word (D7_06 terms_will_discuss_leave), and E3b's consent needs D7_06's "
        "thrall talk or devotion at D6_07, where its public seal needs condemnation: the two cannot both hold"),
    ("E3c", "e3c_not_forsworn"): (
        "an oath to E1a needs autonomy 55 at the water (D8_03 opens it); the night after can take at most "
        "24 (D8_04 -10, D8_05 -6, D8_07 -8) and F5b gives 3 back, so E3c's 25 is out of reach"),
}


def unearned(ending_id: str, clause: str) -> Walk:
    """The UNEARNED walk for ``clause``: ``ending_id``'s door, that clause's writer avoided."""
    row = UNEARNED[(ending_id, clause)]
    return Walk(f"{ending_id}_without_{clause}", row.prefer, row.mornings, ground_of(ending_id),
                presses=row.presses)
