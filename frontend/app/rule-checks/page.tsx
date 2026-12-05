"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { RotateCcw, Search } from "lucide-react";
import { RuleResultBadge } from "@/components/StatusBadges";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { fetchRuleChecksExplorer } from "@/lib/api";
import type { RuleCheckItem } from "@/types/brasswork";

export default function RuleChecksPage() {
  const [search, setSearch] = useState("");
  const [area, setArea] = useState("");
  const [check, setCheck] = useState("");
  const [result, setResult] = useState("");
  const [rows, setRows] = useState<(RuleCheckItem & { applicant_name: string })[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => {
      setLoading(true);
      fetchRuleChecksExplorer({ search, area, check, result })
        .then((res) => setRows(res.items))
        .finally(() => setLoading(false));
    }, 150);
    return () => clearTimeout(timer);
  }, [search, area, check, result]);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Deterministic Rule Checks</h1>
        <p className="mt-1 text-sm text-slate-500">
          Inspect every row of <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">output/rule_checks.csv</code>{" "}
          evaluated in Python against <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">areas.json</code>.
        </p>
      </div>

      <Card>
        <CardContent className="grid grid-cols-1 gap-3 p-4 md:grid-cols-5">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search APP-ID, applicant, or detail..."
              className="h-9 w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 text-sm focus:border-slate-400 focus:outline-none"
            />
          </div>
          <select
            value={area}
            onChange={(e) => setArea(e.target.value)}
            className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700"
          >
            <option value="">All Areas</option>
            {["WOOD", "ELEC", "PRINT3D", "LASER", "TEXT", "METAL", "ROBOTICS"].map((a) => (
              <option key={a} value={a}>{a}</option>
            ))}
          </select>
          <select
            value={check}
            onChange={(e) => setCheck(e.target.value)}
            className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700"
          >
            <option value="">All Checks</option>
            <option value="area_open">area_open</option>
            <option value="age">age</option>
            <option value="induction">induction</option>
            <option value="availability">availability</option>
          </select>
          <div className="flex gap-2">
            <select
              value={result}
              onChange={(e) => setResult(e.target.value)}
              className="h-9 flex-1 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700"
            >
              <option value="">All Results</option>
              <option value="pass">pass</option>
              <option value="fail">fail</option>
              <option value="unclear">unclear</option>
            </select>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => {
                setSearch("");
                setArea("");
                setCheck("");
                setResult("");
              }}
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </Button>
          </div>
        </CardContent>
      </Card>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <th className="px-4 py-3">Application</th>
                <th className="px-4 py-3">Area</th>
                <th className="px-4 py-3">Check</th>
                <th className="px-4 py-3">Result</th>
                <th className="px-4 py-3">Explanation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading ? (
                <tr>
                  <td colSpan={5} className="px-4 py-10 text-center text-slate-500">Loading rule checks...</td>
                </tr>
              ) : (
                rows.slice(0, 150).map((row, idx) => (
                  <tr key={`${row.application_id}-${row.area_id}-${row.check}-${idx}`} className="hover:bg-slate-50/70">
                    <td className="px-4 py-2.5">
                      <Link href={`/applications/${row.application_id}`} className="font-medium text-slate-900 hover:text-amber-700">
                        {row.applicant_name}
                      </Link>
                      <div className="font-mono text-xs text-slate-500">{row.application_id}</div>
                    </td>
                    <td className="px-4 py-2.5">
                      <Badge variant="dark" className="font-mono text-[11px]">{row.area_id}</Badge>
                    </td>
                    <td className="px-4 py-2.5 font-mono text-xs text-slate-700">{row.check}</td>
                    <td className="px-4 py-2.5">
                      <RuleResultBadge result={row.result} />
                    </td>
                    <td className="px-4 py-2.5 text-xs text-slate-600">{row.detail}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
        {rows.length > 150 && (
          <div className="border-t border-slate-100 px-4 py-2.5 text-xs text-slate-500">
            Showing first 150 of {rows.length} matching rule-check rows. Narrow filters to inspect specific cases.
          </div>
        )}
      </Card>
    </div>
  );
}
