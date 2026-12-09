import React, { useCallback, useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import {
  AlertTriangle,
  Calendar,
  CheckCircle,
  CheckSquare,
  DollarSign,
  Download,
  LayoutGrid,
  RefreshCw,
  Send,
  ShieldAlert,
  Users,
  XCircle,
} from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { TableSkeleton } from "../components/ui/LoadingSkeleton";
import { ErrorState } from "../components/ui/StateDisplay";
import { RiskBadge, StatusBadge } from "../components/ui/StatusBadge";
import OverviewTab from "../features/events/OverviewTab";
import ScheduleTab from "../features/events/ScheduleTab";
import BudgetTab from "../features/events/BudgetTab";
import ChecklistTab from "../features/events/ChecklistTab";
import RiskAnalysisTab from "../features/events/RiskAnalysisTab";
import TeamResourcesTab from "../features/events/TeamResourcesTab";

const TABS = [
  { id: "overview", label: "Overview", icon: LayoutGrid },
  { id: "schedule", label: "Smart Schedule", icon: Calendar },
  { id: "budget", label: "Budget Breakdown", icon: DollarSign },
  { id: "checklist", label: "Smart Checklist", icon: CheckSquare },
  { id: "risks", label: "AI Risk Analysis", icon: ShieldAlert },
  { id: "resources", label: "Team & Resources", icon: Users },
];

export default function EventDetailPage() {
  const { id } = useParams();
  const { canManageEvents, isOrgAdmin } = useAuth();
  const toast = useToast();

  const [plan, setPlan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeTab, setActiveTab] = useState("overview");
  const [runningAi, setRunningAi] = useState(false);

  const fetchPlan = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get(`/events/${id}/plan`);
      setPlan(data);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load event workspace"));
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => {
    fetchPlan();
  }, [fetchPlan]);

  const handleRegenerateAI = async () => {
    setRunningAi(true);
    try {
      const { data } = await api.post(`/events/${id}/generate-plan`);
      toast.success(
        "AI Plan Regenerated",
        `Verified in ${data.run.iterations_used} review iteration(s).`
      );
      await fetchPlan();
    } catch (err) {
      toast.error("AI generation failed", extractErrorMessage(err));
    } finally {
      setRunningAi(false);
    }
  };

  const handleStatusChange = async (newStatus) => {
    try {
      await api.put(`/events/${id}`, { status: newStatus });
      toast.success("Status Updated", `Event marked as ${newStatus.replace(/_/g, " ")}.`);
      fetchPlan();
    } catch (err) {
      toast.error("Status update failed", extractErrorMessage(err));
    }
  };

  const handleSubmitApproval = async () => {
    try {
      await api.post(`/events/${id}/submit`, { comment: "Ready for executive review." });
      toast.success("Submitted for Approval", "Organization Admins notified.");
      fetchPlan();
    } catch (err) {
      toast.error("Submission failed", extractErrorMessage(err));
    }
  };

  const handleApprove = async () => {
    try {
      await api.post(`/events/${id}/approve`, { comment: "Approved for execution." });
      toast.success("Event Approved");
      fetchPlan();
    } catch (err) {
      toast.error("Approval failed", extractErrorMessage(err));
    }
  };

  const handleRequestRevision = async () => {
    const feedback = window.prompt("Enter revision instructions for the Event Manager:");
    if (!feedback || !feedback.trim()) return;
    try {
      await api.post(`/events/${id}/request-revision`, { comment: feedback.trim() });
      toast.warning("Revision Requested");
      fetchPlan();
    } catch (err) {
      toast.error("Request failed", extractErrorMessage(err));
    }
  };

  const handleExport = async (fmt, filename) => {
    try {
      const response = await api.get(`/events/${id}/export`, {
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
      toast.success("Export Ready", filename);
    } catch (err) {
      toast.error("Export failed", extractErrorMessage(err));
    }
  };

  if (loading) return <TableSkeleton rows={8} />;
  if (error) return <ErrorState message={error} onRetry={fetchPlan} />;
  if (!plan) return null;

  const { event, date_conflicts } = plan;

  return (
    <div className="space-y-5">
      {/* Workspace Header */}
      <div className="enterprise-card p-5">
        <div className="flex flex-col justify-between gap-4 lg:flex-row lg:items-center">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-[11px] text-slate-400">EVT-{event.id}</span>
              <StatusBadge status={event.status} />
              <RiskBadge level={event.risk_level} />
            </div>
            <h1 className="mt-1.5 text-xl font-semibold tracking-tight text-slate-900 sm:text-2xl">
              {event.name}
            </h1>
            <p className="mt-0.5 text-xs text-slate-500 tabular-nums">
              {event.event_type} · {event.location} · {event.expected_guests} guests
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {canManageEvents && (
              <>
                <select
                  value={event.status}
                  onChange={(e) => handleStatusChange(e.target.value)}
                  className="rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700"
                >
                  <option value="draft">Draft</option>
                  <option value="awaiting_approval">Awaiting Approval</option>
                  <option value="approved">Approved</option>
                  <option value="in_progress">In Progress</option>
                  <option value="completed">Completed</option>
                  <option value="cancelled">Cancelled</option>
                </select>

                <button
                  onClick={handleRegenerateAI}
                  disabled={runningAi}
                  className="enterprise-btn-secondary py-1.5 text-xs"
                >
                  <RefreshCw className={`h-3.5 w-3.5 ${runningAi ? "animate-spin" : ""}`} />
                  {runningAi ? "Running Trio..." : "Re-run AI"}
                </button>
              </>
            )}

            {canManageEvents && event.status === "draft" && (
              <button onClick={handleSubmitApproval} className="enterprise-btn-accent py-1.5 text-xs">
                <Send className="h-3.5 w-3.5" />
                Submit for Approval
              </button>
            )}

            {isOrgAdmin && event.status === "awaiting_approval" && (
              <>
                <button
                  onClick={handleApprove}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-emerald-500"
                >
                  <CheckCircle className="h-3.5 w-3.5" />
                  Approve
                </button>
                <button
                  onClick={handleRequestRevision}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-medium text-amber-800 hover:bg-amber-100"
                >
                  <XCircle className="h-3.5 w-3.5" />
                  Request Revision
                </button>
              </>
            )}

            <div className="flex items-center rounded-lg border border-slate-200 bg-slate-50/70 p-0.5">
              <button
                onClick={() => handleExport("pdf", `event-${event.id}-plan.pdf`)}
                className="inline-flex items-center gap-1 rounded-md px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-white hover:shadow-2xs"
              >
                <Download className="h-3 w-3" />
                PDF
              </button>
              <button
                onClick={() => handleExport("budget_csv", `event-${event.id}-budget.csv`)}
                className="rounded-md px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-white hover:shadow-2xs"
              >
                Budget CSV
              </button>
              <button
                onClick={() => handleExport("tasks_csv", `event-${event.id}-tasks.csv`)}
                className="rounded-md px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-white hover:shadow-2xs"
              >
                Tasks CSV
              </button>
            </div>
          </div>
        </div>

        {date_conflicts?.length > 0 && (
          <div className="mt-4 flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50/80 px-3 py-2 text-xs text-amber-900">
            <AlertTriangle className="h-3.5 w-3.5 shrink-0 text-amber-600" />
            <span>
              Schedule overlap with {date_conflicts.map((c) => `${c.name} (${c.location})`).join(", ")}
            </span>
          </div>
        )}
      </div>

      {/* Segmented Tab Strip */}
      <div className="flex flex-wrap gap-1 rounded-xl border border-slate-200/80 bg-white p-1 shadow-card">
        {TABS.map((tab) => {
          const Icon = tab.icon;
          const active = activeTab === tab.id;
          return (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-2 text-xs font-medium transition ${
                active
                  ? "bg-slate-900 text-white shadow-sm"
                  : "text-slate-600 hover:bg-slate-50 hover:text-slate-900"
              }`}
            >
              <Icon className="h-3.5 w-3.5" />
              {tab.label}
            </button>
          );
        })}
      </div>

      <div>
        {activeTab === "overview" && <OverviewTab plan={plan} onRefresh={fetchPlan} />}
        {activeTab === "schedule" && <ScheduleTab plan={plan} onRefresh={fetchPlan} />}
        {activeTab === "budget" && <BudgetTab plan={plan} onRefresh={fetchPlan} />}
        {activeTab === "checklist" && <ChecklistTab plan={plan} onRefresh={fetchPlan} />}
        {activeTab === "risks" && <RiskAnalysisTab plan={plan} onRefresh={fetchPlan} />}
        {activeTab === "resources" && <TeamResourcesTab plan={plan} onRefresh={fetchPlan} />}
      </div>
    </div>
  );
}
