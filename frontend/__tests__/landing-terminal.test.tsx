import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { InstallTerminalSection } from "@/features/landing/apple-terminal";
import { SkyTearLanding } from "@/features/landing/sky-tear-landing";

class MockIntersectionObserver {
  private callback: IntersectionObserverCallback;

  constructor(callback: IntersectionObserverCallback) {
    this.callback = callback;
  }

  observe(target: Element): void {
    this.callback(
      [{ isIntersecting: true, target } as IntersectionObserverEntry],
      this as unknown as IntersectionObserver
    );
  }

  disconnect(): void {}
  unobserve(): void {}
  takeRecords(): IntersectionObserverEntry[] {
    return [];
  }
  root = null;
  rootMargin = "";
  thresholds = [0];
}

describe("Landing terminal & one-pager", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    Object.defineProperty(globalThis, "IntersectionObserver", {
      value: MockIntersectionObserver,
      configurable: true,
    });
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText: vi.fn().mockResolvedValue(undefined) },
      configurable: true,
    });
    Object.defineProperty(HTMLCanvasElement.prototype, "getContext", {
      value: vi.fn().mockReturnValue(null),
      configurable: true,
    });
    Object.defineProperty(window, "matchMedia", {
      value: vi.fn().mockReturnValue({ matches: true }),
      configurable: true,
    });
  });

  it("renders Ayush-Macbook terminal, MCP details, and copies setup commands", () => {
    render(<InstallTerminalSection />);

    expect(screen.getByText("Ayush-Macbook — zsh")).toBeInTheDocument();
    expect(screen.getByText("Install CLI, MCP & SKILL.md")).toBeInTheDocument();
    expect(screen.getByText("memora_start_session")).toBeInTheDocument();
    expect(screen.getByText("memora_finish_session")).toBeInTheDocument();

    const copyAllBtn = screen.getByRole("button", { name: "Copy all setup commands" });
    fireEvent.click(copyAllBtn);
    expect(navigator.clipboard.writeText).toHaveBeenCalledWith(
      [
        "pip install git+https://github.com/ayushkumar2601/Oryo.git",
        "oryo init",
        "npx skills add ayushkumar2601/Oryo --skill oryo-shared-memory -y",
        "oryo doctor",
      ].join("\n")
    );
  });

  it("keeps SkyTearLanding strictly one-pager with zero auth/dashboard redirects", () => {
    const { container } = render(<SkyTearLanding />);
    const hrefs = Array.from(container.querySelectorAll("a")).map((a) => a.getAttribute("href"));

    for (const badPath of ["/login", "/register", "/dashboard", "/projects"]) {
      expect(hrefs).not.toContain(badPath);
    }
    expect(hrefs).toContain("#install-terminal");

    expect(screen.getByLabelText("Claude Code")).toBeInTheDocument();
    expect(screen.getByLabelText("Kiro")).toBeInTheDocument();
    expect(screen.getByLabelText("Antigravity")).toBeInTheDocument();
    expect(screen.getByLabelText("Codex")).toBeInTheDocument();
    expect(screen.getAllByText("Cursor").length).toBeGreaterThan(0);
    expect(screen.getAllByText("VS Code").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Windsurf").length).toBeGreaterThan(0);
  });
});
