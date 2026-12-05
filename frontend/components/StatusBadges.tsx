import React from "react";
import { AlertTriangle, CheckCircle2, Clock, HelpCircle, XCircle } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { formatDecisionLabel } from "@/lib/utils";
import type { DecisionSummary, RuleResultType } from "@/types/brasswork";

export function RuleResultBadge({ result }: { result: RuleResultType | string }) {
  if (result === "pass") {
    return (
      <Badge variant="pass">
        <CheckCircle2 className="h-3 w-3" />
        Pass
      </Badge>
    );
  }
  if (result === "fail") {
    return (
      <Badge variant="fail">
        <XCircle className="h-3 w-3" />
        Fail
      </Badge>
    );
  }
  return (
    <Badge variant="unclear">
      <HelpCircle className="h-3 w-3" />
      Unclear
    </Badge>
  );
}

export function NeedsReviewBadge({ needsReview }: { needsReview: boolean }) {
  if (needsReview) {
    return (
      <Badge variant="unclear">
        <AlertTriangle className="h-3 w-3" />
        Needs Review
      </Badge>
    );
  }
  return (
    <Badge variant="neutral">
      Standard
    </Badge>
  );
}

export function DecisionBadge({ decision }: { decision: DecisionSummary | null | undefined }) {
  if (!decision) {
    return (
      <Badge variant="neutral">
        <Clock className="h-3 w-3" />
        Awaiting Decision
      </Badge>
    );
  }
  if (decision.decision === "book_induction") {
    return <Badge variant="pass">{formatDecisionLabel(decision.decision)}</Badge>;
  }
  if (decision.decision === "ask_more_info") {
    return <Badge variant="unclear">{formatDecisionLabel(decision.decision)}</Badge>;
  }
  return <Badge variant="fail">{formatDecisionLabel(decision.decision)}</Badge>;
}
