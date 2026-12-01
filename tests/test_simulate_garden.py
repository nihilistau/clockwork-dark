"""
``scripts/simulate_garden.py``: The Wicked Garden's doors harness (v0.27.0 T10, spec §10.1).

The smoke test: each ending's policy on seeds 0-2 reaches its own ending as often as the 40-seed
measurement says it should (``OWN_ON_THREE``, pinned from the measured run: a policy below its band
asserts its measured count, and its CLAUDE.md deferred row names it), the drifter's runs replay
from their seed, and every run ends at a lock or the cap. Played once for the module, in process.
``slow``: 72 runs, about four minutes. The 40-seed tables are the CHANGELOG's, not pinned here.

Version: v0.1.0 [2026-11-30]
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from engine.games import registry
from scripts import simulate_garden as sg

pytestmark = pytest.mark.slow

SEEDS = [0, 1, 2]

#: policy -> own-ending runs on seeds 0-2 at the T10 fix round 1 measurement (cap 400; policies that
#: prefer their ending's §4.7 writers and answer everything else uniformly). Over 40 seeds every
#: policy reached its own ending in 40 of 40 runs but E2a and E6a (35 of 40); on seeds 0-2 all 3.
OWN_ON_THREE: dict[str, int] = {name: 3 for name in sg.POLICIES if name != sg.DRIFTER}


@pytest.fixture(scope="module")
def three_seeds() -> dict[str, Any]:
    try:
        return sg.report(list(sg.POLICIES), SEEDS)
    finally:
        registry.deactivate()


def test_there_is_a_policy_for_every_ending_and_a_drifter() -> None:
    from engine.game import endings

    try:
        registry.activate(sg.SLUG)
        declared = set(endings.declared())
    finally:
        registry.deactivate()
    assert {p.target for p in sg.POLICIES.values() if p.target} == declared
    assert len(sg.POLICIES) == len(declared) + 1 and sg.POLICIES[sg.DRIFTER].target == ""


@pytest.mark.parametrize("name", sorted(n for n in sg.POLICIES if n != sg.DRIFTER))
def test_each_policy_reaches_its_own_ending_as_measured(three_seeds: dict[str, Any], name: str) -> None:
    row = three_seeds["policies"][name]
    assert row["endings"].get(row["target"], 0) == OWN_ON_THREE[name], row["endings"]


def test_every_run_ends_at_a_lock_before_the_cap(three_seeds: dict[str, Any]) -> None:
    """Measured: no run of 960 reached the cap (the drifter's included); none of these may."""
    for name, row in three_seeds["policies"].items():
        assert row["runs"] == len(SEEDS)
        assert "none" not in row["endings"], (name, row["endings"])
        assert row["turns_median"] is not None and row["turns_median"] < sg.CAP


def test_a_drifter_run_replays_from_its_seed() -> None:
    try:
        first = sg.run(sg.POLICIES[sg.DRIFTER], 5).to_dict()
        second = sg.run(sg.POLICIES[sg.DRIFTER], 5).to_dict()
    finally:
        registry.deactivate()
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


@pytest.mark.process
def test_worker_processes_give_the_same_report() -> None:
    """``--jobs`` only spreads the runs over processes: the report is byte-identical (review M3)."""
    try:
        one = sg.report([sg.DRIFTER], [5, 6], jobs=1)
        two = sg.report([sg.DRIFTER], [5, 6], jobs=2)
    finally:
        registry.deactivate()
    assert json.dumps(one, sort_keys=True) == json.dumps(two, sort_keys=True)
