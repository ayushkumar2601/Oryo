import { screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { AuthForm } from "@/features/auth/auth-form";
import { ApiError, apiRequest, registerUnauthorizedHandler } from "@/lib/api/client";
import { renderWithProviders } from "./test-utils";

const pushMock = vi.fn();
const replaceMock = vi.fn();
const refreshMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: pushMock,
    replace: replaceMock,
    refresh: refreshMock,
  }),
  usePathname: () => "/login",
  useParams: () => ({}),
}));

describe("AuthForm & ApiClient", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    pushMock.mockReset();
    replaceMock.mockReset();
    refreshMock.mockReset();
    registerUnauthorizedHandler(null);
  });

  it("validates registration inputs and renders server error envelope on conflict", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ detail: "An account with this email already exists." }), {
        status: 409,
        headers: { "Content-Type": "application/json", "X-Request-ID": "req-conflict-1" },
      })
    );

    renderWithProviders(<AuthForm mode="register" />);
    expect(screen.getByText("Create Oryo account")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Create account" }));
    expect(screen.getByText(/Display name must be at least 2 characters/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText("Display name"), "Ayush");
    await user.type(screen.getByLabelText("Email"), "ayush@example.com");
    await user.type(screen.getByLabelText("Password"), "strongpassword123");
    await user.click(screen.getByRole("button", { name: "Create account" }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent("An account with this email already exists.");
    });
    expect(replaceMock).not.toHaveBeenCalled();
  });

  it("submits login and redirects to /dashboard without touching localStorage", async () => {
    const user = userEvent.setup();
    const setItemSpy = vi.spyOn(Storage.prototype, "setItem");
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          user: {
            id: "u-1",
            email: "ayush@example.com",
            display_name: "Ayush",
            is_active: true,
            created_at: "2026-12-17T00:00:00Z",
          },
          expires_in_seconds: 7200,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    renderWithProviders(<AuthForm mode="login" />);

    await user.type(screen.getByLabelText("Email"), "ayush@example.com");
    await user.type(screen.getByLabelText("Password"), "strongpassword123");
    await user.click(screen.getByRole("button", { name: "Sign in" }));

    await waitFor(() => {
      expect(replaceMock).toHaveBeenCalledWith("/dashboard");
    });
    expect(setItemSpy).not.toHaveBeenCalled();
  });

  it("normalizes ErrorResponse and invokes unauthorized handler on 401", async () => {
    const unauthorizedMock = vi.fn();
    registerUnauthorizedHandler(unauthorizedMock);

    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          error: "Authentication required.",
          code: "http_401",
          request_id: "req-401",
        }),
        { status: 401, headers: { "Content-Type": "application/json" } }
      )
    );

    await expect(apiRequest("/api/memora/api/projects", { method: "POST", body: {} })).rejects.toMatchObject({
      status: 401,
      code: "http_401",
      requestId: "req-401",
    } satisfies Partial<ApiError>);

    expect(unauthorizedMock).toHaveBeenCalledTimes(1);
    const callHeaders = (globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls[0]?.[1]?.headers as Record<
      string,
      string
    >;
    expect(callHeaders["X-Memora-CSRF"]).toBe("1");
  });
});
