export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1";

const ACCESS_TOKEN_KEY = "aq_access_token";
const REFRESH_TOKEN_KEY = "aq_refresh_token";

type AuthInvalidatedListener = () => void;
const authInvalidatedListeners = new Set<AuthInvalidatedListener>();
let inFlightRefresh: Promise<boolean> | null = null;

export function subscribeAuthInvalidated(listener: AuthInvalidatedListener): () => void {
  authInvalidatedListeners.add(listener);
  return () => {
    authInvalidatedListeners.delete(listener);
  };
}

function notifyAuthInvalidated() {
  for (const listener of authInvalidatedListeners) {
    listener();
  }
}

export class ApiError extends Error {
  status: number;
  code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

export function getStoredTokens() {
  if (typeof window === "undefined") {
    return { accessToken: null, refreshToken: null };
  }
  return {
    accessToken: window.localStorage.getItem(ACCESS_TOKEN_KEY),
    refreshToken: window.localStorage.getItem(REFRESH_TOKEN_KEY),
  };
}

export function setStoredTokens(accessToken: string, refreshToken: string) {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(ACCESS_TOKEN_KEY, accessToken);
  window.localStorage.setItem(REFRESH_TOKEN_KEY, refreshToken);
}

export function clearStoredTokens() {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(ACCESS_TOKEN_KEY);
  window.localStorage.removeItem(REFRESH_TOKEN_KEY);
}

async function refreshAccessToken(): Promise<boolean> {
  if (inFlightRefresh) {
    return inFlightRefresh;
  }

  inFlightRefresh = (async () => {
    const { refreshToken } = getStoredTokens();
    if (!refreshToken) {
      clearStoredTokens();
      notifyAuthInvalidated();
      return false;
    }

    try {
      const refreshed = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
      if (!refreshed.ok) {
        clearStoredTokens();
        notifyAuthInvalidated();
        return false;
      }

      const data = (await refreshed.json()) as {
        access_token: string;
        refresh_token: string;
      };
      setStoredTokens(data.access_token, data.refresh_token);
      return true;
    } catch {
      clearStoredTokens();
      notifyAuthInvalidated();
      return false;
    } finally {
      inFlightRefresh = null;
    }
  })();

  return inFlightRefresh;
}

async function rawFetch<T>(
  path: string,
  options: RequestInit = {},
  retryOnAuth = true
): Promise<T> {
  const { accessToken, refreshToken } = getStoredTokens();
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type") && options.body) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${accessToken}`);
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (res.status === 401 && path !== "/auth/refresh" && path !== "/auth/login") {
    if (retryOnAuth && refreshToken) {
      const refreshed = await refreshAccessToken();
      if (refreshed) {
        return rawFetch<T>(path, options, false);
      }
    } else {
      clearStoredTokens();
      notifyAuthInvalidated();
    }
  }

  if (res.status === 204) {
    return undefined as T;
  }

  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new ApiError(
      res.status,
      body.code || "API_ERROR",
      body.message || "Request failed"
    );
  }
  return body as T;
}

export interface UserMe {
  id: string;
  email: string;
  is_active: boolean;
  is_verified: boolean;
  account_status: string;
  roles: string[];
  permissions: string[];
  last_login_at: string | null;
  created_at: string;
}

export interface CustomerProfile {
  id: string;
  user_id: string;
  full_name: string;
  phone: string | null;
  kyc_status: string;
  created_at: string;
  updated_at: string;
}

export interface ConsentRecord {
  id: string;
  consent_type: string;
  version: string;
  accepted_at: string;
}

export interface CustomerAlgorithm {
  id: string;
  code: string;
  name: string;
  description: string;
  instrument_category: string;
  exchange: string;
  trading_style: string;
  risk_classification: string;
  capital_requirement: string;
  supported_timeframe: string;
}

export interface CustomerBacktestSummary {
  backtest_id: string;
  algorithm_id: string;
  version: string;
  timeframe: string;
  start_date: string;
  end_date: string;
  initial_capital: string;
  total_trades: number;
  win_rate_pct: string;
  net_return_pct: string;
  net_pnl: string;
  max_drawdown_pct: string;
  avg_pnl: string;
  risk_reward_ratio: string;
  is_out_of_sample: boolean;
  disclaimer: string;
}

export interface EquityCurvePoint {
  time: string;
  equity: string;
  drawdown_pct: string;
  daily_pnl: string;
}

export interface CustomerBacktestCurve {
  backtest_id: string;
  algorithm_id: string;
  version: string;
  start_date: string;
  end_date: string;
  initial_capital: string;
  points: EquityCurvePoint[];
  disclaimer: string;
}

export interface BacktestTradeItem {
  id: string;
  side: string;
  quantity: number;
  entry_time: string;
  exit_time: string;
  entry_price: string;
  exit_price: string;
  gross_pnl: string;
  total_charges: string;
  slippage_cost: string;
  net_pnl: string;
}

export interface AlgorithmSubscription {
  id: string;
  user_id: string;
  algorithm_id: string;
  is_active: boolean;
  lot_multiplier: number;
}

export interface CapitalTierSummary {
  tier_id: string;
  label: string;
  capital_inr: string;
  max_risk_per_trade_inr: string;
  max_daily_loss_inr: string;
  max_margin_utilization_pct: string;
  max_open_positions: number;
  max_trades_per_day: number;
  consecutive_loss_limit: number;
  eligible_engines: string[];
  eod_square_off_ist: string;
}

export interface BrokerAccount {
  id: string;
  broker_name: string;
  client_id_masked: string;
  connection_status: string;
  is_live_authorized: boolean;
  consent_verified: boolean;
  regulatory_approved: boolean;
  last_verified_at: string | null;
  created_at: string;
}

export interface OrderItem {
  id: string;
  algorithm_version_id: string;
  instrument_id: string;
  execution_mode: string;
  side: string;
  order_type: string;
  quantity: number;
  filled_quantity: number;
  average_fill_price: string | null;
  status: string;
  broker_order_id: string | null;
  rejection_reason: string | null;
  created_at: string;
}

export interface PositionItem {
  id: string;
  algorithm_version_id: string;
  instrument_id: string;
  execution_mode: string;
  net_quantity: number;
  average_entry_price: string;
  realized_pnl: string;
  status: string;
  updated_at: string;
}

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
}

export const api = {
  register(payload: {
    email: string;
    password: string;
    full_name: string;
    phone?: string;
  }) {
    return rawFetch<{
      user_id: string;
      email: string;
      is_verified: boolean;
      verification_token?: string | null;
    }>("/auth/register", { method: "POST", body: JSON.stringify(payload) });
  },

  login(payload: { email: string; password: string }) {
    return rawFetch<{
      access_token: string;
      refresh_token: string;
      expires_in: number;
    }>("/auth/login", { method: "POST", body: JSON.stringify(payload) });
  },

  verifyEmail(token: string) {
    return rawFetch<{ message: string }>("/auth/verify-email", {
      method: "POST",
      body: JSON.stringify({ token }),
    });
  },

  async logout() {
    const { refreshToken } = getStoredTokens();
    try {
      await rawFetch<{ message: string }>("/auth/logout", {
        method: "POST",
        body: JSON.stringify({ refresh_token: refreshToken }),
      });
    } finally {
      clearStoredTokens();
    }
  },

  getMe() {
    return rawFetch<UserMe>("/auth/me");
  },

  getProfile() {
    return rawFetch<CustomerProfile>("/customers/me/profile");
  },

  updateProfile(payload: { full_name?: string; phone?: string }) {
    return rawFetch<CustomerProfile>("/customers/me/profile", {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  listConsents() {
    return rawFetch<ConsentRecord[]>("/customers/me/consents");
  },

  acceptConsent(payload: { consent_type: string; version: string }) {
    return rawFetch<ConsentRecord>("/customers/me/consents", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  listAlgorithms(params?: {
    exchange?: string;
    instrument_category?: string;
    risk_classification?: string;
  }) {
    const qs = new URLSearchParams();
    if (params?.exchange) qs.set("exchange", params.exchange);
    if (params?.instrument_category)
      qs.set("instrument_category", params.instrument_category);
    if (params?.risk_classification)
      qs.set("risk_classification", params.risk_classification);
    const suffix = qs.toString() ? `?${qs.toString()}` : "";
    return rawFetch<Paginated<CustomerAlgorithm>>(`/algorithms/${suffix}`);
  },

  getAlgorithm(algorithmId: string) {
    return rawFetch<CustomerAlgorithm>(`/algorithms/${algorithmId}`);
  },

  getAlgorithmBacktestSummary(algorithmId: string) {
    return rawFetch<CustomerBacktestSummary>(
      `/algorithms/${algorithmId}/backtest-summary`
    );
  },

  getAlgorithmEquityCurve(algorithmId: string) {
    return rawFetch<CustomerBacktestCurve>(
      `/algorithms/${algorithmId}/equity-curve`
    );
  },

  getAlgorithmBacktestTrades(algorithmId: string) {
    return rawFetch<BacktestTradeItem[]>(
      `/algorithms/${algorithmId}/backtest-trades`
    );
  },

  listMySubscriptions() {
    return rawFetch<AlgorithmSubscription[]>("/algorithms/subscriptions/me");
  },

  subscribeAlgorithm(algorithmId: string) {
    return rawFetch<AlgorithmSubscription>(`/algorithms/${algorithmId}/subscribe`, {
      method: "POST",
    });
  },

  unsubscribeAlgorithm(algorithmId: string) {
    return rawFetch<void>(`/algorithms/${algorithmId}/subscribe`, {
      method: "DELETE",
    });
  },

  listCapitalTiers() {
    return rawFetch<CapitalTierSummary[]>("/algorithms/capital-tiers");
  },

  listBrokerAccounts() {
    return rawFetch<BrokerAccount[]>("/brokers/accounts");
  },

  connectDhan(payload: { client_id: string; access_token: string }) {
    return rawFetch<BrokerAccount>("/brokers/connect", {
      method: "POST",
      body: JSON.stringify({ broker_name: "dhan", ...payload }),
    });
  },

  startDhanOAuth(clientId: string) {
    return rawFetch<{ consent_app_id: string; login_url: string }>(
      "/brokers/dhan/oauth/start",
      {
        method: "POST",
        body: JSON.stringify({ client_id: clientId }),
      }
    );
  },

  completeDhanOAuth(tokenId: string) {
    return rawFetch<BrokerAccount>("/brokers/dhan/oauth/callback", {
      method: "POST",
      body: JSON.stringify({ token_id: tokenId }),
    });
  },

  verifyBrokerAccount(accountId: string) {
    return rawFetch<{
      account_id: string;
      connected: boolean;
      connection_status: string;
    }>(`/brokers/accounts/${accountId}/verify`, { method: "POST" });
  },

  authorizeLive(accountId: string, enableLive: boolean) {
    return rawFetch<BrokerAccount>(`/brokers/accounts/${accountId}/authorize-live`, {
      method: "POST",
      body: JSON.stringify({ enable_live: enableLive }),
    });
  },

  disconnectBrokerAccount(accountId: string) {
    return rawFetch<void>(`/brokers/accounts/${accountId}`, {
      method: "DELETE",
    });
  },

  listOrders() {
    return rawFetch<Paginated<OrderItem>>("/orders/");
  },

  listPositions() {
    return rawFetch<Paginated<PositionItem>>("/positions/");
  },
};
