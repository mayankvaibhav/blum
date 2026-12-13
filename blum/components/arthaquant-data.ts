export type StrategyCategory =
  | "Options Non-Directional"
  | "Index Momentum"
  | "Mean Reversion"
  | "Intraday Volatility";

export interface StrategyItem {
  id: string;
  name: string;
  category: StrategyCategory;
  instruments: string;
  ownership: string;
  cagr: number;
  maxDrawdown: number;
  backtestYears: number;
  period: string;
}

export const STRATEGIES: StrategyItem[] = [
  {
    id: "nifty-iron-condor-weekly",
    name: "Nifty Iron Condor Weekly",
    category: "Options Non-Directional",
    instruments: "NIFTY • BANKNIFTY",
    ownership: "ArthaQuant Proprietary",
    cagr: 26.4,
    maxDrawdown: 7.2,
    backtestYears: 4.5,
    period: "Jan 2021 – Jun 2025",
  },
  {
    id: "banknifty-trend-alpha",
    name: "BankNifty Trend Alpha",
    category: "Index Momentum",
    instruments: "BANKNIFTY FUT",
    ownership: "ArthaQuant Proprietary",
    cagr: 31.8,
    maxDrawdown: 11.4,
    backtestYears: 5.0,
    period: "Jan 2021 – Dec 2025",
  },
  {
    id: "large-cap-statistical-pullback",
    name: "Large-Cap Statistical Pullback",
    category: "Mean Reversion",
    instruments: "NSE F&O STOCKS",
    ownership: "ArthaQuant Proprietary",
    cagr: 22.1,
    maxDrawdown: 5.8,
    backtestYears: 4.0,
    period: "Jan 2022 – Dec 2025",
  },
  {
    id: "opening-range-breakout-pro",
    name: "Opening Range Breakout Pro",
    category: "Intraday Volatility",
    instruments: "NIFTY • FINNIFTY",
    ownership: "ArthaQuant Proprietary",
    cagr: 28.9,
    maxDrawdown: 8.6,
    backtestYears: 3.5,
    period: "Jun 2022 – Dec 2025",
  },
  {
    id: "india-vix-strangle-shield",
    name: "India VIX Strangle Shield",
    category: "Options Non-Directional",
    instruments: "FINNIFTY • NIFTY",
    ownership: "ArthaQuant Proprietary",
    cagr: 24.2,
    maxDrawdown: 6.4,
    backtestYears: 5.0,
    period: "Jan 2021 – Dec 2025",
  },
  {
    id: "midcap-rotational-momentum",
    name: "Midcap Rotational Momentum",
    category: "Index Momentum",
    instruments: "NIFTY 50 • MIDCAP",
    ownership: "ArthaQuant Proprietary",
    cagr: 27.5,
    maxDrawdown: 9.1,
    backtestYears: 4.0,
    period: "Jan 2022 – Dec 2025",
  },
];

export const TRADING_STYLES = [
  {
    title: "Options Non-Directional",
    icon: "balance",
    description:
      "Defined-risk iron condors and strangles built for theta decay in range-bound indices.",
    countLabel: "14 Strategies",
  },
  {
    title: "Index Momentum & Trend",
    icon: "trending_up",
    description:
      "Systematic trend-following engines across NIFTY, BANKNIFTY, and liquid equity futures.",
    countLabel: "11 Strategies",
  },
  {
    title: "Mean Reversion",
    icon: "sync_alt",
    description:
      "Statistical pullback and pairs-based models targeting short-term price dislocations.",
    countLabel: "9 Strategies",
  },
  {
    title: "Intraday Volatility",
    icon: "bolt",
    description:
      "Time-tested opening range and volatility expansion systems with strict daily stop-loss.",
    countLabel: "8 Strategies",
  },
];

export const WHY_PILLARS = [
  {
    title: "Eliminate Emotional Bias",
    icon: "rule",
    description:
      "Pre-defined entry, exit, and stop-loss rules remove hesitation and discretionary guesswork during volatile sessions.",
  },
  {
    title: "Transparent Historical Proof",
    icon: "fact_check",
    description:
      "Inspect multi-year equity curves, worst drawdown periods, and trade-level statistics before making any commitment.",
  },
  {
    title: "Zero Coding or Server Setup",
    icon: "code_off",
    description:
      "No Python scripts, no API key management, and no cloud infrastructure required. Everything is ready to evaluate out of the box.",
  },
  {
    title: "Consistent Market Coverage",
    icon: "schedule",
    description:
      "Strategies are engineered for specific Indian market regimes—trending, range-bound, or high-VIX environments.",
  },
];

export const GOVERNANCE_PILLARS = [
  {
    name: "In-House Quantitative Research",
    subtitle: "Proprietary Strategy Engineering",
    description:
      "Every algorithm is researched, coded, and version-controlled internally by our quantitative team—never sourced from external third-party sellers.",
    badge: "Version Locked",
    detail: "NSE & BSE Instruments",
  },
  {
    name: "Realistic Indian Cost Modelling",
    subtitle: "Walk-Forward & Out-of-Sample Testing",
    description:
      "Backtests incorporate brokerage, STT, exchange turnover charges, SEBI fees, stamp duty, GST, and slippage before any paper or live deployment.",
    badge: "Audited Pipeline",
    detail: "Paper Before Live",
  },
  {
    name: "Centralized Risk & Kill Switch",
    subtitle: "Non-Bypassable Execution Controls",
    description:
      "Every order intent passes centralized capital, quantity, open-position, daily loss, and emergency kill-switch checks prior to broker submission.",
    badge: "Risk Gated",
    detail: "DhanHQ Integrated",
  },
];

export const AUDIENCE_SEGMENTS = [
  {
    title: "Working Professionals",
    icon: "work",
    description:
      "Individuals who cannot watch market charts all day and want pre-tested, rule-based strategies.",
  },
  {
    title: "Active Index Traders",
    icon: "candlestick_chart",
    description:
      "NIFTY and BANKNIFTY participants seeking structured drawdown control and objective entry rules.",
  },
  {
    title: "HNI & Family Desks",
    icon: "account_balance",
    description:
      "Capital allocators diversifying across uncorrelated momentum and non-directional strategies.",
  },
  {
    title: "Systematic Investors",
    icon: "insights",
    description:
      "Traders transitioning from discretionary decisions to transparent, data-backed strategy evaluation.",
  },
];

export const FAQS = [
  {
    question: "Do I need coding, Python, or API knowledge to use ArthaQuant?",
    answer:
      "No. ArthaQuant provides proprietary, company-operated algorithmic trading strategies. You do not write code, build strategies, or manage cloud servers.",
  },
  {
    question: "How are historical performance and drawdown metrics calculated?",
    answer:
      "All historical metrics are computed over NSE/BSE data windows and incorporate realistic brokerage, statutory taxes, and slippage assumptions. Each strategy clearly states its backtesting period.",
  },
  {
    question: "Who creates and maintains the algorithms on ArthaQuant?",
    answer:
      "All algorithms are developed, tested, approved, and maintained exclusively in-house by our company. There are no third-party strategy sellers or external providers.",
  },
  {
    question: "Are historical returns guaranteed in live market conditions?",
    answer:
      "No. Market conditions evolve continuously and past backtested or historical performance never guarantees future returns. We surface maximum drawdown and volatility metrics prominently so you can evaluate downside risk first.",
  },
];
