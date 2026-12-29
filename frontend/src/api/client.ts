import {
  CampaignDetail,
  CampaignStatus,
  DashboardResponse,
  DatasetInfo,
  DecisionItem,
  DecisionStatus,
  OptimizationRequest,
  OptimizationResult,
} from "../types";

const API_BASE = "/api";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, init);
  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      message = err.detail || message;
    } catch {
      // ignore json parse failure
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
}

export interface DashboardFilters {
  channel?: string;
  platform?: string;
  geo?: string;
  days?: number;
}

export function fetchDashboard(filters: DashboardFilters = {}): Promise<DashboardResponse> {
  const params = new URLSearchParams();
  if (filters.channel && filters.channel !== "ALL") params.set("channel", filters.channel);
  if (filters.platform && filters.platform !== "ALL") params.set("platform", filters.platform);
  if (filters.geo && filters.geo !== "ALL") params.set("geo", filters.geo);
  if (filters.days) params.set("days", String(filters.days));
  const qs = params.toString();
  return request<DashboardResponse>(`/dashboard${qs ? `?${qs}` : ""}`);
}

export function fetchCampaignDetail(campaignId: string): Promise<CampaignDetail> {
  return request<CampaignDetail>(`/campaigns/${encodeURIComponent(campaignId)}`);
}

export function updateCampaignBudget(
  campaignId: string,
  daily_budget: number,
  status?: CampaignStatus
): Promise<{ status: string; campaign_id: string }> {
  return request(`/campaigns/${encodeURIComponent(campaignId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ daily_budget, status }),
  });
}

export function runOptimization(payload: OptimizationRequest): Promise<OptimizationResult> {
  return request<OptimizationResult>("/optimize", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
}

export function applyOptimization(allocations: Record<string, number>): Promise<{ updated_campaigns: number }> {
  return request("/optimize/apply", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ allocations }),
  });
}

export function actOnDecision(
  decisionId: string,
  decisionStatus: DecisionStatus
): Promise<DecisionItem> {
  return request<DecisionItem>(`/decisions/${encodeURIComponent(decisionId)}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision_status: decisionStatus }),
  });
}

export async function uploadDataset(file: File): Promise<DatasetInfo> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE}/dataset/upload`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    let message = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      message = err.detail || message;
    } catch {
      // ignore
    }
    throw new Error(message);
  }
  return res.json() as Promise<DatasetInfo>;
}

export function resetSyntheticDataset(seed = 42, days = 30): Promise<DatasetInfo> {
  return request<DatasetInfo>(`/dataset/reset-synthetic?seed=${seed}&days=${days}`, {
    method: "POST",
  });
}
