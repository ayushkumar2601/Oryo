import { NextRequest } from "next/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const cookieStoreMock = {
  get: vi.fn(),
};

vi.mock("next/headers", () => ({
  cookies: vi.fn(async () => cookieStoreMock),
}));

import { POST as logoutPost } from "@/app/api/auth/logout/route";
import { GET as proxyGet, POST as proxyPost } from "@/app/api/memora/[...path]/route";

describe("Frontend BFF Security & Path Traversal Guards", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    cookieStoreMock.get.mockReset();
  });

  it("blocks path traversal segments attempting to reach /api/auth/*", async () => {
    const fetchSpy = vi.spyOn(globalThis, "fetch");
    cookieStoreMock.get.mockReturnValue({ value: "jwt.token" });

    const req = new NextRequest("http://localhost:3000/api/memora/api/projects/../auth/login", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Memora-CSRF": "1",
        origin: "http://localhost:3000",
        host: "localhost:3000",
      },
      body: JSON.stringify({ email: "a@example.com", password: "x" }),
    });

    const res = await proxyPost(req, {
      params: Promise.resolve({ path: ["api", "projects", "..", "auth", "login"] }),
    });
    expect(res.status).toBe(404);
    expect(fetchSpy).not.toHaveBeenCalled();
  });

  it("rejects cross-origin mutating BFF requests even when X-Memora-CSRF is present", async () => {
    const req = new NextRequest("http://localhost:3000/api/memora/api/projects", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Memora-CSRF": "1",
        origin: "https://evil.example.com",
        host: "localhost:3000",
      },
      body: JSON.stringify({ name: "Evil" }),
    });

    const res = await proxyPost(req, {
      params: Promise.resolve({ path: ["api", "projects"] }),
    });
    expect(res.status).toBe(403);
    const body = await res.json();
    expect(body.code).toBe("csrf_rejected");
  });

  it("clears HttpOnly cookie on upstream 401 and on explicit logout", async () => {
    cookieStoreMock.get.mockReturnValue({ value: "expired.jwt.token" });
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ error: "Unauthorized", code: "unauthorized" }), {
        status: 401,
        headers: { "Content-Type": "application/json" },
      })
    );

    const getReq = new NextRequest("http://localhost:3000/api/memora/api/projects");
    const getRes = await proxyGet(getReq, {
      params: Promise.resolve({ path: ["api", "projects"] }),
    });
    expect(getRes.status).toBe(401);
    expect(getRes.headers.get("set-cookie") ?? "").toContain("memora_session=;");

    const outReq = new NextRequest("http://localhost:3000/api/auth/logout", {
      method: "POST",
      headers: {
        "X-Memora-CSRF": "1",
        origin: "http://localhost:3000",
        host: "localhost:3000",
      },
    });
    const outRes = await logoutPost(outReq);
    expect(outRes.status).toBe(200);
    expect(outRes.headers.get("set-cookie") ?? "").toContain("memora_session=;");
  });
});
