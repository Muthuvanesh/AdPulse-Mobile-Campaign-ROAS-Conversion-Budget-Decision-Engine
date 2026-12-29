import { useMemo, useState } from "react";
import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import { DecisionAction, DecisionItem, DecisionStatus } from "../types";
import {
  actionBadgeClass,
  actionLabel,
  fmtCurrency,
  fmtPct,
  fmtRoas,
  priorityColor,
} from "../utils/format";

interface DecisionQueueTabProps {
  decisions: DecisionItem[];
  onActDecision: (decisionId: string, status: DecisionStatus) => Promise<void>;
  onSelectCampaign: (campaignId: string) => void;
}

const ACTION_FILTERS: Array<"ALL" | DecisionAction> = [
  "ALL",
  "SCALE",
  "PAUSE",
  "OPTIMIZE_CREATIVE",
  "CAP_BID",
  "REALLOCATE",
  "HOLD",
];

export function DecisionQueueTab({
  decisions,
  onActDecision,
  onSelectCampaign,
}: DecisionQueueTabProps) {
  const [actionFilter, setActionFilter] = useState<"ALL" | DecisionAction>("ALL");
  const [busyId, setBusyId] = useState<string | null>(null);

  const visible = useMemo(() => {
    if (actionFilter === "ALL") return decisions;
    return decisions.filter((d) => d.action === actionFilter);
  }, [decisions, actionFilter]);

  const handleAction = async (id: string, status: DecisionStatus) => {
    setBusyId(id);
    try {
      await onActDecision(id, status);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div className="panel">
      <div className="panel-header">
        <div>
          <h2 className="panel-title">Automated Budget & Campaign Decision Engine</h2>
          <p className="panel-subtitle">
            Explainable actions ranked by priority and marginal revenue impact. Approving updates live campaign budgets.
          </p>
        </div>
        <div className="filters-group">
          {ACTION_FILTERS.map((f) => (
            <button
              key={f}
              className={`btn btn-sm ${actionFilter === f ? "btn-primary" : ""}`}
              onClick={() => setActionFilter(f)}
            >
              {f === "ALL" ? "All" : actionLabel(f)}
            </button>
          ))}
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
        {visible.map((d) => {
          const isPending = d.status === "PENDING";
          const isHold = d.action === "HOLD";
          return (
            <div key={d.decision_id} className="decision-card">
              <div className="decision-card-top">
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: 8, flexWrap: "wrap" }}>
                    <span className={actionBadgeClass(d.action)}>{actionLabel(d.action)}</span>
                    <span
                      style={{
                        fontSize: 11,
                        fontWeight: 700,
                        color: priorityColor(d.priority),
                      }}
                    >
                      {d.priority} PRIORITY
                    </span>
                    <span style={{ fontSize: 12, color: "#94a3b8" }}>
                      Confidence: <strong>{d.confidence}%</strong>
                    </span>
                    {d.status !== "PENDING" && (
                      <span
                        className="badge"
                        style={{
                          background:
                            d.status === "APPROVED"
                              ? "rgba(16,185,129,0.2)"
                              : "rgba(148,163,184,0.16)",
                          color: d.status === "APPROVED" ? "#34d399" : "#94a3b8",
                        }}
                      >
                        {d.status}
                      </span>
                    )}
                  </div>
                  <h3
                    style={{ margin: "8px 0 2px", fontSize: 15, cursor: "pointer" }}
                    onClick={() => onSelectCampaign(d.campaign_id)}
                  >
                    {d.campaign_name}
                  </h3>
                  <div style={{ fontSize: 12, color: "#94a3b8" }}>
                    {d.channel} · {d.platform} · {d.geo}
                  </div>
                </div>

                <div style={{ display: "flex", gap: 8, alignItems: "center" }}>
                  <button
                    className="btn btn-sm"
                    onClick={() => onSelectCampaign(d.campaign_id)}
                  >
                    Inspect Curve
                  </button>
                  {isPending && !isHold && (
                    <>
                      <button
                        className="btn btn-sm btn-emerald"
                        disabled={busyId === d.decision_id}
                        onClick={() => handleAction(d.decision_id, "APPROVED")}
                      >
                        <CheckCircle2 size={14} /> Approve & Apply
                      </button>
                      <button
                        className="btn btn-sm btn-rose"
                        disabled={busyId === d.decision_id}
                        onClick={() => handleAction(d.decision_id, "DISMISSED")}
                      >
                        <XCircle size={14} /> Dismiss
                      </button>
                    </>
                  )}
                </div>
              </div>

              <div className="decision-metrics">
                <div>
                  <div style={{ fontSize: 11, color: "#64748b" }}>Daily Budget</div>
                  <div className="tabular" style={{ fontWeight: 700 }}>
                    {fmtCurrency(d.current_daily_budget)} →{" "}
                    <span style={{ color: "#38bdf8" }}>{fmtCurrency(d.recommended_daily_budget)}</span>{" "}
                    <span style={{ fontSize: 11, color: "#94a3b8" }}>
                      ({fmtPct(d.budget_delta_pct, true)})
                    </span>
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: 11, color: "#64748b" }}>D30 ROAS vs Target</div>
                  <div className="tabular" style={{ fontWeight: 700 }}>
                    {fmtRoas(d.current_roas)} / {fmtRoas(d.target_roas)}
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: 11, color: "#64748b" }}>Marginal ROAS</div>
                  <div className="tabular" style={{ fontWeight: 700 }}>
                    {fmtRoas(d.marginal_roas)}
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: 11, color: "#64748b" }}>Payback Window</div>
                  <div className="tabular" style={{ fontWeight: 700 }}>
                    {d.payback_days.toFixed(0)} days
                  </div>
                </div>
                <div>
                  <div style={{ fontSize: 11, color: "#64748b" }}>Est. Daily Rev Impact</div>
                  <div
                    className={`tabular ${
                      d.expected_daily_revenue_impact >= 0 ? "delta-pos" : "delta-neg"
                    }`}
                  >
                    {d.expected_daily_revenue_impact >= 0 ? "+" : ""}
                    {fmtCurrency(d.expected_daily_revenue_impact)}/day
                  </div>
                </div>
              </div>

              <ul style={{ margin: 0, paddingLeft: 18, color: "#cbd5e1", fontSize: 13 }}>
                {d.reasons.map((r, i) => (
                  <li key={i}>{r}</li>
                ))}
              </ul>

              {d.anomalies.length > 0 && (
                <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
                  {d.anomalies.map((a, idx) => (
                    <span
                      key={idx}
                      style={{
                        display: "inline-flex",
                        alignItems: "center",
                        gap: 5,
                        fontSize: 12,
                        padding: "4px 9px",
                        borderRadius: 8,
                        background: "rgba(245, 158, 11, 0.14)",
                        color: "#fbbf24",
                      }}
                    >
                      <AlertTriangle size={13} /> {a}
                    </span>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
