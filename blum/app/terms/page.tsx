import Link from "next/link";
import { AppShell } from "@/components/AppShell";

const CLAUSES = [
  {
    title: "1. Software Tooling Scope",
    body: "ArthaQuant provides quantitative research, historical backtesting, and self-directed broker-integration software. Nothing on this platform constitutes investment advice, research analyst recommendations, or portfolio management.",
  },
  {
    title: "2. User Discretion & Responsibility",
    body: "All decisions to evaluate strategies, connect a broker account, activate automated execution, or allocate capital are made independently by the user. Users assume full responsibility for all orders placed through their connected accounts and any resulting financial gains or losses.",
  },
  {
    title: "3. Broker Connectivity & Credentials",
    body: "Users are responsible for maintaining valid broker permissions, sufficient margin, and compliance with applicable exchange and broker rules. Broker OAuth tokens are encrypted at rest and used solely to execute user-authorized requests.",
  },
  {
    title: "4. Intellectual Property",
    body: "All proprietary strategy implementations, risk models, and software interfaces remain the exclusive property of ArthaQuant Technologies Pvt. Ltd. Reverse engineering, scraping, or unauthorized redistribution is prohibited.",
  },
  {
    title: "5. Limitation of Liability",
    body: "The platform is provided on an 'as is' and 'as available' basis without warranties of profitability, uninterrupted market data, or exchange connectivity. ArthaQuant shall not be liable for trading losses, missed fills, or third-party broker downtime.",
  },
];

export default function TermsOfUsePage() {
  return (
    <AppShell>
      <div className="flex flex-col gap-8 py-4">
        <div className="flex flex-col gap-3 max-w-3xl">
          <span className="font-label text-label-md text-light-primary uppercase tracking-wider">
            Legal &amp; Compliance
          </span>
          <h1 className="font-headline text-headline-lg text-light-on-surface">
            Terms of Use
          </h1>
          <p className="font-body text-body-lg text-light-on-surface-variant">
            Terms governing access to ArthaQuant&apos;s research, backtesting,
            and self-directed execution software.
          </p>
        </div>

        <div className="flex flex-col gap-4 max-w-4xl">
          {CLAUSES.map((c) => (
            <section
              key={c.title}
              className="p-6 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant flex flex-col gap-2"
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
            Risk Disclosures
          </Link>
          <Link
            href="/"
            className="px-5 py-2.5 rounded-lg border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-lg text-light-on-surface hover:border-light-primary"
          >
            Return Home
          </Link>
        </div>
      </div>
    </AppShell>
  );
}
