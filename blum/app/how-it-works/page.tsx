import Link from "next/link";
import { AppShell } from "@/components/AppShell";

const STEPS = [
  {
    step: "01",
    title: "Review Historical Backtests",
    body: "Inspect 5-minute equity curves, drawdown profiles, and rolling return metrics for each published strategy before making any decision.",
  },
  {
    step: "02",
    title: "Connect Your Own Broker Account",
    body: "Authenticate your personal DhanHQ account via OAuth so credentials remain isolated and under your direct control.",
  },
  {
    step: "03",
    title: "Select & Authorize Execution",
    body: "Choose which strategies to activate and manage your own authorization status. All execution remains subject to centralized risk limits and your explicit consent.",
  },
  {
    step: "04",
    title: "Monitor Orders & Risk Decisions",
    body: "Track every order, fill, and risk-check decision in real time from the Orders workspace, and pause or revoke authorization at any time.",
  },
];

export default function HowItWorksPage() {
  return (
    <AppShell>
      <div className="flex flex-col gap-8 py-4">
        <div className="flex flex-col gap-3 max-w-3xl">
          <span className="font-label text-label-md text-light-primary uppercase tracking-wider">
            Workflow Overview
          </span>
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            How ArthaQuant Works
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant">
            A self-directed workflow from historical strategy evaluation to
            user-authorized broker execution.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {STEPS.map((s) => (
            <section
              key={s.step}
              className="p-6 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-2.5"
            >
              <span className="font-mono text-mono-sm text-light-primary">
                STEP {s.step}
              </span>
              <h2 className="font-headline text-title-md text-light-on-surface">
                {s.title}
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant">
                {s.body}
              </p>
            </section>
          ))}
        </div>

        <div className="flex flex-wrap gap-3">
          <Link
            href="/algorithms"
            className="px-5 py-2.5 rounded-lg bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container"
          >
            Explore Algorithms
          </Link>
          <Link
            href="/connect-dhan"
            className="px-5 py-2.5 rounded-lg border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:border-light-primary"
          >
            Connect DhanHQ
          </Link>
        </div>
      </div>
    </AppShell>
  );
}
