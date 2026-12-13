"use client";

import { SiteHeader } from "@/components/SiteHeader";

export function AppShell({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen flex flex-col bg-light-surface text-light-on-surface">
      <SiteHeader />
      <main className="flex-1 max-w-[1240px] w-full mx-auto px-6 py-8">
        {children}
      </main>
    </div>
  );
}
