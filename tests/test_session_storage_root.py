"""v0.27.0 T14 (review finding 3): the session's storage root outlives every test's own monkeypatch.

`pytest_configure` exports `CLOCKWORK_DATA_DIR` as the session's temp root so a module-, class- or
session-scoped fixture, set up before any test's redirect, never resolves the owner's real `data/`.
A test's `monkeypatch` is set up BEFORE `_no_test_writes_real_saves` (autouse fixtures run in name
order, and `_no_real_grok_cli` requests it), so it is torn down AFTER the redirect and restores what
IT saw: "unset" in a `default_storage_root` test (the local-mode golden), the per-test guard
directory in any other. Before T14 that value stayed for the rest of the worker, and
`tests/test_simulate_thief.py`'s module fixtures drew HUE & CRY's opening plate into the owner's
`data/media/images/`. `tests/conftest.py::pytest_runtest_teardown` now puts the session root back
after every test.

The tests run in file order on one worker (`_one_worker`, a shared module fixture) and write
nothing: each only reads the variable. `_CONFIG_DIR` is a temp directory in each of them, and the
home directory's `mcp.json` and the model endpoints are held by the conftest's autouse guards.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Iterator, Optional

import pytest

from tests.conftest import session_data_dir

ENV = "CLOCKWORK_DATA_DIR"


@pytest.fixture(scope="module")
def _one_worker() -> None:
    """Shared by every test here, so xdist deals the file to one worker, in order."""


@pytest.fixture(autouse=True)
def _config_in_tmp(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    import engine.config as config

    monkeypatch.setattr(config, "_CONFIG_DIR", tmp_path / "config")
    monkeypatch.setattr(config, "_instance", None)
    yield


@pytest.fixture(scope="module")
def seen_after_a_default_root_test() -> Optional[str]:
    return os.environ.get(ENV)


@pytest.fixture(scope="module")
def seen_after_a_delenv() -> Optional[str]:
    return os.environ.get(ENV)


@pytest.mark.default_storage_root
def test_a_default_root_test_sets_the_root_through_its_monkeypatch(
    _one_worker: None, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert ENV not in os.environ                               # the marker's opt-out
    monkeypatch.setenv(ENV, str(tmp_path / "data"))            # as tests/local_golden.py does


def test_a_module_fixture_after_it_sees_the_session_root(
    _one_worker: None, seen_after_a_default_root_test: Optional[str], pytestconfig: pytest.Config
) -> None:
    assert session_data_dir(pytestconfig)
    assert seen_after_a_default_root_test == session_data_dir(pytestconfig)


def test_a_plain_test_deletes_the_root_through_its_monkeypatch(
    _one_worker: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    assert os.environ.get(ENV)                                 # the per-test redirect
    monkeypatch.delenv(ENV)


def test_a_module_fixture_after_that_sees_the_session_root(
    _one_worker: None, seen_after_a_delenv: Optional[str], pytestconfig: pytest.Config
) -> None:
    assert seen_after_a_delenv == session_data_dir(pytestconfig)
