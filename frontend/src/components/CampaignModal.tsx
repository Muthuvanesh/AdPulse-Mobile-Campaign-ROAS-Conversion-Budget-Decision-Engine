import { useEffect, useState } from "react";
import {
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Save, X } from "lucide-react";
import { fetchCampaignDetail, updateCampaignBudget } from "../api/client";
import { CampaignDetail, CampaignStatus } from "../types";
import { actionBadgeClass, actionLabel, fmtCurrency, fmtPct, fmtRoas } from "../utils/format";

interface CampaignModalProps {
  campaignId: string;
  onClose: () => void;
  onUpdated: () => Promise<void>;
}

export function CampaignModal({ campaignId, onClose, onUpdated }: CampaignModalProps) {
  const [detail, setDetail] = useState<CampaignDetail | null>(null);
  const [budgetInput, setBudgetInput] = useState<string>("");
  const [statusInput, setStatusInput] = useState<CampaignStatus>("ACTIVE");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    fetchCampaignDetail(campaignId)
      .then((res) => {
        if (!active) return;
        setDetail(res);
        setBudgetInput(String(res.summary.current_daily_budget));
        setStatusInput(res.summary.status);
      })
      .catch((err: Error) => {
        if (active) setError(err.message);
      });
    return () => {
      active = false;
    };
  }, [campaignId]);

  const handleSave = async () => {
    const val = parseFloat(budgetInput);
    if (Number.isNaN(val) || val < 0) {
      setError("Please enter a valid non-negative daily budget.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      await updateCampaignBudget(campaignId, val, statusInput);
      await onUpdated();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update campaign.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" onClick={(e) => e.stopPropagation()}>
        <div className="panel-header">
          <div>
            <h2 className="panel-title">
              {detail ? detail.summary.campaign_name : "Loading Campaign..."}
            </h2>
            {detail && (
              <p className="panel-subtitle">
                {detail.summary.channel} · {detail.summary.platform} · {detail.summary.geo} ·{" "}
                {detail.summary.objective}
              </p>
            )}
          </div>
          <button className="btn btn-sm" onClick={onClose}>
            <X size={15} /> Close
          </button>
        </div>

        {error && <div className="alert-banner alert-error">{error}</div>}

        {detail && (
          <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
            <div className="decision-metrics">
              <div>
                <div style={{ fontSize: 11, color: "#64748b" }}>D7 / D30 / LTV ROAS</div>
                <div className="tabular" style={{ fontWeight: 700 }}>
                  {fmtRoas(detail.summary.d7_roas)} /{" "}
                  <span style={{ color: "#34d399" }}>{fmtRoas(detail.summary.d30_roas)}</span> /{" "}
                  {fmtRoas(detail.summary.ltv_roas)}
                </div>
              </div>
              <div>
                <div style={{ fontSize: 11, color: "#64748b" }}>Marginal ROAS</div>
                <div className="tabular" style={{ fontWeight: 700 }}>
                  {fmtRoas(detail.summary.marginal_roas)}
                </div>
              </div>
              <div>
                <div style={{ fontSize: 11, color: "#64748b" }}>CPI / CPA</div>
                <div className="tabular" style={{ fontWeight: 700 }}>
                  {fmtCurrency(detail.summary.cpi, 2)} / {fmtCurrency(detail.summary.cpa, 2)}
                </div>
              </div>
              <div>
                <div style={{ fontSize: 11, color: "#64748b" }}>Install→Trial→Paid</div>
                <div className="tabular" style={{ fontWeight: 700 }}>
                  {fmtPct(detail.summary.install_to_trial_cvr)} →{" "}
                  {fmtPct(detail.summary.trial_to_paid_cvr)}
                </div>
              </div>
              <div>
                <div style={{ fontSize: 11, color: "#64748b" }}>Engine Signal</div>
                <span className={actionBadgeClass(detail.decision.action)}>
                  {actionLabel(detail.decision.action)}
                </span>
              </div>
            </div>

            <div>
              <h3 style={{ margin: "0 0 8px", fontSize: 13, color: "#cbd5e1" }}>
                Hill Diminishing-Returns Curve (Revenue & Marginal ROAS vs Daily Spend)
              </h3>
              <div style={{ width: "100%", height: 220 }}>
                <ResponsiveContainer>
                  <ComposedChart data={detail.response_curve}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                    <XAxis
                      dataKey="daily_spend"
                      tick={{ fill: "#94a3b8", fontSize: 11 }}
                      tickFormatter={(v: number) => `$${Math.round(v)}`}
                    />
                    <YAxis
                      yAxisId="rev"
                      tick={{ fill: "#94a3b8", fontSize: 11 }}
                      tickFormatter={(v: number) => `$${Math.round(v)}`}
                    />
                    <YAxis
                      yAxisId="mroas"
                      orientation="right"
                      tick={{ fill: "#94a3b8", fontSize: 11 }}
                      tickFormatter={(v: number) => `${v.toFixed(1)}x`}
                    />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0f172a",
                        borderColor: "rgba(148,163,184,0.28)",
                        borderRadius: 10,
                        fontSize: 12,
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: 12 }} />
                    <ReferenceLine
                      yAxisId="rev"
                      x={detail.summary.current_daily_budget}
                      stroke="#38bdf8"
                      strokeDasharray="3 3"
                    />
                    <Line
                      yAxisId="rev"
                      type="monotone"
                      dataKey="predicted_revenue"
                      name="Predicted D30 Rev ($)"
                      stroke="#10b981"
                      strokeWidth={2.5}
                      dot={false}
                    />
                    <Line
                      yAxisId="mroas"
                      type="monotone"
                      dataKey="marginal_roas"
                      name="Marginal ROAS"
                      stroke="#f59e0b"
                      strokeWidth={2}
                      dot={false}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                alignItems: "flex-end",
                gap: 12,
                padding: 14,
                background: "rgba(8, 13, 26, 0.55)",
                borderRadius: 12,
              }}
            >
              <div>
                <div style={{ fontSize: 11, color: "#94a3b8", marginBottom: 4 }}>
                  Daily Budget Cap ($)
                </div>
                <input
                  type="number"
                  className="text-input tabular"
                  value={budgetInput}
                  onChange={(e) => setBudgetInput(e.target.value)}
                />
              </div>
              <div>
                <div style={{ fontSize: 11, color: "#94a3b8", marginBottom: 4 }}>Status</div>
                <select
                  className="select-input"
                  value={statusInput}
                  onChange={(e) => setStatusInput(e.target.value as CampaignStatus)}
                >
                  <option value="ACTIVE">ACTIVE</option>
                  <option value="PAUSED">PAUSED</option>
                  <option value="LIMITED">LIMITED</option>
                </select>
              </div>
              <button
                className="btn btn-primary"
                onClick={() => void handleSave()}
                disabled={saving}
              >
                <Save size={14} /> {saving ? "Saving..." : "Save Budget Override"}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
