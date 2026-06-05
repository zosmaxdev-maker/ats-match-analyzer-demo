import { describe, expect, it } from "vitest";
import { render, screen } from "@testing-library/react";
import { MatchGauge } from "./MatchGauge";

describe("MatchGauge", () => {
  it("shows the rounded match percentage", () => {
    render(<MatchGauge percent={83.4} />);
    expect(screen.getByText("83%")).toBeInTheDocument();
  });

  it("renders an SVG ring", () => {
    const { container } = render(<MatchGauge percent={50} />);
    expect(container.querySelector("svg")).toBeInTheDocument();
    expect(container.querySelectorAll("circle").length).toBeGreaterThanOrEqual(2);
  });
});
