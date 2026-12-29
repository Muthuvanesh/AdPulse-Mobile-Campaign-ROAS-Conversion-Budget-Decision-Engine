import { useState } from "react";
import { Download, RotateCcw, Upload, X } from "lucide-react";
import { resetSyntheticDataset, uploadDataset } from "../api/client";
import { DatasetInfo } from "../types";

interface DatasetModalProps {
  dataset: DatasetInfo;
  onClose: () => void;
  onLoaded: () => Promise<void>;
}

export function DatasetModal({ dataset, onClose, onLoaded }: DatasetModalProps) {
  const [file, setFile] = useState<File | null>(null);
  const [seed, setSeed] = useState(42);
  const [days, setDays] = useState(30);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleUpload = async () => {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      await uploadDataset(file);
      await onLoaded();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async () => {
    setBusy(true);
    setError(null);
    try {
      await resetSyntheticDataset(seed, days);
      await onLoaded();
      onClose();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate synthetic dataset.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="modal-card" style={{ maxWidth: 620 }} onClick={(e) => e.stopPropagation()}>
        <div className="panel-header">
          <div>
            <h2 className="panel-title">Dataset Manager (CSV / JSON & Synthetic Generator)</h2>
            <p className="panel-subtitle">
              Active: {dataset.source_name} ({dataset.row_count} rows, {dataset.campaign_count} campaigns)
            </p>
          </div>
          <button className="btn btn-sm" onClick={onClose}>
            <X size={15} /> Close
          </button>
        </div>

        {error && <div className="alert-banner alert-error">{error}</div>}

        <div style={{ display: "flex", flexDirection: "column", gap: 18 }}>
          <div
            style={{
              padding: 16,
              borderRadius: 12,
              border: "1px dashed rgba(56, 189, 248, 0.45)",
              background: "rgba(8, 13, 26, 0.55)",
            }}
          >
            <h3 style={{ margin: "0 0 6px", fontSize: 14 }}>Upload Campaign CSV or JSON</h3>
            <p style={{ margin: "0 0 12px", fontSize: 12, color: "#94a3b8" }}>
              Minimum required columns: <code>date</code>, <code>campaign_name</code> (or{" "}
              <code>campaign</code>), <code>spend</code> (or <code>cost</code>). Optional: channel,
              platform, geo, daily_budget, impressions, clicks, installs, trials, conversions,
              d1_revenue, d7_revenue, d30_revenue, predicted_ltv_revenue, target_roas.
            </p>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 10, alignItems: "center" }}>
              <input
                type="file"
                accept=".csv,.json"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
              />
              <button
                className="btn btn-primary"
                disabled={!file || busy}
                onClick={() => void handleUpload()}
              >
                <Upload size={14} /> {busy ? "Uploading..." : "Ingest Dataset"}
              </button>
              <a className="btn" href="/api/dataset/template.csv" download>
                <Download size={14} /> Download Sample CSV
              </a>
            </div>
          </div>

          <div
            style={{
              padding: 16,
              borderRadius: 12,
              background: "rgba(21, 32, 56, 0.65)",
              border: "1px solid rgba(148, 163, 184, 0.14)",
            }}
          >
            <h3 style={{ margin: "0 0 6px", fontSize: 14 }}>Generate Synthetic Mobile Portfolio</h3>
            <p style={{ margin: "0 0 12px", fontSize: 12, color: "#94a3b8" }}>
              Re-seed realistic 14-campaign mobile UA telemetry across Apple Search Ads, Meta, Google UAC, TikTok, AppLovin, and Unity.
            </p>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 12, alignItems: "flex-end" }}>
              <div>
                <div style={{ fontSize: 11, color: "#94a3b8", marginBottom: 4 }}>Seed</div>
                <input
                  type="number"
                  className="text-input tabular"
                  style={{ width: 95 }}
                  value={seed}
                  onChange={(e) => setSeed(parseInt(e.target.value, 10) || 42)}
                />
              </div>
              <div>
                <div style={{ fontSize: 11, color: "#94a3b8", marginBottom: 4 }}>History Days</div>
                <select
                  className="select-input"
                  value={days}
                  onChange={(e) => setDays(parseInt(e.target.value, 10))}
                >
                  <option value={14}>14 Days</option>
                  <option value={30}>30 Days</option>
                  <option value={60}>60 Days</option>
                </select>
              </div>
              <button className="btn" disabled={busy} onClick={() => void handleReset()}>
                <RotateCcw size={14} /> Generate Portfolio
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
