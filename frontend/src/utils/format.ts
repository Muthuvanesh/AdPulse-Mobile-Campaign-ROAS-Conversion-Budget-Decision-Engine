import { DecisionAction, PriorityLevel } from "../types";

export function fmtCurrency(val: number, decimals = 0): string {
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(val);
}

export function fmtCompactCurrency(val: number): string {
  const abs = Math.abs(val);
  const sign = val < 0 ? "-" : "";
  if (abs >= 10_000_000) {
    return `${sign}₹${(abs / 10_000_000).toFixed(2)} Cr`;
  }
  if (abs >= 100_000) {
    return `${sign}₹${(abs / 100_000).toFixed(2)} L`;
  }
  if (abs >= 1_000) {
    return `${sign}₹${(abs / 1_000).toFixed(1)}k`;
  }
  return fmtCurrency(val, 0);
}

export function fmtNumber(val: number): string {
  return new Intl.NumberFormat("en-IN").format(Math.round(val));
}

export function fmtRoas(val: number): string {
  return `${val.toFixed(2)}x`;
}

export function fmtPct(val: number, showSign = false): string {
  const sign = showSign && val > 0 ? "+" : "";
  return `${sign}${val.toFixed(1)}%`;
}

export function actionLabel(action: DecisionAction): string {
  switch (action) {
    case "SCALE":
      return "Scale Budget";
    case "REALLOCATE":
      return "Reallocate";
    case "OPTIMIZE_CREATIVE":
      return "Refresh Creative";
    case "CAP_BID":
      return "Cap Bid / Trim";
    case "PAUSE":
      return "Pause Campaign";
    case "HOLD":
      return "Hold Steady";
  }
}

export function actionBadgeClass(action: DecisionAction): string {
  return `badge badge-${action.toLowerCase()}`;
}

export function priorityColor(priority: PriorityLevel): string {
  switch (priority) {
    case "CRITICAL":
      return "#fb7185";
    case "HIGH":
      return "#fbbf24";
    case "MEDIUM":
      return "#38bdf8";
    case "LOW":
      return "#94a3b8";
  }
}
