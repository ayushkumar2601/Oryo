import { NextRequest, NextResponse } from "next/server";

import {
  buildSessionCookieOptions,
  getBackendBaseUrl,
  getServerSessionToken,
  isSecureRequest,
  verifyCsrfProtection,
} from "@/lib/auth/session";

function isAllowedUpstreamPath(pathSegments: string[]): boolean {
  if (pathSegments.length === 0) return false;
  if (
    pathSegments.some(
      (seg) =>
        !seg ||
        seg === "." ||
        seg === ".." ||
        seg.includes("/") ||
        seg.includes("\\") ||
        seg.includes("..")
    )
  ) {
    return false;
  }
  const first = pathSegments[0];
  if (first === "health") return true;
  if (first === "api" && pathSegments.length >= 2) {
    return pathSegments[1] !== "auth";
  }
  return false;
}

async function handleProxy(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
): Promise<NextResponse> {
  if (!verifyCsrfProtection(request)) {
    return NextResponse.json(
      { error: "CSRF validation failed.", code: "csrf_rejected", request_id: null },
      { status: 403 }
    );
  }

  const { path } = await context.params;
  if (!isAllowedUpstreamPath(path)) {
    return NextResponse.json(
      { error: "Unsupported API path.", code: "not_found", request_id: null },
      { status: 404 }
    );
  }

  const joined = `/${path.join("/")}`;
  const search = request.nextUrl.search;
  const upstreamUrl = `${getBackendBaseUrl()}${joined}${search}`;

  const token = await getServerSessionToken();
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-Request-ID": request.headers.get("x-request-id") ?? crypto.randomUUID(),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const method = request.method.toUpperCase();
  let rawBody: string | undefined;
  if (method !== "GET" && method !== "HEAD") {
    headers["Content-Type"] = "application/json";
    rawBody = await request.text();
  }

  try {
    const upstream = await fetch(upstreamUrl, {
      method,
      headers,
      body: rawBody && rawBody.length > 0 ? rawBody : undefined,
      cache: "no-store",
    });

    const reqId = upstream.headers.get("x-request-id");
    const responseHeaders = new Headers();
    if (reqId) {
      responseHeaders.set("X-Request-ID", reqId);
    }

    if (upstream.status === 204) {
      return new NextResponse(null, { status: 204, headers: responseHeaders });
    }

    const payload = await upstream.json().catch(() => ({
      error: upstream.statusText || "Upstream response error",
      code: "upstream_error",
      request_id: reqId,
    }));

    const res = NextResponse.json(payload, {
      status: upstream.status,
      headers: responseHeaders,
    });
    if (upstream.status === 401) {
      res.cookies.set({
        ...buildSessionCookieOptions(0, isSecureRequest(request)),
        value: "",
      });
    }
    return res;
  } catch {
    return NextResponse.json(
      {
        error: "Unable to reach Oryo FastAPI backend.",
        code: "backend_unreachable",
        request_id: null,
      },
      { status: 502 }
    );
  }
}

export async function GET(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  return handleProxy(request, context);
}

export async function POST(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  return handleProxy(request, context);
}

export async function PATCH(request: NextRequest, context: { params: Promise<{ path: string[] }> }) {
  return handleProxy(request, context);
}

export async function DELETE(
  request: NextRequest,
  context: { params: Promise<{ path: string[] }> }
) {
  return handleProxy(request, context);
}
