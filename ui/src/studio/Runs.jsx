/**
 * Studio's Runs tab (v0.26.0 item 5, spec §6.1 and §6.6): a story's saves, one save's timeline
 * (day, hour, place, the label, and a marker for refused / flag / retry / fallback / pivotal /
 * checkpoint) and the clicked turn's panel.
 *
 * The timeline is windowed past `WINDOW_AFTER` rows: only the rows around the scroll position are
 * rendered, in a spacer of the full height, so a thousand-turn run costs a screenful of nodes.
 */
import React, { useCallback, useEffect, useState } from "react";

import { fetchRuns, fetchTurn, fetchTurns } from "../core/api.js";
import TurnPanel from "./TurnPanel.jsx";

export const WINDOW_AFTER = 500;
const ROW_H = 28;
const VIEW_ROWS = 24;

function Timeline({ rows, onPick, picked }) {
  const [top, setTop] = useState(0);
  const windowed = rows.length > WINDOW_AFTER;
  const first = windowed ? Math.max(0, Math.floor(top / ROW_H) - 10) : 0;
  const last = windowed ? Math.min(rows.length, first + VIEW_ROWS + 20) : rows.length;
  const shown = rows.slice(first, last);
  return (
    <div
      className="st__timeline"
      data-testid="timeline"
      style={windowed ? { maxHeight: ROW_H * VIEW_ROWS, overflowY: "auto" } : undefined}
      onScroll={windowed ? (e) => setTop(e.currentTarget.scrollTop) : undefined}
    >
      <ul className="st__list" style={windowed ? { position: "relative", height: rows.length * ROW_H } : undefined}>
        {shown.map((row, i) => (
          <li key={row.turn} style={windowed ? { position: "absolute", top: (first + i) * ROW_H, height: ROW_H, left: 0, right: 0 } : undefined}>
            <button
              type="button"
              className={`st__row ${picked === row.turn ? "is-on" : ""}`}
              onClick={() => onPick(row.turn)}
              data-testid="timeline-row"
            >
              <span>#{row.turn} d{row.day} {String(row.hour ?? "")}:00 {row.location_id}</span>
              <span className="st__name">{row.label}</span>
              {(row.markers || []).map((m) => (
                <span key={m} className={`st__badge st__mark st__mark--${m}`} data-marker={m}>{m}</span>
              ))}
            </button>
          </li>
        ))}
      </ul>
    </div>
  );
}

export default function Runs({ slug: initial = "", stories = [] }) {
  const [slug, setSlug] = useState(initial);
  const [runs, setRuns] = useState(null);
  const [saveId, setSaveId] = useState("");
  const [rows, setRows] = useState([]);
  const [more, setMore] = useState(null);
  const [picked, setPicked] = useState(null);
  const [turn, setTurn] = useState(null);
  const [status, setStatus] = useState("");

  const refuse = (e) => setStatus(String(e.message || e));

  const loadRuns = useCallback((next) => {
    if (!next) return;
    setRuns(null);
    fetchRuns(next).then(setRuns).catch(refuse);
  }, []);
  useEffect(() => loadRuns(slug), [slug, loadRuns]);

  const openSave = (id) => {
    setSaveId(id);
    setRows([]);
    setMore(null);
    setTurn(null);
    setPicked(null);
    setStatus("");
    fetchTurns(slug, id).then((b) => { setRows(b.rows || []); setMore(b.more ? b.next : null); }).catch(refuse);
  };

  const loadMore = () => {
    fetchTurns(slug, saveId, more).then((b) => {
      setRows((old) => [...old, ...(b.rows || [])]);
      setMore(b.more ? b.next : null);
    }).catch(refuse);
  };

  const pick = (n) => {
    setPicked(n);
    setTurn(null);
    fetchTurn(slug, saveId, n).then(setTurn).catch(refuse);
  };

  const branched = (id) => { loadRuns(slug); setStatus(`Branched as ${id}`); };

  return (
    <div className="st__runs" data-testid="runs">
      <div className="st__actions">
        <label className="st__field">
          <span>Story</span>
          <select value={slug} onChange={(e) => { setSlug(e.target.value); setSaveId(""); setRows([]); setTurn(null); }}>
            <option value="">(pick one)</option>
            {stories.map((s) => <option key={s.slug} value={s.slug}>{s.title || s.slug}</option>)}
          </select>
        </label>
        <span className="st__status" role="status">{status}</span>
      </div>

      <div className="st__grid st__grid--runs">
        <nav className="st__pane">
          <h2 className="st__h">Saves</h2>
          {runs && runs.saves.length === 0 && <p className="st__hint">No saves for this story.</p>}
          <ul className="st__list">
            {(runs?.saves || []).map((s) => (
              <li key={s.save_id}>
                <button type="button" className={`st__row ${s.save_id === saveId ? "is-on" : ""}`}
                  onClick={() => openSave(s.save_id)} data-testid="save-row">
                  <span className="st__name">{s.name || s.save_id}</span>
                  <span className="st__badge">{s.turns} turns</span>
                  {s.branched_from && <span className="st__badge">from {s.branched_from.save_id} @{s.branched_from.turn}</span>}
                </button>
              </li>
            ))}
          </ul>
        </nav>

        <section className="st__pane">
          <h2 className="st__h">Timeline</h2>
          {!saveId && <p className="st__hint">Pick a save.</p>}
          {saveId && rows.length === 0 && <p className="st__hint">No journal rows (a save from before v0.26.0 starts its journal at its next turn).</p>}
          <Timeline rows={rows} onPick={pick} picked={picked} />
          {more != null && <button type="button" className="st__btn" onClick={loadMore}>Load more</button>}
        </section>

        <section className="st__pane">
          <TurnPanel slug={slug} saveId={saveId} turn={turn} phone={!!runs?.phone} onBranched={branched} />
          {saveId && picked != null && !turn && <p className="st__hint">Loading turn {picked}…</p>}
        </section>
      </div>
    </div>
  );
}
