"use client";

import React, { useEffect, useState } from "react";
import { Play, RefreshCw, Server, Wrench } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchPipelineStatus, runPipelineApi } from "@/lib/api";
import { formatTimestamp } from "@/lib/utils";
import type { PipelineStatusResponse } from "@/types/brasswork";

export default function SettingsPage() {
  const [status, setStatus] = useState<PipelineStatusResponse | null>(null);
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    fetchPipelineStatus()
      .then(setStatus)
      .catch((err) => setError(err.message || "Failed to load pipeline status"));
  };

  useEffect(() => {
    load();
  }, []);

  const triggerRun = async (offline: boolean) => {
    setRunning(true);
    setMessage(null);
    setError(null);
    try {
      const updated = await runPipelineApi(offline);
      setStatus(updated);
      setMessage(
        `Pipeline completed in ${offline ? "offline" : "LLM"} mode: ${updated.current_applications} current applications, ${updated.rule_check_rows} rule checks, ${updated.drafts_count} drafts.`
      );
    } catch (err: any) {
      setError(err.message || "Pipeline run failed");
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">Settings &amp; Pipeline Control</h1>
        <p className="mt-1 text-sm text-slate-500">
          Inspect environment configuration, re-run the CLI pipeline, and verify workshop rules from{" "}
          <code className="rounded bg-slate-100 px-1.5 py-0.5 text-xs">data/areas.json</code>.
        </p>
      </div>

      {message && (
        <Card className="border-emerald-200 bg-emerald-50">
          <CardContent className="p-4 text-sm text-emerald-800">{message}</CardContent>
        </Card>
      )}
      {error && (
        <Card className="border-rose-200 bg-rose-50">
          <CardContent className="p-4 text-sm text-rose-700">{error}</CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Server className="h-4 w-4 text-slate-700" />
              LLM &amp; Pipeline Runtime
            </CardTitle>
            <CardDescription>
              Configured via environment variables (LLM_BASE_URL, LLM_MODEL, LLM_API_KEY)
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4 text-sm">
            {status ? (
              <>
                <div className="grid grid-cols-2 gap-3 rounded-lg bg-slate-50 p-3.5 text-xs">
                  <div>
                    <span className="text-slate-500">Active Draft Mode</span>
                    <div className="mt-1">
                      <Badge variant={status.offline_mode ? "neutral" : "ai"}>
                        {status.offline_mode ? "Offline Deterministic" : "Online LLM"}
                      </Badge>
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-500">LLM Endpoint Configured</span>
                    <div className="mt-1">
                      <Badge variant={status.llm_configured ? "pass" : "unclear"}>
                        {status.llm_configured ? "Configured" : "Not Set"}
                      </Badge>
                    </div>
                  </div>
                  <div>
                    <span className="text-slate-500">LLM_BASE_URL</span>
                    <p className="mt-1 truncate font-mono text-slate-800">{status.llm_base_url || "—"}</p>
                  </div>
                  <div>
                    <span className="text-slate-500">LLM_MODEL</span>
                    <p className="mt-1 truncate font-mono text-slate-800">{status.llm_model || "—"}</p>
                  </div>
                  <div className="col-span-2">
                    <span className="text-slate-500">Last Pipeline Output Refresh</span>
                    <p className="mt-1 font-mono text-slate-800">{formatTimestamp(status.last_run_at)}</p>
                  </div>
                </div>

                <div className="flex flex-wrap gap-2">
                  <Button onClick={() => triggerRun(true)} disabled={running}>
                    <RefreshCw className={`h-4 w-4 ${running ? "animate-spin" : ""}`} />
                    Run Offline Pipeline
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => triggerRun(false)}
                    disabled={running || !status.llm_configured}
                  >
                    <Play className="h-4 w-4" />
                    Run Online LLM Pipeline
                  </Button>
                </div>
              </>
            ) : (
              <p className="text-slate-500">Loading configuration...</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Wrench className="h-4 w-4 text-amber-600" />
              Workshop Areas &amp; Deterministic Rules
            </CardTitle>
            <CardDescription>Source of truth: data/areas.json (reference date 2026-12-01)</CardDescription>
          </CardHeader>
          <CardContent className="divide-y divide-slate-100 text-xs">
            {status?.areas.map((area) => (
              <div key={area.area_id} className="flex items-start justify-between gap-3 py-2.5">
                <div>
                  <div className="flex items-center gap-2">
                    <Badge variant="dark" className="font-mono">{area.area_id}</Badge>
                    <span className="font-semibold text-slate-900">{area.name}</span>
                  </div>
                  <p className="mt-1 text-slate-600">
                    Min age: {area.min_age} · Guardian below: {area.guardian_below} · Induction: {area.induction}
                  </p>
                  <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                    Slots: {area.open_slots.map((s) => `${s[0]} ${s[1]}-${s[2]}`).join(" | ")}
                  </p>
                </div>
                <Badge variant={area.status === "open" ? "pass" : "fail"} className="capitalize">
                  {area.status}
                </Badge>
              </div>
            ))}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
