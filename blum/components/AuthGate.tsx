"use client";

import Link from "next/link";
import { useAuth } from "@/providers/AuthProvider";

interface AuthGateProps {
  message: string;
  children: React.ReactNode;
}

export function AuthGate({ message, children }: AuthGateProps) {
  const { loading, isAuthenticated } = useAuth();

  if (loading) {
    return (
      <div className="p-8 bg-light-surface-container-lowest border border-light-outline-variant rounded-md text-center font-body text-body-md text-light-on-surface-variant">
        Verifying your session...
      </div>
    );
  }

  if (!isAuthenticated) {
    return (
      <div className="bg-light-surface-container-lowest border border-light-outline-variant rounded-md p-8 text-center flex flex-col items-center gap-4">
        <p className="font-title text-title-md text-light-on-surface">{message}</p>
        <Link
          href="/login"
          className="px-5 py-2.5 rounded bg-light-primary text-light-on-primary font-label text-label-lg hover:bg-light-primary-container transition-colors"
        >
          Sign In / Register
        </Link>
      </div>
    );
  }

  return <>{children}</>;
}
