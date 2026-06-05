import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import App from "./App";

describe("App (empty state)", () => {
  it("renders the title and Match Rate label", () => {
    render(<App />);
    expect(screen.getByText("ATS Match Analyzer")).toBeInTheDocument();
    expect(screen.getByText(/Match Rate/i)).toBeInTheDocument();
  });

  it("offers résumé upload and JD paste controls", () => {
    render(<App />);
    expect(screen.getByLabelText(/résumé|resume/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/job description/i)).toBeInTheDocument();
  });

  it("disables Scan until a résumé and JD are provided", () => {
    render(<App />);
    expect(screen.getByRole("button", { name: /scan/i })).toBeDisabled();
  });
});
