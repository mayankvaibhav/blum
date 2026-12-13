import Link from "next/link";
import { AppShell } from "@/components/AppShell";

const DISCLOSURES = [
  {
    title: "Derivatives & Options Market Risk",
    body: "Trading in equity index derivatives and options (CE/PE) involves substantial risk of loss and is not suitable for every market participant. Option premiums can decay rapidly or move sharply against open positions during intraday volatility.",
  },
  {
    title: "No Guarantee of Future Performance",
    body: "All equity curves, drawdown figures, win rates, and return metrics displayed on ArthaQuant are derived from historical simulations. Historical backtested results—whether in-sample or out-of-sample—do not guarantee future live trading returns.",
  },
  {
    title: "Independent User Responsibility",
    body: "ArthaQuant provides software tooling for quantitative research and self-directed order routing. No personalized investment advice, portfolio management, or fiduciary service is offered. Users independently decide whether to activate any strategy or connect a broker account and bear sole responsibility for all outcomes.",
  },
  {
    title: "Execution, Slippage & Connectivity Risks",
    body: "Live market execution is subject to exchange liquidity, bid-ask spreads, API latency, broker token validity, and regulatory margin changes, any of which may cause live fills to differ from historical simulations.",
  },
];

export default function RiskDisclosuresPage() {
  return (
    <AppShell>
      <div className="flex flex-col gap-8 py-4">
        <div className="flex flex-col gap-3 max-w-3xl">
          <span className="font-label text-label-md text-light-error uppercase tracking-wider">
            Compliance &amp; Disclosures
          </span>
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            Risk Disclosures
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant">
            Please review these market, simulation, and execution risks
            carefully before evaluating strategies or connecting your broker
            account.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {DISCLOSURES.map((d) => (
            <section
              key={d.title}
              className="p-6 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-2.5"
            >
              <h2 className="font-headline text-title-md text-light-on-surface">
                {d.title}
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant">
                {d.body}
              </p>
            </section>
          ))}
        </div>

        <div className="flex flex-wrap gap-3">
          <Link
            href="/terms"
            className="px-5 py-2.5 rounded-lg bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container"
          >
            Read Terms of Use
          </Link>
          <Link
            href="/backtest-methodology"
            className="px-5 py-2.5 rounded-lg border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:border-light-primary"
          >
            Backtest Methodology
          </Link>
        </div>
      </div>
    </AppShell>
  );
}
