export function ConfidenceBar({ value }: { value: number }) {
  const pct = Math.round(value * 100);
  const color =
    pct >= 70 ? "from-emerald-500 to-green-400" :
    pct >= 50 ? "from-amber-500 to-yellow-400" :
                "from-red-500 to-orange-400";
  return (
    <div className="confidence-bar w-20">
      <div
        className={`h-full bg-gradient-to-r ${color} rounded-full transition-all duration-500`}
        style={{ width: `${pct}%` }}
      />
    </div>
  );
}
