import React from "react";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { setStoredTokens } from "@/lib/api";
import { AuthProvider, useAuth } from "@/providers/AuthProvider";
import { appStore } from "@/store";
import { invalidateAuth } from "@/store/authSlice";
import ConnectDhanPage from "@/app/connect-dhan/page";
import AlgorithmsPage from "@/app/algorithms/page";
import OrdersPage from "@/app/orders/page";
import LoginPage from "@/app/login/page";

const replaceMock = vi.fn();
const pushMock = vi.fn();
const mockRouter = { replace: replaceMock, push: pushMock };

vi.mock("next/navigation", () => ({
  useRouter: () => mockRouter,
  usePathname: () => "/connect-dhan",
}));

function jsonResponse(status: number, data: unknown) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

function AuthProbe() {
  const { user, brokerError, loading } = useAuth();
  if (loading) return <div>loading</div>;
  return (
    <div>
      <span data-testid="user-email">{user?.email || "none"}</span>
      <span data-testid="broker-error">{brokerError || "ok"}</span>
    </div>
  );
}

describe("AuthProvider & portal pages resilience", () => {
  beforeEach(() => {
    appStore.dispatch(invalidateAuth());
    window.localStorage.clear();
    window.history.replaceState({}, "", "/");
    replaceMock.mockReset();
    pushMock.mockReset();
    vi.restoreAllMocks();
  });

  afterEach(() => {
    cleanup();
  });

  it("keeps user authenticated when broker-account API fails", async () => {
    setStoredTokens("valid-access", "valid-refresh");

    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/auth/me")) {
          return jsonResponse(200, {
            id: "u1",
            email: "trader@example.com",
            is_active: true,
            is_verified: true,
            account_status: "active",
            roles: ["customer"],
            permissions: [],
            last_login_at: null,
            created_at: "2026-01-01T00:00:00Z",
          });
        }
        if (url.endsWith("/brokers/accounts")) {
          return jsonResponse(503, {
            code: "BROKER_UNAVAILABLE",
            message: "Broker service temporarily unavailable",
          });
        }
        return jsonResponse(404, {});
      })
    );

    render(
      <AuthProvider>
        <AuthProbe />
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByTestId("user-email").textContent).toBe("trader@example.com");
    });
    expect(screen.getByTestId("broker-error").textContent).toBe(
      "Broker service temporarily unavailable"
    );
    expect(window.localStorage.getItem("aq_access_token")).toBe("valid-access");
  });

  it("processes Dhan OAuth tokenId only once under React.StrictMode", async () => {
    setStoredTokens("valid-access", "valid-refresh");
    window.history.replaceState({}, "", "/connect-dhan?tokenId=single-use-tok-123");

    let oauthCallbackCount = 0;
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/auth/me")) {
          return jsonResponse(200, {
            id: "u1",
            email: "trader@example.com",
            is_active: true,
            is_verified: true,
            account_status: "active",
            roles: ["customer"],
            permissions: [],
            last_login_at: null,
            created_at: "2026-01-01T00:00:00Z",
          });
        }
        if (url.endsWith("/brokers/accounts")) {
          return jsonResponse(200, []);
        }
        if (url.endsWith("/customers/me/consents")) {
          return jsonResponse(200, []);
        }
        if (url.endsWith("/brokers/dhan/oauth/callback")) {
          oauthCallbackCount += 1;
          return jsonResponse(200, {
            id: "b1",
            broker_name: "dhan",
            client_id_masked: "******8877",
            connection_status: "verified",
            is_live_authorized: false,
            consent_verified: false,
            regulatory_approved: false,
            last_verified_at: null,
            created_at: "2026-01-01T00:00:00Z",
          });
        }
        return jsonResponse(404, {});
      })
    );

    render(
      <React.StrictMode>
        <AuthProvider>
          <ConnectDhanPage />
        </AuthProvider>
      </React.StrictMode>
    );

    await waitFor(() => {
      expect(
        screen.getByText("DhanHQ account connected and verified via OAuth login.")
      ).toBeTruthy();
    });
    expect(oauthCallbackCount).toBe(1);
  });

  it("displays error state and retry button on Algorithms and Orders pages when APIs fail", async () => {
    setStoredTokens("valid-access", "valid-refresh");

    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/auth/me")) {
          return jsonResponse(200, {
            id: "u1",
            email: "trader@example.com",
            is_active: true,
            is_verified: true,
            account_status: "active",
            roles: ["customer"],
            permissions: [],
            last_login_at: null,
            created_at: "2026-01-01T00:00:00Z",
          });
        }
        if (url.endsWith("/brokers/accounts")) {
          return jsonResponse(200, []);
        }
        if (url.includes("/algorithms/")) {
          return jsonResponse(500, {
            code: "ALGO_ERR",
            message: "Algorithms service failed",
          });
        }
        if (url.endsWith("/orders/") || url.endsWith("/positions/")) {
          return jsonResponse(500, {
            code: "EXEC_ERR",
            message: "Execution query failed",
          });
        }
        return jsonResponse(404, {});
      })
    );

    render(
      <AuthProvider>
        <AlgorithmsPage />
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Algorithms service failed")).toBeTruthy();
    });
    expect(screen.getByRole("button", { name: "Retry" })).toBeTruthy();

    cleanup();

    render(
      <AuthProvider>
        <OrdersPage />
      </AuthProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Execution query failed")).toBeTruthy();
    });
    expect(screen.getByRole("button", { name: "Retry" })).toBeTruthy();
  });

  it("shows Sign Out in SiteHeader and redirects /login when user is already authenticated", async () => {
    setStoredTokens("valid-access", "valid-refresh");

    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.endsWith("/auth/me")) {
          return jsonResponse(200, {
            id: "u1",
            email: "trader@example.com",
            is_active: true,
            is_verified: true,
            account_status: "active",
            roles: ["customer"],
            permissions: [],
            last_login_at: null,
            created_at: "2026-01-01T00:00:00Z",
          });
        }
        if (url.endsWith("/brokers/accounts")) {
          return jsonResponse(200, []);
        }
        return jsonResponse(404, {});
      })
    );

    render(
      <AuthProvider>
        <LoginPage />
      </AuthProvider>
    );

    await waitFor(() => {
      expect(replaceMock).toHaveBeenCalledWith("/algorithms");
    });
    expect(screen.getByRole("button", { name: "Sign Out" })).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Sign In" })).toBeNull();
  });
});
