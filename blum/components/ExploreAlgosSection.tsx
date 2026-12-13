"use client";

import { useMemo, useState } from "react";
import { STRATEGIES, type StrategyCategory } from "./arthaquant-data";

type FilterValue = "all" | StrategyCategory;
type SortValue = "cagr" | "drawdown" | "backtest";

const FILTER_OPTIONS: { label: string; value: FilterValue }[] = [
  { label: "All Strategies", value: "all" },
  { label: "Options Non-Directional", value: "Options Non-Directional" },
  { label: "Index Momentum", value: "Index Momentum" },
  { label: "Mean Reversion", value: "Mean Reversion" },
  { label: "Intraday Volatility", value: "Intraday Volatility" },
];

export function ExploreAlgosSection() {
  const [selectedCategory, setSelectedCategory] = useState<FilterValue>("all");
  const [sortBy, setSortBy] = useState<SortValue>("cagr");

  const visibleStrategies = useMemo(() => {
    const filtered =
      selectedCategory === "all"
        ? STRATEGIES
        : STRATEGIES.filter((s) => s.category === selectedCategory);

    return [...filtered].sort((a, b) => {
      if (sortBy === "cagr") return b.cagr - a.cagr;
      if (sortBy === "drawdown") return a.maxDrawdown - b.maxDrawdown;
      return b.backtestYears - a.backtestYears;
    });
  }, [selectedCategory, sortBy]);

  return (
    <section
      id="explore-algos"
      className="py-section lg:py-section-lg bg-light-surface"
    >
      <div className="max-w-[1240px] mx-auto px-6 flex flex-col gap-8">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
          <div className="flex flex-col gap-2 max-w-2xl">
            <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
              Explore Existing Algorithms
            </h2>
            <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
              Filter our proprietary strategies by trading style, inspect
              historical performance and drawdown metrics, and review risk
              classifications.
            </p>
          </div>
          <div className="flex items-center gap-2.5 shrink-0">
            <label
              htmlFor="algo-sort"
              className="font-label text-label-md text-light-on-surface-variant"
            >
              Sort by:
            </label>
            <select
              id="algo-sort"
              value={sortBy}
              onChange={(e) => setSortBy(e.target.value as SortValue)}
              className="rounded-lg border border-light-outline-variant bg-light-surface-container-lowest text-light-on-surface font-label text-label-md py-2 pl-3 pr-8 focus:border-light-primary focus:outline-none"
            >
              <option value="cagr">Highest Hist. CAGR</option>
              <option value="drawdown">Lowest Max Drawdown</option>
              <option value="backtest">Longest Backtest</option>
            </select>
          </div>
        </div>

        {/* Category Filter Chips */}
        <div
          className="flex flex-wrap items-center gap-2.5"
          role="group"
          aria-label="Filter algorithms by category"
        >
          {FILTER_OPTIONS.map((option) => {
            const isSelected = selectedCategory === option.value;
            return (
              <button
                key={option.value}
                type="button"
                aria-pressed={isSelected}
                onClick={() => setSelectedCategory(option.value)}
                className={
                  isSelected
                    ? "inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-light-primary text-light-on-primary font-label text-label-md transition-colors duration-state-change ease-state-change"
                    : "inline-flex items-center gap-1.5 px-4 py-2 rounded-full bg-light-surface-container-lowest text-light-on-surface-variant border border-light-outline-variant font-label text-label-md transition-colors duration-state-change ease-state-change hover:border-light-primary hover:text-light-on-surface"
                }
              >
                <span>{option.label}</span>
              </button>
            );
          })}
        </div>

        {/* Strategy Cards Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 items-stretch">
          {visibleStrategies.map((strategy) => (
            <article
              key={strategy.id}
              className="h-full bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col justify-between gap-5 transition-colors duration-state-change ease-state-change hover:border-light-primary"
            >
              <header className="flex flex-col gap-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center px-2.5 py-1 rounded-full bg-light-surface-container-low text-light-primary font-label text-label-md">
                    {strategy.category}
                  </span>
                  <span className="font-mono text-mono-sm text-light-on-surface-variant">
                    {strategy.instruments}
                  </span>
                </div>
                <h3 className="font-title text-title-lg text-light-on-surface">
                  {strategy.name}
                </h3>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  {strategy.ownership}
                </p>
              </header>

              <div className="grid grid-cols-3 gap-3 p-4 rounded-lg bg-light-surface-container-low">
                <div className="flex flex-col gap-0.5">
                  <span className="font-label text-label-md text-light-on-surface-variant">
                    Hist. CAGR
                  </span>
                  <span className="font-mono text-mono-md text-success tabular-nums">
                    +{strategy.cagr.toFixed(1)}%
                  </span>
                </div>
                <div className="flex flex-col gap-0.5">
                  <span className="font-label text-label-md text-light-on-surface-variant">
                    Max DD
                  </span>
                  <span className="font-mono text-mono-md text-light-error tabular-nums">
                    -{strategy.maxDrawdown.toFixed(1)}%
                  </span>
                </div>
                <div className="flex flex-col gap-0.5">
                  <span className="font-label text-label-md text-light-on-surface-variant">
                    Backtest
                  </span>
                  <span className="font-mono text-mono-sm text-light-on-surface tabular-nums">
                    {strategy.backtestYears.toFixed(1)} Yrs
                  </span>
                </div>
              </div>

              <footer className="flex items-center justify-between gap-3 pt-3 border-t border-light-outline-variant">
                <span className="font-body text-body-sm text-light-on-surface-variant">
                  {strategy.period}
                </span>
                <a
                  href="#performance-insights"
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-light-primary text-light-on-primary font-label text-label-lg transition-colors duration-state-change hover:bg-light-primary-container"
                >
                  <span>View Details</span>
                  <span
                    className="material-symbols-outlined text-[16px]"
                    aria-hidden="true"
                  >
                    arrow_forward
                  </span>
                </a>
              </footer>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
