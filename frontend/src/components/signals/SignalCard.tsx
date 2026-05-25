"use client";

import { useState } from "react";
import Link from "next/link";
import { motion, AnimatePresence } from "framer-motion";
import {
  ChevronDown, ChevronUp, AlertTriangle, CheckCircle,
  TrendingUp, TrendingDown, Minus, Info, Shield,
} from "lucide-react";
import { ConfidenceBar } from "@/components/ui/ConfidenceBar";
import { RiskBadge } from "@/components/ui/RiskBadge";
import { SignalBadge } from "@/components/ui/SignalBadge";

interface SignalCardProps {
  signal: {
    id: string;
    symbol: string;
    signal_type: string;
    status: string;
    confidence_score: number;
    risk_score: number;
    sentiment_score?: number;
    technical_score?: number;
    entry_price?: number;
    stop_loss?: number;
    take_profit_1?: number;
    take_profit_2?: number;
    risk_reward_ratio?: number;
    explanation_summary: string;
    technical_reasons?: any;
    sentiment_reasons?: any;
    risk_factors?: any;
    indicators_used?: any;
    market_regime?: string;
    volatility_level?: string;
    is_fake_signal: boolean;
    disclaimer: string;
    created_at: string;
  };
}

export function SignalCard({ signal }: SignalCardProps) {
  const [expanded, setExpanded] = useState(false);

  const confidencePct = Math.round(signal.confidence_score * 100);
  const riskPct = Math.round(signal.risk_score * 100);
  const riskLevel = signal.risk_score > 0.7 ? "high" : signal.risk_score > 0.4 ? "medium" : "low";

  return (
    <div className={`card overflow-hidden ${signal.is_fake_signal ? "border-red-900" : ""}`}>
      {/* Fake signal warning */}
      {signal.is_fake_signal && (
        <div className="bg-red-900/30 border-b border-red-900/50 px-4 py-2 flex items-center gap-2 text-red-400 text-xs">
          <AlertTriangle className="h-4 w-4 flex-shrink-0" />
          Potential fake/manipulated signal detected — exercise extreme caution
        </div>
      )}

      {/* Header */}
      <div
        className="p-4 cursor-pointer hover:bg-gray-800/30 transition-colors"
        onClick={() => setExpanded(!expanded)}
      >
        <div className="flex items-center gap-4 flex-wrap">
          <SignalBadge type={signal.signal_type} size="lg" />

          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="font-bold text-white text-lg">{signal.symbol}</h3>
              <RiskBadge level={riskLevel} />
              <span className={`text-xs px-2 py-0.5 rounded-full ${
                signal.status === "pending_review"
                  ? "bg-amber-900/30 text-amber-400 border border-amber-800/50"
                  : signal.status === "approved"
                  ? "bg-emerald-900/30 text-emerald-400 border border-emerald-800/50"
                  : "bg-gray-800 text-gray-500"
              }`}>
                {signal.status.replace("_", " ")}
              </span>
              {signal.market_regime && (
                <span className="text-xs text-gray-600">{signal.market_regime} market</span>
              )}
            </div>
            <p className="text-xs text-gray-500 mt-1 truncate">
              {signal.explanation_summary.split("\n")[0]}
            </p>
          </div>

          {/* Scores */}
          <div className="flex items-center gap-6 flex-shrink-0">
            <div className="text-center">
              <div className="text-xs text-gray-500 mb-1">Confidence</div>
              <div className="flex items-center gap-2">
                <ConfidenceBar value={signal.confidence_score} />
                <span className={`text-sm font-bold ${
                  confidencePct >= 70 ? "text-emerald-400" :
                  confidencePct >= 50 ? "text-amber-400" : "text-red-400"
                }`}>{confidencePct}%</span>
              </div>
            </div>
            <div className="text-center">
              <div className="text-xs text-gray-500 mb-1">Risk</div>
              <span className={`text-sm font-bold risk-${riskLevel}`}>{riskPct}%</span>
            </div>
            {expanded ? (
              <ChevronUp className="h-5 w-5 text-gray-500" />
            ) : (
              <ChevronDown className="h-5 w-5 text-gray-500" />
            )}
          </div>
        </div>
      </div>

      {/* Expanded Details */}
      <AnimatePresence>
        {expanded && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="overflow-hidden"
          >
            <div className="border-t border-gray-800 p-4 space-y-4">
              {/* Price Targets */}
              {signal.entry_price && (
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {[
                    { label: "Entry", value: signal.entry_price, color: "text-blue-400" },
                    { label: "Stop Loss", value: signal.stop_loss, color: "text-red-400" },
                    { label: "Target 1", value: signal.take_profit_1, color: "text-emerald-400" },
                    { label: "R/R Ratio", value: signal.risk_reward_ratio ? `1:${signal.risk_reward_ratio}` : null, color: "text-purple-400" },
                  ].map((item) => item.value && (
                    <div key={item.label} className="bg-gray-800/50 rounded-lg p-3">
                      <div className="text-xs text-gray-500 mb-1">{item.label}</div>
                      <div className={`font-mono font-semibold ${item.color}`}>
                        {typeof item.value === "number"
                          ? item.value.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 6 })
                          : item.value
                        }
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Multi-Score Bar */}
              <div className="grid grid-cols-3 gap-3">
                {[
                  { label: "Technical", value: signal.technical_score },
                  { label: "Sentiment", value: signal.sentiment_score ? (signal.sentiment_score + 1) / 2 : undefined },
                  { label: "Confidence", value: signal.confidence_score },
                ].map((score) => score.value !== undefined && (
                  <div key={score.label} className="space-y-1">
                    <div className="flex justify-between text-xs">
                      <span className="text-gray-500">{score.label}</span>
                      <span className="text-gray-400">{Math.round(score.value * 100)}%</span>
                    </div>
                    <div className="confidence-bar">
                      <div
                        className="h-full bg-gradient-to-r from-blue-500 to-cyan-500 rounded-full transition-all"
                        style={{ width: `${score.value * 100}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>

              {/* Explanation */}
              <div className="bg-gray-800/30 rounded-lg p-4">
                <h4 className="text-xs text-gray-400 font-semibold mb-2 flex items-center gap-1">
                  <Info className="h-3.5 w-3.5" />
                  AI Explanation
                </h4>
                <pre className="text-xs text-gray-300 whitespace-pre-wrap font-sans leading-relaxed">
                  {signal.explanation_summary}
                </pre>
              </div>

              {/* Technical Indicators */}
              {signal.indicators_used && (
                <div>
                  <h4 className="text-xs text-gray-400 font-semibold mb-2">Indicators</h4>
                  <div className="flex flex-wrap gap-2">
                    {Object.entries(signal.indicators_used)
                      .filter(([, v]) => v !== null && v !== undefined)
                      .map(([key, value]) => (
                        <div key={key} className="bg-gray-800 px-2.5 py-1 rounded text-xs">
                          <span className="text-gray-500">{key.toUpperCase()}: </span>
                          <span className="text-gray-300 font-mono">
                            {typeof value === "number" ? value.toFixed(2) : String(value)}
                          </span>
                        </div>
                      ))}
                  </div>
                </div>
              )}

              {/* Risk Factors */}
              {signal.risk_factors?.factors?.length > 0 && (
                <div>
                  <h4 className="text-xs text-gray-400 font-semibold mb-2 flex items-center gap-1">
                    <AlertTriangle className="h-3.5 w-3.5 text-amber-500" />
                    Risk Factors
                  </h4>
                  <ul className="space-y-1">
                    {signal.risk_factors.factors.map((f: string, i: number) => (
                      <li key={i} className="text-xs text-amber-400/80 flex items-start gap-1.5">
                        <span className="text-amber-600 mt-0.5">⚠</span>
                        {f}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Actions */}
              <div className="flex items-center gap-3 pt-2 border-t border-gray-800">
                {signal.status === "pending_review" && (
                  <Link
                    href={`/dashboard/verification?signal=${signal.id}`}
                    className="btn-primary text-sm gap-2"
                  >
                    <Shield className="h-4 w-4" />
                    Review & Verify
                  </Link>
                )}
                <Link
                  href={`/dashboard/signals/${signal.id}`}
                  className="btn-secondary text-sm"
                >
                  Full Analysis
                </Link>
              </div>

              {/* Disclaimer */}
              <p className="text-xs text-gray-700 italic">{signal.disclaimer}</p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
