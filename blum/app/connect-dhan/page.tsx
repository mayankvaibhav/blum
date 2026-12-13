"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { AuthGate } from "@/components/AuthGate";
import { api, ApiError, ConsentRecord } from "@/lib/api";
import { useAuth } from "@/providers/AuthProvider";

export default function ConnectDhanPage() {
  const router = useRouter();
  const {
    user,
    brokers,
    brokerError,
    loading: authLoading,
    isAuthenticated,
    refreshAuth,
  } = useAuth();
  const [consents, setConsents] = useState<ConsentRecord[]>([]);
  const [clientId, setClientId] = useState("");
  const [accessToken, setAccessToken] = useState("");
  const [confirmLiveCheck, setConfirmLiveCheck] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [selectedAlgoName, setSelectedAlgoName] = useState<string | null>(null);
  const processedTokenIdRef = useRef<string | null>(null);
  const isMountedRef = useRef(true);
  const routerRef = useRef(router);
  useEffect(() => {
    routerRef.current = router;
  }, [router]);
  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  const loadConsents = useCallback(async () => {
    const list = await api.listConsents();
    setConsents(list);
  }, []);

  useEffect(() => {
    if (authLoading || !isAuthenticated) {
      return;
    }

    let cancelled = false;

    async function init() {
      const storedAlgo =
        typeof window !== "undefined"
          ? window.localStorage.getItem("aq_selected_algo_name")
          : null;
      const params =
        typeof window !== "undefined"
          ? new URLSearchParams(window.location.search)
          : null;
      const tokenId = params?.get("tokenId");

      if (!cancelled) {
        setSelectedAlgoName(storedAlgo);
      }

      if (tokenId && processedTokenIdRef.current !== tokenId) {
        processedTokenIdRef.current = tokenId;
        setBusy(true);
        setError(null);
        setStatusMsg("Completing DhanHQ login...");
        try {
          await api.completeDhanOAuth(tokenId);
          await refreshAuth();
          if (isMountedRef.current) {
            setStatusMsg("DhanHQ account connected and verified via OAuth login.");
            routerRef.current.replace("/connect-dhan");
          }
        } catch (err) {
          if (isMountedRef.current) {
            setStatusMsg(null);
            setError(
              err instanceof ApiError && err.status >= 400
                ? "DhanHQ authorization could not be completed (session expired or already used). Please try logging in again."
                : "Failed to complete DhanHQ login. Please try again."
            );
            routerRef.current.replace("/connect-dhan");
          }
        } finally {
          if (isMountedRef.current) {
            setBusy(false);
          }
        }
      }

      try {
        const list = await api.listConsents();
        if (!cancelled) {
          setConsents(list);
        }
      } catch {
        // Non-fatal consent fetch failure
      }
    }

    void init();
    return () => {
      cancelled = true;
    };
  }, [authLoading, isAuthenticated, refreshAuth]);

  const primaryAccount = brokers[0] || null;
  const hasExecConsent = consents.some(
    (c) => c.consent_type === "execution_authorization"
  );
  const isBrokerVerified = primaryAccount?.connection_status === "verified";
  const canEnableLive = Boolean(
    user?.is_verified && hasExecConsent && isBrokerVerified && confirmLiveCheck
  );

  async function handleOAuthStart(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setStatusMsg(null);
    setBusy(true);
    try {
      const res = await api.startDhanOAuth(clientId.trim());
      window.location.href = res.login_url;
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to start DhanHQ login"
      );
      setBusy(false);
    }
  }

  async function handleManualConnect(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setStatusMsg(null);
    setBusy(true);
    try {
      await api.connectDhan({ client_id: clientId, access_token: accessToken });
      setClientId("");
      setAccessToken("");
      setStatusMsg("DhanHQ account connected. Next, verify the connection.");
      await Promise.all([refreshAuth(), loadConsents()]);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Failed to connect DhanHQ"
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleVerify(accountId: string) {
    setError(null);
    setStatusMsg(null);
    setBusy(true);
    try {
      const res = await api.verifyBrokerAccount(accountId);
      setStatusMsg(
        res.connected
          ? "DhanHQ connection verified successfully."
          : "Verification failed. Please reconnect via DhanHQ login."
      );
      await refreshAuth();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Verification error");
    } finally {
      setBusy(false);
    }
  }

  async function handleAuthorizeLive(accountId: string, enable: boolean) {
    setError(null);
    setStatusMsg(null);
    setBusy(true);
    try {
      await api.authorizeLive(accountId, enable);
      setStatusMsg(
        enable
          ? "Live automated execution is now authorized for your DhanHQ account."
          : "Live execution disabled."
      );
      await refreshAuth();
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Authorization update failed"
      );
    } finally {
      setBusy(false);
    }
  }

  async function handleDisconnect(accountId: string) {
    setError(null);
    setStatusMsg(null);
    setBusy(true);
    try {
      await api.disconnectBrokerAccount(accountId);
      setStatusMsg("DhanHQ account disconnected and credentials removed.");
      await refreshAuth();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Disconnect failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <header className="flex flex-col gap-2">
          <h1 className="font-headline text-headline-md text-light-on-surface">
            Connect DhanHQ &amp; Execution Authorization Gate
          </h1>
          <p className="font-body text-body-md text-light-on-surface-variant">
            Sign in with your DhanHQ account and explicitly review all readiness checks before enabling automated buy/sell orders.
          </p>
        </header>

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          {[
            { label: "1. Account & Profile", done: Boolean(user?.is_verified) },
            {
              label: `2. Algorithm${selectedAlgoName ? ` (${selectedAlgoName})` : ""}`,
              done: Boolean(selectedAlgoName),
            },
            { label: "3. Connect & Verify DhanHQ", done: isBrokerVerified },
            {
              label: "4. Authorize Live Trading",
              done: Boolean(primaryAccount?.is_live_authorized),
            },
          ].map((step) => (
            <div
              key={step.label}
              className={`p-3 rounded border font-label text-label-md flex items-center justify-between gap-2 ${
                step.done
                  ? "bg-success-container/60 border-success/30 text-on-success-container"
                  : "bg-light-surface-container-lowest border-light-outline-variant text-light-on-surface-variant"
              }`}
            >
              <span className="truncate">{step.label}</span>
              <span>{step.done ? "✓" : "○"}</span>
            </div>
          ))}
        </div>

        <AuthGate message="Sign in to connect your DhanHQ account">
          <>
            {brokerError && (
              <div className="p-3.5 rounded bg-warning-container text-on-warning-container font-body text-body-sm">
                Broker status notice: {brokerError}
              </div>
            )}
            {error && (
              <div className="p-3.5 rounded bg-light-error-container text-light-on-error-container font-body text-body-sm">
                {error}
              </div>
            )}
            {statusMsg && (
              <div className="p-3.5 rounded bg-success-container text-on-success-container font-body text-body-sm">
                {statusMsg}
              </div>
            )}

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 items-start">
              <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-5">
                <h2 className="font-title text-title-lg text-light-on-surface">
                  Connect Your DhanHQ Broker Account
                </h2>
                <div className="p-3 rounded bg-light-surface-container-low border border-light-outline-variant font-body text-body-sm text-light-on-surface-variant">
                  You will be redirected to DhanHQ&apos;s official login page to authorize with your normal Dhan password &amp; 2FA. Tokens are encrypted at rest and never exposed.
                </div>

                {primaryAccount ? (
                  <div className="p-4 rounded border border-light-outline-variant bg-light-surface-container-low flex flex-col gap-4">
                    <div className="flex items-center justify-between">
                      <div>
                        <div className="font-label text-label-sm text-light-on-surface-variant">
                          Connected Broker
                        </div>
                        <div className="font-mono text-mono-md text-light-on-surface">
                          DhanHQ ({primaryAccount.client_id_masked})
                        </div>
                      </div>
                      <span
                        className={`px-2.5 py-1 rounded-full font-label text-label-sm uppercase ${
                          isBrokerVerified
                            ? "bg-success-container text-on-success-container"
                            : "bg-warning-container text-on-warning-container"
                        }`}
                      >
                        {primaryAccount.connection_status}
                      </span>
                    </div>
                    <div className="flex flex-wrap gap-3">
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void handleVerify(primaryAccount.id)}
                        className="px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md hover:bg-light-primary-container disabled:opacity-50"
                      >
                        Verify Connection
                      </button>
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => void handleDisconnect(primaryAccount.id)}
                        className="px-4 py-2 rounded border border-light-error text-light-error font-label text-label-md hover:bg-light-error-container/40 disabled:opacity-50"
                      >
                        Disconnect
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="flex flex-col gap-5">
                    <form onSubmit={handleOAuthStart} className="flex flex-col gap-4">
                      <label className="flex flex-col gap-1.5">
                        <span className="font-label text-label-md text-light-on-surface">
                          Your Dhan Client ID
                        </span>
                        <input
                          required
                          value={clientId}
                          onChange={(e) => setClientId(e.target.value)}
                          placeholder="e.g. 1100998877"
                          className="px-3.5 py-2.5 rounded border border-light-outline-variant font-mono text-mono-md"
                        />
                      </label>
                      <button
                        type="submit"
                        disabled={busy}
                        className="py-2.5 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container disabled:opacity-50"
                      >
                        {busy ? "Redirecting to DhanHQ..." : "Login with DhanHQ →"}
                      </button>
                    </form>

                    <details className="pt-3 border-t border-light-outline-variant">
                      <summary className="cursor-pointer font-label text-label-sm text-light-on-surface-variant">
                        Advanced: Connect manually using a Dhan Access Token
                      </summary>
                      <form
                        onSubmit={handleManualConnect}
                        className="mt-3 flex flex-col gap-3"
                      >
                        <input
                          required
                          value={clientId}
                          onChange={(e) => setClientId(e.target.value)}
                          placeholder="Dhan Client ID"
                          className="px-3 py-2 rounded border border-light-outline-variant font-mono text-mono-sm"
                        />
                        <input
                          type="password"
                          required
                          minLength={8}
                          value={accessToken}
                          onChange={(e) => setAccessToken(e.target.value)}
                          placeholder="Dhan Access Token (JWT)"
                          className="px-3 py-2 rounded border border-light-outline-variant font-mono text-mono-sm"
                        />
                        <button
                          type="submit"
                          disabled={busy}
                          className="py-2 px-3 rounded border border-light-outline-variant font-label text-label-md text-light-primary"
                        >
                          Save Manual Token
                        </button>
                      </form>
                    </details>
                  </div>
                )}
              </section>

              <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-5">
                <h2 className="font-title text-title-lg text-light-on-surface">
                  Execution Authorization Decision Gate
                </h2>

                <div className="flex flex-col gap-2.5">
                  <div className="flex items-center justify-between p-3 rounded bg-light-surface-container-low">
                    <span className="font-body text-body-sm">
                      1. Email Address Verified
                    </span>
                    <span
                      className={`font-label text-label-sm ${
                        user?.is_verified ? "text-success" : "text-warning"
                      }`}
                    >
                      {user?.is_verified ? "Verified ✓" : "Pending"}
                    </span>
                  </div>
                  <div className="flex items-center justify-between p-3 rounded bg-light-surface-container-low">
                    <span className="font-body text-body-sm">
                      2. Execution Authorization Consent Accepted
                    </span>
                    {hasExecConsent ? (
                      <span className="font-label text-label-sm text-success">
                        Accepted ✓
                      </span>
                    ) : (
                      <Link
                        href="/profile"
                        className="font-label text-label-sm text-light-tertiary underline"
                      >
                        Accept in Profile →
                      </Link>
                    )}
                  </div>
                  <div className="flex items-center justify-between p-3 rounded bg-light-surface-container-low">
                    <span className="font-body text-body-sm">
                      3. DhanHQ Connection Verified
                    </span>
                    <span
                      className={`font-label text-label-sm ${
                        isBrokerVerified ? "text-success" : "text-warning"
                      }`}
                    >
                      {isBrokerVerified ? "Verified ✓" : "Required"}
                    </span>
                  </div>
                </div>

                <label className="flex items-start gap-2.5 p-3 rounded border border-light-outline-variant cursor-pointer">
                  <input
                    type="checkbox"
                    checked={confirmLiveCheck}
                    onChange={(e) => setConfirmLiveCheck(e.target.checked)}
                    className="mt-1"
                  />
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    I understand automated buy/sell orders will execute in my DhanHQ account subject to ArthaQuant centralized risk limits.
                  </span>
                </label>

                <div className="flex flex-wrap gap-3">
                  {primaryAccount && (
                    <>
                      <button
                        type="button"
                        disabled={busy || !canEnableLive}
                        onClick={() => void handleAuthorizeLive(primaryAccount.id, true)}
                        className="flex-1 py-2.5 px-4 rounded bg-light-secondary text-light-on-secondary font-label text-label-lg disabled:opacity-50"
                      >
                        Enable Live Automated Execution
                      </button>
                      {primaryAccount.is_live_authorized && (
                        <button
                          type="button"
                          disabled={busy}
                          onClick={() => void handleAuthorizeLive(primaryAccount.id, false)}
                          className="py-2.5 px-4 rounded border border-light-outline-variant font-label text-label-md text-light-primary"
                        >
                          Disable Live Execution
                        </button>
                      )}
                    </>
                  )}
                </div>
              </section>
            </div>
          </>
        </AuthGate>
      </div>
    </AppShell>
  );
}
