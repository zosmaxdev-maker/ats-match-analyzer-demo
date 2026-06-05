import { gaugeColor, gaugeDash } from "../lib/gauge";

const R = 52;
const STROKE = 12;
const SIZE = (R + STROKE) * 2;

export function MatchGauge({ percent }: { percent: number }) {
  const { circumference, dash } = gaugeDash(percent, R);
  const color = gaugeColor(percent);
  const center = SIZE / 2;
  return (
    <div className="relative inline-flex items-center justify-center">
      <svg width={SIZE} height={SIZE} className="-rotate-90">
        <circle cx={center} cy={center} r={R} fill="none"
          stroke="#e5e7eb" strokeWidth={STROKE} />
        <circle cx={center} cy={center} r={R} fill="none"
          stroke={color} strokeWidth={STROKE} strokeLinecap="round"
          strokeDasharray={`${dash} ${circumference}`} />
      </svg>
      <span className="absolute text-3xl font-bold tabular-nums" style={{ color }}>
        {Math.round(percent)}%
      </span>
    </div>
  );
}
