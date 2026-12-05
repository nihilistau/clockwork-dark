"""
The studio — authoring a story from the browser.

WHAT IT ADDS THAT THE TERMINAL DOES NOT HAVE. `scripts/author.py --promote` is
all-or-nothing and blind: it validates, then moves every draft into the live
tree at once. A drafting model produces content that loads, validates and plays
while doing nothing -- four such shapes were found in one nine-day draft and
are now ungrammatical -- and what remains is a matter of TASTE, which no
validator will ever catch. "Accept this one, rewrite that one, throw the third
away" is the verb that did not exist.

THE SECURITY TESTS ARE NOT DECORATION. This blueprint writes to disk on
request. A studio that can be talked into writing `../../engine/game/state.py`
is remote code execution with a nice front end, so `_safe_path` is tested
harder than anything else here -- including the shapes that are not substrings
anyone would grep for.

Writes that need a live story use ``dev-story``. That directory is the
annotated bench — rewrite it in place, leave it working. A probe file can
land in its items directory and be deleted without touching a playable
story.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from engine.studio.api import _safe_path, studio_blueprint


ROOT = Path(__file__).resolve().parents[1]
BENCH = "dev-story"


@pytest.fixture
def client():
    """A Flask test client with only the studio mounted."""
    from flask import Flask

    app = Flask(__name__)
    app.register_blueprint(studio_blueprint())
    app.config.update(TESTING=True)
    return app.test_client()


@pytest.fixture
def bench(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A private copy of the bench story, for every test that WRITES.

    v0.21.1 T5 fix round 1, found by xdist: these tests wrote probe files
    into the live ``games/dev-story/`` tree, and on another worker
    ``test_validation_is_reported_per_issue`` validated that tree while
    ``studio_probe.yaml`` was in it ("item has no description"). Serially the
    two never overlapped. The studio (``engine.studio.api.GAMES``) and the
    registry (``games_root``, through which ``author.py`` and the validator
    find a story) are pointed at a temp ``games/`` holding only the copy, and
    a manifest's project-relative paths resolve under the temp root.
    """
    import shutil

    from engine.games import manifest, registry
    from engine.studio import api

    games = tmp_path / "games"
    shutil.copytree(ROOT / "games" / BENCH, games / BENCH)
    monkeypatch.setattr(api, "GAMES", games)
    monkeypatch.setattr(registry, "games_root", lambda: games)
    # A manifest's paths are relative to the project root ("games/dev-story/...").
    monkeypatch.setattr(manifest, "project_root", lambda: tmp_path)
    return games / BENCH


# ---------------------------------------------------------------------------
# the rail
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "relative",
    [
        "../../engine/game/state.py",
        "../clockwork-dark/game.yaml",
        "data/../../../etc/passwd",
        "/etc/passwd",
        "C:/Windows/system.ini",
    ],
)
def test_a_path_cannot_escape_the_story(relative: str) -> None:
    """
    `resolve()` then `is_relative_to`, not string matching: `games/x/../../engine`
    contains no `..` a naive check would find once the OS has normalised it,
    and an absolute path contains no `..` at all.
    """
    with pytest.raises(ValueError):
        _safe_path(BENCH, relative)


@pytest.mark.parametrize("relative", ["C:/Windows/system.ini", "C:x", "c:game.yaml", "a\\b", "items\\x.yaml"])
def test_a_backslash_or_drive_is_refused_on_every_platform(relative: str) -> None:
    """
    v0.20.0 T2 (spec §3.4, survey finding 10). On POSIX `C:/Windows/system.ini`
    is a relative path INSIDE the story and `a\\b` a file name, so the
    `resolve()` check alone let them through there; on Windows `C:x` is
    drive-relative and `a\\b` a nested path, both resolving inside. A story
    file named that way cannot be checked out on the other platform, so they
    are refused everywhere, by their spelling.
    """
    with pytest.raises(ValueError):
        _safe_path(BENCH, relative)


@pytest.mark.parametrize(
    "relative",
    ["game.yaml.", "game.yaml ", "con.yaml", "NUL", "data/aux/x.yaml",
     "data/world/locations.yaml.", "data/rules./x.yaml", "./game.yaml"],
)
def test_every_component_is_a_portable_name(relative: str) -> None:
    """
    v0.20.0 T2 re-review, N2: the FILE path, not only the slug, obeys the
    portable-name rule (``engine.names``). Windows strips a trailing dot or
    space, so ``game.yaml.`` resolved inside the story and wrote game.yaml;
    a device name opens a device, not a file.
    """
    with pytest.raises(ValueError, match="portable"):
        _safe_path(BENCH, relative)


@pytest.mark.parametrize(
    "slug",
    ["", "..", "../clockwork-dark", "a/b", ".hidden", "no-such-story",
     # v0.20.0 T2 fix round 1 (review finding 2): a drive is not a slug.
     "C:", "c:", "D:", "C:.", "dev-story\n", "con"],
)
def test_a_bad_slug_is_refused(slug: str) -> None:
    with pytest.raises(ValueError):
        _safe_path(slug, "game.yaml")


def test_a_real_path_resolves() -> None:
    """The green control -- without it every refusal above proves nothing."""
    resolved = _safe_path(BENCH, "game.yaml")
    assert resolved.is_file()
    assert resolved.name == "game.yaml"


# ---------------------------------------------------------------------------
# reading
# ---------------------------------------------------------------------------


def test_every_story_is_listed_with_its_health(client) -> None:
    body = client.get("/api/studio/stories").get_json()
    slugs = {row["slug"] for row in body["stories"]}
    assert {"clockwork-dark", "wicked-garden", "neon-city", "the-long-con", "dev-story"} <= slugs
    from tests.test_validate_bounds import KNOWN_BOUND_DEBT

    for row in body["stories"]:
        # V1's recorded debt (v0.28.0 T3) is an error the studio shows, as it should; nothing else is.
        debt = len([d for d in KNOWN_BOUND_DEBT if d[0] == row["slug"]])
        assert row["health"]["errors"] == debt, f"{row['slug']} is not clean"


def test_a_story_lists_its_editable_files(client) -> None:
    body = client.get(f"/api/studio/story/{BENCH}").get_json()
    paths = {row["path"] for row in body["files"]}
    assert "game.yaml" in paths
    assert any(p.endswith(".md") for p in paths)
    # Never a .py, a .db or a picture: this is a story editor, not a file
    # browser for the machine.
    assert not any(p.endswith(".py") for p in paths)


def test_reading_a_file_returns_it_verbatim(client) -> None:
    body = client.get(f"/api/studio/file?slug={BENCH}&path=game.yaml").get_json()
    assert f"id: {BENCH}" in body["text"]


def test_reading_outside_the_story_is_refused(client) -> None:
    response = client.get(f"/api/studio/file?slug={BENCH}&path=../../launcher.py")
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# writing
# ---------------------------------------------------------------------------


def test_broken_yaml_never_reaches_disk(client, bench: Path) -> None:
    """
    Parsed BEFORE anything touches disk. A syntax error is a 400 and not a
    broken story -- the editor cannot save what the game cannot read.
    """
    original = (bench / "game.yaml").read_text(encoding="utf-8")
    response = client.put(
        "/api/studio/file",
        json={"slug": BENCH, "path": "game.yaml", "text": "id: [unclosed\n"},
    )
    assert response.status_code == 400
    assert "YAML" in response.get_json()["error"]
    assert (bench / "game.yaml").read_text(encoding="utf-8") == original


def test_a_write_reports_the_health_it_caused(client, bench: Path) -> None:
    """
    Validation runs AFTER the write and is reported rather than enforced. A
    story mid-edit is allowed to be briefly wrong; the author has to be told
    that it is.
    """
    path = bench / "README.md"
    # Byte-exact, line endings included: this is a TRACKED file, and a
    # restore that normalised them left it modified after every suite run.
    original = path.read_bytes()
    try:
        body = client.put(
            "/api/studio/file",
            json={"slug": BENCH, "path": "README.md",
                  "text": original.decode("utf-8") + "\n"},
        ).get_json()
        assert body["ok"] is True
        assert body["health"]["errors"] == 0
    finally:
        path.write_bytes(original)
    assert path.read_bytes() == original


def test_writing_outside_the_story_is_refused(client) -> None:
    response = client.put(
        "/api/studio/file",
        json={"slug": BENCH, "path": "../../launcher.py", "text": "print(1)"},
    )
    assert response.status_code == 400


# ---------------------------------------------------------------------------
# validation and the review queue
# ---------------------------------------------------------------------------


def test_validation_is_reported_per_issue(client) -> None:
    body = client.get(f"/api/studio/validate/{BENCH}").get_json()
    assert body["issues"] == []


def test_drafts_carry_their_text(client, bench: Path) -> None:
    """
    A review queue that listed filenames would be a worse `ls`. The point is to
    READ what the model wrote before it becomes part of the story.
    """
    draft = bench / "data" / "drafts" / "item" / "probe.yaml"
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_text("items:\n  probe: {name: Probe}\n", encoding="utf-8")
    try:
        body = client.get(f"/api/studio/drafts/{BENCH}").get_json()
        rows = {row["path"]: row for row in body["drafts"]}
        key = "data/drafts/item/probe.yaml"
        assert key in rows
        assert "Probe" in rows[key]["text"]
        assert rows[key]["kind"] == "item"
    finally:
        draft.unlink(missing_ok=True)


def test_a_draft_can_be_thrown_away(client, bench: Path) -> None:
    draft = bench / "data" / "drafts" / "item" / "reject_me.yaml"
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_text("items:\n  x: {name: X}\n", encoding="utf-8")

    response = client.post(
        "/api/studio/draft/reject",
        json={"slug": BENCH, "path": "data/drafts/item/reject_me.yaml"},
    )
    assert response.status_code == 200
    assert not draft.exists()


def test_only_a_draft_may_be_rejected(client, bench: Path) -> None:
    """
    The counter-control. `reject` deletes, so it must refuse anything that is
    not in a drafts tree -- otherwise it is a delete-any-file endpoint.
    """
    response = client.post(
        "/api/studio/draft/reject",
        json={"slug": BENCH, "path": "game.yaml"},
    )
    assert response.status_code == 400
    assert (bench / "game.yaml").is_file()


def test_a_draft_can_be_kept(client, bench: Path) -> None:
    """
    The verb the studio exists for. One draft becomes a live file; the draft
    itself is gone. Placement is author.py's for that kind, so a second accept
    of the same name cannot silently overwrite.
    """
    draft = bench / "data" / "drafts" / "item" / "studio_probe.yaml"
    live = bench / "data" / "items" / "studio_probe.yaml"
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_text(
        "items:\n  - {id: studio_probe, name: Studio Probe, tags: [tool], value: 1, weight: 0.1}\n",
        encoding="utf-8",
    )
    extras = []
    try:
        response = client.post(
            "/api/studio/draft/accept",
            json={"slug": BENCH, "path": "data/drafts/item/studio_probe.yaml"},
        )
        body = response.get_json()
        assert response.status_code == 200, body
        assert body["ok"] is True
        assert not draft.exists()
        landed = bench / body["live"]
        extras.append(landed)
        assert landed.is_file()
        assert "Studio Probe" in landed.read_text(encoding="utf-8")
        # Never the live tree: another xdist worker validates it meanwhile.
        assert not (ROOT / "games" / BENCH / "data" / "items" / "studio_probe.yaml").exists()
    finally:
        draft.unlink(missing_ok=True)
        live.unlink(missing_ok=True)
        for path in extras:
            path.unlink(missing_ok=True)


def test_only_a_draft_may_be_accepted(client, bench: Path) -> None:
    """Accept is a move. A live file must not be a source it can consume."""
    original = (bench / "game.yaml").read_text(encoding="utf-8")
    response = client.post(
        "/api/studio/draft/accept",
        json={"slug": BENCH, "path": "game.yaml"},
    )
    assert response.status_code == 400
    assert (bench / "game.yaml").read_text(encoding="utf-8") == original


def test_drafts_are_invisible_to_validation(client, bench: Path) -> None:
    """
    A half-finished draft must not fail the build. `DRAFTS_DIRNAME` is skipped
    by every loader and by the validator until a promote moves it.
    """
    draft = bench / "data" / "drafts" / "item" / "nonsense.yaml"
    draft.parent.mkdir(parents=True, exist_ok=True)
    draft.write_text("items:\n  broken: {tags: [not-a-real-tag]}\n", encoding="utf-8")
    try:
        assert client.get(f"/api/studio/validate/{BENCH}").get_json()["issues"] == []
    finally:
        draft.unlink(missing_ok=True)
