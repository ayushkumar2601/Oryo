import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AppShell } from "@/components/app-shell";
import { AgentsClient } from "@/features/agents/agents-client";
import { EvaluationsClient } from "@/features/evaluations/evaluations-client";
import { HandoffsClient } from "@/features/handoffs/handoffs-client";
import { SessionDetailClient } from "@/features/sessions/session-detail-client";
import { SettingsClient } from "@/features/settings/settings-client";
import { TeamClient } from "@/features/team/team-client";
import { renderWithProviders } from "./test-utils";

const pushMock = vi.fn();
const replaceMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock, replace: replaceMock, refresh: vi.fn() }),
  usePathname: () => "/projects/p-1/sessions",
  useParams: () => ({ projectId: "p-1" }),
}));

describe("Dashboard workflow pages & AppShell", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    pushMock.mockReset();
    replaceMock.mockReset();
  });

  it("switches projects cleanly via AppShell project selector", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "u-1",
            email: "dev@example.com",
            display_name: "Dev",
            is_active: true,
            created_at: "2026-12-17T00:00:00Z",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/api/memora/api/projects")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "p-1",
                owner_id: "u-1",
                name: "Memora",
                slug: "memora",
                description: "",
                repository_url: null,
                default_branch: "main",
                stack: "Python",
                geniffy_space_name: "memora_studio1",
                created_at: "2026-12-17T00:00:00Z",
                updated_at: "2026-12-17T00:00:00Z",
              },
              {
                id: "p-2",
                owner_id: "u-1",
                name: "Oryo",
                slug: "oryo",
                description: "",
                repository_url: null,
                default_branch: "main",
                stack: "TS",
                geniffy_space_name: "team_oryo",
                created_at: "2026-12-17T00:00:00Z",
                updated_at: "2026-12-17T00:00:00Z",
              },
            ],
            total: 2,
            limit: 100,
            offset: 0,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/health/ready")) {
        return new Response(
          JSON.stringify({ status: "ready", database: "ok", geniffy_configured: false }),
          { status: 200 }
        );
      }
      return new Response("{}", { status: 404 });
    });

    renderWithProviders(
      <AppShell>
        <div>Shell content</div>
      </AppShell>
    );

    expect(screen.getAllByText("Oryo").length).toBeGreaterThanOrEqual(1);
    const selector = await screen.findByLabelText("Select project");
    await user.selectOptions(selector, "p-2");
    expect(pushMock).toHaveBeenCalledWith("/projects/p-2/sessions");
  });

  it("renders session details, attempts, and canonical handoff", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith("/api/projects/p-1")) {
        return new Response(
          JSON.stringify({
            id: "p-1",
            owner_id: "u-1",
            name: "Memora",
            slug: "memora",
            description: "",
            repository_url: null,
            default_branch: "main",
            stack: "Python",
            geniffy_space_name: "memora_studio1",
            created_at: "2026-12-17T00:00:00Z",
            updated_at: "2026-12-17T00:00:00Z",
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/api/sessions/s-1")) {
        return new Response(
          JSON.stringify({
            id: "s-1",
            project_id: "p-1",
            agent_id: "a-1",
            task_title: "Fix connection pool leak",
            task_description: "Pool leaked when shutdown skipped dispose.",
            memory_mode: "on",
            started_at: "2026-12-17T00:00:00Z",
            ended_at: "2026-12-17T00:10:00Z",
            status: "completed",
            briefing_requested: true,
            briefing_status: "retrieved",
            summary: "Disposed pool cleanly.",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/api/sessions/s-1/attempts")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "att-1",
                session_id: "s-1",
                approach: "Bump pool_size to 50",
                reason: "Only delayed exhaustion",
                outcome: "failed",
                evidence: "Test still leaked 3 connections",
                created_at: "2026-12-17T00:03:00Z",
              },
            ],
            total: 1,
            limit: 100,
            offset: 0,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/api/projects/p-1/agents")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "a-1",
                project_id: "p-1",
                member_id: null,
                provider: "CODEX",
                display_name: "Codex Local",
                connection_status: "connected",
                last_seen_at: "2026-12-17T00:05:00Z",
                created_at: "2026-12-17T00:00:00Z",
              },
            ],
            total: 1,
            limit: 50,
            offset: 0,
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/api/sessions/s-1/handoff")) {
        return new Response(
          JSON.stringify({
            id: "h-1",
            session_id: "s-1",
            done: ["Fixed pool shutdown"],
            next: ["Verify staging"],
            broken: [],
            created_at: "2026-12-17T00:10:00Z",
          }),
          { status: 200 }
        );
      }
      return new Response("{}", { status: 404 });
    });

    renderWithProviders(<SessionDetailClient projectId="p-1" sessionId="s-1" />);

    await waitFor(() => {
      expect(screen.getByText("Fix connection pool leak")).toBeInTheDocument();
    });
    expect(screen.getByText("Bump pool_size to 50")).toBeInTheDocument();
    expect(screen.getByText(/Fixed pool shutdown/)).toBeInTheDocument();
    expect(screen.getByText(/Codex Local \(CODEX\)/)).toBeInTheDocument();
  });

  it("renders handoffs, agents, paired evaluations, team, and settings without key inputs", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation(async (input) => {
      const url = String(input);
      if (url.includes("/api/auth/me")) {
        return new Response(
          JSON.stringify({
            id: "u-1",
            email: "owner@example.com",
            display_name: "Owner",
            is_active: true,
            created_at: "2026-12-17T00:00:00Z",
          }),
          { status: 200 }
        );
      }
      if (url.endsWith("/api/projects/p-1")) {
        return new Response(
          JSON.stringify({
            id: "p-1",
            owner_id: "u-1",
            name: "Memora",
            slug: "memora",
            description: "Shared space",
            repository_url: null,
            default_branch: "main",
            stack: "Python",
            geniffy_space_name: "memora_studio1",
            created_at: "2026-12-17T00:00:00Z",
            updated_at: "2026-12-17T00:00:00Z",
          }),
          { status: 200 }
        );
      }
      if (url.includes("/handoffs")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "h-1",
                session_id: "s-1",
                done: ["Done item"],
                next: ["Next item"],
                broken: ["Blocker"],
                created_at: "2026-12-17T00:00:00Z",
              },
            ],
            total: 1,
            limit: 50,
            offset: 0,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/sessions")) {
        return new Response(JSON.stringify({ items: [], total: 0, limit: 100, offset: 0 }), {
          status: 200,
        });
      }
      if (url.includes("/agents")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "a-1",
                project_id: "p-1",
                member_id: null,
                provider: "CLAUDE_CODE",
                display_name: "Claude Runner",
                connection_status: "registered",
                last_seen_at: null,
                created_at: "2026-12-17T00:00:00Z",
              },
            ],
            total: 1,
            limit: 50,
            offset: 0,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/members")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "m-1",
                project_id: "p-1",
                user_id: "u-1",
                teammate_identity: "owner@example.com",
                role: "owner",
                key_setup_status: "configured",
                created_at: "2026-12-17T00:00:00Z",
                key_setup_instructions: {
                  geniffy_space: "memora_studio1",
                  dashboard_url: "https://geniffy.com/app/keys",
                  skills_review_url: "https://geniffy.com/app/skills/review",
                  api_example: "curl ...",
                  note: "Memora never generates or stores plaintext Geniffy teammate keys.",
                },
              },
            ],
            total: 1,
            limit: 50,
            offset: 0,
          }),
          { status: 200 }
        );
      }
      if (url.includes("/evaluations")) {
        return new Response(
          JSON.stringify({
            items: [
              {
                id: "e-1",
                project_id: "p-1",
                task_label: "pool-bug",
                memory_mode: "on",
                agent_provider: "CLAUDE_CODE",
                elapsed_seconds: 12.0,
                steps_count: 3,
                failed_attempts_count: 0,
                token_count: 4200,
                repository_revision: "abc123",
                methodology_notes: "Observed run",
                created_at: "2026-12-17T00:00:00Z",
              },
            ],
            total: 1,
            limit: 100,
            offset: 0,
          }),
          { status: 200 }
        );
      }
      return new Response("{}", { status: 404 });
    });

    const { unmount } = renderWithProviders(
      <>
        <HandoffsClient projectId="p-1" />
        <AgentsClient projectId="p-1" />
        <EvaluationsClient projectId="p-1" />
        <TeamClient projectId="p-1" />
        <SettingsClient projectId="p-1" />
      </>
    );

    await waitFor(() => {
      expect(screen.getByText(/Done item/)).toBeInTheDocument();
      expect(screen.getByText("Claude Runner")).toBeInTheDocument();
      expect(screen.getByText("Paired baseline (off) not recorded")).toBeInTheDocument();
      expect(screen.getByText("External Geniffy teammate key setup instructions")).toBeInTheDocument();
      expect(screen.getByLabelText("Bound Geniffy space (immutable)")).toBeDisabled();
    });

    // No field in Settings accepts a Geniffy API key
    expect(screen.queryByLabelText(/API Key/i)).toBeNull();
    unmount();
  });
});
