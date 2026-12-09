import React, { useCallback, useEffect, useState } from "react";
import { Briefcase, Calendar, Clock, DollarSign, MapPin, Search, Users, X } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import { TableSkeleton } from "../components/ui/LoadingSkeleton";
import { EmptyState, ErrorState } from "../components/ui/StateDisplay";
import { formatCurrencyExact, formatDate } from "../utils/format";

export default function VolunteerMarketplacePage() {
  const toast = useToast();
  const [opportunities, setOpportunities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");

  const [applyTarget, setApplyTarget] = useState(null);
  const [applyForm, setApplyForm] = useState({ applicant_pitch: "", skills: "", phone: "" });
  const [submitting, setSubmitting] = useState(false);

  const fetchMarketplace = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/volunteers/marketplace", {
        params: { q: search || undefined, category: category || undefined },
      });
      setOpportunities(data.opportunities || []);
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load volunteer shifts"));
    } finally {
      setLoading(false);
    }
  }, [search, category]);

  useEffect(() => {
    fetchMarketplace();
  }, [fetchMarketplace]);

  const handleApply = async (e) => {
    e.preventDefault();
    if (!applyTarget) return;
    setSubmitting(true);
    try {
      await api.post(`/volunteers/opportunities/${applyTarget.id}/apply`, applyForm);
      toast.success("Application Submitted", `Applied for ${applyTarget.title}.`);
      setApplyTarget(null);
      setApplyForm({ applicant_pitch: "", skills: "", phone: "" });
      fetchMarketplace();
    } catch (err) {
      toast.error("Application failed", extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="font-mono text-[11px] font-medium uppercase tracking-[0.08em] text-slate-400">
            Paid Crew &amp; Gig Network
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">
            Volunteer Marketplace
          </h1>
          <p className="mt-0.5 text-xs text-slate-500">
            Apply to verified on-site event shifts and earn stipends tracked directly through event budgets.
          </p>
        </div>
      </div>

      {/* Filters */}
      <div className="enterprise-card flex flex-wrap items-center gap-2.5 p-3">
        <div className="relative min-w-[220px] flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search role, event, skill, or venue..."
            className="enterprise-input pl-9"
          />
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="enterprise-input w-full sm:w-48"
        >
          <option value="">All Categories</option>
          {["Hospitality", "Audio-Visual", "Security & Safety", "Logistics", "Operations"].map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </div>

      {loading ? (
        <TableSkeleton rows={5} />
      ) : error ? (
        <ErrorState message={error} onRetry={fetchMarketplace} />
      ) : opportunities.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No open volunteer shifts right now"
          description="Organizations publish paid volunteer opportunities directly from their AI event plans."
        />
      ) : (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {opportunities.map((opp) => {
            const app = opp.my_application;
            return (
              <div key={opp.id} className="enterprise-card flex flex-col justify-between p-5">
                <div>
                  <div className="flex items-start justify-between gap-3">
                    <span className="rounded-md bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-700">
                      {opp.role_category}
                    </span>
                    <span className="inline-flex items-center gap-1 rounded-md border border-emerald-200 bg-emerald-50 px-2 py-0.5 font-mono text-xs font-semibold text-emerald-700 tabular-nums">
                      <DollarSign className="h-3 w-3" />
                      {formatCurrencyExact(opp.stipend_amount, opp.currency)}
                    </span>
                  </div>

                  <h3 className="mt-3 text-sm font-semibold text-slate-900">{opp.title}</h3>
                  <p className="mt-0.5 text-xs font-medium text-blue-600">
                    {opp.event_name} · {opp.organization_name}
                  </p>
                  {opp.description && (
                    <p className="mt-2 line-clamp-2 text-xs text-slate-600">{opp.description}</p>
                  )}

                  <div className="mt-3 space-y-1.5 border-t border-slate-100 pt-3 text-[11px] text-slate-500 tabular-nums">
                    <p className="flex items-center gap-1.5">
                      <Calendar className="h-3.5 w-3.5 text-slate-400" />
                      {formatDate(opp.shift_date)} · {opp.start_time} – {opp.end_time} ({opp.shift_hours}h)
                    </p>
                    <p className="flex items-center gap-1.5">
                      <MapPin className="h-3.5 w-3.5 text-slate-400" />
                      <span className="truncate">{opp.event_location}</span>
                    </p>
                    <p className="flex items-center gap-1.5">
                      <Users className="h-3.5 w-3.5 text-slate-400" />
                      {opp.slots_remaining} of {opp.slots_total} slots open
                    </p>
                  </div>
                </div>

                <div className="mt-4 pt-3">
                  {app ? (
                    <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
                      <span className="font-medium capitalize text-slate-700">
                        Status: {app.status}
                      </span>
                      <span className="font-mono text-[11px] text-emerald-700">
                        {app.payout_status === "paid" ? "Paid" : "Applied"}
                      </span>
                    </div>
                  ) : (
                    <button
                      onClick={() => setApplyTarget(opp)}
                      disabled={opp.slots_remaining <= 0}
                      className="enterprise-btn-primary w-full"
                    >
                      <Clock className="h-3.5 w-3.5" />
                      {opp.slots_remaining > 0 ? "Apply for Paid Shift" : "Shift Filled"}
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Apply Modal */}
      {applyTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-navy-950/60 p-4 backdrop-blur-xs">
          <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-elevated">
            <div className="flex items-start justify-between">
              <div>
                <h3 className="text-base font-semibold text-slate-900">Apply for Volunteer Shift</h3>
                <p className="mt-0.5 text-xs text-slate-500">
                  {applyTarget.title} · Stipend:{" "}
                  <span className="font-semibold text-emerald-700">
                    {formatCurrencyExact(applyTarget.stipend_amount, applyTarget.currency)}
                  </span>
                </p>
              </div>
              <button
                onClick={() => setApplyTarget(null)}
                className="rounded-md p-1 text-slate-400 hover:bg-slate-100"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <form onSubmit={handleApply} className="mt-4 space-y-3.5">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Relevant Skills
                </label>
                <input
                  required
                  value={applyForm.skills}
                  onChange={(e) => setApplyForm({ ...applyForm, skills: e.target.value })}
                  placeholder="e.g., Check-in ops, AV setup, crowd management"
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Contact Phone
                </label>
                <input
                  value={applyForm.phone}
                  onChange={(e) => setApplyForm({ ...applyForm, phone: e.target.value })}
                  placeholder="+1-555-0142"
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-700">
                  Short Pitch / Experience
                </label>
                <textarea
                  required
                  rows={3}
                  value={applyForm.applicant_pitch}
                  onChange={(e) => setApplyForm({ ...applyForm, applicant_pitch: e.target.value })}
                  placeholder="Briefly share your event experience and availability..."
                  className="enterprise-input"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setApplyTarget(null)} className="enterprise-btn-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={submitting} className="enterprise-btn-primary">
                  {submitting ? "Submitting..." : "Submit Application"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
