import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  CheckCircle2,
  Cpu,
  Plus,
  Sparkles,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import api, { extractErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { CardSkeleton, TableSkeleton } from "../components/ui/LoadingSkeleton";
import { EmptyState, ErrorState } from "../components/ui/StateDisplay";
import { PriorityBadge, RiskBadge, StatusBadge } from "../components/ui/StatusBadge";
import { formatCurrency, formatDate } from "../utils/format";

const CHART_COLORS = ["#2563EB", "#6D28D9", "#0891B2", "#10B981", "#F59E0B", "#EC4899"];

function CustomTooltip({ active, payload, label, currencyFormatter }) {
  if (!active || !payload || !payload.length) return null;
  return (
    <div className="rounded-lg border border-white/10 bg-navy-950 px-3 py-2 text-xs text-white shadow-xl">
      {label && <p className="mb-1 font-semibold text-slate-200">{label}</p>}
      {payload.map((entry, idx) => (
        <div key={idx} className="flex items-center justify-between gap-4 py-0.5">
          <span className="flex items-center gap-1.5 text-slate-300">
            <span className="h-2 w-2 rounded-full" style={{ backgroundColor: entry.color }} />
            {entry.name}
          </span>
          <span className="font-mono font-semibold tabular-nums">
            {currencyFormatter ? currencyFormatter(entry.value) : entry.value}
          </span>
        </div>
      ))}
    </div>
  );
}

export default function DashboardPage() {
  const { organization, canManageEvents } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const currency = organization?.default_currency || "USD";

  const fetchDashboard = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const res = await api.get("/dashboard");
      setData(res.data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load dashboard telemetry"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard, organization?.id]);

  if (loading) {
    return (
      <div className="space-y-6">
        <CardSkeleton count={6} />
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
          <TableSkeleton rows={4} />
          <TableSkeleton rows={4} />
        </div>
      </div>
    );
  }

  if (error) {
    return <ErrorState title="Dashboard unavailable" message={error} onRetry={fetchDashboard} />;
  }

  const kpis = data?.kpis || {};
  const charts = data?.charts || {};
  const agentStats = charts.agent_stats || {};
  const taskCompletion = charts.task_completion || {};

  const kpiStrip = [
    {
      label: "Total Events",
      value: kpis.total_events ?? 0,
      sub: "Active portfolio",
    },
    {
      label: "Upcoming",
      value: kpis.upcoming_events ?? 0,
      sub: "Scheduled ahead",
    },
    {
      label: "Planned Budget",
      value: formatCurrency(kpis.total_planned_budget ?? 0, currency),
      sub: "Allocated ceiling",
    },
    {
      label: "Avg Utilization",
      value: `${kpis.avg_budget_utilization ?? 0}%`,
      sub: "Actual vs planned",
    },
    {
      label: "Pending Tasks",
      value: kpis.pending_tasks ?? 0,
      sub: `${taskCompletion.percentage ?? 0}% complete`,
    },
    {
      label: "High-Risk Events",
      value: kpis.high_risk_events ?? 0,
      sub: (kpis.high_risk_events ?? 0) > 0 ? "Requires review" : "All clear",
      alert: (kpis.high_risk_events ?? 0) > 0,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Executive Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.08em] text-slate-400">
            Organizational Telemetry
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">
            Executive Overview
          </h1>
        </div>
        {canManageEvents && (
          <Link to="/events/new" className="enterprise-btn-primary">
            <Plus className="h-3.5 w-3.5" />
            New Event Plan
          </Link>
        )}
      </div>

      {/* Overlapping Schedule Alert */}
      {data?.date_conflicts?.length > 0 && (
        <div className="flex items-start gap-3 rounded-xl border border-amber-200/90 bg-amber-50/70 px-4 py-3 text-xs text-amber-950">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
          <div>
            <span className="font-semibold">Schedule Overlap Detected: </span>
            <span className="text-amber-800">
              {data.date_conflicts
                .map((c) => `${formatDate(c.date)} (${c.events.map((e) => e.name).join(" & ")})`)
                .join(" · ")}
            </span>
          </div>
        </div>
      )}

      {/* Unified Stripe-style Metric Strip */}
      <div className="enterprise-card grid grid-cols-2 divide-y divide-slate-100 sm:grid-cols-3 lg:grid-cols-6 lg:divide-x lg:divide-y-0">
        {kpiStrip.map((item) => (
          <div key={item.label} className="p-4 sm:p-5">
            <p className="text-[11px] font-medium text-slate-500">{item.label}</p>
            <p
              className={`mt-2 text-2xl font-semibold tracking-tight tabular-nums ${
                item.alert ? "text-rose-600" : "text-slate-900"
              }`}
            >
              {item.value}
            </p>
            <p className={`mt-1 text-[11px] ${item.alert ? "font-medium text-rose-600" : "text-slate-400"}`}>
              {item.sub}
            </p>
          </div>
        ))}
      </div>

      {/* Primary Charts Row */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="enterprise-card p-5 lg:col-span-2">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">Planned vs Actual Budget</h2>
              <p className="text-xs text-slate-500">Budget ceilings compared against recorded expenses</p>
            </div>
            <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[10px] font-medium text-slate-600">
              {currency}
            </span>
          </div>
          {charts.planned_vs_actual?.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.planned_vs_actual} barGap={4}>
                  <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                  <XAxis
                    dataKey="name"
                    axisLine={false}
                    tickLine={false}
                    tick={{ fontSize: 11, fill: "#64748B" }}
                  />
                  <YAxis
                    axisLine={false}
                    tickLine={false}
                    tick={{ fontSize: 11, fill: "#64748B" }}
                  />
                  <Tooltip
                    cursor={{ fill: "rgba(15, 23, 42, 0.03)" }}
                    content={<CustomTooltip currencyFormatter={(v) => formatCurrency(v, currency)} />}
                  />
                  <Legend wrapperStyle={{ fontSize: 11, paddingTop: 8 }} />
                  <Bar isAnimationActive={false} dataKey="planned" name="Planned" fill="#2563EB" radius={[4, 4, 0, 0]} maxBarSize={36} />
                  <Bar isAnimationActive={false} dataKey="actual" name="Actual" fill="#6D28D9" radius={[4, 4, 0, 0]} maxBarSize={36} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <EmptyState title="No budget records" description="Create an event to analyze planned vs actual spend." />
          )}
        </div>

        {/* Execution Velocity + Agent Audits */}
        <div className="flex flex-col gap-5">
          <div className="enterprise-card p-5">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-slate-900">Task Completion</h2>
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            </div>
            <div className="mt-3 flex items-baseline gap-2">
              <span className="text-3xl font-semibold tracking-tight text-slate-900 tabular-nums">
                {taskCompletion.percentage ?? 0}%
              </span>
              <span className="text-xs text-slate-500 tabular-nums">
                ({taskCompletion.completed ?? 0}/{ (taskCompletion.completed ?? 0) + (taskCompletion.pending ?? 0) } tasks)
              </span>
            </div>
            <div className="mt-3.5 h-2 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full rounded-full bg-slate-900 transition-all"
                style={{ width: `${Math.min(100, taskCompletion.percentage ?? 0)}%` }}
              />
            </div>
          </div>

          <div className="enterprise-card flex-1 p-5">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-sm font-semibold text-slate-900">Agent Trio Audits</h2>
                <p className="text-xs text-slate-500 tabular-nums">
                  {agentStats.total_runs ?? 0} runs · {agentStats.avg_iterations ?? 0} avg loops
                </p>
              </div>
              <Cpu className="h-4 w-4 text-blue-600" />
            </div>
            <div className="mt-3 h-32 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={agentStats.chart || []} layout="vertical" margin={{ left: -12 }}>
                  <XAxis type="number" hide />
                  <YAxis
                    type="category"
                    dataKey="label"
                    width={72}
                    axisLine={false}
                    tickLine={false}
                    tick={{ fontSize: 11, fill: "#475569" }}
                  />
                  <Tooltip content={<CustomTooltip />} />
                  <Bar dataKey="count" name="Runs" fill="#2563EB" radius={[0, 4, 4, 0]} barSize={14} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      </div>

      {/* Distribution Charts Row */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <div className="enterprise-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Monthly Event Cadence</h2>
          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.monthly_events || []}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" />
                <XAxis dataKey="month" axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "#64748B" }} />
                <YAxis allowDecimals={false} axisLine={false} tickLine={false} tick={{ fontSize: 11, fill: "#64748B" }} />
                <Tooltip content={<CustomTooltip />} />
                <Bar dataKey="events" name="Events" fill="#0891B2" radius={[4, 4, 0, 0]} maxBarSize={32} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Event Types</h2>
          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.category_distribution || []}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={44}
                  outerRadius={72}
                  paddingAngle={3}
                  strokeWidth={0}
                >
                  {(charts.category_distribution || []).map((_, idx) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip />} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="enterprise-card p-5">
          <h2 className="mb-3 text-sm font-semibold text-slate-900">Budget Allocation</h2>
          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.budget_breakdown || []}
                  dataKey="value"
                  nameKey="name"
                  innerRadius={44}
                  outerRadius={72}
                  paddingAngle={2}
                  strokeWidth={0}
                >
                  {(charts.budget_breakdown || []).map((_, idx) => (
                    <Cell key={idx} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip content={<CustomTooltip currencyFormatter={(v) => formatCurrency(v, currency)} />} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
              </PieChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Operational Lists */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="enterprise-card overflow-hidden">
          <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
            <h2 className="text-sm font-semibold text-slate-900">Upcoming Events</h2>
            <Link to="/events" className="text-xs font-medium text-blue-600 hover:text-blue-700">
              All events →
            </Link>
          </div>
          {data?.upcoming_events?.length > 0 ? (
            <div className="divide-y divide-slate-100">
              {data.upcoming_events.map((ev) => (
                <Link
                  key={ev.id}
                  to={`/events/${ev.id}`}
                  className="flex items-center justify-between gap-3 px-5 py-3.5 transition hover:bg-slate-50/80"
                >
                  <div className="min-w-0">
                    <p className="truncate text-[13px] font-semibold text-slate-900">{ev.name}</p>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {formatDate(ev.event_date)} · {ev.location}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-2">
                    <StatusBadge status={ev.status} />
                    <ArrowUpRight className="h-3.5 w-3.5 text-slate-400" />
                  </div>
                </Link>
              ))}
            </div>
          ) : (
            <p className="px-5 py-8 text-center text-xs text-slate-500">No upcoming events.</p>
          )}
        </div>

        <div className="space-y-5">
          <div className="enterprise-card overflow-hidden">
            <div className="flex items-center justify-between border-b border-slate-100 px-5 py-3.5">
              <h2 className="text-sm font-semibold text-slate-900">Approval Queue</h2>
              <span className="rounded-md bg-amber-100 px-2 py-0.5 font-mono text-[11px] font-semibold text-amber-800">
                {data?.pending_approvals?.length ?? 0}
              </span>
            </div>
            {data?.pending_approvals?.length > 0 ? (
              <div className="divide-y divide-slate-100">
                {data.pending_approvals.map((ev) => (
                  <Link
                    key={ev.id}
                    to={`/events/${ev.id}`}
                    className="flex items-center justify-between px-5 py-3 transition hover:bg-slate-50"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-semibold text-slate-900">{ev.name}</p>
                      <p className="text-[11px] text-slate-500 tabular-nums">
                        {formatCurrency(ev.total_budget, ev.currency)} · {ev.expected_guests} guests
                      </p>
                    </div>
                    <span className="text-xs font-semibold text-blue-600">Review →</span>
                  </Link>
                ))}
              </div>
            ) : (
              <p className="px-5 py-6 text-center text-xs text-slate-500">No pending approvals.</p>
            )}
          </div>

          <div className="enterprise-card overflow-hidden">
            <div className="border-b border-slate-100 px-5 py-3.5">
              <h2 className="text-sm font-semibold text-slate-900">High-Priority Tasks</h2>
            </div>
            {data?.high_priority_tasks?.length > 0 ? (
              <div className="divide-y divide-slate-100">
                {data.high_priority_tasks.slice(0, 5).map((t) => (
                  <Link
                    key={t.id}
                    to={`/events/${t.event_id}`}
                    className="flex items-center justify-between gap-2 px-5 py-2.5 transition hover:bg-slate-50"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium text-slate-900">{t.title}</p>
                      <p className="truncate text-[11px] text-slate-500">
                        {t.event_name} · Due {formatDate(t.due_date)}
                      </p>
                    </div>
                    <PriorityBadge priority={t.priority} />
                  </Link>
                ))}
              </div>
            ) : (
              <p className="px-5 py-6 text-center text-xs text-slate-500">No open high-priority tasks.</p>
            )}
          </div>
        </div>
      </div>

      {/* Bottom Row: AI Recommendations + Audit Feed */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <div className="enterprise-card overflow-hidden">
          <div className="flex items-center gap-2 border-b border-slate-100 px-5 py-3.5">
            <Sparkles className="h-4 w-4 text-violet-600" />
            <h2 className="text-sm font-semibold text-slate-900">AI Risk Recommendations</h2>
          </div>
          {data?.ai_recommendations?.length > 0 ? (
            <div className="divide-y divide-slate-100">
              {data.ai_recommendations.map((rec, idx) => (
                <Link
                  key={idx}
                  to={`/events/${rec.event_id}`}
                  className="block px-5 py-3.5 transition hover:bg-slate-50/70"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-xs font-semibold text-slate-900">{rec.title}</p>
                    <RiskBadge level={rec.severity} />
                  </div>
                  <p className="mt-1 text-xs text-slate-600">{rec.recommendation}</p>
                  <p className="mt-1 text-[11px] font-medium text-blue-600">{rec.event_name}</p>
                </Link>
              ))}
            </div>
          ) : (
            <p className="px-5 py-8 text-center text-xs text-slate-500">
              No unresolved AI recommendations.
            </p>
          )}
        </div>

        <div className="enterprise-card overflow-hidden">
          <div className="flex items-center gap-2 border-b border-slate-100 px-5 py-3.5">
            <Activity className="h-4 w-4 text-blue-600" />
            <h2 className="text-sm font-semibold text-slate-900">Audit Activity Feed</h2>
          </div>
          {data?.recent_activities?.length > 0 ? (
            <div className="divide-y divide-slate-100">
              {data.recent_activities.map((act) => (
                <div key={act.id} className="flex items-center justify-between gap-3 px-5 py-2.5">
                  <div className="min-w-0">
                    <p className="truncate text-xs text-slate-700">
                      <span className="font-semibold text-slate-900">{act.actor_name}</span> ·{" "}
                      {act.action.replace(/_/g, " ")}
                    </p>
                    <p className="font-mono text-[10px] text-slate-400">
                      {act.entity_type} {act.entity_id ? `#${act.entity_id}` : ""}
                    </p>
                  </div>
                  <span className="shrink-0 font-mono text-[10px] text-slate-400">
                    {formatDate(act.created_at)}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="px-5 py-8 text-center text-xs text-slate-500">No activity recorded.</p>
          )}
        </div>
      </div>
    </div>
  );
}
