"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { AuthGate } from "@/components/AuthGate";
import { BacktestCharts } from "@/components/BacktestCharts";
import {
  api,
  ApiError,
  BacktestTradeItem,
  CustomerAlgorithm,
  CustomerBacktestCurve,
  CustomerBacktestSummary,
} from "@/lib/api";
import { formatInr } from "@/lib/formatters";
import { useAuth } from "@/providers/AuthProvider";

function AlgorithmBacktestDetailContent() {
  const params = useParams<{ slug: string }>();
  const slug = params?.slug ?? "";
  const { isAuthenticated } = useAuth();

  const [algo, setAlgo] = useState<CustomerAlgorithm | null>(null);
  const [summary, setSummary] = useState<CustomerBacktestSummary | null>(null);
  const [curve, setCurve] = useState<CustomerBacktestCurve | null>(null);
  const [trades, setTrades] = useState<BacktestTradeItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [backtestMissingMsg, setBacktestMissingMsg] = useState<string | null>(null);
  const [showDisclosure, setShowDisclosure] = useState(false);

  const loadData = useCallback(async () => {
    if (!slug) return;
    setLoading(true);
    setError(null);
    setBacktestMissingMsg(null);
    try {
      const algoRes = await api.getAlgorithm(slug);
      setAlgo(algoRes);

      const [sumRes, curveRes, tradesRes] = await Promise.allSettled([
        api.getAlgorithmBacktestSummary(algoRes.id),
        api.getAlgorithmEquityCurve(algoRes.id),
        api.getAlgorithmBacktestTrades(algoRes.id),
      ]);

      if (sumRes.status === "fulfilled") {
        setSummary(sumRes.value);
      } else {
        setSummary(null);
        const reason = sumRes.reason;
        setBacktestMissingMsg(
          reason instanceof ApiError
            ? reason.message
            : "Backtest summary could not be loaded."
        );
      }

      if (curveRes.status === "fulfilled") {
        setCurve(curveRes.value);
      } else {
        setCurve(null);
      }

      if (tradesRes.status === "fulfilled") {
        setTrades(tradesRes.value);
      } else {
        setTrades([]);
      }
    } catch (err) {
      setError(
        err instanceof ApiError
          ? err.message
          : "Unable to load algorithm backtest details."
      );
    } finally {
      setLoading(false);
    }
  }, [slug]);

  useEffect(() => {
    if (!isAuthenticated || !slug) return;
    let active = true;
    void (async () => {
      try {
        const algoRes = await api.getAlgorithm(slug);
        if (!active) return;
        setAlgo(algoRes);
        setError(null);

        const [sumRes, curveRes, tradesRes] = await Promise.allSettled([
          api.getAlgorithmBacktestSummary(algoRes.id),
          api.getAlgorithmEquityCurve(algoRes.id),
          api.getAlgorithmBacktestTrades(algoRes.id),
        ]);
        if (!active) return;

        if (sumRes.status === "fulfilled") {
          setSummary(sumRes.value);
          setBacktestMissingMsg(null);
        } else {
          setSummary(null);
          const reason = sumRes.reason;
          setBacktestMissingMsg(
            reason instanceof ApiError
              ? reason.message
              : "Backtest summary could not be loaded."
          );
        }

        if (curveRes.status === "fulfilled") {
          setCurve(curveRes.value);
        } else {
          setCurve(null);
        }

        if (tradesRes.status === "fulfilled") {
          setTrades(tradesRes.value);
        } else {
          setTrades([]);
        }
      } catch (err) {
        if (!active) return;
        setError(
          err instanceof ApiError
            ? err.message
            : "Unable to load algorithm backtest details."
        );
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [isAuthenticated, slug]);

  return (
    <AppShell>
      <div className="max-w-7xl mx-auto px-6 py-8">
        <AuthGate message="Sign in to inspect verified backtest metrics and TradingView equity charts.">
          <div className="flex flex-col gap-6">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <Link
                href="/algorithms"
                className="font-label text-label-md text-light-primary hover:underline"
              >
                ← Algorithms
              </Link>
              {algo && (
                <Link
                  href="/connect-dhan"
                  className="px-4 py-2 rounded bg-light-primary text-light-on-primary font-label text-label-md hover:bg-light-primary-container"
                >
                  Connect DhanHQ &amp; Paper Trade
                </Link>
              )}
            </div>

            {loading ? (
              <div className="p-8 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant">
                <p className="font-body text-body-md text-light-on-surface-variant">
                  Loading backtest summary and TradingView charts...
                </p>
              </div>
            ) : error ? (
              <div className="p-6 rounded-lg bg-light-error-container border border-light-error/30 flex items-center justify-between gap-4">
                <p className="font-body text-body-md text-light-on-error-container">
                  {error}
                </p>
                <button
                  type="button"
                  onClick={() => void loadData()}
                  className="px-4 py-2 rounded bg-light-error text-light-on-error font-label text-label-md"
                >
                  Retry
                </button>
              </div>
            ) : algo ? (
              <>
                <section className="p-6 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-mono text-mono-sm text-light-primary">
                      {algo.code} • {algo.exchange} • {algo.supported_timeframe}
                    </span>
                    <span className="px-2.5 py-0.5 rounded font-label text-label-sm uppercase bg-light-surface-container-high text-light-on-surface">
                      {algo.risk_classification} risk • {algo.trading_style}
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <h1 className="font-headline text-headline-md text-light-on-surface">
                      {algo.name}
                    </h1>
                    <button
                      type="button"
                      aria-label="Backtested Performance Disclosure"
                      aria-expanded={showDisclosure}
                      onClick={() => setShowDisclosure((v) => !v)}
                      className="w-6 h-6 rounded-full border border-light-outline-variant bg-light-surface-container-low text-light-on-surface-variant font-mono text-mono-sm flex items-center justify-center hover:border-light-primary hover:text-light-primary"
                    >
                      ?
                    </button>
                  </div>
                  {showDisclosure && (
                    <p className="p-2.5 rounded bg-warning-container/60 border border-warning/20 font-body text-body-sm text-on-warning-container">
                      <strong>Backtested Performance Disclosure</strong> — Historical simulation only; past backtested results do not guarantee future returns. Proprietary strategy rules and internal parameters are never exposed.
                    </p>
                  )}
                  <p className="font-body text-body-md text-light-on-surface-variant max-w-3xl">
                    {algo.description}
                  </p>
                </section>

                {curve ? (
                  <BacktestCharts
                    points={curve.points}
                    initialCapital={curve.initial_capital}
                    trades={trades}
                  />
                ) : null}

                {summary ? (
                  (() => {
                    const initCap = Number(summary.initial_capital) || 100000;
                    const endMs = Date.parse(summary.end_date);
                    const startMs = Date.parse(summary.start_date);
                    const spanDays = Math.max(1, (endMs - startMs) / 86_400_000);

                    const calcWindow = (days: number) => {
                      if (spanDays < days * 0.85) return null;
                      const cutoff = endMs - days * 86_400_000;
                      const pnl = trades
                        .filter((t) => Date.parse(t.exit_time) >= cutoff)
                        .reduce((acc, t) => acc + Number(t.net_pnl), 0);
                      const pct = (pnl / initCap) * 100;
                      return { pnl, pct };
                    };

                    const w1m = calcWindow(30);
                    const w3m = calcWindow(90);
                    const w6m = calcWindow(180);
                    const w1y = calcWindow(365);
                    const w3y = calcWindow(1095);
                    const allPnl = Number(summary.net_pnl);
                    const allPct = Number(summary.net_return_pct);

                    const years = spanDays / 365.25;
                    const totalMult = 1 + allPct / 100;
                    const cagr =
                      years > 0 && totalMult > 0
                        ? (Math.pow(totalMult, 1 / years) - 1) * 100
                        : allPct;

                    const monthlyMap = new Map<string, number>();
                    for (const t of trades) {
                      const ym = t.exit_time.slice(0, 7);
                      monthlyMap.set(ym, (monthlyMap.get(ym) ?? 0) + Number(t.net_pnl));
                    }
                    const monthlyPcts = Array.from(monthlyMap.values()).map(
                      (p) => (p / initCap) * 100
                    );
                    const upMonths = monthlyPcts.filter((p) => p > 0);
                    const downMonths = monthlyPcts.filter((p) => p < 0);
                    const avgUp =
                      upMonths.length > 0
                        ? upMonths.reduce((a, b) => a + b, 0) / upMonths.length
                        : null;
                    const avgDown =
                      downMonths.length > 0
                        ? downMonths.reduce((a, b) => a + b, 0) / downMonths.length
                        : null;

                    const renderRet = (
                      label: string,
                      val: { pnl: number; pct: number } | null
                    ) => (
                      <div key={label}>
                        <div className="font-label text-label-sm text-light-on-surface-variant">
                          {label}
                        </div>
                        {val === null ? (
                          <div className="font-mono text-mono-md text-light-on-surface-variant mt-1">
                            -
                          </div>
                        ) : (
                          <div
                            className={`font-mono text-mono-md tabular-nums mt-1 ${
                              val.pnl >= 0 ? "text-success" : "text-light-error"
                            }`}
                          >
                            {formatInr(val.pnl.toFixed(2), 2)}{" "}
                            <span className="text-label-sm">
                              ({val.pct >= 0 ? "+" : ""}
                              {val.pct.toFixed(2)}%)
                            </span>
                          </div>
                        )}
                      </div>
                    );

                    return (
                      <section className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                        <div className="lg:col-span-2 p-5 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-4">
                          <h2 className="font-headline text-title-md text-light-on-surface">
                            Performance in Returns
                          </h2>
                          <div className="grid grid-cols-2 sm:grid-cols-3 gap-y-5 gap-x-4">
                            {renderRet("1 month", w1m)}
                            {renderRet("3 months", w3m)}
                            {renderRet("6 months", w6m)}
                            {renderRet("1 year", w1y)}
                            {renderRet("3 years", w3y)}
                            {renderRet("All time", { pnl: allPnl, pct: allPct })}
                          </div>
                        </div>

                        <div className="p-5 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-4">
                          <h2 className="font-headline text-title-md text-light-on-surface">
                            Performance in %
                          </h2>
                          <div className="grid grid-cols-2 gap-y-5 gap-x-4">
                            <div>
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                Cumulative Return
                              </div>
                              <div
                                className={`font-mono text-mono-md tabular-nums mt-1 ${
                                  allPct >= 0 ? "text-success" : "text-light-error"
                                }`}
                              >
                                {allPct.toFixed(2)}%
                              </div>
                            </div>
                            <div>
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                CAGR %
                              </div>
                              <div
                                className={`font-mono text-mono-md tabular-nums mt-1 ${
                                  cagr >= 0 ? "text-success" : "text-light-error"
                                }`}
                              >
                                {cagr.toFixed(2)}%
                              </div>
                            </div>
                            <div>
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                Avg. Up Month Return
                              </div>
                              <div className="font-mono text-mono-md text-success tabular-nums mt-1">
                                {avgUp !== null ? `${avgUp.toFixed(2)}%` : "-"}
                              </div>
                            </div>
                            <div>
                              <div className="font-label text-label-sm text-light-on-surface-variant">
                                Avg. Down Month Return
                              </div>
                              <div className="font-mono text-mono-md text-light-error tabular-nums mt-1">
                                {avgDown !== null ? `${avgDown.toFixed(2)}%` : "-"}
                              </div>
                            </div>
                          </div>
                        </div>
                      </section>
                    );
                  })()
                ) : (
                  <div className="p-6 rounded-lg bg-light-surface-container-low border border-light-outline-variant">
                    <p className="font-body text-body-md text-light-on-surface-variant">
                      {backtestMissingMsg ||
                        "No verified backtest summary is available for this algorithm yet."}
                    </p>
                  </div>
                )}
              </>
            ) : null}
          </div>
        </AuthGate>
      </div>
    </AppShell>
  );
}

export default function AlgorithmBacktestDetailPage() {
  return (
    <Suspense
      fallback={
        <div className="min-h-screen bg-light-surface max-w-7xl mx-auto px-6 py-8">
          <p className="font-body text-body-md text-light-on-surface-variant">
            Loading algorithm backtest details...
          </p>
        </div>
      }
    >
      <AlgorithmBacktestDetailContent />
    </Suspense>
  );
}
