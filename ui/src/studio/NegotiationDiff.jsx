/**
 * The plan diff of one turn (v0.26.0 item 5, spec §6.1): per agent, what was proposed and what was
 * committed. `negotiation` is `PipelineResult.to_dict`, which already leaves private motives out, so
 * nothing here can show one. Absent or empty negotiation draws a plain line, never an empty box.
 */
import React from "react";

const text = (v) => (v == null || v === "" ? "" : typeof v === "string" ? v : JSON.stringify(v));

function planLine(plan) {
  const bits = [plan.intent, plan.line, plan.beat, plan.summary].map(text).filter(Boolean);
  return bits.length ? bits.join(" · ") : text(plan.effects) || "(no proposal text)";
}

export default function NegotiationDiff({ negotiation }) {
  if (!negotiation || typeof negotiation !== "object" || !negotiation.ran) {
    return <p className="st__hint" data-testid="negotiation-none">No negotiation ran this turn.</p>;
  }
  const plans = Array.isArray(negotiation.plans) ? negotiation.plans : [];
  const refused = Array.isArray(negotiation.refused) ? negotiation.refused : [];
  const receipts = Array.isArray(negotiation.receipts) ? negotiation.receipts : [];
  const resolutions = Array.isArray(negotiation.resolutions) ? negotiation.resolutions : [];
  const beats = Array.isArray(negotiation.beats) ? negotiation.beats : [];
  return (
    <div className="st__diff" data-testid="negotiation-diff">
      <div className="st__diffcol">
        <h4 className="st__sub">Proposed</h4>
        <ul className="st__list">
          {plans.map((plan, i) => (
            <li key={`${plan.agent || "agent"}-${i}`} className="st__del">
              <strong>{plan.agent || "agent"}</strong> {planLine(plan)}
            </li>
          ))}
          {plans.length === 0 && <li className="st__hint">No plans recorded.</li>}
        </ul>
      </div>
      <div className="st__diffcol">
        <h4 className="st__sub">Committed{negotiation.lead ? ` (lead: ${negotiation.lead})` : ""}</h4>
        <ul className="st__list">
          {beats.map((beat, i) => <li key={`b${i}`} className="st__add">{text(beat)}</li>)}
          {receipts.map((r, i) => (
            <li key={`r${i}`} className="st__add">{text(r.skill || r.summary || r)}</li>
          ))}
          {refused.map((r, i) => <li key={`f${i}`} className="st__del">refused: {text(r.reason || r)}</li>)}
          {resolutions.map((r, i) => (
            <li key={`s${i}`}>
              {r.rule}: {text(r.winner)} over {text(r.loser)}{r.detail ? ` (${text(r.detail)})` : ""}
            </li>
          ))}
          {negotiation.veto && <li className="st__del">vetoed: {text(negotiation.veto)}</li>}
          {negotiation.blocked && <li className="st__del">blocked: {text(negotiation.block_reason)}</li>}
        </ul>
      </div>
    </div>
  );
}
