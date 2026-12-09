import React, { useCallback, useEffect, useState } from "react";
import { Briefcase, Building, Check, DollarSign, PackageCheck, Plus, Sparkles, Trash2, Users, X } from "lucide-react";
import api, { extractErrorMessage } from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { formatCurrencyExact } from "../../utils/format";

export default function TeamResourcesTab({ plan, onRefresh }) {
  const { canManageEvents, isViewer } = useAuth();
  const toast = useToast();
  const { event, resources, vendors, tasks, latest_ai_run } = plan;

  const staffingPlan = latest_ai_run?.workhorse_output?.staffing_plan || [];

  const [shifts, setShifts] = useState([]);
  const [showShiftForm, setShowShiftForm] = useState(false);
  const [shiftForm, setShiftForm] = useState({
    title: "",
    role_category: "Hospitality",
    slots_total: 2,
    stipend_amount: 100,
    shift_hours: 8,
    skills_required: "",
    description: "",
  });

  const fetchShifts = useCallback(async () => {
    try {
      const { data } = await api.get(`/events/${event.id}/volunteers`);
      setShifts(data.opportunities || []);
    } catch {
      // non-blocking
    }
  }, [event.id]);

  useEffect(() => {
    fetchShifts();
  }, [fetchShifts]);

  const handleImportFromAI = async () => {
    try {
      const { data } = await api.post(`/events/${event.id}/volunteers/from-ai`);
      toast.success("AI Shifts Published", `Created ${data.created_count} paid volunteer shift(s) in Marketplace.`);
      fetchShifts();
    } catch (err) {
      toast.error("Import failed", extractErrorMessage(err));
    }
  };

  const handleCreateShift = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/events/${event.id}/volunteers`, {
        ...shiftForm,
        slots_total: Number(shiftForm.slots_total),
        stipend_amount: Number(shiftForm.stipend_amount),
        shift_hours: Number(shiftForm.shift_hours),
      });
      toast.success("Volunteer Shift Published", "Visible in the Volunteer Marketplace.");
      setShowShiftForm(false);
      setShiftForm({
        title: "",
        role_category: "Hospitality",
        slots_total: 2,
        stipend_amount: 100,
        shift_hours: 8,
        skills_required: "",
        description: "",
      });
      fetchShifts();
    } catch (err) {
      toast.error("Failed to post shift", extractErrorMessage(err));
    }
  };

  const handleReviewApp = async (appId, action) => {
    try {
      await api.put(`/volunteers/applications/${appId}/review`, { action });
      toast.success(action === "accept" ? "Volunteer Accepted" : "Application Rejected");
      fetchShifts();
    } catch (err) {
      toast.error("Review failed", extractErrorMessage(err));
    }
  };

  const handlePayout = async (appId) => {
    try {
      const { data } = await api.post(`/volunteers/applications/${appId}/payout`);
      toast.success(
        "Stipend Paid & Budget Synced",
        `Logged ${formatCurrencyExact(data.expense.amount, event.currency)} to actual expenses.`
      );
      await fetchShifts();
      onRefresh();
    } catch (err) {
      toast.error("Payout failed", extractErrorMessage(err));
    }
  };

  const handleDeleteShift = async (oppId) => {
    try {
      await api.delete(`/volunteers/opportunities/${oppId}`);
      toast.success("Shift Removed");
      fetchShifts();
    } catch (err) {
      toast.error("Delete failed", extractErrorMessage(err));
    }
  };

  // Aggregate unique assigned team members from tasks
  const assigneeMap = new Map();
  tasks.forEach((t) => {
    (t.assignees || []).forEach((a) => {
      const existing = assigneeMap.get(a.user_id) || {
        user_id: a.user_id,
        user_name: a.user_name,
        user_email: a.user_email,
        total: 0,
        completed: 0,
      };
      existing.total += 1;
      if (t.status === "completed") existing.completed += 1;
      assigneeMap.set(a.user_id, existing);
    });
  });
  const assignedMembers = Array.from(assigneeMap.values());

  const updateResourceStatus = async (resId, status) => {
    try {
      await api.put(`/events/${event.id}/resources/${resId}`, { status });
      toast.success("Resource Status Updated");
      onRefresh();
    } catch (err) {
      toast.error("Failed to update resource", extractErrorMessage(err));
    }
  };

  const updateVendorStatus = async (vendorId, status) => {
    try {
      await api.put(`/events/${event.id}/vendors/${vendorId}`, { status });
      toast.success("Vendor Status Updated");
      onRefresh();
    } catch (err) {
      toast.error("Failed to update vendor", extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      {/* Paid Volunteer Recruitment & Stipend Payouts */}
      <div className="enterprise-card overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 p-5">
          <div className="flex items-center gap-2">
            <Briefcase className="h-4 w-4 text-blue-600" />
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                Paid Volunteer Shifts &amp; Stipend Payouts
              </h3>
              <p className="text-xs text-slate-500">
                Publish shifts to the Volunteer Marketplace; approved payouts automatically sync to Actual Expenses.
              </p>
            </div>
          </div>
          {canManageEvents && (
            <div className="flex flex-wrap items-center gap-2">
              {staffingPlan.length > 0 && (
                <button onClick={handleImportFromAI} className="enterprise-btn-secondary text-xs">
                  <Sparkles className="h-3.5 w-3.5 text-violet-600" />
                  Import from Workhorse AI
                </button>
              )}
              <button onClick={() => setShowShiftForm((s) => !s)} className="enterprise-btn-primary text-xs">
                <Plus className="h-3.5 w-3.5" />
                Post Volunteer Shift
              </button>
            </div>
          )}
        </div>

        {showShiftForm && (
          <form onSubmit={handleCreateShift} className="grid grid-cols-1 gap-3 border-b border-slate-100 bg-slate-50 p-4 sm:grid-cols-5">
            <input
              required
              value={shiftForm.title}
              onChange={(e) => setShiftForm({ ...shiftForm, title: e.target.value })}
              placeholder="Role title (e.g., Check-in Crew)"
              className="enterprise-input sm:col-span-2"
            />
            <select
              value={shiftForm.role_category}
              onChange={(e) => setShiftForm({ ...shiftForm, role_category: e.target.value })}
              className="enterprise-input"
            >
              {["Hospitality", "Audio-Visual", "Security & Safety", "Logistics", "Operations"].map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
            <input
              type="number"
              min={1}
              value={shiftForm.slots_total}
              onChange={(e) => setShiftForm({ ...shiftForm, slots_total: e.target.value })}
              placeholder="Slots"
              className="enterprise-input"
            />
            <input
              type="number"
              min={0}
              step="5"
              value={shiftForm.stipend_amount}
              onChange={(e) => setShiftForm({ ...shiftForm, stipend_amount: e.target.value })}
              placeholder="Stipend ($)"
              className="enterprise-input"
            />
            <input
              value={shiftForm.skills_required}
              onChange={(e) => setShiftForm({ ...shiftForm, skills_required: e.target.value })}
              placeholder="Required skills"
              className="enterprise-input sm:col-span-2"
            />
            <input
              value={shiftForm.description}
              onChange={(e) => setShiftForm({ ...shiftForm, description: e.target.value })}
              placeholder="Shift responsibilities..."
              className="enterprise-input sm:col-span-3"
            />
            <div className="flex justify-end gap-2 sm:col-span-5">
              <button type="button" onClick={() => setShowShiftForm(false)} className="enterprise-btn-secondary">
                Cancel
              </button>
              <button type="submit" className="enterprise-btn-primary">
                Publish Shift
              </button>
            </div>
          </form>
        )}

        {shifts.length === 0 ? (
          <p className="p-6 text-center text-xs text-slate-500">
            No volunteer shifts published yet. Import directly from Workhorse AI or post a custom paid shift.
          </p>
        ) : (
          <div className="divide-y divide-slate-100">
            {shifts.map((s) => (
              <div key={s.id} className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="text-sm font-semibold text-slate-900">{s.title}</span>
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                        {s.role_category}
                      </span>
                      <span className="rounded bg-emerald-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-emerald-700 tabular-nums">
                        {formatCurrencyExact(s.stipend_amount, s.currency)} / shift
                      </span>
                    </div>
                    <p className="mt-1 text-xs text-slate-500 tabular-nums">
                      {s.slots_filled} / {s.slots_total} filled · {s.shift_hours}h shift ({s.start_time} – {s.end_time})
                    </p>
                  </div>

                  {canManageEvents && (
                    <button
                      onClick={() => handleDeleteShift(s.id)}
                      className="rounded p-1.5 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      title="Delete shift"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  )}
                </div>

                {/* Applications list */}
                {s.applications?.length > 0 && (
                  <div className="mt-3 space-y-2 rounded-lg border border-slate-200/70 bg-slate-50/70 p-3">
                    {s.applications.map((app) => (
                      <div key={app.id} className="flex flex-wrap items-center justify-between gap-2 text-xs">
                        <div>
                          <span className="font-semibold text-slate-900">{app.applicant_name}</span>{" "}
                          <span className="text-slate-500">({app.applicant_email})</span>
                          {app.skills && <span className="ml-2 text-slate-600">· {app.skills}</span>}
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="rounded bg-white px-2 py-0.5 font-medium capitalize text-slate-700 border border-slate-200">
                            {app.status}
                          </span>
                          {canManageEvents && app.status === "pending" && (
                            <>
                              <button
                                onClick={() => handleReviewApp(app.id, "accept")}
                                className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2 py-1 text-[11px] font-medium text-white hover:bg-emerald-500"
                              >
                                <Check className="h-3 w-3" /> Accept
                              </button>
                              <button
                                onClick={() => handleReviewApp(app.id, "reject")}
                                className="inline-flex items-center gap-1 rounded border border-rose-200 bg-rose-50 px-2 py-1 text-[11px] font-medium text-rose-700 hover:bg-rose-100"
                              >
                                <X className="h-3 w-3" /> Reject
                              </button>
                            </>
                          )}
                          {canManageEvents && app.status === "accepted" && app.payout_status !== "paid" && (
                            <button
                              onClick={() => handlePayout(app.id)}
                              className="inline-flex items-center gap-1 rounded bg-blue-600 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-blue-500"
                            >
                              <DollarSign className="h-3 w-3" /> Complete &amp; Pay Stipend
                            </button>
                          )}
                          {app.payout_status === "paid" && (
                            <span className="rounded bg-emerald-100 px-2 py-0.5 font-mono text-[10px] font-semibold text-emerald-800">
                              STIPEND PAID
                            </span>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Team Assignments & Required Staff */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="enterprise-card p-5">
          <div className="mb-4 flex items-center gap-2">
            <Users className="h-4 w-4 text-blue-600" />
            <h3 className="text-sm font-semibold text-slate-900">Assigned Team Members</h3>
          </div>
          {assignedMembers.length > 0 ? (
            <div className="divide-y divide-slate-100">
              {assignedMembers.map((m) => (
                <div key={m.user_id} className="flex items-center justify-between py-3 text-xs">
                  <div>
                    <p className="font-semibold text-slate-900">{m.user_name}</p>
                    <p className="text-slate-500">{m.user_email}</p>
                  </div>
                  <span className="rounded-full bg-blue-50 px-2.5 py-1 font-semibold text-blue-700">
                    {m.completed} / {m.total} tasks done
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="py-6 text-center text-xs text-slate-500">
              Assign tasks in the Smart Checklist tab to populate team workload.
            </p>
          )}
        </div>

        <div className="enterprise-card p-5">
          <div className="mb-4 flex items-center gap-2">
            <Users className="h-4 w-4 text-violet-600" />
            <h3 className="text-sm font-semibold text-slate-900">AI-Recommended Staffing Plan</h3>
          </div>
          {staffingPlan.length > 0 ? (
            <div className="divide-y divide-slate-100">
              {staffingPlan.map((s, idx) => (
                <div key={idx} className="py-3 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-slate-900">{s.role}</span>
                    <span className="rounded bg-violet-50 px-2 py-0.5 font-semibold text-violet-700">
                      {s.headcount} staff · {s.shift_hours}h shift
                    </span>
                  </div>
                  <p className="mt-1 text-slate-600">{s.responsibilities}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="py-6 text-center text-xs text-slate-500">No staffing plan generated.</p>
          )}
        </div>
      </div>

      {/* Resource Allocation */}
      <div className="enterprise-card overflow-hidden">
        <div className="flex items-center gap-2 border-b border-slate-100 p-5">
          <PackageCheck className="h-4 w-4 text-cyan-600" />
          <h3 className="text-sm font-semibold text-slate-900">Resource Allocation</h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Resource</th>
                <th className="px-4 py-3">Type</th>
                <th className="px-4 py-3">Quantity</th>
                <th className="px-4 py-3">Owner Role</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {resources.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-slate-900">{r.name}</p>
                    {r.notes && <p className="text-[11px] text-slate-500">{r.notes}</p>}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{r.resource_type}</td>
                  <td className="px-4 py-3 font-medium tabular-nums">
                    {r.quantity}{" "}
                    {Number(r.quantity) === 1 && r.unit?.endsWith("s")
                      ? r.unit.slice(0, -1)
                      : r.unit}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{r.assigned_to_role || "—"}</td>
                  <td className="px-4 py-3">
                    <select
                      disabled={isViewer}
                      value={r.status}
                      onChange={(e) => updateResourceStatus(r.id, e.target.value)}
                      className="rounded border border-slate-200 bg-white px-2 py-1 text-xs capitalize"
                    >
                      <option value="needed">Needed</option>
                      <option value="reserved">Reserved</option>
                      <option value="confirmed">Confirmed</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Vendor Requirements & Procurement */}
      <div className="enterprise-card overflow-hidden">
        <div className="flex items-center gap-2 border-b border-slate-100 p-5">
          <Building className="h-4 w-4 text-emerald-600" />
          <h3 className="text-sm font-semibold text-slate-900">
            Vendor Requirements &amp; Procurement Checklist
          </h3>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Vendor / Requirement</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Estimated Cost</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {vendors.map((v) => (
                <tr key={v.id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-slate-900">{v.name}</p>
                    <p className="text-[11px] text-slate-500">{v.requirement_summary}</p>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{v.category}</td>
                  <td className="px-4 py-3 font-semibold text-slate-900 tabular-nums">
                    {formatCurrencyExact(v.estimated_cost, event.currency)}
                  </td>
                  <td className="px-4 py-3">
                    <select
                      disabled={!canManageEvents}
                      value={v.status}
                      onChange={(e) => updateVendorStatus(v.id, e.target.value)}
                      className="rounded border border-slate-200 bg-white px-2 py-1 text-xs capitalize"
                    >
                      <option value="identified">Identified</option>
                      <option value="contacted">Contacted</option>
                      <option value="quoted">Quoted</option>
                      <option value="contracted">Contracted</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
