import { beforeEach, describe, expect, it, vi } from "vitest";
import {
  api,
  ApiError,
  getStoredTokens,
  setStoredTokens,
  subscribeAuthInvalidated,
} from "@/lib/api";

function jsonResponse(status: number, data: unknown) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("lib/api.ts concurrent 401 refresh handling", () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it("sends only one /auth/refresh for multiple simultaneous 401 responses and retries all callers", async () => {
    setStoredTokens("expired-access", "valid-refresh-1");

    let refreshCount = 0;
    const fetchMock = vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      const authHeader = new Headers(init?.headers).get("Authorization");

      if (url.endsWith("/auth/refresh")) {
        refreshCount += 1;
        await new Promise((r) => setTimeout(r, 20));
        return jsonResponse(200, {
          access_token: "fresh-access",
          refresh_token: "fresh-refresh-2",
        });
      }

      if (authHeader === "Bearer expired-access") {
        return jsonResponse(401, { code: "TOKEN_EXPIRED", message: "Expired" });
      }

      if (authHeader === "Bearer fresh-access") {
        if (url.endsWith("/orders/")) {
          return jsonResponse(200, { items: [], total: 0, page: 1, page_size: 20 });
        }
        if (url.endsWith("/positions/")) {
          return jsonResponse(200, { items: [], total: 0, page: 1, page_size: 20 });
        }
        if (url.endsWith("/auth/me")) {
          return jsonResponse(200, {
            id: "u1",
            email: "a@example.com",
            is_active: true,
            is_verified: true,
            account_status: "active",
            roles: ["customer"],
            permissions: [],
            last_login_at: null,
            created_at: "2026-01-01T00:00:00Z",
          });
        }
      }

      return jsonResponse(500, { code: "UNEXPECTED", message: "Unexpected" });
    });

    vi.stubGlobal("fetch", fetchMock);

    const [orders, positions, me] = await Promise.all([
      api.listOrders(),
      api.listPositions(),
      api.getMe(),
    ]);

    expect(refreshCount).toBe(1);
    expect(orders.items).toEqual([]);
    expect(positions.items).toEqual([]);
    expect(me.email).toBe("a@example.com");
    expect(getStoredTokens()).toEqual({
      accessToken: "fresh-access",
      refreshToken: "fresh-refresh-2",
    });
  });

  it("clears tokens and notifies listeners when refresh fails", async () => {
    setStoredTokens("expired-access", "revoked-refresh");

    const invalidated = vi.fn();
    const unsubscribe = subscribeAuthInvalidated(invalidated);

    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/auth/refresh")) {
        return jsonResponse(401, {
          code: "TOKEN_REUSE_DETECTED",
          message: "Revoked",
        });
      }
      return jsonResponse(401, { code: "TOKEN_EXPIRED", message: "Expired" });
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(Promise.all([api.listOrders(), api.listPositions()])).rejects.toBeInstanceOf(
      ApiError
    );

    expect(invalidated).toHaveBeenCalled();
    expect(getStoredTokens()).toEqual({ accessToken: null, refreshToken: null });
    unsubscribe();
  });

  it("does not enter an infinite refresh loop when retried request also returns 401", async () => {
    setStoredTokens("expired-access", "valid-refresh");

    let refreshCount = 0;
    let meCalls = 0;
    const invalidated = vi.fn();
    const unsubscribe = subscribeAuthInvalidated(invalidated);

    const fetchMock = vi.fn(async (input: RequestInfo | URL) => {
      const url = String(input);
      if (url.endsWith("/auth/refresh")) {
        refreshCount += 1;
        return jsonResponse(200, {
          access_token: "still-rejected-access",
          refresh_token: "refresh-2",
        });
      }
      if (url.endsWith("/auth/me")) {
        meCalls += 1;
        return jsonResponse(401, { code: "TOKEN_REVOKED", message: "Revoked" });
      }
      return jsonResponse(500, {});
    });
    vi.stubGlobal("fetch", fetchMock);

    await expect(api.getMe()).rejects.toMatchObject({ status: 401 });
    expect(refreshCount).toBe(1);
    expect(meCalls).toBe(2); // Initial + single retry
    expect(invalidated).toHaveBeenCalledTimes(1);
    expect(getStoredTokens()).toEqual({ accessToken: null, refreshToken: null });
    unsubscribe();
  });
});
