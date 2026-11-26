"""HeavyFirstScheduling (spec §10.1): heavy units longest first, one per worker, never two pending."""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from tests import tier_plugin, tiers


class FakeNode:
    def __init__(self, name: str) -> None:
        self.gateway = SimpleNamespace(id=name)
        self.sent: list[list[int]] = []
        self.shutting_down = False

    def send_runtest_some(self, indices: list[int]) -> None:
        self.sent.append(list(indices))

    def shutdown(self) -> None:
        self.shutting_down = True


def _config(dist: str = "loadgroup") -> Any:
    return SimpleNamespace(option=SimpleNamespace(dist=dist, loadscopereorder=True))


def _collection() -> list[str]:
    light = [f"tests/test_light_{i}.py::test_{j}" for i in range(30) for j in range(5)]
    groups = [f"tests/test_group_{i}.py::test_{j}@tests/test_group_{i}.py::fx" for i in range(10) for j in range(12)]
    heavy = list(tiers.HEAVY_UNITS)
    nodeids = [h if "[" in h or "::test_" in h else f"{h.split('::')[0]}::test_x@{h}" for h in heavy]
    return light + groups + nodeids


def _scheduler(workers: int, monkeypatch: pytest.MonkeyPatch) -> tuple[Any, list[FakeNode]]:
    from xdist.scheduler import loadscope

    # `LoadScopeScheduling.__init__` sizes itself from `parse_tx_spec_config(config)`.
    monkeypatch.setattr(loadscope, "parse_tx_spec_config", lambda config: ["popen"] * workers)
    sched = tier_plugin.HeavyFirstScheduling(_config())
    nodes = [FakeNode(f"gw{i}") for i in range(workers)]
    collection = _collection()
    for node in nodes:
        sched.add_node(node)
        sched.add_node_collection(node, collection)
    sched.schedule()
    return sched, nodes


def _heavy_pending(sched: Any, node: FakeNode) -> list[str]:
    return [scope for scope, unit in sched.assigned_work[node].items()
            if tier_plugin.unit_weight(scope, unit) and not all(unit.values())]


def _complete_one(sched: Any, node: FakeNode) -> str | None:
    """Mark the node's first pending test complete, as a worker's report would; its scope, or None."""
    for scope, unit in list(sched.assigned_work[node].items()):
        pending = [nid for nid, done in unit.items() if not done]
        if pending:
            sched.mark_test_complete(node, sched.registered_collections[node].index(pending[0]))
            return scope
    return None


def test_a_unit_weighs_its_scope_and_its_tests_once_each() -> None:
    lone = "tests/test_social_turn_cost.py::test_a_world_turn_at_day_60_costs_little_and_moves_nothing"
    assert tier_plugin.unit_weight(lone, {lone: False}) == 14          # scope == node id: not counted twice
    group = "tests/test_hue_and_cry.py::measured_living"
    assert tier_plugin.unit_weight(group, {f"tests/test_hue_and_cry.py::test_a@{group}": False}) == 3
    assert tier_plugin.unit_weight("tests/test_light.py::test_x", {"tests/test_light.py::test_x": False}) == 0


@pytest.mark.parametrize("workers", [2, 6])
def test_the_heaviest_units_land_one_per_worker(workers: int, monkeypatch: pytest.MonkeyPatch) -> None:
    sched, nodes = _scheduler(workers, monkeypatch)
    weights = sorted(tiers.HEAVY_UNITS.values(), reverse=True)[:workers]
    first = [max(tier_plugin.unit_weight(s, u) for s, u in sched.assigned_work[n].items()) for n in nodes]
    assert sorted(first, reverse=True) == weights
    assert all(len(_heavy_pending(sched, n)) <= 1 for n in nodes)


def test_no_worker_ever_holds_two_pending_heavy_units(monkeypatch: pytest.MonkeyPatch) -> None:
    sched, nodes = _scheduler(2, monkeypatch)
    for _round in range(400):
        progressed = False
        for node in nodes:
            if _complete_one(sched, node) is not None:
                progressed = True
                assert len(_heavy_pending(sched, node)) <= 1
        if not progressed:
            break
    sent = [i for node in nodes for batch in node.sent for i in batch]
    assert len(sent) == len(set(sent)) == len(_collection())


def test_a_worker_that_finishes_its_heavy_unit_takes_the_longest_heavy_unit_left(
        monkeypatch: pytest.MonkeyPatch) -> None:
    sched, nodes = _scheduler(2, monkeypatch)
    node = nodes[0]
    held = _heavy_pending(sched, node)
    assert len(held) == 1
    left_before = [tier_plugin.unit_weight(s, u) for s, u in sched.workqueue.items() if tier_plugin.unit_weight(s, u)]
    # It drains the light work prefetched behind its heavy unit first (xdist's own prefetch), then
    # the next unit it is dealt is the heaviest left.
    while _heavy_pending(sched, node) in (held, []):
        assert _complete_one(sched, node) is not None
    taken = _heavy_pending(sched, node)
    assert len(taken) == 1
    unit = sched.assigned_work[node][taken[0]]
    assert tier_plugin.unit_weight(taken[0], unit) == max(left_before)


def test_a_crashed_workers_tests_are_sent_again_and_none_is_lost(monkeypatch: pytest.MonkeyPatch) -> None:
    sched, nodes = _scheduler(2, monkeypatch)
    crashed, survivor = nodes
    _complete_one(sched, crashed)
    done_on_crashed = {nid for unit in sched.assigned_work[crashed].values() for nid, done in unit.items() if done}
    assert sched.remove_node(crashed) is not None                       # a pending test: the crash item
    survivor.shutting_down = False
    for _round in range(1000):
        if _complete_one(sched, survivor) is None and not sched.workqueue:
            break
        assert len(_heavy_pending(sched, survivor)) <= 1
    names = sched.registered_collections[survivor]
    on_survivor = [names[i] for batch in survivor.sent for i in batch]
    assert len(on_survivor) == len(set(on_survivor))
    assert set(on_survivor) | done_on_crashed == set(_collection())


def test_another_dist_mode_gets_xdists_own_scheduler() -> None:
    assert tier_plugin.pytest_xdist_make_scheduler(config=_config("load"), log=None) is None


def test_loadgroup_gets_the_heavy_first_scheduler(monkeypatch: pytest.MonkeyPatch) -> None:
    from xdist.scheduler import loadscope

    monkeypatch.setattr(loadscope, "parse_tx_spec_config", lambda config: ["popen"] * 2)
    got = tier_plugin.pytest_xdist_make_scheduler(config=_config(), log=None)
    assert isinstance(got, tier_plugin.HeavyFirstScheduling)
