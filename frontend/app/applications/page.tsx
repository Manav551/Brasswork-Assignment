"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { ArrowUpDown, ChevronLeft, ChevronRight, RotateCcw, Search } from "lucide-react";
import { DecisionBadge, NeedsReviewBadge, RuleResultBadge } from "@/components/StatusBadges";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { fetchApplications } from "@/lib/api";
import { formatTimestamp } from "@/lib/utils";
import type { PaginatedApplicationsResponse } from "@/types/brasswork";

const AREAS = ["WOOD", "ELEC", "PRINT3D", "LASER", "TEXT", "METAL", "ROBOTICS"];

export default function ApplicationsPage() {
  const [search, setSearch] = useState("");
  const [area, setArea] = useState("");
  const [ruleResult, setRuleResult] = useState("");
  const [needsReview, setNeedsReview] = useState("");
  const [decision, setDecision] = useState("");
  const [sort, setSort] = useState("date_desc");
  const [page, setPage] = useState(1);

  const [data, setData] = useState<PaginatedApplicationsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    setLoading(true);
    setError(null);
    fetchApplications({
      search,
      area,
      rule_result: ruleResult,
      needs_review: needsReview,
      decision,
      sort,
      page,
      page_size: 15,
    })
      .then(setData)
      .catch((err) => setError(err.message || "Failed to load applications"))
      .finally(() => setLoading(false));
  }, [search, area, ruleResult, needsReview, decision, sort, page]);

  useEffect(() => {
    const timer = setTimeout(load, 150);
    return () => clearTimeout(timer);
  }, [load]);

  const clearFilters = () => {
    setSearch("");
    setArea("");
    setRuleResult("");
    setNeedsReview("");
    setDecision("");
    setSort("date_desc");
    setPage(1);
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Applications</h1>
          <p className="mt-1 text-sm text-slate-500">
            Search, filter, and open applicant records to inspect deterministic rules and AI reviewer drafts.
          </p>
        </div>
        {data && (
          <div className="text-sm text-slate-600">
            Showing <strong className="text-slate-900">{data.items.length}</strong> of{" "}
            <strong className="text-slate-900">{data.total}</strong> matching applications
          </div>
        )}
      </div>

      {/* Filters bar */}
      <Card>
        <CardContent className="p-4">
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-6">
            <div className="relative lg:col-span-2">
              <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => {
                  setSearch(e.target.value);
                  setPage(1);
                }}
                placeholder="Search by applicant name or APP-ID..."
                className="h-9 w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 text-sm text-slate-900 placeholder:text-slate-400 focus:border-slate-400 focus:outline-none"
              />
            </div>

            <select
              aria-label="Filter by requested area"
              value={area}
              onChange={(e) => {
                setArea(e.target.value);
                setPage(1);
              }}
              className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-slate-400 focus:outline-none"
            >
              <option value="">All Areas</option>
              {AREAS.map((a) => (
                <option key={a} value={a}>
                  {a}
                </option>
              ))}
            </select>

            <select
              aria-label="Filter by rule result"
              value={ruleResult}
              onChange={(e) => {
                setRuleResult(e.target.value);
                setPage(1);
              }}
              className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-slate-400 focus:outline-none"
            >
              <option value="">All Rule Statuses</option>
              <option value="pass">All Rules Pass</option>
              <option value="fail">Has Failed Rule</option>
              <option value="unclear">Has Unclear Rule</option>
            </select>

            <select
              aria-label="Filter by needs review"
              value={needsReview}
              onChange={(e) => {
                setNeedsReview(e.target.value);
                setPage(1);
              }}
              className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-slate-400 focus:outline-none"
            >
              <option value="">All Review Flags</option>
              <option value="true">Needs Review</option>
              <option value="false">Standard</option>
            </select>

            <select
              aria-label="Filter by staff decision"
              value={decision}
              onChange={(e) => {
                setDecision(e.target.value);
                setPage(1);
              }}
              className="h-9 rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 focus:border-slate-400 focus:outline-none"
            >
              <option value="">All Decisions</option>
              <option value="pending">Awaiting Decision</option>
              <option value="book_induction">Book Induction</option>
              <option value="ask_more_info">Ask for More Info</option>
              <option value="decline">Declined</option>
            </select>
          </div>

          <div className="mt-3 flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setSort((prev) => (prev === "date_desc" ? "date_asc" : "date_desc"))}
              >
                <ArrowUpDown className="h-3.5 w-3.5" />
                Submitted: {sort === "date_desc" ? "Newest first" : "Oldest first"}
              </Button>
            </div>
            <Button variant="ghost" size="sm" onClick={clearFilters}>
              <RotateCcw className="h-3.5 w-3.5" />
              Clear filters
            </Button>
          </div>
        </CardContent>
      </Card>

      {error && (
        <Card className="border-rose-200 bg-rose-50">
          <CardContent className="p-4 text-sm text-rose-700">{error}</CardContent>
        </Card>
      )}

      {/* Table */}
      <Card>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 bg-slate-50/80 text-xs font-semibold uppercase tracking-wider text-slate-500">
                <th className="px-4 py-3">Applicant</th>
                <th className="px-4 py-3">Application ID</th>
                <th className="px-4 py-3">Submitted</th>
                <th className="px-4 py-3">Areas</th>
                <th className="px-4 py-3">Channel</th>
                <th className="px-4 py-3">Rule Checks</th>
                <th className="px-4 py-3">AI Review Flag</th>
                <th className="px-4 py-3">Staff Decision</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {loading && !data ? (
                <tr>
                  <td colSpan={9} className="px-4 py-12 text-center text-slate-500">
                    Loading applications...
                  </td>
                </tr>
              ) : data && data.items.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-4 py-12 text-center text-slate-500">
                    No applications match the active filters.
                  </td>
                </tr>
              ) : (
                data?.items.map((item) => (
                  <tr key={item.application_id} className="transition-colors hover:bg-slate-50/80">
                    <td className="px-4 py-3">
                      <div className="font-medium text-slate-900">{item.applicant_name}</div>
                      <div className="text-xs text-slate-500">{item.email || item.phone}</div>
                    </td>
                    <td className="px-4 py-3 font-mono text-xs text-slate-700">
                      {item.application_id}
                    </td>
                    <td className="whitespace-nowrap px-4 py-3 text-xs text-slate-600">
                      {formatTimestamp(item.submitted_at)}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {item.requested_areas.map((a) => (
                          <Badge key={a} variant="dark" className="font-mono text-[11px]">
                            {a}
                          </Badge>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <Badge variant="neutral" className="capitalize">
                        {item.channel || "—"}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-col gap-1">
                        <RuleResultBadge result={item.overall_rule_status} />
                        <span className="text-[11px] text-slate-500">
                          {item.rule_summary.pass || 0}P · {item.rule_summary.fail || 0}F ·{" "}
                          {item.rule_summary.unclear || 0}U
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <NeedsReviewBadge needsReview={item.needs_review} />
                    </td>
                    <td className="px-4 py-3">
                      <DecisionBadge decision={item.latest_decision} />
                    </td>
                    <td className="px-4 py-3 text-right">
                      <Link
                        href={`/applications/${item.application_id}`}
                        className="inline-flex items-center rounded-md border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 shadow-xs hover:bg-slate-50"
                      >
                        Review
                      </Link>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {data && (
          <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3">
            <span className="text-xs text-slate-500">
              Page <strong className="text-slate-900">{data.page}</strong> of{" "}
              <strong className="text-slate-900">{data.total_pages}</strong>
            </span>
            <div className="flex items-center gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={data.page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                <ChevronLeft className="h-4 w-4" />
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={data.page >= data.total_pages}
                onClick={() => setPage((p) => Math.min(data.total_pages, p + 1))}
              >
                Next
                <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
