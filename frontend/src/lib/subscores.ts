import type { ScanResult } from "../types";

const LABELS: Record<string, string> = {
  hard_skills: "Hard Skills",
  soft_skills: "Soft Skills",
  searchability: "Searchability",
  formatting: "Formatting",
  recruiter_tips: "Recruiter Tips",
};

export interface SubscoreRow {
  key: string;
  label: string;
  percent: number;
  issues: number;
}

/** Build the left-rail sub-score rows: percent + "issues to fix" per category. */
export function subscoreRows(scan: ScanResult): SubscoreRow[] {
  const missingByType = (t: string) =>
    scan.term_alignment.filter((a) => a.type === t && !a.matched).length;

  return Object.entries(scan.subscores).map(([key, percent]) => {
    let issues = 0;
    if (key === "hard_skills") issues = missingByType("hard");
    else if (key === "soft_skills") issues = missingByType("soft");
    else issues = scan.issues?.[key]?.length ?? 0;
    return { key, label: LABELS[key] ?? key, percent, issues };
  });
}
