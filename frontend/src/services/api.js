import axios from "axios";

const API_BASE_URL =
  (import.meta.env.VITE_API_BASE_URL || "").replace(/\/+$/, "") || "/api";

// Keep JWT in sessionStorage (in-memory fallback) rather than storing application data in localStorage
let inMemoryToken = sessionStorage.getItem("agent_trio_token") || null;
let activeOrgId = sessionStorage.getItem("agent_trio_org_id") || null;

export function setAuthSession(token, orgId) {
  inMemoryToken = token || null;
  if (token) {
    sessionStorage.setItem("agent_trio_token", token);
  } else {
    sessionStorage.removeItem("agent_trio_token");
  }
  if (orgId !== undefined) {
    activeOrgId = orgId ? String(orgId) : null;
    if (orgId) {
      sessionStorage.setItem("agent_trio_org_id", String(orgId));
    } else {
      sessionStorage.removeItem("agent_trio_org_id");
    }
  }
}

export function getAuthToken() {
  return inMemoryToken;
}

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
  headers: {
    "Content-Type": "application/json",
  },
});

api.interceptors.request.use((config) => {
  if (inMemoryToken) {
    config.headers.Authorization = `Bearer ${inMemoryToken}`;
  }
  if (activeOrgId) {
    config.headers["X-Organization-Id"] = activeOrgId;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401 && !error.config?.url?.includes("/auth/login")) {
      setAuthSession(null, null);
      if (window.location.pathname !== "/login" && window.location.pathname !== "/register") {
        window.location.href = "/login";
      }
    }
    return Promise.reject(error);
  }
);

export function extractErrorMessage(err, fallback = "An unexpected error occurred") {
  const data = err?.response?.data;
  if (!data) return err?.message || fallback;
  if (Array.isArray(data.details) && data.details.length > 0) {
    return `${data.error || "Validation error"}: ${data.details
      .map((d) => `${d.field} ${d.message}`)
      .join(", ")}`;
  }
  return data.error || data.message || fallback;
}

export default api;
