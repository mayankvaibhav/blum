# ArthaQuant — NIFTY 50 Intraday Options Quantitative Research Specification

> [!IMPORTANT]
> **Research-Only Specification (Phase 0):** No strategy code, production execution logic, or live orders have been implemented or modified. All performance expectations below are **hypotheses** to be tested empirically on chronological out-of-sample data—never assumed profitable in advance.

---

## 0. Existing Backend & `dhanhq` Inspection (Observed Facts)

### Existing Backend (`bad/`)
- **Core & Infrastructure:** FastAPI + PostgreSQL (async SQLAlchemy 2.0 + Alembic) + Redis + Celery (`docker-compose.yml` running `postgres`, `redis`, `api`, `celery_worker`, `nginx`).
- **Implemented Domains:**
  - `auth` & `customers` (Argon2id, JWT + refresh rotation, RBAC, consent records).
  - `algorithms` (immutable versioned `Algorithm`, `AlgorithmVersion`, `AlgorithmConfiguration`, 9-stage lifecycle, customer-safe projections).
  - `market_data` (`Instrument`, `MarketOHLC`, `ExchangeSession`, OHLC validator, `DhanMarketDataAdapter`).
  - `research` (`BacktestRun`, `BacktestTrade`, `IndianCostConfig` in `cost_model.py`, `run_sma_crossover_backtest` in `engine.py`).
  - `risk` (`RiskLimitConfig`, `KillSwitchState`, `RiskEvaluationLog`, `RiskEngine` with Redis kill-switch + `SETNX` idempotency lock).
  - `execution` (`TradingSignal`, `Order`, `Position`, `Trade`, `ExecutionLog`, `ExecutionEngine` with paper/live mode separation and reconciliation).
  - `brokers` (`BrokerAccount`, `BrokerCredential` Fernet-encrypted at rest, `DhanBrokerAdapter`, OAuth consent login, `/dhan/postback` webhook).

### Verified `dhanhq v2.3.0` Capabilities
Inspected directly from `dhanhq.dhanhq`:
- **Historical & Expired Options:** `historical_daily_data(..., oi=False)`, `intraday_minute_data(..., interval=1, oi=False)`, `expired_options_data(security_id, exchange_segment, instrument_type, expiry_flag, expiry_code, strike, drv_option_type, required_data, from_date, to_date, interval=1)`.
- **Live Option Chain & Quotes:** `expiry_list(under_security_id, under_exchange_segment)`, `option_chain(under_security_id, under_exchange_segment, expiry)`, `quote_data(securities)`, `ohlc_data(securities)`, `ticker_data(securities)`.
- **Margin & Risk:** `margin_calculator(...)`, `margin_calculator_multi(scrip_list, include_position=False, include_order=False)`, `kill_switch(action)`, `status_kill_switch()`.

---

## 1. Five Strategy Hypotheses & Mathematical Definitions

> All equations below use strictly causal data up to bar $t$ ($0 \le \tau \le t$).

### Engine A: Options Buying (Long CE / Long PE)

1. **H1 — Opening Range Breakout (ORB):**
   - Let $OR_{high} = \max_{\tau \in [09:15, 09:30]} H_\tau$ and $OR_{low} = \min_{\tau \in [09:15, 09:30]} L_\tau$, with range $R = OR_{high} - OR_{low}$.
   - **Hypothesis:** When NIFTY spot/futures 5m close $C_t > OR_{high} + \delta \cdot ATR_t$ with volume $V_t > \kappa \cdot \bar{V}_{20}$ and $R$ within normal ATR bounds, directional momentum continues intraday (buy ATM/slightly ITM CE; symmetric inverse for PE).

2. **H2 — VWAP Trend Continuation:**
   - Intraday anchored VWAP on NIFTY futures:
     $$VWAP_t = \frac{\sum_{\tau=09:15}^{t} P^{typical}_\tau \cdot V_\tau}{\sum_{\tau=09:15}^{t} V_\tau}, \quad P^{typical}_\tau = \frac{H_\tau + L_\tau + C_\tau}{3}$$
   - **Hypothesis:** In a trending regime ($EMA_{20,t} > EMA_{50,t}$ and $C_t > VWAP_t$), a controlled pullback toward $VWAP_t \pm 0.25 \cdot \sigma_{VWAP,t}$ followed by a bullish reclaim candle offers asymmetric long-CE continuation (symmetric inverse for PE).

3. **H3 — Volatility Expansion (Compression Breakout):**
   - Bollinger Band Width $BBW_t = \frac{Upper_t - Lower_t}{Middle_t}$ and Keltner/ATR squeeze ratio $S_t = \frac{BBW_t}{ATR_t / C_t}$.
   - **Hypothesis:** When intraday $BBW_t$ falls into the lowest 20th percentile of the rolling 20-session window and then expands with directional close outside the band, gamma acceleration offsets theta decay for long options.

4. **H4 — Momentum-Based Directional Entry:**
   - Composite causal momentum score: $M_t = z(\Delta_k C_t) + z(RSI_{14,t} - 50) + z(OI\_Delta_t)$ where $z(\cdot)$ is rolling causal z-score.
   - **Hypothesis:** Entering long CE when $M_t > \theta_{entry}$ (or PE when $M_t < -\theta_{entry}$) aligned with market regime captures strong intraday impulse legs.

### Engine B: Options Selling (Defined-Risk Credit Spreads Only)

5. **H5 — Defined-Risk Credit Spreads & Iron Condor:**
   - **Bull Put Credit Spread (Bullish/Neutral):** Sell Put at strike $K_{short}$ (target $\Delta \approx -0.25$), Buy Put at $K_{long} = K_{short} - W$ ($W \in \{100, 150, 200\}$).
     - $\text{Max Profit} = C_{net} \cdot Q$, $\text{Max Loss} = (W - C_{net}) \cdot Q$ (where $C_{net} = P_{short} - P_{long} > 0$).
   - **Bear Call Credit Spread (Bearish/Neutral):** Sell Call at $K_{short}$ ($\Delta \approx +0.25$), Buy Call at $K_{long} = K_{short} + W$.
   - **Defined-Risk Iron Condor (Sideways / Low-Vol):** Simultaneous Bull Put Spread + Bear Call Spread with non-overlapping wings.
     - $\text{Max Loss} = \max(W_{put}, W_{call}) \cdot Q - (C_{put} + C_{call}) \cdot Q$.
   - **Hypothesis:** In non-trending or post-IV-spike regimes, defined-risk spreads capture intraday theta decay while capping tail risk strictly at $\text{Max Loss}$.

---

## 2. Buying vs. Selling Strategy Comparison

| Dimension | Engine A: Options Buying | Engine B: Options Selling (Spreads) |
| :--- | :--- | :--- |
| **Payoff Profile** | Convex (capped loss = premium, uncapped upside) | Concave (capped profit = net credit, capped loss = width − credit) |
| **Greeks Exposure** | Long Gamma, Long Vega, **Short Theta** | Short Gamma, Short Vega, **Long Theta** |
| **Expected Win Rate** | Lower (~35%–48% hypothesis) | Higher (~60%–75% hypothesis) |
| **Capital / Margin** | Option premium $\times$ lot size (lower per lot) | SPAN + Exposure margin (reduced by hedge leg) |
| **Best Market Regime** | Trending + Volatility Expansion | Sideways / Range-bound / Post-IV crush |
| **Primary Failure Mode** | Choppy sideways theta bleed | Sudden gap/trend move against short strike |

---

## 3. Entry & Exit Conditions

- **Trading Window (IST):**
  - No entries before **09:20 IST** (avoid opening auction spread widening).
  - No new entries after **14:45 IST**.
  - **Mandatory Intraday Square-Off:** All open positions closed by **15:15 IST** (15 minutes before NSE 15:30 close to avoid broker auto-square-off penalties).
- **Engine A Exits:** Initial stop-loss based on option premium % or underlying structure invalidation; trailing stop once $\ge +1R$; time-stop if trade stagnates after $N$ bars without progress.
- **Engine B Exits:** Hard stop-loss at $1.5\times$–$2.0\times$ net credit received (never exceeding $\text{Max Loss}$); target profit capture at $50\%$–$65\%$ of max credit; immediate exit if underlying breaches short strike buffer or regime flips to conflicting/high-volatility trend.

---

## 4. Options Selection Logic

- **Expiry:** Current weekly NIFTY expiry (or next weekly on expiry day after 13:00 IST to avoid extreme gamma).
- **Strike Selection:**
  - Engine A: ATM or 1-strike ITM ($\Delta \in [0.45, 0.65]$) for directional responsiveness.
  - Engine B: Short leg $\Delta \in [0.18, 0.30]$; Long protective leg at fixed width $W$ where $\text{Max Loss} \le \text{per-trade risk budget}$.
- **Affordability & Liquidity Gates (Hard Reject if Failed):**
  - Premium $\times$ Lot Size $\le$ allocated trade capital.
  - Minimum Open Interest & Volume thresholds.
  - Bid-Ask spread $\le$ configurable threshold (e.g., $\le 1.5\%$ of mid-price or $\le ₹2.00$).
  - Reject any spread where `margin_calculator_multi` or $\text{Max Loss}$ cannot be reliably computed.

---

## 5. Market-Regime Detection Logic (Strictly Causal)

Separate `market_regime` module classifying bar $t$ using only data $\le t$:
1. **Bullish Trend:** $C_t > VWAP_t$, $EMA_{20,t} > EMA_{50,t}$, positive slope of $EMA_{20}$, ADX $> 20$.
2. **Bearish Trend:** $C_t < VWAP_t$, $EMA_{20,t} < EMA_{50,t}$, negative slope of $EMA_{20}$, ADX $> 20$.
3. **Sideways Market:** ADX $< 18$, price oscillating around $VWAP_t$ within $\pm 0.5 \cdot ATR$.
4. **High-Volatility Market:** Rolling ATR percentile $> 75\%$ or India VIX elevated / expanding rapidly.
5. **Low-Volatility Market:** Rolling ATR percentile $< 30\%$ and compressed BBW.
6. **Uncertain / Conflicting:** Mixed trend/VWAP/VIX signals → **no new entries permitted**.

---

## 6. Capital & Risk Framework (₹1L, ₹2L, ₹3L Scenarios)

> **Assumptions:** NIFTY lot size = current NSE lot size (fetched dynamically from `Instrument.lot_size`, never hardcoded). All risk budgets are configurable in `RiskLimitConfig`.

| Control | ₹1,00,000 Tier | ₹2,00,000 Tier | ₹3,00,000 Tier |
| :--- | :--- | :--- | :--- |
| **Max Risk / Trade (1%–1.5%)** | ₹1,000 – ₹1,500 | ₹2,000 – ₹3,000 | ₹3,000 – ₹4,500 |
| **Max Daily Loss (3%)** | ₹3,000 | ₹6,000 | ₹9,000 |
| **Max Margin Utilization** | $\le 60\%$ (₹60,000) | $\le 65\%$ (₹1,30,000) | $\le 70\%$ (₹2,10,000) |
| **Max Open Positions** | 1 (Buying only recommended) | 2 (Buying or 1 Spread) | 3 (Buying + Defined-Risk Spread) |
| **Max Trades / Day** | 3 | 4 | 5 |
| **Consecutive Loss Halt** | 2 consecutive losses → pause day | 3 consecutive losses → pause day | 3 consecutive losses → pause day |
| **EOD Square-Off** | 15:15 IST mandatory | 15:15 IST mandatory | 15:15 IST mandatory |

*Note on ₹1L Tier:* Credit spread margin requirements on NIFTY may exceed ₹60k–₹80k per hedged spread; therefore ₹1L will likely be restricted to Engine A (Buying) unless `margin_calculator_multi` confirms sufficient margin.

---

## 7. Historical Data Requirements & Availability Gaps

- **Available via `dhanhq v2.3.0`:**
  - `intraday_minute_data` (1m/5m/15m OHLCV + OI for active contracts/indices).
  - `expired_options_data` (historical expired NIFTY options OHLCV + OI).
  - Live `option_chain` (Greeks, IV, OI, bid/ask) & `margin_calculator_multi`.
- **Identified Data Gaps (Do Not Fabricate):**
  1. **Historical Bid-Ask Spreads:** `expired_options_data` provides OHLCV/OI, not tick-level historical bid-ask quotes → backtest must apply conservative modeled slippage.
  2. **Historical India VIX Minute Bars:** Must verify whether `dhanhq` `intraday_minute_data` returns India VIX (`IDX_I`) reliably or if an external NSE/authorized feed is needed.
  3. **Historical Margin Snapshots:** `margin_calculator_multi` reflects *current* SPAN/exposure rules, not historical margin changes → backtest must use conservative static/worst-case margin buffers.

---

## 8. Transaction-Cost Modelling

Using `app/domains/research/cost_model.py` (`IndianCostConfig`) calibrated for NSE Index Options:
- **Brokerage:** ₹20 per executed order (₹40 round-trip single leg; ₹80 round-trip 2-leg spread).
- **STT:** Applicable statutory sell-side options STT rate (parameterized by historical effective date).
- **Exchange Txn Charges (NSE Options):** ~0.03503%–0.05% on premium turnover (parameterized).
- **SEBI Turnover Fee:** ₹10 per crore ($0.000001$).
- **Stamp Duty:** 0.003% on buy side.
- **GST:** 18% on (Brokerage + Exchange Charges + SEBI Fee).
- **Slippage:** Modeled per leg (e.g., 5–15 bps or minimum 1–2 ticks) with sensitivity testing ($1\times, 2\times, 3\times$ slippage).

---

## 9. Backtesting Design

- **Two Independent Simulators:**
  - `buying_backtester`: Tracks single-leg CE/PE premium curves, time-decay, delta/IV filters, and stop/target intrabar ordering (worst-case SL-before-TP assumption on ambiguous bars).
  - `selling_backtester`: Tracks both short and long legs simultaneously, computes exact $\text{Max Loss}$ & margin utilization, models simultaneous/sequential leg fills, and applies 2-leg costs.
- **Chronological Splits (Zero Leakage):**
  - 60% In-Sample (hypothesis discovery) → 20% Validation (parameter robustness) → 20% Out-of-Sample (final holdout) + rolling **Walk-Forward** windows.

---

## 10. Expected Failure Scenarios

1. **False Breakouts in Choppy Markets (Engine A):** ORB/momentum triggers followed by immediate mean reversion.
2. **Gamma Spike / Gap Against Short Wing (Engine B):** Rapid 150+ pt NIFTY move blowing through short strike before stop fills.
3. **Legging / Partial Fill Risk on Spreads:** Long hedge fills while short leg rejects or slips.
4. **Stale/Missing Option Chain Data:** Delayed ticks causing mispriced strike selection → mitigated by market-data freshness check.
5. **Broker Rate Limit / Postback Delay:** Duplicate orders prevented by Redis `SETNX` idempotency keys.

---

## 11. Validation & Rejection Criteria

A strategy version **MUST be rejected** (never promoted to paper/live) if ANY of the following occur on Out-of-Sample / Walk-Forward tests:
- Net Profit Factor $< 1.25$ after $2\times$ slippage stress test.
- Out-of-sample Sharpe Ratio $< 0.8$ or Expectancy $\le 0$.
- Maximum Drawdown exceeds the tier's daily/overall drawdown cap.
- Performance depends on a single lucky month or $< 30$ out-of-sample trades.
- Look-ahead bias or parameter cliff (adjacent parameters fail sharply).

---

## 12. Recommended Implementation Sequence & UI Measure Selector Design

### Implementation Sequence
1. **Stage 1 — Data & Regime:** Extend `market_data` for NIFTY spot/futures + `expired_options_data` ingestion; build causal `indicators` & `market_regime` modules.
2. **Stage 2 — Independent Backtesters:** Build `buying_strategy` + `options_selector` + `buying_backtester`, and `selling_strategy` + `selling_backtester` (verified with Pytest).
3. **Stage 3 — Walk-Forward Research & Risk Stress-Testing:** Run ₹1L, ₹2L, and ₹3L evaluations; enforce rejection criteria.
4. **Stage 4 — Live Paper Trading Engine:** Connect `DhanFeed` / live option chain, run both engines in paper mode, log rejected signals & slippage.
5. **Stage 5 — Customer UI & Measure Selector:** Build the interactive UI in `blum/` wired to customer-safe APIs (live execution remains disabled).
6. **Stage 6 — Regulatory & Compliance Review:** SEBI/NSE algo registration, static IP/API compliance, customer authorization audit before any live approval.

### Customer UI & Measure Selector Design (For Approval)
To satisfy your request for a **good UI with a Measure Selector** while never exposing proprietary code:
- **Capital & Risk Tier Selector:** Customer chooses `₹1,00,000`, `₹2,00,000`, or `₹3,00,000` tier, showing exact pre-computed `Max Risk/Trade`, `Max Daily Loss`, and `Eligible Engines` (e.g., Buying only vs. Buying + Defined-Risk Spreads).
- **Strategy Engine & Mode Selector:** Toggle `Options Buying`, `Options Selling (Defined-Risk)`, or `Combined` (Paper Mode by default).
- **Interactive Performance & Risk Measure Selector:** Multi-select pills allowing the user to compare strategies across **Net P&L**, **Sharpe / Sortino**, **Win Rate & Profit Factor**, **Max Drawdown**, **Regime Breakdown**, **Cost & Slippage Sensitivity ($1\times / 2\times$)**, and **Margin Utilization**—all strictly labeled *Backtested* vs. *Paper Trading*.
