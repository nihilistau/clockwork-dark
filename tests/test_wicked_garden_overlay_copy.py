"""The Garden's contracts overlay holds its buttons with the engine's own refusal sentence (v0.27.0 T11).

The overlay route sends no sentence, so the client keeps a copy (`HELD` in `ContractsOverlay.jsx`); this
holds the copy equal to `intents.OVERLAY_SCENE_REFUSAL`, so the two cannot drift.
"""
import re
from pathlib import Path

from engine.game import intents

SOURCE = Path(__file__).resolve().parent.parent / "ui" / "src" / "stories" / "wicked-garden" / "parts" / "ContractsOverlay.jsx"


def test_the_clients_held_sentence_is_the_engines_refusal():
    text = SOURCE.read_text(encoding="utf-8")
    match = re.search(r'const HELD = "([^"]+)";', text)
    assert match, "ContractsOverlay.jsx no longer declares HELD"
    assert match.group(1) == intents.OVERLAY_SCENE_REFUSAL
