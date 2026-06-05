import { describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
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

  it("offers a suggest action on missing terms when onSuggest is given", async () => {
    const user = userEvent.setup();
    const onSuggest = vi.fn();
    render(<SkillsTable rows={rows} onSuggest={onSuggest} />);
    const airflow = screen.getByText("airflow").closest("tr")!;
    await user.click(within(airflow).getByRole("button", { name: /suggest/i }));
    expect(onSuggest).toHaveBeenCalledWith("airflow");
  });

  it("does not show a suggest action on matched terms", () => {
    render(<SkillsTable rows={rows} onSuggest={() => {}} />);
    const kafka = screen.getByText("kafka").closest("tr")!;
    expect(within(kafka).queryByRole("button", { name: /suggest/i })).toBeNull();
  });
});
