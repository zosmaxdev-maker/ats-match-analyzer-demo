import { describe, expect, it } from "vitest";
import { gaugeDash, gaugeColor } from "./gauge";

describe("gaugeDash", () => {
  it("computes circumference from radius", () => {
    const { circumference } = gaugeDash(50, 50);
    expect(circumference).toBeCloseTo(2 * Math.PI * 50, 3);
  });

  it("dash length is the matched fraction of the circumference", () => {
    const { circumference, dash } = gaugeDash(75, 50);
    expect(dash).toBeCloseTo(circumference * 0.75, 3);
  });

  it("clamps percent to [0, 100]", () => {
    const c = gaugeDash(50, 50).circumference;
    expect(gaugeDash(-10, 50).dash).toBe(0);
    expect(gaugeDash(150, 50).dash).toBeCloseTo(c, 3);
  });
});

describe("gaugeColor", () => {
  it("green at or above 80", () => {
    expect(gaugeColor(83)).toBe("#22c55e");
    expect(gaugeColor(80)).toBe("#22c55e");
  });
  it("amber between 50 and 79", () => {
    expect(gaugeColor(65)).toBe("#f59e0b");
  });
  it("red below 50", () => {
    expect(gaugeColor(31)).toBe("#ef4444");
  });
});
