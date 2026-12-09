import React from "react";
import { Link } from "react-router-dom";
import { Cpu, Layers, Lock, ShieldCheck } from "lucide-react";
import { useAuth } from "../../context/AuthContext";

export default function Footer({ compact = false }) {
  const auth = useAuth();
  const role = auth?.role;
  const isVolunteer = role === "volunteer";
  const canManageEvents = auth?.canManageEvents;
  const isOrgAdmin = auth?.isOrgAdmin;
  const year = new Date().getFullYear();

  if (compact) {
    return (
      <footer className="no-print mt-8 border-t border-slate-200/80 pt-4 text-[11px] text-slate-500">
        <div className="flex flex-col items-center justify-between gap-2 sm:flex-row">
          <span>© {year} The Agent Trio · Enterprise Event Operations</span>
          <div className="flex items-center gap-3">
            <span className="inline-flex items-center gap-1">
              <ShieldCheck className="h-3 w-3 text-emerald-600" />
              RBAC &amp; PostgreSQL Isolated
            </span>
            <span className="font-mono text-[10px] text-slate-400">v1.0</span>
          </div>
        </div>
      </footer>
    );
  }

  return (
    <footer className="no-print mt-auto border-t border-slate-200/80 bg-white/80 backdrop-blur-sm">
      <div className="mx-auto max-w-[1440px] px-4 py-8 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 gap-8 md:grid-cols-4">
          {/* Brand & Enterprise Positioning */}
          <div className="md:col-span-2">
            <div className="flex items-center gap-2.5">
              <div className="flex h-7 w-7 items-center justify-center rounded-md bg-slate-900 text-white dark:bg-blue-600">
                <Layers className="h-4 w-4" />
              </div>
              <span className="text-sm font-semibold tracking-tight text-slate-900">
                The Agent Trio
              </span>
              <span className="rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 font-mono text-[10px] font-medium text-slate-500">
                ENTERPRISE
              </span>
            </div>
            <p className="mt-2.5 max-w-md text-xs leading-relaxed text-slate-500">
              Coordinated multi-agent event planning, financial intelligence, risk auditing, and
              on-demand volunteer workforce operations for corporations, universities, and
              professional conference teams.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-4 text-[11px] text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <span className="h-2 w-2 rounded-full bg-emerald-500" />
                All Services Operational
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Lock className="h-3 w-3 text-slate-400" />
                Tenant-Isolated PostgreSQL
              </span>
              <span className="inline-flex items-center gap-1.5">
                <Cpu className="h-3 w-3 text-blue-600" />
                Mastermind · Workhorse · Critic
              </span>
            </div>
          </div>

          {/* Platform Navigation */}
          <div>
            <p className="font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-slate-400">
              Platform
            </p>
            <ul className="mt-3 space-y-2 text-xs text-slate-600">
              {!isVolunteer && (
                <>
                  <li>
                    <Link to="/dashboard" className="transition hover:text-blue-600">
                      Executive Dashboard
                    </Link>
                  </li>
                  <li>
                    <Link to="/events" className="transition hover:text-blue-600">
                      Event Portfolio
                    </Link>
                  </li>
                </>
              )}
              {canManageEvents && (
                <li>
                  <Link to="/events/new" className="transition hover:text-blue-600">
                    AI Event Wizard
                  </Link>
                </li>
              )}
              <li>
                <Link to="/marketplace" className="transition hover:text-blue-600">
                  Volunteer Marketplace
                </Link>
              </li>
            </ul>
          </div>

          {/* Governance & Account */}
          <div>
            <p className="font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-slate-400">
              Operations &amp; Governance
            </p>
            <ul className="mt-3 space-y-2 text-xs text-slate-600">
              {!isVolunteer && (
                <li>
                  <Link to="/my-tasks" className="transition hover:text-blue-600">
                    Assigned Tasks
                  </Link>
                </li>
              )}
              <li>
                <Link to="/my-shifts" className="transition hover:text-blue-600">
                  My Shifts &amp; Stipends
                </Link>
              </li>
              {!isVolunteer && (
                <li>
                  <Link to="/analytics" className="transition hover:text-blue-600">
                    Reports &amp; Audit Logs
                  </Link>
                </li>
              )}
              {(isOrgAdmin || canManageEvents) && (
                <li>
                  <Link to="/organization" className="transition hover:text-blue-600">
                    Organization Settings
                  </Link>
                </li>
              )}
              <li>
                <Link to="/profile" className="transition hover:text-blue-600">
                  Account Profile
                </Link>
              </li>
            </ul>
          </div>
        </div>

        {/* Bottom Legal & Meta Strip */}
        <div className="mt-8 flex flex-col items-start justify-between gap-3 border-t border-slate-100 pt-5 text-[11px] text-slate-500 sm:flex-row sm:items-center">
          <p>© {year} The Agent Trio Platform. Built for Enterprise Event Management.</p>
          <div className="flex flex-wrap items-center gap-4">
            <span className="inline-flex items-center gap-1">
              <ShieldCheck className="h-3.5 w-3.5 text-emerald-600" />
              JWT + RBAC Protected
            </span>
            <span className="font-mono text-[10px] text-slate-400">
              AI-assisted planning · Human approval required
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}
