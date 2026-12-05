"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AlertTriangle, ShieldAlert, Sparkles } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { NeedsReviewBadge } from "@/components/StatusBadges";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchApplications, fetchOverviewAnalytics } from "@/lib/api";
import type { ApplicationListItem, OverviewAnalyticsResponse } from "@/types/brasswork";

export default function AiInsightsPage() {
  const [overview, setOverview] = useState<OverviewAnalyticsResponse | null>(null);
  const [flagged, setFlagged] = useState<ApplicationListItem[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      fetchOverviewAnalytics(),
      fetchApplications({ needs_review: "true", page_size: 50 }),
    ])
      .then(([ov, fl]) => {
        setOverview(ov);
        setFlagged(fl.items);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading || !overview) {
    return <div className="h-48 animate-pulse rounded-xl bg-slate-200/80" />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-2">
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">AI Draft Insights</h1>
        <div className="flex items-center gap-2 rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-900">
          <ShieldAlert className="h-4 w-4 shrink-0 text-amber-600" />
          <span>
            AI-generated draft metadata for staff assistance only. Tags and review flags never decide an application outcome.
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-indigo-600" />
              Tag Distribution Across Current Drafts
            </CardTitle>
            <CardDescription>Restricted strictly to the 8 allowed Brasswork tags</CardDescription>
          </CardHeader>
          <CardContent className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={overview.tag_distribution} layout="vertical" margin={{ left: 20, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis type="number" tick={{ fontSize: 12, fill: "#475569" }} />
                <YAxis type="category" dataKey="tag" width={96} tick={{ fontSize: 12, fill: "#334155" }} />
                <Tooltip />
                <Bar dataKey="count" name="Applications" fill="#4f46e5" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-600" />
              Applications Flagged for Human Review ({overview.needs_review_count})
            </CardTitle>
            <CardDescription>
              Includes prompt injections, non-English text, empty descriptions, and rule discrepancies
            </CardDescription>
          </CardHeader>
          <CardContent className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
            {flagged.map((item) => (
              <div key={item.application_id} className="flex items-center justify-between py-2.5">
                <div className="min-w-0">
                  <Link
                    href={`/applications/${item.application_id}`}
                    className="block truncate text-sm font-medium text-slate-900 hover:text-amber-700"
                  >
                    {item.applicant_name}
                  </Link>
                  <div className="mt-0.5 flex flex-wrap items-center gap-1">
                    <span className="font-mono text-xs text-slate-500">{item.application_id}</span>
                    {item.tags.map((t) => (
                      <Badge key={t} variant="ai" className="font-mono text-[10px]">
                        {t}
                      </Badge>
                    ))}
                  </div>
                </div>
                <NeedsReviewBadge needsReview={item.needs_review} />
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
