import type { HistoryItem } from "../types";

export function HistoryPicker({
  items, onSelect,
}: { items: HistoryItem[]; onSelect: (scanId: number) => void }) {
  if (items.length === 0) return null;
  return (
    <select
      aria-label="Scan history"
      defaultValue=""
      onChange={(e) => e.target.value && onSelect(Number(e.target.value))}
      className="w-full rounded border px-2 py-1 text-xs text-slate-600"
    >
      <option value="" disabled>History…</option>
      {items.map((it) => (
        <option key={it.scan_id} value={it.scan_id}>
          {it.title} — {Math.round(it.match_rate)}%
        </option>
      ))}
    </select>
  );
}
