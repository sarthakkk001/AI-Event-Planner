import React from "react";

const STATUS_CONFIG = {
  draft: { bg: "bg-slate-100/90 text-slate-700 border-slate-200/80", dot: "bg-slate-400" },
  ai_planning: { bg: "bg-violet-50 text-violet-700 border-violet-200/80", dot: "bg-violet-500" },
  awaiting_approval: { bg: "bg-amber-50 text-amber-800 border-amber-200/80", dot: "bg-amber-500" },
  approved: { bg: "bg-emerald-50 text-emerald-700 border-emerald-200/80", dot: "bg-emerald-500" },
  in_progress: { bg: "bg-blue-50 text-blue-700 border-blue-200/80", dot: "bg-blue-600" },
  completed: { bg: "bg-teal-50 text-teal-800 border-teal-200/80", dot: "bg-teal-600" },
  cancelled: { bg: "bg-rose-50 text-rose-700 border-rose-200/80", dot: "bg-rose-500" },
};

const RISK_CONFIG = {
  low: "bg-emerald-50/80 text-emerald-700 border-emerald-200/80",
  medium: "bg-amber-50/80 text-amber-800 border-amber-200/80",
  high: "bg-orange-50/80 text-orange-800 border-orange-200/80",
  critical: "bg-rose-50 text-rose-700 border-rose-200",
};

const PRIORITY_CONFIG = {
  low: "bg-slate-100 text-slate-600 border-slate-200/60",
  medium: "bg-blue-50 text-blue-700 border-blue-200/60",
  high: "bg-amber-50 text-amber-800 border-amber-200/60",
  critical: "bg-rose-50 text-rose-700 border-rose-200/70",
};

export function StatusBadge({ status }) {
  const cfg = STATUS_CONFIG[status] || STATUS_CONFIG.draft;
  const label = (status || "draft").replace(/_/g, " ");
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-md border px-2 py-0.5 text-[11px] font-medium capitalize ${cfg.bg}`}
    >
      <span className={`h-1.5 w-1.5 shrink-0 rounded-full ${cfg.dot}`} />
      {label}
    </span>
  );
}

export function RiskBadge({ level }) {
  const cls = RISK_CONFIG[level] || RISK_CONFIG.low;
  return (
    <span
      className={`inline-flex shrink-0 items-center whitespace-nowrap rounded-md border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider ${cls}`}
    >
      {level || "low"} risk
    </span>
  );
}

export function PriorityBadge({ priority }) {
  const cls = PRIORITY_CONFIG[priority] || PRIORITY_CONFIG.medium;
  return (
    <span
      className={`inline-flex shrink-0 items-center whitespace-nowrap rounded-md border px-2 py-0.5 text-[11px] font-medium capitalize ${cls}`}
    >
      {priority || "medium"}
    </span>
  );
}
