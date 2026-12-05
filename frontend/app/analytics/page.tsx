"use client";

import React, { useEffect, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchOverviewAnalytics } from "@/lib/api";
import type { OverviewAnalyticsResponse } from "@/types/brasswork";

export default function AnalyticsPage() {
  const [data, setData] = useState<OverviewAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchOverviewAnalytics()
      .then(setData)
      .finally(() => setLoading(false));
  }, []);

  if (loading || !data) {
    return <div className="h-56 animate-pulse rounded-xl bg-slate-200/80" />;
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Workshop Analytics</h1>
        <p className="mt-1 text-sm text-slate-500">
          Rule-check breakdowns by workshop area, data hygiene audit (rejected &amp; superseded lines), and staff decision progress.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Rule Check Outcomes by Workshop Area</CardTitle>
          <CardDescription>Pass, Fail, and Unclear deterministic check counts per requested area</CardDescription>
        </CardHeader>
        <CardContent className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data.applications_by_area} margin={{ top: 10, right: 16, left: -12, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
              <XAxis dataKey="area_id" tick={{ fontSize: 12, fill: "#475569" }} />
              <YAxis tick={{ fontSize: 12, fill: "#475569" }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="pass_count" name="Pass" stackId="a" fill="#10b981" />
              <Bar dataKey="unclear_count" name="Unclear" stackId="a" fill="#f59e0b" />
              <Bar dataKey="fail_count" name="Fail" stackId="a" fill="#f43f5e" />
            </BarChart>
          </ResponsiveContainer>
        </CardContent>
      </Card>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Rejected Lines (output/rejected.csv)</CardTitle>
            <CardDescription>Malformed or incomplete lines preserved with original line numbers</CardDescription>
          </CardHeader>
          <CardContent className="divide-y divide-slate-100">
            {data.rejected_records.length === 0 ? (
              <p className="text-sm text-slate-500">No rejected records.</p>
            ) : (
              data.rejected_records.map((rec, i) => (
                <div key={i} className="flex items-start justify-between gap-3 py-2.5 text-xs">
                  <div>
                    <span className="font-mono font-semibold text-slate-900">Line {rec.line_number}</span>
                    {rec.application_id && (
                      <span className="ml-2 font-mono text-slate-500">({rec.application_id})</span>
                    )}
                    <p className="mt-0.5 text-slate-600">{rec.reason}</p>
                  </div>
                  <Badge variant="fail">Rejected</Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Superseded Submissions (output/superseded.csv)</CardTitle>
            <CardDescription>Earlier applications replaced by a person&apos;s latest submission</CardDescription>
          </CardHeader>
          <CardContent className="divide-y divide-slate-100">
            {data.superseded_records.length === 0 ? (
              <p className="text-sm text-slate-500">No superseded records.</p>
            ) : (
              data.superseded_records.map((rec, i) => (
                <div key={i} className="flex items-center justify-between py-2.5 text-xs">
                  <div>
                    <span className="font-mono font-semibold text-slate-800">{rec.application_id}</span>
                    <span className="mx-2 text-slate-400">replaced by</span>
                    <span className="font-mono font-semibold text-emerald-700">{rec.replaced_by}</span>
                  </div>
                  <Badge variant="info">Superseded</Badge>
                </div>
              ))
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
