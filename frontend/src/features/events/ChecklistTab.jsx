import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, Circle, Flag, Plus, Trash2, UserPlus } from "lucide-react";
import api, { extractErrorMessage } from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { PriorityBadge } from "../../components/ui/StatusBadge";
import { formatDate } from "../../utils/format";

export default function ChecklistTab({ plan, onRefresh }) {
  const { organization, canManageEvents, isViewer } = useAuth();
  const toast = useToast();
  const { event, tasks } = plan;

  const [statusFilter, setStatusFilter] = useState("all");
  const [members, setMembers] = useState([]);
  const [showAdd, setShowAdd] = useState(false);
  const [newTask, setNewTask] = useState({
    title: "",
    description: "",
    priority: "medium",
    due_date: event.event_date || "",
    owner_role: "Operations Lead",
    assignee_ids: [],
  });

  useEffect(() => {
    if (!organization?.id) return;
    api
      .get(`/organizations/${organization.id}/members`)
      .then((res) => setMembers(res.data.members || []))
      .catch(() => {});
  }, [organization?.id]);

  const filteredTasks =
    statusFilter === "all" ? tasks : tasks.filter((t) => t.status === statusFilter);

  const completedCount = tasks.filter((t) => t.status === "completed").length;
  const pct = tasks.length ? Math.round((completedCount / tasks.length) * 100) : 0;

  const handleStatusChange = async (task, nextStatus) => {
    try {
      await api.put(`/tasks/${task.id}`, { status: nextStatus });
      toast.success("Task Updated", `Marked '${task.title}' as ${nextStatus.replace(/_/g, " ")}.`);
      onRefresh();
    } catch (err) {
      toast.error("Update failed", extractErrorMessage(err));
    }
  };

  const handleAssignUser = async (task, userIdStr) => {
    if (!userIdStr) return;
    const uid = Number(userIdStr);
    const currentIds = (task.assignees || []).map((a) => a.user_id);
    const nextIds = currentIds.includes(uid)
      ? currentIds.filter((x) => x !== uid)
      : [...currentIds, uid];
    try {
      await api.put(`/tasks/${task.id}`, { assignee_ids: nextIds });
      toast.success("Assignments Updated");
      onRefresh();
    } catch (err) {
      toast.error("Assignment failed", extractErrorMessage(err));
    }
  };

  const handleReportIssue = async (task) => {
    const note = window.prompt("Describe the blocker or issue on this task:");
    if (!note || !note.trim()) return;
    try {
      await api.put(`/tasks/${task.id}`, {
        status: "blocked",
        issue_reported: true,
        issue_note: note.trim(),
      });
      toast.warning("Issue Reported", "Managers and admins have been notified.");
      onRefresh();
    } catch (err) {
      toast.error("Failed to report issue", extractErrorMessage(err));
    }
  };

  const handleAddTask = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/events/${event.id}/tasks`, {
        ...newTask,
        due_date: newTask.due_date || null,
      });
      toast.success("Task Created");
      setShowAdd(false);
      setNewTask({
        title: "",
        description: "",
        priority: "medium",
        due_date: event.event_date || "",
        owner_role: "Operations Lead",
        assignee_ids: [],
      });
      onRefresh();
    } catch (err) {
      toast.error("Task creation failed", extractErrorMessage(err));
    }
  };

  const handleDeleteTask = async (taskId) => {
    try {
      await api.delete(`/tasks/${taskId}`);
      toast.success("Task Deleted");
      onRefresh();
    } catch (err) {
      toast.error("Delete failed", extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-5">
      {/* Header & Progress Bar */}
      <div className="enterprise-card flex flex-col justify-between gap-4 p-5 lg:flex-row lg:items-center">
        <div className="min-w-[220px] flex-1">
          <div className="flex items-center justify-between gap-4 text-xs font-semibold text-slate-700">
            <span>Checklist Completion</span>
            <span className="shrink-0 tabular-nums text-slate-600">
              {completedCount} of {tasks.length} tasks ({pct}%)
            </span>
          </div>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-slate-900 transition-all"
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {["all", "pending", "in_progress", "blocked", "completed"].map((s) => (
            <button
              key={s}
              onClick={() => setStatusFilter(s)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium capitalize transition ${
                statusFilter === s
                  ? "bg-navy-900 text-white"
                  : "border border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
              }`}
            >
              {s.replace(/_/g, " ")}
            </button>
          ))}
          {canManageEvents && (
            <button onClick={() => setShowAdd((x) => !x)} className="enterprise-btn-primary">
              <Plus className="h-4 w-4" />
              Add Task
            </button>
          )}
        </div>
      </div>

      {showAdd && (
        <form onSubmit={handleAddTask} className="enterprise-card grid grid-cols-1 gap-3 p-5 sm:grid-cols-4">
          <input
            required
            value={newTask.title}
            onChange={(e) => setNewTask({ ...newTask, title: e.target.value })}
            placeholder="Task title *"
            className="enterprise-input sm:col-span-2"
          />
          <select
            value={newTask.priority}
            onChange={(e) => setNewTask({ ...newTask, priority: e.target.value })}
            className="enterprise-input"
          >
            {["low", "medium", "high", "critical"].map((p) => (
              <option key={p} value={p}>
                Priority: {p}
              </option>
            ))}
          </select>
          <input
            type="date"
            value={newTask.due_date}
            onChange={(e) => setNewTask({ ...newTask, due_date: e.target.value })}
            className="enterprise-input"
          />
          <input
            value={newTask.description}
            onChange={(e) => setNewTask({ ...newTask, description: e.target.value })}
            placeholder="Task description..."
            className="enterprise-input sm:col-span-3"
          />
          <select
            value=""
            onChange={(e) => {
              const id = Number(e.target.value);
              if (id && !newTask.assignee_ids.includes(id)) {
                setNewTask({ ...newTask, assignee_ids: [...newTask.assignee_ids, id] });
              }
            }}
            className="enterprise-input"
          >
            <option value="">Assign member...</option>
            {members.map((m) => (
              <option key={m.user_id} value={m.user_id}>
                {m.user?.full_name} ({m.role})
              </option>
            ))}
          </select>
          <div className="flex justify-end gap-2 sm:col-span-4">
            <button type="button" onClick={() => setShowAdd(false)} className="enterprise-btn-secondary">
              Cancel
            </button>
            <button type="submit" className="enterprise-btn-primary">
              Create Task
            </button>
          </div>
        </form>
      )}

      {/* Tasks List */}
      <div className="enterprise-card divide-y divide-slate-100">
        {filteredTasks.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">No tasks in this view.</p>
        ) : (
          filteredTasks.map((t) => {
            const done = t.status === "completed";
            return (
              <div key={t.id} className="flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="flex items-start gap-3">
                  <button
                    disabled={isViewer}
                    onClick={() => handleStatusChange(t, done ? "pending" : "completed")}
                    className="mt-0.5 text-slate-400 transition hover:text-emerald-600 disabled:cursor-default"
                    title={done ? "Mark pending" : "Mark completed"}
                  >
                    {done ? (
                      <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                    ) : (
                      <Circle className="h-5 w-5" />
                    )}
                  </button>
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span
                        className={`text-sm font-semibold ${
                          done ? "text-slate-400 line-through" : "text-slate-900"
                        }`}
                      >
                        {t.title}
                      </span>
                      <PriorityBadge priority={t.priority} />
                      {t.is_milestone && (
                        <span className="inline-flex items-center gap-1 rounded bg-violet-50 px-1.5 py-0.5 text-[10px] font-semibold text-violet-700">
                          <Flag className="h-3 w-3" /> Milestone
                        </span>
                      )}
                      {t.issue_reported && (
                        <span className="inline-flex items-center gap-1 rounded bg-rose-50 px-1.5 py-0.5 text-[10px] font-semibold text-rose-700">
                          <AlertTriangle className="h-3 w-3" /> {t.issue_note || "Issue flagged"}
                        </span>
                      )}
                    </div>
                    {t.description && <p className="mt-1 text-xs text-slate-600">{t.description}</p>}
                    <div className="mt-1.5 flex flex-wrap items-center gap-3 text-[11px] text-slate-500">
                      <span>Due: {formatDate(t.due_date)}</span>
                      <span>Role: {t.owner_role || "General"}</span>
                      {t.assignees?.length > 0 && (
                        <span className="font-medium text-blue-700">
                          Assigned: {t.assignees.map((a) => a.user_name).join(", ")}
                        </span>
                      )}
                    </div>
                  </div>
                </div>

                {!isViewer && (
                  <div className="flex flex-wrap items-center gap-2 self-end sm:self-center">
                    <select
                      value={t.status}
                      onChange={(e) => handleStatusChange(t, e.target.value)}
                      className="rounded-lg border border-slate-200 bg-white px-2.5 py-1 text-xs text-slate-700"
                    >
                      <option value="pending">Pending</option>
                      <option value="in_progress">In Progress</option>
                      <option value="blocked">Blocked</option>
                      <option value="completed">Completed</option>
                    </select>

                    {canManageEvents && members.length > 0 && (
                      <select
                        value=""
                        onChange={(e) => handleAssignUser(t, e.target.value)}
                        className="rounded-lg border border-slate-200 bg-white px-2 py-1 text-xs text-slate-700"
                        title="Toggle assignee"
                      >
                        <option value="">+ Assign</option>
                        {members.map((m) => (
                          <option key={m.user_id} value={m.user_id}>
                            {m.user?.full_name}
                          </option>
                        ))}
                      </select>
                    )}

                    <button
                      onClick={() => handleReportIssue(t)}
                      className="rounded-lg border border-amber-200 bg-amber-50 px-2.5 py-1 text-xs font-medium text-amber-800 hover:bg-amber-100"
                    >
                      Report Issue
                    </button>

                    {canManageEvents && (
                      <button
                        onClick={() => handleDeleteTask(t.id)}
                        className="rounded-lg p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </div>
                )}
              </div>
            );
          })
        )}
      </div>
    </div>
  );
}
