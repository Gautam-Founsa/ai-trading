"use client";

import { Crown, CheckCircle, Zap, BarChart3, Key, RefreshCw, ArrowRight } from "lucide-react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { api } from "@/lib/api";
import toast from "react-hot-toast";

const TIERS = [
  {
    id: "free", name: "Free", price: "$0/mo",
    features: ["5 signals/day", "Basic analysis", "Delayed data"],
    color: "text-gray-400", icon: BarChart3,
  },
  {
    id: "pro", name: "Pro", price: "$49/mo",
    features: ["50 signals/day", "Real-time data", "Sentiment AI", "Risk analysis"],
    color: "text-blue-400", icon: Zap,
  },
  {
    id: "elite", name: "Elite", price: "$149/mo",
    features: ["Unlimited signals", "Portfolio AI", "API access", "Webhooks"],
    color: "text-purple-400", icon: Crown,
  },
];

export default function SubscriptionPage() {
  const { data: subscription, isLoading } = useQuery({
    queryKey: ["subscription"],
    queryFn: async () => { const { data } = await api.get("/subscriptions/current"); return data; },
  });

  const { data: usage } = useQuery({
    queryKey: ["usage"],
    queryFn: async () => { const { data } = await api.get("/subscriptions/usage"); return data; },
  });

  const { mutate: createCheckout, isPending } = useMutation({
    mutationFn: async (tier: string) => {
      const { data } = await api.post("/subscriptions/checkout", {
        tier,
        success_url: `${window.location.origin}/dashboard/subscription?success=true`,
        cancel_url: `${window.location.origin}/dashboard/subscription`,
      });
      return data;
    },
    onSuccess: (data) => {
      window.location.href = data.checkout_url;
    },
    onError: () => toast.error("Failed to start checkout"),
  });

  const { mutate: openPortal } = useMutation({
    mutationFn: async () => {
      const { data } = await api.post("/subscriptions/portal", {
        return_url: window.location.href,
      });
      return data;
    },
    onSuccess: (data) => { window.location.href = data.portal_url; },
  });

  const currentTier = subscription?.tier || "free";

  return (
    <div className="space-y-6 p-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Crown className="h-6 w-6 text-purple-500" />
            Subscription
          </h1>
          <p className="text-sm text-gray-500 mt-1">Manage your plan and billing</p>
        </div>
        <button onClick={() => openPortal()} className="btn-secondary text-sm gap-2">
          Manage Billing
        </button>
      </div>

      {/* Current Plan Banner */}
      {subscription && (
        <div className="card p-5 bg-gradient-to-r from-blue-900/20 to-purple-900/20 border-blue-800/50">
          <div className="flex items-center justify-between flex-wrap gap-4">
            <div>
              <div className="text-sm text-gray-400 mb-1">Current Plan</div>
              <div className="text-2xl font-bold text-white capitalize">{currentTier}</div>
              <div className={`text-sm mt-1 ${subscription.status === "active" ? "text-emerald-400" : "text-amber-400"}`}>
                {subscription.status?.replace("_", " ").toUpperCase()}
              </div>
            </div>
            {usage && (
              <div className="grid grid-cols-3 gap-6">
                {[
                  { label: "Signals Today", used: usage.today?.signal_generation || 0, limit: usage.limits?.signals_daily },
                  { label: "API Calls/hr", used: 0, limit: usage.limits?.api_calls_hourly },
                  { label: "Scans Today", used: usage.today?.scan || 0, limit: usage.limits?.scans_daily },
                ].map((item) => (
                  <div key={item.label} className="text-center">
                    <div className="text-xs text-gray-500 mb-1">{item.label}</div>
                    <div className="text-lg font-bold text-white">
                      {item.used}<span className="text-gray-600 text-sm">/{item.limit === 999999 ? "∞" : item.limit}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Plan Cards */}
      <div className="grid md:grid-cols-3 gap-6">
        {TIERS.map((tier) => {
          const isCurrent = currentTier === tier.id;
          return (
            <div key={tier.id} className={`card p-6 ${isCurrent ? "border-blue-500" : ""}`}>
              <div className="flex items-center gap-3 mb-4">
                <tier.icon className={`h-6 w-6 ${tier.color}`} />
                <div>
                  <div className="font-bold text-white">{tier.name}</div>
                  <div className="text-sm text-gray-500">{tier.price}</div>
                </div>
                {isCurrent && (
                  <span className="ml-auto text-xs bg-blue-900/50 text-blue-400 border border-blue-800 px-2 py-0.5 rounded-full">
                    Current
                  </span>
                )}
              </div>

              <ul className="space-y-2 mb-6">
                {tier.features.map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-gray-400">
                    <CheckCircle className="h-4 w-4 text-emerald-500 flex-shrink-0" />
                    {f}
                  </li>
                ))}
              </ul>

              {!isCurrent && tier.id !== "free" && (
                <button
                  onClick={() => createCheckout(tier.id)}
                  disabled={isPending}
                  className="btn-primary w-full justify-center gap-2 text-sm"
                >
                  Upgrade to {tier.name} <ArrowRight className="h-4 w-4" />
                </button>
              )}
              {isCurrent && (
                <div className="text-center text-sm text-emerald-400 font-medium">✓ Active Plan</div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
}
