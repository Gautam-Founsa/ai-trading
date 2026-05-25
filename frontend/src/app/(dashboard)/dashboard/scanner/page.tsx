"use client";

import { useState } from "react";
import { Activity, RefreshCw, TrendingUp, TrendingDown, AlertCircle, Zap } from "lucide-react";
import { useMarketScanner } from "@/hooks/useMarketData";
import { DisclaimerBanner } from "@/components/ui/DisclaimerBanner";
import { ConfidenceBar } from "@/components/ui/ConfidenceBar";

const ASSET_CLASSES = ["crypto", "equity", "forex"];

export default function ScannerPage() {
  const [assetClass, setAssetClass] = useState("crypto");
  const { data: results, isLoading, refetch, isFetching } = useMarketScanner(assetClass);

  return (
    <div className="space-y-6 p-6">
      <DisclaimerBanner />

      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Activity className="h-6 w-6 text-cyan-500" />
            AI Market Scanner
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            AI-powered scanner finds high-confidence setups. Analysis only — not trade recommendations.
          </p>
        </div>
        <button onClick={() => refetch()} disabled={isFetching} className="btn-secondary gap-2 text-sm">
          <RefreshCw className={`h-4 w-4 ${isFetching ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Asset Class Tabs */}
      <div className="flex gap-2">
        {ASSET_CLASSES.map((ac) => (
          <button
            key={ac}
            onClick={() => setAssetClass(ac)}
            className={`text-sm px-4 py-2 rounded-lg capitalize transition-colors ${
              assetClass === ac ? "bg-cyan-600 text-white" : "bg-gray-800 text-gray-400 hover:bg-gray-700"
            }`}
          >
            {ac}
          </button>
        ))}
      </div>

      {/* Results Table */}
      <div className="card overflow-hidden">
        <div className="p-4 border-b border-gray-800 flex items-center justify-between">
          <h2 className="font-semibold text-white text-sm">
            Scanner Results — {assetClass.toUpperCase()}
          </h2>
          <span className="text-xs text-gray-600">
            {results?.length || 0} opportunities found
          </span>
        </div>

        {isLoading ? (
          <div className="p-12 text-center text-gray-500">Scanning markets...</div>
        ) : !results?.length ? (
          <div className="p-12 text-center">
            <Activity className="h-12 w-12 text-gray-700 mx-auto mb-3" />
            <p className="text-gray-500">No high-confidence setups found right now.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-gray-800 text-xs text-gray-500 uppercase tracking-wide">
                  <th className="text-left p-4">Symbol</th>
                  <th className="text-left p-4">Signal</th>
                  <th className="text-left p-4">Confidence</th>
                  <th className="text-left p-4">RSI</th>
                  <th className="text-left p-4">Trend</th>
                  <th className="text-left p-4">Volume</th>
                  <th className="text-left p-4">Breakout</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-800/50">
                {results.map((r: any) => (
                  <tr key={r.symbol} className="hover:bg-gray-800/30 transition-colors">
                    <td className="p-4 font-mono font-semibold text-white">{r.symbol}</td>
                    <td className="p-4">
                      <span className={`font-semibold ${
                        r.signal_type === "bullish" ? "text-emerald-400" :
                        r.signal_type === "bearish" ? "text-red-400" : "text-gray-400"
                      }`}>
                        {r.signal_type?.toUpperCase()}
                      </span>
                    </td>
                    <td className="p-4">
                      <div className="flex items-center gap-2">
                        <ConfidenceBar value={r.confidence} />
                        <span className="text-xs text-gray-400">{Math.round(r.confidence * 100)}%</span>
                      </div>
                    </td>
                    <td className="p-4">
                      <span className={`font-mono text-xs ${
                        (r.rsi || 50) < 30 ? "text-emerald-400" :
                        (r.rsi || 50) > 70 ? "text-red-400" : "text-gray-400"
                      }`}>
                        {r.rsi?.toFixed(1) || "—"}
                      </span>
                    </td>
                    <td className="p-4">
                      <div className="flex items-center gap-1">
                        {r.trend === "bullish" ? (
                          <TrendingUp className="h-3.5 w-3.5 text-emerald-500" />
                        ) : r.trend === "bearish" ? (
                          <TrendingDown className="h-3.5 w-3.5 text-red-500" />
                        ) : (
                          <span className="h-3.5 w-3.5" />
                        )}
                        <span className="text-xs text-gray-400 capitalize">{r.trend}</span>
                      </div>
                    </td>
                    <td className="p-4">
                      {r.volume_surge ? (
                        <span className="text-xs text-amber-400 flex items-center gap-1">
                          <Zap className="h-3 w-3" /> Surge
                        </span>
                      ) : (
                        <span className="text-xs text-gray-600">Normal</span>
                      )}
                    </td>
                    <td className="p-4">
                      {r.breakout_detected ? (
                        <span className="text-xs text-purple-400 flex items-center gap-1">
                          <AlertCircle className="h-3 w-3" /> Detected
                        </span>
                      ) : (
                        <span className="text-xs text-gray-600">No</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="disclaimer-banner">
        ⚠️ Scanner results are AI-generated pattern recognition only. They do not constitute buy/sell
        recommendations. Always perform your own analysis before making any trading decisions.
      </div>
    </div>
  );
}
