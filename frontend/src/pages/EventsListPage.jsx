import React, { useCallback, useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import {
  AlertTriangle,
  Calendar,
  Columns3,
  Copy,
  Eye,
  Plus,
  Search,
  Trash2,
  Users,
} from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { TableSkeleton } from "../components/ui/LoadingSkeleton";
import { EmptyState, ErrorState } from "../components/ui/StateDisplay";
import { RiskBadge, StatusBadge } from "../components/ui/StatusBadge";
import ConfirmDialog from "../components/ui/ConfirmDialog";
import { formatCurrency, formatDate } from "../utils/format";

export default function EventsListPage() {
  const { canManageEvents } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();

  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState(searchParams.get("q") || "");
  const [statusFilter, setStatusFilter] = useState("");
  const [typeFilter, setTypeFilter] = useState("");
  const [compareIds, setCompareIds] = useState([]);
  const [showCompare, setShowCompare] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const fetchEvents = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/events", {
        params: {
          q: search || undefined,
          status: statusFilter || undefined,
          event_type: typeFilter || undefined,
          per_page: 50,
        },
      });
      setEvents(data.events || []);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load events"));
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, typeFilter]);

  useEffect(() => {
    fetchEvents();
  }, [fetchEvents]);

  const handleDuplicate = async (ev) => {
    try {
      const { data } = await api.post(`/events/${ev.id}/duplicate`);
      toast.success("Event Duplicated", `Created '${data.event.name}'.`);
      fetchEvents();
    } catch (err) {
      toast.error("Duplication failed", extractErrorMessage(err));
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await api.delete(`/events/${deleteTarget.id}`);
      toast.success("Event Deleted", `'${deleteTarget.name}' removed.`);
      setDeleteTarget(null);
      fetchEvents();
    } catch (err) {
      toast.error("Delete failed", extractErrorMessage(err));
    } finally {
      setDeleting(false);
    }
  };

  const toggleCompare = (id) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 3 ? [...prev, id] : prev
    );
  };

  const comparedEvents = events.filter((e) => compareIds.includes(e.id));

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.08em] text-slate-400">
            Portfolio Management
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">Events</h1>
        </div>
        <div className="flex items-center gap-2">
          {compareIds.length >= 2 && (
            <button onClick={() => setShowCompare((s) => !s)} className="enterprise-btn-secondary">
              <Columns3 className="h-3.5 w-3.5" />
              {showCompare ? "Hide Compare" : `Compare (${compareIds.length})`}
            </button>
          )}
          {canManageEvents && (
            <Link to="/events/new" className="enterprise-btn-primary">
              <Plus className="h-3.5 w-3.5" />
              New Event Plan
            </Link>
          )}
        </div>
      </div>

      {/* Filter Bar */}
      <div className="enterprise-card flex flex-wrap items-center gap-2.5 p-3">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter by name, venue, or category..."
            className="enterprise-input pl-9"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="enterprise-input w-full sm:w-40"
        >
          <option value="">All Statuses</option>
          <option value="draft">Draft</option>
          <option value="awaiting_approval">Awaiting Approval</option>
          <option value="approved">Approved</option>
          <option value="in_progress">In Progress</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </select>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="enterprise-input w-full sm:w-44"
        >
          <option value="">All Types</option>
          {[
            "Corporate",
            "Conference",
            "College Fest",
            "Workshop",
            "Seminar",
            "Birthday",
            "Product Launch",
            "Annual Meeting",
            "Custom",
          ].map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </select>
      </div>

      {/* Side-by-side Compare */}
      {showCompare && comparedEvents.length >= 2 && (
        <div className="enterprise-card overflow-x-auto p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
              Event Comparison Matrix
            </h2>
            <button onClick={() => setCompareIds([])} className="text-xs text-slate-500 hover:text-slate-800">
              Clear
            </button>
          </div>
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th className="py-2 pr-4 font-medium">Dimension</th>
                {comparedEvents.map((e) => (
                  <th key={e.id} className="py-2 pr-4 font-semibold text-slate-900">
                    {e.name}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              <tr>
                <td className="py-2 pr-4 text-slate-500">Schedule</td>
                {comparedEvents.map((e) => (
                  <td key={e.id} className="py-2 pr-4 tabular-nums">
                    {e.event_type} · {formatDate(e.event_date)}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2 pr-4 text-slate-500">Attendance</td>
                {comparedEvents.map((e) => (
                  <td key={e.id} className="py-2 pr-4 font-medium tabular-nums">
                    {e.expected_guests} guests
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2 pr-4 text-slate-500">Budget / Spent</td>
                {comparedEvents.map((e) => (
                  <td key={e.id} className="py-2 pr-4 font-medium tabular-nums">
                    {formatCurrency(e.total_budget, e.currency)} / {formatCurrency(e.actual_spent, e.currency)}
                  </td>
                ))}
              </tr>
              <tr>
                <td className="py-2 pr-4 text-slate-500">Progress &amp; Risk</td>
                {comparedEvents.map((e) => (
                  <td key={e.id} className="py-2 pr-4">
                    <span className="mr-2 tabular-nums">{e.completion_percentage}%</span>
                    <RiskBadge level={e.risk_level} />
                  </td>
                ))}
              </tr>
            </tbody>
          </table>
        </div>
      )}

      {loading ? (
        <TableSkeleton rows={6} />
      ) : error ? (
        <ErrorState message={error} onRetry={fetchEvents} />
      ) : events.length === 0 ? (
        <EmptyState
          icon={Calendar}
          title="No matching events"
          description="Use the 4-step AI Event Creation Wizard to plan your next corporate summit, workshop, or festival."
          action={
            canManageEvents && (
              <Link to="/events/new" className="enterprise-btn-primary">
                <Plus className="h-3.5 w-3.5" />
                Create Event
              </Link>
            )
          }
        />
      ) : (
        <div className="enterprise-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[13px]">
              <thead className="border-b border-slate-200/80 bg-slate-50/80 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="w-10 px-4 py-3" />
                  <th className="px-4 py-3">Event</th>
                  <th className="px-4 py-3">Date &amp; Scale</th>
                  <th className="px-4 py-3">Budget</th>
                  <th className="px-4 py-3">Execution</th>
                  <th className="px-4 py-3">Governance</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {events.map((ev) => (
                  <tr key={ev.id} className="transition hover:bg-slate-50/70">
                    <td className="px-4 py-3.5">
                      <input
                        type="checkbox"
                        checked={compareIds.includes(ev.id)}
                        onChange={() => toggleCompare(ev.id)}
                        className="h-3.5 w-3.5 rounded border-slate-300 text-blue-600 focus:ring-blue-600"
                        title="Select to compare"
                      />
                    </td>
                    <td className="px-4 py-3.5">
                      <button
                        onClick={() => navigate(`/events/${ev.id}`)}
                        className="text-left font-semibold text-slate-900 hover:text-blue-600"
                      >
                        {ev.name}
                      </button>
                      <div className="mt-0.5 flex flex-wrap items-center gap-1.5 text-[11px] text-slate-500">
                        <span className="font-medium text-slate-600">{ev.event_type}</span>
                        <span>·</span>
                        <span className="max-w-[200px] truncate">{ev.location}</span>
                        {ev.date_conflicts?.length > 0 && (
                          <span className="inline-flex items-center gap-1 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-semibold text-amber-800">
                            <AlertTriangle className="h-2.5 w-2.5" />
                            Overlap
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-xs tabular-nums">
                      <p className="font-medium text-slate-800">{formatDate(ev.event_date)}</p>
                      <p className="mt-0.5 flex items-center gap-1 text-slate-500">
                        <Users className="h-3 w-3" />
                        {ev.expected_guests}
                      </p>
                    </td>
                    <td className="px-4 py-3.5 text-xs tabular-nums">
                      <p className="font-semibold text-slate-900">
                        {formatCurrency(ev.total_budget, ev.currency)}
                      </p>
                      <p className="mt-0.5 text-slate-500">{ev.budget_utilization_pct}% used</p>
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="w-24 tabular-nums">
                        <div className="flex justify-between text-[11px] font-medium text-slate-600">
                          <span>{ev.completion_percentage}%</span>
                          <span className="text-slate-400">
                            {ev.completed_task_count}/{ev.task_count}
                          </span>
                        </div>
                        <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                          <div
                            className="h-full rounded-full bg-slate-900"
                            style={{ width: `${ev.completion_percentage}%` }}
                          />
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <StatusBadge status={ev.status} />
                        <RiskBadge level={ev.risk_level} />
                      </div>
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      <div className="inline-flex items-center gap-0.5">
                        <Link
                          to={`/events/${ev.id}`}
                          className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                          title="Open Workspace"
                        >
                          <Eye className="h-4 w-4" />
                        </Link>
                        {canManageEvents && (
                          <>
                            <button
                              onClick={() => handleDuplicate(ev)}
                              className="rounded-md p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                              title="Duplicate"
                            >
                              <Copy className="h-4 w-4" />
                            </button>
                            <button
                              onClick={() => setDeleteTarget(ev)}
                              className="rounded-md p-1.5 text-slate-500 hover:bg-rose-50 hover:text-rose-600"
                              title="Delete"
                            >
                              <Trash2 className="h-4 w-4" />
                            </button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title="Delete Event"
        message={`Permanently remove "${deleteTarget?.name}" along with its schedules, tasks, budgets, and AI audit records?`}
        confirmLabel="Delete Event"
        danger
        loading={deleting}
        onConfirm={handleDelete}
        onCancel={() => setDeleteTarget(null)}
      />
    </div>
  );
}
