import { Fragment } from "react";

function escapeRegExp(s: string): string {
  return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

/** Render résumé text with matched JD terms highlighted inline (spec §9). */
export function HighlightedSkills({ text, terms }: { text: string; terms: string[] }) {
  const cleaned = terms.filter(Boolean).map(escapeRegExp);
  if (cleaned.length === 0) return <p className="whitespace-pre-wrap">{text}</p>;

  const pattern = new RegExp(`\\b(${cleaned.join("|")})\\b`, "gi");
  const parts = text.split(pattern);
  return (
    <p className="whitespace-pre-wrap leading-relaxed">
      {parts.map((part, i) =>
        i % 2 === 1 ? (
          <mark key={i} className="rounded bg-green-200 px-0.5">{part}</mark>
        ) : (
          <Fragment key={i}>{part}</Fragment>
        ),
      )}
    </p>
  );
}
