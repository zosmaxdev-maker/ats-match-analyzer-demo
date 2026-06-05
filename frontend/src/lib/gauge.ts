/** SVG ring math for the Match Rate gauge (spec §9). */
export function gaugeDash(percent: number, radius: number) {
  const clamped = Math.max(0, Math.min(100, percent));
  const circumference = 2 * Math.PI * radius;
  const dash = (circumference * clamped) / 100;
  return { circumference, dash };
}

/** Traffic-light color for a match percentage. */
export function gaugeColor(percent: number): string {
  if (percent >= 80) return "#22c55e"; // green
  if (percent >= 50) return "#f59e0b"; // amber
  return "#ef4444"; // red
}
