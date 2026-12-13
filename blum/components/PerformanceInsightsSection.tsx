"use client";

import { useState } from "react";

type TabId = "equity" | "drawdown" | "stats";

const TABS: { id: TabId; label: string }[] = [
  { id: "equity", label: "Equity Curve" },
  { id: "drawdown", label: "Drawdown Analysis" },
  { id: "stats", label: "Trade Statistics" },
];

export function PerformanceInsightsSection() {
  const [activeTab, setActiveTab] = useState<TabId>("equity");

  return (
    <section
      id="performance-insights"
      className="py-section lg:py-section-lg bg-light-surface border-t border-light-outline-variant"
    >
      <div className="max-w-[1240px] mx-auto px-6 flex flex-col gap-8">
        <div className="flex flex-col gap-2 max-w-2xl">
          <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
            Performance &amp; Strategy Insights
          </h2>
          <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
            Every listed strategy includes standardized backtesting reports so
            you can evaluate return consistency alongside downside risk.
          </p>
        </div>

        <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-lg p-6 lg:p-8 flex flex-col gap-6">
          {/* Header & Tabs */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 pb-5 border-b border-light-outline-variant">
            <div>
              <h3 className="font-title text-title-lg text-light-on-surface">
                Nifty Iron Condor Weekly — Analytics
              </h3>
              <p className="font-body text-body-sm text-light-on-surface-variant">
                Performance Period: Jan 01, 2021 – Dec 31, 2025 • Placeholder
                Backtested Data
              </p>
            </div>

            <div
              role="tablist"
              aria-label="Performance views"
              className="inline-flex flex-wrap p-1 rounded-lg bg-light-surface-container-low border border-light-outline-variant"
            >
              {TABS.map((tab) => {
                const isSelected = activeTab === tab.id;
                return (
                  <button
                    key={tab.id}
                    role="tab"
                    type="button"
                    id={`tab-${tab.id}`}
                    aria-selected={isSelected}
                    aria-controls={`panel-${tab.id}`}
                    tabIndex={isSelected ? 0 : -1}
                    onClick={() => setActiveTab(tab.id)}
                    className={
                      isSelected
                        ? "px-4 py-2 rounded-sm bg-light-primary text-light-on-primary font-label text-label-lg transition-colors duration-state-change"
                        : "px-4 py-2 rounded-sm text-light-on-surface-variant font-label text-label-lg hover:text-light-on-surface transition-colors duration-state-change"
                    }
                  >
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Main Analytics Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            {/* Left 8 Cols: Tab Panels */}
            <div className="lg:col-span-8">
              {activeTab === "equity" && (
                <div
                  role="tabpanel"
                  id="panel-equity"
                  aria-labelledby="tab-equity"
                  tabIndex={0}
                  className="bg-light-surface border border-light-outline-variant rounded-md p-5 flex flex-col gap-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-title text-title-md text-light-on-surface">
                      Cumulative Portfolio Growth (Base ₹10,00,000)
                    </span>
                    <span className="font-mono text-mono-md text-success tabular-nums">
                      Final: ₹31,42,800 (+214.3%)
                    </span>
                  </div>
                  <svg
                    viewBox="0 0 640 230"
                    className="w-full h-auto"
                    role="img"
                    aria-label="5-year historical equity curve chart"
                  >
                    <defs>
                      <linearGradient
                        id="dashEquityGrad"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#006A61"
                          stopOpacity="0.22"
                        />
                        <stop
                          offset="100%"
                          stopColor="#006A61"
                          stopOpacity="0.0"
                        />
                      </linearGradient>
                    </defs>
                    <line
                      x1="48"
                      y1="25"
                      x2="620"
                      y2="25"
                      stroke="#E0E2EB"
                      strokeDasharray="3 3"
                    />
                    <line
                      x1="48"
                      y1="75"
                      x2="620"
                      y2="75"
                      stroke="#E0E2EB"
                      strokeDasharray="3 3"
                    />
                    <line
                      x1="48"
                      y1="125"
                      x2="620"
                      y2="125"
                      stroke="#E0E2EB"
                      strokeDasharray="3 3"
                    />
                    <line
                      x1="48"
                      y1="175"
                      x2="620"
                      y2="175"
                      stroke="#C4C6CF"
                    />
                    <text
                      x="4"
                      y="29"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="11"
                    >
                      ₹32L
                    </text>
                    <text
                      x="4"
                      y="79"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="11"
                    >
                      ₹25L
                    </text>
                    <text
                      x="4"
                      y="129"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="11"
                    >
                      ₹18L
                    </text>
                    <text
                      x="4"
                      y="179"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="11"
                    >
                      ₹10L
                    </text>
                    <path
                      d="M52 172 L115 158 L178 142 L241 130 L304 114 L367 96 L430 78 L493 62 L556 44 L615 28 L615 175 L52 175 Z"
                      fill="url(#dashEquityGrad)"
                    />
                    <path
                      d="M52 172 L115 158 L178 142 L241 130 L304 114 L367 96 L430 78 L493 62 L556 44 L615 28"
                      fill="none"
                      stroke="#006A61"
                      strokeWidth="2.5"
                      strokeLinecap="round"
                    />
                    <path
                      d="M52 172 L115 166 L178 159 L241 151 L304 146 L367 132 L430 124 L493 114 L556 106 L615 96"
                      fill="none"
                      stroke="#0284C7"
                      strokeWidth="1.75"
                      strokeDasharray="4 4"
                    />
                    <text
                      x="52"
                      y="200"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      Jan 2021
                    </text>
                    <text
                      x="190"
                      y="200"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      Jan 2022
                    </text>
                    <text
                      x="328"
                      y="200"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      Jan 2023
                    </text>
                    <text
                      x="466"
                      y="200"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      Jan 2024
                    </text>
                    <text
                      x="575"
                      y="200"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      Dec 2025
                    </text>
                  </svg>
                </div>
              )}

              {activeTab === "drawdown" && (
                <div
                  role="tabpanel"
                  id="panel-drawdown"
                  aria-labelledby="tab-drawdown"
                  tabIndex={0}
                  className="bg-light-surface border border-light-outline-variant rounded-md p-5 flex flex-col gap-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-title text-title-md text-light-on-surface">
                      Underwater Drawdown Profile (%)
                    </span>
                    <span className="font-mono text-mono-md text-light-error tabular-nums">
                      Peak Drawdown: -7.2%
                    </span>
                  </div>
                  <svg
                    viewBox="0 0 640 230"
                    className="w-full h-auto"
                    role="img"
                    aria-label="Historical drawdown underwater chart"
                  >
                    <line
                      x1="48"
                      y1="30"
                      x2="620"
                      y2="30"
                      stroke="#C4C6CF"
                    />
                    <line
                      x1="48"
                      y1="80"
                      x2="620"
                      y2="80"
                      stroke="#E0E2EB"
                      strokeDasharray="3 3"
                    />
                    <line
                      x1="48"
                      y1="130"
                      x2="620"
                      y2="130"
                      stroke="#E0E2EB"
                      strokeDasharray="3 3"
                    />
                    <line
                      x1="48"
                      y1="180"
                      x2="620"
                      y2="180"
                      stroke="#E0E2EB"
                      strokeDasharray="3 3"
                    />
                    <text
                      x="8"
                      y="34"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="11"
                    >
                      0.0%
                    </text>
                    <text
                      x="4"
                      y="84"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="11"
                    >
                      -3.0%
                    </text>
                    <text
                      x="4"
                      y="134"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="11"
                    >
                      -6.0%
                    </text>
                    <text
                      x="4"
                      y="184"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="11"
                    >
                      -9.0%
                    </text>
                    <path
                      d="M52 30 L105 58 L155 30 L215 74 L265 30 L325 148 L385 65 L435 30 L500 88 L555 42 L615 30 L615 30 L52 30 Z"
                      fill="#FFDAD6"
                    />
                    <path
                      d="M52 30 L105 58 L155 30 L215 74 L265 30 L325 148 L385 65 L435 30 L500 88 L555 42 L615 30"
                      fill="none"
                      stroke="#BA1A1A"
                      strokeWidth="2"
                    />
                    <text
                      x="52"
                      y="205"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      2021
                    </text>
                    <text
                      x="190"
                      y="205"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      2022
                    </text>
                    <text
                      x="328"
                      y="205"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      2023
                    </text>
                    <text
                      x="466"
                      y="205"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      2024
                    </text>
                    <text
                      x="580"
                      y="205"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="11"
                    >
                      2025
                    </text>
                  </svg>
                </div>
              )}

              {activeTab === "stats" && (
                <div
                  role="tabpanel"
                  id="panel-stats"
                  aria-labelledby="tab-stats"
                  tabIndex={0}
                  className="bg-light-surface border border-light-outline-variant rounded-md p-5 flex flex-col gap-4"
                >
                  <span className="font-title text-title-md text-light-on-surface">
                    Historical Trade Statistics (Backtested)
                  </span>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-4">
                    <div className="p-4 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant">
                      <span className="block font-label text-label-md text-light-on-surface-variant">
                        Total Trades
                      </span>
                      <span className="font-mono text-mono-lg text-light-on-surface tabular-nums">
                        412
                      </span>
                    </div>
                    <div className="p-4 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant">
                      <span className="block font-label text-label-md text-light-on-surface-variant">
                        Win Rate
                      </span>
                      <span className="font-mono text-mono-lg text-success tabular-nums">
                        68.4%
                      </span>
                    </div>
                    <div className="p-4 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant">
                      <span className="block font-label text-label-md text-light-on-surface-variant">
                        Profit Factor
                      </span>
                      <span className="font-mono text-mono-lg text-light-on-surface tabular-nums">
                        2.18
                      </span>
                    </div>
                    <div className="p-4 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant">
                      <span className="block font-label text-label-md text-light-on-surface-variant">
                        Avg. Winning Trade
                      </span>
                      <span className="font-mono text-mono-lg text-success tabular-nums">
                        +₹14,250
                      </span>
                    </div>
                    <div className="p-4 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant">
                      <span className="block font-label text-label-md text-light-on-surface-variant">
                        Avg. Losing Trade
                      </span>
                      <span className="font-mono text-mono-lg text-light-error tabular-nums">
                        -₹8,120
                      </span>
                    </div>
                    <div className="p-4 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant">
                      <span className="block font-label text-label-md text-light-on-surface-variant">
                        Avg. Holding Period
                      </span>
                      <span className="font-mono text-mono-lg text-light-on-surface tabular-nums">
                        3.2 Days
                      </span>
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Right 4 Cols: Risk Indicators & Backtest Info */}
            <div className="lg:col-span-4 flex flex-col gap-4">
              <div className="p-5 rounded-md bg-light-surface-container-low border border-light-outline-variant flex flex-col gap-3">
                <h4 className="font-title text-title-md text-light-on-surface">
                  Risk Indicators
                </h4>
                <div className="flex items-center justify-between py-2 border-b border-light-outline-variant">
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    Maximum Drawdown
                  </span>
                  <span className="font-mono text-mono-md text-light-error tabular-nums">
                    -7.2%
                  </span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-light-outline-variant">
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    Sharpe Ratio
                  </span>
                  <span className="font-mono text-mono-md text-light-on-surface tabular-nums">
                    2.14
                  </span>
                </div>
                <div className="flex items-center justify-between py-2 border-b border-light-outline-variant">
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    Calmar Ratio
                  </span>
                  <span className="font-mono text-mono-md text-light-on-surface tabular-nums">
                    3.67
                  </span>
                </div>
                <div className="flex items-center justify-between pt-1">
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    Longest Recovery
                  </span>
                  <span className="font-mono text-mono-md text-light-on-surface tabular-nums">
                    24 Days
                  </span>
                </div>
              </div>

              <div className="p-5 rounded-md bg-light-surface-container-low border border-light-outline-variant flex flex-col gap-2">
                <h4 className="font-title text-title-md text-light-on-surface">
                  Backtesting Methodology
                </h4>
                <p className="font-body text-body-sm text-light-on-surface-variant">
                  Tested on 1-minute NSE historical OHLC data. Includes
                  estimated brokerage, STT, exchange fees, and 0.05% slippage
                  per leg.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
