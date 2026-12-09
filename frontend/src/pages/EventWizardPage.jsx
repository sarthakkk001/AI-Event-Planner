import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  ArrowLeft,
  ArrowRight,
  Check,
  Cpu,
  Edit3,
  ShieldAlert,
  Sparkles,
  Wrench,
} from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { formatCurrency } from "../utils/format";

const EVENT_TYPES = [
  "Corporate",
  "Conference",
  "College Fest",
  "Workshop",
  "Seminar",
  "Birthday",
  "Product Launch",
  "Annual Meeting",
  "Custom",
];

const REQ_LABELS = {
  venue_requirements: "Venue",
  catering_requirements: "Catering",
  av_equipment: "AV Equipment",
  transportation: "Transportation",
  accommodation: "Accommodation",
  security: "Security",
  decorations: "Decorations",
  marketing_promotions: "Marketing",
  custom_requirements: "Custom",
};

const STEPS = [
  { id: 1, title: "Event Scope" },
  { id: 2, title: "Financials" },
  { id: 3, title: "Requirements" },
  { id: 4, title: "Review & Launch" },
];

export default function EventWizardPage() {
  const { organization } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const [step, setStep] = useState(1);
  const [generating, setGenerating] = useState(false);

  const [form, setForm] = useState({
    name: "",
    category: "Corporate Operations",
    event_type: "Conference",
    description: "",
    event_date: new Date(Date.now() + 21 * 86400000).toISOString().slice(0, 10),
    start_time: "09:00",
    end_time: "17:30",
    location: "",
    expected_guests: 200,
    total_budget: 25000,
    currency: organization?.default_currency || "USD",
    budget_flexibility: "moderate",
    priority_mode: "Balanced",
    requirements: {
      venue_requirements: "",
      catering_requirements: "",
      av_equipment: "",
      transportation: "",
      accommodation: "",
      security: "",
      decorations: "",
      marketing_promotions: "",
      custom_requirements: "",
    },
  });

  const updateField = (key, val) => setForm((prev) => ({ ...prev, [key]: val }));
  const updateReq = (key, val) =>
    setForm((prev) => ({
      ...prev,
      requirements: { ...prev.requirements, [key]: val },
    }));

  const validateStep = (s) => {
    if (s === 1) {
      if (!form.name.trim() || !form.location.trim() || !form.event_date) {
        toast.warning("Incomplete Information", "Provide event name, date, and location.");
        return false;
      }
      if (Number(form.expected_guests) < 1) {
        toast.warning("Invalid Guest Count", "Expected guests must be at least 1.");
        return false;
      }
    }
    if (s === 2 && Number(form.total_budget) < 0) {
      toast.warning("Invalid Budget", "Total budget cannot be negative.");
      return false;
    }
    return true;
  };

  const nextStep = () => {
    if (validateStep(step)) setStep((s) => Math.min(4, s + 1));
  };

  const handleConfirmAndGenerate = async () => {
    setGenerating(true);
    try {
      const { data: created } = await api.post("/events", {
        ...form,
        expected_guests: Number(form.expected_guests),
        total_budget: Number(form.total_budget),
      });
      const eventId = created.event.id;
      const { data: planRes } = await api.post(`/events/${eventId}/generate-plan`);
      toast.success(
        "AI Trio Plan Verified",
        `Completed in ${planRes.run.iterations_used} review iteration(s).`
      );
      navigate(`/events/${eventId}`);
    } catch (err) {
      toast.error("Generation failed", extractErrorMessage(err));
      setGenerating(false);
    }
  };

  if (generating) {
    return (
      <div className="mx-auto max-w-2xl py-12">
        <div className="obsidian-grid rounded-2xl border border-slate-800 bg-navy-950 p-8 text-white shadow-elevated">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-600 text-white">
              <Cpu className="h-5 w-5 animate-pulse" />
            </div>
            <div>
              <p className="font-mono text-[10px] uppercase tracking-widest text-blue-400">
                Orchestration Active
              </p>
              <h2 className="text-lg font-semibold">Executing Three-Agent Pipeline</h2>
            </div>
          </div>

          <div className="mt-7 space-y-2.5">
            {[
              {
                name: "01 · Mastermind (Strategic Planner)",
                desc: "Structuring tasks, dependencies, milestones, and conflict-free schedule",
                icon: Sparkles,
                tone: "text-blue-400",
              },
              {
                name: "02 · Workhorse (Execution Specialist)",
                desc: "Computing category budgets, vendor procurement, and staffing headcount",
                icon: Wrench,
                tone: "text-violet-400",
              },
              {
                name: "03 · Devil's Advocate (Critical Reviewer)",
                desc: "Auditing feasibility, schedule buffers, budget caps, and safety risks",
                icon: ShieldAlert,
                tone: "text-amber-400",
              },
            ].map((agent) => {
              const Icon = agent.icon;
              return (
                <div
                  key={agent.name}
                  className="flex items-center justify-between rounded-xl border border-white/[0.08] bg-white/[0.03] px-4 py-3"
                >
                  <div>
                    <p className="text-xs font-semibold text-white">{agent.name}</p>
                    <p className="mt-0.5 text-[11px] text-slate-400">{agent.desc}</p>
                  </div>
                  <Icon className={`h-4 w-4 shrink-0 ${agent.tone}`} />
                </div>
              );
            })}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <p className="font-mono text-[11px] font-medium uppercase tracking-[0.08em] text-slate-400">
          AI Planning Intake
        </p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-slate-900">
          Create Event Plan
        </h1>
      </div>

      {/* Minimalist Progress Rail */}
      <div className="enterprise-card grid grid-cols-2 divide-y divide-slate-100 sm:grid-cols-4 sm:divide-x sm:divide-y-0">
        {STEPS.map((s) => {
          const active = step === s.id;
          const done = step > s.id;
          return (
            <button
              key={s.id}
              type="button"
              onClick={() => s.id < step && setStep(s.id)}
              className={`flex items-center gap-2.5 px-4 py-3 text-left transition ${
                active ? "bg-slate-50" : "bg-white"
              }`}
            >
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-md font-mono text-[11px] font-semibold ${
                  active
                    ? "bg-slate-900 text-white"
                    : done
                    ? "bg-emerald-600 text-white"
                    : "bg-slate-100 text-slate-500"
                }`}
              >
                {done ? <Check className="h-3.5 w-3.5" /> : `0${s.id}`}
              </span>
              <span
                className={`truncate text-xs font-medium ${
                  active ? "font-semibold text-slate-900" : "text-slate-500"
                }`}
              >
                {s.title}
              </span>
            </button>
          );
        })}
      </div>

      {/* Form Panel */}
      <motion.div
        key={step}
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        className="enterprise-card p-6"
      >
        {step === 1 && (
          <div className="space-y-4">
            <h2 className="text-sm font-semibold text-slate-900">Event Information</h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label className="mb-1.5 block text-xs font-medium text-slate-700">Event Name *</label>
                <input
                  required
                  value={form.name}
                  onChange={(e) => updateField("name", e.target.value)}
                  placeholder="e.g., Global Enterprise AI Summit 2026"
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">Event Type *</label>
                <select
                  value={form.event_type}
                  onChange={(e) => updateField("event_type", e.target.value)}
                  className="enterprise-input"
                >
                  {EVENT_TYPES.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">Category</label>
                <input
                  value={form.category}
                  onChange={(e) => updateField("category", e.target.value)}
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">Event Date *</label>
                <input
                  type="date"
                  value={form.event_date}
                  onChange={(e) => updateField("event_date", e.target.value)}
                  className="enterprise-input"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1.5 block text-xs font-medium text-slate-700">Start</label>
                  <input
                    type="time"
                    value={form.start_time}
                    onChange={(e) => updateField("start_time", e.target.value)}
                    className="enterprise-input"
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-medium text-slate-700">End</label>
                  <input
                    type="time"
                    value={form.end_time}
                    onChange={(e) => updateField("end_time", e.target.value)}
                    className="enterprise-input"
                  />
                </div>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">Location / Venue *</label>
                <input
                  required
                  value={form.location}
                  onChange={(e) => updateField("location", e.target.value)}
                  placeholder="Convention Center or Auditorium"
                  className="enterprise-input"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Expected Guests *
                </label>
                <input
                  type="number"
                  min={1}
                  value={form.expected_guests}
                  onChange={(e) => updateField("expected_guests", e.target.value)}
                  className="enterprise-input tabular-nums"
                />
              </div>
              <div className="sm:col-span-2">
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Objectives &amp; Description
                </label>
                <textarea
                  rows={3}
                  value={form.description}
                  onChange={(e) => updateField("description", e.target.value)}
                  placeholder="Keynote structure, VIP expectations, or program goals..."
                  className="enterprise-input"
                />
              </div>
            </div>
          </div>
        )}

        {step === 2 && (
          <div className="space-y-4">
            <h2 className="text-sm font-semibold text-slate-900">Financial Guardrails</h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Total Available Budget *
                </label>
                <input
                  type="number"
                  min={0}
                  step="100"
                  value={form.total_budget}
                  onChange={(e) => updateField("total_budget", e.target.value)}
                  className="enterprise-input tabular-nums"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">Currency</label>
                <select
                  value={form.currency}
                  onChange={(e) => updateField("currency", e.target.value)}
                  className="enterprise-input"
                >
                  {["USD", "EUR", "GBP", "INR", "CAD", "AUD", "SGD"].map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Budget Flexibility
                </label>
                <select
                  value={form.budget_flexibility}
                  onChange={(e) => updateField("budget_flexibility", e.target.value)}
                  className="enterprise-input"
                >
                  <option value="strict">Strict (Hard cap, zero overrun)</option>
                  <option value="moderate">Moderate (±10% contingency)</option>
                  <option value="flexible">Flexible (Quality-driven)</option>
                </select>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Optimization Priority
                </label>
                <select
                  value={form.priority_mode}
                  onChange={(e) => updateField("priority_mode", e.target.value)}
                  className="enterprise-input"
                >
                  <option value="Cost Optimization">Cost Optimization</option>
                  <option value="Balanced">Balanced</option>
                  <option value="Premium Experience">Premium Experience</option>
                </select>
              </div>
            </div>
          </div>
        )}

        {step === 3 && (
          <div className="space-y-4">
            <h2 className="text-sm font-semibold text-slate-900">Operational Requirements</h2>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {[
                ["venue_requirements", "Venue", "Stage layout, breakout rooms, seating"],
                ["catering_requirements", "Food & Catering", "Meal blocks, dietary matrix"],
                ["av_equipment", "Audio / Visual", "Mics, LED walls, livestreaming"],
                ["transportation", "Transportation", "Shuttle loops, speaker transfers"],
                ["accommodation", "Accommodation", "Hotel room blocks"],
                ["security", "Security & Compliance", "Badge access, marshals, first-aid"],
                ["decorations", "Decorations", "Stage backdrop, signage"],
                ["marketing_promotions", "Marketing", "Registration portal, outreach"],
              ].map(([key, label, placeholder]) => (
                <div key={key}>
                  <label className="mb-1.5 block text-xs font-medium text-slate-700">{label}</label>
                  <input
                    value={form.requirements[key]}
                    onChange={(e) => updateReq(key, e.target.value)}
                    placeholder={placeholder}
                    className="enterprise-input"
                  />
                </div>
              ))}
              <div className="sm:col-span-2">
                <label className="mb-1.5 block text-xs font-medium text-slate-700">
                  Custom Requirements
                </label>
                <textarea
                  rows={2}
                  value={form.requirements.custom_requirements}
                  onChange={(e) => updateReq("custom_requirements", e.target.value)}
                  placeholder="Permits, accessibility, sponsor booths..."
                  className="enterprise-input"
                />
              </div>
            </div>
          </div>
        )}

        {step === 4 && (
          <div className="space-y-5">
            <h2 className="text-sm font-semibold text-slate-900">Review &amp; Launch AI Trio</h2>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <div className="rounded-lg border border-slate-200/80 bg-slate-50/70 p-4">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] uppercase text-slate-500">01 · Scope</span>
                  <button
                    type="button"
                    onClick={() => setStep(1)}
                    className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-600"
                  >
                    <Edit3 className="h-3 w-3" /> Edit
                  </button>
                </div>
                <p className="mt-2 text-xs font-semibold text-slate-900">{form.name}</p>
                <p className="mt-1 text-[11px] text-slate-600">
                  {form.event_type} · {form.event_date}
                </p>
                <p className="mt-0.5 text-[11px] text-slate-600">{form.location}</p>
                <p className="mt-1 text-[11px] font-semibold text-slate-800 tabular-nums">
                  {form.expected_guests} guests
                </p>
              </div>

              <div className="rounded-lg border border-slate-200/80 bg-slate-50/70 p-4">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] uppercase text-slate-500">02 · Budget</span>
                  <button
                    type="button"
                    onClick={() => setStep(2)}
                    className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-600"
                  >
                    <Edit3 className="h-3 w-3" /> Edit
                  </button>
                </div>
                <p className="mt-2 text-base font-semibold text-slate-900 tabular-nums">
                  {formatCurrency(form.total_budget, form.currency)}
                </p>
                <p className="mt-1 text-[11px] text-slate-600 capitalize">
                  {form.budget_flexibility} · {form.priority_mode}
                </p>
              </div>

              <div className="rounded-lg border border-slate-200/80 bg-slate-50/70 p-4">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] uppercase text-slate-500">03 · Specs</span>
                  <button
                    type="button"
                    onClick={() => setStep(3)}
                    className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-600"
                  >
                    <Edit3 className="h-3 w-3" /> Edit
                  </button>
                </div>
                <ul className="mt-2 space-y-1 text-[11px] text-slate-600">
                  {Object.entries(form.requirements)
                    .filter(([, v]) => v && v.trim())
                    .slice(0, 4)
                    .map(([k, v]) => (
                      <li key={k} className="truncate">
                        <span className="font-medium">{REQ_LABELS[k] || k.replace(/_/g, " ")}:</span> {v}
                      </li>
                    ))}
                  {Object.values(form.requirements).every((v) => !v || !v.trim()) && (
                    <li className="text-slate-400">Baseline defaults applied.</li>
                  )}
                </ul>
              </div>
            </div>
          </div>
        )}

        <div className="mt-6 flex items-center justify-between border-t border-slate-100 pt-5">
          <button
            type="button"
            disabled={step === 1}
            onClick={() => setStep((s) => Math.max(1, s - 1))}
            className="enterprise-btn-secondary"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back
          </button>
          {step < 4 ? (
            <button type="button" onClick={nextStep} className="enterprise-btn-primary">
              Continue
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          ) : (
            <button type="button" onClick={handleConfirmAndGenerate} className="enterprise-btn-accent">
              <Sparkles className="h-3.5 w-3.5" />
              Generate Verified Plan
            </button>
          )}
        </div>
      </motion.div>
    </div>
  );
}
