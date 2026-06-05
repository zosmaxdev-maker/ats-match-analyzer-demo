"""M1 CLI: score a resume text file against a JD text file.

Usage:  python -m app.cli <resume.txt> <jd.txt> [taxonomy.json]
Output: Match Rate, sub-scores, and the gap list of missing JD terms.
"""
from __future__ import annotations

import sys
from pathlib import Path

from app.scoring.scorer import ScanResult, score
from app.scoring.taxonomy import Taxonomy, default_taxonomy


def format_report(result: ScanResult) -> str:
    lines = []
    lines.append(f"Match Rate: {result.match_rate:.1f}%")
    lines.append("")
    lines.append("Sub-scores:")
    for name, val in result.subscores.items():
        lines.append(f"  {name:<14} {val:.1f}%")
    lines.append("")

    missing = sorted(
        (a for a in result.alignment if not a.matched),
        key=lambda a: a.weight, reverse=True,
    )
    if missing:
        lines.append(f"Missing JD terms ({len(missing)}):")
        for a in missing:
            lines.append(f"  ✕ {a.term}  ({a.type}, jd×{a.jd_count}, weight {a.weight:.1f})")
    else:
        lines.append("No missing JD terms — full keyword coverage.")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if len(argv) < 2:
        print("usage: python -m app.cli <resume.txt> <jd.txt> [taxonomy.json]",
              file=sys.stderr)
        return 2
    resume = Path(argv[0]).read_text()
    jd = Path(argv[1]).read_text()
    taxo = Taxonomy.from_file(argv[2]) if len(argv) > 2 else default_taxonomy()
    print(format_report(score(resume, jd, taxo)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
