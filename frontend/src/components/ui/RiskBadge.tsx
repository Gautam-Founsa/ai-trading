const CONFIG = {
  low:      { label: "LOW RISK",      className: "bg-emerald-900/30 text-emerald-400 border-emerald-800/50" },
  medium:   { label: "MED RISK",      className: "bg-amber-900/30 text-amber-400 border-amber-800/50" },
  high:     { label: "HIGH RISK",     className: "bg-red-900/30 text-red-400 border-red-800/50" },
  critical: { label: "CRITICAL RISK", className: "bg-purple-900/30 text-purple-400 border-purple-800/50" },
};

export function RiskBadge({ level }: { level: string }) {
  const config = CONFIG[level as keyof typeof CONFIG] || CONFIG.medium;
  return (
    <span className={`text-xs px-2 py-0.5 rounded-full border font-semibold ${config.className}`}>
      {config.label}
    </span>
  );
}
