"""
The Wicked Garden's doors harness (v0.27.0 T10, spec Â§10.1; rule 10).

Plays the real story the way a player plays it: every dealt card answered through
``director.resolve``, the chapters dealt by ``director.ensure_scene`` with the night's ``deal=False``
turn (v0.27.0 E1), one action on each morning (a step of a road through the real ``travel``
intent, or an overlay press through ``execute_intent(..., overlay=True)``), and, after the finale
hand, the road to a ground and its door. A run stops at a lock or at the cap (400 turns). Every
draw is on a named stream (rule 4): ``garden.policy.<name>`` for the policy's own choices.

THE POLICIES. One per ending (23, named for the ending: ``e2c_bittersweet``), and ``drifter``.
An ending's policy answers each card by its preference table -- the walk ``tests/garden_doors.py``
proved for that ending (T9): the Â§4.7 writers of its clauses (``PATHS``) over the profile whose
beats write its value clauses (``BASES``: autonomy 55, favour 70 and the rest are thresholds only a
whole run's shape meets) -- and any card its table does not name uniformly on its own stream. The
tables live HERE and the card-only walks import them (as ``simulate_doors.py``'s helpers are
imported by ``tests/clockwork_walks.py``, ruling M13), so the harness and the walks cannot drift.
A gated menu beat whose ``when:`` is false runs its ``on_fail`` (spec Â§1.7 item 10): that is the
engine's own resolution, so a policy that picks it gets its other branch, as a player would.
On a morning the policy walks one step toward the visit its ending needs (``MORNINGS``), or
settles a debt the contracts overlay offers to settle (not for E1b and E6a, whose gates read a
live thread), or does nothing. While ``D8_04``-``D8_07`` is dealt it swears its ending at the
mirror when the overlay offers that oath (spec Â§4.4). After the finale it walks to its ground; a
door whose ending is not open is answered ``not_yet`` and the policy waits there (out to a
neighbour and back, so the door re-arms) until the door opens, the backstop takes it on day 12,
or the cap. ``drifter`` answers every card uniformly, takes a uniform morning action (stay, any
road, any contracts or mirror press), and after the finale walks to a uniform ground, answers its
door uniformly, and on ``not_yet`` walks to another.

WHAT IT REPORTS, per policy: the share reaching its own ending, another, or none by the cap;
turns and Garden days at the lock (median); each clock's share full and its median day; threads
keyed ``<template>/<variant or ''>`` (a renegotiated thread keeps its base template id, spec
Â§6.3) as sealed, discharged, broken unpaid, cut (by cutter), transformed, still live; forced
hands of one card, forced cards retired by the guard, forced cards dealt outside their chapter;
visits dealt, and arrivals at a visit's place in its window with its person away (spec Â§5.5);
arrivals at the policy's own person-bound door on days 10-11 with the person away; oaths sworn;
the clause that alone kept each ending shut at the finale's end (``binding``). Over all policies:
card coverage and the union of endings reached. For ``drifter`` also the share of runs keeping a
counterfactual receipt (spec Â§5.7): each card answered with another beat on offer is captured and
passed through ``counterfactuals.run_pass``, as ``run_turn`` does.

    python scripts/simulate_garden.py --policy all --seeds 40 --json
    python scripts/simulate_garden.py --policy e6d_true_debt --seeds 3
    python scripts/simulate.py --game wicked-garden --policy drifter --seeds 2 --seed 5 --json

MEASURED (v0.27.0 T10, seeds 0-39, cap 400, after the one kept lever; spec §10.2's bands, the root
CHANGELOG has every table, the levers and the before):

    own ending, each of 23 policies        100%            band 70%+ (E3a-E3c 50%+)     met
    another ending, each policy            0%              band 15% or less             met
    union, every ending in 5+ runs         all 23 (40-66)  band all 23                  met
    drifter: E4e (top ending, fail-fwd)    65%             band 35% / 25% or less       MISSED
    drifter: the backstop                  0%              band 5% or less              met
    turns to the lock (median)             121-130         band 130-240                 MISSED (22 of 24)
    drifter clocks full: briar, sophia,    22.5%, 2.5%,    band 10-40% each             sophia MISSED
      ashen, mortal_collapse               22.5%, 100%     mortal 100%                  met
    forced: alone, guard-retired, outside  0, 0, 0         band 0                       met
    threads: 5 templates, 4 variants       all sealed      band each once               met
    cuts: law, knife                       18, 0           band each once               knife MISSED
    drifter broken unpaid (3 rows)         0%              band 10% or less             met
    door person away (days 10-11)          0 of 240        band 5% or less              met
    visit's place, person away             2               reported
    card coverage                          149 of 150      band all (K1 never)          MISSED
    drifter counterfactual receipts        100%            band 30%+                    met

Version: v0.1.0 [2026-11-30]
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Optional

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SLUG = "wicked-garden"
CAP = 400
#: The finale's deck: once it is played, the run walks to a ground.
FINALE = "day_09_finale"
#: The cards a policy may swear at the mirror during (spec Â§4.4, Â§10.1).
SWEAR_CARDS = frozenset({"D8_04_false_self", "D8_05_war_table", "D8_06_briar_threshold",
                         "D8_06b_sophia_unmasked", "D8_06c_ashen_collects", "D8_07_night_before"})
#: The visits (spec Â§5.5): deck -> its place.
VISITS = {"the_night_market": "night_market", "the_aviary": "aviary_unsent",
          "lior_at_the_water": "mirror_pools", "the_gate_watch": "gate_of_briars"}
#: The person-bound doors (spec Â§4.2): ending -> the person its beat needs there.
DOOR_PEOPLE = {"E6c": "thornwake", "E6e": "mara_quill", "E4b": "mother_briar", "E5c": "mother_briar",
               "E6a": "ashen_vale", "E6b": "lior"}
#: Policies whose gate reads a live thread (E1b's price, E6a's debt): they settle nothing.
KEEPS_ITS_DEBTS = frozenset({"E1b", "E6a"})
#: The contracts and mirror verbs the drifter may press on a morning.
DRIFTER_PRESSES = ("bargain", "discharge", "renegotiate", "cut", "swear")
#: The clocks the bands read (spec Â§10.2).
CLOCKS = ("briar_hunger", "sophia_break", "ashen_pressure", "mortal_collapse")
#: The thread rows the bands read: the templates and renegotiations (spec Â§10.2).
TEMPLATES = ("obligation_gift", "hospitality_dawn", "three_nights_or_truths", "briar_witness",
             "ashen_service_owed")

# ---------------------------------------------------------------------------
# The grounds and the walks' answers (moved here from tests/garden_doors.py, T9)
# ---------------------------------------------------------------------------

#: Where each ending's door stands (spec Â§4.2). E4e's ground row is the Gate's.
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


# ---------------------------------------------------------------------------
# How a walk answers the cards: five ways of living in the Garden
# ---------------------------------------------------------------------------
#
# A card a profile does not name is answered with its first offered beat. Each
# profile is a whole hand of answers for ten days, because the gates are
# thresholds (autonomy 55, favour 70, knowledge 40, ...) that only a run's whole
# shape meets; PATHS below names, per ending, the Â§4.7 writers inside it.


def with_beats(base: dict[str, str], *more: dict[str, str], **beats: str) -> dict[str, str]:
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
EQUAL = with_beats(KEEP, {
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
KEPT = with_beats(EQUAL, {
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
SHOWN = with_beats(KEPT, {
    "D6_07_sophia_at_the_stairs": "you_made_a_museum_of_love", "D6_08_night": "condemn_night",
    "D7_01_waking_by_compass": "omen_condemn", "D8_05_war_table": "plan_public_leverage",
    "D8_07_night_before": "the_asking_night", "F1_approach_vector": "go_to_the_throne",
})

#: Listens to winter: the Vale heard out at the feast, his passport taken.
WINTER = with_beats(KEEP, {
    "D1_07_afternoon_fork": "the_edge_of_the_feast", "D2_08_night": "sleep_unwarded",
    "D3_05_ashen_vale": "hear_him_out", "D3_06_her_reaction": "refuse_to_repeat_it",
    "D4_03_the_day_branch": "remain_at_court", "D4_05_the_honest_cold": "outcome_take_the_passport",
    "D7_04_faction_triage": "answer_the_vale", "D7_07_night": "seal_with_winter",
    "D8_05_war_table": "collect_on_winter", "F1_approach_vector": "go_north_to_the_spindle",
})

#: Lets winter in without owing it: the pressure built, no passport, and the
#: field given to the Vale on the last morning.
WINTER_KILL = with_beats(WINTER, {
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
ROOTS = with_beats(KEEP, ROOTS_BEATS)

#: Defies her in public, condemns her at the stairs, and sits at her table.
FEAST = with_beats(KEEP, {
    "D3_05_ashen_vale": "insult_her", "D6_07_sophia_at_the_stairs": "you_made_a_museum_of_love",
    "D6_08_night": "condemn_night", "D7_01_waking_by_compass": "omen_condemn",
    "D8_05_war_table": "plan_public_leverage", "F1_approach_vector": "go_to_the_glade",
    "F2b_declarations": "the_table_is_set_for_you",
})

#: Learns at the water: Lior for a teacher, the better self kissed.
LEGION = with_beats(KEEP, {
    "D2_03_choose_a_teacher": "seek_the_mirrors", "D8_04_false_self": "kiss_the_false_self",
    "F1_approach_vector": "go_to_the_pools",
})


# ---------------------------------------------------------------------------
# Â§4.7 as data: each ending's walk
# ---------------------------------------------------------------------------

#: ending id -> the profile its walk answers the rest of the hand with.
BASES: dict[str, dict[str, str]] = {
    "E1a": KEEP, "E1b": KEEP, "E1c": KEEP, "E1d": KEEP, "E6c": KEEP, "E6d": KEEP, "E6e": KEEP, "E4e": KEEP,
    "E5a": KEEP, "E5b": KEEP, "E2a": EQUAL, "E2b": EQUAL, "E2c": EQUAL, "E4a": EQUAL,
    "E3a": KEPT, "E3c": KEPT, "E3b": SHOWN, "E6a": WINTER, "E4c": WINTER_KILL,
    "E4b": ROOTS, "E5c": ROOTS, "E4d": FEAST, "E6b": LEGION,
}

#: ending id -> its clauses' writers (Â§4.7), in the order the story deals them.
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

#: ending id -> its door: (the ground's deck, its card, the ending's beat) (spec Â§4.2).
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
#: The backstop's door (spec Â§4.5): a required sequence card, dealt from day 12.
BACKSTOP = ("the_garden_keeps_you", "K1_the_garden_keeps_you", "")

#: Every door card (and the backstop's): a policy answers these by `_door`.
DOOR_CARDS = frozenset({card for _deck, card, _beat in DOORS.values()} | {BACKSTOP[1]})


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
    raise ValueError(f"no road from {start!r} to {goal!r}")


# ---------------------------------------------------------------------------
# The policies
# ---------------------------------------------------------------------------

DRIFTER = "drifter"


@dataclass
class Policy:
    name: str
    target: str                                   # an ending id, or "" for the drifter
    prefer: dict[str, list[str]] = field(default_factory=dict)   # card id -> beat ids, best first
    ground: str = ""                              # the place its door stands at
    mornings: dict[int, str] = field(default_factory=dict)       # first day -> a place to walk to


def policy_name(ending_id: str) -> str:
    """``E2c`` -> ``e2c_bittersweet``: the ending's id and its door beat's."""
    return f"{ending_id.lower()}_{DOORS[ending_id][2]}"


def _policies() -> dict[str, Policy]:
    out: dict[str, Policy] = {}
    for ending in sorted(DOORS):
        answers = with_beats(BASES[ending], dict(PATHS[ending]))
        name = policy_name(ending)
        out[name] = Policy(name, ending, {card: [beat] for card, beat in answers.items()},
                           GROUNDS[ending], dict(MORNINGS.get(ending, {})))
    out[DRIFTER] = Policy(DRIFTER, "")
    return out


POLICIES: dict[str, Policy] = _policies()


@dataclass
class RunReport:
    policy: str
    seed: int
    ending: str = ""
    turns: int = 0
    garden_days: int = 0
    clocks_full: dict[str, int] = field(default_factory=dict)          # clock -> first day full
    # keyed "<template>/<negotiated[-1] or ''>": a renegotiated thread keeps its base template id
    # (spec Â§6.3, Â§10.1; plan review C2), so a variant is counted as itself
    threads: dict[str, dict[str, int]] = field(default_factory=dict)
    forced_hands: int = 0
    forced_alone: int = 0
    forced_outside_chapter: int = 0
    guard_retired: int = 0
    visits_dealt: int = 0
    visits_not_due_person_away: int = 0     # arrivals at a visit's place with its person away (spec Â§5.5)
    door_arrivals: int = 0                  # arrivals at the policy's own person-bound door, days 10-11
    door_person_away: int = 0
    swore: str = ""
    binding: dict[str, str] = field(default_factory=dict)   # ending -> the one clause shutting it
    echoes_kept: int = 0
    cards: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.__dataclass_fields__}


def _clause_ids(state: Any, ending_id: str, body: dict[str, Any]) -> list[str]:
    """The ids of ``ending_id``'s gate clauses that fail now (requires, then completable)."""
    from engine.game import endings
    from engine.game.quests import evaluate_condition

    out: list[str] = []
    for key in ("requires", "completable"):
        for index, clause in enumerate(endings._clause_list(body.get(key))):
            if not evaluate_condition(state, clause):
                cid = str(clause.get("id") or "") if isinstance(clause, dict) else ""
                out.append(cid or f"{key}[{index}]")
    return out


class _Run:
    """One run of one policy on one seed."""

    def __init__(self, policy: Policy, seed: int, cap: int, echoes: bool) -> None:
        from engine.game.procgen import new_game_state
        from engine.games import registry

        self.policy, self.cap, self.echoes = policy, cap, echoes
        from engine.memory.ledger import StoryLedger

        self.state = new_game_state(seed=seed, location_id=registry.get(SLUG).entry_location)
        self.ledger = StoryLedger()     # the run's memory, as a session holds one (run_turn passes it)
        self.rep = RunReport(policy=policy.name, seed=seed)
        self.stream = f"garden.policy.{policy.name}"
        self.goal = policy.ground
        self.tried: set[str] = set()          # the drifter's grounds already refused

    # -- small helpers -------------------------------------------------------------------------

    def _rng(self) -> Any:
        from engine.game.rng import world_rng

        return world_rng(self.state, self.stream)

    def _engine(self) -> Any:
        from engine.game.engine import GameEngine

        return GameEngine(self.state)

    def locked(self) -> bool:
        from engine.game import endings

        return endings.locked(self.state) != endings.NONE_ID

    def finale_played(self) -> bool:
        from engine.content import director

        return bool(self.state.flags.get(f"{director.PLAYED_FLAG_PREFIX}{FINALE}"))

    def turn(self) -> None:
        from engine.game import clocks

        self.rep.turns += 1
        for name in CLOCKS:
            if name not in self.rep.clocks_full and clocks.is_full(self.state, name):
                self.rep.clocks_full[name] = int(self.state.world_day)

    def done(self) -> bool:
        return self.locked() or self.rep.turns >= self.cap

    # -- the deal ------------------------------------------------------------------------------

    def deal(self, *, allow: bool = True) -> None:
        from engine.content import director
        from engine.game import clocks

        before = set(clocks.forced_scenes(self.state))
        receipts = director.ensure_scene(self.state, ledger=self.ledger, deal=allow)
        accounted: set[str] = set()
        for receipt in receipts:
            result = receipt.get("result") or {}
            deck_id = str(receipt["args"]["deck_id"])
            if deck_id in VISITS:
                self.rep.visits_dealt += 1
            if result.get("source") == "forced":
                self.rep.forced_hands += 1
                forced = str(result.get("forced_card") or deck_id)
                accounted.add(forced)
                if len(result.get("card_ids") or []) == 1:
                    self.rep.forced_alone += 1
                if result.get("forced_card") and director._deck_holding_card(forced)[0] != deck_id:
                    self.rep.forced_outside_chapter += 1
        accounted.update((self.state.scene or {}).get("retired") or [])
        gone = before - set(clocks.forced_scenes(self.state)) - accounted
        self.rep.guard_retired += len(gone)

    # -- a card --------------------------------------------------------------------------------

    def _choose(self, card_id: str, offered: list[str]) -> str:
        if card_id in DOOR_CARDS:
            return self._door(card_id, offered)
        for beat in self.policy.prefer.get(card_id, []):
            if beat in offered:
                return beat
        return offered[self._rng().randrange(len(offered))]

    def _door(self, card_id: str, offered: list[str]) -> str:
        here = self.state.location_id
        if self.policy.name == DRIFTER:
            if here == self.goal or card_id == BACKSTOP[1]:
                return offered[self._rng().randrange(len(offered))]
            return "not_yet" if "not_yet" in offered else offered[0]
        beat = DOORS[self.policy.target][2]
        if here == self.goal and card_id == DOORS[self.policy.target][1] and beat in offered:
            return beat
        return "not_yet" if "not_yet" in offered else offered[0]

    def _maybe_swear(self, card_id: str) -> None:
        from engine.agents.tool_dispatcher import execute_intent
        from engine.game import endings, intents

        target = self.policy.target
        if not target or card_id not in SWEAR_CARDS or endings.intent(self.state) == target:
            return
        rows = {t for t, _ in intents.overlay_targets(self.state).get("swear", [])}
        if target in rows:
            receipts = execute_intent({"action": "swear", "target": target}, self._engine(), overlay=True)
            if receipts and receipts[0].get("success"):
                self.rep.swore = target

    def answer(self) -> dict[str, Any]:
        from engine.content import director
        from engine.game import counterfactuals, fork

        card = director.current_card(self.state)
        assert card is not None
        self._maybe_swear(card.id)
        offered = [row["id"] for row in director.options(self.state)]
        chosen = self._choose(card.id, offered)
        intent = {"action": "card", "target": chosen}
        shim = pre = None
        if self.echoes and len(offered) > 1:
            shim = SimpleNamespace(engine=SimpleNamespace(state=self.state), ledger=self.ledger,
                                   last_turn={"choices": [{"intent": {"action": "card", "target": b}}
                                                          for b in offered]})
            if counterfactuals.wanted(shim, intent):
                pre = fork.capture(self.state, self.ledger)
        receipt = director.resolve(self.state, chosen=chosen, ledger=self.ledger)
        assert receipt.get("ok"), (card.id, chosen, receipt)
        self.rep.cards.append(card.id)
        self.turn()
        if pre is not None:
            if counterfactuals.run_pass(shim, pre, intent, [], receipts=None) is not None:
                self.rep.echoes_kept += 1
        return receipt

    # -- a road --------------------------------------------------------------------------------

    def step(self, there: str) -> None:
        from engine.agents.tool_dispatcher import execute_intent

        receipts = execute_intent({"action": "travel", "target": there}, self._engine())
        assert receipts and receipts[0].get("success"), (self.state.location_id, there, receipts)
        self.turn()
        self._arrived()

    def _arrived(self) -> None:
        """Count a visit's place reached in its window with its person away, and a door's (Â§5.5, Â§5.6)."""
        from engine.content import deck as deck_module
        from engine.game.quests import evaluate_condition

        here, state = self.state.location_id, self.state
        for deck_id, place in VISITS.items():
            if place != here:
                continue
            deck = deck_module.load_deck(deck_id)
            clauses = list(((deck.when or {}).get("all") or [])) if deck is not None else []
            people = [c["npc_here"] for c in clauses if isinstance(c, dict) and "npc_here" in c]
            rest = [c for c in clauses if not (isinstance(c, dict) and "npc_here" in c)]
            if people and evaluate_condition(state, {"all": rest}) and not all(
                    evaluate_condition(state, {"npc_here": p}) for p in people):
                self.rep.visits_not_due_person_away += 1
        person = DOOR_PEOPLE.get(self.policy.target, "")
        if person and here == self.policy.ground and int(state.world_day) in (10, 11) and self.finale_played():
            self.rep.door_arrivals += 1
            if not evaluate_condition(state, {"npc_here": person}):
                self.rep.door_person_away += 1

    def toward(self, goal: str) -> None:
        steps = road(self.state.location_id, goal)
        if steps:
            self.step(steps[0])

    # -- a morning -----------------------------------------------------------------------------

    def morning(self) -> None:
        from engine.agents.tool_dispatcher import execute_intent
        from engine.game import intents

        day = int(self.state.world_day)
        if self.policy.name == DRIFTER:
            rows = intents.overlay_targets(self.state)
            moves: list[tuple[str, str]] = [("", "")]
            moves += [("travel", t) for verb in intents.legal_intents(self.state) if verb.action == "travel"
                      for t, _label in verb.options]
            moves += [(action, t) for action in DRIFTER_PRESSES for t, _label in rows.get(action, [])]
            action, target = moves[self._rng().randrange(len(moves))]
            if action == "travel":
                self.step(target)
                return
            if action:
                execute_intent({"action": action, "target": target}, self._engine(), overlay=True)
            self.turn()
            return
        due = [place for first, place in sorted(self.policy.mornings.items()) if first <= day]
        if due and self.state.location_id != due[-1]:
            self.toward(due[-1])
            return
        if self.policy.target not in KEEPS_ITS_DEBTS:
            settle = intents.overlay_targets(self.state).get("discharge", [])
            if settle:
                execute_intent({"action": "discharge", "target": settle[0][0]}, self._engine(), overlay=True)
        self.turn()

    # -- the whole run -------------------------------------------------------------------------

    def chapters(self) -> None:
        from engine.content import director

        self.deal(allow=True)
        while not self.done():
            if director.active(self.state):
                receipt = self.answer()
                if self.finale_played() and not director.active(self.state):
                    return
                self.deal(allow=not receipt.get("night"))
                continue
            if self.finale_played():
                return
            self.morning()
            self.deal(allow=True)

    def _bindings(self) -> None:
        from engine.game import endings

        for ending_id, body in endings.declared().items():
            failing = _clause_ids(self.state, ending_id, body)
            if len(failing) == 1:
                self.rep.binding[ending_id] = failing[0]

    def _next_goal(self) -> str:
        grounds = sorted(g for g in GROUND_DECKS if g not in self.tried and g != self.state.location_id)
        if not grounds:
            self.tried.clear()
            grounds = sorted(g for g in GROUND_DECKS if g != self.state.location_id)
        return grounds[self._rng().randrange(len(grounds))]

    def endgame(self) -> None:
        from engine.content import director
        from engine.game.locations import neighbours

        if self.policy.name == DRIFTER:
            self.goal = self._next_goal()
        while not self.done():
            if director.active(self.state):
                at_goal = self.state.location_id == self.goal
                card = director.current_card(self.state)
                receipt_card = card.id if card is not None else ""
                self.answer()
                if self.locked():
                    return
                if at_goal and receipt_card in DOOR_CARDS and self.policy.name == DRIFTER:
                    self.tried.add(self.goal)
                    self.goal = self._next_goal()
                continue
            here = self.state.location_id
            if here != self.goal:
                self.toward(self.goal)
            else:
                # Waiting for a door: out to a neighbour and back, so the door deck re-arms.
                self.step(sorted(neighbours(here))[0])
            self.deal(allow=True)


def run(policy: Policy, seed: int, *, cap: int = CAP, echoes: Optional[bool] = None) -> RunReport:
    """One run: a new game at the entry, then turns until a lock or the cap."""
    from engine.game import endings

    _ensure_active()
    one = _Run(policy, seed, cap, policy.name == DRIFTER if echoes is None else echoes)
    one.chapters()
    if one.finale_played():
        one._bindings()
        if not one.done():
            one.endgame()
    locked = endings.locked(one.state)
    one.rep.ending = "" if locked == endings.NONE_ID else locked
    one.rep.garden_days = int(one.state.world_day)
    for thread in one.state.threads:
        negotiated = list(thread.get("negotiated") or [])
        key = f"{thread.get('template')}/{negotiated[-1] if negotiated else ''}"
        row = one.rep.threads.setdefault(key, {})
        row["sealed"] = row.get("sealed", 0) + 1
        status = str(thread.get("status") or "")
        detail = " ".join(str(h.get("detail") or "") for h in thread.get("history") or []
                          if h.get("event") == status)
        if status == "broken" and detail.startswith("cut with "):
            status = "cut_" + detail[len("cut with "):].split()[0]
        elif status == "broken":
            status = "broken_unpaid" if "came due" in detail else "broken"
        row[status] = row.get(status, 0) + 1
    if one.state.flags.get("gift_refused"):
        # `refuse` (D1_05's `refuse_cleanly_aftermath`) is `outcome: none`: the negotiation ends in
        # no contract, so no thread record holds it. Counted here, by the flag the same beat writes.
        one.rep.threads["obligation_gift/refuse"] = {"sealed": 1, "no_contract": 1}
    return one.rep


def _ensure_active() -> None:
    from engine.games import registry

    try:
        if registry.active_slug() == SLUG:
            return
    except Exception:  # noqa: BLE001 -- nothing active yet
        pass
    registry.activate(SLUG)


# ---------------------------------------------------------------------------
# The report
# ---------------------------------------------------------------------------


def _median(values: list[float]) -> Optional[float]:
    return round(float(statistics.median(values)), 1) if values else None


def _summary(policy: Policy, rows: list[RunReport]) -> dict[str, Any]:
    n = len(rows)
    endings: dict[str, int] = {}
    for row in rows:
        endings[row.ending or "none"] = endings.get(row.ending or "none", 0) + 1
    own = sum(1 for r in rows if policy.target and r.ending == policy.target)
    none = sum(1 for r in rows if not r.ending)
    other = n - own - none
    locked_rows = [r for r in rows if r.ending]
    threads: dict[str, dict[str, int]] = {}
    for row in rows:
        for key, counts in row.threads.items():
            into = threads.setdefault(key, {})
            for status, count in counts.items():
                into[status] = into.get(status, 0) + count
            into["runs"] = into.get("runs", 0) + 1
    binding: dict[str, int] = {}
    for row in rows:
        for ending_id, clause in row.binding.items():
            binding[f"{ending_id}:{clause}"] = binding.get(f"{ending_id}:{clause}", 0) + 1
    out: dict[str, Any] = {
        "target": policy.target,
        "runs": n,
        "own": round(own / n, 3) if n else 0.0,
        "other": round(other / n, 3) if n else 0.0,
        "none": round(none / n, 3) if n else 0.0,
        "endings": dict(sorted(endings.items())),
        "turns_median": _median([r.turns for r in locked_rows]),
        "days_median": _median([r.garden_days for r in locked_rows]),
        "clocks_full": {c: round(sum(1 for r in rows if c in r.clocks_full) / n, 3) for c in CLOCKS},
        "clocks_day_median": {c: _median([r.clocks_full[c] for r in rows if c in r.clocks_full])
                              for c in CLOCKS},
        "threads": dict(sorted(threads.items())),
        "forced_hands": sum(r.forced_hands for r in rows),
        "forced_alone": sum(r.forced_alone for r in rows),
        "forced_outside_chapter": sum(r.forced_outside_chapter for r in rows),
        "guard_retired": sum(r.guard_retired for r in rows),
        "visits_dealt": sum(r.visits_dealt for r in rows),
        "visits_not_due_person_away": sum(r.visits_not_due_person_away for r in rows),
        "door_arrivals": sum(r.door_arrivals for r in rows),
        "door_person_away": sum(r.door_person_away for r in rows),
        "swore": sum(1 for r in rows if r.swore),
        # Runs locked by the backstop (`K1`, from day 12) rather than at a door.
        "backstop": round(sum(1 for r in rows if BACKSTOP[1] in r.cards) / n, 3) if n else 0.0,
        "binding": dict(sorted(binding.items())),
    }
    if policy.name == DRIFTER:
        out["echo_runs"] = round(sum(1 for r in rows if r.echoes_kept) / n, 3) if n else 0.0
    return out


def _one_run(name: str, seed: int, cap: int) -> dict[str, Any]:
    """One run as plain data (a worker process hands it back)."""
    return run(POLICIES[name], seed, cap=cap).to_dict()


def report(policies: list[str], seeds: list[int], *, cap: int = CAP, jobs: int = 1) -> dict[str, Any]:
    """
    Every named policy over every seed, summarised; plus card coverage and the endings' union.

    ``jobs`` > 1 plays the runs in that many worker processes. A run shares nothing with another
    (each is a new game on its own seed), so the report is the same either way.
    """
    from engine.content import deck as deck_module

    _ensure_active()
    every_card = sorted({c.id for d in deck_module.deck_ids()
                         for c in (deck_module.load_deck(d).cards if deck_module.load_deck(d) else [])})
    pairs = [(name, seed) for name in policies for seed in seeds]
    if jobs > 1 and len(pairs) > 1:
        from concurrent.futures import ProcessPoolExecutor

        with ProcessPoolExecutor(max_workers=min(jobs, len(pairs))) as pool:
            rows = list(pool.map(_one_run, [n for n, _ in pairs], [s for _, s in pairs],
                                 [cap] * len(pairs), chunksize=4))
    else:
        rows = [_one_run(name, seed, cap) for name, seed in pairs]
    by_policy: dict[str, list[RunReport]] = {name: [] for name in policies}
    for (name, _seed), row in zip(pairs, rows):
        by_policy[name].append(RunReport(**row))
    dealt: set[str] = set()
    union: dict[str, int] = {}
    out: dict[str, Any] = {"config": {"game": SLUG, "seeds": list(seeds), "cap": cap,
                                      "policies": list(policies)},
                           "policies": {}}
    for name, runs in by_policy.items():
        for row in runs:
            dealt.update(row.cards)
            if row.ending:
                union[row.ending] = union.get(row.ending, 0) + 1
        out["policies"][name] = _summary(POLICIES[name], runs)
    out["union"] = dict(sorted(union.items()))
    out["coverage"] = {"cards": len(every_card), "answered": len(dealt & set(every_card)),
                       "never": sorted(set(every_card) - dealt)}
    return out


def render(rep: dict[str, Any]) -> str:
    """The report as prose: one line a policy, then the union and the coverage."""
    cfg = rep["config"]
    seeds = cfg["seeds"]
    lines = [f"{cfg['game']}: seeds {seeds[0]}-{seeds[-1]}, cap {cfg['cap']} turns" if seeds
             else f"{cfg['game']}: no seeds"]
    for name, row in rep["policies"].items():
        lines.append(f"  {name:<28} own {row['own']:.0%}  other {row['other']:.0%}  none {row['none']:.0%}"
                     f"  turns {row['turns_median']}  days {row['days_median']}  {row['endings']}")
    lines.append(f"union: {rep['union']}")
    cov = rep["coverage"]
    lines.append(f"cards answered: {cov['answered']} of {cov['cards']}; never: {', '.join(cov['never']) or 'none'}")
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="The Wicked Garden's doors harness (v0.27.0 T10).")
    parser.add_argument("--policy", default="all", help="a policy name, 'all', or 'drifter'")
    parser.add_argument("--seeds", type=int, default=40, help="how many seeds")
    parser.add_argument("--seed", type=int, default=0, help="the first seed")
    parser.add_argument("--cap", type=int, default=CAP, help="turns before a run is called")
    parser.add_argument("--json", action="store_true", help="emit JSON, not prose")
    parser.add_argument("--jobs", type=int, default=1, help="worker processes (the report is the same)")
    args = parser.parse_args(argv)
    return run_cli(args.policy, seeds=args.seeds, seed=args.seed, cap=args.cap, as_json=args.json,
                   error=parser.error, jobs=args.jobs)


def run_cli(policy: str, *, seeds: int, seed: int, cap: int, as_json: bool, error: Any,
            jobs: int = 1) -> int:
    """The CLI's body, shared with ``scripts/simulate.py --game wicked-garden``."""
    names = list(POLICIES) if policy == "all" else [policy]
    unknown = [n for n in names if n not in POLICIES]
    if unknown:
        error(f"argument --policy: no {SLUG} policy {unknown[0]!r} (one of: all, {', '.join(POLICIES)})")
    rep = report(names, list(range(seed, seed + seeds)), cap=cap, jobs=jobs)
    print(json.dumps(rep, indent=2) if as_json else render(rep))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
