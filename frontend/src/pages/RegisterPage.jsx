import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, Briefcase, Building2, Layers, Lock, Mail, User } from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import Footer from "../components/ui/Footer";
import ThemeToggle from "../components/ui/ThemeToggle";
import { extractErrorMessage } from "../services/api";

export default function RegisterPage() {
  const { register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    account_type: "organization",
    full_name: "",
    email: "",
    password: "",
    job_title: "",
    organization_name: "",
    industry: "Corporate",
  });
  const [submitting, setSubmitting] = useState(false);

  const isVolunteer = form.account_type === "volunteer";

  const handleSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const payload = { ...form };
      if (isVolunteer) {
        delete payload.organization_name;
      }
      await register(payload);
      toast.success(
        isVolunteer ? "Volunteer Account Ready" : "Organization Created",
        isVolunteer
          ? "Browse open paid event shifts in the Volunteer Marketplace."
          : "Signed in as Organization Admin."
      );
      navigate(isVolunteer ? "/marketplace" : "/dashboard");
    } catch (err) {
      toast.error("Registration failed", extractErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="relative flex min-h-screen items-center justify-center bg-[#F7F8FA] p-6 dark:bg-navy-950">
      <div className="absolute right-5 top-5">
        <ThemeToggle />
      </div>
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="w-full max-w-md"
      >
        <div className="mb-6 flex items-center justify-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-md bg-slate-900 text-white">
            <Layers className="h-4 w-4" />
          </div>
          <span className="text-base font-semibold tracking-tight text-slate-900">
            The Agent Trio
          </span>
        </div>

        <form onSubmit={handleSubmit} className="enterprise-card space-y-4 p-6">
          <div>
            <h1 className="text-lg font-semibold text-slate-900">Create Account</h1>
            <p className="mt-1 text-xs text-slate-500">
              Choose whether you are hosting events or joining as paid event volunteer crew.
            </p>
          </div>

          {/* Segmented Account Type */}
          <div className="grid grid-cols-2 gap-1.5 rounded-lg border border-slate-200 bg-slate-50 p-1">
            <button
              type="button"
              onClick={() => setForm({ ...form, account_type: "organization" })}
              className={`flex items-center justify-center gap-1.5 rounded-md py-2 text-xs font-medium transition ${
                !isVolunteer ? "bg-white text-slate-900 shadow-2xs" : "text-slate-500 hover:text-slate-800"
              }`}
            >
              <Building2 className="h-3.5 w-3.5" />
              Organization Host
            </button>
            <button
              type="button"
              onClick={() => setForm({ ...form, account_type: "volunteer" })}
              className={`flex items-center justify-center gap-1.5 rounded-md py-2 text-xs font-medium transition ${
                isVolunteer ? "bg-white text-slate-900 shadow-2xs" : "text-slate-500 hover:text-slate-800"
              }`}
            >
              <Briefcase className="h-3.5 w-3.5" />
              Paid Volunteer
            </button>
          </div>

          <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">Full Name</label>
              <div className="relative">
                <User className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <input
                  required
                  value={form.full_name}
                  onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                  placeholder="Jordan Taylor"
                  className="enterprise-input pl-9"
                />
              </div>
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-medium text-slate-700">
                {isVolunteer ? "Primary Skill" : "Job Title"}
              </label>
              <input
                value={form.job_title}
                onChange={(e) => setForm({ ...form, job_title: e.target.value })}
                placeholder={isVolunteer ? "AV / Check-in Crew" : "Director of Events"}
                className="enterprise-input"
              />
            </div>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">Email Address</label>
            <div className="relative">
              <Mail className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="email"
                required
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                placeholder="jordan@domain.com"
                className="enterprise-input pl-9"
              />
            </div>
          </div>

          {!isVolunteer && (
            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Organization Name
                </label>
                <div className="relative">
                  <Building2 className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                  <input
                    required={!isVolunteer}
                    value={form.organization_name}
                    onChange={(e) => setForm({ ...form, organization_name: e.target.value })}
                    placeholder="Acme Global Events"
                    className="enterprise-input pl-9"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">Industry</label>
                <select
                  value={form.industry}
                  onChange={(e) => setForm({ ...form, industry: e.target.value })}
                  className="enterprise-input"
                >
                  <option value="Corporate">Corporate</option>
                  <option value="University / Education">University / Education</option>
                  <option value="Conferences & Expos">Conferences &amp; Expos</option>
                  <option value="Technology">Technology</option>
                  <option value="Agency / Consulting">Agency / Consulting</option>
                </select>
              </div>
            </div>
          )}

          <div>
            <label className="mb-1.5 block text-xs font-medium text-slate-700">
              Password (min 8 chars)
            </label>
            <div className="relative">
              <Lock className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="password"
                required
                minLength={8}
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder="••••••••"
                className="enterprise-input pl-9"
              />
            </div>
          </div>

          <button type="submit" disabled={submitting} className="enterprise-btn-primary w-full py-2.5">
            {submitting
              ? "Provisioning..."
              : isVolunteer
              ? "Join Volunteer Marketplace"
              : "Create Workspace"}
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </form>

        <p className="mt-5 text-center text-xs text-slate-500">
          Already registered?{" "}
          <Link to="/login" className="font-semibold text-slate-900 hover:text-blue-600">
            Sign in
          </Link>
        </p>
        <Footer compact />
      </motion.div>
    </div>
  );
}
