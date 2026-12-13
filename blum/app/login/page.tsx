"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/providers/AuthProvider";

export default function LoginPage() {
  const router = useRouter();
  const { isAuthenticated, loading: authLoading, loginWithCredentials } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [verifyToken, setVerifyToken] = useState("");
  const [pendingVerify, setPendingVerify] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!authLoading && isAuthenticated) {
      router.replace("/algorithms");
    }
  }, [authLoading, isAuthenticated, router]);

  if (!authLoading && isAuthenticated) {
    return (
      <AppShell>
        <div className="max-w-md mx-auto bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-8 text-center font-body text-body-md text-light-on-surface-variant">
          You are already signed in. Redirecting to Algorithms...
        </div>
      </AppShell>
    );
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setBusy(true);
    try {
      if (mode === "register") {
        const res = await api.register({
          email,
          password,
          full_name: fullName,
          phone: phone || undefined,
        });
        if (res.verification_token) {
          setVerifyToken(res.verification_token);
        }
        setPendingVerify(true);
        setMessage("Account created. Verify your email below, then sign in.");
      } else {
        await loginWithCredentials(email, password);
        router.push("/algorithms");
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Authentication failed");
    } finally {
      setBusy(false);
    }
  }

  async function handleVerifyEmail() {
    setError(null);
    setBusy(true);
    try {
      await api.verifyEmail(verifyToken);
      setPendingVerify(false);
      setMode("login");
      setMessage("Email verified successfully. You can now sign in.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Verification failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppShell>
      <div className="max-w-md mx-auto bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 sm:p-8 flex flex-col gap-6">
        <header className="flex flex-col gap-1.5">
          <h1 className="font-headline text-headline-md text-light-on-surface">
            {mode === "login" ? "Sign in to ArthaQuant" : "Create your customer account"}
          </h1>
          <p className="font-body text-body-sm text-light-on-surface-variant">
            Explore proprietary NSE/BSE algorithms, review backtests, and connect DhanHQ.
          </p>
        </header>

        <div className="grid grid-cols-2 p-1 rounded bg-light-surface-container-low border border-light-outline-variant">
          <button
            type="button"
            onClick={() => setMode("login")}
            className={`py-2 rounded-sm font-label text-label-md transition-colors ${
              mode === "login"
                ? "bg-light-primary text-light-on-primary"
                : "text-light-on-surface-variant"
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => setMode("register")}
            className={`py-2 rounded-sm font-label text-label-md transition-colors ${
              mode === "register"
                ? "bg-light-primary text-light-on-primary"
                : "text-light-on-surface-variant"
            }`}
          >
            Create Account
          </button>
        </div>

        {error && (
          <div className="p-3 rounded bg-light-error-container text-light-on-error-container font-body text-body-sm">
            {error}
          </div>
        )}
        {message && (
          <div className="p-3 rounded bg-success-container text-on-success-container font-body text-body-sm">
            {message}
          </div>
        )}

        <form onSubmit={handleSubmit} className="flex flex-col gap-4">
          {mode === "register" && (
            <>
              <label className="flex flex-col gap-1.5">
                <span className="font-label text-label-md text-light-on-surface">Full Name</span>
                <input
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Aarav Mehta"
                  className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
                />
              </label>
              <label className="flex flex-col gap-1.5">
                <span className="font-label text-label-md text-light-on-surface">
                  Phone (+91)
                </span>
                <input
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+919876543210"
                  className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-mono text-mono-md"
                />
              </label>
            </>
          )}

          <label className="flex flex-col gap-1.5">
            <span className="font-label text-label-md text-light-on-surface">Email</span>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
              className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
            />
          </label>

          <label className="flex flex-col gap-1.5">
            <span className="font-label text-label-md text-light-on-surface">Password</span>
            <input
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 8 characters"
              className="px-3.5 py-2.5 rounded border border-light-outline-variant bg-light-surface-container-lowest font-body text-body-md"
            />
          </label>

          <button
            type="submit"
            disabled={busy}
            className="mt-2 py-2.5 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container disabled:opacity-50"
          >
            {busy ? "Please wait..." : mode === "login" ? "Sign In" : "Register Account"}
          </button>
        </form>

        {pendingVerify && (
          <div className="pt-4 border-t border-light-outline-variant flex flex-col gap-3">
            <p className="font-label text-label-md text-light-on-surface">
              Email Verification Required
            </p>
            <input
              value={verifyToken}
              onChange={(e) => setVerifyToken(e.target.value)}
              placeholder="Paste verification token"
              className="px-3 py-2 rounded border border-light-outline-variant font-mono text-mono-sm"
            />
            <button
              type="button"
              disabled={busy || !verifyToken}
              onClick={handleVerifyEmail}
              className="py-2 px-4 rounded bg-light-secondary text-light-on-secondary font-label text-label-md disabled:opacity-50"
            >
              Verify Email Now
            </button>
          </div>
        )}
      </div>
    </AppShell>
  );
}
