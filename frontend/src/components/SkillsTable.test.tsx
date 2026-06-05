import { describe, expect, it } from "vitest";
import { render, screen, within } from "@testing-library/react";
import { SkillsTable } from "./SkillsTable";
import type { TermAlignment } from "../types";

const rows: TermAlignment[] = [
  { term: "python", type: "hard", jd_count: 1, resume_count: 2, matched: true, weight: 3 },
  { term: "kafka", type: "hard", jd_count: 3, resume_count: 1, matched: true, weight: 6 },
  { term: "airflow", type: "hard", jd_count: 1, resume_count: 0, matched: false, weight: 3 },
];

describe("SkillsTable", () => {
  it("renders a row per term with resume and JD counts", () => {
    render(<SkillsTable rows={rows} />);
    const kafka = screen.getByText("kafka").closest("tr")!;
    expect(within(kafka).getByText("3")).toBeInTheDocument(); // jd_count
    expect(within(kafka).getByText("1")).toBeInTheDocument(); // resume_count
  });

  it("flags missing terms with a ✕ marker", () => {
    render(<SkillsTable rows={rows} />);
    const airflow = screen.getByText("airflow").closest("tr")!;
    expect(within(airflow).getByText("✕")).toBeInTheDocument();
  });

  it("orders rows by JD frequency (kafka first)", () => {
    render(<SkillsTable rows={rows} />);
    const bodyRows = screen.getAllByRole("row").slice(1); // skip header
    expect(within(bodyRows[0]).getByText("kafka")).toBeInTheDocument();
  });
});
