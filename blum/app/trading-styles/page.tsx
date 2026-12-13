import Link from "next/link";
import { AppShell } from "@/components/AppShell";

const STYLES = [
  {
    title: "VWAP Trend Continuation (Options Buying)",
    engine: "Engine A • NIFTY 50 Intraday",
    summary:
      "Tracks intraday institutional volume-weighted average price (VWAP) alignment with causal EMA trend filters, selecting liquid ATM/slight-ITM CE or PE contracts with predefined stop-loss and end-of-day square-off.",
  },
  {
    title: "Momentum & Channel Breakouts (Options Buying)",
    engine: "Engine A • NIFTY 50 Intraday",
    summary:
      "Evaluates directional momentum bursts using RSI, Directional Movement (+DI/-DI), and EMA high/low channels across 5-minute NIFTY 50 bars with strict intraday exit controls.",
  },
  {
    title: "Volatility & Liquidity Burst Grids (Options Buying)",
    engine: "Engine A • NIFTY 50 Intraday",
    summary:
      "Detects rapid ATR expansion and implied-volatility shifts, applying fixed-fractional tranche sizing, scaled partial profit targets, and consecutive-loss circuit breakers.",
  },
  {
    title: "Defined-Risk Credit Spreads (Options Selling)",
    engine: "Engine B • NIFTY 50 Intraday",
    summary:
      "Constructs hedged Bull Put and Bear Call spreads with protective long wings so maximum loss and margin impact are strictly capped before order placement. Naked option selling is never permitted.",
  },
];

export default function TradingStylesPage() {
  return (
    <AppShell>
      <div className="flex flex-col gap-8 py-4">
        <div className="flex flex-col gap-3 max-w-3xl">
          <span className="font-label text-label-md text-light-primary uppercase tracking-wider">
            Platform Architecture
          </span>
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            Trading Styles &amp; Strategy Engines
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant">
            ArthaQuant organizes quantitative research into independent, rule-based
            intraday NIFTY 50 options engines. All strategies are software tools
            for independent evaluation; users choose whether to inspect, test, or
            connect their own broker accounts at their sole discretion.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {STYLES.map((s) => (
            <section
              key={s.title}
              className="p-6 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-3"
            >
              <span className="font-mono text-mono-sm text-light-primary">
                {s.engine}
              </span>
              <h2 className="font-headline text-title-md text-light-on-surface">
                {s.title}
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant">
                {s.summary}
              </p>
            </section>
          ))}
        </div>

        <div className="flex flex-wrap gap-3">
          <Link
            href="/algorithms"
            className="px-5 py-2.5 rounded-lg bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container"
          >
            Browse Published Algorithms
          </Link>
          <Link
            href="/backtest-methodology"
            className="px-5 py-2.5 rounded-lg border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:border-light-primary"
          >
            Read Backtest Methodology
          </Link>
        </div>
      </div>
    </AppShell>
  );
}
