import { TrendingUp, TrendingDown, Minus, Eye, Bell } from "lucide-react";

const CONFIG = {
  buy:   { label: "BUY",   className: "badge-buy",   Icon: TrendingUp },
  sell:  { label: "SELL",  className: "badge-sell",  Icon: TrendingDown },
  hold:  { label: "HOLD",  className: "badge-hold",  Icon: Minus },
  watch: { label: "WATCH", className: "badge-watch", Icon: Eye },
  alert: { label: "ALERT", className: "badge-hold",  Icon: Bell },
};

export function SignalBadge({ type, size = "sm" }: { type: string; size?: "sm" | "lg" }) {
  const config = CONFIG[type as keyof typeof CONFIG] || CONFIG.hold;
  const { label, className, Icon } = config;
  return (
    <span className={`${className} gap-1 ${size === "lg" ? "text-sm px-3 py-1" : ""}`}>
      <Icon className={size === "lg" ? "h-3.5 w-3.5" : "h-3 w-3"} />
      {label}
    </span>
  );
}
