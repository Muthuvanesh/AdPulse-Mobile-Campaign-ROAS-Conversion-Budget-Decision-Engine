import {
  Activity,
  DollarSign,
  Layers,
  Target,
  TrendingUp,
  Zap,
} from "lucide-react";
import { DecisionItem, PortfolioKPIs } from "../types";
import { fmtCompactCurrency, fmtCurrency, fmtNumber, fmtPct, fmtRoas } from "../utils/format";

interface KPICardsProps {
  kpis: PortfolioKPIs;
  decisions: DecisionItem[];
}

export function KPICards({ kpis, decisions }: KPICardsProps) {
  const pendingDecisions = decisions.filter(
    (d) => d.status === "PENDING" && d.action !== "HOLD"
  );
  const potentialDailyLift = pendingDecisions.reduce(
    (acc, d) => acc + Math.max(0, d.expected_daily_revenue_impact),
    0
  );

  const roasBeat = kpis.d30_roas >= kpis.blended_target_roas;

  return (
    <div className="kpi-grid">
      <div className="kpi-card">
        <div className="kpi-label">
          <span>Total Ad Spend</span>
          <DollarSign size={15} color="#38bdf8" />
        </div>
        <div className="kpi-value tabular">{fmtCompactCurrency(kpis.total_spend)}</div>
        <div className="kpi-foot">
          <span>Cap: {fmtCurrency(kpis.total_daily_budget)}/day</span>
          <span className={kpis.spend_delta_pct >= 0 ? "delta-pos" : "delta-neg"}>
            {fmtPct(kpis.spend_delta_pct, true)} 7d
          </span>
        </div>
      </div>

      <div className="kpi-card">
        <div className="kpi-label">
          <span>D30 Cohort ROAS</span>
          <TrendingUp size={15} color={roasBeat ? "#34d399" : "#fbbf24"} />
        </div>
        <div className="kpi-value tabular" style={{ color: roasBeat ? "#34d399" : "#fbbf24" }}>
          {fmtRoas(kpis.d30_roas)}
        </div>
        <div className="kpi-foot">
          <span>
            Target {fmtRoas(kpis.blended_target_roas)} · LTV {fmtRoas(kpis.ltv_roas)}
          </span>
          <span className={kpis.roas_delta_pct >= 0 ? "delta-pos" : "delta-neg"}>
            {fmtPct(kpis.roas_delta_pct, true)} 7d
          </span>
        </div>
      </div>

      <div className="kpi-card">
        <div className="kpi-label">
          <span>Paid Conversions & CPA</span>
          <Target size={15} color="#818cf8" />
        </div>
        <div className="kpi-value tabular">{fmtNumber(kpis.total_conversions)}</div>
        <div className="kpi-foot">
          <span>
            CPA {fmtCurrency(kpis.cpa, 2)} · T2P {fmtPct(kpis.trial_to_paid_cvr)}
          </span>
          <span className={kpis.cpa_delta_pct <= 0 ? "delta-pos" : "delta-neg"}>
            CPA {fmtPct(kpis.cpa_delta_pct, true)}
          </span>
        </div>
      </div>

      <div className="kpi-card">
        <div className="kpi-label">
          <span>Predicted LTV Revenue</span>
          <Layers size={15} color="#a78bfa" />
        </div>
        <div className="kpi-value tabular">{fmtCompactCurrency(kpis.predicted_ltv_revenue)}</div>
        <div className="kpi-foot">
          <span>D7: {fmtCompactCurrency(kpis.d7_revenue)}</span>
          <span>Payback: {kpis.avg_payback_days.toFixed(0)}d</span>
        </div>
      </div>

      <div className="kpi-card">
        <div className="kpi-label">
          <span>Installs & CPI</span>
          <Activity size={15} color="#38bdf8" />
        </div>
        <div className="kpi-value tabular">{fmtNumber(kpis.total_installs)}</div>
        <div className="kpi-foot">
          <span>
            CPI {fmtCurrency(kpis.cpi, 2)} · IPM {kpis.ipm.toFixed(1)}
          </span>
          <span>CTR {fmtPct(kpis.ctr)}</span>
        </div>
      </div>

      <div className="kpi-card">
        <div className="kpi-label">
          <span>Decision Engine Queue</span>
          <Zap size={15} color="#fbbf24" />
        </div>
        <div className="kpi-value tabular" style={{ color: "#38bdf8" }}>
          {pendingDecisions.length} Actions
        </div>
        <div className="kpi-foot">
          <span>Est. daily lift</span>
          <span className="delta-pos">+{fmtCurrency(potentialDailyLift)}/day</span>
        </div>
      </div>
    </div>
  );
}
