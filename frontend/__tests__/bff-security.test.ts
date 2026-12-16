import { NextRequest } from "next/server";
import { beforeEach, describe, expect, it, vi } from "vitest";

const cookieStoreMock = {
  get: vi.fn(),
};

vi.mock("next/headers", () => ({
  cookies: vi.fn(async () => cookieStoreMock),
}));

import { POST as loginPost } from "@/app/api/auth/login/route";
import { GET as proxyGet, POST as proxyPost } from "@/app/api/memora/[...path]/route";

describe("Next.js BFF auth & proxy security", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    cookieStoreMock.get.mockReset();
  });

  it("rejects login POST when X-Memora-CSRF header is absent", async () => {
    const req = new NextRequest("http://localhost:3000/api/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email: "a@example.com", password: "password123" }),
    });

    const res = await loginPost(req);
    expect(res.status).toBe(403);
    const body = await res.json();
    expect(body.code).toBe("csrf_rejected");
  });

  it("stores JWT in HttpOnly SameSite=Lax cookie instead of returning raw token to browser JS", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          access_token: "header.payload.signature",
          token_type: "bearer",
          expires_in_seconds: 3600,
          user: {
            id: "u-1",
            email: "a@example.com",
            display_name: "Alice",
            is_active: true,
            created_at: "2026-12-17T00:00:00Z",
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    const req = new NextRequest("http://localhost:3000/api/auth/login", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Memora-CSRF": "1",
        origin: "http://localhost:3000",
        host: "localhost:3000",
      },
      body: JSON.stringify({ email: "a@example.com", password: "password123" }),
    });

    const res = await loginPost(req);
    expect(res.status).toBe(200);
    const body = await res.json();
    expect(body.access_token).toBeUndefined();
    expect(body.user.email).toBe("a@example.com");

    const setCookie = res.headers.get("set-cookie") ?? "";
    expect(setCookie).toContain("memora_session=header.payload.signature");
    expect(setCookie.toLowerCase()).toContain("httponly");
    expect(setCookie.toLowerCase()).toContain("samesite=lax");

    // Verify HTTPS requests enforce Secure flag
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          access_token: "https.token.sig",
          token_type: "bearer",
          expires_in_seconds: 3600,
          user: {
            id: "u-1",
            email: "a@example.com",
            display_name: "Alice",
            is_active: true,
            created_at: "2026-12-17T00:00:00Z",
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );
    const httpsReq = new NextRequest("https://memora.example.com/api/auth/login", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Memora-CSRF": "1",
        "x-forwarded-proto": "https",
        origin: "https://memora.example.com",
        host: "memora.example.com",
      },
      body: JSON.stringify({ email: "a@example.com", password: "password123" }),
    });
    const httpsRes = await loginPost(httpsReq);
    expect((httpsRes.headers.get("set-cookie") ?? "").toLowerCase()).toContain("secure");
  });

  it("blocks disallowed upstream paths and forwards HttpOnly cookie as Bearer JWT", async () => {
    const blockedReq = new NextRequest("http://localhost:3000/api/memora/api/auth/login", {
      method: "POST",
      headers: { "X-Memora-CSRF": "1" },
      body: "{}",
    });
    const blockedRes = await proxyPost(blockedReq, {
      params: Promise.resolve({ path: ["api", "auth", "login"] }),
    });
    expect(blockedRes.status).toBe(404);

    cookieStoreMock.get.mockReturnValue({ value: "cookie-jwt-token" });
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(JSON.stringify({ items: [], total: 0, limit: 20, offset: 0 }), {
        status: 200,
        headers: { "Content-Type": "application/json", "X-Request-ID": "up-1" },
      })
    );

    const req = new NextRequest("http://localhost:3000/api/memora/api/projects?limit=10", {
      method: "GET",
    });
    const res = await proxyGet(req, {
      params: Promise.resolve({ path: ["api", "projects"] }),
    });
    expect(res.status).toBe(200);
    expect(fetchMock).toHaveBeenCalledWith(
      "http://127.0.0.1:8000/api/projects?limit=10",
      expect.objectContaining({
        headers: expect.objectContaining({
          Authorization: "Bearer cookie-jwt-token",
        }),
      })
    );
  });
});
