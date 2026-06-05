import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { HistoryPicker } from "./HistoryPicker";

const items = [
  { scan_id: 2, title: "Senior SWE, Ads", match_rate: 66.0, created_at: "2026-06-05T01:00:00" },
  { scan_id: 1, title: "Backend Engineer", match_rate: 80.0, created_at: "2026-06-05T00:00:00" },
];

describe("HistoryPicker", () => {
  it("renders an option per past scan with title and rate", () => {
    render(<HistoryPicker items={items} onSelect={() => {}} />);
    expect(screen.getByRole("option", { name: /Senior SWE, Ads.*66/ })).toBeInTheDocument();
    expect(screen.getByRole("option", { name: /Backend Engineer.*80/ })).toBeInTheDocument();
  });

  it("fires onSelect with the chosen scan_id", async () => {
    const user = userEvent.setup();
    const onSelect = vi.fn();
    render(<HistoryPicker items={items} onSelect={onSelect} />);
    await user.selectOptions(screen.getByRole("combobox"), "1");
    expect(onSelect).toHaveBeenCalledWith(1);
  });

  it("renders nothing when there is no history", () => {
    const { container } = render(<HistoryPicker items={[]} onSelect={() => {}} />);
    expect(container.querySelector("select")).toBeNull();
  });
});
