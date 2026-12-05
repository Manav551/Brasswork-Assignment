"use client";

import React, { useState } from "react";
import {
  CheckCircle2,
  CheckSquare,
  History,
  MessageSquareMore,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { submitDecision } from "@/lib/api";
import { cn, formatDecisionLabel, formatTimestamp } from "@/lib/utils";
import type { DecisionSummary, DecisionType } from "@/types/brasswork";

interface DecisionPanelProps {
  applicationId: string;
  applicantName: string;
  history: DecisionSummary[];
  onDecisionSaved: () => void;
}

const OPTIONS: {
  value: DecisionType;
  label: string;
  description: string;
  icon: React.ComponentType<{ className?: string }>;
  activeClass: string;
}[] = [
  {
    value: "book_induction",
    label: "Book an induction",
    description: "Applicant meets workshop requirements; ready to schedule safety induction.",
    icon: CheckCircle2,
    activeClass: "border-emerald-500 bg-emerald-50/70 ring-1 ring-emerald-500",
  },
  {
    value: "ask_more_info",
    label: "Ask for more information",
    description: "Follow up with the applicant on unclear availability, guardian, or project details.",
    icon: MessageSquareMore,
    activeClass: "border-amber-500 bg-amber-50/70 ring-1 ring-amber-500",
  },
  {
    value: "decline",
    label: "Decline",
    description: "Application cannot proceed (e.g. closed area or minimum age not met).",
    icon: XCircle,
    activeClass: "border-rose-500 bg-rose-50/70 ring-1 ring-rose-500",
  },
];

export function DecisionPanel({
  applicationId,
  applicantName,
  history,
  onDecisionSaved,
}: DecisionPanelProps) {
  const [selected, setSelected] = useState<DecisionType | null>(null);
  const [reason, setReason] = useState("");
  const [staffNote, setStaffNote] = useState("");
  const [validationError, setValidationError] = useState<string | null>(null);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<string | null>(null);

  const needsReason = selected === "decline" || selected === "ask_more_info";

  const handleReviewBeforeConfirm = (e: React.FormEvent) => {
    e.preventDefault();
    setValidationError(null);
    setSubmitError(null);

    if (!selected) {
      setValidationError("Please select one decision option before saving.");
      return;
    }
    if (selected === "decline" && !reason.trim()) {
      setValidationError("A reason is required when declining an application.");
      return;
    }
    if (selected === "ask_more_info" && !reason.trim()) {
      setValidationError("Please specify what information is needed from the applicant.");
      return;
    }
    setConfirmOpen(true);
  };

  const handleConfirmSave = async () => {
    if (!selected) return;
    setSubmitting(true);
    setSubmitError(null);
    try {
      await submitDecision({
        application_id: applicationId,
        decision: selected,
        reason: reason.trim(),
        staff_note: staffNote.trim(),
      });
      setConfirmOpen(false);
      setSelected(null);
      setReason("");
      setStaffNote("");
      onDecisionSaved();
    } catch (err: any) {
      setSubmitError(err.message || "Failed to save staff decision");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <>
      <Card className="border-slate-300 shadow-sm">
        <CardHeader className="border-b border-slate-100 bg-slate-900 text-white rounded-t-xl">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <CheckSquare className="h-4 w-4 text-amber-400" />
              <CardTitle className="text-white">D. Human Staff Decision</CardTitle>
            </div>
            <Badge variant="dark" className="border-slate-700 bg-slate-800 text-amber-300">
              Human Only
            </Badge>
          </div>
          <CardDescription className="text-slate-300">
            Stored separately from AI drafts. Every submission appends to chronological history.
          </CardDescription>
        </CardHeader>

        <CardContent className="space-y-5 pt-5">
          <form onSubmit={handleReviewBeforeConfirm} className="space-y-4">
            <div className="space-y-2.5">
              {OPTIONS.map((opt) => {
                const Icon = opt.icon;
                const isSelected = selected === opt.value;
                return (
                  <label
                    key={opt.value}
                    className={cn(
                      "flex cursor-pointer items-start gap-3 rounded-lg border p-3 transition-all",
                      isSelected
                        ? opt.activeClass
                        : "border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/70"
                    )}
                  >
                    <input
                      type="radio"
                      name="staff-decision"
                      value={opt.value}
                      checked={isSelected}
                      onChange={() => {
                        setSelected(opt.value);
                        setValidationError(null);
                      }}
                      className="mt-1 h-4 w-4 accent-slate-900"
                    />
                    <div className="min-w-0 flex-1">
                      <div className="flex items-center gap-1.5 text-sm font-medium text-slate-900">
                        <Icon className="h-4 w-4 shrink-0" />
                        <span>{opt.label}</span>
                      </div>
                      <p className="mt-0.5 text-xs text-slate-600">{opt.description}</p>
                    </div>
                  </label>
                );
              })}
            </div>

            {needsReason && (
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700">
                  {selected === "decline" ? "Decline Reason (Required)" : "Information Required (Required)"}
                </label>
                <textarea
                  rows={3}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder={
                    selected === "decline"
                      ? "Explain why this application is being declined..."
                      : "Specify the missing guardian, timezone, or project details..."
                  }
                  className="mt-1.5 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-slate-400 focus:outline-none"
                />
              </div>
            )}

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wider text-slate-700">
                Staff Note (Optional)
              </label>
              <textarea
                rows={2}
                value={staffNote}
                onChange={(e) => setStaffNote(e.target.value)}
                placeholder="Internal workshop note (e.g., preferred induction slot or follow-up owner)..."
                className="mt-1.5 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-slate-400 focus:outline-none"
              />
            </div>

            {validationError && (
              <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {validationError}
              </div>
            )}

            <Button type="submit" className="w-full" size="lg">
              <ShieldCheck className="h-4 w-4" />
              Review &amp; Record Decision
            </Button>
          </form>

          {/* Decision History */}
          <div className="border-t border-slate-200 pt-4">
            <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-600">
              <History className="h-3.5 w-3.5" />
              Decision History ({history.length})
            </h4>
            {history.length === 0 ? (
              <p className="mt-2 text-xs text-slate-500">
                No decisions recorded yet for {applicationId}.
              </p>
            ) : (
              <div className="mt-3 space-y-2.5">
                {history.map((item, idx) => (
                  <div
                    key={item.id}
                    className={cn(
                      "rounded-lg border p-3 text-xs",
                      idx === 0 ? "border-slate-300 bg-slate-50" : "border-slate-200 bg-white opacity-85"
                    )}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-1.5">
                        <Badge
                          variant={
                            item.decision === "book_induction"
                              ? "pass"
                              : item.decision === "ask_more_info"
                              ? "unclear"
                              : "fail"
                          }
                        >
                          {formatDecisionLabel(item.decision)}
                        </Badge>
                        {idx === 0 ? (
                          <Badge variant="dark" className="text-[10px]">Current</Badge>
                        ) : (
                          <Badge variant="neutral" className="text-[10px]">Previous</Badge>
                        )}
                      </div>
                      <span className="text-[11px] text-slate-500">{formatTimestamp(item.created_at)}</span>
                    </div>
                    {item.reason && (
                      <p className="mt-1.5 text-slate-800">
                        <strong>{item.decision === "decline" ? "Reason:" : "Requested:"}</strong> {item.reason}
                      </p>
                    )}
                    {item.staff_note && (
                      <p className="mt-1 text-slate-600">
                        <strong>Note:</strong> {item.staff_note}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      {/* Confirmation Dialog */}
      {confirmOpen && selected && (
        <div
          role="dialog"
          aria-modal="true"
          aria-labelledby="confirm-decision-title"
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/60 p-4 backdrop-blur-xs"
        >
          <div className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-6 shadow-xl">
            <h3 id="confirm-decision-title" className="text-lg font-semibold text-slate-900">
              Confirm Staff Decision
            </h3>
            <p className="mt-1 text-sm text-slate-600">
              Please confirm you are recording this official decision for{" "}
              <strong className="text-slate-900">{applicantName}</strong>.
            </p>

            <div className="mt-4 space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs">
              <div className="flex justify-between">
                <span className="text-slate-500">Application ID</span>
                <span className="font-mono font-semibold text-slate-900">{applicationId}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-500">Selected Decision</span>
                <span className="font-semibold text-slate-900">{formatDecisionLabel(selected)}</span>
              </div>
              {reason.trim() && (
                <div className="border-t border-slate-200 pt-2">
                  <span className="text-slate-500">Reason / Info Requested:</span>
                  <p className="mt-0.5 text-slate-800">{reason.trim()}</p>
                </div>
              )}
              {staffNote.trim() && (
                <div className="border-t border-slate-200 pt-2">
                  <span className="text-slate-500">Staff Note:</span>
                  <p className="mt-0.5 text-slate-800">{staffNote.trim()}</p>
                </div>
              )}
            </div>

            {submitError && (
              <div className="mt-3 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
                {submitError}
              </div>
            )}

            <div className="mt-5 flex justify-end gap-2">
              <Button variant="outline" onClick={() => setConfirmOpen(false)} disabled={submitting}>
                Cancel
              </Button>
              <Button onClick={handleConfirmSave} disabled={submitting}>
                {submitting ? "Saving..." : "Confirm & Save Decision"}
              </Button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
