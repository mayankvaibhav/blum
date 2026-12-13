"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { AuthGate } from "@/components/AuthGate";
import { api, ApiError, OrderItem, PositionItem } from "@/lib/api";
import { formatInr } from "@/lib/formatters";
import { useAuth } from "@/providers/AuthProvider";

export default function OrdersPage() {
  const {
    brokers,
    brokerError,
    loading: authLoading,
    isAuthenticated,
    refreshAuth,
  } = useAuth();
  const [orders, setOrders] = useState<OrderItem[]>([]);
  const [positions, setPositions] = useState<PositionItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (authLoading || !isAuthenticated) {
      return;
    }

    let cancelled = false;
    async function loadData() {
      setLoading(true);
      setLoadError(null);
      try {
        const [ordRes, posRes] = await Promise.all([
          api.listOrders(),
          api.listPositions(),
        ]);
        if (!cancelled) {
          setOrders(ordRes.items);
          setPositions(posRes.items);
        }
      } catch (err) {
        if (!cancelled) {
          setLoadError(
            err instanceof ApiError
              ? err.message
              : "Unable to load orders and positions. Please try again."
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void loadData();
    return () => {
      cancelled = true;
    };
  }, [authLoading, isAuthenticated, reloadKey]);

  const primaryBroker = brokers[0];
  const openPositions = positions.filter((p) => p.status === "open");
  const totalRealizedPnl = positions.reduce(
    (sum, p) => sum + Number(p.realized_pnl || 0),
    0
  );

  async function handleEmergencyPause() {
    if (!primaryBroker) return;
    setBusy(true);
    setStatusMsg(null);
    try {
      await api.authorizeLive(primaryBroker.id, false);
      setStatusMsg(
        "Live automated execution paused."
      );
      await refreshAuth();
    } finally {
      setBusy(false);
    }
  }

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5">
          <div className="flex flex-col gap-1">
            <div className="flex items-center gap-2.5">
              <span
                className={`px-2.5 py-0.5 rounded-full font-mono text-mono-sm uppercase ${
                  primaryBroker?.is_live_authorized
                    ? "bg-success-container text-on-success-container"
                    : "bg-warning-container text-on-warning-container"
                }`}
              >
                {primaryBroker?.is_live_authorized ? "LIVE AUTOMATED" : "LIVE PAUSED"}
              </span>
              <span className="font-mono text-mono-sm text-light-on-surface-variant">
                {primaryBroker
                  ? `DhanHQ (${primaryBroker.client_id_masked})`
                  : "DhanHQ Not Connected"}
              </span>
            </div>
            <h1 className="font-headline text-headline-md text-light-on-surface">
              Automated Orders &amp; Positions
            </h1>
          </div>

          {primaryBroker?.is_live_authorized && (
            <button
              type="button"
              disabled={busy}
              onClick={() => void handleEmergencyPause()}
              className="px-4 py-2.5 rounded bg-light-error text-light-on-error font-label text-label-md hover:opacity-90 disabled:opacity-50"
            >
              Emergency Pause Live Execution
            </button>
          )}
        </div>

        {brokerError && (
          <div className="p-3.5 rounded bg-warning-container text-on-warning-container font-body text-body-sm">
            Broker status notice: {brokerError}
          </div>
        )}

        {statusMsg && (
          <div className="p-3.5 rounded bg-warning-container text-on-warning-container font-body text-body-sm">
            {statusMsg}
          </div>
        )}

        <AuthGate message="Sign in to view your automated orders and positions">
          {loading ? (
          <div className="p-8 bg-light-surface-container-lowest border border-light-outline-variant rounded-md text-center">
            Loading orders and positions...
          </div>
        ) : loadError ? (
          <div className="p-8 bg-light-error-container text-light-on-error-container rounded-md flex flex-col items-center gap-3 text-center">
            <p className="font-body text-body-md">{loadError}</p>
            <button
              type="button"
              onClick={() => setReloadKey((k) => k + 1)}
              className="px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md"
            >
              Retry
            </button>
          </div>
        ) : (
          <>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5">
                <div className="font-label text-label-md text-light-on-surface-variant">
                  Open Positions
                </div>
                <div className="font-mono text-mono-lg text-light-on-surface tabular-nums mt-1">
                  {openPositions.length}
                </div>
              </div>
              <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5">
                <div className="font-label text-label-md text-light-on-surface-variant">
                  Total Orders
                </div>
                <div className="font-mono text-mono-lg text-light-on-surface tabular-nums mt-1">
                  {orders.length}
                </div>
              </div>
              <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-5">
                <div className="font-label text-label-md text-light-on-surface-variant">
                  Realized P&amp;L
                </div>
                <div
                  className={`font-mono text-mono-lg tabular-nums mt-1 ${
                    totalRealizedPnl >= 0 ? "text-success" : "text-light-error"
                  }`}
                >
                  {totalRealizedPnl >= 0 ? "+" : ""}
                  {formatInr(totalRealizedPnl)}
                </div>
              </div>
            </div>

            <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md overflow-hidden">
              <header className="px-6 py-4 border-b border-light-outline-variant">
                <h2 className="font-title text-title-md text-light-on-surface">
                  Positions
                </h2>
              </header>
              {positions.length === 0 ? (
                <div className="p-6 font-body text-body-sm text-light-on-surface-variant">
                  No open or closed positions recorded yet.
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="border-b border-light-outline-variant bg-light-surface-container-low font-label text-label-sm text-light-on-surface-variant uppercase">
                        <th className="py-3 px-4">Mode</th>
                        <th className="py-3 px-4 text-right">Net Qty</th>
                        <th className="py-3 px-4 text-right">Avg Entry</th>
                        <th className="py-3 px-4 text-right">Realized P&amp;L</th>
                        <th className="py-3 px-4">Status</th>
                      </tr>
                    </thead>
                    <tbody>
                      {positions.map((pos) => (
                        <tr
                          key={pos.id}
                          className="border-b border-light-outline-variant last:border-b-0"
                        >
                          <td className="py-3 px-4 font-mono text-mono-sm uppercase">
                            {pos.execution_mode}
                          </td>
                          <td className="py-3 px-4 text-right font-mono text-mono-md tabular-nums">
                            {pos.net_quantity}
                          </td>
                          <td className="py-3 px-4 text-right font-mono text-mono-md tabular-nums">
                            {formatInr(pos.average_entry_price, 2)}
                          </td>
                          <td
                            className={`py-3 px-4 text-right font-mono text-mono-md tabular-nums ${
                              Number(pos.realized_pnl) >= 0
                                ? "text-success"
                                : "text-light-error"
                            }`}
                          >
                            {formatInr(pos.realized_pnl, 2)}
                          </td>
                          <td className="py-3 px-4 font-mono text-mono-sm uppercase">
                            {pos.status}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            <section className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md overflow-hidden">
              <header className="px-6 py-4 border-b border-light-outline-variant">
                <h2 className="font-title text-title-md text-light-on-surface">
                  Automated Orders &amp; Risk Checks
                </h2>
              </header>
              {orders.length === 0 ? (
                <div className="p-6 font-body text-body-sm text-light-on-surface-variant">
                  No orders have been generated yet.
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse">
                    <thead>
                      <tr className="border-b border-light-outline-variant bg-light-surface-container-low font-label text-label-sm text-light-on-surface-variant uppercase">
                        <th className="py-3 px-4">Side</th>
                        <th className="py-3 px-4">Mode</th>
                        <th className="py-3 px-4 text-right">Qty / Filled</th>
                        <th className="py-3 px-4">Broker Order ID</th>
                        <th className="py-3 px-4">Status</th>
                        <th className="py-3 px-4">Notes</th>
                      </tr>
                    </thead>
                    <tbody>
                      {orders.map((ord) => (
                        <tr
                          key={ord.id}
                          className="border-b border-light-outline-variant last:border-b-0"
                        >
                          <td className="py-3 px-4 font-mono text-mono-sm font-semibold">
                            {ord.side}
                          </td>
                          <td className="py-3 px-4 font-mono text-mono-sm uppercase">
                            {ord.execution_mode}
                          </td>
                          <td className="py-3 px-4 text-right font-mono text-mono-md tabular-nums">
                            {ord.filled_quantity}/{ord.quantity}
                          </td>
                          <td className="py-3 px-4 font-mono text-mono-sm">
                            {ord.broker_order_id || "—"}
                          </td>
                          <td className="py-3 px-4 font-mono text-mono-sm uppercase">
                            {ord.status}
                          </td>
                          <td className="py-3 px-4 font-body text-body-sm text-light-on-surface-variant">
                            {ord.rejection_reason || "Passed centralized risk checks"}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>
          </>
        )}
        </AuthGate>
      </div>
    </AppShell>
  );
}
