import { sortByJdFrequency } from "../lib/skills";
import type { TermAlignment } from "../types";

export function SkillsTable({ rows }: { rows: TermAlignment[] }) {
  const sorted = sortByJdFrequency(rows);
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-b text-left text-slate-500">
          <th className="py-2">Skill</th>
          <th className="py-2 text-center">Resume</th>
          <th className="py-2 text-center">Job Description</th>
        </tr>
      </thead>
      <tbody>
        {sorted.map((r) => (
          <tr key={r.term} className="border-b last:border-0">
            <td className="py-2 capitalize">
              {r.term}
              <span className="ml-2 text-xs text-slate-400">{r.type}</span>
            </td>
            <td className="py-2 text-center">
              {r.matched ? (
                <span className="tabular-nums">{r.resume_count}</span>
              ) : (
                <span className="font-bold text-match-red" aria-label="missing">✕</span>
              )}
            </td>
            <td className="py-2 text-center tabular-nums">{r.jd_count}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}
