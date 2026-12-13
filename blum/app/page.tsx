import Link from "next/link";
import { ExploreAlgosSection } from "@/components/ExploreAlgosSection";
import { PerformanceInsightsSection } from "@/components/PerformanceInsightsSection";
import { SiteHeader } from "@/components/SiteHeader";
import {
  AUDIENCE_SEGMENTS,
  FAQS,
  GOVERNANCE_PILLARS,
  TRADING_STYLES,
  WHY_PILLARS,
} from "@/components/arthaquant-data";

export default function HomePage() {
  return (
    <div className="min-h-screen flex flex-col">
      <SiteHeader />

      <main id="top" className="flex-1">
        {/* 2. HERO SECTION */}
        <section className="bg-light-surface-container-lowest border-b border-light-outline-variant py-14 lg:py-20">
          <div className="max-w-[1240px] mx-auto px-6 grid grid-cols-1 lg:grid-cols-12 gap-12 items-center">
            {/* Left Content */}
            <div className="lg:col-span-6 flex flex-col gap-6">
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-light-surface-container-low border border-light-outline-variant w-fit">
                <span
                  className="material-symbols-outlined text-[16px] text-light-secondary"
                  aria-hidden="true"
                >
                  verified_user
                </span>
                <span className="font-label text-label-md text-light-primary">
                  Proprietary Indian Algorithmic Trading
                </span>
              </div>

              <h1 className="font-headline text-display-lg-mobile lg:text-display-lg text-light-on-surface text-balance">
                Smarter Trading Starts With Ready-Made Algorithms.
              </h1>

              <p className="font-body text-body-lg text-light-on-surface-variant text-pretty max-w-prose">
                Explore a curated range of existing algorithmic trading
                strategies designed for different market conditions and trading
                styles. Discover strategies, evaluate historical performance and
                make informed decisions.
              </p>

              <div className="flex flex-wrap items-center gap-4 pt-2">
                <a
                  href="#explore-algos"
                  className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-lg bg-light-primary text-light-on-primary font-label text-label-lg transition-colors duration-state-change ease-state-change hover:bg-light-primary-container focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-light-tertiary whitespace-nowrap"
                >
                  <span>Explore Available Algos</span>
                  <span
                    className="material-symbols-outlined text-[18px]"
                    aria-hidden="true"
                  >
                    arrow_forward
                  </span>
                </a>

                <a
                  href="#how-it-works"
                  className="inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-lg bg-light-surface-container-lowest text-light-primary border border-light-outline-variant font-label text-label-lg transition-colors duration-state-change ease-state-change hover:bg-light-surface-container-low hover:border-light-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-light-tertiary"
                >
                  <span>Understand How It Works</span>
                </a>
              </div>

              {/* 3-Stage Journey Micro-Summary */}
              <div className="pt-4 border-t border-light-outline-variant flex flex-wrap items-center gap-x-6 gap-y-2">
                <div className="flex items-center gap-2">
                  <span
                    className="material-symbols-outlined text-[18px] text-light-secondary"
                    aria-hidden="true"
                  >
                    explore
                  </span>
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    1. Explore existing algos
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className="material-symbols-outlined text-[18px] text-light-secondary"
                    aria-hidden="true"
                  >
                    analytics
                  </span>
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    2. Evaluate performance &amp; risk
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className="material-symbols-outlined text-[18px] text-light-secondary"
                    aria-hidden="true"
                  >
                    check_circle
                  </span>
                  <span className="font-body text-body-sm text-light-on-surface-variant">
                    3. Make an informed choice
                  </span>
                </div>
              </div>
            </div>

            {/* Right Dashboard Illustration */}
            <div className="lg:col-span-6">
              <div className="bg-light-surface border border-light-outline-variant rounded-lg p-5 lg:p-6 shadow-sm flex flex-col gap-5">
                {/* Dashboard Top Bar */}
                <div className="flex items-center justify-between gap-4 pb-4 border-b border-light-outline-variant">
                  <div className="flex flex-col gap-0.5">
                    <div className="flex items-center gap-2">
                      <span className="font-title text-title-md text-light-on-surface">
                        Nifty Iron Condor Weekly
                      </span>
                      <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-md">
                        <span
                          className="material-symbols-outlined text-[14px]"
                          aria-hidden="true"
                        >
                          verified
                        </span>
                        Audited
                      </span>
                    </div>
                    <span className="font-body text-body-sm text-light-on-surface-variant">
                      NIFTY 50 Index Options • Non-Directional • ArthaQuant
                      Proprietary
                    </span>
                  </div>
                  <div className="text-right shrink-0">
                    <span className="block font-label text-label-md text-light-on-surface-variant">
                      Hist. CAGR
                    </span>
                    <span className="font-mono text-mono-lg text-success tabular-nums">
                      +26.4%
                    </span>
                  </div>
                </div>

                {/* Equity Curve SVG Illustration */}
                <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-4 flex flex-col gap-3">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-label text-label-md text-light-on-surface">
                      Historical Equity Curve (Jan 2021 – Dec 2025)
                    </span>
                    <div className="flex items-center gap-4">
                      <span className="inline-flex items-center gap-1.5 font-body text-body-sm text-light-on-surface-variant">
                        <span className="w-2.5 h-2.5 rounded-full bg-light-secondary inline-block" />
                        Strategy
                      </span>
                      <span className="inline-flex items-center gap-1.5 font-body text-body-sm text-light-on-surface-variant">
                        <span className="w-2.5 h-2.5 rounded-full bg-light-outline inline-block" />
                        NIFTY 50
                      </span>
                    </div>
                  </div>

                  <svg
                    viewBox="0 0 520 190"
                    className="w-full h-auto"
                    role="img"
                    aria-label="Illustrative equity curve comparing Nifty Iron Condor Weekly against NIFTY 50 benchmark"
                  >
                    <defs>
                      <linearGradient
                        id="heroEquityFill"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop
                          offset="0%"
                          stopColor="#006A61"
                          stopOpacity="0.18"
                        />
                        <stop
                          offset="100%"
                          stopColor="#006A61"
                          stopOpacity="0.0"
                        />
                      </linearGradient>
                    </defs>
                    <line
                      x1="40"
                      y1="25"
                      x2="505"
                      y2="25"
                      stroke="#E0E2EB"
                      strokeDasharray="3 3"
                      strokeWidth="1"
                    />
                    <line
                      x1="40"
                      y1="68"
                      x2="505"
                      y2="68"
                      stroke="#E0E2EB"
                      strokeDasharray="3 3"
                      strokeWidth="1"
                    />
                    <line
                      x1="40"
                      y1="112"
                      x2="505"
                      y2="112"
                      stroke="#E0E2EB"
                      strokeDasharray="3 3"
                      strokeWidth="1"
                    />
                    <line
                      x1="40"
                      y1="155"
                      x2="505"
                      y2="155"
                      stroke="#C4C6CF"
                      strokeWidth="1"
                    />
                    <text
                      x="4"
                      y="29"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="10"
                    >
                      ₹32L
                    </text>
                    <text
                      x="4"
                      y="72"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="10"
                    >
                      ₹24L
                    </text>
                    <text
                      x="4"
                      y="116"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="10"
                    >
                      ₹16L
                    </text>
                    <text
                      x="4"
                      y="159"
                      fill="#44474E"
                      fontFamily="var(--font-source-code-pro), monospace"
                      fontSize="10"
                    >
                      ₹10L
                    </text>
                    <path
                      d="M45 152 L110 140 L175 134 L240 124 L305 118 L370 104 L435 96 L500 84"
                      fill="none"
                      stroke="#74777F"
                      strokeWidth="1.75"
                      strokeDasharray="4 4"
                    />
                    <path
                      d="M45 152 L110 132 L175 116 L240 105 L305 82 L370 64 L435 46 L500 24 L500 155 L45 155 Z"
                      fill="url(#heroEquityFill)"
                    />
                    <path
                      d="M45 152 L110 132 L175 116 L240 105 L305 82 L370 64 L435 46 L500 24"
                      fill="none"
                      stroke="#006A61"
                      strokeWidth="2.5"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                    <circle
                      cx="500"
                      cy="24"
                      r="4.5"
                      fill="#006A61"
                      stroke="#FFFFFF"
                      strokeWidth="2"
                    />
                    <text
                      x="45"
                      y="176"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="10"
                    >
                      2021
                    </text>
                    <text
                      x="158"
                      y="176"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="10"
                    >
                      2022
                    </text>
                    <text
                      x="272"
                      y="176"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="10"
                    >
                      2023
                    </text>
                    <text
                      x="386"
                      y="176"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="10"
                    >
                      2024
                    </text>
                    <text
                      x="480"
                      y="176"
                      fill="#44474E"
                      fontFamily="var(--font-inter), sans-serif"
                      fontSize="10"
                    >
                      2025
                    </text>
                  </svg>
                </div>

                {/* Key Risk & Backtest Strip */}
                <div className="grid grid-cols-3 gap-3">
                  <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-lg p-3 flex flex-col gap-0.5">
                    <span className="font-label text-label-md text-light-on-surface-variant">
                      Max Drawdown
                    </span>
                    <span className="font-mono text-mono-md text-light-error tabular-nums">
                      -7.2%
                    </span>
                  </div>
                  <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-lg p-3 flex flex-col gap-0.5">
                    <span className="font-label text-label-md text-light-on-surface-variant">
                      Sharpe Ratio
                    </span>
                    <span className="font-mono text-mono-md text-light-on-surface tabular-nums">
                      2.14
                    </span>
                  </div>
                  <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-lg p-3 flex flex-col gap-0.5">
                    <span className="font-label text-label-md text-light-on-surface-variant">
                      Win Rate
                    </span>
                    <span className="font-mono text-mono-md text-success tabular-nums">
                      68.4%
                    </span>
                  </div>
                </div>

                <p className="font-body text-body-sm text-light-on-surface-variant">
                  Placeholder illustration using simulated historical backtest
                  data (₹10L base capital, inclusive of brokerage &amp;
                  slippage).
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* 3. TRUST & CREDIBILITY STRIP */}
        <section className="bg-light-primary-container text-light-on-primary-container py-8">
          <div className="max-w-[1240px] mx-auto px-6 grid grid-cols-2 lg:grid-cols-4 gap-6">
            <div className="flex items-center gap-3.5">
              <span className="inline-flex items-center justify-center w-11 h-11 rounded-lg bg-light-primary text-light-on-primary shrink-0">
                <span
                  className="material-symbols-outlined text-[22px]"
                  aria-hidden="true"
                >
                  deployed_code
                </span>
              </span>
              <div>
                <p className="font-mono text-mono-lg text-light-on-primary tabular-nums">
                  42+
                </p>
                <p className="font-body text-body-sm text-light-on-primary-container">
                  Ready-Made Strategies
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3.5">
              <span className="inline-flex items-center justify-center w-11 h-11 rounded-lg bg-light-primary text-light-on-primary shrink-0">
                <span
                  className="material-symbols-outlined text-[22px]"
                  aria-hidden="true"
                >
                  history
                </span>
              </span>
              <div>
                <p className="font-mono text-mono-lg text-light-on-primary tabular-nums">
                  5 Years
                </p>
                <p className="font-body text-body-sm text-light-on-primary-container">
                  Audited Backtest History
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3.5">
              <span className="inline-flex items-center justify-center w-11 h-11 rounded-lg bg-light-primary text-light-on-primary shrink-0">
                <span
                  className="material-symbols-outlined text-[22px]"
                  aria-hidden="true"
                >
                  assured_workload
                </span>
              </span>
              <div>
                <p className="font-mono text-mono-lg text-light-on-primary tabular-nums">
                  In-House
                </p>
                <p className="font-body text-body-sm text-light-on-primary-container">
                  Proprietary Research &amp; Risk
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3.5">
              <span className="inline-flex items-center justify-center w-11 h-11 rounded-lg bg-light-primary text-light-on-primary shrink-0">
                <span
                  className="material-symbols-outlined text-[22px]"
                  aria-hidden="true"
                >
                  shield
                </span>
              </span>
              <div>
                <p className="font-mono text-mono-lg text-light-on-primary tabular-nums">
                  100%
                </p>
                <p className="font-body text-body-sm text-light-on-primary-container">
                  Rule-Based &amp; No-Code
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* 4. EXPLORE PROPRIETARY ALGORITHMS */}
        <ExploreAlgosSection />

        {/* 5. EXPLORE BY TRADING STYLE */}
        <section
          id="trading-styles"
          className="py-section lg:py-section-lg bg-light-surface-container-low border-y border-light-outline-variant"
        >
          <div className="max-w-[1240px] mx-auto px-6 flex flex-col gap-10">
            <div className="flex flex-col gap-2 max-w-2xl">
              <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
                Explore by Trading Style
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
                Every market regime behaves differently. Browse ready-made
                algorithms organized by how they capture opportunity and manage
                risk.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 items-stretch">
              {TRADING_STYLES.map((style) => (
                <a
                  key={style.title}
                  href="#explore-algos"
                  className="h-full bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col justify-between gap-5 transition-colors duration-state-change ease-state-change hover:border-light-primary"
                >
                  <header className="flex items-center justify-between">
                    <span className="inline-flex items-center justify-center w-10 h-10 rounded-lg bg-light-surface-container text-light-primary">
                      <span
                        className="material-symbols-outlined text-[22px]"
                        aria-hidden="true"
                      >
                        {style.icon}
                      </span>
                    </span>
                    <span
                      className="material-symbols-outlined text-[20px] text-light-on-surface-variant"
                      aria-hidden="true"
                    >
                      north_east
                    </span>
                  </header>
                  <div className="flex flex-col gap-1.5">
                    <h3 className="font-title text-title-md text-light-on-surface">
                      {style.title}
                    </h3>
                    <p className="font-body text-body-sm text-light-on-surface-variant">
                      {style.description}
                    </p>
                  </div>
                  <span className="font-mono text-mono-sm text-light-secondary">
                    {style.countLabel}
                  </span>
                </a>
              ))}
            </div>
          </div>
        </section>

        {/* 6. WHY READY-MADE ALGORITHMS? */}
        <section className="py-section lg:py-section-lg bg-light-surface-container-lowest">
          <div className="max-w-[1240px] mx-auto px-6 grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
            <div className="lg:col-span-5 flex flex-col gap-4">
              <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface text-balance">
                Why Ready-Made Algorithms?
              </h2>
              <p className="font-body text-body-lg text-light-on-surface-variant text-pretty">
                Building quantitative models from scratch demands years of
                market research, clean tick data, and constant code maintenance.
                Ready-made algorithms let you focus purely on evaluating
                verified track records and choosing what fits your portfolio.
              </p>
            </div>

            <div className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-6">
              {WHY_PILLARS.map((pillar) => (
                <div
                  key={pillar.title}
                  className="p-6 rounded-md bg-light-surface border border-light-outline-variant flex flex-col gap-2.5"
                >
                  <span
                    className="material-symbols-outlined text-[24px] text-light-secondary"
                    aria-hidden="true"
                  >
                    {pillar.icon}
                  </span>
                  <h3 className="font-title text-title-md text-light-on-surface">
                    {pillar.title}
                  </h3>
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    {pillar.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* 7. PERFORMANCE & STRATEGY INSIGHTS */}
        <PerformanceInsightsSection />

        {/* 8. HOW IT WORKS */}
        <section
          id="how-it-works"
          className="py-section lg:py-section-lg bg-light-surface-container-lowest border-t border-light-outline-variant"
        >
          <div className="max-w-[1240px] mx-auto px-6 flex flex-col gap-10">
            <div className="flex flex-col gap-2 max-w-2xl">
              <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
                How It Works
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
                A transparent, three-stage process built for discovering and
                evaluating existing algorithms—with zero coding or custom
                infrastructure.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-stretch">
              <div className="p-6 rounded-md bg-light-surface border border-light-outline-variant flex flex-col gap-4">
                <span className="inline-flex items-center justify-center w-11 h-11 rounded-lg bg-light-primary text-light-on-primary">
                  <span
                    className="material-symbols-outlined text-[22px]"
                    aria-hidden="true"
                  >
                    search
                  </span>
                </span>
                <h3 className="font-title text-title-lg text-light-on-surface">
                  1. Explore Existing Algorithms
                </h3>
                <p className="font-body text-body-md text-light-on-surface-variant">
                  Browse curated ready-made strategies filtered by market style,
                  supported NSE instruments, and capital requirements.
                </p>
              </div>

              <div className="p-6 rounded-md bg-light-surface border border-light-outline-variant flex flex-col gap-4">
                <span className="inline-flex items-center justify-center w-11 h-11 rounded-lg bg-light-primary text-light-on-primary">
                  <span
                    className="material-symbols-outlined text-[22px]"
                    aria-hidden="true"
                  >
                    monitoring
                  </span>
                </span>
                <h3 className="font-title text-title-lg text-light-on-surface">
                  2. Evaluate Performance &amp; Risk
                </h3>
                <p className="font-body text-body-md text-light-on-surface-variant">
                  Examine multi-year equity curves, maximum drawdown profiles,
                  win rates, and historical risk-adjusted metrics.
                </p>
              </div>

              <div className="p-6 rounded-md bg-light-surface border border-light-outline-variant flex flex-col gap-4">
                <span className="inline-flex items-center justify-center w-11 h-11 rounded-lg bg-light-primary text-light-on-primary">
                  <span
                    className="material-symbols-outlined text-[22px]"
                    aria-hidden="true"
                  >
                    task_alt
                  </span>
                </span>
                <h3 className="font-title text-title-lg text-light-on-surface">
                  3. Make an Informed Choice
                </h3>
                <p className="font-body text-body-md text-light-on-surface-variant">
                  Shortlist and select strategies aligned with your risk
                  tolerance, return expectations, and preferred trading horizon.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* 9. PROPRIETARY STRATEGY GOVERNANCE */}
        <section
          id="governance"
          className="py-section lg:py-section-lg bg-light-surface border-t border-light-outline-variant"
        >
          <div className="max-w-[1240px] mx-auto px-6 flex flex-col gap-10">
            <div className="flex flex-col gap-2 max-w-2xl">
              <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
                Proprietary Strategy Governance
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
                Every algorithm on ArthaQuant is developed, versioned,
                backtested, and risk-controlled internally by our company.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6 items-stretch">
              {GOVERNANCE_PILLARS.map((pillar) => (
                <article
                  key={pillar.name}
                  className="h-full bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-6 flex flex-col justify-between gap-4"
                >
                  <header className="flex items-start justify-between gap-3">
                    <div>
                      <h3 className="font-title text-title-md text-light-on-surface">
                        {pillar.name}
                      </h3>
                      <p className="font-body text-body-sm text-light-on-surface-variant">
                        {pillar.subtitle}
                      </p>
                    </div>
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full bg-success-container text-on-success-container font-label text-label-md shrink-0">
                      <span
                        className="material-symbols-outlined text-[14px]"
                        aria-hidden="true"
                      >
                        verified
                      </span>
                      <span>{pillar.badge}</span>
                    </span>
                  </header>
                  <p className="font-body text-body-md text-light-on-surface-variant">
                    {pillar.description}
                  </p>
                  <div className="pt-3 border-t border-light-outline-variant flex items-center justify-between">
                    <span className="font-mono text-mono-sm text-light-on-surface">
                      {pillar.detail}
                    </span>
                    <span className="font-body text-body-sm text-light-on-surface-variant">
                      Internal Control
                    </span>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </section>

        {/* 10. WHO IS THIS PLATFORM FOR? */}
        <section className="py-section lg:py-section-lg bg-light-surface-container-low border-t border-light-outline-variant">
          <div className="max-w-[1240px] mx-auto px-6 flex flex-col gap-10">
            <div className="flex flex-col gap-2 max-w-2xl">
              <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
                Who Is This Platform For?
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
                Designed for market participants who value quantitative
                discipline without wanting to build or maintain trading
                software.
              </p>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6 items-stretch">
              {AUDIENCE_SEGMENTS.map((segment) => (
                <div
                  key={segment.title}
                  className="p-6 rounded-md bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-3"
                >
                  <span
                    className="material-symbols-outlined text-[24px] text-light-primary"
                    aria-hidden="true"
                  >
                    {segment.icon}
                  </span>
                  <h3 className="font-title text-title-md text-light-on-surface">
                    {segment.title}
                  </h3>
                  <p className="font-body text-body-sm text-light-on-surface-variant">
                    {segment.description}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* 11. FREQUENTLY ASKED QUESTIONS */}
        <section
          id="faq"
          className="py-section lg:py-section-lg bg-light-surface-container-lowest border-t border-light-outline-variant"
        >
          <div className="max-w-[1240px] mx-auto px-6 grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
            <div className="lg:col-span-4 flex flex-col gap-3">
              <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-surface">
                Frequently Asked Questions
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant text-pretty">
                Clear answers about strategy discovery, historical data
                methodology, and risk transparency.
              </p>
            </div>

            <div className="lg:col-span-8">
              <div className="flex flex-col gap-3">
                {FAQS.map((faq, idx) => (
                  <details
                    key={faq.question}
                    name="faq-group"
                    open={idx === 0}
                    className="group bg-light-surface border border-light-outline-variant rounded-md p-5"
                  >
                    <summary className="flex items-center justify-between gap-4 cursor-pointer list-none font-title text-title-md text-light-on-surface">
                      <span>{faq.question}</span>
                      <span
                        className="material-symbols-outlined text-[20px] text-light-on-surface-variant transition-transform duration-state-change group-open:rotate-180 shrink-0"
                        aria-hidden="true"
                      >
                        expand_more
                      </span>
                    </summary>
                    <div className="pt-3 mt-3 border-t border-light-outline-variant">
                      <p className="font-body text-body-md text-light-on-surface-variant">
                        {faq.answer}
                      </p>
                    </div>
                  </details>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* 12. FINAL CONVERSION SECTION */}
        <section className="py-section lg:py-section-lg bg-light-surface">
          <div className="max-w-[1240px] mx-auto px-6">
            <div className="bg-light-primary text-light-on-primary rounded-lg p-8 lg:p-14 flex flex-col lg:flex-row lg:items-center justify-between gap-8">
              <div className="flex flex-col gap-3 max-w-2xl">
                <h2 className="font-headline text-headline-lg-mobile lg:text-headline-lg text-light-on-primary text-balance">
                  Discover Ready-Made Algorithms Built for Indian Markets
                </h2>
                <p className="font-body text-body-lg text-light-on-primary-container text-pretty">
                  Compare historical equity curves, inspect drawdown profiles,
                  and make an informed decision with full transparency.
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-4 shrink-0">
                <a
                  href="#explore-algos"
                  className="inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-lg bg-light-secondary text-light-on-secondary font-label text-label-lg transition-colors duration-state-change hover:bg-on-success-container focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-light-on-primary"
                >
                  <span>Explore Available Algos</span>
                  <span
                    className="material-symbols-outlined text-[18px]"
                    aria-hidden="true"
                  >
                    arrow_forward
                  </span>
                </a>
                <a
                  href="#how-it-works"
                  className="inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-lg border border-light-on-primary-container text-light-on-primary font-label text-label-lg transition-colors duration-state-change hover:bg-light-primary-container"
                >
                  <span>Understand How It Works</span>
                </a>
              </div>
            </div>
          </div>
        </section>
      </main>

      {/* 13. FOOTER AND LEGAL DISCLOSURES */}
      <footer className="bg-light-primary-container text-light-on-primary-container pt-14 pb-10 border-t border-light-outline-variant">
        <div className="max-w-[1240px] mx-auto px-6 flex flex-col gap-10">
          <div className="grid grid-cols-1 md:grid-cols-12 gap-8">
            <div className="md:col-span-5 flex flex-col gap-3">
              <div className="flex items-center gap-2.5">
                <svg
                  width="28"
                  height="28"
                  viewBox="0 0 32 32"
                  fill="none"
                  aria-hidden="true"
                >
                  <rect width="32" height="32" rx="8" fill="#00142F" />
                  <path
                    d="M8 22L14 14L18.5 17.5L24 10"
                    stroke="#29A195"
                    strokeWidth="2.5"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                  <circle cx="24" cy="10" r="2.2" fill="#FFFFFF" />
                </svg>
                <span className="font-title text-title-lg text-light-on-primary">
                  ArthaQuant
                </span>
              </div>
              <p className="font-body text-body-sm text-light-on-primary-container max-w-sm">
                Proprietary Indian algorithmic trading platform for evaluating
                and executing company-owned strategies across NSE &amp; BSE.
              </p>
            </div>

            <div className="md:col-span-2 flex flex-col gap-2.5">
              <h3 className="font-label text-label-md text-light-on-primary">
                Platform
              </h3>
              <Link
                href="/algorithms"
                className="font-body text-body-sm text-light-on-primary-container hover:text-light-on-primary"
              >
                Explore Algos
              </Link>
              <Link
                href="/trading-styles"
                className="font-body text-body-sm text-light-on-primary-container hover:text-light-on-primary"
              >
                Trading Styles
              </Link>
              <Link
                href="/governance"
                className="font-body text-body-sm text-light-on-primary-container hover:text-light-on-primary"
              >
                Governance
              </Link>
            </div>

            <div className="md:col-span-2 flex flex-col gap-2.5">
              <h3 className="font-label text-label-md text-light-on-primary">
                Evaluation
              </h3>
              <Link
                href="/performance-insights"
                className="font-body text-body-sm text-light-on-primary-container hover:text-light-on-primary"
              >
                Performance Insights
              </Link>
              <Link
                href="/how-it-works"
                className="font-body text-body-sm text-light-on-primary-container hover:text-light-on-primary"
              >
                How It Works
              </Link>
              <Link
                href="/faq"
                className="font-body text-body-sm text-light-on-primary-container hover:text-light-on-primary"
              >
                FAQ
              </Link>
            </div>

            <div className="md:col-span-3 flex flex-col gap-2.5">
              <h3 className="font-label text-label-md text-light-on-primary">
                Compliance
              </h3>
              <Link
                href="/risk-disclosures"
                className="font-body text-body-sm text-light-on-primary-container hover:text-light-on-primary"
              >
                Risk Disclosures
              </Link>
              <Link
                href="/backtest-methodology"
                className="font-body text-body-sm text-light-on-primary-container hover:text-light-on-primary"
              >
                Backtest Methodology
              </Link>
              <Link
                href="/terms"
                className="font-body text-body-sm text-light-on-primary-container hover:text-light-on-primary"
              >
                Terms of Use
              </Link>
            </div>
          </div>

          {/* Legal Disclosures */}
          <div
            id="disclosures"
            className="p-5 rounded-md bg-light-primary text-light-on-primary-container flex flex-col gap-2"
          >
            <p className="font-label text-label-md text-light-on-primary">
              Regulatory &amp; Market Risk Disclosure
            </p>
            <p className="font-body text-body-sm text-light-on-primary-container">
              Investments in securities and derivatives markets are subject to
              market risks. Read all strategy documentation and risk disclosures
              carefully before making any decision. All historical returns,
              equity curves, and drawdown metrics displayed on this page are
              illustrative backtested placeholders and do not guarantee future
              performance. ArthaQuant provides access to ready-made algorithmic
              strategies for evaluation and does not offer personalized
              investment advice.
            </p>
          </div>

          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-4 border-t border-light-primary">
            <span className="font-body text-body-sm text-light-on-primary-container">
              © 2026 ArthaQuant Technologies Pvt. Ltd. All rights reserved.
            </span>
            <span className="font-body text-body-sm text-light-on-primary-container">
              Mumbai, India • NSE / BSE Market Data
            </span>
          </div>
        </div>
      </footer>
    </div>
  );
}
