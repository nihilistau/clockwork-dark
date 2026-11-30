"""HeavyFirstScheduling (spec §10.1): heavy units longest first, one per worker while light work lasts.

The fake workers follow xdist 3.8.0's worker rule (``remote.py``, ``run_one_test``): a worker runs the
item at the front of its queue only once ANOTHER index, or the shutdown marker, has reached it, because
it reads ``nextitem`` before it runs the current one. So a scheduler that leaves a worker holding a
single pending test with nothing behind it, and never shuts it down, hangs the run (fix round 1, C1).
``_drive`` runs that model to the end and fails on a stall; the controller's ``triggershutdown`` is
modelled as a shutdown of every node once ``tests_finished``.
"""

from __future__ import annotations

from collections import deque
from types import SimpleNamespace
from typing import Any

import pytest

from tests import tier_plugin, tiers


class FakeNode:
    def __init__(self, name: str) -> None:
        self.gateway = SimpleNamespace(id=name)
        self.sent: list[list[int]] = []
        self.queue: deque[int] = deque()
        self.shutting_down = False

    def send_runtest_some(self, indices: list[int]) -> None:
        self.sent.append(list(indices))
        self.queue.extend(indices)

    def shutdown(self) -> None:
        self.shutting_down = True

    def can_run(self) -> bool:
        """xdist's worker rule: the front item runs once a next index or the shutdown is queued."""
        return len(self.queue) >= 2 or (bool(self.queue) and self.shutting_down)


def _config(dist: str = "loadgroup") -> Any:
    return SimpleNamespace(option=SimpleNamespace(dist=dist, loadscopereorder=True))


def _heavy_ids() -> list[str]:
    heavy = list(tiers.HEAVY_UNITS)
    return [h if "[" in h or "::test_" in h else f"{h.split('::')[0]}::test_x@{h}" for h in heavy]


def _collection() -> list[str]:
    light = [f"tests/test_light_{i}.py::test_{j}" for i in range(30) for j in range(5)]
    groups = [f"tests/test_group_{i}.py::test_{j}@tests/test_group_{i}.py::fx" for i in range(10) for j in range(12)]
    return light + groups + _heavy_ids()


def _scheduler(workers: int, monkeypatch: pytest.MonkeyPatch,
               collection: list[str] | None = None) -> tuple[Any, list[FakeNode]]:
    from xdist.scheduler import loadscope

    # `LoadScopeScheduling.__init__` sizes itself from `parse_tx_spec_config(config)`.
    monkeypatch.setattr(loadscope, "parse_tx_spec_config", lambda config: ["popen"] * workers)
    sched = tier_plugin.HeavyFirstScheduling(_config())
    nodes = [FakeNode(f"gw{i}") for i in range(workers)]
    collection = _collection() if collection is None else collection
    for node in nodes:
        sched.add_node(node)
        sched.add_node_collection(node, collection)
    sched.schedule()
    return sched, nodes


def _heavy_pending(sched: Any, node: FakeNode) -> list[str]:
    return [scope for scope, unit in sched.assigned_work.get(node, {}).items()
            if tier_plugin.unit_weight(scope, unit) and not all(unit.values())]


def _light_queued(sched: Any) -> bool:
    return any(not tier_plugin.unit_weight(s, u) for s, u in sched.workqueue.items())


def _step(sched: Any, node: FakeNode) -> str | None:
    """The node runs its front test if xdist's worker would; that test's node id, or None."""
    if not node.can_run():
        return None
    index = node.queue.popleft()
    sched.mark_test_complete(node, index)
    return sched.registered_collections[node][index]


def _drive(sched: Any, nodes: list[FakeNode], limit: int = 5000) -> list[str]:
    """Run the model to the end: every node steps while it can; a finished run shuts every node down.
    Returns the node ids run, in order; fails on a stall (no node can run, tests still queued)."""
    ran: list[str] = []
    for _ in range(limit):
        progressed = False
        for node in nodes:
            nodeid = _step(sched, node)
            if nodeid is not None:
                ran.append(nodeid)
                progressed = True
                if _light_queued(sched):
                    assert len(_heavy_pending(sched, node)) <= 1, "two heavy units while light work waits"
        if sched.tests_finished:
            for node in nodes:
                node.shutdown()                       # DSession.triggershutdown
        if not progressed and not any(n.can_run() for n in nodes):
            break
    stuck = {n.gateway.id: list(n.queue) for n in nodes if n.queue}
    assert not stuck and not sched.workqueue, f"stalled: queued {stuck}, {len(sched.workqueue)} units unsent"
    return ran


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


@pytest.mark.parametrize("workers", [2, 6])
def test_the_whole_collection_runs_to_the_end_each_test_once(workers: int, monkeypatch: pytest.MonkeyPatch) -> None:
    """Under xdist's worker rule, with no two pending heavy units on a worker while light work waits."""
    sched, nodes = _scheduler(workers, monkeypatch)
    ran = _drive(sched, nodes)
    assert sorted(ran) == sorted(_collection())
    sent = [i for node in nodes for batch in node.sent for i in batch]
    assert len(sent) == len(set(sent)) == len(_collection())


@pytest.mark.parametrize("workers", [2, 6])
def test_heavy_only_work_runs_to_the_end(workers: int, monkeypatch: pytest.MonkeyPatch) -> None:
    """C1: with no light unit at all (a heavy-only selection, or the tail of a run), a worker holding
    one heavy test must still be given the next, or it never runs it and the run hangs."""
    sched, nodes = _scheduler(workers, monkeypatch, _heavy_ids())
    assert sorted(_drive(sched, nodes)) == sorted(_heavy_ids())


def test_three_lone_heavy_tests_on_two_workers_run_to_the_end(monkeypatch: pytest.MonkeyPatch) -> None:
    """C1's own shape: a file of three heavy parametrized tests, two workers."""
    ids = [f"tests/test_big.py::test_day_180[{p}]" for p in ("a", "b", "c")]
    monkeypatch.setattr(tiers, "HEAVY_UNITS", {ids[0]: 35, ids[1]: 31, ids[2]: 12})
    sched, nodes = _scheduler(2, monkeypatch, ids)
    assert sorted(_drive(sched, nodes)) == sorted(ids)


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
        assert _step(sched, node) is not None
    taken = _heavy_pending(sched, node)
    assert len(taken) == 1
    unit = sched.assigned_work[node][taken[0]]
    assert tier_plugin.unit_weight(taken[0], unit) == max(left_before)


def test_a_crashed_workers_tests_are_sent_again_and_none_is_lost(monkeypatch: pytest.MonkeyPatch) -> None:
    sched, nodes = _scheduler(2, monkeypatch)
    crashed, survivor = nodes
    first = _step(sched, crashed)
    assert first is not None
    assert sched.remove_node(crashed) is not None                       # a pending test: the crash item
    ran = _drive(sched, [survivor])
    assert len(ran) == len(set(ran))
    assert set(ran) | {first} == set(_collection())


def test_a_crashed_workers_heavy_unit_goes_back_ahead_of_the_light_work(monkeypatch: pytest.MonkeyPatch) -> None:
    """M3: xdist's ``remove_node`` re-queues at the BACK; the heavy unit is dealt before light work."""
    sched, nodes = _scheduler(2, monkeypatch)
    crashed, survivor = nodes
    held = _heavy_pending(sched, crashed)
    assert len(held) == 1
    sched.remove_node(crashed)
    heavy_left = [s for s, u in sched.workqueue.items() if tier_plugin.unit_weight(s, u)]
    queue = list(sched.workqueue)
    assert held[0] in queue
    assert queue[:len(heavy_left)] == heavy_left                         # every heavy unit ahead of the light


def test_another_dist_mode_gets_xdists_own_scheduler() -> None:
    assert tier_plugin.pytest_xdist_make_scheduler(config=_config("load"), log=None) is None


def test_loadgroup_gets_the_heavy_first_scheduler(monkeypatch: pytest.MonkeyPatch) -> None:
    from xdist.scheduler import loadscope

    monkeypatch.setattr(loadscope, "parse_tx_spec_config", lambda config: ["popen"] * 2)
    got = tier_plugin.pytest_xdist_make_scheduler(config=_config(), log=None)
    assert isinstance(got, tier_plugin.HeavyFirstScheduling)


def test_an_xdist_the_copied_schedule_was_not_checked_against_gets_xdists_own(
        monkeypatch: pytest.MonkeyPatch) -> None:
    """M1: ``schedule`` copies xdist 3.8's steps; under another minor the hook stands down."""
    import xdist

    assert xdist.__version__.startswith(tier_plugin.XDIST_CHECKED), (
        f"pytest-xdist {xdist.__version__}: re-check HeavyFirstScheduling.schedule against its "
        f"loadscope.py, then add the version to tier_plugin.XDIST_CHECKED")
    monkeypatch.setattr(xdist, "__version__", "9.9.0")
    assert tier_plugin.pytest_xdist_make_scheduler(config=_config(), log=None) is None
