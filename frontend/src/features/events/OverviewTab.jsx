import React, { useState } from "react";
import {
  AlertTriangle,
  Calendar,
  CheckCircle2,
  Cpu,
  DollarSign,
  MapPin,
  MessageSquare,
  Send,
  ShieldCheck,
  Users,
} from "lucide-react";
import api, { extractErrorMessage } from "../../services/api";
import { useAuth } from "../../context/AuthContext";
import { useToast } from "../../context/ToastContext";
import { RiskBadge, StatusBadge } from "../../components/ui/StatusBadge";
import { formatCurrency, formatDate } from "../../utils/format";

export default function OverviewTab({ plan, onRefresh }) {
  const { isViewer } = useAuth();
  const toast = useToast();
  const { event, latest_ai_run, budget, risks, approvals, comments } = plan;

  const [commentText, setCommentText] = useState("");
  const [isIssue, setIsIssue] = useState(false);
  const [posting, setPosting] = useState(false);

  const mmSummary = latest_ai_run?.mastermind_output?.strategy_summary;
  const recommendations = latest_ai_run?.workhorse_output?.cost_optimization_recommendations || [];

  const handlePostComment = async (e) => {
    e.preventDefault();
    if (!commentText.trim()) return;
    setPosting(true);
    try {
      await api.post(`/events/${event.id}/comments`, {
        content: commentText,
        is_issue_report: isIssue,
      });
      setCommentText("");
      setIsIssue(false);
      toast.success(isIssue ? "Issue Reported" : "Comment Posted");
      onRefresh();
    } catch (err) {
      toast.error("Failed to post", extractErrorMessage(err));
    } finally {
      setPosting(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Top Stat Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="enterprise-card p-4">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Total Budget</span>
            <DollarSign className="h-4 w-4 text-blue-600" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-900">
            {formatCurrency(budget.total_budget, budget.currency)}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Spent: {formatCurrency(budget.actual_spent, budget.currency)}
          </p>
        </div>

        <div className="enterprise-card p-4">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Expected Guests</span>
            <Users className="h-4 w-4 text-violet-600" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-900">{event.expected_guests}</p>
          <p className="mt-1 text-xs text-slate-500">{event.priority_mode} strategy</p>
        </div>

        <div className="enterprise-card p-4">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Event Date &amp; Window</span>
            <Calendar className="h-4 w-4 text-cyan-600" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-900">{formatDate(event.event_date)}</p>
          <p className="mt-1 text-xs text-slate-500">
            {event.start_time} – {event.end_time}
          </p>
        </div>

        <div className="enterprise-card p-4">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Overall Completion</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-900">{event.completion_percentage}%</p>
          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-emerald-500"
              style={{ width: `${event.completion_percentage}%` }}
            />
          </div>
        </div>
      </div>

      {/* Main Summary + AI Verification Card */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <div className="enterprise-card space-y-4 p-6 lg:col-span-2">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold text-slate-900">Executive Event Summary</h3>
            <StatusBadge status={event.status} />
          </div>
          <p className="text-sm leading-relaxed text-slate-600">
            {event.description || "No detailed event description provided."}
          </p>
          <div className="flex flex-wrap gap-4 border-t border-slate-100 pt-4 text-xs text-slate-600">
            <span className="inline-flex items-center gap-1.5">
              <MapPin className="h-3.5 w-3.5 text-slate-400" />
              {event.location}
            </span>
            <span>Category: {event.category}</span>
            <span>Flexibility: {event.budget_flexibility}</span>
          </div>

          {mmSummary && (
            <div className="rounded-xl border border-blue-100 bg-blue-50/50 p-4">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-blue-900">
                <Cpu className="h-4 w-4 text-blue-600" />
                Mastermind Strategic Synthesis
              </p>
              <p className="mt-1.5 text-xs leading-relaxed text-slate-700">{mmSummary}</p>
            </div>
          )}

          {recommendations.length > 0 && (
            <div>
              <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                Major AI Recommendations
              </h4>
              <ul className="space-y-1.5 text-xs text-slate-700">
                {recommendations.map((rec, i) => (
                  <li key={i} className="flex items-start gap-2">
                    <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-violet-500" />
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>

        {/* Agent Verification Status & Approvals */}
        <div className="space-y-6">
          <div className="enterprise-card p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-900">Agent Verification Status</h3>
              <ShieldCheck className="h-5 w-5 text-blue-600" />
            </div>
            <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-3.5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-slate-600">Verdict</span>
                <span className="text-xs font-bold uppercase text-slate-900">
                  {event.ai_verification_status?.replace(/_/g, " ")}
                </span>
              </div>
              <div className="mt-2 flex items-center justify-between">
                <span className="text-xs font-medium text-slate-600">Risk Posture</span>
                <RiskBadge level={event.risk_level} />
              </div>
              {latest_ai_run && (
                <div className="mt-2 flex items-center justify-between text-xs text-slate-500">
                  <span>Review Iterations</span>
                  <span className="font-semibold text-slate-800">
                    {latest_ai_run.iterations_used} / {latest_ai_run.max_iterations}
                  </span>
                </div>
              )}
            </div>
            {risks.filter((r) => r.status === "open").length > 0 && (
              <p className="mt-3 flex items-center gap-1.5 text-xs text-amber-700">
                <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
                {risks.filter((r) => r.status === "open").length} open risk item(s) require review.
              </p>
            )}
          </div>

          <div className="enterprise-card p-5">
            <h3 className="mb-3 text-sm font-semibold text-slate-900">Approval History</h3>
            {approvals?.length > 0 ? (
              <div className="space-y-3">
                {approvals.map((a) => (
                  <div key={a.id} className="border-l-2 border-blue-500 pl-3 text-xs">
                    <p className="font-semibold capitalize text-slate-900">
                      {a.action.replace(/_/g, " ")}
                    </p>
                    <p className="text-slate-600">{a.comment}</p>
                    <p className="mt-0.5 text-[11px] text-slate-400">
                      {a.reviewer_name || a.submitter_name} · {formatDate(a.created_at)}
                    </p>
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-slate-500">Not yet submitted for executive approval.</p>
            )}
          </div>
        </div>
      </div>

      {/* Live Collaboration Comments & Issue Reporting */}
      <div className="enterprise-card p-6">
        <div className="mb-4 flex items-center gap-2">
          <MessageSquare className="h-4 w-4 text-blue-600" />
          <h3 className="text-sm font-semibold text-slate-900">
            Team Discussion &amp; Issue Feed
          </h3>
        </div>

        {!isViewer && (
          <form onSubmit={handlePostComment} className="mb-5 space-y-2.5">
            <textarea
              rows={2}
              value={commentText}
              onChange={(e) => setCommentText(e.target.value)}
              placeholder="Add an operational update, vendor note, or report an issue..."
              className="enterprise-input"
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              <label className="inline-flex items-center gap-2 text-xs text-slate-600">
                <input
                  type="checkbox"
                  checked={isIssue}
                  onChange={(e) => setIsIssue(e.target.checked)}
                  className="rounded border-slate-300 text-amber-600"
                />
                Flag as operational issue (notifies managers &amp; admins)
              </label>
              <button type="submit" disabled={posting} className="enterprise-btn-primary">
                <Send className="h-3.5 w-3.5" />
                {posting ? "Posting..." : "Post Update"}
              </button>
            </div>
          </form>
        )}

        <div className="divide-y divide-slate-100">
          {comments?.length > 0 ? (
            comments.map((c) => (
              <div key={c.id} className="py-3">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-slate-900">
                    {c.author_name}
                    {c.is_issue_report && (
                      <span className="ml-2 rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold uppercase text-amber-800">
                        Issue Report
                      </span>
                    )}
                  </span>
                  <span className="text-[11px] text-slate-400">{formatDate(c.created_at)}</span>
                </div>
                <p className="mt-1 text-xs text-slate-700">{c.content}</p>
              </div>
            ))
          ) : (
            <p className="py-4 text-center text-xs text-slate-500">No comments posted yet.</p>
          )}
        </div>
      </div>
    </div>
  );
}
