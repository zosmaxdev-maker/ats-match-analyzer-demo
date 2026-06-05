import { describe, expect, it } from "vitest";
import { subscoreRows } from "./subscores";
import type { ScanResult } from "../types";

const scan: ScanResult = {
  match_rate: 60,
  subscores: {
    hard_skills: 50,
    soft_skills: 100,
    searchability: 75,
    formatting: 100,
    recruiter_tips: 66.7,
  },
  term_alignment: [
    { term: "python", type: "hard", jd_count: 1, resume_count: 1, matched: true, weight: 3 },
    { term: "kafka", type: "hard", jd_count: 1, resume_count: 0, matched: false, weight: 3 },
    { term: "airflow", type: "hard", jd_count: 1, resume_count: 0, matched: false, weight: 3 },
    { term: "communication", type: "soft", jd_count: 1, resume_count: 1, matched: true, weight: 1 },
  ],
  issues: {
    searchability: ["No email address found in the header."],
    formatting: [],
    recruiter_tips: ["Uses first-person pronouns (I / we) — drop them in bullets."],
  },
};

describe("subscoreRows", () => {
  it("returns one row per sub-score with a human label", () => {
    const rows = subscoreRows(scan);
    expect(rows.map((r) => r.label)).toEqual([
      "Hard Skills", "Soft Skills", "Searchability", "Formatting", "Recruiter Tips",
    ]);
  });

  it("counts hard/soft issues from missing term_alignment", () => {
    const rows = subscoreRows(scan);
    expect(rows.find((r) => r.key === "hard_skills")!.issues).toBe(2); // kafka, airflow
    expect(rows.find((r) => r.key === "soft_skills")!.issues).toBe(0);
  });

  it("counts diagnostic issues from the issues map", () => {
    const rows = subscoreRows(scan);
    expect(rows.find((r) => r.key === "searchability")!.issues).toBe(1);
    expect(rows.find((r) => r.key === "formatting")!.issues).toBe(0);
    expect(rows.find((r) => r.key === "recruiter_tips")!.issues).toBe(1);
  });

  it("carries the percent through", () => {
    expect(subscoreRows(scan).find((r) => r.key === "hard_skills")!.percent).toBe(50);
  });
});
