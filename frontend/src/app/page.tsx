"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  Brain, TrendingUp, Shield, Users, ChartBar,
  CheckCircle, AlertTriangle, ArrowRight, Zap, Lock
} from "lucide-react";

const FEATURES = [
  {
    icon: Brain,
    title: "Explainable AI",
    description: "Every signal includes full reasoning — indicators used, confidence scores, risk factors. Never a black box.",
    color: "text-blue-500",
  },
  {
    icon: Shield,
    title: "Human-in-the-Loop",
    description: "All AI signals require your explicit approval before any action. Automatic execution is never enabled by default.",
    color: "text-emerald-500",
  },
  {
    icon: TrendingUp,
    title: "Technical Analysis AI",
    description: "XGBoost + Random Forest ensemble analyzing RSI, MACD, Bollinger Bands, volume, trends, and 20+ more indicators.",
    color: "text-purple-500",
  },
  {
    icon: Zap,
    title: "Real-time Sentiment",
    description: "FinBERT NLP analyzes financial news, Reddit, and Twitter/X to gauge market mood in real-time.",
    color: "text-amber-500",
  },
  {
    icon: AlertTriangle,
    title: "Risk Intelligence",
    description: "Multi-factor risk scoring with fake signal detection, anomaly detection, and whale activity monitoring.",
    color: "text-red-500",
  },
  {
    icon: ChartBar,
    title: "Market Scanner",
    description: "AI-powered scanner identifies high-confidence setups across crypto, equities, and forex markets.",
    color: "text-cyan-500",
  },
];

const TIERS = [
  {
    name: "Free",
    price: "$0",
    period: "forever",
    features: [
      "5 AI signals per day",
      "Basic technical analysis",
      "15-min delayed data",
      "10 market scans/day",
      "Human verification panel",
    ],
    missing: ["Real-time data", "Sentiment analysis", "Portfolio AI", "API access"],
    cta: "Get Started",
    href: "/auth/register",
    highlighted: false,
  },
  {
    name: "Pro",
    price: "$49",
    period: "/month",
    features: [
      "50 AI signals per day",
      "Real-time market data",
      "Advanced AI analysis",
      "Sentiment analysis",
      "Risk intelligence",
      "Priority alerts",
      "100 scans/day",
    ],
    missing: ["Portfolio AI", "API access", "Webhooks"],
    cta: "Start 14-day Trial",
    href: "/auth/register?plan=pro",
    highlighted: true,
  },
  {
    name: "Elite",
    price: "$149",
    period: "/month",
    features: [
      "Unlimited AI signals",
      "Portfolio AI intelligence",
      "Developer API access",
      "Webhook integrations",
      "Unlimited market scans",
      "Enterprise analytics",
      "Priority support",
    ],
    missing: [],
    cta: "Go Elite",
    href: "/auth/register?plan=elite",
    highlighted: false,
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gray-950 text-white">
      {/* Disclaimer Banner */}
      <div className="bg-amber-900/30 border-b border-amber-800/50 py-2 px-4 text-center text-xs text-amber-300">
        ⚠️ AI-generated market analysis only. Not financial advice. All trading involves substantial risk of loss.
      </div>

      {/* Navigation */}
      <nav className="sticky top-0 z-50 border-b border-gray-800 bg-gray-950/80 backdrop-blur-xl">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Brain className="h-8 w-8 text-blue-500" />
            <span className="font-bold text-xl">AI Trading</span>
            <span className="text-xs bg-blue-900/50 text-blue-400 px-2 py-0.5 rounded-full border border-blue-800">
              Intelligence
            </span>
          </div>
          <div className="hidden md:flex items-center gap-8 text-sm text-gray-400">
            <a href="#features" className="hover:text-white transition-colors">Features</a>
            <a href="#how-it-works" className="hover:text-white transition-colors">How It Works</a>
            <a href="#pricing" className="hover:text-white transition-colors">Pricing</a>
          </div>
          <div className="flex items-center gap-3">
            <Link href="/auth/login" className="text-sm text-gray-400 hover:text-white transition-colors">
              Sign In
            </Link>
            <Link href="/auth/register" className="btn-primary text-sm">
              Get Started
            </Link>
          </div>
        </div>
      </nav>

      {/* Hero */}
      <section className="relative py-24 px-4 overflow-hidden">
        <div className="absolute inset-0 bg-grid-pattern opacity-30" />
        <div className="absolute inset-0 bg-gradient-radial from-blue-900/20 via-transparent to-transparent" />

        <div className="relative max-w-5xl mx-auto text-center">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
          >
            <div className="inline-flex items-center gap-2 bg-blue-900/30 border border-blue-800/50 rounded-full px-4 py-1.5 text-sm text-blue-400 mb-6">
              <Zap className="h-4 w-4" />
              Enterprise-Grade AI Trading Intelligence
            </div>

            <h1 className="text-5xl md:text-7xl font-bold leading-tight mb-6">
              AI Analysis That{" "}
              <span className="bg-gradient-to-r from-blue-400 via-cyan-400 to-emerald-400 bg-clip-text text-transparent">
                Explains Itself
              </span>
            </h1>

            <p className="text-xl text-gray-400 max-w-3xl mx-auto mb-8 leading-relaxed">
              Trade smarter with AI-powered technical analysis, sentiment intelligence, and
              explainable signals — with mandatory human verification before any action.
              No black box. No false promises.
            </p>

            <div className="flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link
                href="/auth/register"
                className="btn-primary text-base px-8 py-3 gap-2"
              >
                Start for Free <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/dashboard"
                className="btn-secondary text-base px-8 py-3"
              >
                View Demo Dashboard
              </Link>
            </div>

            <p className="text-xs text-gray-600 mt-6">
              AI-generated analysis only. Not financial advice. Past performance does not guarantee future results.
            </p>
          </motion.div>

          {/* Hero Stats */}
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.3 }}
            className="grid grid-cols-2 md:grid-cols-4 gap-6 mt-16 p-6 bg-gray-900/50 backdrop-blur rounded-2xl border border-gray-800"
          >
            {[
              { label: "AI Models", value: "13+" },
              { label: "Technical Indicators", value: "40+" },
              { label: "Data Sources", value: "8+" },
              { label: "Human Approval Required", value: "Always" },
            ].map((stat) => (
              <div key={stat.label} className="text-center">
                <div className="text-3xl font-bold text-white">{stat.value}</div>
                <div className="text-sm text-gray-500 mt-1">{stat.label}</div>
              </div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-24 px-4">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">Built for Serious Traders</h2>
            <p className="text-gray-400 text-lg max-w-2xl mx-auto">
              A complete AI intelligence suite — transparent, explainable, and always requiring
              human judgment.
            </p>
          </div>

          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {FEATURES.map((feature, i) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: i * 0.1 }}
                viewport={{ once: true }}
                className="card p-6 hover:border-gray-600 transition-colors"
              >
                <feature.icon className={`h-8 w-8 ${feature.color} mb-4`} />
                <h3 className="font-semibold text-white mb-2">{feature.title}</h3>
                <p className="text-gray-400 text-sm leading-relaxed">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-24 px-4 bg-gray-900/30">
        <div className="max-w-5xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">How It Works</h2>
            <p className="text-gray-400">The Human-in-the-Loop workflow</p>
          </div>

          <div className="relative">
            {/* Flow line */}
            <div className="absolute left-1/2 top-0 bottom-0 w-px bg-gradient-to-b from-blue-500 to-emerald-500 hidden md:block" />

            {[
              { step: "01", title: "Market Data Ingestion", desc: "Real-time OHLCV, news, sentiment, and macro data feeds are continuously ingested." },
              { step: "02", title: "AI Analysis", desc: "13+ AI models analyze technical patterns, sentiment, risk factors, and external events simultaneously." },
              { step: "03", title: "Explainable Signal", desc: "A fully transparent signal is generated with confidence scores, SHAP values, and plain-English reasoning." },
              { step: "04", title: "Human Verification ✓", desc: "YOU review the signal, override if needed, acknowledge risk — and decide whether to act." },
              { step: "05", title: "Optional Execution", desc: "Only if you approve and explicitly request it. The platform never trades automatically." },
            ].map((step, i) => (
              <motion.div
                key={step.step}
                initial={{ opacity: 0, x: i % 2 === 0 ? -20 : 20 }}
                whileInView={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.4, delay: i * 0.1 }}
                viewport={{ once: true }}
                className={`relative flex items-center gap-8 mb-12 ${
                  i % 2 === 0 ? "md:flex-row" : "md:flex-row-reverse"
                }`}
              >
                <div className={`flex-1 ${i % 2 === 0 ? "md:text-right" : "md:text-left"}`}>
                  <div className="card p-6">
                    <div className="text-blue-500 font-mono text-sm mb-2">{step.step}</div>
                    <h3 className="font-semibold text-white mb-2">{step.title}</h3>
                    <p className="text-gray-400 text-sm">{step.desc}</p>
                  </div>
                </div>
                <div className="hidden md:flex h-10 w-10 rounded-full bg-gray-800 border-2 border-blue-500 items-center justify-center z-10 flex-shrink-0">
                  <CheckCircle className="h-5 w-5 text-blue-500" />
                </div>
                <div className="flex-1 hidden md:block" />
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section id="pricing" className="py-24 px-4">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-bold mb-4">Simple, Transparent Pricing</h2>
            <p className="text-gray-400">Start free. Upgrade when you&apos;re ready.</p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            {TIERS.map((tier, i) => (
              <motion.div
                key={tier.name}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.4, delay: i * 0.1 }}
                viewport={{ once: true }}
                className={`card p-8 relative ${
                  tier.highlighted
                    ? "border-blue-500 shadow-lg shadow-blue-500/10"
                    : ""
                }`}
              >
                {tier.highlighted && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2 bg-blue-600 text-white text-xs font-semibold px-3 py-1 rounded-full">
                    MOST POPULAR
                  </div>
                )}

                <h3 className="text-xl font-bold text-white mb-2">{tier.name}</h3>
                <div className="flex items-baseline gap-1 mb-6">
                  <span className="text-4xl font-bold text-white">{tier.price}</span>
                  <span className="text-gray-500 text-sm">{tier.period}</span>
                </div>

                <ul className="space-y-3 mb-8">
                  {tier.features.map((f) => (
                    <li key={f} className="flex items-start gap-2 text-sm text-gray-300">
                      <CheckCircle className="h-4 w-4 text-emerald-500 flex-shrink-0 mt-0.5" />
                      {f}
                    </li>
                  ))}
                  {tier.missing.map((f) => (
                    <li key={f} className="flex items-start gap-2 text-sm text-gray-600">
                      <div className="h-4 w-4 rounded-full border border-gray-700 flex-shrink-0 mt-0.5" />
                      {f}
                    </li>
                  ))}
                </ul>

                <Link
                  href={tier.href}
                  className={tier.highlighted ? "btn-primary w-full justify-center" : "btn-secondary w-full justify-center"}
                >
                  {tier.cta}
                </Link>
              </motion.div>
            ))}
          </div>

          <p className="text-center text-xs text-gray-600 mt-8">
            All plans include: Human-in-the-Loop verification • Explainable AI • Risk disclaimers • GDPR compliance
          </p>
        </div>
      </section>

      {/* Security */}
      <section className="py-24 px-4 bg-gray-900/30">
        <div className="max-w-5xl mx-auto text-center">
          <Lock className="h-12 w-12 text-blue-500 mx-auto mb-4" />
          <h2 className="text-4xl font-bold mb-4">Enterprise Security</h2>
          <p className="text-gray-400 mb-10 max-w-2xl mx-auto">
            Zero-trust architecture with end-to-end encryption, MFA, RBAC, GDPR compliance,
            and SOC 2 ready infrastructure.
          </p>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            {["Zero-Trust Architecture", "End-to-End Encryption", "MFA Required", "GDPR Compliant",
              "SOC 2 Ready", "Argon2id Passwords", "JWT + OAuth2", "Audit Logging"].map((item) => (
              <div key={item} className="card p-4 text-sm text-gray-400 flex items-center gap-2">
                <CheckCircle className="h-4 w-4 text-emerald-500 flex-shrink-0" />
                {item}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-gray-800 py-12 px-4">
        <div className="max-w-7xl mx-auto">
          <div className="grid md:grid-cols-4 gap-8 mb-8">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <Brain className="h-6 w-6 text-blue-500" />
                <span className="font-bold">AI Trading Intelligence</span>
              </div>
              <p className="text-sm text-gray-500">
                AI-powered market analysis platform with explainable AI and human verification.
              </p>
            </div>
            {[
              { title: "Platform", links: ["Dashboard", "Market Scanner", "AI Signals", "Risk Analysis"] },
              { title: "Company", links: ["About", "Privacy Policy", "Terms of Service", "Contact"] },
              { title: "Developers", links: ["API Docs", "Webhooks", "SDK", "Status Page"] },
            ].map((col) => (
              <div key={col.title}>
                <h4 className="font-semibold text-white mb-4">{col.title}</h4>
                <ul className="space-y-2">
                  {col.links.map((link) => (
                    <li key={link}>
                      <a href="#" className="text-sm text-gray-500 hover:text-white transition-colors">
                        {link}
                      </a>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>

          <div className="border-t border-gray-800 pt-8">
            <p className="text-xs text-gray-600 text-center leading-relaxed max-w-4xl mx-auto">
              ⚠️ <strong>IMPORTANT DISCLAIMER:</strong> AI Trading Intelligence provides AI-generated
              market analysis for informational and educational purposes only. This platform does NOT
              constitute financial advice, investment recommendations, or solicitation to buy or sell
              securities. All trading decisions are made exclusively by the user. Past performance
              does not guarantee future results. Trading involves substantial risk of loss.
              Always consult a qualified financial advisor before making investment decisions.
            </p>
            <p className="text-xs text-gray-700 text-center mt-4">
              © 2024 AI Trading Intelligence. All rights reserved.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
