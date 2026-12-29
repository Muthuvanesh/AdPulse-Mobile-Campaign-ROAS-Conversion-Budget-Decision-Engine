import { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Check, RefreshCw, Sliders } from "lucide-react";
import { applyOptimization, runOptimization } from "../api/client";
import { OptimizationResult } from "../types";
import { fmtCurrency, fmtPct, fmtRoas } from "../utils/format";

interface BudgetOptimizerTabProps {
  onApplied: () => Promise<void>;
  onSelectCampaign: (campaignId: string) => void;
}

export function BudgetOptimizerTab({
  onApplied,
  onSelectCampaign,
}: BudgetOptimizerTabProps) {
  const [multiplier, setMultiplier] = useState(1.0);
  const [horizon, setHorizon] = useState<"d7" | "d30" | "ltv">("d30");
  const [maxShiftPct, setMaxShiftPct] = useState(0.45);
  const [result, setResult] = useState<OptimizationResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [applying, setApplying] = useState(false);
  const [appliedBanner, setAppliedBanner] = useState<string | null>(null);

  const solve = async (
    nextMult = multiplier,
    nextHorizon = horizon,
    nextShift = maxShiftPct
  ) => {
    setLoading(true);
    setAppliedBanner(null);
    try {
      const res = await runOptimization({
        budget_multiplier: nextMult,
        horizon: nextHorizon,
        max_shift_pct: nextShift,
        respect_paused: true,
      });
      setResult(res);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void solve(1.0, "d30", 0.45);
  }, []);

  const handleApply = async () => {
    if (!result) return;
    setApplying(true);
    try {
      const map: Record<string, number> = {};
      for (const a of result.allocations) {
        map[a.campaign_id] = a.optimized_daily_spend;
      }
      await applyOptimization(map);
      await onApplied();
      setAppliedBanner(
        `Applied optimal daily budgets (${fmtCurrency(result.target_total_daily_budget)}/day across ${result.allocations.length} campaigns).`
      );
      await solve(1.0, horizon, maxShiftPct);
      setMultiplier(1.0);
    } finally {
      setApplying(false);
    }
  };

  const chartData =
    result?.allocations.slice(0, 10).map((a) => ({
      name: a.campaign_name.length > 20 ? `${a.campaign_name.slice(0, 18)}..` : a.campaign_name,
      current: a.current_daily_spend,
      optimized: a.optimized_daily_spend,
    })) ?? [];

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {appliedBanner && (
        <div className="alert-banner alert-info">
          <Check size={16} />
          <span>{appliedBanner}</span>
        </div>
      )}

      <div className="panel">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">
              <Sliders size={15} style={{ verticalAlign: "middle", marginRight: 6 }} />
              What-If Budget Simulator & Marginal ROAS Solver
            </h2>
            <p className="panel-subtitle">
              Fits Hill diminishing-returns curves per campaign and solves the KKT equal-marginal-ROAS allocation
            </p>
          </div>
          <div style={{ display: "flex", gap: 10 }}>
            <button className="btn" onClick={() => void solve()} disabled={loading}>
              <RefreshCw size={14} /> {loading ? "Solving..." : "Re-Solve"}
            </button>
            <button
              className="btn btn-primary"
              onClick={() => void handleApply()}
              disabled={!result || applying}
            >
              <Check size={14} /> {applying ? "Applying..." : "Apply Allocation"}
            </button>
          </div>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(230px, 1fr))",
            gap: 18,
            marginBottom: 18,
            padding: 16,
            background: "rgba(8, 13, 26, 0.55)",
            borderRadius: 12,
          }}
        >
          <div className="slider-wrap">
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
              <span>Total Portfolio Budget Scale</span>
              <strong className="tabular" style={{ color: "#38bdf8" }}>
                {(multiplier * 100).toFixed(0)}% (
                {result ? fmtCurrency(result.current_total_daily_budget * multiplier) : "..."}/day)
              </strong>
            </div>
            <input
              type="range"
              min={0.6}
              max={1.7}
              step={0.05}
              value={multiplier}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                setMultiplier(v);
                void solve(v, horizon, maxShiftPct);
              }}
            />
          </div>

          <div className="slider-wrap">
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
              <span>Max Shift Guardrail per Campaign</span>
              <strong className="tabular" style={{ color: "#38bdf8" }}>
                ±{(maxShiftPct * 100).toFixed(0)}%
              </strong>
            </div>
            <input
              type="range"
              min={0.1}
              max={0.85}
              step={0.05}
              value={maxShiftPct}
              onChange={(e) => {
                const v = parseFloat(e.target.value);
                setMaxShiftPct(v);
                void solve(multiplier, horizon, v);
              }}
            />
          </div>

          <div className="slider-wrap">
            <span style={{ fontSize: 12 }}>Revenue Optimization Horizon</span>
            <select
              className="select-input"
              value={horizon}
              onChange={(e) => {
                const h = e.target.value as "d7" | "d30" | "ltv";
                setHorizon(h);
                void solve(multiplier, h, maxShiftPct);
              }}
            >
              <option value="d7">D7 Early Cohort ROAS</option>
              <option value="d30">D30 Mature Cohort ROAS</option>
              <option value="ltv">Predicted 90d LTV ROAS</option>
            </select>
          </div>
        </div>

        {result && (
          <div className="kpi-grid" style={{ marginBottom: 0 }}>
            <div className="kpi-card">
              <div className="kpi-label">Target Daily Budget</div>
              <div className="kpi-value tabular">
                {fmtCurrency(result.target_total_daily_budget)}
              </div>
              <div className="kpi-foot">
                <span>Current: {fmtCurrency(result.current_total_daily_budget)}</span>
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Projected Daily Revenue</div>
              <div className="kpi-value tabular" style={{ color: "#34d399" }}>
                {fmtCurrency(result.optimized_predicted_daily_revenue)}
              </div>
              <div className="kpi-foot">
                <span>Baseline: {fmtCurrency(result.current_predicted_daily_revenue)}</span>
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Expected Daily Lift</div>
              <div
                className="kpi-value tabular"
                style={{ color: result.expected_revenue_lift >= 0 ? "#34d399" : "#fbbf24" }}
              >
                {result.expected_revenue_lift >= 0 ? "+" : ""}
                {fmtCurrency(result.expected_revenue_lift)}
              </div>
              <div className="kpi-foot">
                <span>{fmtPct(result.expected_revenue_lift_pct, true)} vs current</span>
              </div>
            </div>
            <div className="kpi-card">
              <div className="kpi-label">Portfolio ROAS ({result.horizon.toUpperCase()})</div>
              <div className="kpi-value tabular">{fmtRoas(result.optimized_portfolio_roas)}</div>
              <div className="kpi-foot">
                <span>Current: {fmtRoas(result.current_portfolio_roas)}</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {result && (
        <>
          <div className="panel">
            <div className="panel-header">
              <div>
                <h2 className="panel-title">Current vs Optimal Daily Budget Allocation</h2>
                <p className="panel-subtitle">Top 10 shifted campaigns under active guardrails</p>
              </div>
            </div>
            <div style={{ width: "100%", height: 270 }}>
              <ResponsiveContainer>
                <BarChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                  <XAxis dataKey="name" tick={{ fill: "#94a3b8", fontSize: 11 }} />
                  <YAxis
                    tick={{ fill: "#94a3b8", fontSize: 11 }}
                    tickFormatter={(v: number) => `$${v}`}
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
                  <Bar dataKey="current" name="Current Cap ($)" fill="#64748b" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="optimized" name="Optimal Cap ($)" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="panel">
            <div className="panel-header">
              <div>
                <h2 className="panel-title">Campaign Reallocation Plan</h2>
                <p className="panel-subtitle">
                  Notice how optimal allocations equalize marginal ROAS across unconstrained campaigns
                </p>
              </div>
            </div>
            <div className="table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Campaign</th>
                    <th>Channel</th>
                    <th>Current Cap</th>
                    <th>Optimal Cap</th>
                    <th>Shift</th>
                    <th>Cur mROAS</th>
                    <th>Opt mROAS</th>
                    <th>Est. Rev Delta</th>
                  </tr>
                </thead>
                <tbody>
                  {result.allocations.map((a) => {
                    const revDiff = a.optimized_predicted_revenue - a.current_predicted_revenue;
                    return (
                      <tr
                        key={a.campaign_id}
                        style={{ cursor: "pointer" }}
                        onClick={() => onSelectCampaign(a.campaign_id)}
                      >
                        <td style={{ fontWeight: 600 }}>{a.campaign_name}</td>
                        <td>
                          {a.channel} · {a.geo}
                        </td>
                        <td className="tabular">{fmtCurrency(a.current_daily_spend)}</td>
                        <td className="tabular" style={{ fontWeight: 700, color: "#38bdf8" }}>
                          {fmtCurrency(a.optimized_daily_spend)}
                        </td>
                        <td
                          className={`tabular ${
                            a.delta_spend > 0 ? "delta-pos" : a.delta_spend < 0 ? "delta-neg" : ""
                          }`}
                        >
                          {a.delta_spend >= 0 ? "+" : ""}
                          {fmtCurrency(a.delta_spend)} ({fmtPct(a.delta_pct, true)})
                        </td>
                        <td className="tabular">{fmtRoas(a.current_marginal_roas)}</td>
                        <td className="tabular">{fmtRoas(a.optimized_marginal_roas)}</td>
                        <td className={`tabular ${revDiff >= 0 ? "delta-pos" : "delta-neg"}`}>
                          {revDiff >= 0 ? "+" : ""}
                          {fmtCurrency(revDiff)}/d
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
