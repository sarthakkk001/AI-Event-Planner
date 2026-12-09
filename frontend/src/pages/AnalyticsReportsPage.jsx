import React, { useCallback, useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText, ShieldCheck } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { TableSkeleton } from "../components/ui/LoadingSkeleton";
import { ErrorState } from "../components/ui/StateDisplay";
import { RiskBadge, StatusBadge } from "../components/ui/StatusBadge";
import { formatCurrency, formatDate } from "../utils/format";

export default function AnalyticsReportsPage() {
  const { canManageEvents } = useAuth();
  const toast = useToast();

  const [events, setEvents] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchData = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const evRes = await api.get("/events", { params: { per_page: 50 } });
      setEvents(evRes.data.events || []);

      if (canManageEvents) {
        const logRes = await api.get("/audit-logs", { params: { per_page: 25 } });
        setAuditLogs(logRes.data.audit_logs || []);
      }
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load reports and audit logs"));
    } finally {
      setLoading(false);
    }
  }, [canManageEvents]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  const downloadExport = async (eventId, fmt, filename) => {
    try {
      const response = await api.get(`/events/${eventId}/export`, {
        params: { format: fmt },
        responseType: "blob",
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement("a");
      link.href = url;
      link.setAttribute("download", filename);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(url);
      toast.success("Export Downloaded", filename);
    } catch (err) {
      toast.error("Export failed", extractErrorMessage(err));
    }
  };

  if (loading) return <TableSkeleton rows={6} />;
  if (error) return <ErrorState message={error} onRetry={fetchData} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Executive Reports &amp; Audit Trail
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Export PDF event plans, AI risk assessment reports, budget spreadsheets, and review immutable audit logs.
        </p>
      </div>

      {/* Event Export Center */}
      <div className="enterprise-card overflow-hidden">
        <div className="border-b border-slate-100 p-5">
          <h2 className="text-sm font-semibold text-slate-900">Event Reports &amp; Exports</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Event</th>
                <th className="px-4 py-3">Status &amp; Risk</th>
                <th className="px-4 py-3">Budget Utilization</th>
                <th className="px-4 py-3 text-right">Exports</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {events.map((ev) => (
                <tr key={ev.id}>
                  <td className="px-4 py-3.5">
                    <p className="font-semibold text-slate-900">{ev.name}</p>
                    <p className="text-slate-500">
                      {formatDate(ev.event_date)} · {ev.expected_guests} guests
                    </p>
                  </td>
                  <td className="px-4 py-3.5">
                    <div className="flex items-center gap-1.5">
                      <StatusBadge status={ev.status} />
                      <RiskBadge level={ev.risk_level} />
                    </div>
                  </td>
                  <td className="px-4 py-3.5 font-medium text-slate-700">
                    {formatCurrency(ev.actual_spent, ev.currency)} /{" "}
                    {formatCurrency(ev.total_budget, ev.currency)} ({ev.budget_utilization_pct}%)
                  </td>
                  <td className="px-4 py-3.5 text-right">
                    <div className="inline-flex flex-wrap justify-end gap-1.5">
                      <button
                        onClick={() => downloadExport(ev.id, "pdf", `event-${ev.id}-executive-plan.pdf`)}
                        className="enterprise-btn-secondary px-2.5 py-1 text-xs"
                      >
                        <FileText className="h-3.5 w-3.5 text-blue-600" />
                        Plan PDF
                      </button>
                      <button
                        onClick={() => downloadExport(ev.id, "risk_pdf", `event-${ev.id}-risk-report.pdf`)}
                        className="enterprise-btn-secondary px-2.5 py-1 text-xs"
                      >
                        <Download className="h-3.5 w-3.5 text-amber-600" />
                        Risk PDF
                      </button>
                      <button
                        onClick={() => downloadExport(ev.id, "budget_csv", `event-${ev.id}-budget.csv`)}
                        className="enterprise-btn-secondary px-2.5 py-1 text-xs"
                      >
                        <FileSpreadsheet className="h-3.5 w-3.5 text-emerald-600" />
                        Budget CSV
                      </button>
                      <button
                        onClick={() => downloadExport(ev.id, "tasks_csv", `event-${ev.id}-tasks.csv`)}
                        className="enterprise-btn-secondary px-2.5 py-1 text-xs"
                      >
                        Tasks CSV
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Audit Logs */}
      {canManageEvents && (
        <div className="enterprise-card overflow-hidden">
          <div className="flex items-center gap-2 border-b border-slate-100 p-5">
            <ShieldCheck className="h-4 w-4 text-blue-600" />
            <h2 className="text-sm font-semibold text-slate-900">Organizational Audit Logs</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Actor</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Entity</th>
                  <th className="px-4 py-3">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {auditLogs.map((log) => (
                  <tr key={log.id}>
                    <td className="px-4 py-2.5 text-slate-500">{formatDate(log.created_at)}</td>
                    <td className="px-4 py-2.5 font-medium text-slate-900">{log.actor_name}</td>
                    <td className="px-4 py-2.5 capitalize text-slate-700">
                      {log.action.replace(/_/g, " ")}
                    </td>
                    <td className="px-4 py-2.5 text-slate-600">
                      {log.entity_type} {log.entity_id ? `#${log.entity_id}` : ""}
                    </td>
                    <td className="max-w-xs truncate px-4 py-2.5 font-mono text-[11px] text-slate-500">
                      {JSON.stringify(log.details)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
