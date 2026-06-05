import { gaugeColor } from "../lib/gauge";

export function SubScoreBar({
  label, percent, issues,
}: { label: string; percent: number; issues: number }) {
  return (
    <div className="space-y-1">
      <div className="flex items-baseline justify-between text-sm">
        <span className="font-medium">{label}</span>
        {issues > 0 ? (
          <span className="text-match-blue">
            {issues} {issues === 1 ? "issue" : "issues"} to fix
          </span>
        ) : (
          <span className="text-match-green">✓</span>
        )}
      </div>
      <div className="h-2 w-full rounded bg-slate-200">
        <div className="h-2 rounded"
          style={{ width: `${Math.max(0, Math.min(100, percent))}%`, background: gaugeColor(percent) }} />
      </div>
    </div>
  );
}
