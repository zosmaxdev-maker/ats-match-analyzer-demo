import type { TermAlignment } from "../types";

/** Sort skill rows by JD frequency desc, then weight desc (spec §9 table). */
export function sortByJdFrequency(rows: TermAlignment[]): TermAlignment[] {
  return [...rows].sort(
    (a, b) => b.jd_count - a.jd_count || b.weight - a.weight,
  );
}

/** Partition rows into matched vs missing, preserving input order. */
export function splitMatched(rows: TermAlignment[]) {
  const matched: TermAlignment[] = [];
  const missing: TermAlignment[] = [];
  for (const r of rows) (r.matched ? matched : missing).push(r);
  return { matched, missing };
}
