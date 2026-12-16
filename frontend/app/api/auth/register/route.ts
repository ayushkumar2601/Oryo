import { NextRequest, NextResponse } from "next/server";

import {
  buildSessionCookieOptions,
  getBackendBaseUrl,
  isSecureRequest,
  verifyCsrfProtection,
} from "@/lib/auth/session";

export async function POST(request: NextRequest) {
  if (!verifyCsrfProtection(request)) {
    return NextResponse.json({ error: "CSRF validation failed.", code: "csrf_rejected" }, { status: 403 });
  }

  let body: unknown;
  try {
    body = await request.json();
  } catch {
    return NextResponse.json({ error: "Invalid JSON payload.", code: "invalid_json" }, { status: 400 });
  }

  try {
    const upstream = await fetch(`${getBackendBaseUrl()}/api/auth/register`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        "X-Request-ID": request.headers.get("x-request-id") ?? crypto.randomUUID(),
      },
      body: JSON.stringify(body),
    });

    const data = await upstream.json().catch(() => ({}));
    if (!upstream.ok) {
      return NextResponse.json(data, { status: upstream.status });
    }

    const token = typeof data.access_token === "string" ? data.access_token : "";
    const ttl = typeof data.expires_in_seconds === "number" ? data.expires_in_seconds : 7200;
    const response = NextResponse.json(
      { user: data.user, expires_in_seconds: ttl },
      { status: 201 }
    );
    response.cookies.set({
      ...buildSessionCookieOptions(ttl, isSecureRequest(request)),
      value: token,
    });
    return response;
  } catch {
    return NextResponse.json(
      {
        error: "Unable to reach Memora backend API. Ensure FastAPI is running on the configured port.",
        code: "backend_unreachable",
        request_id: null,
      },
      { status: 502 }
    );
  }
}
