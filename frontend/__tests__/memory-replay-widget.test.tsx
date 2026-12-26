import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { MemoryReplayWidget } from "@/features/landing/memory-replay-widget";

describe("MemoryReplayWidget", () => {
  it("steps through timeline and updates dead-end counters truthfully", () => {
    render(<MemoryReplayWidget />);

    expect(screen.getByText(/Watch the handoff\. Skip every dead end\./i)).toBeInTheDocument();
    expect(screen.getByTestId("off-dead-ends")).toHaveTextContent("0");
    expect(screen.getByTestId("on-dead-ends")).toHaveTextContent("0");

    const stepBtn = screen.getByRole("button", { name: /step forward/i });
    fireEvent.click(stepBtn); // Step 2
    fireEvent.click(stepBtn); // Step 3 (Hard reset)
    fireEvent.click(stepBtn); // Step 4 (Antigravity continues)

    expect(screen.getByTestId("off-dead-ends")).toHaveTextContent("3");
    expect(screen.getByTestId("on-dead-ends")).toHaveTextContent("0");

    fireEvent.click(stepBtn); // Step 5 (0-LLM retest)
    expect(screen.getByText(/0-LLM RETEST/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /reset replay/i }));
    expect(screen.getByTestId("off-dead-ends")).toHaveTextContent("0");
  });
});
