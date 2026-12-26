import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { DocsShell } from "@/features/docs/docs-shell";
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

  it("renders Ayush-Macbook terminal, collapses MCP details behind Show more, and copies setup commands", () => {
    render(<InstallTerminalSection />);

    expect(screen.getByText("Ayush-Macbook — zsh")).toBeInTheDocument();
    expect(screen.getByText("Install CLI, MCP & SKILL.md")).toBeInTheDocument();
    expect(screen.queryByText("memora_start_session")).not.toBeInTheDocument();

    const toggleBtn = screen.getByRole("button", {
      name: /Show more/i,
    });
    expect(toggleBtn).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(toggleBtn);

    expect(toggleBtn).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText("memora_start_session")).toBeInTheDocument();
    expect(screen.getByText("memora_finish_session")).toBeInTheDocument();

    fireEvent.click(toggleBtn);
    expect(screen.queryByText("memora_start_session")).not.toBeInTheDocument();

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

  it("keeps SkyTearLanding strictly one-pager with Night Split right above footer", () => {
    const { container } = render(<SkyTearLanding />);
    const hrefs = Array.from(container.querySelectorAll("a")).map((a) => a.getAttribute("href"));

    for (const badPath of ["/register", "/dashboard", "/projects"]) {
      expect(hrefs).not.toContain(badPath);
    }
    expect(hrefs).toContain("/login");
    expect(hrefs).toContain("#install-terminal");

    const sections = Array.from(container.querySelectorAll("section, footer")).map(
      (el) => el.id || el.tagName.toLowerCase()
    );
    const termIdx = sections.indexOf("install-terminal");
    const skillsIdx = sections.indexOf("skills-download");
    const handoffIdx = sections.indexOf("handoff-band");
    const footerIdx = sections.indexOf("footer");
    expect(termIdx).toBeGreaterThan(-1);
    expect(skillsIdx).toBeGreaterThan(termIdx);
    expect(handoffIdx).toBeGreaterThan(skillsIdx);
    expect(footerIdx).toBeGreaterThan(handoffIdx);

    expect(screen.getByText("Let's give your agents infinite memory.")).toBeInTheDocument();
    const downloadLink = screen.getByRole("link", { name: "Download skills.md" });
    expect(downloadLink).toHaveAttribute("href", "/SKILL.md");
    expect(downloadLink).toHaveAttribute("download", "SKILL.md");

    const docsLink = screen.getByRole("link", { name: "Read Documentation" });
    expect(docsLink).toHaveAttribute("href", "/docs");

    const topDocsLink = screen.getAllByRole("link", { name: "Docs" })[0];
    expect(topDocsLink).toHaveAttribute("href", "/docs");

    expect(screen.getByLabelText("Claude Code")).toBeInTheDocument();
    expect(screen.getByLabelText("Kiro")).toBeInTheDocument();
    expect(screen.getByLabelText("Antigravity")).toBeInTheDocument();
    expect(screen.getByLabelText("Codex")).toBeInTheDocument();
    expect(screen.getAllByText("Cursor").length).toBeGreaterThan(0);
    expect(screen.getAllByText("VS Code").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Windsurf").length).toBeGreaterThan(0);

    const watchDemoLink = screen.getByRole("link", { name: "Watch demo on YouTube" });
    expect(watchDemoLink).toHaveAttribute("href", "https://youtu.be/wI4nxGEnOBI");
    expect(watchDemoLink).toHaveAttribute("target", "_blank");
    expect(watchDemoLink).toHaveAttribute("rel", "noopener noreferrer");
    expect(screen.getByText("Watch demo")).toBeInTheDocument();
    expect(screen.getByAltText("Watch Oryo demo preview")).toHaveAttribute(
      "src",
      "/landingss/l4.png"
    );
  });

  it("renders /docs portal, toggles light/dark mode, and smooth-scrolls TOC", () => {
    const scrollToSpy = vi.fn();
    window.scrollTo = scrollToSpy;
    const { container } = render(<DocsShell />);

    expect(screen.getByRole("heading", { name: "Introduction" })).toBeInTheDocument();
    expect(screen.getByText("On this page")).toBeInTheDocument();

    const rootEl = container.firstElementChild as HTMLElement;
    expect(rootEl.className).toContain("bg-[#090a0d]");

    const themeBtn = screen.getByRole("button", { name: "Switch to light mode" });
    fireEvent.click(themeBtn);
    expect(rootEl.className).toContain("bg-white");
    expect(screen.getByRole("button", { name: "Switch to dark mode" })).toBeInTheDocument();

    const tocLink = screen.getByRole("link", { name: "Why it matters" });
    fireEvent.click(tocLink);
    expect(scrollToSpy).toHaveBeenCalledWith(
      expect.objectContaining({ behavior: "smooth" })
    );

    fireEvent.click(screen.getByRole("button", { name: "MCP & Tools" }));
    expect(screen.getByRole("heading", { name: "MCP tools reference" })).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Copy page" }));
    expect(navigator.clipboard.writeText).toHaveBeenCalled();
  });
});
