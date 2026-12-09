import React, { useCallback, useEffect, useState } from "react";
import { Briefcase, CheckCircle2, Clock, DollarSign } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";
import { TableSkeleton } from "../components/ui/LoadingSkeleton";
import { EmptyState, ErrorState } from "../components/ui/StateDisplay";
import { formatCurrencyExact, formatDate } from "../utils/format";

export default function MyShiftsPage() {
  const toast = useToast();
  const [applications, setApplications] = useState([]);
  const [wallet, setWallet] = useState({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const fetchMyShifts = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const { data } = await api.get("/volunteers/my-applications");
      setApplications(data.applications || []);
      setWallet(data.wallet || {});
    } catch (err) {
      setError(extractErrorMessage(err, "Failed to load your volunteer shifts"));
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchMyShifts();
  }, [fetchMyShifts]);

  const handleWithdraw = async (appId) => {
    try {
      await api.put(`/volunteers/applications/${appId}/withdraw`);
      toast.success("Application Withdrawn");
      fetchMyShifts();
    } catch (err) {
      toast.error("Withdraw failed", extractErrorMessage(err));
    }
  };

  if (loading) return <TableSkeleton rows={5} />;
  if (error) return <ErrorState message={error} onRetry={fetchMyShifts} />;

  return (
    <div className="space-y-6">
      <div>
        <p className="font-mono text-[11px] font-medium uppercase tracking-[0.08em] text-slate-400">
          Volunteer Earnings Ledger
        </p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">
          My Shifts &amp; Stipends
        </h1>
      </div>

      {/* Wallet Metric Strip */}
      <div className="enterprise-card grid grid-cols-2 divide-y divide-slate-100 sm:grid-cols-4 sm:divide-x sm:divide-y-0">
        <div className="p-4 sm:p-5">
          <p className="text-[11px] font-medium text-slate-500">Total Earned (Paid)</p>
          <p className="mt-2 text-2xl font-semibold text-emerald-600 tabular-nums">
            {formatCurrencyExact(wallet.total_earned || 0, "USD")}
          </p>
        </div>
        <div className="p-4 sm:p-5">
          <p className="text-[11px] font-medium text-slate-500">Pending Payout</p>
          <p className="mt-2 text-2xl font-semibold text-blue-600 tabular-nums">
            {formatCurrencyExact(wallet.pending_payout || 0, "USD")}
          </p>
        </div>
        <div className="p-4 sm:p-5">
          <p className="text-[11px] font-medium text-slate-500">Accepted Shifts</p>
          <p className="mt-2 text-2xl font-semibold text-slate-900 tabular-nums">
            {wallet.accepted_shifts || 0}
          </p>
        </div>
        <div className="p-4 sm:p-5">
          <p className="text-[11px] font-medium text-slate-500">Completed Shifts</p>
          <p className="mt-2 text-2xl font-semibold text-slate-900 tabular-nums">
            {wallet.completed_shifts || 0}
          </p>
        </div>
      </div>

      {applications.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No shift applications yet"
          description="Visit the Volunteer Marketplace to apply for paid on-site event opportunities."
        />
      ) : (
        <div className="enterprise-card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 bg-slate-50/80 uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Shift &amp; Event</th>
                  <th className="px-4 py-3">Schedule</th>
                  <th className="px-4 py-3">Stipend</th>
                  <th className="px-4 py-3">Shift Status</th>
                  <th className="px-4 py-3">Payout</th>
                  <th className="px-4 py-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {applications.map((a) => (
                  <tr key={a.id}>
                    <td className="px-4 py-3.5">
                      <p className="font-semibold text-slate-900">{a.opportunity_title}</p>
                      <p className="text-[11px] text-slate-500">
                        {a.event_name} · {a.organization_name}
                      </p>
                    </td>
                    <td className="px-4 py-3.5 tabular-nums text-slate-600">
                      <p>{formatDate(a.shift_date)}</p>
                      <p className="text-[11px] text-slate-400">
                        {a.start_time} – {a.end_time} ({a.shift_hours}h)
                      </p>
                    </td>
                    <td className="px-4 py-3.5 font-mono font-semibold text-slate-900 tabular-nums">
                      {formatCurrencyExact(a.payout_amount, a.currency)}
                    </td>
                    <td className="px-4 py-3.5">
                      <span
                        className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] font-medium capitalize ${
                          a.status === "completed"
                            ? "bg-emerald-50 text-emerald-700"
                            : a.status === "accepted"
                            ? "bg-blue-50 text-blue-700"
                            : a.status === "rejected"
                            ? "bg-rose-50 text-rose-700"
                            : "bg-slate-100 text-slate-700"
                        }`}
                      >
                        {a.status === "completed" ? (
                          <CheckCircle2 className="h-3 w-3" />
                        ) : (
                          <Clock className="h-3 w-3" />
                        )}
                        {a.status}
                      </span>
                    </td>
                    <td className="px-4 py-3.5">
                      <span
                        className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 font-mono text-[11px] font-semibold ${
                          a.payout_status === "paid"
                            ? "bg-emerald-100 text-emerald-800"
                            : a.payout_status === "pending_payout"
                            ? "bg-amber-50 text-amber-800"
                            : "bg-slate-100 text-slate-500"
                        }`}
                      >
                        <DollarSign className="h-3 w-3" />
                        {a.payout_status.replace(/_/g, " ")}
                      </span>
                    </td>
                    <td className="px-4 py-3.5 text-right">
                      {a.status === "pending" && (
                        <button
                          onClick={() => handleWithdraw(a.id)}
                          className="text-xs font-medium text-rose-600 hover:underline"
                        >
                          Withdraw
                        </button>
                      )}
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
