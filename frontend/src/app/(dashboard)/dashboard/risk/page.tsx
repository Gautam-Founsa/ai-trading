"use client";

import { useState } from "react";
import { BarChart3, AlertTriangle, Shield, TrendingDown, RefreshCw } from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { DisclaimerBanner } from "@/components/ui/DisclaimerBanner";
import { RiskBadge } from "@/components/ui/RiskBadge";

function RiskScoreRing({ score }: { score: number }) {
  const pct = Math.round(score * 100);
  const color = score < 0.3 ? "#10b981" : score < 0.55 ? "#f59e0b" : score < 0.75 ? "#ef4444" : "#7c3aed";
  const level = score < 0.3 ? "LOW" : score < 0.55 ? "MEDIUM" : score < 0.75 ? "HIGH" : "CRITICAL";
  const circumference = 2 * Math.PI * 54;
  const dash = ((100 - pct) / 100) * circumference;

  return (
    <div className="flex flex-col items-center gap-3">
      <svg className="w-32 h-32 -rotate-90" viewBox="0 0 120 120">
        <circle cx="60" cy="60" r="54" fill="none" stroke="#1f2937" strokeWidth="12" />
        <circle cx="60" cy="60" r="54" fill="none" stroke={color}
          strokeWidth="12" strokeDasharray={circumference} strokeDashoffset={dash}
          strokeLinecap="round" className="transition-all duration-1000" />
      </svg>
      <div className="-mt-20 flex flex-col items-center">
        <span className="text-3xl font-bold text-white">{pct}%</span>
        <span className="text-xs font-bold tracking-wide" style={{ color }}>{level} RISK</span>
      </div>
      <div className="mt-12" />
    </div>
  );
}

export default function RiskPage() {
  const [symbol, setSymbol] = useState("BTC/USDT");

  const { data: symbolRisk, isLoading: riskLoading, refetch } = useQuery({
    queryKey: ["risk-score", symbol],
    queryFn: async () => {
      const { data } = await api.get(`/risk/score/${symbol}`);
      return data;
    },
    enabled: !!symbol,
    staleTime: 300_000,
  });

  const { data: marketRisk } = useQuery({
    queryKey: ["market-risk"],
    queryFn: async () => {
      const { data } = await api.get("/risk/market-overview");
      return data;
    },
    staleTime: 1_800_000,
  });

  const { data: alerts } = useQuery({
    queryKey: ["risk-alerts"],
    queryFn: async () => {
      const { data } = await api.get("/risk/alerts");
      return data;
    },
    staleTime: 60_000,
  });

  return (
    <div className="space-y-6 p-6">
      <DisclaimerBanner />

      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <BarChart3 className="h-6 w-6 text-red-500" />
            Risk Intelligence
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            AI-powered multi-factor risk assessment. Analysis only — not financial advice.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <input
            value={symbol}
            onChange={(e) => setSymbol(e.target.value.toUpperCase())}
            placeholder="Symbol"
            className="input-field w-36"
          />
          <button onClick={() => refetch()} className="btn-secondary gap-2 text-sm">
            <RefreshCw className="h-4 w-4" />
            Analyze
          </button>
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        {/* Symbol Risk Score */}
        <div className="card p-6 flex flex-col items-center">
          <h2 className="font-semibold text-white mb-4 self-start">{symbol} Risk Score</h2>
          {riskLoading ? (
            <div className="py-8 text-gray-500 text-sm">Analyzing...</div>
          ) : symbolRisk ? (
            <>
              <RiskScoreRing score={symbolRisk.risk_score} />
              <div className="w-full mt-4 space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">Volatility</span>
                  <span className="text-white capitalize">{symbolRisk.volatility_level}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">Max Position</span>
                  <span className="text-emerald-400">{symbolRisk.max_position_pct}% of portfolio</span>
                </div>
              </div>
            </>
          ) : null}
        </div>

        {/* Market Risk Overview */}
        <div className="card p-6">
          <h2 className="font-semibold text-white mb-4 flex items-center gap-2">
            <Shield className="h-4 w-4 text-blue-500" />
            Market Conditions
          </h2>
          {marketRisk && (
            <div className="space-y-3">
              <div className="flex items-center justify-between">
                <span className="text-gray-500 text-sm">Market Risk Level</span>
                <RiskBadge level={marketRisk.market_risk_level} />
              </div>
              <div className="flex items-center justify-between text-sm">
                <span className="text-gray-500">VIX</span>
                <span className={`font-mono font-bold ${
                  marketRisk.vix > 30 ? "text-red-400" : marketRisk.vix > 20 ? "text-amber-400" : "text-emerald-400"
                }`}>
                  {marketRisk.vix?.toFixed(1)}
                </span>
              </div>
              {marketRisk.macro_conditions && Object.entries(marketRisk.macro_conditions)
                .filter(([k]) => ["fed_rate", "inflation_rate", "yield_10y"].includes(k))
                .map(([k, v]) => (
                  <div key={k} className="flex items-center justify-between text-sm">
                    <span className="text-gray-500 capitalize">{k.replace(/_/g, " ")}</span>
                    <span className="text-white font-mono">{String(v)}%</span>
                  </div>
                ))}
              {marketRisk.key_risks?.map((risk: string, i: number) => (
                <div key={i} className="flex items-start gap-2 text-xs text-amber-400/80">
                  <AlertTriangle className="h-3 w-3 flex-shrink-0 mt-0.5" />
                  {risk}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Risk Factors */}
        <div className="card p-6">
          <h2 className="font-semibold text-white mb-4 flex items-center gap-2">
            <TrendingDown className="h-4 w-4 text-amber-500" />
            Risk Factors
          </h2>
          {symbolRisk?.factors?.length > 0 ? (
            <ul className="space-y-2">
              {symbolRisk.factors.map((f: string, i: number) => (
                <li key={i} className="flex items-start gap-2 text-sm text-amber-400/80">
                  <span className="text-amber-600 mt-0.5">⚠</span>
                  {f}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-gray-500 text-sm">No significant risk factors detected.</p>
          )}
        </div>
      </div>

      {/* Risk Alerts */}
      {alerts && alerts.length > 0 && (
        <div className="card">
          <div className="p-4 border-b border-gray-800">
            <h2 className="font-semibold text-white">Active Risk Alerts</h2>
          </div>
          <div className="divide-y divide-gray-800">
            {alerts.map((alert: any) => (
              <div key={alert.id} className="p-4 flex items-start gap-3">
                <AlertTriangle className={`h-5 w-5 flex-shrink-0 mt-0.5 ${
                  alert.risk_level === "critical" ? "text-purple-400" :
                  alert.risk_level === "high" ? "text-red-400" : "text-amber-400"
                }`} />
                <div>
                  <div className="font-semibold text-white text-sm">{alert.title}</div>
                  <p className="text-gray-400 text-xs mt-1">{alert.description}</p>
                  {alert.recommendation && (
                    <p className="text-blue-400 text-xs mt-1">→ {alert.recommendation}</p>
                  )}
                </div>
                <RiskBadge level={alert.risk_level} />
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="disclaimer-banner">
        ⚠️ Risk scores are AI-generated estimates based on available data. They do not guarantee
        accuracy or predict losses. Always use your own judgment and consult a financial advisor.
      </div>
    </div>
  );
}
