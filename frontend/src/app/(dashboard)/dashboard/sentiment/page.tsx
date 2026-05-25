"use client";

import { useState } from "react";
import { TrendingUp, TrendingDown, Minus, MessageSquare, Newspaper, RefreshCw } from "lucide-react";
import { useSentiment } from "@/hooks/useMarketData";
import { DisclaimerBanner } from "@/components/ui/DisclaimerBanner";

const SYMBOLS = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "AAPL", "NVDA", "TSLA"];

function SentimentGauge({ score }: { score: number }) {
  const pct = ((score + 1) / 2) * 100;
  const color = score > 0.1 ? "#10b981" : score < -0.1 ? "#ef4444" : "#f59e0b";
  const label = score > 0.2 ? "Bullish" : score > 0.05 ? "Slightly Bullish" : score < -0.2 ? "Bearish" : score < -0.05 ? "Slightly Bearish" : "Neutral";
  return (
    <div className="space-y-2">
      <div className="flex justify-between text-xs text-gray-500">
        <span>Bearish</span>
        <span className="font-semibold" style={{ color }}>{label}</span>
        <span>Bullish</span>
      </div>
      <div className="h-3 bg-gray-800 rounded-full overflow-hidden">
        <div
          className="h-full rounded-full transition-all duration-500"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
      <div className="text-center text-2xl font-bold" style={{ color }}>
        {score > 0 ? "+" : ""}{(score * 100).toFixed(1)}
      </div>
    </div>
  );
}

export default function SentimentPage() {
  const [symbol, setSymbol] = useState("BTC/USDT");
  const { data, isLoading, refetch, isFetching } = useSentiment(symbol);

  return (
    <div className="space-y-6 p-6">
      <DisclaimerBanner />

      <div className="flex items-center justify-between flex-wrap gap-4">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <MessageSquare className="h-6 w-6 text-purple-500" />
            Sentiment Dashboard
          </h1>
          <p className="text-sm text-gray-500 mt-1">
            Multi-source NLP sentiment powered by FinBERT + VADER. Pro/Elite plan required.
          </p>
        </div>
        <button onClick={() => refetch()} disabled={isFetching} className="btn-secondary gap-2 text-sm">
          <RefreshCw className={`h-4 w-4 ${isFetching ? "animate-spin" : ""}`} />
          Refresh
        </button>
      </div>

      {/* Symbol Selector */}
      <div className="flex flex-wrap gap-2">
        {SYMBOLS.map((s) => (
          <button
            key={s}
            onClick={() => setSymbol(s)}
            className={`text-sm px-3 py-1.5 rounded-full border transition-colors ${
              symbol === s
                ? "bg-purple-600 border-purple-600 text-white"
                : "border-gray-700 text-gray-500 hover:border-gray-500 hover:text-white"
            }`}
          >
            {s}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="p-12 text-center text-gray-500">Analyzing sentiment...</div>
      ) : data ? (
        <div className="grid md:grid-cols-2 gap-6">
          {/* Aggregate Score */}
          <div className="card p-6">
            <h2 className="font-semibold text-white mb-4">Overall Sentiment — {symbol}</h2>
            <SentimentGauge score={data.score || 0} />
            <div className="mt-4 grid grid-cols-2 gap-3 text-sm">
              <div className="bg-gray-800/50 rounded p-3">
                <div className="text-gray-500 text-xs mb-1">Sources Analyzed</div>
                <div className="text-white font-semibold">
                  {data.sources_analyzed?.join(", ") || "News, Reddit"}
                </div>
              </div>
              <div className="bg-gray-800/50 rounded p-3">
                <div className="text-gray-500 text-xs mb-1">Social Volume</div>
                <div className="text-white font-semibold">{data.social_volume || "—"} posts</div>
              </div>
            </div>
          </div>

          {/* Source Breakdown */}
          <div className="card p-6">
            <h2 className="font-semibold text-white mb-4">Source Breakdown</h2>
            <div className="space-y-4">
              {data.news_sentiment && (
                <div>
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm text-gray-400 flex items-center gap-2">
                      <Newspaper className="h-4 w-4" /> Financial News (FinBERT)
                    </span>
                    <span className={`text-sm font-semibold ${
                      data.news_sentiment.score > 0 ? "text-emerald-400" :
                      data.news_sentiment.score < 0 ? "text-red-400" : "text-gray-400"
                    }`}>
                      {data.news_sentiment.label}
                    </span>
                  </div>
                  <SentimentGauge score={data.news_sentiment.score || 0} />
                </div>
              )}
              {data.social_sentiment && (
                <div className="mt-4">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-sm text-gray-400 flex items-center gap-2">
                      <MessageSquare className="h-4 w-4" /> Social Media (VADER)
                    </span>
                    <span className={`text-sm font-semibold ${
                      data.social_sentiment.score > 0 ? "text-emerald-400" :
                      data.social_sentiment.score < 0 ? "text-red-400" : "text-gray-400"
                    }`}>
                      {data.social_sentiment.label}
                    </span>
                  </div>
                  <SentimentGauge score={data.social_sentiment.score || 0} />
                </div>
              )}
            </div>
          </div>

          {/* Headlines */}
          {data.top_headlines?.length > 0 && (
            <div className="card p-6 md:col-span-2">
              <h2 className="font-semibold text-white mb-4 flex items-center gap-2">
                <Newspaper className="h-4 w-4 text-blue-500" />
                Top Headlines
              </h2>
              <ul className="space-y-2">
                {data.top_headlines.slice(0, 5).map((h: string, i: number) => (
                  <li key={i} className="text-sm text-gray-400 flex items-start gap-2 py-2 border-b border-gray-800 last:border-0">
                    <span className="text-gray-600 font-mono text-xs mt-0.5">{i + 1}.</span>
                    {h}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Fear & Greed (Crypto) */}
          {data.fear_greed_index && (
            <div className="card p-6">
              <h2 className="font-semibold text-white mb-4">Fear & Greed Index</h2>
              <div className="text-center">
                <div className={`text-6xl font-bold mb-2 ${
                  data.fear_greed_index.value < 25 ? "text-red-500" :
                  data.fear_greed_index.value < 45 ? "text-orange-500" :
                  data.fear_greed_index.value < 55 ? "text-amber-500" :
                  data.fear_greed_index.value < 75 ? "text-lime-500" : "text-emerald-500"
                }`}>
                  {data.fear_greed_index.value}
                </div>
                <div className="text-gray-400">{data.fear_greed_index.label}</div>
              </div>
            </div>
          )}
        </div>
      ) : null}

      <div className="disclaimer-banner">
        ⚠️ Sentiment data is AI-generated analysis from public sources. It does not represent
        investment advice. Market sentiment can change rapidly and may not predict price movements.
      </div>
    </div>
  );
}
