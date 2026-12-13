"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api, type CustomerAlgorithm } from "@/lib/api";
import { formatInr } from "@/lib/formatters";
import { useAuth } from "@/providers/AuthProvider";

export function ExploreAlgosSection() {
  const { isAuthenticated, loading: authLoading } = useAuth();
  const [algos, setAlgos] = useState<CustomerAlgorithm[]>([]);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (authLoading || !isAuthenticated) {
      return;
    }
    let active = true;
    void (async () => {
      setLoading(true);
      try {
        const res = await api.listAlgorithms();
        if (active) setAlgos(res.items);
      } catch {
        if (active) setAlgos([]);
      } finally {
        if (active) setLoading(false);
      }
    })();
    return () => {
      active = false;
    };
  }, [authLoading, isAuthenticated]);

  return (
    <section
      id="explore-algos"
      className="py-section lg:py-section-lg bg-light-surface"
    >
      <div className="max-w-[1240px] mx-auto px-6 flex flex-col gap-8">
        <div className="flex flex-col gap-2 max-w-2xl">
          <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
            Explore Existing Algorithms
          </h2>
          <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
            Inspect our proprietary algorithms, review risk classifications, and
            open verified backtest charts.
          </p>
        </div>

        {!isAuthenticated ? (
          <div className="p-6 rounded-xl bg-light-surface-container-lowest border border-light-outline-variant flex flex-wrap items-center justify-between gap-4">
            <p className="font-body text-body-md text-light-on-surface-variant">
              Sign in to view published proprietary algorithms and their verified backtests.
            </p>
            <Link
              href="/login"
              className="px-4 py-2 rounded-lg bg-light-primary text-light-on-primary font-label text-label-md hover:bg-light-primary-container"
            >
              Sign In
            </Link>
          </div>
        ) : loading ? (
          <div className="p-6 rounded-xl bg-light-surface-container-lowest border border-light-outline-variant">
            <p className="font-body text-body-md text-light-on-surface-variant">
              Loading proprietary algorithms...
            </p>
          </div>
        ) : algos.length === 0 ? (
          <div className="p-6 rounded-xl bg-light-surface-container-lowest border border-light-outline-variant">
            <p className="font-body text-body-md text-light-on-surface-variant">
              No published algorithms available yet.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {algos.map((algo) => (
              <Link
                key={algo.id}
                href={`/algorithms/${algo.id}`}
                className="flex flex-col justify-between gap-5 p-6 rounded-xl bg-light-surface-container-lowest border border-light-outline-variant hover:border-light-primary/60 transition-colors"
              >
                <div className="flex flex-col gap-2">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-mono-sm text-light-primary">
                      {algo.code}
                    </span>
                    <span className="px-2.5 py-0.5 rounded font-label text-label-sm uppercase bg-light-surface-container-high text-light-on-surface">
                      {algo.risk_classification} risk
                    </span>
                  </div>
                  <h3 className="font-headline text-title-md text-light-on-surface">
                    {algo.name}
                  </h3>
                  <p className="font-body text-body-sm text-light-on-surface-variant line-clamp-3">
                    {algo.description}
                  </p>
                </div>

                <div className="grid grid-cols-3 gap-3 pt-4 border-t border-light-outline-variant">
                  <div>
                    <div className="font-label text-label-sm text-light-on-surface-variant">
                      Exchange
                    </div>
                    <div className="font-mono text-mono-sm text-light-on-surface">
                      {algo.exchange} • {algo.supported_timeframe}
                    </div>
                  </div>
                  <div>
                    <div className="font-label text-label-sm text-light-on-surface-variant">
                      Style
                    </div>
                    <div className="font-mono text-mono-sm text-light-on-surface truncate">
                      {algo.trading_style}
                    </div>
                  </div>
                  <div>
                    <div className="font-label text-label-sm text-light-on-surface-variant">
                      Capital
                    </div>
                    <div className="font-mono text-mono-sm text-light-on-surface">
                      {formatInr(algo.capital_requirement)}
                    </div>
                  </div>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </section>
  );
}
