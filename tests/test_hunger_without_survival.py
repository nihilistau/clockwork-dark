"""
Does a story with no `survival.yaml` tell its narrator the player is hungry? (v0.29.0 spec §6.3, Q4.)
`survival.tick` accrues hunger at the engine default for such a story (engine/game/survival.py:180), and
`prompts._condition_block` names it. Measured by plan T0 over at least one in-game week; a positive result
goes to the owner as a separate v0.29.x patch and is NOT fixed in v0.29.0.
"""

from __future__ import annotations

import json
import os
from typing import Any

import pytest

MEASURE = os.environ.get("CLOCKWORK_HUNGER_MEASURE") == "1"
WEEK_HOURS = 168.0
MAX_TURNS = 300

#: Filled from the first printed run (plan T0 step 7).
#: Measured at v0.28.0's tree. Both stories reach the week by `advance_time` (the stub's choices carry no intent,
#: so 300 turns move the clock only by the background tick): the figures are the raw clock's, with no rest or
#: meal between. Both say "hungry" on day 2 and "starving" on day 3.
MEASURED: dict[str, dict[str, Any]] = {
    "wicked-garden": {"hungry_day": 2, "reached_by": "hours", "starving_day": 3, "turns": 300},
    "dev-story": {"hungry_day": 2, "reached_by": "hours", "starving_day": 3, "turns": 300},
}

STUB_TURN = json.dumps({"narration": "The moment holds. Nothing in the room moves that you did not move yourself, "
                                     "and the air carries the small sounds of a place going on without you. " * 2,
                        "choices": [{"id": "a", "text": "Go on"}, {"id": "b", "text": "Wait"}]})


def _first_choice(update: Any) -> str:
    """The first choice the last turn offered (a dealt card's beats arrive as choices), else a stub line."""
    choices = list((update or {}).get("choices") or []) if isinstance(update, dict) else []
    if choices:
        c = choices[0]
        text = c.get("text") if isinstance(c, dict) else c
        if text:
            return str(text)
    return "Go on"


def measure(slug: str) -> dict[str, Any]:
    from engine.agents import prompts
    from engine.game.clock import advance_time
    from engine.scenes.default_state import SessionStore, run_turn
    from tests.flagship_overhaul_recorder import active

    with active(slug):
        session = SessionStore().create(seed=7, llm_fn=lambda m, **k: STUB_TURN)
        state = session.engine.state
        start = float(state.world_clock_hours)
        hungry: Any = None
        starving: Any = None
        turns = 0
        update: Any = None

        def read() -> None:
            nonlocal hungry, starving
            block = prompts._condition_block(session.engine.state)
            day = session.engine.state.world_day
            if "starving" in block and starving is None:
                starving = day
            if "hungry" in block and hungry is None:
                hungry = day

        while turns < MAX_TURNS and session.engine.state.world_clock_hours - start < WEEK_HOURS:
            update = run_turn(session, f"The player chooses: {_first_choice(update)}")
            turns += 1
            read()
        reached_by = "turns"
        if session.engine.state.world_clock_hours - start < WEEK_HOURS:
            reached_by = "hours"
            while session.engine.state.world_clock_hours - start < WEEK_HOURS:
                advance_time(session.engine.state, 1.0)
                read()
        return {"hungry_day": hungry, "starving_day": starving, "reached_by": reached_by, "turns": turns}


@pytest.mark.parametrize("slug", ["wicked-garden", "dev-story"])
def test_a_story_with_no_survival_file_tells_its_narrator_the_player_is_hungry(slug: str) -> None:
    got = measure(slug)
    if MEASURE:
        # Fails on purpose: a failure's message is the one text the runner's log always carries.
        pytest.fail(f"HUNGER_MEASURED {slug} {json.dumps(got, sort_keys=True)}", pytrace=False)
    assert got == MEASURED[slug]
