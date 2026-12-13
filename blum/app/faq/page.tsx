import Link from "next/link";
import { AppShell } from "@/components/AppShell";

const FAQS = [
  {
    q: "Does ArthaQuant provide investment advice or guaranteed returns?",
    a: "No. ArthaQuant provides software tools for quantitative research, backtesting, and self-directed order routing. Past simulated performance does not guarantee future results, and all trading decisions remain solely yours.",
  },
  {
    q: "Where does the historical backtest data come from?",
    a: "Backtests are run on historical 5-minute NIFTY 50 spot and rolling CE/PE option series retrieved from DhanHQ, including Indian brokerage, STT, exchange fees, GST, SEBI charges, stamp duty, and bid-ask slippage.",
  },
  {
    q: "Can I pause or stop automated orders at any time?",
    a: "Yes. You can deactivate any selected algorithm on the Algorithms page or revoke live authorization from your DhanHQ connection settings and the Orders page at any moment.",
  },
  {
    q: "Are naked option selling strategies allowed?",
    a: "No. All options-selling strategies on the platform use strictly defined-risk credit spreads paired with protective long legs.",
  },
  {
    q: "Who is responsible for capital allocation and trading outcomes?",
    a: "You retain full control and sole responsibility for your broker account, capital allocation, strategy selection, and resulting profits or losses.",
  },
];

export default function FaqPage() {
  return (
    <AppShell>
      <div className="flex flex-col gap-8 py-4">
        <div className="flex flex-col gap-3 max-w-3xl">
          <span className="font-label text-label-md text-light-primary uppercase tracking-wider">
            Evaluation FAQ
          </span>
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            Frequently Asked Questions
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant">
            Answers to common questions about strategy evaluation, risk
            controls, and self-directed broker connectivity.
          </p>
        </div>

        <div className="flex flex-col gap-4 max-w-4xl">
          {FAQS.map((item) => (
            <section
              key={item.q}
              className="p-6 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-2"
            >
              <h2 className="font-headline text-title-md text-light-on-surface">
                {item.q}
              </h2>
              <p className="font-body text-body-md text-light-on-surface-variant">
                {item.a}
              </p>
            </section>
          ))}
        </div>

        <div>
          <Link
            href="/risk-disclosures"
            className="inline-flex px-5 py-2.5 rounded-lg border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:border-light-primary"
          >
            Read Full Risk Disclosures
          </Link>
        </div>
      </div>
    </AppShell>
  );
}
