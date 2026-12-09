import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import api, { getAuthToken, setAuthSession } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [role, setRole] = useState(null);
  const [organization, setOrganization] = useState(null);
  const [organizations, setOrganizations] = useState([]);
  const [loading, setLoading] = useState(true);

  const applyPayload = useCallback((data) => {
    setUser(data.user || null);
    setRole(data.role || null);
    setOrganization(data.organization || null);
    setOrganizations(data.organizations || []);
    if (data.access_token) {
      setAuthSession(data.access_token, data.organization?.id);
    } else if (data.organization?.id) {
      setAuthSession(getAuthToken(), data.organization.id);
    }
  }, []);

  const refreshProfile = useCallback(async () => {
    const token = getAuthToken();
    if (!token) {
      setLoading(false);
      return;
    }
    try {
      const { data } = await api.get("/auth/me");
      applyPayload(data);
    } catch {
      setAuthSession(null, null);
      setUser(null);
      setRole(null);
      setOrganization(null);
      setOrganizations([]);
    } finally {
      setLoading(false);
    }
  }, [applyPayload]);

  useEffect(() => {
    refreshProfile();
  }, [refreshProfile]);

  const login = async (email, password) => {
    const { data } = await api.post("/auth/login", { email, password });
    applyPayload(data);
    return data;
  };

  const register = async (payload) => {
    const { data } = await api.post("/auth/register", payload);
    applyPayload(data);
    return data;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {
      // Ignore network failures during logout
    } finally {
      setAuthSession(null, null);
      setUser(null);
      setRole(null);
      setOrganization(null);
      setOrganizations([]);
    }
  };

  const switchOrganization = async (orgId) => {
    setAuthSession(getAuthToken(), orgId);
    const { data } = await api.get("/auth/me");
    applyPayload(data);
  };

  const canManageEvents = role === "org_admin" || role === "event_manager";
  const isOrgAdmin = role === "org_admin";
  const isViewer = role === "viewer";

  return (
    <AuthContext.Provider
      value={{
        user,
        role,
        organization,
        organizations,
        loading,
        isAuthenticated: Boolean(user),
        canManageEvents,
        isOrgAdmin,
        isViewer,
        login,
        register,
        logout,
        refreshProfile,
        switchOrganization,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
