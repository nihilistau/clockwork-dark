"""`scripts/simulate_social.py`'s command line (v0.26.0 T1, spec §3.5): `--voice corpus` is accepted, and the
default voice is unchanged. No simulation runs here (`_main` is replaced)."""

from __future__ import annotations

import json
import types

import pytest

import scripts.simulate_social as sim


def _args(monkeypatch, tmp_path, argv: list[str]):
    seen = []
    monkeypatch.setenv("CLOCKWORK_DATA_DIR", str(tmp_path))
    monkeypatch.setattr(sim, "_main", lambda args: seen.append(args) or 0)
    assert sim.main(argv) == 0
    return seen[0]


def test_the_parser_accepts_the_corpus_voice(monkeypatch, tmp_path) -> None:
    assert _args(monkeypatch, tmp_path, ["--voice", "corpus"]).voice == "corpus"


def test_the_default_voice_is_unchanged(monkeypatch, tmp_path) -> None:
    assert _args(monkeypatch, tmp_path, []).voice == sim.DEFAULT_VOICE == "neutral_model"
    assert sim.CORPUS_VOICE not in sim.VOICES                      # so never in --voice all, never a band's
    assert type(sim.llm_for(sim.DEFAULT_VOICE)) is sim.StubVoice


def test_an_unknown_voice_is_still_refused(monkeypatch, tmp_path) -> None:
    with pytest.raises(SystemExit):
        _args(monkeypatch, tmp_path, ["--voice", "nobody"])


def test_the_corpus_voice_writes_corpus_rows_on_its_own_stream() -> None:
    voice = sim.llm_for(sim.CORPUS_VOICE)
    assert isinstance(voice, sim.CorpusVoice)
    voice.state = types.SimpleNamespace(rng_seed=7, rng_counters={})
    texts = [json.loads(voice([], {}))["bubbles"][0]["text"] for _ in range(20)]
    assert set(texts) <= set(voice.texts) and len(set(texts)) > 1
    assert voice.state.rng_counters == {sim.CORPUS_STREAM: 20}
