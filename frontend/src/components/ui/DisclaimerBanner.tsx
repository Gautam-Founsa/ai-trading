import { AlertTriangle } from "lucide-react";

export function DisclaimerBanner() {
  return (
    <div className="disclaimer-banner flex items-start gap-2">
      <AlertTriangle className="h-4 w-4 flex-shrink-0 mt-0.5" />
      <span>
        <strong>AI-generated analysis only. Not financial advice.</strong>{" "}
        All trading involves substantial risk of loss. Past performance does not guarantee
        future results. All decisions are made at your own risk.
      </span>
    </div>
  );
}
