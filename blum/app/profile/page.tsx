"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { AuthGate } from "@/components/AuthGate";
import { api, ApiError, ConsentRecord, CustomerProfile } from "@/lib/api";
import { useAuth } from "@/providers/AuthProvider";

const MANDATORY_CONSENTS = [
  {
    type: "terms_of_service",
    version: "1.0",
    title: "Terms of Service",
    summary:
      "Governs your ArthaQuant account, subscription usage, and proprietary algorithm IP protections.",
  },
  {
    type: "risk_disclosure",
    version: "1.0",
    title: "SEBI / Algorithmic Trading Risk Disclosure",
    summary:
      "Market investments carry risk. Historical backtests do not guarantee future performance.",
  },
  {
    type: "execution_authorization",
    version: "1.0",
    title: "Automated Execution Authorization",
    summary:
      "Explicitly authorizes ArthaQuant to route risk-checked buy/sell orders to your verified DhanHQ account.",
  },
];

export default function ProfilePage() {
  const { user, loading: authLoading, isAuthenticated } = useAuth();
  const [profile, setProfile] = useState<CustomerProfile | null>(null);
  const [consents, setConsents] = useState<ConsentRecord[]>([]);
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const loadCustomerData = useCallback(async () => {
    const [prof, cons] = await Promise.all([
      api.getProfile(),
      api.listConsents(),
    ]);
    setProfile(prof);
    setFullName(prof.full_name);
    setPhone(prof.phone || "");
    setConsents(cons);
  }, []);

  useEffect(() => {
    if (authLoading || !isAuthenticated) {
      return;
    }

    let cancelled = false;
    async function init() {
      try {
        const [prof, cons] = await Promise.all([
          api.getProfile(),
          api.listConsents(),
        ]);
        if (!cancelled) {
          setProfile(prof);
          setFullName(prof.full_name);
          setPhone(prof.phone || "");
          setConsents(cons);
        }
      } catch {
        // Handled by global auth or form error state
      }
    }

    void init();
    return () => {
      cancelled = true;
    };
  }, [authLoading, isAuthenticated]);

  async function handleSaveProfile(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    setErr(null);
    try {
      const updated = await api.updateProfile({
        full_name: fullName,
        phone: phone || undefined,
      });
      setProfile(updated);
      setMsg("Customer profile updated.");
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to update profile");
    } finally {
      setBusy(false);
    }
  }

  async function handleAcceptConsent(consentType: string, version: string) {
    setBusy(true);
    setMsg(null);
    setErr(null);
    try {
      await api.acceptConsent({ consent_type: consentType, version });
      setMsg(`Consent '${consentType}' (v${version}) recorded.`);
      await loadCustomerData();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to record consent");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <header>
          <h1 className="font-headline text-headline-md text-light-on-surface">
            Profile, KYC &amp; Regulatory Consents
          </h1>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Manage customer details required for ArthaQuant &amp; DhanHQ and review mandatory consents.
          </p>
        </header>

        <AuthGate message="Sign in to manage your profile and consents">
          <>
            {err && (
              <div className="p-3.5 rounded bg-light-error-container text-light-on-error-container font-body text-body-sm">
                {err}
              </div>
            )}
            {msg && (
              <div className="p-3.5 rounded bg-success-container text-on-success-container font-body text-body-sm">
                {msg}
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start">
              <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-4">
                <h2 className="font-title text-title-lg text-light-on-surface">
                  Customer Information
                </h2>
                <div className="flex flex-wrap gap-2">
                  <span className="px-2.5 py-1 rounded-full bg-light-surface-container-low font-mono text-mono-sm">
                    Email: {user?.email || "—"} (
                    {user?.is_verified ? "Verified" : "Unverified"})
                  </span>
                  <span className="px-2.5 py-1 rounded-full bg-light-surface-container-low font-mono text-mono-sm">
                    KYC: {profile?.kyc_status || "not_started"}
                  </span>
                </div>

                <form onSubmit={handleSaveProfile} className="flex flex-col gap-4">
                  <label className="flex flex-col gap-1.5">
                    <span className="font-label text-label-md">Full Name</span>
                    <input
                      required
                      value={fullName}
                      onChange={(e) => setFullName(e.target.value)}
                      className="px-3.5 py-2.5 rounded border border-light-outline-variant font-body text-body-md"
                    />
                  </label>
                  <label className="flex flex-col gap-1.5">
                    <span className="font-label text-label-md">Phone (+91)</span>
                    <input
                      value={phone}
                      onChange={(e) => setPhone(e.target.value)}
                      className="px-3.5 py-2.5 rounded border border-light-outline-variant font-mono text-mono-md"
                    />
                  </label>
                  <button
                    type="submit"
                    disabled={busy}
                    className="py-2.5 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-lg disabled:opacity-50"
                  >
                    Save Profile
                  </button>
                </form>
              </section>

              <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-4">
                <h2 className="font-title text-title-lg text-light-on-surface">
                  Mandatory Consents &amp; Disclosures
                </h2>
                <div className="flex flex-col gap-3">
                  {MANDATORY_CONSENTS.map((item) => {
                    const accepted = consents.find(
                      (c) => c.consent_type === item.type
                    );
                    return (
                      <div
                        key={item.type}
                        className="p-4 rounded border border-light-outline-variant bg-light-surface-container-low flex flex-col gap-2"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-title text-title-md text-light-on-surface">
                            {item.title} (v{item.version})
                          </span>
                          {accepted ? (
                            <span className="px-2.5 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-sm">
                              Accepted ✓
                            </span>
                          ) : (
                            <span className="px-2.5 py-0.5 rounded-full bg-warning-container text-on-warning-container font-label text-label-sm">
                              Required
                            </span>
                          )}
                        </div>
                        <p className="font-body text-body-sm text-light-on-surface-variant">
                          {item.summary}
                        </p>
                        {!accepted && (
                          <button
                            type="button"
                            disabled={busy}
                            onClick={() =>
                              void handleAcceptConsent(item.type, item.version)
                            }
                            className="self-start mt-1 px-4 py-1.5 rounded bg-light-primary text-light-on-primary font-label text-label-md disabled:opacity-50"
                          >
                            Review &amp; Accept Consent
                          </button>
                        )}
                      </div>
                    );
                  })}
                </div>
              </section>
            </div>
          </>
        </AuthGate>
      </div>
    </AppShell>
  );
}
