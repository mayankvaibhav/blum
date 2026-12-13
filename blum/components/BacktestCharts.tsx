"use client";

import { useEffect, useRef } from "react";
import {
  AreaSeries,
  ColorType,
  HistogramSeries,
  createChart,
  createSeriesMarkers,
  type IChartApi,
  type SeriesMarker,
  type Time,
} from "lightweight-charts";
import type { BacktestTradeItem, EquityCurvePoint } from "@/lib/api";

interface BacktestChartsProps {
  points: EquityCurvePoint[];
  initialCapital: string;
  trades?: BacktestTradeItem[];
}

export function BacktestCharts({
  points,
  initialCapital,
  trades = [],
}: BacktestChartsProps) {
  const equityContainerRef = useRef<HTMLDivElement | null>(null);
  const drawdownContainerRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const eqEl = equityContainerRef.current;
    const ddEl = drawdownContainerRef.current;
    if (!eqEl || !ddEl || points.length === 0) return;

    const commonLayout = {
      background: { type: ColorType.Solid, color: "#ffffff" },
      textColor: "#475569",
      fontFamily: "var(--font-mono), ui-monospace, SFMono-Regular, monospace",
    };

    const equityChart: IChartApi = createChart(eqEl, {
      layout: commonLayout,
      width: eqEl.clientWidth,
      height: 300,
      grid: {
        vertLines: { color: "#f1f5f9" },
        horzLines: { color: "#f1f5f9" },
      },
      rightPriceScale: {
        borderColor: "#e2e8f0",
      },
      timeScale: {
        borderColor: "#e2e8f0",
        timeVisible: true,
        secondsVisible: false,
      },
    });

    const equitySeries = equityChart.addSeries(AreaSeries, {
      lineColor: "#0f766e",
      topColor: "rgba(15, 118, 110, 0.28)",
      bottomColor: "rgba(15, 118, 110, 0.02)",
      lineWidth: 2,
      priceFormat: {
        type: "custom",
        formatter: (price: number) =>
          `₹${Math.round(price).toLocaleString("en-IN")}`,
      },
    });

    const toChartTime = (raw: string): Time => {
      const n = Number(raw);
      return (Number.isFinite(n) && /^\d+$/.test(raw) ? n : raw) as Time;
    };

    const to5mEpoch = (iso: string): number => {
      const ms = Date.parse(iso);
      const sec = Math.floor(ms / 1000);
      return Math.floor(sec / 300) * 300;
    };

    equitySeries.setData(
      points.map((p) => ({
        time: toChartTime(p.time),
        value: Number(p.equity),
      }))
    );

    if (trades.length > 0) {
      const pointSet = new Set(points.map((p) => p.time));
      const markers: SeriesMarker<Time>[] = [];
      const sortedTrades = [...trades].sort((a, b) =>
        a.entry_time.localeCompare(b.entry_time)
      );
      for (const t of sortedTrades) {
        const entryBucket = String(to5mEpoch(t.entry_time));
        const exitBucket = String(to5mEpoch(t.exit_time));
        const isWin = Number(t.net_pnl) >= 0;
        const isBuying = t.side === "BUY";

        if (pointSet.has(entryBucket)) {
          markers.push({
            time: Number(entryBucket) as Time,
            position: isBuying ? "belowBar" : "aboveBar",
            color: isBuying ? "#0f766e" : "#b45309",
            shape: isBuying ? "arrowUp" : "arrowDown",
            text: `${isBuying ? "BUY" : "SELL"} ₹${Math.round(Number(t.entry_price))}`,
          });
        }

        if (pointSet.has(exitBucket)) {
          markers.push({
            time: Number(exitBucket) as Time,
            position: isBuying ? "aboveBar" : "belowBar",
            color: isWin ? "#16a34a" : "#dc2626",
            shape: isBuying ? "arrowDown" : "arrowUp",
            text: `${isBuying ? "SELL" : "BUY"} ${isWin ? "+" : ""}₹${Math.round(Number(t.net_pnl))}`,
          });
        }
      }
      if (markers.length > 0) {
        createSeriesMarkers(equitySeries, markers);
      }
    }

    equityChart.timeScale().fitContent();

    const ddChart: IChartApi = createChart(ddEl, {
      layout: commonLayout,
      width: ddEl.clientWidth,
      height: 200,
      grid: {
        vertLines: { color: "#f1f5f9" },
        horzLines: { color: "#f1f5f9" },
      },
      rightPriceScale: {
        borderColor: "#e2e8f0",
      },
      timeScale: {
        borderColor: "#e2e8f0",
        timeVisible: true,
        secondsVisible: false,
      },
    });

    const ddSeries = ddChart.addSeries(AreaSeries, {
      lineColor: "#dc2626",
      topColor: "rgba(220, 38, 38, 0.04)",
      bottomColor: "rgba(220, 38, 38, 0.26)",
      lineWidth: 2,
      priceFormat: {
        type: "custom",
        formatter: (val: number) => `${val.toFixed(2)}%`,
      },
    });

    const dailyPnlSeries = ddChart.addSeries(HistogramSeries, {
      priceScaleId: "left",
      priceFormat: {
        type: "custom",
        formatter: (val: number) =>
          `₹${Math.round(val).toLocaleString("en-IN")}`,
      },
    });

    ddChart.priceScale("left").applyOptions({
      visible: true,
      borderColor: "#e2e8f0",
    });

    ddSeries.setData(
      points.map((p) => ({
        time: toChartTime(p.time),
        value: Number(p.drawdown_pct),
      }))
    );

    dailyPnlSeries.setData(
      points.map((p) => {
        const pnl = Number(p.daily_pnl);
        return {
          time: toChartTime(p.time),
          value: pnl,
          color: pnl >= 0 ? "rgba(22, 163, 74, 0.55)" : "rgba(220, 38, 38, 0.55)",
        };
      })
    );

    ddChart.timeScale().fitContent();

    const resizeObserver = new ResizeObserver(() => {
      if (equityContainerRef.current) {
        equityChart.applyOptions({ width: equityContainerRef.current.clientWidth });
      }
      if (drawdownContainerRef.current) {
        ddChart.applyOptions({ width: drawdownContainerRef.current.clientWidth });
      }
    });

    resizeObserver.observe(eqEl);
    resizeObserver.observe(ddEl);

    return () => {
      resizeObserver.disconnect();
      equityChart.remove();
      ddChart.remove();
    };
  }, [points, initialCapital, trades]);

  if (points.length === 0) {
    return (
      <div className="p-8 rounded-lg border border-light-outline-variant bg-light-surface-container-low text-center">
        <p className="font-body text-body-md text-light-on-surface-variant">
          No trade equity points recorded for this backtest run yet.
        </p>
      </div>
    );
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="p-5 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant">
        <div className="flex items-center justify-between mb-3">
          <div>
            <h2 className="font-headline text-title-md text-light-on-surface">
              Cumulative Equity Curve
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Starting capital ₹{Number(initialCapital).toLocaleString("en-IN")} (TradingView Lightweight Charts)
            </p>
          </div>
          <span className="font-mono text-mono-sm text-light-on-surface-variant">
            {points.length} 5m points
          </span>
        </div>
        <div ref={equityContainerRef} className="w-full" />
      </div>

      <div className="p-5 rounded-lg bg-light-surface-container-lowest border border-light-outline-variant">
        <div className="flex items-center justify-between mb-3">
          <div>
            <h2 className="font-headline text-title-md text-light-on-surface">
              Drawdown (%) &amp; Daily Realized P&amp;L
            </h2>
            <p className="font-body text-body-sm text-light-on-surface-variant">
              Red area shows underwater drawdown from peak equity; bars show daily net P&amp;L.
            </p>
          </div>
        </div>
        <div ref={drawdownContainerRef} className="w-full" />
      </div>
    </div>
  );
}
