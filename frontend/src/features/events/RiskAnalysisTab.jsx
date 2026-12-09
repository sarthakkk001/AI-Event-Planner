import React from "react";
import { AlertTriangle, CheckCircle2, Cpu, ShieldAlert, ShieldCheck } from "lucide-react";
import api, { extractErrorMessage } from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { RiskBadge } from "../../components/ui/StatusBadge";

export default function RiskAnalysisTab({ plan, onRefresh }) {
  const { canManageEvents } = useAuth();
  const toast = useToast();
  const { event, risks, latest_ai_run } = plan;

  const reviews = latest_ai_run?.reviews || [];
  const lastDaReview = [...reviews].reverse().find((r) => r.agent_name === "devils_advocate");
  const daPayload = lastDaReview?.payload || {};

  const updateRiskStatus = async (riskId, status) => {
    try {
      await api.put(`/events/${event.id}/risks/${riskId}`, { status });
      toast.success("Risk Updated", `Status set to ${status}.`);
      onRefresh();
    } catch (err) {
      toast.error("Failed to update risk", extractErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      {/* Devil's Advocate Verdict Banner */}
      <div className="enterprise-card p-6">
        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div className="flex items-start gap-3.5">
            <div
              className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${
                latest_ai_run?.final_verdict === "approved"
                  ? "bg-emerald-50 text-emerald-600"
                  : "bg-amber-50 text-amber-600"
              }`}
            >
              {latest_ai_run?.final_verdict === "approved" ? (
                <ShieldCheck className="h-6 w-6" />
              ) : (
                <ShieldAlert className="h-6 w-6" />
              )}
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <h3 className="text-base font-bold text-slate-900">
                  Devil&apos;s Advocate Independent Risk Review
                </h3>
                {daPayload.practicality_score !== undefined && (
                  <span className="rounded-full bg-blue-50 px-2.5 py-0.5 text-xs font-semibold text-blue-700">
                    Practicality Score: {daPayload.practicality_score}/100
                  </span>
                )}
              </div>
              <p className="mt-1 text-xs text-slate-600">
                {latest_ai_run?.summary || "No AI risk review has been executed yet."}
              </p>
            </div>
          </div>

          <div className="shrink-0 text-right">
            <p className="text-[11px] uppercase tracking-wider text-slate-400">Execution Mode</p>
            <p className="text-xs font-semibold text-slate-800">
              {latest_ai_run?.provider_mode?.replace(/_/g, " ") || "—"} (
              {latest_ai_run?.iterations_used || 0} iteration(s))
            </p>
          </div>
        </div>

        {/* Mandatory Non-Guarantee Disclaimer */}
        <div className="mt-4 flex items-start gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs text-slate-600">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-500" />
          <span>
            {daPayload.disclaimer ||
              "AI-assisted operational audit only. Human review, venue compliance inspection, and local safety sign-off are mandatory before execution."}
          </span>
        </div>
      </div>

      {/* Identified Risks & Mitigations */}
      <div className="enterprise-card overflow-hidden">
        <div className="border-b border-slate-100 p-5">
          <h3 className="text-sm font-semibold text-slate-900">
            Identified Problems &amp; Recommended Corrections
          </h3>
        </div>
        {risks.length === 0 ? (
          <div className="p-8 text-center">
            <CheckCircle2 className="mx-auto h-8 w-8 text-emerald-500" />
            <p className="mt-2 text-sm font-semibold text-slate-900">Zero Blocking Risks</p>
            <p className="text-xs text-slate-500">
              Devil&apos;s Advocate found no unresolved issues in the latest review cycle.
            </p>
          </div>
        ) : (
          <div className="divide-y divide-slate-100">
            {risks.map((risk) => (
              <div key={risk.id} className="p-5">
                <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                  <div className="space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <RiskBadge level={risk.severity} />
                      <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium capitalize text-slate-700">
                        {risk.category}
                      </span>
                      <span className="text-sm font-semibold text-slate-900">{risk.title}</span>
                    </div>
                    <p className="text-xs text-slate-600">{risk.description}</p>
                    {risk.recommended_correction && (
                      <div className="rounded-lg border border-blue-100 bg-blue-50/50 p-2.5 text-xs text-blue-900">
                        <span className="font-semibold">Suggested Correction:</span>{" "}
                        {risk.recommended_correction}
                      </div>
                    )}
                  </div>

                  <div className="flex shrink-0 items-center gap-2">
                    <span className="rounded-full border border-slate-200 px-2.5 py-0.5 text-xs font-medium capitalize text-slate-700">
                      {risk.status}
                    </span>
                    {canManageEvents && risk.status === "open" && (
                      <button
                        onClick={() => updateRiskStatus(risk.id, "mitigated")}
                        className="enterprise-btn-secondary py-1 text-xs"
                      >
                        Mark Mitigated
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Inter-Agent Collaboration Audit Trail */}
      {reviews.length > 0 && (
        <div className="enterprise-card p-5">
          <div className="mb-4 flex items-center gap-2">
            <Cpu className="h-4 w-4 text-violet-600" />
            <h3 className="text-sm font-semibold text-slate-900">
              Three-Agent Orchestration &amp; Revision History
            </h3>
          </div>
          <div className="space-y-3">
            {reviews.map((rev) => {
              const badgeColor =
                rev.agent_name === "mastermind"
                  ? "bg-blue-100 text-blue-800"
                  : rev.agent_name === "workhorse"
                  ? "bg-violet-100 text-violet-800"
                  : "bg-amber-100 text-amber-800";
              return (
                <div key={rev.id} className="rounded-xl border border-slate-200/80 bg-slate-50/60 p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="text-xs font-bold text-slate-500">
                        Iteration {rev.iteration_number}
                      </span>
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${badgeColor}`}>
                        {rev.agent_name.replace(/_/g, " ")}
                      </span>
                      <span className="text-xs font-medium capitalize text-slate-700">
                        {rev.decision?.replace(/_/g, " ")}
                      </span>
                    </div>
                    <span className="text-[11px] text-slate-400">{rev.duration_ms} ms</span>
                  </div>
                  <p className="mt-2 text-xs text-slate-700">{rev.summary}</p>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
