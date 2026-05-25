"use client";

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  TrendingUp, TrendingDown, Activity, Shield, Brain,
  Bell, ChevronRight, Clock, AlertTriangle, CheckCircle2,
} from "lucide-react";
import { ConfidenceBar } from "@/components/ui/ConfidenceBar";
import { RiskBadge } from "@/components/ui/RiskBadge";
import { SignalBadge } from "@/components/ui/SignalBadge";
import { DisclaimerBanner } from "@/components/ui/DisclaimerBanner";
import { useSignals } from "@/hooks/useSignals";
import { useMarketData } from "@/hooks/useMarketData";
import Link from "next/link";

const WATCHLIST = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "AAPL", "NVDA"];

export default function DashboardPage() {
  const { data: signals, isLoading: signalsLoading } = useSignals({ limit: 5 });
  const { data: marketData } = useMarketData("BTC/USDT");

  const pendingCount = signals?.signals?.filter((s: any) => s.status === "pending_review").length || 0;

  return (
    <div className="space-y-6 p-6">
      {/* Disclaimer */}
      <DisclaimerBanner />

      {/* Page Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-gray-500 text-sm mt-1">AI market intelligence overview</p>
        </div>
        <Link href="/dashboard/signals" className="btn-primary gap-2">
          <Brain className="h-4 w-4" />
          Generate Signal
        </Link>
      </div>

      {/* Stats Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {[
          {
            label: "Pending Review",
            value: pendingCount,
            icon: Clock,
            color: "text-amber-500",
            bg: "bg-amber-900/20",
            href: "/dashboard/verification",
          },
          {
            label: "Active Signals",
            value: signals?.signals?.length || 0,
            icon: Brain,
            color: "text-blue-500",
            bg: "bg-blue-900/20",
            href: "/dashboard/signals",
          },
          {
            label: "Risk Alerts",
            value: 2,
            icon: AlertTriangle,
            color: "text-red-500",
            bg: "bg-red-900/20",
            href: "/dashboard/risk",
          },
          {
            label: "Verified Today",
            value: 3,
            icon: CheckCircle2,
            color: "text-emerald-500",
            bg: "bg-emerald-900/20",
            href: "/dashboard/verification",
          },
        ].map((stat) => (
          <Link
            key={stat.label}
            href={stat.href}
            className="card p-5 hover:border-gray-600 transition-colors group"
          >
            <div className="flex items-start justify-between">
              <div>
                <p className="text-sm text-gray-500">{stat.label}</p>
                <p className="text-3xl font-bold text-white mt-1">{stat.value}</p>
              </div>
              <div className={`p-2 rounded-lg ${stat.bg}`}>
                <stat.icon className={`h-5 w-5 ${stat.color}`} />
              </div>
            </div>
            <div className="mt-3 flex items-center gap-1 text-xs text-gray-600 group-hover:text-gray-400 transition-colors">
              View details <ChevronRight className="h-3 w-3" />
            </div>
          </Link>
        ))}
      </div>

      {/* Main Content Grid */}
      <div className="grid lg:grid-cols-3 gap-6">
        {/* Recent Signals */}
        <div className="lg:col-span-2 card">
          <div className="p-5 border-b border-gray-800 flex items-center justify-between">
            <h2 className="font-semibold text-white flex items-center gap-2">
              <Brain className="h-4 w-4 text-blue-500" />
              Recent AI Signals
            </h2>
            <Link href="/dashboard/signals" className="text-xs text-blue-500 hover:underline">
              View all
            </Link>
          </div>
          <div className="divide-y divide-gray-800">
            {signalsLoading ? (
              <div className="p-8 text-center text-gray-500">Loading signals...</div>
            ) : signals?.signals?.length === 0 ? (
              <div className="p-8 text-center text-gray-500">
                No signals yet. Generate your first signal!
              </div>
            ) : (
              signals?.signals?.map((signal: any) => (
                <SignalRow key={signal.id} signal={signal} />
              ))
            )}
          </div>
        </div>

        {/* Right Column */}
        <div className="space-y-6">
          {/* Market Overview */}
          <div className="card p-5">
            <h2 className="font-semibold text-white mb-4 flex items-center gap-2">
              <Activity className="h-4 w-4 text-emerald-500" />
              Market Pulse
            </h2>
            <div className="space-y-3">
              {WATCHLIST.map((symbol) => (
                <MarketRow key={symbol} symbol={symbol} />
              ))}
            </div>
          </div>

          {/* Pending Verifications */}
          {pendingCount > 0 && (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="card p-5 border-amber-900/50 bg-amber-900/10"
            >
              <div className="flex items-start gap-3">
                <div className="p-2 bg-amber-900/30 rounded-lg">
                  <Shield className="h-5 w-5 text-amber-500" />
                </div>
                <div className="flex-1">
                  <h3 className="font-semibold text-white text-sm">
                    {pendingCount} Signal{pendingCount > 1 ? "s" : ""} Awaiting Review
                  </h3>
                  <p className="text-xs text-amber-400/70 mt-1">
                    Review and approve AI signals before taking action.
                  </p>
                  <Link
                    href="/dashboard/verification"
                    className="mt-3 btn-primary text-xs py-1.5 px-3 gap-1 inline-flex"
                  >
                    Review Now <ChevronRight className="h-3 w-3" />
                  </Link>
                </div>
              </div>
            </motion.div>
          )}
        </div>
      </div>
    </div>
  );
}

function SignalRow({ signal }: { signal: any }) {
  return (
    <Link
      href={`/dashboard/signals/${signal.id}`}
      className="flex items-center gap-4 p-4 hover:bg-gray-800/50 transition-colors"
    >
      <SignalBadge type={signal.signal_type} />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <span className="font-semibold text-white text-sm">{signal.symbol}</span>
          <RiskBadge level={signal.risk_score > 0.7 ? "high" : signal.risk_score > 0.4 ? "medium" : "low"} />
        </div>
        <p className="text-xs text-gray-500 mt-0.5 truncate">{signal.explanation_summary?.split("\n")[0]}</p>
      </div>
      <div className="text-right flex-shrink-0">
        <ConfidenceBar value={signal.confidence_score} />
        <p className="text-xs text-gray-600 mt-1">
          {new Date(signal.created_at).toLocaleDateString()}
        </p>
      </div>
    </Link>
  );
}

function MarketRow({ symbol }: { symbol: string }) {
  // Mock data — in production connected via WebSocket
  const mockChange = (Math.random() * 6 - 3).toFixed(2);
  const isUp = parseFloat(mockChange) > 0;

  return (
    <div className="flex items-center justify-between">
      <span className="text-sm text-gray-400">{symbol}</span>
      <div className={`flex items-center gap-1 text-sm font-medium ${isUp ? "text-emerald-500" : "text-red-500"}`}>
        {isUp ? <TrendingUp className="h-3 w-3" /> : <TrendingDown className="h-3 w-3" />}
        {isUp ? "+" : ""}{mockChange}%
      </div>
    </div>
  );
}
