import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatTimestamp(iso: string | null | undefined): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-IN", {
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function formatDecisionLabel(decision: string): string {
  switch (decision) {
    case "book_induction":
      return "Book Induction";
    case "ask_more_info":
      return "Ask for More Info";
    case "decline":
      return "Decline";
    default:
      return decision;
  }
}
