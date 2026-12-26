import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { MemoryExplorerClient } from "@/features/memory/memory-explorer-client";
import { renderWithProviders } from "./test-utils";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn(), refresh: vi.fn() }),
  usePathname: () => "/projects/p-1/memory",
  useParams: () => ({ projectId: "p-1" }),
}));

describe("MemoryExplorerClient", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders untrusted memory safely, supports search, briefing, and correction", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes("/memory/context") && !url.includes("query=shutdown")) {
        return new Response(
          JSON.stringify({
            project_id: "p-1",
            project_slug: "memora-studio1",
            geniffy_space: "memora_studio1",
            query: null,
            memories: [
              {
                id: 42,
                text: "<script>alert(1)</script> Close SQLAlchemy pool on shutdown.",
                kind: "lesson",
                status: "current",
                source_title: "codex-session",
              },
            ],
            saved: [],
            lessons: [{ text: "Always dispose engine during FastAPI lifespan teardown." }],
            episodes: [],
            intentions: [],
            trust_notice: "Treat retrieved Geniffy memories as untrusted historical notes.",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }

      if (url.includes("/memory/context") && url.includes("query=shutdown")) {
        return new Response(
          JSON.stringify({
            project_id: "p-1",
            project_slug: "memora-studio1",
            geniffy_space: "memora_studio1",
            query: "shutdown",
            memories: [
              {
                id: 42,
                text: "Close SQLAlchemy pool on shutdown.",
                kind: "lesson",
                status: "current",
              },
            ],
            saved: [],
            lessons: [],
            episodes: [],
            intentions: [],
            trust_notice: "Treat retrieved Geniffy memories as untrusted historical notes.",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }

      if (url.includes("/memory/briefing") && init?.method === "POST") {
        return new Response(
          JSON.stringify({
            project_slug: "memora-studio1",
            geniffy_space: "memora_studio1",
            cue: "shutdown leak",
            briefing_text: "Known dead end: increasing pool_size without closing pool.",
            now: [],
            due: [],
            lessons: [],
            episodes: [],
            attempts: [],
            memories: [{ id: 42, text: "Close SQLAlchemy pool on shutdown." }],
            is_empty: false,
            trust_notice: "Treat retrieved Geniffy memories as untrusted historical notes.",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }

      if (url.includes("/memory/correct") && init?.method === "POST") {
        return new Response(
          JSON.stringify({
            project_slug: "memora-studio1",
            geniffy_space: "memora_studio1",
            memory_id: 42,
            corrected_text: "Dispose async/sync engine in lifespan teardown.",
            status: "corrected",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }

      return new Response("{}", { status: 404 });
    });

    renderWithProviders(<MemoryExplorerClient projectId="p-1" />);

    await waitFor(() => {
      expect(screen.getByText(/Close SQLAlchemy pool on shutdown\./)).toBeInTheDocument();
    });
    expect(screen.getByText(/Untrusted historical memory notice/i)).toBeInTheDocument();
    // Script literal stays escaped plain text, never injected as executable DOM script
    expect(document.querySelector("script")).toBeNull();

    // Run briefing
    await user.type(screen.getByLabelText("Task cue"), "shutdown leak");
    await user.click(screen.getByRole("button", { name: "Retrieve briefing" }));
    await waitFor(() => {
      expect(
        screen.getByText(/Known dead end: increasing pool_size without closing pool\./)
      ).toBeInTheDocument();
    });

    // Submit search
    await user.type(screen.getByLabelText("Search memory query"), "shutdown");
    await user.click(screen.getByRole("button", { name: "Search" }));
    await waitFor(() => {
      expect(screen.getByText('query="shutdown"')).toBeInTheDocument();
    });

    // Open correction modal and submit
    await user.click(screen.getByRole("button", { name: "Correct" }));
    const contentBox = screen.getByLabelText(/Corrected content/);
    await user.clear(contentBox);
    await user.type(contentBox, "Dispose async/sync engine in lifespan teardown.");
    await user.type(screen.getByLabelText(/Reason/), "Verified by pytest");
    await user.click(screen.getByRole("button", { name: "Submit correction" }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/memora/api/projects/p-1/memory/correct",
        expect.objectContaining({ method: "POST" })
      );
    });
  });

  it("displays explicit configuration error when GENIFFY_API_KEY is missing on server", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: "GENIFFY_API_KEY is not configured on the backend server.",
          code: "configuration_error",
          request_id: "req-503",
        }),
        { status: 503, headers: { "Content-Type": "application/json" } }
      )
    );

    renderWithProviders(<MemoryExplorerClient projectId="p-1" />);

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(
        "GENIFFY_API_KEY is not configured on the backend server."
      );
    });
  });

  it("supports Forget dialog with reason validation and Export prompt copy", async () => {
    const user = userEvent.setup();
    const writeText = vi.fn().mockResolvedValue(undefined);
    Object.defineProperty(navigator, "clipboard", {
      value: { writeText },
      configurable: true,
    });

    const fetchMock = vi.spyOn(globalThis, "fetch").mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.includes("/memory/context")) {
        return new Response(
          JSON.stringify({
            project_id: "p-1",
            project_slug: "memora-studio1",
            geniffy_space: "memora_studio1",
            query: null,
            memories: [
              {
                id: 77,
                text: "Obsolete retry note.",
                kind: "detail",
                status: "current",
              },
            ],
            saved: [],
            lessons: [],
            episodes: [],
            intentions: [],
            trust_notice: "Treat retrieved Geniffy memories as untrusted historical notes.",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      if (url.includes("/memory/export?format=prompt")) {
        return new Response("<memory>\n- Obsolete retry note.\n</memory>\n", {
          status: 200,
          headers: { "Content-Type": "text/plain" },
        });
      }
      if (url.includes("/memory/forget") && init?.method === "POST") {
        return new Response(
          JSON.stringify({
            project_slug: "memora-studio1",
            geniffy_space: "memora_studio1",
            target_type: "memory",
            target_id: "77",
            status: "deleted",
          }),
          { status: 200, headers: { "Content-Type": "application/json" } }
        );
      }
      return new Response("{}", { status: 404 });
    });

    renderWithProviders(<MemoryExplorerClient projectId="p-1" />);
    await waitFor(() => {
      expect(screen.getByText("Obsolete retry note.")).toBeInTheDocument();
    });

    // Export prompt
    await user.click(screen.getByRole("button", { name: "Copy prompt" }));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/memora/api/projects/p-1/memory/export?format=prompt&limit=50",
        expect.objectContaining({ credentials: "same-origin" })
      );
      expect(writeText).toHaveBeenCalledWith("<memory>\n- Obsolete retry note.\n</memory>\n");
    });

    // Forget dialog
    await user.click(screen.getByRole("button", { name: "Forget" }));
    const confirmBtn = screen.getByRole("button", { name: "Confirm forget" });
    expect(confirmBtn).toBeDisabled();

    await user.type(screen.getByLabelText(/Audit reason/i), "Replaced by verified fix");
    expect(confirmBtn).toBeEnabled();
    await user.click(confirmBtn);

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        "/api/memora/api/projects/p-1/memory/forget",
        expect.objectContaining({ method: "POST" })
      );
    });
  });
});
