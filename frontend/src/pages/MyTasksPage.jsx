import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { AlertTriangle, CheckCircle2, Circle, ClipboardList } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { TableSkeleton } from "../components/ui/LoadingSkeleton";
import { EmptyState, ErrorState } from "../components/ui/StateDisplay";
import { PriorityBadge } from "../components/ui/StatusBadge";
import { formatDate } from "../utils/format";

export default function MyTasksPage() {
  const { isViewer } = useAuth();
  const toast = useToast();
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchTasks = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/tasks/my");
      setTasks(data.tasks || []);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load your assigned tasks"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchTasks();
  }, [fetchTasks]);

  const updateStatus = async (taskId, status) => {
    try {
      await api.put(`/tasks/${taskId}`, { status });
      toast.success("Task Updated");
      fetchTasks();
    } catch (err) {
      toast.error("Update failed", extractErrorMessage(err));
    }
  };

  const reportIssue = async (taskId) => {
    const note = window.prompt("Describe the blocker or issue:");
    if (!note || !note.trim()) return;
    try {
      await api.put(`/tasks/${taskId}`, {
        status: "blocked",
        issue_reported: true,
        issue_note: note.trim(),
      });
      toast.warning("Issue Reported", "Event managers have been alerted.");
      fetchTasks();
    } catch (err) {
      toast.error("Failed to report issue", extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">My Assigned Tasks</h1>
        <p className="mt-1 text-sm text-slate-500">
          Track deadlines, update execution status, and flag operational blockers across events.
        </p>
      </div>

      {loading ? (
        <TableSkeleton rows={5} />
      ) : error ? (
        <ErrorState message={error} onRetry={fetchTasks} />
      ) : tasks.length === 0 ? (
        <EmptyState
          icon={ClipboardList}
          title="No tasks assigned to you yet"
          description="Tasks assigned to you by Event Managers or Organization Admins will appear here."
        />
      ) : (
        <div className="enterprise-card divide-y divide-slate-100">
          {tasks.map((t) => {
            const done = t.status === "completed";
            return (
              <div key={t.id} className="flex flex-col justify-between gap-3 p-4 sm:flex-row sm:items-center">
                <div className="flex items-start gap-3">
                  <button
                    disabled={isViewer}
                    onClick={() => updateStatus(t.id, done ? "pending" : "completed")}
                    className="mt-0.5 text-slate-400 hover:text-emerald-600"
                  >
                    {done ? <CheckCircle2 className="h-5 w-5 text-emerald-500" /> : <Circle className="h-5 w-5" />}
                  </button>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className={`text-sm font-semibold ${done ? "text-slate-400 line-through" : "text-slate-900"}`}>
                        {t.title}
                      </span>
                      <PriorityBadge priority={t.priority} />
                      {t.issue_reported && (
                        <span className="inline-flex items-center gap-1 rounded bg-rose-50 px-2 py-0.5 text-[10px] font-semibold text-rose-700">
                          <AlertTriangle className="h-3 w-3" /> {t.issue_note || "Blocked"}
                        </span>
                      )}
                    </div>
                    <p className="mt-1 text-xs text-slate-500">
                      <Link to={`/events/${t.event_id}`} className="font-medium text-blue-600 hover:underline">
                        {t.event_name}
                      </Link>{" "}
                      · Due {formatDate(t.due_date)}
                    </p>
                  </div>
                </div>

                {!isViewer && (
                  <div className="flex items-center gap-2 self-end sm:self-center">
                    <select
                      value={t.status}
                      onChange={(e) => updateStatus(t.id, e.target.value)}
                      className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs"
                    >
                      <option value="pending">Pending</option>
                      <option value="in_progress">In Progress</option>
                      <option value="blocked">Blocked</option>
                      <option value="completed">Completed</option>
                    </select>
                    <button
                      onClick={() => reportIssue(t.id)}
                      className="rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1.5 text-xs font-medium text-amber-800 hover:bg-amber-100"
                    >
                      Report Issue
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
