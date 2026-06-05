import { describe, expect, it } from "vitest";
import { render } from "@testing-library/react";
import { HighlightedSkills } from "./HighlightedSkills";

describe("HighlightedSkills", () => {
  it("wraps matched JD terms in <mark>", () => {
    const { container } = render(
      <HighlightedSkills text="I use Python and Kafka daily." terms={["python", "kafka"]} />,
    );
    const marks = [...container.querySelectorAll("mark")].map((m) => m.textContent?.toLowerCase());
    expect(marks).toContain("python");
    expect(marks).toContain("kafka");
  });

  it("is case-insensitive but preserves original casing", () => {
    const { container } = render(
      <HighlightedSkills text="Strong Kubernetes background." terms={["kubernetes"]} />,
    );
    expect(container.querySelector("mark")?.textContent).toBe("Kubernetes");
  });

  it("does not highlight unmatched words", () => {
    const { container } = render(
      <HighlightedSkills text="I use Ruby." terms={["python"]} />,
    );
    expect(container.querySelector("mark")).toBeNull();
  });
});
