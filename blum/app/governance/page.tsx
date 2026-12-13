import Link from "next/link";
import { AppShell } from "@/components/AppShell";

const CONTROLS = [
  {
    title: "Centralized Pre-Trade Risk Engine",
    body: "Every order intent passes through independent risk checks—including per-trade risk caps, daily loss limits, maximum open positions, liquidity/spread filters, and an immediate emergency kill switch—before reaching any broker adapter.",
  },
  {
    title: "Immutable Strategy Versioning",
    body: "Published algorithm versions are tracked with immutable configuration snapshots and historical backtest runs. Proprietary strategy rules and internal parameters are isolated from customer-facing endpoints.",
  },
  {
    title: "Explicit User Control & Broker Isolation",
    body: "Broker credentials are encrypted at rest and scoped per user. No automated execution occurs unless a user explicitly connects their own broker account, activates a strategy, and maintains their own authorization.",
  },
  {
    title: "Software Tooling, Not Advisory",
    body: "ArthaQuant operates strictly as a quantitative research and execution-tooling platform. It does not provide personalized investment advice, portfolio management, or guaranteed financial outcomes.",
  },
];

export default function GovernancePage() {
  return (
    <AppShell>
      <div className="flex flex-col gap-8 py-4">
        <div className="flex flex-col gap-3 max-w-3xl">
          <span className="font-label text-label-md text-light-primary uppercase tracking-wider">
            Platform Governance
          </span>
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            Risk Controls &amp; Operational Governance
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant">
            How ArthaQuant structures software-level risk guardrails, audit
            logging, and user-controlled broker connectivity.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {CONTROLS.map((c) => (
            <section
              key={c.title}
              className="p-6 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-2.5"
            >
              <h2 className="font-headline text-title-md text-light-on-surface">
                {c.title}
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant">
                {c.body}
              </p>
            </section>
          ))}
        </div>

        <div className="flex flex-wrap gap-3">
          <Link
            href="/risk-disclosures"
            className="px-5 py-2.5 rounded-lg bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container"
          >
            View Risk Disclosures
          </Link>
          <Link
            href="/terms"
            className="px-5 py-2.5 rounded-lg border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:border-light-primary"
          >
            Terms of Use
          </Link>
        </div>
      </div>
    </AppShell>
  );
}
