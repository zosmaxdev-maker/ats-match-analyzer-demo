export type SkillType = "hard" | "soft" | "other";

export interface TermAlignment {
  term: string;
  type: SkillType;
  jd_count: number;
  resume_count: number;
  matched: boolean;
  weight: number;
}

export interface ScanResult {
  scan_id?: number;
  match_rate: number;
  subscores: Record<string, number>;
  term_alignment: TermAlignment[];
  issues?: Record<string, string[]>;
}

export interface HistoryItem {
  scan_id: number;
  title: string;
  match_rate: number;
  created_at: string;
}
