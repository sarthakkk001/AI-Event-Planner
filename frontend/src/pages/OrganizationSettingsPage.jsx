import React, { useCallback, useEffect, useState } from "react";
import { Building2, Trash2, UserPlus } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useAuth } from "../context/AuthContext";
import { useToast } from "../context/ToastContext";
import { TableSkeleton } from "../components/ui/LoadingSkeleton";
import ConfirmDialog from "../components/ui/ConfirmDialog";
import { ROLE_LABELS } from "../utils/format";

export default function OrganizationSettingsPage() {
  const { organization, isOrgAdmin, refreshProfile } = useAuth();
  const toast = useToast();

  const [orgForm, setOrgForm] = useState({
    name: "",
    industry: "",
    description: "",
    default_currency: "USD",
    timezone: "UTC",
  });
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [savingOrg, setSavingOrg] = useState(false);

  const [inviteForm, setInviteForm] = useState({
    full_name: "",
    email: "",
    role: "team_member",
    job_title: "",
    password: "",
  });
  const [removeTarget, setRemoveTarget] = useState(null);

  const fetchMembers = useCallback(async () => {
    if (!organization?.id) return;
    setLoading(true);
    try {
      const { data } = await api.get(`/organizations/${organization.id}/members`);
      setMembers(data.members || []);
    } catch (err) {
      toast.error("Failed to load team", extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  }, [organization?.id, toast]);

  useEffect(() => {
    if (organization) {
      setOrgForm({
        name: organization.name || "",
        industry: organization.industry || "",
        description: organization.description || "",
        default_currency: organization.default_currency || "USD",
        timezone: organization.timezone || "UTC",
      });
      fetchMembers();
    }
  }, [organization, fetchMembers]);

  const handleSaveOrg = async (e) => {
    e.preventDefault();
    setSavingOrg(true);
    try {
      await api.put(`/organizations/${organization.id}`, orgForm);
      await refreshProfile();
      toast.success("Organization Updated");
    } catch (err) {
      toast.error("Update failed", extractErrorMessage(err));
    } finally {
      setSavingOrg(false);
    }
  };

  const handleInvite = async (e) => {
    e.preventDefault();
    try {
      await api.post(`/organizations/${organization.id}/members`, {
        ...inviteForm,
        password: inviteForm.password || undefined,
      });
      toast.success("Team Member Added", `${inviteForm.email} joined as ${inviteForm.role}.`);
      setInviteForm({ full_name: "", email: "", role: "team_member", job_title: "", password: "" });
      fetchMembers();
    } catch (err) {
      toast.error("Invite failed", extractErrorMessage(err));
    }
  };

  const handleRoleChange = async (memberId, newRole) => {
    try {
      await api.put(`/organizations/${organization.id}/members/${memberId}`, { role: newRole });
      toast.success("Role Updated");
      fetchMembers();
    } catch (err) {
      toast.error("Role update failed", extractErrorMessage(err));
    }
  };

  const handleRemoveMember = async () => {
    if (!removeTarget) return;
    try {
      await api.delete(`/organizations/${organization.id}/members/${removeTarget.id}`);
      toast.success("Member Removed");
      setRemoveTarget(null);
      fetchMembers();
    } catch (err) {
      toast.error("Removal failed", extractErrorMessage(err));
    }
  };

  if (loading) return <TableSkeleton rows={5} />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          Organization &amp; Team Access
        </h1>
        <p className="mt-1 text-sm text-slate-500">
          Manage organizational preferences, currencies, team members, and role-based permissions.
        </p>
      </div>

      {/* Organization Profile */}
      <form onSubmit={handleSaveOrg} className="enterprise-card space-y-4 p-6">
        <div className="flex items-center gap-2">
          <Building2 className="h-4 w-4 text-blue-600" />
          <h2 className="text-sm font-semibold text-slate-900">Organization Profile</h2>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Organization Name</label>
            <input
              disabled={!isOrgAdmin}
              value={orgForm.name}
              onChange={(e) => setOrgForm({ ...orgForm, name: e.target.value })}
              className="enterprise-input"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Industry</label>
            <input
              disabled={!isOrgAdmin}
              value={orgForm.industry}
              onChange={(e) => setOrgForm({ ...orgForm, industry: e.target.value })}
              className="enterprise-input"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Default Currency</label>
            <select
              disabled={!isOrgAdmin}
              value={orgForm.default_currency}
              onChange={(e) => setOrgForm({ ...orgForm, default_currency: e.target.value })}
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
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Timezone</label>
            <input
              disabled={!isOrgAdmin}
              value={orgForm.timezone}
              onChange={(e) => setOrgForm({ ...orgForm, timezone: e.target.value })}
              className="enterprise-input"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Description</label>
            <textarea
              disabled={!isOrgAdmin}
              rows={2}
              value={orgForm.description}
              onChange={(e) => setOrgForm({ ...orgForm, description: e.target.value })}
              className="enterprise-input"
            />
          </div>
        </div>

        {isOrgAdmin && (
          <div className="flex justify-end">
            <button type="submit" disabled={savingOrg} className="enterprise-btn-primary">
              {savingOrg ? "Saving..." : "Save Organization Settings"}
            </button>
          </div>
        )}
      </form>

      {/* Invite Member (Org Admin Only) */}
      {isOrgAdmin && (
        <form onSubmit={handleInvite} className="enterprise-card space-y-4 p-6">
          <div className="flex items-center gap-2">
            <UserPlus className="h-4 w-4 text-violet-600" />
            <h2 className="text-sm font-semibold text-slate-900">Add / Provision Team Member</h2>
          </div>
          <div className="grid grid-cols-1 gap-3 sm:grid-cols-5">
            <input
              required
              value={inviteForm.full_name}
              onChange={(e) => setInviteForm({ ...inviteForm, full_name: e.target.value })}
              placeholder="Full Name"
              className="enterprise-input"
            />
            <input
              required
              type="email"
              value={inviteForm.email}
              onChange={(e) => setInviteForm({ ...inviteForm, email: e.target.value })}
              placeholder="Work Email"
              className="enterprise-input"
            />
            <input
              value={inviteForm.job_title}
              onChange={(e) => setInviteForm({ ...inviteForm, job_title: e.target.value })}
              placeholder="Job Title"
              className="enterprise-input"
            />
            <select
              value={inviteForm.role}
              onChange={(e) => setInviteForm({ ...inviteForm, role: e.target.value })}
              className="enterprise-input"
            >
              <option value="org_admin">Organization Admin</option>
              <option value="event_manager">Event Manager</option>
              <option value="team_member">Team Member</option>
              <option value="viewer">Viewer / Stakeholder</option>
            </select>
            <button type="submit" className="enterprise-btn-primary">
              Add Member
            </button>
          </div>
        </form>
      )}

      {/* Members Directory */}
      <div className="enterprise-card overflow-hidden">
        <div className="border-b border-slate-100 p-5">
          <h2 className="text-sm font-semibold text-slate-900">Team Members ({members.length})</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Member</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Role</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {members.map((m) => (
                <tr key={m.id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-slate-900">{m.user?.full_name}</p>
                    <p className="text-slate-500">{m.user?.email}</p>
                  </td>
                  <td className="px-4 py-3 text-slate-600">{m.user?.job_title || "—"}</td>
                  <td className="px-4 py-3">
                    {isOrgAdmin ? (
                      <select
                        value={m.role}
                        onChange={(e) => handleRoleChange(m.id, e.target.value)}
                        className="rounded border border-slate-200 bg-white px-2.5 py-1 text-xs"
                      >
                        <option value="org_admin">Organization Admin</option>
                        <option value="event_manager">Event Manager</option>
                        <option value="team_member">Team Member</option>
                        <option value="viewer">Viewer / Stakeholder</option>
                      </select>
                    ) : (
                      <span className="font-medium text-slate-700">{ROLE_LABELS[m.role] || m.role}</span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-right">
                    {isOrgAdmin && (
                      <button
                        onClick={() => setRemoveTarget(m)}
                        className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(removeTarget)}
        title="Remove Team Member"
        message={`Remove ${removeTarget?.user?.full_name} from ${organization?.name}?`}
        confirmLabel="Remove"
        danger
        onConfirm={handleRemoveMember}
        onCancel={() => setRemoveTarget(null)}
      />
    </div>
  );
}
