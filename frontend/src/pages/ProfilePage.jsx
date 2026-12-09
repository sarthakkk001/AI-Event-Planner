import React, { useState } from "react";
import { User } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { ROLE_LABELS } from "../utils/format";

export default function ProfilePage() {
  const { user, role, organization, refreshProfile } = useAuth();
  const toast = useToast();

  const [form, setForm] = useState({
    full_name: user?.full_name || "",
    job_title: user?.job_title || "",
    phone: user?.phone || "",
  });
  const [saving, setSaving] = useState(false);

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.put("/auth/me", form);
      await refreshProfile();
      toast.success("Profile Updated");
    } catch (err) {
      toast.error("Update failed", extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">User Profile</h1>
        <p className="mt-1 text-sm text-slate-500">
          Manage your account details and organizational identity.
        </p>
      </div>

      <form onSubmit={handleSave} className="enterprise-card space-y-4 p-6">
        <div className="flex items-center gap-3 border-b border-slate-100 pb-4">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-gradient-to-br from-blue-600 to-violet-600 text-lg font-bold text-white">
            {user?.full_name?.charAt(0)?.toUpperCase() || <User />}
          </div>
          <div>
            <p className="text-sm font-bold text-slate-900">{user?.email}</p>
            <p className="text-xs text-slate-500">
              {organization?.name} · {ROLE_LABELS[role] || role}
            </p>
          </div>
        </div>

        <div>
          <label className="mb-1.5 block text-xs font-semibold text-slate-700">Full Name</label>
          <input
            required
            value={form.full_name}
            onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            className="enterprise-input"
          />
        </div>
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-slate-700">Job Title</label>
          <input
            value={form.job_title}
            onChange={(e) => setForm({ ...form, job_title: e.target.value })}
            className="enterprise-input"
          />
        </div>
        <div>
          <label className="mb-1.5 block text-xs font-semibold text-slate-700">Phone</label>
          <input
            value={form.phone}
            onChange={(e) => setForm({ ...form, phone: e.target.value })}
            className="enterprise-input"
          />
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="enterprise-btn-primary">
            {saving ? "Saving..." : "Save Profile"}
          </button>
        </div>
      </form>
    </div>
  );
}
