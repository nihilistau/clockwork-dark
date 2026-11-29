"""
Whether this context is driving a fork (v0.26.0 item 4, spec §5.1). A leaf module: the clock's hot
path reads `FORKING` once per call, and every guarded side effect calls `guard`.

Version: v0.1.0 [2026-11-16]
"""

from __future__ import annotations

from contextvars import ContextVar

#: True inside `fork.forking()`. Per context, never a module bool (AGENTS.md, module state).
FORKING: ContextVar[bool] = ContextVar("clockwork_forking", default=False)


class ForkEscaped(RuntimeError):
    """A fork reached a session-reached side effect: a bug, turned into a failed test."""


def guard(site: str) -> None:
    """Raise `ForkEscaped` when called inside a fork; nothing otherwise."""
    if FORKING.get():
        raise ForkEscaped(f"a fork reached {site}")


def survival_held() -> bool:
    """Survival and the death check are held for a forked state (spec §5.2 trap 1)."""
    return FORKING.get()
