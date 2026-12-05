"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  FileCheck,
  FileWarning,
  GitMerge,
  Layers,
  Users,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { DecisionBadge, NeedsReviewBadge, RuleResultBadge } from "@/components/StatusBadges";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchOverviewAnalytics } from "@/lib/api";
import { formatDecisionLabel, formatTimestamp } from "@/lib/utils";
import type { OverviewAnalyticsResponse } from "@/types/brasswork";

const RULE_COLORS: Record<string, string> = {
  pass: "#10b981",
  fail: "#f43f5e",
  unclear: "#f59e0b",
};

export default function OverviewPage() {
  const [data, setData] = useState<OverviewAnalyticsResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchOverviewAnalytics()
      .then(setData)
      .catch((err) => setError(err.message || "Failed to load overview metrics"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <div className="h-8 w-64 animate-pulse rounded-md bg-slate-200" />
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="h-28 animate-pulse rounded-xl bg-slate-200/80" />
          ))}
        </div>
      </div>
    );
  }

  if (error || !data) {
    return (
      <Card className="border-rose-200 bg-rose-50">
        <CardContent className="p-6 text-sm text-rose-700">
          Could not connect to backend API: {error || "Unknown error"}. Ensure FastAPI is running on port 8000.
        </CardContent>
      </Card>
    );
  }

  const kpis = [
    {
      label: "Total Submissions",
      value: data.total_lines,
      sub: `${data.valid_applications} valid JSONL lines`,
      icon: Layers,
      accent: "text-slate-700 bg-slate-100",
    },
    {
      label: "Current Applications",
      value: data.current_applications,
      sub: `${data.rejected_count} rejected · ${data.superseded_count} superseded`,
      icon: Users,
      accent: "text-sky-700 bg-sky-50",
    },
    {
      label: "Needs Human Review",
      value: data.needs_review_count,
      sub: "Flagged by rules or AI draft checks",
      icon: AlertTriangle,
      accent: "text-amber-700 bg-amber-50",
    },
    {
      label: "Decisions Recorded",
      value: data.decisions_recorded_count,
      sub: `${data.awaiting_decision_count} awaiting staff decision`,
      icon: FileCheck,
      accent: "text-emerald-700 bg-emerald-50",
    },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
            Review Overview
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Live queue telemetry, deterministic rule distributions, and recent staff review activity.
          </p>
        </div>
        <Link
          href="/applications"
          className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-slate-800"
        >
          Review Applications
          <ArrowRight className="h-4 w-4" />
        </Link>
      </div>

      {/* Primary KPI row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {kpis.map((kpi) => {
          const Icon = kpi.icon;
          return (
            <Card key={kpi.label}>
              <CardContent className="p-5">
                <div className="flex items-start justify-between">
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                      {kpi.label}
                    </p>
                    <p className="mt-2 text-3xl font-semibold tracking-tight text-slate-900">
                      {kpi.value}
                    </p>
                    <p className="mt-1 text-xs text-slate-500">{kpi.sub}</p>
                  </div>
                  <div className={`rounded-lg p-2.5 ${kpi.accent}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                </div>
              </CardContent>
            </Card>
          );
        })}
      </div>

      {/* Secondary pipeline counts */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <Card>
          <CardContent className="flex items-center justify-between p-4">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-rose-50 p-2 text-rose-600">
                <FileWarning className="h-4 w-4" />
              </div>
              <div>
                <p className="text-xs text-slate-500">Rejected Records</p>
                <p className="text-lg font-semibold text-slate-900">{data.rejected_count}</p>
              </div>
            </div>
            <Badge variant="fail">rejected.csv</Badge>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center justify-between p-4">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-indigo-50 p-2 text-indigo-600">
                <GitMerge className="h-4 w-4" />
              </div>
              <div>
                <p className="text-xs text-slate-500">Superseded Submissions</p>
                <p className="text-lg font-semibold text-slate-900">{data.superseded_count}</p>
              </div>
            </div>
            <Badge variant="info">superseded.csv</Badge>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="flex items-center justify-between p-4">
            <div className="flex items-center gap-3">
              <div className="rounded-lg bg-amber-50 p-2 text-amber-600">
                <Clock className="h-4 w-4" />
              </div>
              <div>
                <p className="text-xs text-slate-500">Awaiting Staff Decision</p>
                <p className="text-lg font-semibold text-slate-900">{data.awaiting_decision_count}</p>
              </div>
            </div>
            <Badge variant="unclear">Queue</Badge>
          </CardContent>
        </Card>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Applications by Workshop Area</CardTitle>
            <CardDescription>Requested access volume across open, closed, and unknown areas</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.applications_by_area} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="area_id" tick={{ fontSize: 12, fill: "#475569" }} />
                <YAxis tick={{ fontSize: 12, fill: "#475569" }} />
                <Tooltip
                  contentStyle={{
                    borderRadius: "8px",
                    borderColor: "#e2e8f0",
                    fontSize: "12px",
                  }}
                />
                <Bar dataKey="application_count" name="Applications" fill="#0f172a" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Rule-Check Distribution</CardTitle>
            <CardDescription>All deterministic check outcomes across requested areas</CardDescription>
          </CardHeader>
          <CardContent className="flex h-72 flex-col items-center justify-center">
            <ResponsiveContainer width="100%" height="78%">
              <PieChart>
                <Pie
                  data={data.rule_result_distribution}
                  dataKey="count"
                  nameKey="result"
                  innerRadius={52}
                  outerRadius={78}
                  paddingAngle={3}
                >
                  {data.rule_result_distribution.map((entry) => (
                    <Cell key={entry.result} fill={RULE_COLORS[entry.result] || "#64748b"} />
                  ))}
                </Pie>
                <Tooltip />
              </PieChart>
            </ResponsiveContainer>
            <div className="flex flex-wrap justify-center gap-4 text-xs">
              {data.rule_result_distribution.map((entry) => (
                <div key={entry.result} className="flex items-center gap-1.5">
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: RULE_COLORS[entry.result] || "#64748b" }}
                  />
                  <span className="capitalize text-slate-600">
                    {entry.result}: <strong className="text-slate-900">{entry.count}</strong>
                  </span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Submission channel + Recent activity */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Submission Channels</CardTitle>
            <CardDescription>Web portal vs paper forms entered by staff</CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="h-44">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={data.applications_by_channel} layout="vertical" margin={{ left: 0, right: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                  <XAxis type="number" tick={{ fontSize: 12, fill: "#475569" }} />
                  <YAxis type="category" dataKey="channel" tick={{ fontSize: 12, fill: "#475569" }} width={60} />
                  <Tooltip />
                  <Bar dataKey="count" name="Count" fill="#f59e0b" radius={[0, 6, 6, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <div className="space-y-2 border-t border-slate-100 pt-3">
              {data.applications_by_channel.map((item) => (
                <div key={item.channel} className="flex items-center justify-between text-xs">
                  <span className="capitalize text-slate-600">{item.channel}</span>
                  <span className="font-semibold text-slate-900">{item.count}</span>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent Applications</CardTitle>
            <CardDescription>Latest valid submissions by timestamp</CardDescription>
          </CardHeader>
          <CardContent className="divide-y divide-slate-100">
            {data.recent_applications.map((app) => (
              <div key={app.application_id} className="flex items-center justify-between py-2.5">
                <div className="min-w-0">
                  <Link
                    href={`/applications/${app.application_id}`}
                    className="block truncate text-sm font-medium text-slate-900 hover:text-amber-700"
                  >
                    {app.applicant_name}
                  </Link>
                  <p className="truncate text-xs text-slate-500">
                    <span className="font-mono">{app.application_id}</span> · {app.requested_areas.join(", ")}
                  </p>
                </div>
                <div className="ml-3 flex shrink-0 items-center gap-1.5">
                  <RuleResultBadge result={app.overall_rule_status} />
                  <NeedsReviewBadge needsReview={app.needs_review} />
                </div>
              </div>
            ))}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent Staff Decisions</CardTitle>
            <CardDescription>Latest human-recorded review actions</CardDescription>
          </CardHeader>
          <CardContent>
            {data.recent_decisions.length === 0 ? (
              <div className="flex flex-col items-center justify-center py-10 text-center">
                <CheckCircle2 className="h-8 w-8 text-slate-300" />
                <p className="mt-2 text-sm font-medium text-slate-700">No decisions recorded yet</p>
                <p className="mt-1 text-xs text-slate-500">
                  Open an application to review its rules and AI draft and record a decision.
                </p>
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {data.recent_decisions.map((dec) => (
                  <div key={dec.id} className="py-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <Link
                        href={`/applications/${dec.application_id}`}
                        className="truncate text-sm font-medium text-slate-900 hover:text-amber-700"
                      >
                        {dec.applicant_name}
                      </Link>
                      <Badge
                        variant={
                          dec.decision === "book_induction"
                            ? "pass"
                            : dec.decision === "ask_more_info"
                            ? "unclear"
                            : "fail"
                        }
                      >
                        {formatDecisionLabel(dec.decision)}
                      </Badge>
                    </div>
                    <p className="mt-0.5 text-xs text-slate-500">
                      <span className="font-mono">{dec.application_id}</span> · {formatTimestamp(dec.created_at)}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
