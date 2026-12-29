import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  BarChart3,
  Database,
  Info,
  Sliders,
  Zap,
} from "lucide-react";
import { actOnDecision, fetchDashboard } from "./api/client";
import { BudgetOptimizerTab } from "./components/BudgetOptimizerTab";
import { CampaignModal } from "./components/CampaignModal";
import { DatasetModal } from "./components/DatasetModal";
import { DecisionQueueTab } from "./components/DecisionQueueTab";
import { KPICards } from "./components/KPICards";
import { OverviewTab } from "./components/OverviewTab";
import { DashboardResponse, DecisionStatus } from "./types";

type ActiveTab = "overview" | "decisions" | "optimizer";

export default function App() {
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [activeTab, setActiveTab] = useState<ActiveTab>("overview");
  const [channel, setChannel] = useState("ALL");
  const [platform, setPlatform] = useState("ALL");
  const [geo, setGeo] = useState("ALL");
  const [days, setDays] = useState<number>(30);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedCampaignId, setSelectedCampaignId] = useState<string | null>(null);
  const [showDatasetModal, setShowDatasetModal] = useState(false);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetchDashboard({ channel, platform, geo, days });
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, [channel, platform, geo, days]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  const handleActDecision = async (decisionId: string, status: DecisionStatus) => {
    await actOnDecision(decisionId, status);
    await loadDashboard();
  };

  const pendingActionCount =
    data?.decisions.filter((d) => d.status === "PENDING" && d.action !== "HOLD").length ?? 0;

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-wrap">
          <div className="brand-logo">
            <Activity size={22} />
          </div>
          <div>
            <h1 className="brand-title">AdPulse Decision Engine</h1>
            <p className="brand-subtitle">
              Mobile Campaign ROAS, Conversion Funnel & Diminishing-Returns Budget Optimizer
            </p>
          </div>
        </div>

        <div className="topbar-actions">
          {data && (
            <span style={{ fontSize: 12, color: "#94a3b8" }}>
              {data.dataset.date_start} → {data.dataset.date_end} ·{" "}
              <strong style={{ color: "#e2e8f0" }}>{data.dataset.campaign_count}</strong> campaigns
            </span>
          )}
          <button className="btn btn-primary" onClick={() => setShowDatasetModal(true)}>
            <Database size={15} /> Dataset / Upload CSV
          </button>
        </div>
      </header>

      {error && <div className="alert-banner alert-error">{error}</div>}

      {data && data.dataset.warnings.length > 0 && (
        <div className="alert-banner alert-info">
          <Info size={16} />
          <span>{data.dataset.warnings.join(" ")}</span>
        </div>
      )}

      <div className="filter-bar">
        <nav className="nav-tabs">
          <button
            className={`nav-tab ${activeTab === "overview" ? "active" : ""}`}
            onClick={() => setActiveTab("overview")}
          >
            <BarChart3 size={15} /> Portfolio & Funnel
          </button>
          <button
            className={`nav-tab ${activeTab === "decisions" ? "active" : ""}`}
            onClick={() => setActiveTab("decisions")}
          >
            <Zap size={15} /> Decision Queue
            {pendingActionCount > 0 && <span className="tab-badge">{pendingActionCount}</span>}
          </button>
          <button
            className={`nav-tab ${activeTab === "optimizer" ? "active" : ""}`}
            onClick={() => setActiveTab("optimizer")}
          >
            <Sliders size={15} /> Budget Simulator
          </button>
        </nav>

        <div className="filters-group">
          <select
            className="select-input"
            value={channel}
            onChange={(e) => setChannel(e.target.value)}
          >
            <option value="ALL">All Channels</option>
            {data?.dataset.channels.map((ch) => (
              <option key={ch} value={ch}>
                {ch}
              </option>
            ))}
          </select>

          <select
            className="select-input"
            value={platform}
            onChange={(e) => setPlatform(e.target.value)}
          >
            <option value="ALL">All Platforms</option>
            {data?.dataset.platforms.map((pl) => (
              <option key={pl} value={pl}>
                {pl}
              </option>
            ))}
          </select>

          <select
            className="select-input"
            value={geo}
            onChange={(e) => setGeo(e.target.value)}
          >
            <option value="ALL">All Geos</option>
            {data?.dataset.geos.map((g) => (
              <option key={g} value={g}>
                {g}
              </option>
            ))}
          </select>

          <select
            className="select-input"
            value={days}
            onChange={(e) => setDays(parseInt(e.target.value, 10))}
          >
            <option value={7}>Last 7 Days</option>
            <option value={14}>Last 14 Days</option>
            <option value={30}>Last 30 Days</option>
            <option value={60}>Last 60 Days</option>
          </select>
        </div>
      </div>

      {loading && !data ? (
        <div className="panel" style={{ textAlign: "center", padding: 48, color: "#94a3b8" }}>
          Loading AdPulse analytics engine...
        </div>
      ) : (
        data && (
          <>
            <KPICards kpis={data.kpis} decisions={data.decisions} />

            {activeTab === "overview" && (
              <OverviewTab
                trends={data.trends}
                funnel={data.funnel}
                byChannel={data.by_channel}
                byPlatform={data.by_platform}
                campaigns={data.campaigns}
                onSelectCampaign={setSelectedCampaignId}
              />
            )}

            {activeTab === "decisions" && (
              <DecisionQueueTab
                decisions={data.decisions}
                onActDecision={handleActDecision}
                onSelectCampaign={setSelectedCampaignId}
              />
            )}

            {activeTab === "optimizer" && (
              <BudgetOptimizerTab
                onApplied={loadDashboard}
                onSelectCampaign={setSelectedCampaignId}
              />
            )}
          </>
        )
      )}

      {selectedCampaignId && (
        <CampaignModal
          campaignId={selectedCampaignId}
          onClose={() => setSelectedCampaignId(null)}
          onUpdated={loadDashboard}
        />
      )}

      {showDatasetModal && data && (
        <DatasetModal
          dataset={data.dataset}
          onClose={() => setShowDatasetModal(false)}
          onLoaded={loadDashboard}
        />
      )}
    </div>
  );
}
