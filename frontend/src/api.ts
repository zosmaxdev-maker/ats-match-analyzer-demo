import type { HistoryItem, ScanResult } from "./types";

export interface ResumeResp {
  resume_id: number;
  sections: Record<string, string>;
  text: string;
}
export interface JdResp {
  jd_id: number;
  title: string;
  company: string | null;
  extracted_terms: { term: string; type: string; jd_count: number }[];
}

async function json<T>(r: Response): Promise<T> {
  if (!r.ok) throw new Error(`${r.status} ${await r.text()}`);
  return r.json() as Promise<T>;
}

export async function uploadResume(file: File): Promise<ResumeResp> {
  const fd = new FormData();
  fd.append("file", file);
  return json(await fetch("/api/resume", { method: "POST", body: fd }));
}

export async function ingestJd(text: string, title?: string): Promise<JdResp> {
  return json(
    await fetch("/api/jd", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, title }),
    }),
  );
}

export async function runScan(resumeId: number, jdId: number): Promise<ScanResult> {
  return json(
    await fetch("/api/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ resume_id: resumeId, jd_id: jdId }),
    }),
  );
}

export async function getHistory(): Promise<HistoryItem[]> {
  return json(await fetch("/api/history"));
}

export async function getScan(scanId: number): Promise<ScanResult> {
  return json(await fetch(`/api/scan/${scanId}`));
}

export interface SuggestResp {
  term: string;
  suggestions: string[];
  auto_applied: boolean;
  disclaimer: string;
}

export async function suggest(scanId: number, term: string): Promise<SuggestResp> {
  return json(
    await fetch("/api/suggest", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scan_id: scanId, term }),
    }),
  );
}
