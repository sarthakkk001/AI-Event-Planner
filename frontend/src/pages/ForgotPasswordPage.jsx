import React, { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, CheckCircle2, Mail } from "lucide-react";
import api, { extractErrorMessage } from "../services/api";
import { useToast } from "../context/ToastContext";

export default function ForgotPasswordPage() {
  const toast = useToast();
  const [email, setEmail] = useState("");
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post("/auth/forgot-password", { email });
      setSubmitted(true);
    } catch (err) {
      toast.error("Request failed", extractErrorMessage(err));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <div className="w-full max-w-md enterprise-card p-7">
        {submitted ? (
          <div className="text-center">
            <CheckCircle2 className="mx-auto h-10 w-10 text-emerald-500" />
            <h2 className="mt-3 text-lg font-bold text-slate-900">Check your email</h2>
            <p className="mt-1.5 text-sm text-slate-600">
              If an account exists for <span className="font-medium">{email}</span>, a password
              reset token has been generated.
            </p>
            <Link to="/login" className="enterprise-btn-primary mt-6 w-full">
              Return to Sign In
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <Link
              to="/login"
              className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-700"
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              Back to Sign In
            </Link>
            <div>
              <h1 className="text-xl font-bold text-slate-900">Reset Password</h1>
              <p className="mt-1 text-xs text-slate-500">
                Enter your registered work email to initiate password recovery.
              </p>
            </div>
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Email</label>
              <div className="relative">
                <Mail className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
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
            <button type="submit" disabled={loading} className="enterprise-btn-primary w-full">
              {loading ? "Sending..." : "Send Reset Instructions"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
