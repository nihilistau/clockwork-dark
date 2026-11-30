"""
The per-model compliance report (v0.26.0 item 6, spec §7.3).

Reads the compliance records (``<storage root>/telemetry/compliance*.jsonl*``,
or ``--path DIR``; ``engine/telemetry/compliance.py``) and prints one row per
group -- by default per role, profile and model -- of how well each model kept
the engine's contract: the grammar held, an intent declared and honoured, the
evaluator passed, a voiced reply agreed with the engine's facts, a scene's
prose with its checks, and what the retry nets cost. MECHANICAL agreement
only: nothing here judges what a model wrote (rule 12), and the records hold
no play text to judge.

It runs no model and writes nothing. A line that is not a JSON object is
skipped and counted in the footer.

    python scripts/compliance_report.py
    python scripts/compliance_report.py --story clockwork-dark --by model
    python scripts/compliance_report.py --since 2026-11-01 --role texter --json

Version: v0.1.0 [2026-11-30]
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Iterator, Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

#: The fields a report may group by.
GROUP_FIELDS: tuple[str, ...] = ("role", "profile", "model", "provider", "story")
DEFAULT_BY = "role,profile,model"
#: The evaluator's subscores a ``turn`` record keeps.
SUBSCORES: tuple[str, ...] = (
    "overall", "tone", "lore", "no_hallucinated_mechanics", "length", "valid_json", "choices", "cast", "continuity",
)
#: The columns of the text table, in order: (heading, key in a row).
COLUMNS: tuple[tuple[str, str], ...] = (
    ("calls", "calls"),
    ("turns", "turns"),
    ("replies", "replies"),
    ("scenes", "scenes"),
    ("schema", "schema_pass"),
    ("valid", "turn_schema_valid"),
    ("eval", "evaluator_pass"),
    ("retry", "retries_mean"),
    ("r.p95", "retries_p95"),
    ("fallbk", "fallback_rate"),
    ("refuse", "refusal_rate"),
    ("noint", "choices_without_intent"),
    ("1st", "reply_first_pass"),
    ("corr", "reply_corrected"),
    ("drop", "reply_dropped"),
    ("r.fb", "reply_fallback"),
    ("scene1", "scene_first_pass"),
    ("starve", "starved"),
    ("net", "net_fired"),
    ("p50ms", "latency_p50"),
    ("p95ms", "latency_p95"),
    ("tok", "tokens_out_mean"),
    ("think", "reasoning_share"),
)


def default_path() -> Path:
    """``<storage root>/telemetry`` (the configured root; ``CLOCKWORK_DATA_DIR`` beats it)."""
    from engine.persistence.storage import data_root

    return Path(data_root()) / "telemetry"


def record_files(directory: Path) -> list[Path]:
    """Every ``compliance*.jsonl*`` file under ``directory`` (the salt is not one)."""
    return sorted(
        p for p in Path(directory).glob("compliance*.jsonl*") if p.is_file() and not p.name.endswith(".salt")
    )


def read_records(files: Iterable[Path], counts: Counter) -> Iterator[dict[str, Any]]:
    """Each record, line by line; a line that is no JSON object counts as ``malformed``."""
    for path in files:
        counts["files"] += 1
        with open(path, "r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    counts["malformed"] += 1
                    continue
                if not isinstance(row, dict):
                    counts["malformed"] += 1
                    continue
                counts["records"] += 1
                yield row


def _since_ts(text: Optional[str]) -> Optional[float]:
    if not text:
        return None
    day = _dt.date.fromisoformat(text)
    return _dt.datetime(day.year, day.month, day.day, tzinfo=_dt.timezone.utc).timestamp()


def percentile(values: list[int], pct: int) -> Optional[int]:
    """The nearest-rank ``pct``-th percentile of whole numbers (sorted and indexed: no floating maths)."""
    if not values:
        return None
    ordered = sorted(values)
    rank = (pct * len(ordered) + 99) // 100
    return ordered[min(len(ordered), max(1, rank)) - 1]


def _share(part: int, whole: int) -> Optional[float]:
    return round(part / whole, 3) if whole else None


def _mean(values: list[float]) -> Optional[float]:
    return round(sum(values) / len(values), 3) if values else None


def _top(counter: Counter, n: int = 3) -> list[list[Any]]:
    return [[name, count] for name, count in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))[:n]]


class Group:
    """What one group's records add up to."""

    def __init__(self, key: dict[str, Any]) -> None:
        self.key = key
        self.calls: list[dict[str, Any]] = []
        self.turns: list[dict[str, Any]] = []
        self.replies: list[dict[str, Any]] = []
        self.scenes: list[dict[str, Any]] = []

    def add(self, row: dict[str, Any]) -> None:
        bucket = {"call": self.calls, "turn": self.turns, "reply": self.replies, "scene": self.scenes}.get(
            str(row.get("kind"))
        )
        if bucket is not None:
            bucket.append(row)

    def summary(self) -> dict[str, Any]:
        out: dict[str, Any] = dict(self.key)
        calls, turns, replies, scenes = self.calls, self.turns, self.replies, self.scenes
        out.update(calls=len(calls), turns=len(turns), replies=len(replies), scenes=len(scenes))

        # Over the calls that carried a grammar (rung 1 or 2) and came back with an answer (review M4): a
        # rung-3 call, an error and an unreachable server say nothing about a schema.
        grammared = [c for c in calls if int(c.get("rung") or 3) < 3 and c.get("outcome") in ("ok", "unparsed", "starved")]
        out["schema_pass"] = _share(sum(1 for c in grammared if c.get("outcome") != "unparsed"), len(grammared))
        out["turn_schema_valid"] = _share(sum(1 for t in turns if t.get("schema_valid")), len(turns))

        evaluations = [t.get("evaluation") for t in turns if isinstance(t.get("evaluation"), dict)]
        out["evaluator_pass"] = _share(sum(1 for e in evaluations if e.get("passed")), len(evaluations))
        out["subscores"] = {
            name: _mean([float(e[name]) for e in evaluations if isinstance(e.get(name), (int, float))])
            for name in SUBSCORES
        }
        retries = [int(t.get("retries") or 0) for t in turns]
        out["retries_mean"] = _mean([float(r) for r in retries])
        out["retries_p95"] = percentile(retries, 95)
        out["top_retry_reasons"] = _top(Counter(str(r) for t in turns for r in (t.get("retry_reasons") or [])))

        fell_back = sum(1 for t in turns if t.get("fallback")) + sum(
            1 for r in replies if r.get("outcome") == "fallback"
        )
        out["fallback_rate"] = _share(fell_back, len(turns) + len(replies))
        declared = [t for t in turns if t.get("intent_declared")]
        out["refusal_rate"] = _share(sum(1 for t in declared if t.get("intent_resolved") is False), len(declared))
        offered = sum(int(t.get("choices") or 0) for t in turns)
        out["choices_without_intent"] = _share(sum(int(t.get("choices_without_intent") or 0) for t in turns), offered)

        outcomes = Counter(str(r.get("outcome")) for r in replies)
        out["reply_first_pass"] = _share(outcomes["first_pass"], len(replies))
        out["reply_corrected"] = _share(outcomes["corrected"], len(replies))
        out["reply_dropped"] = _share(outcomes["dropped_bubble"], len(replies))
        out["reply_fallback"] = _share(outcomes["fallback"], len(replies))
        out["top_reply_failures"] = _top(Counter(str(f) for r in replies for f in (r.get("failures") or [])))
        out["scene_first_pass"] = _share(sum(1 for s in scenes if s.get("outcome") == "first_pass"), len(scenes))

        out["starved"] = _share(sum(1 for c in calls if c.get("starved")), len(calls))
        out["net_fired"] = _share(sum(1 for c in calls if c.get("net")), len(calls))
        latencies = [int(c["latency_ms"]) for c in calls if isinstance(c.get("latency_ms"), int)]
        out["latency_p50"] = percentile(latencies, 50)
        out["latency_p95"] = percentile(latencies, 95)
        carrying = [c for c in calls if isinstance(c.get("output_tokens"), int)]
        out["tokens_out_mean"] = _mean([float(c["output_tokens"]) for c in carrying])
        spent = sum(int(c.get("reasoning_tokens") or 0) for c in carrying)
        out["reasoning_share"] = _share(spent, sum(int(c["output_tokens"]) for c in carrying))
        return out


def build_report(
    rows: Iterable[dict[str, Any]],
    *,
    by: Iterable[str] = DEFAULT_BY.split(","),
    since: Optional[float] = None,
    story: str = "",
    role: str = "",
) -> list[dict[str, Any]]:
    """One summary per group, sorted by its key."""
    fields = [f for f in by if f in GROUP_FIELDS]
    groups: dict[tuple[Any, ...], Group] = {}
    for row in rows:
        if since is not None and float(row.get("ts") or 0) < since:
            continue
        if story and row.get("story") != story:
            continue
        if role and row.get("role") != role:
            continue
        key = tuple(str(row.get(f) or "") for f in fields)
        group = groups.get(key)
        if group is None:
            group = groups[key] = Group(dict(zip(fields, key)))
        group.add(row)
    return [groups[k].summary() for k in sorted(groups)]


def _cell(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.3f}".rstrip("0").rstrip(".") if value else "0"
    return str(value)


def render(summaries: list[dict[str, Any]], by: list[str], counts: Counter) -> str:
    """The text table, then each group's top failures and reasons, then the footer."""
    headings = [f for f in by] + [h for h, _ in COLUMNS]
    table = [[_cell(s.get(f)) or "-" for f in by] + [_cell(s.get(k)) for _, k in COLUMNS] for s in summaries]
    widths = [max([len(h)] + [len(r[i]) for r in table]) for i, h in enumerate(headings)]
    lines = ["  ".join(h.ljust(w) for h, w in zip(headings, widths))]
    lines += ["  ".join(c.ljust(w) for c, w in zip(row, widths)) for row in table]
    for s in summaries:
        name = "/".join(str(s.get(f) or "-") for f in by)
        extras = []
        if s.get("top_reply_failures"):
            extras.append("failing checks " + ", ".join(f"{n} {c}" for n, c in s["top_reply_failures"]))
        if s.get("top_retry_reasons"):
            extras.append("retry reasons " + ", ".join(f"{n} {c}" for n, c in s["top_retry_reasons"]))
        means = {k: v for k, v in (s.get("subscores") or {}).items() if v is not None}
        if means:
            extras.append("subscores " + " ".join(f"{k}={_cell(v)}" for k, v in means.items()))
        if extras:
            lines.append(f"  {name}: " + "; ".join(extras))
    lines.append(
        f"{counts['records']} records from {counts['files']} files; {counts['malformed']} malformed lines skipped"
    )
    return "\n".join(lines)


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="The per-model compliance report (reads only; runs no model).")
    parser.add_argument("--since", help="only records on or after this UTC date (YYYY-MM-DD)")
    parser.add_argument("--story", default="", help="only this story's records (its slug)")
    parser.add_argument("--role", default="", help="only this role's records (storyteller, texter, ...)")
    parser.add_argument("--by", default=DEFAULT_BY, help=f"group by these fields, comma-separated ({DEFAULT_BY})")
    parser.add_argument("--json", action="store_true", help="print the groups as JSON")
    parser.add_argument("--path", help="read the records under this folder, not the storage root's telemetry/")
    args = parser.parse_args(argv)

    by = [f.strip() for f in str(args.by).split(",") if f.strip()]
    unknown = [f for f in by if f not in GROUP_FIELDS]
    if unknown:
        parser.error(f"--by: unknown field(s) {', '.join(unknown)} (one of {', '.join(GROUP_FIELDS)})")
    try:
        since = _since_ts(args.since)
    except ValueError:
        parser.error(f"--since: not a date (YYYY-MM-DD): {args.since}")
    directory = Path(args.path) if args.path else default_path()
    counts: Counter = Counter()
    summaries = build_report(
        read_records(record_files(directory), counts), by=by, since=since, story=args.story, role=args.role
    )
    if args.json:
        print(json.dumps({"groups": summaries, "records": counts["records"], "files": counts["files"],
                          "malformed": counts["malformed"]}, indent=2))
    else:
        if not counts["files"]:
            print(f"no compliance records under {directory}")
        print(render(summaries, by, counts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
