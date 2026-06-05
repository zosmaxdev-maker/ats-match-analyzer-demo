import { describe, expect, it } from "vitest";
import { sortByJdFrequency, splitMatched } from "./skills";
import type { TermAlignment } from "../types";

const row = (p: Partial<TermAlignment>): TermAlignment => ({
  term: "x", type: "hard", jd_count: 1, resume_count: 0,
  matched: false, weight: 1, ...p,
});

describe("sortByJdFrequency", () => {
  it("orders by jd_count descending, then weight", () => {
    const rows = [
      row({ term: "a", jd_count: 1, weight: 3 }),
      row({ term: "b", jd_count: 3, weight: 6 }),
      row({ term: "c", jd_count: 1, weight: 9 }),
    ];
    expect(sortByJdFrequency(rows).map((r) => r.term)).toEqual(["b", "c", "a"]);
  });

  it("does not mutate the input array", () => {
    const rows = [row({ term: "a", jd_count: 1 }), row({ term: "b", jd_count: 2 })];
    const before = rows.map((r) => r.term);
    sortByJdFrequency(rows);
    expect(rows.map((r) => r.term)).toEqual(before);
  });
});

describe("splitMatched", () => {
  it("partitions matched vs missing", () => {
    const rows = [
      row({ term: "a", matched: true }),
      row({ term: "b", matched: false }),
      row({ term: "c", matched: true }),
    ];
    const { matched, missing } = splitMatched(rows);
    expect(matched.map((r) => r.term)).toEqual(["a", "c"]);
    expect(missing.map((r) => r.term)).toEqual(["b"]);
  });
});
