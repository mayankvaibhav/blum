import Link from "next/link";
import { AppShell } from "@/components/AppShell";

const METRICS = [
  {
    name: "Performance in Returns (1M, 3M, 6M, 1Y, All Time)",
    desc: "Shows net realized P&L in INR and percentage return over rolling calendar windows derived from simulated historical trades, after deducting brokerage and statutory charges.",
  },
  {
    name: "Cumulative Return & CAGR %",
    desc: "Measures total compounded growth over the backtest span alongside annualized growth rate where the evaluation window covers sufficient trading days.",
  },
  {
    name: "Avg. Up Month & Avg. Down Month Return",
    desc: "Separates profitable calendar months from losing calendar months so you can evaluate upside consistency versus downside magnitude.",
  },
  {
    name: "5-Minute Equity Curve & Drawdown",
    desc: "Plots intraday 5-minute equity progression with entry/exit markers alongside peak-to-trough underwater drawdown percentages.",
  },
];

export default function PerformanceInsightsPage() {
  return (
    <AppShell>
      <div className="flex flex-col gap-8 py-4">
        <div className="flex flex-col gap-3 max-w-3xl">
          <span className="font-label text-label-md text-light-primary uppercase tracking-wider">
            Evaluation Framework
          </span>
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            Understanding Performance Insights
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant">
            Every published strategy is evaluated using historical NSE NIFTY 50
            and rolling options data. Metrics reflect past simulated outcomes
            only and are provided solely for independent user review.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {METRICS.map((m) => (
            <section
              key={m.name}
              className="p-6 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-2"
            >
              <h2 className="font-headline text-title-md text-light-on-surface">
                {m.name}
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant">
                {m.desc}
              </p>
            </section>
          ))}
        </div>

        <div>
          <Link
            href="/algorithms"
            className="inline-flex px-5 py-2.5 rounded-lg bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container"
          >
            Inspect Live Strategy Metrics
          </Link>
        </div>
      </div>
    </AppShell>
  );
}
