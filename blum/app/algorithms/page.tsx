"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { AuthGate } from "@/components/AuthGate";
import {
  api,
  ApiError,
  CapitalTierSummary,
  CustomerAlgorithm,
  CustomerBacktestSummary,
} from "@/lib/api";
import { formatInr } from "@/lib/formatters";
import { useAuth } from "@/providers/AuthProvider";

type MeasureId =
  | "net_return"
  | "max_drawdown"
  | "win_rate"
  | "trades_rr"
  | "net_pnl"
  | "avg_pnl";

const MEASURE_OPTIONS: { id: MeasureId; label: string }[] = [
  { id: "net_return", label: "Net Return %" },
  { id: "max_drawdown", label: "Max Drawdown %" },
  { id: "win_rate", label: "Win Rate %" },
  { id: "trades_rr", label: "Trades & R:R" },
  { id: "net_pnl", label: "Net P&L (₹)" },
  { id: "avg_pnl", label: "Avg Trade P&L (₹)" },
];

export default function AlgorithmsPage() {
  const { isAuthenticated, loading: authLoading } = useAuth();
  const [algos, setAlgos] = useState<CustomerAlgorithm[]>([]);
  const [tiers, setTiers] = useState<CapitalTierSummary[]>([]);
  const [selectedTierId, setSelectedTierId] = useState<string>("2L");
  const [selectedMeasures, setSelectedMeasures] = useState<MeasureId[]>([
    "net_return",
    "max_drawdown",
    "win_rate",
    "trades_rr",
  ]);
  const [selected, setSelected] = useState<CustomerAlgorithm | null>(null);
  const [backtest, setBacktest] = useState<CustomerBacktestSummary | null>(null);
  const [btMessage, setBtMessage] = useState<string | null>(null);
  const [exchange, setExchange] = useState("");
  const [instrument, setInstrument] = useState("");
  const [risk, setRisk] = useState("");
  const [loading, setLoading] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadKey, setReloadKey] = useState(0);
  const [subscribedIds, setSubscribedIds] = useState<Set<string>>(new Set());
  const [subLoading, setSubLoading] = useState(false);

  const handleToggleSubscription = async (algoId: string) => {
    setSubLoading(true);
    try {
      if (subscribedIds.has(algoId)) {
        await api.unsubscribeAlgorithm(algoId);
        setSubscribedIds((prev) => {
          const next = new Set(prev);
          next.delete(algoId);
          return next;
        });
      } else {
        await api.subscribeAlgorithm(algoId);
        setSubscribedIds((prev) => new Set(prev).add(algoId));
      }
    } finally {
      setSubLoading(false);
    }
  };

  const handleSelectAlgorithm = useCallback(async (algo: CustomerAlgorithm) => {
    setSelected(algo);
    setBacktest(null);
    setBtMessage(null);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("aq_selected_algo_id", algo.id);
      window.localStorage.setItem("aq_selected_algo_name", algo.name);
    }
    try {
      const summary = await api.getAlgorithmBacktestSummary(algo.id);
      setBacktest(summary);
    } catch (err) {
      setBtMessage(
        err instanceof ApiError
          ? err.message
          : "No backtest summary available yet."
      );
    }
  }, []);

  useEffect(() => {
    if (authLoading || !isAuthenticated) {
      return;
    }

    let cancelled = false;
    async function fetchData() {
      setLoading(true);
      setLoadError(null);
      try {
        const [res, tierList, subs] = await Promise.all([
          api.listAlgorithms({
            exchange: exchange || undefined,
            instrument_category: instrument || undefined,
            risk_classification: risk || undefined,
          }),
          api.listCapitalTiers().catch(() => [] as CapitalTierSummary[]),
          api.listMySubscriptions().catch(() => []),
        ]);
        if (!cancelled) {
          setAlgos(res.items);
          setTiers(tierList);
          setSubscribedIds(new Set(subs.map((s) => s.algorithm_id)));
          if (res.items.length > 0) {
            void handleSelectAlgorithm(res.items[0]);
          }
        }
      } catch (err) {
        if (!cancelled) {
          setLoadError(
            err instanceof ApiError
              ? err.message
              : "Unable to load proprietary algorithms. Please try again."
          );
        }
      } finally {
        if (!cancelled) {
          setLoading(false);
        }
      }
    }

    void fetchData();
    return () => {
      cancelled = true;
    };
  }, [authLoading, isAuthenticated, exchange, instrument, risk, reloadKey, handleSelectAlgorithm]);

  function handleTierSelect(tierId: string) {
    setSelectedTierId(tierId);
    if (typeof window !== "undefined") {
      window.localStorage.setItem("aq_selected_tier_id", tierId);
    }
  }

  function toggleMeasure(id: MeasureId) {
    setSelectedMeasures((prev) =>
      prev.includes(id)
        ? prev.length > 1
          ? prev.filter((m) => m !== id)
          : prev
        : [...prev, id]
    );
  }

  const activeTier = tiers.find((t) => t.tier_id === selectedTierId) || null;

  return (
    <AppShell>
      <div className="flex flex-col gap-6">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-4">
          <div>
            <h1 className="font-headline text-headline-md text-light-on-surface">
              Proprietary Algorithm Explorer
            </h1>
            <p className="font-body text-body-md text-light-on-surface-variant">
              Company-owned NSE &amp; BSE strategies. Select your capital tier and evaluation measures before connecting DhanHQ.
            </p>
          </div>
        </div>

        <AuthGate message="Sign in to explore proprietary algorithms and backtests">
          <div className="flex flex-col gap-6">

            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
              <div className="lg:col-span-7 grid grid-cols-1 md:grid-cols-2 gap-4">
                {authLoading || loading ? (
                  <div className="col-span-2 p-8 bg-light-surface-container-lowest border border-light-outline-variant rounded-md text-center font-body text-body-md text-light-on-surface-variant">
                    Loading published algorithms...
                  </div>
                ) : loadError ? (
                  <div className="col-span-2 p-8 bg-light-error-container text-light-on-error-container rounded-md flex flex-col items-center gap-3 text-center">
                    <p className="font-body text-body-md">{loadError}</p>
                    <button
                      type="button"
                      onClick={() => setReloadKey((k) => k + 1)}
                      className="px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md"
                    >
                      Retry
                    </button>
                  </div>
                ) : algos.length === 0 ? (
                  <div className="col-span-2 p-8 bg-light-surface-container-lowest border border-light-outline-variant rounded-md text-center font-body text-body-md text-light-on-surface-variant">
                    No published algorithms match the selected filters.
                  </div>
                ) : (
                  algos.map((algo) => {
                    const isSelected = selected?.id === algo.id;
                    const tierCap = activeTier
                      ? Number(activeTier.capital_inr)
                      : null;
                    const tierEligible =
                      tierCap === null || Number(algo.capital_requirement) <= tierCap;

                    return (
                      <article
                        key={algo.id}
                        className={`bg-light-surface-container-lowest rounded-md p-5 flex flex-col justify-between gap-4 border transition-colors ${
                          isSelected
                            ? "border-light-primary ring-1 ring-light-primary/20"
                            : "border-light-outline-variant hover:border-light-primary"
                        }`}
                      >
                        <div className="flex flex-col gap-2">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-mono text-mono-sm px-2 py-0.5 rounded bg-light-surface-container-low text-light-primary">
                              {algo.code}
                            </span>
                            <span
                              className={`font-label text-label-sm px-2.5 py-0.5 rounded-full uppercase ${
                                algo.risk_classification === "low"
                                  ? "bg-success-container text-on-success-container"
                                  : algo.risk_classification === "medium"
                                  ? "bg-warning-container text-on-warning-container"
                                  : "bg-light-error-container text-light-on-error-container"
                              }`}
                            >
                              {algo.risk_classification} risk
                            </span>
                          </div>
                          <h2 className="font-title text-title-md text-light-on-surface">
                            {algo.name}
                          </h2>
                          <p className="font-body text-body-sm text-light-on-surface-variant line-clamp-2">
                            {algo.description}
                          </p>
                        </div>

                        <div className="grid grid-cols-2 gap-2 p-3 rounded bg-light-surface-container-low">
                          <div>
                            <div className="font-label text-label-sm text-light-on-surface-variant">
                              Min Capital
                            </div>
                            <div className="font-mono text-mono-md text-light-on-surface tabular-nums">
                              {formatInr(algo.capital_requirement)}
                            </div>
                          </div>
                          <div>
                            <div className="font-label text-label-sm text-light-on-surface-variant">
                              Tier Fit
                            </div>
                            <div
                              className={`font-mono text-mono-sm ${
                                tierEligible ? "text-success" : "text-warning"
                              }`}
                            >
                              {tierEligible ? "Eligible" : "Exceeds Tier"}
                            </div>
                          </div>
                        </div>

                        <button
                          type="button"
                          onClick={() => void handleSelectAlgorithm(algo)}
                          className={`w-full py-2 px-4 rounded font-label text-label-md transition-colors ${
                            isSelected
                              ? "bg-light-secondary text-light-on-secondary"
                              : "bg-light-primary text-light-on-primary hover:bg-light-primary-container"
                          }`}
                        >
                          {isSelected ? "Viewing Backtest" : "View Backtest & Select"}
                        </button>
                      </article>
                    );
                  })
                )}
              </div>

              <aside className="lg:col-span-5 bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col gap-5 sticky top-24">
                {selected ? (
                  <>
                    <header className="flex flex-col gap-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono text-mono-sm text-light-primary">
                          {selected.code}
                        </span>
                        <span className="font-label text-label-sm text-light-on-surface-variant">
                          {selected.exchange} • {selected.instrument_category.replace("_", " ")}
                        </span>
                      </div>
                      <h2 className="font-title text-title-lg text-light-on-surface">
                        {selected.name}
                      </h2>
                    </header>

                    <div className="p-3 rounded bg-warning-container/60 border border-warning/20 font-body text-body-sm text-on-warning-container">
                      <strong>Backtested Performance</strong> — Historical simulation only; not a guarantee of future returns.
                    </div>

                    {backtest ? (
                      <>
                        <div className="grid grid-cols-2 gap-3">
                          {selectedMeasures.includes("net_return") && (
                            <div className="p-3.5 rounded bg-light-surface-container-low">
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                Net Return
                              </div>
                              <div className="font-mono text-mono-lg text-success tabular-nums">
                                {Number(backtest.net_return_pct) >= 0 ? "+" : ""}
                                {Number(backtest.net_return_pct).toFixed(2)}%
                              </div>
                            </div>
                          )}
                          {selectedMeasures.includes("max_drawdown") && (
                            <div className="p-3.5 rounded bg-light-surface-container-low">
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                Max Drawdown
                              </div>
                              <div className="font-mono text-mono-lg text-light-error tabular-nums">
                                -{Number(backtest.max_drawdown_pct).toFixed(2)}%
                              </div>
                            </div>
                          )}
                          {selectedMeasures.includes("win_rate") && (
                            <div className="p-3.5 rounded bg-light-surface-container-low">
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                Win Rate
                              </div>
                              <div className="font-mono text-mono-md text-light-on-surface tabular-nums">
                                {Number(backtest.win_rate_pct).toFixed(1)}%
                              </div>
                            </div>
                          )}
                          {selectedMeasures.includes("trades_rr") && (
                            <div className="p-3.5 rounded bg-light-surface-container-low">
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                Total Trades / R:R
                              </div>
                              <div className="font-mono text-mono-md text-light-on-surface tabular-nums">
                                {backtest.total_trades} • {Number(backtest.risk_reward_ratio).toFixed(2)}:1
                              </div>
                            </div>
                          )}
                          {selectedMeasures.includes("net_pnl") && (
                            <div className="p-3.5 rounded bg-light-surface-container-low">
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                Net P&amp;L
                              </div>
                              <div className="font-mono text-mono-md text-light-on-surface tabular-nums">
                                {formatInr(backtest.net_pnl, 2)}
                              </div>
                            </div>
                          )}
                          {selectedMeasures.includes("avg_pnl") && (
                            <div className="p-3.5 rounded bg-light-surface-container-low">
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                Avg Trade P&amp;L
                              </div>
                              <div className="font-mono text-mono-md text-light-on-surface tabular-nums">
                                {formatInr(backtest.avg_pnl, 2)}
                              </div>
                            </div>
                          )}
                        </div>
                      </>
                    ) : (
                      <div className="p-4 rounded bg-light-surface-container-low font-body text-body-sm text-light-on-surface-variant">
                        {btMessage || "Loading verified backtest summary..."}
                      </div>
                    )}

                    <div className="pt-3 border-t border-light-outline-variant flex flex-col gap-2">
                      <button
                        type="button"
                        disabled={subLoading}
                        onClick={() => void handleToggleSubscription(selected.id)}
                        className={`w-full text-center py-2.5 px-4 rounded font-label text-label-lg transition-colors ${
                          subscribedIds.has(selected.id)
                            ? "bg-success-container text-on-success-container border border-success/40"
                            : "bg-light-secondary-container text-light-on-secondary-container border border-light-outline-variant hover:border-light-primary"
                        }`}
                      >
                        {subLoading
                          ? "Updating..."
                          : subscribedIds.has(selected.id)
                          ? "Active for Live Trading ✓ (Click to Pause)"
                          : "Activate for Live Trading (1 Lot)"}
                      </button>
                      <Link
                        href={`/algorithms/${selected.id}`}
                        className="w-full text-center py-2.5 px-4 rounded border border-light-primary text-light-primary font-label text-label-lg hover:bg-light-primary/5"
                      >
                        View Full Backtest &amp; Charts →
                      </Link>
                      <Link
                        href="/connect-dhan"
                        className="w-full text-center py-3 px-4 rounded bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container"
                      >
                        Continue to Connect DhanHQ &amp; Authorize
                      </Link>
                    </div>
                  </>
                ) : (
                  <p className="font-body text-body-md text-light-on-surface-variant">
                    Select an algorithm to inspect its verified backtested performance.
                  </p>
                )}
              </aside>
            </div>
          </div>
        </AuthGate>
      </div>
    </AppShell>
  );
}
