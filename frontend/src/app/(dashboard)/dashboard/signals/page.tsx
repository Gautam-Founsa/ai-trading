"use client";

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { Brain, Filter, RefreshCw, AlertTriangle, ChevronDown } from "lucide-react";
import { useSignals } from "@/hooks/useSignals";
import { useGenerateSignal } from "@/hooks/useGenerateSignal";
import { SignalCard } from "@/components/signals/SignalCard";
import { DisclaimerBanner } from "@/components/ui/DisclaimerBanner";
import toast from "react-hot-toast";

const POPULAR_SYMBOLS = [
  "BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT",
  "AAPL", "NVDA", "TSLA", "SPY",
  "EUR/USD", "GBP/USD",
];

const TIMEFRAMES = ["1d", "4h", "1h", "15m"];

export default function SignalsPage() {
  const [symbol, setSymbol] = useState("BTC/USDT");
  const [timeframe, setTimeframe] = useState("1d");
  const [filter, setFilter] = useState("all");

  const { data, isLoading, refetch } = useSignals({ statusFilter: filter === "all" ? undefined : filter });
  const { mutate: generateSignal, isPending: isGenerating } = useGenerateSignal();

  const handleGenerate = () => {
    generateSignal(
      { symbol, timeframe },
      {
        onSuccess: () => {
          toast.success(`Signal generated for ${symbol}. Check verification panel.`);
          refetch();
        },
        onError: (err: any) => {
          toast.error(err?.response?.data?.detail || "Failed to generate signal");
        },
      }
    );
  };

  return (
    <div className="space-y-6 p-6">
      <DisclaimerBanner />

      {/* Header */}
      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Brain className="h-6 w-6 text-blue-500" />
            AI Signal Center
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            All signals require human verification. AI analysis only — not financial advice.
          </p>
        </div>
        <button
          onClick={() => refetch()}
          className="btn-secondary gap-2 text-sm"
        >
          <RefreshCw className="h-4 w-4" />
          Refresh
        </button>
      </div>

      {/* Signal Generator */}
      <div className="card p-6">
        <h2 className="font-semibold text-white mb-4">Generate AI Signal</h2>
        <div className="flex flex-wrap gap-3">
          {/* Symbol picker */}
          <div className="flex-1 min-w-48">
            <label className="block text-xs text-gray-500 mb-1.5">Symbol</label>
            <input
              value={symbol}
              onChange={(e) => setSymbol(e.target.value.toUpperCase())}
              placeholder="e.g. BTC/USDT"
              className="input-field"
              list="symbols-list"
            />
            <datalist id="symbols-list">
              {POPULAR_SYMBOLS.map((s) => <option key={s} value={s} />)}
            </datalist>
          </div>

          {/* Timeframe */}
          <div>
            <label className="block text-xs text-gray-500 mb-1.5">Timeframe</label>
            <select
              value={timeframe}
              onChange={(e) => setTimeframe(e.target.value)}
              className="input-field w-32"
            >
              {TIMEFRAMES.map((tf) => (
                <option key={tf} value={tf}>{tf}</option>
              ))}
            </select>
          </div>

          {/* Generate button */}
          <div className="flex items-end">
            <button
              onClick={handleGenerate}
              disabled={isGenerating || !symbol}
              className="btn-primary gap-2"
            >
              {isGenerating ? (
                <>
                  <RefreshCw className="h-4 w-4 animate-spin" />
                  Analyzing...
                </>
              ) : (
                <>
                  <Brain className="h-4 w-4" />
                  Analyze
                </>
              )}
            </button>
          </div>
        </div>

        {/* Popular symbols quick select */}
        <div className="mt-4 flex flex-wrap gap-2">
          {POPULAR_SYMBOLS.slice(0, 6).map((sym) => (
            <button
              key={sym}
              onClick={() => setSymbol(sym)}
              className={`text-xs px-2.5 py-1 rounded-full border transition-colors ${
                symbol === sym
                  ? "bg-blue-600 border-blue-600 text-white"
                  : "border-gray-700 text-gray-500 hover:border-gray-500 hover:text-gray-300"
              }`}
            >
              {sym}
            </button>
          ))}
        </div>
      </div>

      {/* Filter Tabs */}
      <div className="flex gap-2 flex-wrap">
        {["all", "pending_review", "approved", "rejected"].map((status) => (
          <button
            key={status}
            onClick={() => setFilter(status)}
            className={`text-sm px-3 py-1.5 rounded-lg transition-colors ${
              filter === status
                ? "bg-blue-600 text-white"
                : "bg-gray-800 text-gray-400 hover:bg-gray-700"
            }`}
          >
            {status.replace("_", " ").replace(/\b\w/g, (l) => l.toUpperCase())}
          </button>
        ))}
      </div>

      {/* Signal Cards */}
      {isLoading ? (
        <div className="text-center py-12 text-gray-500">Fetching signals...</div>
      ) : data?.signals?.length === 0 ? (
        <div className="card p-12 text-center">
          <Brain className="h-12 w-12 text-gray-700 mx-auto mb-4" />
          <p className="text-gray-500">No signals yet. Generate your first signal above.</p>
        </div>
      ) : (
        <AnimatePresence>
          <div className="space-y-4">
            {data?.signals?.map((signal: any, i: number) => (
              <motion.div
                key={signal.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: i * 0.05 }}
              >
                <SignalCard signal={signal} />
              </motion.div>
            ))}
          </div>
        </AnimatePresence>
      )}

      {/* Global disclaimer */}
      <div className="disclaimer-banner">
        ⚠️ All AI signals are for informational purposes only. They do not constitute financial advice.
        You must review and explicitly approve each signal before taking any action.
        Past performance does not guarantee future results. All trading involves risk of loss.
      </div>
    </div>
  );
}
