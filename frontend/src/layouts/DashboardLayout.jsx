import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Bell,
  Briefcase,
  Building2,
  Calendar,
  CheckCheck,
  CheckSquare,
  ChevronDown,
  Command,
  DollarSign,
  FileBarChart2,
  Layers,
  LayoutDashboard,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Plus,
  Search,
  Settings,
  User as UserIcon,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import Footer from "../components/ui/Footer";
import ThemeToggle from "../components/ui/ThemeToggle";
import api from "../services/api";
import { ROLE_LABELS } from "../utils/format";

export default function DashboardLayout() {
  const { user, role, organization, organizations, canManageEvents, isOrgAdmin, logout, switchOrganization } =
    useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [profileOpen, setProfileOpen] = useState(false);

  const notifRef = useRef(null);
  const profileRef = useRef(null);

  const fetchNotifications = useCallback(async () => {
    try {
      const { data } = await api.get("/notifications");
      setNotifications(data.notifications || []);
      setUnreadCount(data.unread_count || 0);
    } catch {
      // Non-blocking
    }
  }, []);

  useEffect(() => {
    fetchNotifications();
    const timer = setInterval(fetchNotifications, 45000);
    return () => clearInterval(timer);
  }, [fetchNotifications, organization?.id]);

  useEffect(() => {
    function handleOutside(e) {
      if (notifRef.current && !notifRef.current.contains(e.target)) setNotifOpen(false);
      if (profileRef.current && !profileRef.current.contains(e.target)) setProfileOpen(false);
    }
    document.addEventListener("mousedown", handleOutside);
    return () => document.removeEventListener("mousedown", handleOutside);
  }, []);

  const markAsRead = async (id, link) => {
    try {
      await api.put(`/notifications/${id}/read`);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
      setUnreadCount((c) => Math.max(0, c - 1));
    } catch {
      // ignore
    }
    setNotifOpen(false);
    if (link) navigate(link);
  };

  const markAllRead = async () => {
    try {
      await api.put("/notifications/read-all");
      setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })));
      setUnreadCount(0);
    } catch {
      // ignore
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) return;
    navigate(`/events?q=${encodeURIComponent(searchQuery.trim())}`);
  };

  const isVolunteer = role === "volunteer";

  const navGroups = [
    {
      label: "Workspace",
      items: [
        { to: "/dashboard", label: "Overview", icon: LayoutDashboard, show: !isVolunteer },
        { to: "/events", label: "Events", icon: Calendar, show: !isVolunteer },
        { to: "/events/new", label: "AI Event Wizard", icon: Plus, show: canManageEvents },
      ],
    },
    {
      label: "Execution & Crew",
      items: [
        { to: "/my-tasks", label: "My Tasks", icon: CheckSquare, show: !isVolunteer },
        { to: "/marketplace", label: "Volunteer Marketplace", icon: Briefcase, show: true },
        { to: "/my-shifts", label: "My Shifts & Stipends", icon: DollarSign, show: true },
        { to: "/analytics", label: "Reports & Audit", icon: FileBarChart2, show: !isVolunteer },
      ],
    },
    {
      label: "Administration",
      items: [
        { to: "/organization", label: "Organization", icon: Settings, show: isOrgAdmin || canManageEvents },
        { to: "/profile", label: "Profile", icon: UserIcon, show: true },
      ],
    },
  ];

  const pathSegments = location.pathname.split("/").filter(Boolean);
  const breadcrumbs = pathSegments.map((seg, idx) => {
    const href = "/" + pathSegments.slice(0, idx + 1).join("/");
    const labelMap = {
      dashboard: "Overview",
      events: "Events",
      new: "AI Event Wizard",
      "my-tasks": "My Tasks",
      marketplace: "Volunteer Marketplace",
      "my-shifts": "My Shifts & Stipends",
      analytics: "Reports & Audit",
      organization: "Organization",
      profile: "Profile",
    };
    const label = labelMap[seg] || (/^\d+$/.test(seg) ? `Event #${seg}` : seg);
    return { href, label };
  });

  const SidebarContent = (
    <div className="flex h-full flex-col bg-navy-950 text-slate-400">
      {/* Brand Header */}
      <div className="flex h-14 items-center justify-between border-b border-white/[0.07] px-3.5">
        <Link to="/dashboard" className="flex items-center gap-2.5 overflow-hidden">
          <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-md bg-blue-600 text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.25)]">
            <Layers className="h-4 w-4" />
          </div>
          {!collapsed && (
            <div className="min-w-0">
              <p className="truncate text-[13px] font-semibold tracking-tight text-white">
                Agent Trio
              </p>
            </div>
          )}
        </Link>
        <button
          onClick={() => setCollapsed((c) => !c)}
          className="hidden rounded-md p-1 text-slate-500 transition hover:bg-white/[0.06] hover:text-slate-200 lg:inline-flex"
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {collapsed ? <PanelLeftOpen className="h-4 w-4" /> : <PanelLeftClose className="h-4 w-4" />}
        </button>
        <button
          onClick={() => setMobileOpen(false)}
          className="rounded-md p-1 text-slate-400 hover:bg-white/[0.06] hover:text-white lg:hidden"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Organization Pill */}
      {!collapsed && organization && (
        <div className="mx-3 mt-3 rounded-lg border border-white/[0.08] bg-white/[0.03] px-3 py-2.5">
          <div className="flex items-center gap-2 text-xs font-medium text-slate-200">
            <Building2 className="h-3.5 w-3.5 shrink-0 text-blue-400" />
            <span className="truncate">{organization.name}</span>
          </div>
          <p className="mt-1 pl-5 text-[11px] font-medium text-slate-400">
            {ROLE_LABELS[role] || role}
          </p>
        </div>
      )}

      {/* Navigation Groups */}
      <nav className="mt-4 flex-1 space-y-5 overflow-y-auto px-2.5">
        {navGroups.map((group) => {
          const visible = group.items.filter((i) => i.show);
          if (visible.length === 0) return null;
          return (
            <div key={group.label}>
              {!collapsed && (
                <p className="mb-1.5 px-2.5 text-[10px] font-semibold uppercase tracking-[0.08em] text-slate-500">
                  {group.label}
                </p>
              )}
              <div className="space-y-0.5">
                {visible.map((item) => {
                  const Icon = item.icon;
                  return (
                    <NavLink
                      key={item.to}
                      to={item.to}
                      end={item.to === "/events"}
                      onClick={() => setMobileOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 rounded-md px-2.5 py-2 text-[13px] font-medium transition ${
                          isActive
                            ? "bg-white/[0.09] text-white shadow-[inset_0_1px_0_rgba(255,255,255,0.06)]"
                            : "text-slate-400 hover:bg-white/[0.04] hover:text-slate-200"
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0 opacity-85" />
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </NavLink>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      {/* Live Trio Engine Status */}
      {!collapsed && (
        <div className="border-t border-white/[0.07] p-3.5">
          <div className="flex items-center gap-2 text-[11px] font-medium text-slate-300">
            <span className="relative flex h-2 w-2">
              <span className="absolute inline-flex h-full w-full animate-ping rounded-full bg-emerald-400 opacity-75" />
              <span className="relative inline-flex h-2 w-2 rounded-full bg-emerald-500" />
            </span>
            <span>3-Agent Pipeline Active</span>
          </div>
          <p className="mt-1 text-[11px] text-slate-500">
            Mastermind · Workhorse · Critic
          </p>
        </div>
      )}
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F7F8FA]">
      <aside
        className={`hidden shrink-0 border-r border-slate-800/40 transition-all duration-200 lg:block ${
          collapsed ? "w-16" : "w-60"
        }`}
      >
        <div className="sticky top-0 h-screen">{SidebarContent}</div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            onClick={() => setMobileOpen(false)}
            className="fixed inset-0 bg-navy-950/70 backdrop-blur-xs"
          />
          <div className="relative z-10 w-60">{SidebarContent}</div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between gap-4 border-b border-slate-200/80 bg-white/85 px-4 backdrop-blur-md sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="rounded-md p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <nav className="hidden items-center gap-1.5 text-[13px] sm:flex">
              {breadcrumbs.map((bc, idx) => (
                <React.Fragment key={bc.href}>
                  {idx > 0 && <span className="text-slate-300">/</span>}
                  <Link
                    to={bc.href}
                    className={
                      idx === breadcrumbs.length - 1
                        ? "font-semibold text-slate-900"
                        : "text-slate-500 hover:text-slate-800"
                    }
                  >
                    {bc.label}
                  </Link>
                </React.Fragment>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-2.5">
            <form onSubmit={handleSearch} className="relative hidden md:block">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search events..."
                className="w-56 rounded-lg border border-slate-200/90 bg-slate-50/70 py-1.5 pl-8 pr-10 text-xs text-slate-800 placeholder-slate-400 transition focus:w-64 focus:border-blue-600 focus:bg-white focus:outline-none"
              />
              <span className="pointer-events-none absolute right-2 top-1/2 -translate-y-1/2 rounded border border-slate-200 bg-white px-1 py-0.5 font-mono text-[10px] text-slate-400">
                <Command className="inline h-2.5 w-2.5" />K
              </span>
            </form>

            {/* Theme Switcher */}
            <ThemeToggle />

            {/* Notifications */}
            <div className="relative" ref={notifRef}>
              <button
                onClick={() => setNotifOpen((o) => !o)}
                className="relative rounded-lg border border-slate-200/90 bg-white p-1.5 text-slate-600 transition hover:bg-slate-50"
                aria-label="Notifications"
              >
                <Bell className="h-4 w-4" />
                {unreadCount > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-blue-600 px-1 font-mono text-[10px] font-semibold text-white">
                    {unreadCount > 9 ? "9+" : unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 rounded-xl border border-slate-200 bg-white shadow-elevated sm:w-96">
                  <div className="flex items-center justify-between border-b border-slate-100 px-4 py-2.5">
                    <span className="text-xs font-semibold text-slate-900">Notifications</span>
                    {unreadCount > 0 && (
                      <button
                        onClick={markAllRead}
                        className="inline-flex items-center gap-1 text-[11px] font-medium text-blue-600 hover:text-blue-700"
                      >
                        <CheckCheck className="h-3.5 w-3.5" />
                        Mark all read
                      </button>
                    )}
                  </div>
                  <div className="max-h-80 divide-y divide-slate-100 overflow-y-auto">
                    {notifications.length === 0 ? (
                      <p className="px-4 py-8 text-center text-xs text-slate-500">
                        No unread notifications.
                      </p>
                    ) : (
                      notifications.map((n) => (
                        <button
                          key={n.id}
                          onClick={() => markAsRead(n.id, n.link)}
                          className={`block w-full px-4 py-3 text-left transition hover:bg-slate-50 ${
                            n.is_read ? "opacity-60" : "bg-blue-50/25"
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <p className="truncate text-xs font-semibold text-slate-900">{n.title}</p>
                            {!n.is_read && <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-blue-600" />}
                          </div>
                          <p className="mt-1 line-clamp-2 text-[11px] text-slate-600">{n.message}</p>
                        </button>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* Profile Menu */}
            <div className="relative" ref={profileRef}>
              <button
                onClick={() => setProfileOpen((o) => !o)}
                className="flex items-center gap-2 rounded-lg border border-slate-200/90 bg-white px-2 py-1 text-left transition hover:bg-slate-50"
              >
                <div className="flex h-6 w-6 items-center justify-center rounded-md bg-slate-900 text-[11px] font-semibold text-white">
                  {user?.full_name?.charAt(0)?.toUpperCase() || "U"}
                </div>
                <div className="hidden text-xs sm:block">
                  <p className="font-medium leading-tight text-slate-900">{user?.full_name}</p>
                </div>
                <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
              </button>

              {profileOpen && (
                <div className="absolute right-0 mt-2 w-60 rounded-xl border border-slate-200 bg-white p-1.5 shadow-elevated">
                  <div className="border-b border-slate-100 px-3 py-2">
                    <p className="text-xs font-semibold text-slate-900">{user?.full_name}</p>
                    <p className="truncate text-[11px] text-slate-500">{user?.email}</p>
                    <p className="mt-1 text-[10px] font-medium text-blue-600">
                      {ROLE_LABELS[role] || role}
                    </p>
                  </div>

                  {organizations.length > 1 && (
                    <div className="border-b border-slate-100 py-1">
                      <p className="px-3 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                        Organization
                      </p>
                      {organizations.map((org) => (
                        <button
                          key={org.id}
                          onClick={() => {
                            switchOrganization(org.id);
                            setProfileOpen(false);
                          }}
                          className={`flex w-full items-center justify-between rounded-md px-3 py-1.5 text-xs ${
                            org.id === organization?.id
                              ? "bg-slate-100 font-semibold text-slate-900"
                              : "text-slate-600 hover:bg-slate-50"
                          }`}
                        >
                          <span className="truncate">{org.name}</span>
                        </button>
                      ))}
                    </div>
                  )}

                  <div className="pt-1">
                    <Link
                      to="/profile"
                      onClick={() => setProfileOpen(false)}
                      className="flex items-center gap-2 rounded-md px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      <UserIcon className="h-3.5 w-3.5" />
                      Profile Settings
                    </Link>
                    <button
                      onClick={async () => {
                        setProfileOpen(false);
                        await logout();
                        navigate("/login");
                      }}
                      className="flex w-full items-center gap-2 rounded-md px-3 py-1.5 text-xs font-medium text-rose-600 hover:bg-rose-50"
                    >
                      <LogOut className="h-3.5 w-3.5" />
                      Sign Out
                    </button>
                  </div>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
        <Footer />
      </div>
    </div>
  );
}
