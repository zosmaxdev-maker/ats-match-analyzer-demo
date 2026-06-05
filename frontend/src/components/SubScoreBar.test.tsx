import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { SubScoreBar } from "./SubScoreBar";

describe("SubScoreBar", () => {
  it("shows the label and issue count", () => {
    render(<SubScoreBar label="Hard Skills" percent={38} issues={4} />);
    expect(screen.getByText("Hard Skills")).toBeInTheDocument();
    expect(screen.getByText("4 issues to fix")).toBeInTheDocument();
  });

  it("singularizes a single issue", () => {
    render(<SubScoreBar label="Formatting" percent={90} issues={1} />);
    expect(screen.getByText("1 issue to fix")).toBeInTheDocument();
  });

  it("shows no-issues state when zero", () => {
    render(<SubScoreBar label="Searchability" percent={100} issues={0} />);
    expect(screen.queryByText(/issue/)).not.toBeInTheDocument();
  });
});
