import Link from "next/link";
import { AppShell } from "@/components/AppShell";

const PILLARS = [
  {
    title: "Strictly Causal Indicators (Zero Look-Ahead Bias)",
    body: "All moving averages, RSI, ATR, +DI/-DI, VWAP, Bollinger bandwidth, and regime classifications are computed using strictly causal windows up to bar t, never future bars.",
  },
  {
    title: "Realistic Indian Statutory Costs & Slippage",
    body: "Every simulated trade deducts brokerage, Securities Transaction Tax (STT), NSE exchange transaction charges, GST, SEBI turnover fees, stamp duty, and bid-ask spread slippage.",
  },
  {
    title: "Chronological Walk-Forward Validation",
    body: "Strategies are evaluated chronologically across in-sample and untouched out-of-sample periods to detect parameter overfitting before any deployment consideration.",
  },
  {
    title: "Intraday Square-Off & Defined Risk",
    body: "All intraday positions are squared off by 15:15 IST. Options-selling strategies use defined-risk credit spreads only, with maximum loss calculated prior to entry.",
  },
];

export default function BacktestMethodologyPage() {
  return (
    <AppShell>
      <div className="flex flex-col gap-8 py-4">
        <div className="flex flex-col gap-3 max-w-3xl">
          <span className="font-label text-label-md text-light-primary uppercase tracking-wider">
            Quantitative Standards
          </span>
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            Backtest Methodology
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant">
            How historical simulations are constructed on 5-minute NSE NIFTY 50
            spot and rolling options data.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {PILLARS.map((p) => (
            <section
              key={p.title}
              className="p-6 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-2.5"
            >
              <h2 className="font-headline text-title-md text-light-on-surface">
                {p.title}
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant">
                {p.body}
              </p>
            </section>
          ))}
        </div>

        <div>
          <Link
            href="/algorithms"
            className="inline-flex px-5 py-2.5 rounded-lg bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container"
          >
            View Published Backtests
          </Link>
        </div>
      </div>
    </AppShell>
  );
}
