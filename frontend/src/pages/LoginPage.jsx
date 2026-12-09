import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, CheckCircle2, Layers, Lock, Mail, ShieldAlert, Wrench } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import Footer from "../components/ui/Footer";
import ThemeToggle from "../components/ui/ThemeToggle";
import { extractErrorMessage } from "../services/api";

const DEMO_ACCOUNTS = [
  { label: "Org Admin", email: "admin@nexusevents.io", person: "Elena Vance" },
  { label: "Event Manager", email: "manager@nexusevents.io", person: "Marcus Chen" },
  { label: "Team Member", email: "alex@nexusevents.io", person: "Alex Rivera" },
  { label: "Viewer", email: "stakeholder@nexusevents.io", person: "David Sterling" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const data = await login(email, password);
      toast.success("Signed in", "Authenticated to your organization workspace.");
      navigate(data?.role === "volunteer" ? "/marketplace" : "/dashboard");
    } catch (err) {
      toast.error("Authentication failed", extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen bg-navy-950">
      {/* Left Architectural Showcase */}
      <div className="obsidian-grid hidden w-[52%] flex-col justify-between border-r border-white/[0.08] bg-navy-950 p-12 text-white lg:flex">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-blue-600 text-white">
            <Layers className="h-4 w-4" />
          </div>
          <span className="text-sm font-semibold tracking-tight text-white">The Agent Trio</span>
          <span className="rounded border border-white/10 bg-white/[0.04] px-2 py-0.5 font-mono text-[10px] text-slate-400">
            ENTERPRISE
          </span>
        </div>

        <div className="max-w-xl">
          <p className="font-mono text-[11px] uppercase tracking-[0.12em] text-blue-400">
            Coordinated Multi-Agent Architecture
          </p>
          <h1 className="mt-3 text-4xl font-semibold leading-[1.15] tracking-tight text-white">
            Event operations engineered with adversarial AI verification.
          </h1>
          <p className="mt-4 text-sm leading-relaxed text-slate-400">
            Every event roadmap passes through three specialized modules before approval—eliminating
            schedule collisions, unbudgeted line items, and operational blind spots.
          </p>

          {/* Pipeline Telemetry Cards */}
          <div className="mt-9 space-y-2.5">
            {[
              {
                step: "01",
                name: "Mastermind",
                role: "Strategic Planner",
                detail: "Phased roadmap · dependencies · conflict-free timeline",
                icon: CheckCircle2,
                accent: "text-blue-400",
              },
              {
                step: "02",
                name: "Workhorse",
                role: "Execution Specialist",
                detail: "Budget allocation · vendor RFPs · staffing ratios",
                icon: Wrench,
                accent: "text-violet-400",
              },
              {
                step: "03",
                name: "Devil's Advocate",
                role: "Critical Reviewer",
                detail: "Independent audit · risk scoring · revision loop",
                icon: ShieldAlert,
                accent: "text-amber-400",
              },
            ].map((agent) => {
              const Icon = agent.icon;
              return (
                <div
                  key={agent.step}
                  className="flex items-center justify-between rounded-xl border border-white/[0.08] bg-white/[0.03] px-4 py-3"
                >
                  <div className="flex items-center gap-3.5">
                    <span className="font-mono text-xs text-slate-500">{agent.step}</span>
                    <div>
                      <p className="text-xs font-semibold text-white">
                        {agent.name} <span className="font-normal text-slate-400">· {agent.role}</span>
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-400">{agent.detail}</p>
                    </div>
                  </div>
                  <Icon className={`h-4 w-4 shrink-0 ${agent.accent}`} />
                </div>
              );
            })}
          </div>
        </div>

        <div className="flex items-center justify-between border-t border-white/[0.07] pt-5 text-[11px] text-slate-500">
          <span>PostgreSQL Tenant Isolation · RBAC Enforced</span>
          <span className="font-mono">v1.0 Production</span>
        </div>
      </div>

      {/* Right Sign-In Form */}
      <div className="relative flex flex-1 items-center justify-center bg-[#F7F8FA] p-6 sm:p-12 dark:bg-navy-900">
        <div className="absolute right-5 top-5">
          <ThemeToggle />
        </div>
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.2 }}
          className="w-full max-w-[400px]"
        >
          <div className="mb-6">
            <h2 className="text-xl font-semibold tracking-tight text-slate-900">
              Sign in to workspace
            </h2>
            <p className="mt-1 text-xs text-slate-500">
              Enter your organizational credentials to continue.
            </p>
          </div>

          <form onSubmit={handleSubmit} className="enterprise-card space-y-4 p-6">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">Work Email</label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="name@company.com"
                  className="enterprise-input pl-9"
                />
              </div>
            </div>

            <div>
              <div className="mb-1.5 flex items-center justify-between">
                <label className="text-xs font-medium text-slate-700">Password</label>
                <Link
                  to="/forgot-password"
                  className="text-[11px] font-medium text-blue-600 hover:text-blue-700"
                >
                  Forgot password?
                </Link>
              </div>
              <div className="relative">
                <Lock className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="enterprise-input pl-9"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="enterprise-btn-primary w-full py-2.5"
            >
              {submitting ? "Authenticating..." : "Sign In"}
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </form>

          {/* Demo Role Switcher */}
          <div className="mt-4 rounded-xl border border-slate-200/80 bg-white p-3.5">
            <div className="flex items-center justify-between">
              <p className="text-[10px] font-semibold uppercase tracking-wider text-slate-500">
                Demo Sandbox Accounts
              </p>
              <span className="font-mono text-[10px] text-slate-400">DemoPass123!</span>
            </div>
            <div className="mt-2.5 grid grid-cols-2 gap-1.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  onClick={() => {
                    setEmail(acc.email);
                    setPassword("DemoPass123!");
                  }}
                  className="rounded-lg border border-slate-200/80 bg-slate-50/70 px-2.5 py-1.5 text-left transition hover:border-blue-400 hover:bg-blue-50/40"
                >
                  <p className="text-[11px] font-semibold text-slate-800">{acc.label}</p>
                  <p className="truncate text-[10px] text-slate-500">{acc.person}</p>
                </button>
              ))}
            </div>
          </div>

          <p className="mt-5 text-center text-xs text-slate-500">
            Need a new workspace?{" "}
            <Link to="/register" className="font-semibold text-slate-900 hover:text-blue-600">
              Create organization
            </Link>
          </p>
          <Footer compact />
        </motion.div>
      </div>
    </div>
  );
}
