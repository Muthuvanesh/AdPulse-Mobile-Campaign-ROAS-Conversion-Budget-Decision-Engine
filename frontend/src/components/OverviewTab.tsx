import { useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ArrowUpDown, Search } from "lucide-react";
import {
  CampaignSummary,
  DailyTrendPoint,
  DimensionBreakdown,
  FunnelStage,
} from "../types";
import {
  actionBadgeClass,
  actionLabel,
  fmtCompactCurrency,
  fmtCurrency,
  fmtNumber,
  fmtPct,
  fmtRoas,
} from "../utils/format";

interface OverviewTabProps {
  trends: DailyTrendPoint[];
  funnel: FunnelStage[];
  byChannel: DimensionBreakdown[];
  byPlatform: DimensionBreakdown[];
  campaigns: CampaignSummary[];
  onSelectCampaign: (campaignId: string) => void;
}

type SortField =
  | "total_spend"
  | "d30_roas"
  | "marginal_roas"
  | "cpa"
  | "conversions"
  | "payback_days";

export function OverviewTab({
  trends,
  funnel,
  byChannel,
  byPlatform,
  campaigns,
  onSelectCampaign,
}: OverviewTabProps) {
  const [chartMode, setChartMode] = useState<"roas" | "cpa">("roas");
  const [search, setSearch] = useState("");
  const [sortField, setSortField] = useState<SortField>("total_spend");
  const [sortAsc, setSortAsc] = useState(false);

  const filteredCampaigns = useMemo(() => {
    const q = search.trim().toLowerCase();
    const list = q
      ? campaigns.filter(
          (c) =>
            c.campaign_name.toLowerCase().includes(q) ||
            c.channel.toLowerCase().includes(q) ||
            c.geo.toLowerCase().includes(q)
        )
      : [...campaigns];

    list.sort((a, b) => {
      const diff = a[sortField] - b[sortField];
      return sortAsc ? diff : -diff;
    });
    return list;
  }, [campaigns, search, sortField, sortAsc]);

  const toggleSort = (field: SortField) => {
    if (sortField === field) {
      setSortAsc(!sortAsc);
    } else {
      setSortField(field);
      setSortAsc(false);
    }
  };

  const maxFunnelCount = funnel[0]?.count || 1;

  return (
    <>
      <div className="grid-2">
        <div className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Daily Spend vs Cohort Return</h2>
              <p className="panel-subtitle">
                Track daily ad spend pacing against realized D30 ROAS, LTV ROAS, and CPA
              </p>
            </div>
            <div className="nav-tabs" style={{ padding: 3 }}>
              <button
                className={`nav-tab ${chartMode === "roas" ? "active" : ""}`}
                style={{ padding: "5px 10px", fontSize: 12 }}
                onClick={() => setChartMode("roas")}
              >
                ROAS View
              </button>
              <button
                className={`nav-tab ${chartMode === "cpa" ? "active" : ""}`}
                style={{ padding: "5px 10px", fontSize: 12 }}
                onClick={() => setChartMode("cpa")}
              >
                CPA & Conversions
              </button>
            </div>
          </div>

          <div style={{ width: "100%", height: 290 }}>
            <ResponsiveContainer>
              <ComposedChart data={trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                <XAxis
                  dataKey="date"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  tickFormatter={(v: string) => v.slice(5)}
                />
                <YAxis
                  yAxisId="left"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  tickFormatter={(v: number) => `$${Math.round(v / 1000)}k`}
                />
                <YAxis
                  yAxisId="right"
                  orientation="right"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  tickFormatter={(v: number) =>
                    chartMode === "roas" ? `${v.toFixed(1)}x` : `$${v.toFixed(0)}`
                  }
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
                <Bar
                  yAxisId="left"
                  dataKey="spend"
                  name="Daily Spend ($)"
                  fill="rgba(56, 189, 248, 0.45)"
                  radius={[4, 4, 0, 0]}
                />
                {chartMode === "roas" ? (
                  <>
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="d30_roas"
                      name="D30 ROAS"
                      stroke="#10b981"
                      strokeWidth={2.5}
                      dot={false}
                    />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="ltv_roas"
                      name="Pred. LTV ROAS"
                      stroke="#a78bfa"
                      strokeWidth={2}
                      strokeDasharray="4 4"
                      dot={false}
                    />
                  </>
                ) : (
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey="cpa"
                    name="Paid CPA ($)"
                    stroke="#f59e0b"
                    strokeWidth={2.5}
                    dot={false}
                  />
                )}
              </ComposedChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Mobile Conversion Funnel</h2>
              <p className="panel-subtitle">
                Full-funnel step conversion and blended unit cost
              </p>
            </div>
          </div>
          <div className="funnel-list">
            {funnel.map((stage, idx) => {
              const barPct =
                idx === 0
                  ? 100
                  : Math.max(4, Math.min(100, (Math.log10(stage.count + 1) / Math.log10(maxFunnelCount + 1)) * 100));
              return (
                <div className="funnel-row" key={stage.stage}>
                  <div className="funnel-meta">
                    <span style={{ fontWeight: 600 }}>{stage.stage}</span>
                    <span className="tabular" style={{ color: "#cbd5e1" }}>
                      {fmtNumber(stage.count)}{" "}
                      <span style={{ color: "#64748b" }}>
                        ({idx === 0 ? "100%" : `${stage.conversion_from_prev_pct}% step`} ·{" "}
                        {fmtCurrency(stage.cost_per_unit, idx === 0 ? 4 : 2)}/ea)
                      </span>
                    </span>
                  </div>
                  <div className="funnel-track">
                    <div
                      className="funnel-fill"
                      style={{
                        width: `${barPct}%`,
                        background:
                          idx === funnel.length - 1
                            ? "linear-gradient(90deg, #10b981, #34d399)"
                            : undefined,
                      }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      <div className="grid-equal">
        <div className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Ad Network ROAS & Spend Share</h2>
              <p className="panel-subtitle">
                Compare D7, D30, and Predicted LTV ROAS across acquisition channels
              </p>
            </div>
          </div>
          <div style={{ width: "100%", height: 240 }}>
            <ResponsiveContainer>
              <BarChart data={byChannel}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.12)" />
                <XAxis
                  dataKey="key"
                  tick={{ fill: "#94a3b8", fontSize: 11 }}
                  tickFormatter={(v: string) => v.replace(" Campaigns", "").replace(" Ads", "")}
                />
                <YAxis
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
                <Bar dataKey="d7_roas" name="D7 ROAS" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                <Bar dataKey="d30_roas" name="D30 ROAS" fill="#10b981" radius={[4, 4, 0, 0]} />
                <Bar dataKey="ltv_roas" name="LTV ROAS" fill="#818cf8" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="panel">
          <div className="panel-header">
            <div>
              <h2 className="panel-title">Platform Unit Economics</h2>
              <p className="panel-subtitle">iOS vs Android acquisition efficiency & monetization</p>
            </div>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th>Platform</th>
                  <th>Spend</th>
                  <th>Share</th>
                  <th>CPI</th>
                  <th>CPA</th>
                  <th>I2P CVR</th>
                  <th>D30 ROAS</th>
                  <th>LTV ROAS</th>
                </tr>
              </thead>
              <tbody>
                {byPlatform.map((row) => (
                  <tr key={row.key}>
                    <td style={{ fontWeight: 700 }}>{row.key}</td>
                    <td className="tabular">{fmtCompactCurrency(row.spend)}</td>
                    <td className="tabular">{fmtPct(row.spend_share_pct)}</td>
                    <td className="tabular">{fmtCurrency(row.cpi, 2)}</td>
                    <td className="tabular">{fmtCurrency(row.cpa, 2)}</td>
                    <td className="tabular">{fmtPct(row.install_to_paid_cvr)}</td>
                    <td className="tabular" style={{ color: "#34d399", fontWeight: 700 }}>
                      {fmtRoas(row.d30_roas)}
                    </td>
                    <td className="tabular">{fmtRoas(row.ltv_roas)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="panel">
        <div className="panel-header">
          <div>
            <h2 className="panel-title">Campaign Performance & Marginal ROAS Matrix</h2>
            <p className="panel-subtitle">
              Click any campaign row to inspect its 30-day trend, Hill saturation curve, and edit budget
            </p>
          </div>
          <div style={{ position: "relative", minWidth: 240 }}>
            <Search
              size={14}
              color="#64748b"
              style={{ position: "absolute", left: 10, top: 10 }}
            />
            <input
              className="text-input"
              style={{ paddingLeft: 30, width: "100%" }}
              placeholder="Search campaign, channel, geo..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
        </div>

        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Campaign</th>
                <th>Channel / Geo</th>
                <th>Daily Cap</th>
                <th style={{ cursor: "pointer" }} onClick={() => toggleSort("total_spend")}>
                  Spend <ArrowUpDown size={11} />
                </th>
                <th style={{ cursor: "pointer" }} onClick={() => toggleSort("conversions")}>
                  Paid Conv <ArrowUpDown size={11} />
                </th>
                <th style={{ cursor: "pointer" }} onClick={() => toggleSort("cpa")}>
                  CPA <ArrowUpDown size={11} />
                </th>
                <th style={{ cursor: "pointer" }} onClick={() => toggleSort("d30_roas")}>
                  D30 ROAS <ArrowUpDown size={11} />
                </th>
                <th style={{ cursor: "pointer" }} onClick={() => toggleSort("marginal_roas")}>
                  mROAS <ArrowUpDown size={11} />
                </th>
                <th style={{ cursor: "pointer" }} onClick={() => toggleSort("payback_days")}>
                  Payback <ArrowUpDown size={11} />
                </th>
                <th>Decision</th>
              </tr>
            </thead>
            <tbody>
              {filteredCampaigns.map((c) => {
                const beatingTarget = c.d30_roas >= c.target_roas;
                return (
                  <tr
                    key={c.campaign_id}
                    style={{ cursor: "pointer" }}
                    onClick={() => onSelectCampaign(c.campaign_id)}
                  >
                    <td>
                      <div style={{ fontWeight: 600 }}>{c.campaign_name}</div>
                      <div style={{ fontSize: 11, color: "#64748b" }}>
                        {c.platform} · {c.objective} · {c.status}
                      </div>
                    </td>
                    <td>
                      <div>{c.channel}</div>
                      <div style={{ fontSize: 11, color: "#94a3b8" }}>{c.geo}</div>
                    </td>
                    <td className="tabular">{fmtCurrency(c.current_daily_budget)}</td>
                    <td className="tabular">{fmtCompactCurrency(c.total_spend)}</td>
                    <td className="tabular">{fmtNumber(c.conversions)}</td>
                    <td className="tabular">{fmtCurrency(c.cpa, 2)}</td>
                    <td
                      className="tabular"
                      style={{
                        fontWeight: 700,
                        color: beatingTarget ? "#34d399" : c.d30_roas < c.target_roas * 0.75 ? "#fb7185" : "#fbbf24",
                      }}
                    >
                      {fmtRoas(c.d30_roas)}{" "}
                      <span style={{ fontSize: 11, color: "#64748b", fontWeight: 400 }}>
                        / {fmtRoas(c.target_roas)}
                      </span>
                    </td>
                    <td className="tabular">{fmtRoas(c.marginal_roas)}</td>
                    <td className="tabular">{c.payback_days.toFixed(0)}d</td>
                    <td>
                      <span className={actionBadgeClass(c.recommended_action)}>
                        {actionLabel(c.recommended_action)}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </>
  );
}
