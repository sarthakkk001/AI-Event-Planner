import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { ThemeProvider } from "./context/ThemeContext";
import { ToastProvider } from "./context/ToastContext";
import DashboardLayout from "./layouts/DashboardLayout";
import LoginPage from "./pages/LoginPage";
import RegisterPage from "./pages/RegisterPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import DashboardPage from "./pages/DashboardPage";
import EventsListPage from "./pages/EventsListPage";
import EventWizardPage from "./pages/EventWizardPage";
import EventDetailPage from "./pages/EventDetailPage";
import MyTasksPage from "./pages/MyTasksPage";
import AnalyticsReportsPage from "./pages/AnalyticsReportsPage";
import OrganizationSettingsPage from "./pages/OrganizationSettingsPage";
import ProfilePage from "./pages/ProfilePage";
import VolunteerMarketplacePage from "./pages/VolunteerMarketplacePage";
import MyShiftsPage from "./pages/MyShiftsPage";

function ProtectedRoute({ children }) {
  const { isAuthenticated, loading } = useAuth();
  if (loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
        Verifying organizational session...
      </div>
    );
  }
  return isAuthenticated ? children : <Navigate to="/login" replace />;
}

function PublicOnlyRoute({ children }) {
  const { isAuthenticated, loading, role } = useAuth();
  if (loading) return null;
  if (!isAuthenticated) return children;
  return <Navigate to={role === "volunteer" ? "/marketplace" : "/dashboard"} replace />;
}

function RoleHomeRedirect() {
  const { role } = useAuth();
  return <Navigate to={role === "volunteer" ? "/marketplace" : "/dashboard"} replace />;
}

export default function App() {
  return (
    <ThemeProvider>
      <ToastProvider>
        <AuthProvider>
        <BrowserRouter>
          <Routes>
            <Route
              path="/login"
              element={
                <PublicOnlyRoute>
                  <LoginPage />
                </PublicOnlyRoute>
              }
            />
            <Route
              path="/register"
              element={
                <PublicOnlyRoute>
                  <RegisterPage />
                </PublicOnlyRoute>
              }
            />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />

            <Route
              path="/"
              element={
                <ProtectedRoute>
                  <DashboardLayout />
                </ProtectedRoute>
              }
            >
              <Route index element={<RoleHomeRedirect />} />
              <Route path="dashboard" element={<DashboardPage />} />
              <Route path="events" element={<EventsListPage />} />
              <Route path="events/new" element={<EventWizardPage />} />
              <Route path="events/:id" element={<EventDetailPage />} />
              <Route path="my-tasks" element={<MyTasksPage />} />
              <Route path="marketplace" element={<VolunteerMarketplacePage />} />
              <Route path="my-shifts" element={<MyShiftsPage />} />
              <Route path="analytics" element={<AnalyticsReportsPage />} />
              <Route path="organization" element={<OrganizationSettingsPage />} />
              <Route path="profile" element={<ProfilePage />} />
            </Route>

            <Route path="*" element={<RoleHomeRedirect />} />
          </Routes>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
    </ThemeProvider>
  );
}
