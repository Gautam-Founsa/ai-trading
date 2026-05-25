"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { Shield, CheckCircle, XCircle, AlertTriangle, Clock, Info } from "lucide-react";
import { useVerifications } from "@/hooks/useVerifications";
import { useApproveSignal, useRejectSignal } from "@/hooks/useVerifications";
import toast from "react-hot-toast";

export default function VerificationPage() {
  const { data: verifications, isLoading, refetch } = useVerifications();
  const { mutate: approveSignal, isPending: isApproving } = useApproveSignal();
  const { mutate: rejectSignal, isPending: isRejecting } = useRejectSignal();

  const [activeId, setActiveId] = useState<string | null>(null);
  const [riskAcknowledged, setRiskAcknowledged] = useState(false);
  const [disclaimerAcknowledged, setDisclaimerAcknowledged] = useState(false);
  const [reason, setReason] = useState("");

  const handleApprove = (verificationId: string) => {
    if (!riskAcknowledged || !disclaimerAcknowledged) {
      toast.error("You must acknowledge both the risk and disclaimer to approve.");
      return;
    }
    approveSignal(
      {
        verificationId,
        risk_acknowledged: true,
        disclaimer_acknowledged: true,
        decision_reason: reason,
      },
      {
        onSuccess: () => {
          toast.success("Signal approved. You can now choose to act on this analysis.");
          setActiveId(null);
          setRiskAcknowledged(false);
          setDisclaimerAcknowledged(false);
          setReason("");
          refetch();
        },
        onError: (err: any) => {
          toast.error(err?.response?.data?.detail || "Failed to approve signal");
        },
      }
    );
  };

  const handleReject = (verificationId: string) => {
    rejectSignal(
      { verificationId, decision_reason: reason },
      {
        onSuccess: () => {
          toast.success("Signal rejected.");
          setActiveId(null);
          setReason("");
          refetch();
        },
      }
    );
  };

  return (
    <div className="space-y-6 p-6">
      {/* Header */}
      <div className="flex items-center gap-3">
        <div className="p-2 bg-amber-900/30 rounded-lg">
          <Shield className="h-6 w-6 text-amber-500" />
        </div>
        <div>
          <h1 className="text-2xl font-bold text-white">Human Verification Panel</h1>
          <p className="text-sm text-gray-500 mt-0.5">
            Review, approve, or reject AI signals. Your judgment always takes priority.
          </p>
        </div>
      </div>

      {/* Critical Reminder */}
      <div className="disclaimer-banner flex items-start gap-2">
        <AlertTriangle className="h-4 w-4 flex-shrink-0 mt-0.5" />
        <div>
          <strong>Mandatory Human Verification</strong> — AI signals are for analysis only.
          You must review each signal carefully. Approve only if YOU agree with the analysis.
          Automatic execution is never enabled. All trading decisions are YOUR responsibility.
        </div>
      </div>

      {/* Pending Verifications */}
      {isLoading ? (
        <div className="text-center py-12 text-gray-500">Loading pending verifications...</div>
      ) : verifications?.length === 0 ? (
        <div className="card p-12 text-center">
          <CheckCircle className="h-12 w-12 text-emerald-500 mx-auto mb-4" />
          <h3 className="text-lg font-semibold text-white mb-2">All caught up!</h3>
          <p className="text-gray-500">No signals pending your review.</p>
        </div>
      ) : (
        <div className="space-y-4">
          {verifications?.map((v: any) => (
            <VerificationCard
              key={v.id}
              verification={v}
              isActive={activeId === v.id}
              onActivate={() => setActiveId(activeId === v.id ? null : v.id)}
              onApprove={() => handleApprove(v.id)}
              onReject={() => handleReject(v.id)}
              isApproving={isApproving}
              isRejecting={isRejecting}
              riskAcknowledged={riskAcknowledged}
              disclaimerAcknowledged={disclaimerAcknowledged}
              reason={reason}
              onRiskChange={setRiskAcknowledged}
              onDisclaimerChange={setDisclaimerAcknowledged}
              onReasonChange={setReason}
            />
          ))}
        </div>
      )}
    </div>
  );
}

function VerificationCard({
  verification, isActive, onActivate, onApprove, onReject,
  isApproving, isRejecting, riskAcknowledged, disclaimerAcknowledged,
  reason, onRiskChange, onDisclaimerChange, onReasonChange,
}: any) {
  return (
    <motion.div
      layout
      className="card overflow-hidden"
    >
      {/* Card Header */}
      <div
        className="p-4 cursor-pointer hover:bg-gray-800/30 transition-colors"
        onClick={onActivate}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Clock className="h-5 w-5 text-amber-500" />
            <div>
              <span className="font-semibold text-white">Verification Required</span>
              <span className="text-gray-500 text-sm ml-2">#{verification.signal_id?.slice(0, 8)}</span>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <span className="text-xs bg-amber-900/30 text-amber-400 border border-amber-800/50 px-2 py-0.5 rounded-full">
              PENDING
            </span>
            {verification.expires_at && (
              <span className="text-xs text-gray-600">
                Expires: {new Date(verification.expires_at).toLocaleDateString()}
              </span>
            )}
          </div>
        </div>
      </div>

      {/* Decision Panel */}
      {isActive && (
        <motion.div
          initial={{ height: 0, opacity: 0 }}
          animate={{ height: "auto", opacity: 1 }}
          className="border-t border-gray-800 p-5 space-y-4"
        >
          {/* Required Acknowledgements */}
          <div className="bg-gray-800/50 rounded-lg p-4 space-y-3">
            <h3 className="text-sm font-semibold text-white flex items-center gap-2">
              <Info className="h-4 w-4 text-blue-500" />
              Required Acknowledgements
            </h3>

            <label className="flex items-start gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={riskAcknowledged}
                onChange={(e) => onRiskChange(e.target.checked)}
                className="mt-1 h-4 w-4 text-blue-600 rounded"
              />
              <span className="text-sm text-gray-300">
                <strong>Risk Acknowledgement:</strong> I understand that trading involves
                substantial risk of loss and I may lose some or all of my investment.
                I am making this decision independently.
              </span>
            </label>

            <label className="flex items-start gap-3 cursor-pointer">
              <input
                type="checkbox"
                checked={disclaimerAcknowledged}
                onChange={(e) => onDisclaimerChange(e.target.checked)}
                className="mt-1 h-4 w-4 text-blue-600 rounded"
              />
              <span className="text-sm text-gray-300">
                <strong>Disclaimer Acknowledgement:</strong> I understand this is
                AI-generated analysis only, not financial advice. Past performance
                does not guarantee future results.
              </span>
            </label>
          </div>

          {/* Optional Notes */}
          <div>
            <label className="block text-xs text-gray-500 mb-1.5">
              Decision Notes (optional)
            </label>
            <textarea
              value={reason}
              onChange={(e) => onReasonChange(e.target.value)}
              placeholder="Add your reasoning or override notes..."
              rows={2}
              className="input-field resize-none"
            />
          </div>

          {/* Action Buttons */}
          <div className="flex gap-3 pt-2">
            <button
              onClick={onApprove}
              disabled={isApproving || !riskAcknowledged || !disclaimerAcknowledged}
              className="btn-success flex-1 gap-2"
            >
              <CheckCircle className="h-4 w-4" />
              {isApproving ? "Approving..." : "Approve Signal"}
            </button>
            <button
              onClick={onReject}
              disabled={isRejecting}
              className="btn-danger flex-1 gap-2"
            >
              <XCircle className="h-4 w-4" />
              {isRejecting ? "Rejecting..." : "Reject Signal"}
            </button>
          </div>

          <p className="text-xs text-gray-700 italic text-center">
            Approving marks your agreement with the analysis. It does NOT automatically execute a trade.
          </p>
        </motion.div>
      )}
    </motion.div>
  );
}
