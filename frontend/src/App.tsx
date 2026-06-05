import { useMemo, useState } from "react";
import { MatchGauge } from "./components/MatchGauge";
import { SubScoreBar } from "./components/SubScoreBar";
import { SkillsTable } from "./components/SkillsTable";
import { HighlightedSkills } from "./components/HighlightedSkills";
import { ingestJd, runScan, uploadResume } from "./api";
import type { ScanResult } from "./types";

const SUBSCORE_LABELS: Record<string, string> = {
  hard_skills: "Hard Skills",
  soft_skills: "Soft Skills",
};

export default function App() {
  const [resumeId, setResumeId] = useState<number | null>(null);
  const [resumeName, setResumeName] = useState<string>("");
  const [resumeText, setResumeText] = useState<string>("");
  const [jdText, setJdText] = useState<string>("");
  const [scan, setScan] = useState<ScanResult | null>(null);
  const [tab, setTab] = useState<"skills" | "highlight">("skills");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string>("");

  const canScan = resumeId !== null && jdText.trim().length > 0 && !busy;

  const issuesByType = useMemo(() => {
    const m: Record<string, number> = {};
    for (const a of scan?.term_alignment ?? []) {
      if (!a.matched) m[a.type] = (m[a.type] ?? 0) + 1;
    }
    return m;
  }, [scan]);

  async function onResume(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setBusy(true); setError("");
    try {
      const r = await uploadResume(file);
      setResumeId(r.resume_id);
      setResumeName(file.name);
      setResumeText(r.text);
    } catch (err) { setError(String(err)); } finally { setBusy(false); }
  }

  async function onScan() {
    setBusy(true); setError("");
    try {
      const jd = await ingestJd(jdText, "Pasted JD");
      const result = await runScan(resumeId!, jd.jd_id);
      setScan(result);
    } catch (err) { setError(String(err)); } finally { setBusy(false); }
  }

  const matchedTerms = (scan?.term_alignment ?? []).filter((a) => a.matched).map((a) => a.term);

  return (
    <div className="mx-auto max-w-6xl p-6">
      <h1 className="mb-6 text-2xl font-bold">ATS Match Analyzer</h1>
      <div className="grid grid-cols-1 gap-6 md:grid-cols-[280px_1fr]">
        {/* Left rail */}
        <aside className="space-y-5 rounded-xl border bg-white p-5 shadow-sm">
          <div className="flex flex-col items-center">
            <span className="mb-2 text-sm font-semibold text-slate-500">Match Rate</span>
            <MatchGauge percent={scan?.match_rate ?? 0} />
          </div>

          <div className="space-y-3">
            {Object.entries(scan?.subscores ?? { hard_skills: 0, soft_skills: 0 }).map(
              ([key, val]) => (
                <SubScoreBar key={key} label={SUBSCORE_LABELS[key] ?? key}
                  percent={val} issues={issuesByType[key === "hard_skills" ? "hard" : "soft"] ?? 0} />
              ),
            )}
          </div>

          <div className="space-y-2 border-t pt-4">
            <label className="block text-sm font-medium">
              Résumé (PDF/DOCX)
              <input type="file" accept=".pdf,.docx" onChange={onResume}
                aria-label="Résumé upload"
                className="mt-1 block w-full text-xs file:mr-2 file:rounded file:border-0 file:bg-slate-100 file:px-3 file:py-1" />
            </label>
            {resumeName && <p className="text-xs text-slate-500">✓ {resumeName}</p>}
            <textarea value={jdText} onChange={(e) => setJdText(e.target.value)}
              placeholder="Paste the job description here…"
              className="h-24 w-full rounded border p-2 text-xs" />
            <button onClick={onScan} disabled={!canScan}
              className="w-full rounded bg-match-blue py-2 text-sm font-semibold text-white disabled:opacity-40">
              {busy ? "Scanning…" : scan ? "Rescan" : "Scan"}
            </button>
            {error && <p className="text-xs text-match-red">{error}</p>}
          </div>
        </aside>

        {/* Main panel */}
        <main className="rounded-xl border bg-white p-5 shadow-sm">
          <div className="mb-4 flex gap-4 border-b">
            <button onClick={() => setTab("skills")}
              className={`pb-2 text-sm font-semibold ${tab === "skills" ? "border-b-2 border-match-blue text-match-blue" : "text-slate-500"}`}>
              Skills Comparison
            </button>
            <button onClick={() => setTab("highlight")}
              className={`pb-2 text-sm font-semibold ${tab === "highlight" ? "border-b-2 border-match-blue text-match-blue" : "text-slate-500"}`}>
              Highlighted Skills
            </button>
          </div>

          {!scan ? (
            <p className="py-12 text-center text-sm text-slate-400">
              Upload a résumé and paste a job description, then Scan.
            </p>
          ) : tab === "skills" ? (
            <SkillsTable rows={scan.term_alignment} />
          ) : (
            <HighlightedSkills text={resumeText} terms={matchedTerms} />
          )}
        </main>
      </div>
    </div>
  );
}
