"""Item 4's cost, bounded by steps and measured in time (spec §5.5).

The step count is exact everywhere: three forks x 7 days x 24 / 2.0 = 252 for a flagship
candidate. The p95 over 20 candidates is always printed; it is asserted under 750 ms only with
`CLOCKWORK_FORK_COST_BOUND=1` (plan review M10: this workstation's stalls would make a wall-clock
bound flaky inside the release's one `full` run).
"""

from __future__ import annotations

import os
import time

import pytest

from engine.games import registry

pytestmark = pytest.mark.slow

BOUND_MS = 750.0


def _candidate(seed: int) -> tuple[int, float]:
    """One flagship candidate built by hand: the taken road and two roads not taken, stepped 7 days."""
    from engine.game import counterfactuals, fork, intents
    from engine.game.procgen import new_game_state
    from engine.memory.ledger import StoryLedger

    registry.activate("clockwork-dark")
    state = new_game_state(seed=seed)
    roads = intents.find_verb(intents.legal_intents(state), "travel").targets
    assert len(roads) >= 3, roads
    days = counterfactuals.spec()["horizon_days"]
    started = time.perf_counter()
    pre = fork.capture(state, StoryLedger())
    steps = 0
    forks = []
    for road in roads[:3]:
        fk = fork.fork(pre)
        fork.apply_intent(fk, {"action": "travel", "target": road})
        steps += fork.step(fk, days)
        forks.append(fk)
    for other in forks[1:]:
        fork.score(fork.diff(forks[0], other))
    return steps, (time.perf_counter() - started) * 1000.0


@pytest.mark.parametrize("seed", [5, 7, 1234])
def test_a_flagship_candidate_takes_exactly_252_steps(seed: int) -> None:
    steps, _ms = _candidate(seed)
    assert steps == 252


def test_the_p95_is_reported_and_bounded_on_request(capsys) -> None:
    times = sorted(_candidate(seed)[1] for seed in range(20))
    p95 = times[int(round(0.95 * (len(times) - 1)))]
    median = times[len(times) // 2]
    with capsys.disabled():
        print(f"\n[fork cost] flagship candidate over 20 seeds: median {median:.0f} ms, p95 {p95:.0f} ms")
    if os.environ.get("CLOCKWORK_FORK_COST_BOUND") == "1":
        assert p95 < BOUND_MS, f"p95 {p95:.0f} ms over {BOUND_MS:.0f} ms"
