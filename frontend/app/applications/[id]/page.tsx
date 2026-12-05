"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  AlertTriangle,
  ArrowLeft,
  Calendar,
  Clock,
  FileText,
  Mail,
  Phone,
  Quote,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  User,
} from "lucide-react";
import { DecisionBadge, NeedsReviewBadge, RuleResultBadge } from "@/components/StatusBadges";
import { DecisionPanel } from "@/components/DecisionPanel";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchApplicationDetail } from "@/lib/api";
import { formatTimestamp } from "@/lib/utils";
import type { ApplicationDetailResponse } from "@/types/brasswork";

function FieldRow({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="grid grid-cols-3 gap-2 border-b border-slate-100 py-2 text-sm last:border-b-0">
      <dt className="font-medium text-slate-500">{label}</dt>
      <dd className="col-span-2 text-slate-900">{value}</dd>
    </div>
  );
}

export default function ApplicationDetailPage() {
  const params = useParams<{ id: string }>();
  const appId = params?.id || "";

  const [detail, setDetail] = useState<ApplicationDetailResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadDetail = useCallback(() => {
    if (!appId) return;
    setLoading(true);
    setError(null);
    fetchApplicationDetail(appId)
      .then(setDetail)
      .catch((err) => setError(err.message || "Failed to load application"))
      .finally(() => setLoading(false));
  }, [appId]);

  useEffect(() => {
    loadDetail();
  }, [loadDetail]);

  if (loading) {
    return (
      <div className="space-y-4">
        <div className="h-8 w-56 animate-pulse rounded-md bg-slate-200" />
        <div className="h-64 animate-pulse rounded-xl bg-slate-200/80" />
      </div>
    );
  }

  if (error || !detail) {
    return (
      <div className="space-y-4">
        <Link
          href="/applications"
          className="inline-flex items-center gap-1.5 text-sm font-medium text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to Applications
        </Link>
        <Card className="border-rose-200 bg-rose-50">
          <CardContent className="p-6 text-sm text-rose-700">
            {error || "Application not found"}
          </CardContent>
        </Card>
      </div>
    );
  }

  const app = detail.application;
  const applicant = app.applicant || {};
  const guardian = app.guardian;
  const emergency = app.emergency_contact;
  const availability = app.availability || {};
  const windows: { day?: string; from?: string; to?: string }[] = Array.isArray(availability.windows)
    ? availability.windows
    : [];
  const inductions: { induction?: string; completed_on?: string }[] = Array.isArray(app.inductions)
    ? app.inductions
    : [];
  const draft = detail.draft;

  return (
    <div className="space-y-6">
      {/* Top breadcrumb & summary header */}
      <div className="flex flex-col justify-between gap-4 border-b border-slate-200 pb-5 sm:flex-row sm:items-center">
        <div>
          <Link
            href="/applications"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-500 hover:text-slate-900"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            All Applications
          </Link>
          <div className="mt-2 flex flex-wrap items-center gap-3">
            <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
              {applicant.name || "Unnamed Applicant"}
            </h1>
            <Badge variant="dark" className="font-mono">
              {app.application_id}
            </Badge>
            <DecisionBadge decision={detail.latest_decision} />
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Submitted {formatTimestamp(app.submitted_at)} via{" "}
            <span className="font-medium capitalize text-slate-700">{app.channel || "unknown"}</span>
          </p>
        </div>
      </div>

      {/* Main layout: Sections A & B on left/top, Section C visually separated */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="space-y-6 xl:col-span-7">
          {/* SECTION A: ORIGINAL APPLICATION */}
          <Card>
            <CardHeader className="border-b border-slate-100 bg-slate-50/60">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <FileText className="h-4 w-4 text-slate-700" />
                  <CardTitle>A. Original Application</CardTitle>
                </div>
                <Badge variant="neutral">Source Record (Unmodified)</Badge>
              </div>
              <CardDescription>
                Exact values supplied in applications.jsonl; missing fields are shown explicitly.
              </CardDescription>
            </CardHeader>
            <CardContent className="divide-y divide-slate-100 pt-4">
              <dl>
                <FieldRow
                  label="Applicant Name"
                  value={
                    <span className="inline-flex items-center gap-1.5 font-medium">
                      <User className="h-3.5 w-3.5 text-slate-400" />
                      {applicant.name || <span className="text-slate-400">Not provided</span>}
                    </span>
                  }
                />
                <FieldRow
                  label="Email"
                  value={
                    applicant.email ? (
                      <span className="inline-flex items-center gap-1.5">
                        <Mail className="h-3.5 w-3.5 text-slate-400" />
                        {applicant.email}
                      </span>
                    ) : (
                      <span className="text-slate-400">Not provided</span>
                    )
                  }
                />
                <FieldRow
                  label="Phone"
                  value={
                    applicant.phone ? (
                      <span className="inline-flex items-center gap-1.5 font-mono text-xs">
                        <Phone className="h-3.5 w-3.5 text-slate-400" />
                        {applicant.phone}
                      </span>
                    ) : (
                      <span className="text-slate-400">Not provided</span>
                    )
                  }
                />
                <FieldRow
                  label="Date of Birth"
                  value={
                    <span className="inline-flex items-center gap-1.5 font-mono text-xs">
                      <Calendar className="h-3.5 w-3.5 text-slate-400" />
                      {applicant.date_of_birth || <span className="font-sans text-slate-400">Not provided</span>}
                    </span>
                  }
                />
                <FieldRow
                  label="Stated Age"
                  value={
                    applicant.stated_age !== undefined && applicant.stated_age !== null ? (
                      <span>{applicant.stated_age}</span>
                    ) : (
                      <span className="text-slate-400">Not provided</span>
                    )
                  }
                />
                <FieldRow
                  label="Channel & Timestamp"
                  value={
                    <span>
                      <span className="capitalize">{app.channel || "—"}</span> ·{" "}
                      <span className="font-mono text-xs text-slate-600">{app.submitted_at || "—"}</span>
                    </span>
                  }
                />
                <FieldRow
                  label="Requested Areas"
                  value={
                    <div className="flex flex-wrap gap-1.5">
                      {(app.requested_areas || []).map((area: string) => (
                        <Badge key={area} variant="dark" className="font-mono">
                          {area}
                        </Badge>
                      ))}
                    </div>
                  }
                />
                <FieldRow
                  label="Guardian Details"
                  value={
                    guardian && typeof guardian === "object" ? (
                      <div className="space-y-0.5 text-xs">
                        <div className="font-medium text-slate-900">
                          {guardian.name || "Unnamed"}{" "}
                          {guardian.relationship ? `(${guardian.relationship})` : ""}
                        </div>
                        <div className="text-slate-600">
                          {[guardian.email, guardian.phone].filter(Boolean).join(" · ") || "No contact listed"}
                        </div>
                      </div>
                    ) : (
                      <span className="text-slate-400">None</span>
                    )
                  }
                />
                <FieldRow
                  label="Emergency Contact"
                  value={
                    emergency && typeof emergency === "object" ? (
                      <div className="space-y-0.5 text-xs">
                        <div className="font-medium text-slate-900">
                          {emergency.name || "Not provided"}{" "}
                          {emergency.relationship ? `(${emergency.relationship})` : ""}
                        </div>
                        <div className="font-mono text-slate-600">{emergency.phone || "No phone"}</div>
                      </div>
                    ) : (
                      <span className="text-slate-400">Not provided</span>
                    )
                  }
                />
                <FieldRow
                  label="Availability & TZ"
                  value={
                    <div className="space-y-1.5 text-xs">
                      <div className="inline-flex items-center gap-1.5 font-mono text-slate-700">
                        <Clock className="h-3.5 w-3.5 text-slate-400" />
                        {availability.timezone ? (
                          availability.timezone
                        ) : (
                          <span className="font-sans text-amber-700">Timezone missing</span>
                        )}
                      </div>
                      {windows.length > 0 ? (
                        <div className="flex flex-wrap gap-1.5">
                          {windows.map((w, idx) => (
                            <Badge key={idx} variant="neutral" className="font-mono">
                              {w.day} {w.from}–{w.to}
                            </Badge>
                          ))}
                        </div>
                      ) : (
                        <p className="text-slate-400">No structured weekly windows</p>
                      )}
                      {availability.notes && (
                        <p className="rounded bg-slate-100 px-2 py-1 text-slate-700">
                          Notes: {availability.notes}
                        </p>
                      )}
                    </div>
                  }
                />
                <FieldRow
                  label="Existing Inductions"
                  value={
                    inductions.length > 0 ? (
                      <div className="flex flex-wrap gap-1.5">
                        {inductions.map((ind, idx) => (
                          <Badge key={idx} variant="info" className="font-mono">
                            {ind.induction} · {ind.completed_on || "no date"}
                          </Badge>
                        ))}
                      </div>
                    ) : (
                      <span className="text-slate-400">None on record</span>
                    )
                  }
                />
                <FieldRow
                  label="Experience"
                  value={
                    app.experience ? (
                      <p className="whitespace-pre-wrap rounded-md bg-slate-50 p-2.5 text-sm text-slate-800 ring-1 ring-slate-200/70">
                        {app.experience}
                      </p>
                    ) : (
                      <span className="text-slate-400">Empty</span>
                    )
                  }
                />
                <FieldRow
                  label="Project Idea"
                  value={
                    app.project_idea ? (
                      <p className="whitespace-pre-wrap rounded-md bg-slate-50 p-2.5 text-sm text-slate-800 ring-1 ring-slate-200/70">
                        {app.project_idea}
                      </p>
                    ) : (
                      <span className="text-slate-400">Empty</span>
                    )
                  }
                />
              </dl>
            </CardContent>
          </Card>

          {/* SECTION B: DETERMINISTIC RULE RESULTS */}
          <Card>
            <CardHeader className="border-b border-slate-100 bg-slate-50/60">
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <ShieldCheck className="h-4 w-4 text-emerald-700" />
                  <CardTitle>B. Deterministic Rule Results</CardTitle>
                </div>
                <Badge variant="neutral">Evaluated in Python · Ref 2026-12-01</Badge>
              </div>
              <CardDescription>
                Exact code-evaluated checks against areas.json. Never computed or altered by the LLM.
              </CardDescription>
            </CardHeader>
            <CardContent className="p-0">
              <div className="divide-y divide-slate-100">
                {detail.rule_checks.length === 0 ? (
                  <p className="p-5 text-sm text-slate-500">No rule checks found.</p>
                ) : (
                  detail.rule_checks.map((rc, idx) => (
                    <div
                      key={`${rc.area_id}-${rc.check}-${idx}`}
                      className="flex flex-col justify-between gap-2 px-5 py-3.5 sm:flex-row sm:items-center"
                    >
                      <div className="space-y-0.5">
                        <div className="flex items-center gap-2">
                          <Badge variant="dark" className="font-mono text-[11px]">
                            {rc.area_id}
                          </Badge>
                          <span className="font-mono text-xs font-semibold uppercase tracking-wide text-slate-700">
                            {rc.check}
                          </span>
                        </div>
                        <p className="text-xs text-slate-600">{rc.detail}</p>
                      </div>
                      <div className="shrink-0">
                        <RuleResultBadge result={rc.result} />
                      </div>
                    </div>
                  ))
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* SECTION C: AI-GENERATED REVIEWER DRAFT (Visually Separated) */}
        <div className="space-y-6 xl:col-span-5">
          <Card className="border-indigo-200/90 bg-gradient-to-b from-indigo-50/40 to-white shadow-sm">
            <CardHeader className="border-b border-indigo-100 bg-indigo-50/60">
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Sparkles className="h-4 w-4 text-indigo-600" />
                  <CardTitle className="text-indigo-950">C. AI-Generated Reviewer Draft</CardTitle>
                </div>
                {draft && (
                  <Badge variant="ai" className="font-mono text-[11px]">
                    {draft.drafted_by === "llm" ? draft.model || "llm" : "offline fallback"}
                  </Badge>
                )}
              </div>

              <div className="mt-2 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900">
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
                <span>
                  <strong>AI-generated draft for staff assistance only.</strong> This content is not a final decision.
                </span>
              </div>
            </CardHeader>

            <CardContent className="space-y-5 pt-4">
              {!draft ? (
                <p className="text-sm text-slate-500">No reviewer draft available for this application.</p>
              ) : (
                <>
                  {/* Needs-review callout */}
                  <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-white px-3.5 py-2.5">
                    <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Human Attention Flag
                    </span>
                    <NeedsReviewBadge needsReview={draft.needs_review} />
                  </div>

                  {draft.review_reasons.length > 0 && (
                    <div className="rounded-lg border border-amber-200/80 bg-amber-50/60 p-3.5">
                      <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-amber-900">
                        <AlertTriangle className="h-3.5 w-3.5 text-amber-600" />
                        Reasons for Human Review
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-amber-900">
                        {draft.review_reasons.map((reason, i) => (
                          <li key={i}>{reason}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Summary */}
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Draft Summary
                    </h4>
                    <p className="mt-1.5 text-sm leading-relaxed text-slate-800">{draft.summary}</p>
                  </div>

                  {/* Tags */}
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Assigned Tags
                    </h4>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {draft.tags.length > 0 ? (
                        draft.tags.map((tag) => (
                          <Badge key={tag} variant="ai" className="font-mono">
                            {tag}
                          </Badge>
                        ))
                      ) : (
                        <span className="text-xs text-slate-400">No tags assigned</span>
                      )}
                    </div>
                  </div>

                  {/* Suggested areas */}
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Suggested Workshop Areas
                    </h4>
                    <div className="mt-1.5 space-y-2">
                      {draft.suggested_areas.length > 0 ? (
                        draft.suggested_areas.map((sa, idx) => (
                          <div
                            key={`${sa.area_id}-${idx}`}
                            className="rounded-lg border border-slate-200/80 bg-white p-2.5 text-xs"
                          >
                            <Badge variant="dark" className="font-mono text-[11px]">
                              {sa.area_id}
                            </Badge>
                            <p className="mt-1 text-slate-700">{sa.reason}</p>
                          </div>
                        ))
                      ) : (
                        <span className="text-xs text-slate-400">None suggested</span>
                      )}
                    </div>
                  </div>

                  {/* Evidence */}
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Verbatim Evidence Quotes
                    </h4>
                    <div className="mt-1.5 space-y-2">
                      {draft.evidence.length > 0 ? (
                        draft.evidence.map((ev, idx) => (
                          <blockquote
                            key={idx}
                            className="rounded-lg border-l-2 border-indigo-400 bg-white p-2.5 text-xs text-slate-700 shadow-xs"
                          >
                            <div className="flex items-center gap-1 font-mono text-[10px] uppercase text-indigo-600">
                              <Quote className="h-3 w-3" />
                              {ev.field}
                            </div>
                            <p className="mt-1 italic text-slate-800">&ldquo;{ev.quote}&rdquo;</p>
                          </blockquote>
                        ))
                      ) : (
                        <span className="text-xs text-slate-400">No verbatim quotes extracted</span>
                      )}
                    </div>
                  </div>

                  {/* Questions for staff */}
                  <div>
                    <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Questions for Staff
                    </h4>
                    {draft.questions_for_staff.length > 0 ? (
                      <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-slate-700">
                        {draft.questions_for_staff.map((q, i) => (
                          <li key={i}>{q}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="mt-1 text-xs text-slate-400">No follow-up questions generated.</p>
                    )}
                  </div>
                </>
              )}
            </CardContent>
          </Card>

          <DecisionPanel
            applicationId={app.application_id}
            applicantName={applicant.name || app.application_id}
            history={detail.decision_history}
            onDecisionSaved={loadDetail}
          />
        </div>
      </div>
    </div>
  );
}
