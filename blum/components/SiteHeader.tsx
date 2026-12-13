"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useState } from "react";
import { useAuth } from "@/providers/AuthProvider";

const NAV_ITEMS = [
  { href: "/", label: "Overview" },
  { href: "/algorithms", label: "Algorithms" },
  { href: "/connect-dhan", label: "Connect DhanHQ" },
  { href: "/orders", label: "Orders & Positions" },
  { href: "/profile", label: "Profile & Consents" },
];

export function SiteHeader() {
  const pathname = usePathname();
  const router = useRouter();
  const { user, brokers, loading, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const activeBroker = brokers[0];
  const isLive = Boolean(activeBroker?.is_live_authorized);
  const isVerified = activeBroker?.connection_status === "verified";

  async function handleLogout() {
    await logout();
    setMobileOpen(false);
    router.push("/login");
  }

  return (
    <header className="sticky top-0 z-40 bg-light-surface-container-lowest border-b border-light-outline-variant">
      <div className="max-w-[1240px] mx-auto px-6 h-16 flex items-center justify-between gap-4">
        <Link href="/" className="flex items-center gap-2.5 shrink-0">
          <svg width="30" height="30" viewBox="0 0 32 32" fill="none" aria-hidden="true">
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
          <span className="font-title text-title-lg text-light-primary tracking-tight whitespace-nowrap">
            ArthaQuant
          </span>
        </Link>

        <nav aria-label="Primary navigation" className="hidden lg:flex items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`px-3 py-2 rounded-lg font-label text-label-md whitespace-nowrap transition-colors duration-state-change ${
                  active
                    ? "bg-light-surface-container-low text-light-primary"
                    : "text-light-on-surface-variant hover:text-light-primary hover:bg-light-surface-container-low/60"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="flex items-center gap-2.5 shrink-0">
          {loading ? (
            <div className="h-9 w-24 rounded-lg bg-light-surface-container-low animate-pulse" />
          ) : user ? (
            <>
              <div className="hidden xl:flex items-center gap-2 px-3 py-1.5 rounded-full border border-light-outline-variant bg-light-surface-container-low whitespace-nowrap">
                <span
                  className={`w-2 h-2 rounded-full shrink-0 ${
                    isLive
                      ? "bg-success"
                      : isVerified
                      ? "bg-accent-blue"
                      : "bg-warning"
                  }`}
                />
                <span className="font-mono text-mono-sm text-light-on-surface">
                  {isLive ? "LIVE AUTOMATED" : "Paper Mode"} •{" "}
                  {activeBroker
                    ? `Dhan ${activeBroker.client_id_masked}`
                    : "Dhan: Not Connected"}
                </span>
              </div>
              <button
                type="button"
                onClick={() => void handleLogout()}
                className="px-3.5 py-2 rounded-lg border border-light-outline-variant bg-light-surface-container-lowest font-label text-label-md text-light-primary hover:bg-light-surface-container-low transition-colors whitespace-nowrap"
              >
                Sign Out
              </button>
            </>
          ) : (
            <Link
              href="/login"
              className="px-4 py-2 rounded-lg bg-light-primary text-light-on-primary font-label text-label-md hover:bg-light-primary-container transition-colors whitespace-nowrap"
            >
              Sign In
            </Link>
          )}

          <button
            type="button"
            aria-label="Toggle navigation menu"
            aria-expanded={mobileOpen}
            onClick={() => setMobileOpen((prev) => !prev)}
            className="lg:hidden inline-flex items-center justify-center w-9 h-9 rounded-lg border border-light-outline-variant text-light-on-surface hover:bg-light-surface-container-low"
          >
            <span className="material-symbols-outlined text-[20px]" aria-hidden="true">
              {mobileOpen ? "close" : "menu"}
            </span>
          </button>
        </div>
      </div>

      {mobileOpen && (
        <nav
          aria-label="Mobile navigation"
          className="lg:hidden border-t border-light-outline-variant bg-light-surface-container-lowest px-6 py-3 flex flex-col gap-1"
        >
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className={`px-3 py-2 rounded-lg font-label text-label-md ${
                  active
                    ? "bg-light-surface-container-low text-light-primary"
                    : "text-light-on-surface-variant hover:text-light-primary"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
      )}
    </header>
  );
}
