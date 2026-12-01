"""
The deck-story walker and the ``--game`` dispatch in scripts/simulate.py.

One story is walked:

    the deck TEMPLATE   scaffolded fresh by scripts/new_story.py into a temp
                        games root (the ``story_root`` seam from
                        tests/test_new_story.py), because the template is the
                        first thing a new author simulates and it must come
                        out of the box with every ending reachable.

    wicked-garden, the shipped deck story, is no longer walked here (v0.27.0
    T1): its chapters follow played flags and end with a night, which
    ``deck.draw`` cannot pass. The walker refuses it (exit 2, pointing at
    ``scripts/simulate_garden.py``), and ``scripts/simulate.py --game
    wicked-garden`` runs that harness instead (v0.27.0 T10).

THE LOADER-ROOT SEAM. The structural loaders (decks, clocks, threads, endings,
epilogues) resolve their config paths against the REPO root via a module-level
``_ROOT`` -- which is exactly right in production and wrong for a story
scaffolded into a temp directory. Each of those five constants is monkeypatched
to the temp root here, which is the narrowest possible redirection: the loaders
themselves, the predicate grammar and the effect dispatcher all run unpatched.

Budgets are deliberately small (a handful of runs, a short day budget): this
file proves the walker works and is deterministic, not that any story is
balanced. The 200-run coverage numbers belong to the CLI.

Version: v0.1.0 [2026-08-14]
"""

from __future__ import annotations

import importlib.util
import json
import pathlib
import sys

import pytest

from engine.games import registry

_SCRIPTS = pathlib.Path(__file__).resolve().parents[1] / "scripts"


def _load_script(name: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, _SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    # Registered BEFORE exec: @dataclass resolves string annotations through
    # sys.modules[cls.__module__], which must exist while the module body runs.
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


simulate_decks = _load_script("simulate_decks")
new_story = _load_script("new_story")


# ---------------------------------------------------------------------------
# fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def template_story(tmp_path, monkeypatch):
    """
    A freshly scaffolded deck-template story, discoverable AND loadable.

    The registry seam is tests/test_new_story.py's; the loader-root seam is
    this file's own (see the module docstring).
    """
    (tmp_path / "games").mkdir()
    (tmp_path / "data").mkdir()
    monkeypatch.setattr("engine.games.manifest.project_root", lambda: tmp_path)
    monkeypatch.setattr("engine.games.registry.project_root", lambda: tmp_path)
    for module in (
        "engine.content.deck",
        "engine.game.clocks",
        "engine.game.threads",
        "engine.game.endings",
        "engine.game.epilogue",
    ):
        monkeypatch.setattr(f"{module}._ROOT", tmp_path)

    new_story.scaffold("probe-deck", template="deck", games_root=tmp_path / "games")
    registry.activate("probe-deck")
    try:
        yield
    finally:
        registry.deactivate()


REPORT_KEYS = {
    "config",
    "days",
    "steps",
    "passes",
    "endings",
    "epilogues",
    "clocks",
    "threads",
    "cards",
    "orphans",
    "forced_scenes",
    "meters",
    "errors",
    "error_count",
    "acceptance",
}


# ---------------------------------------------------------------------------
# the template: the authoring loop's day-one story
# ---------------------------------------------------------------------------


def test_the_template_walk_produces_the_full_report_shape(template_story):
    report = simulate_decks.simulate_deck_story(runs=4, seed=7, max_days=10)
    assert set(report) == REPORT_KEYS
    assert report["config"]["game"] == "probe-deck"
    assert report["config"]["decks"] == ["day_one"]
    assert report["config"]["fail_forward"] == "the_long_stay"
    # Every run locks something and gets its cards: the template's promise.
    assert sum(report["endings"]["locked"].values()) == 4
    assert report["epilogues"]["rendered_runs"] == 4
    assert report["error_count"] == 0, report["errors"]


def test_every_template_ending_is_reachable_within_the_default_budget(template_story):
    """
    The acceptance metric the template must pass on day one: a scaffold whose
    gated ending cannot be reached teaches every new author that a dead card
    is normal, which is the one lesson a template must never teach.
    """
    report = simulate_decks.simulate_deck_story(runs=12, seed=3, max_days=20)
    assert report["endings"]["unreachable"] == [], (
        f"template endings never reachable: {report['endings']['unreachable']}"
    )
    # And the walk actually travelled: the gated ending needs favor the deck
    # only pays out over repeated chapters, so passes must be > 1 somewhere.
    assert report["passes"]["max"] > 1


def test_the_template_clock_can_go_unfired_without_crashing(template_story):
    """
    A one-run walk in which the suspicion clock may never cross a threshold
    -- the 'clocks that never fire' case the report must survive, reporting
    a rate rather than raising.
    """
    report = simulate_decks.simulate_deck_story(runs=1, seed=11, max_days=4)
    assert "suspicion" in report["clocks"]
    for row in report["clocks"]["suspicion"]["beats"].values():
        assert 0.0 <= row["fire_rate"] <= 1.0
    assert report["error_count"] == 0, report["errors"]


# ---------------------------------------------------------------------------
# the walker's generic properties, on the template (v0.27.0 T1: they were
# asserted on the Garden, which the walker no longer walks; its own counts --
# 23 endings, its card total -- are reported by scripts/simulate_garden.py)
# ---------------------------------------------------------------------------


def test_a_template_walk_is_clean_and_reports_its_declared_universe(template_story):
    report = simulate_decks.simulate_deck_story(runs=5, seed=42)
    assert report["error_count"] == 0, report["errors"]
    # The declared universe, read back through the real loaders.
    assert report["config"]["declared_endings"] >= 1
    assert report["config"]["decks"] == ["day_one"]
    assert sum(report["endings"]["locked"].values()) == 5
    assert report["epilogues"]["rendered_runs"] == 5
    assert report["epilogues"]["endings_without_row"] == []
    # A clock the walk may or may not fire is REPORTED, never omitted.
    assert "suspicion" in report["clocks"]
    assert report["cards"]["day_one"]["dealt"], "the template's deck was never walked"


def test_a_template_walk_replays_the_same_seed_to_the_same_json(template_story):
    """Determinism is the whole warrant for acting on the walker's numbers."""
    first = simulate_decks.simulate_deck_story(runs=3, seed=42)
    second = simulate_decks.simulate_deck_story(runs=3, seed=42)
    assert json.dumps(first, sort_keys=True) == json.dumps(second, sort_keys=True)


def test_a_template_walk_on_a_different_seed_is_a_different_run(template_story):
    first = simulate_decks.simulate_deck_story(runs=2, seed=42)
    second = simulate_decks.simulate_deck_story(runs=2, seed=1042)
    assert json.dumps(first, sort_keys=True) != json.dumps(second, sort_keys=True)


# ---------------------------------------------------------------------------
# the dispatcher
# ---------------------------------------------------------------------------


def test_the_deck_walker_refuses_the_garden_and_points_at_its_harness(capsys):
    """
    v0.27.0 T10 (carried from T1): ``scripts/simulate_decks.py --game
    wicked-garden`` walked the prologue and stopped, with no word of why: the
    Garden's chapters follow played flags and end with a night, which the
    walker's ``deck.draw`` cannot pass. It now exits 2 and points at the
    Garden's own harness, and ``simulate_deck_story`` refuses the same story
    when it is the one already active. (``scripts/simulate.py --game
    wicked-garden`` dispatches to that harness: tests/test_simulate_thief.py.)
    """
    try:
        code = simulate_decks.main(["--game", "wicked-garden", "--runs", "1", "--json"])
        assert code == 2
        captured = capsys.readouterr()
        assert captured.out == ""
        assert "scripts/simulate_garden.py" in captured.err
        registry.activate("wicked-garden")
        with pytest.raises(ValueError, match="simulate_garden.py"):
            simulate_decks.simulate_deck_story(runs=1)
    finally:
        registry.deactivate()


def test_simulate_py_refuses_a_graph_story_it_cannot_play(capsys):
    """
    dev-story declares quests, so it is graph-shaped -- and the policies walk
    Edgewood ids it does not have. The refusal must say whose fault that is.
    """
    simulate = _load_script("simulate")
    try:
        with pytest.raises(SystemExit) as excinfo:
            simulate.main(["--game", "dev-story", "--turns", "1"])
    finally:
        registry.deactivate()
    assert excinfo.value.code == 2
    assert "flagship-owned" in capsys.readouterr().err


def test_shape_detection_reads_the_manifests_not_the_slugs():
    simulate = _load_script("simulate")
    assert simulate.story_shape(registry.get("clockwork-dark")) == "graph"
    assert simulate.story_shape(registry.get("wicked-garden")) == "deck"
    assert simulate.story_shape(registry.get("dev-story")) == "graph"


# ---------------------------------------------------------------------------
# Shipped-game acceptance
# ---------------------------------------------------------------------------

# The Garden is measured by scripts/simulate_garden.py from v0.27.0 T10: its
# chapters are gated on played flags, which `deck.draw` cannot pass.
# (SHIPPED_DECK_ALLOWANCES and the two tests parametrised over it -- the
# unreachable-endings/orphan-cards ratchet and the forced-scene promise -- held
# the Garden alone, so they left with it rather than stand over an empty dict.)
