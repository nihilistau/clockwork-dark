/**
 * One turn of a run (v0.26.0 item 5, spec §6.1): Intent, Receipt, plan diff, Evaluator, the narration,
 * and Branch / What-if where the turn kept a checkpoint.
 *
 * What-if is offered wherever `checkpoint` is true (a phone story's carries the engine's "the phone is
 * silent" note in the answer's `notes`); Branch only where `checkpoint` is true and the story is not a
 * phone story (the engine refuses one). A refusal the engine words is shown as it came, never swallowed.
 */
import React, { useState } from "react";

import { postBranch, postWhatIf } from "../core/api.js";
import NegotiationDiff from "./NegotiationDiff.jsx";

const json = (v) => JSON.stringify(v, null, 2);

function Section({ title, children }) {
  return (
    <section className="st__sect">
      <h3 className="st__sub">{title}</h3>
      {children}
    </section>
  );
}

export default function TurnPanel({ slug, saveId, turn, phone = false, onBranched }) {
  const [raw, setRaw] = useState(false);
  const [horizon, setHorizon] = useState(3);
  const [outcome, setOutcome] = useState(null);
  const [note, setNote] = useState("");

  if (!turn || !turn.row) return null;
  const { row, narration, receipt_lines: lines = [], checkpoint } = turn;
  const chosen = row.chosen || {};
  const ev = row.evaluation || {};
  const offered = (row.offered || []).map((c, index) => ({ ...c, index }));
  const others = offered.filter((c) => c.intent && c.label !== chosen.label);

  const refuse = (error) => setNote(String(error.message || error));

  const branch = () => {
    setNote("");
    postBranch(slug, saveId, row.turn)
      .then((body) => {
        setNote(`Branched as ${body.save_id}`);
        if (onBranched) onBranched(body.save_id);
      })
      .catch(refuse);
  };

  const whatIf = (choice) => {
    setNote("");
    setOutcome(null);
    postWhatIf(slug, saveId, row.turn, choice.index, horizon).then(setOutcome).catch(refuse);
  };

  return (
    <article className="st__turn" data-testid="turn-panel">
      <h2 className="st__h">Turn {row.turn} · day {row.day} {String(row.hour ?? "")}:00 · {row.location_id}</h2>

      <Section title="Intent">
        <p data-testid="turn-intent">
          {chosen.label || "(no label)"}
          {chosen.intent ? ` — ${chosen.intent.action}${chosen.intent.target ? ` ${chosen.intent.target}` : ""}` : " — no intent"}
          {row.intent_resolved === true && " (resolved)"}
          {row.intent_resolved === false && " (refused)"}
        </p>
      </Section>

      <Section title="Receipt">
        {lines.length === 0 ? <p className="st__hint">No receipts.</p> : (
          <ul className="st__list" data-testid="turn-receipt">{lines.map((l, i) => <li key={i}>{l}</li>)}</ul>
        )}
        <button type="button" className="st__btn" onClick={() => setRaw((on) => !on)}>
          {raw ? "Hide raw JSON" : "Raw JSON"}
        </button>
        {raw && <pre className="st__pre" data-testid="turn-raw">{json(row.tool_receipts || [])}</pre>}
      </Section>

      <Section title="Plan diff">
        <NegotiationDiff negotiation={row.negotiation} />
      </Section>

      <Section title="Evaluator">
        <div data-testid="turn-evaluator">
          <p>
            {ev.passed === false ? "Failed" : "Passed"}{ev.flag ? " · flagged" : ""}
            {ev.overall != null ? ` · overall ${ev.overall}` : ""}
          </p>
          <ul className="st__list">
            {Object.entries(ev).filter(([k, v]) => typeof v === "number" && k !== "overall").map(([k, v]) => (
              <li key={k}>{k}: {v}</li>
            ))}
            {(ev.notes || []).map((n, i) => <li key={`n${i}`}>{String(n)}</li>)}
          </ul>
          <p className="st__hint">
            governance: {(row.governance || []).map((g) => (typeof g === "string" ? g : g.rule || json(g))).join(", ") || "none"}
            {" · "}retries {row.retries ?? 0} · finish {row.finish_reason || "?"} · model {row.model || "?"} · profile {row.profile || "?"}
          </p>
        </div>
      </Section>

      <Section title="Narration">
        <p className="st__narr" data-testid="turn-narration">{narration || "(no narration kept)"}</p>
      </Section>

      {checkpoint && (
        <Section title="From here">
          <div className="st__actions">
            {!phone && (
              <button type="button" className="st__btn st__btn--keep" onClick={branch}>
                Branch here as a new save
              </button>
            )}
            <label className="st__field">
              <span>Horizon (days)</span>
              <input type="number" min="1" max="14" value={horizon}
                onChange={(e) => setHorizon(Number(e.target.value) || 1)} />
            </label>
          </div>
          <ul className="st__list">
            {others.length === 0 && <li className="st__hint">No other offered choice carries an intent.</li>}
            {others.map((c) => (
              <li key={c.index}>
                <button type="button" className="st__btn" onClick={() => whatIf(c)}>
                  What-if: {c.label}
                </button>
              </li>
            ))}
          </ul>
        </Section>
      )}

      {note && <p role="status" className="st__note" data-testid="turn-note">{note}</p>}

      {outcome && (
        <Section title={`What if: ${outcome.not_taken?.label} (instead of ${outcome.taken?.label})`}>
          {(outcome.notes || []).map((n, i) => <p key={i} className="st__hint" data-testid="whatif-note">{n}</p>)}
          <p className="st__hint">{outcome.steps} step(s), {outcome.ms} ms</p>
          <ul className="st__list" data-testid="whatif-deltas">
            {(outcome.deltas || []).map((d, i) => <li key={i}>{typeof d === "string" ? d : json(d)}</li>)}
            {(outcome.deltas || []).length === 0 && <li>No difference.</li>}
          </ul>
        </Section>
      )}
    </article>
  );
}
