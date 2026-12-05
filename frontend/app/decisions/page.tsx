"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckSquare, Download } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchDecisions, getDecisionsExportUrl } from "@/lib/api";
import { formatDecisionLabel, formatTimestamp } from "@/lib/utils";
import type { DecisionSummary } from "@/types/brasswork";

export default function DecisionsPage() {
  const [items, setItems] = useState<(DecisionSummary & { applicant_name: string; requested_areas: string[] })[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDecisions()
      .then((res) => setItems(res.items))
      .catch((err) => setError(err.message || "Failed to load decisions"))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Staff Decisions</h1>
          <p className="mt-1 text-sm text-slate-500">
            Audit trail of every human staff decision recorded across Brasswork Makerspace applications.
          </p>
        </div>
        <a
          href={getDecisionsExportUrl()}
          download="decisions.csv"
          className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-slate-800"
        >
          <Download className="h-4 w-4" />
          Export decisions.csv
        </a>
      </div>

      {error && (
        <Card className="border-amber-200 bg-amber-50">
          <CardContent className="p-4 text-sm text-amber-800">{error}</CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <CheckSquare className="h-4 w-4 text-emerald-700" />
            Chronological Decision Log ({items.length})
          </CardTitle>
          <CardDescription>
            Historical decisions are preserved in full; updating an application appends a new record.
          </CardDescription>
        </CardHeader>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                  <th className="px-4 py-3">Timestamp</th>
                  <th className="px-4 py-3">Applicant</th>
                  <th className="px-4 py-3">Application ID</th>
                  <th className="px-4 py-3">Decision</th>
                  <th className="px-4 py-3">Reason / Info Requested</th>
                  <th className="px-4 py-3">Staff Note</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {loading ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-10 text-center text-slate-500">
                      Loading decisions...
                    </td>
                  </tr>
                ) : items.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="px-4 py-12 text-center text-slate-500">
                      No staff decisions recorded yet. Open an application from{" "}
                      <Link href="/applications" className="font-medium text-slate-900 underline">
                        Applications
                      </Link>{" "}
                      to record a decision.
                    </td>
                  </tr>
                ) : (
                  items.map((row) => (
                    <tr key={row.id} className="hover:bg-slate-50/70">
                      <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-600">
                        {formatTimestamp(row.created_at)}
                      </td>
                      <td className="px-4 py-3 font-medium text-slate-900">
                        <Link href={`/applications/${row.application_id}`} className="hover:text-amber-700">
                          {row.applicant_name}
                        </Link>
                      </td>
                      <td className="px-4 py-3 font-mono text-xs text-slate-700">{row.application_id}</td>
                      <td className="px-4 py-3">
                        <Badge
                          variant={
                            row.decision === "book_induction"
                              ? "pass"
                              : row.decision === "ask_more_info"
                              ? "unclear"
                              : "fail"
                          }
                        >
                          {formatDecisionLabel(row.decision)}
                        </Badge>
                      </td>
                      <td className="max-w-xs px-4 py-3 text-xs text-slate-700">
                        {row.reason || <span className="text-slate-400">—</span>}
                      </td>
                      <td className="max-w-xs px-4 py-3 text-xs text-slate-600">
                        {row.staff_note || <span className="text-slate-400">—</span>}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
