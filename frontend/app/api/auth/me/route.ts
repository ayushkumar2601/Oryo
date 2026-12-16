import { NextRequest, NextResponse } from "next/server";

import {
  buildSessionCookieOptions,
  getBackendBaseUrl,
  getServerSessionToken,
  isSecureRequest,
} from "@/lib/auth/session";

export async function GET(request: NextRequest) {
  const token = await getServerSessionToken();
  if (!token) {
    return NextResponse.json(
      { error: "Authentication required.", code: "unauthorized", request_id: null },
      { status: 401 }
    );
  }

  try {
    const upstream = await fetch(`${getBackendBaseUrl()}/api/auth/me`, {
      method: "GET",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/json",
        "X-Request-ID": request.headers.get("x-request-id") ?? crypto.randomUUID(),
      },
      cache: "no-store",
    });

    const data = await upstream.json().catch(() => ({}));
    if (upstream.status === 401) {
      const response = NextResponse.json(data, { status: 401 });
      response.cookies.set({
        ...buildSessionCookieOptions(0, isSecureRequest(request)),
        value: "",
      });
      return response;
    }

    return NextResponse.json(data, { status: upstream.status });
  } catch {
    return NextResponse.json(
      {
        error: "Unable to reach Memora backend API.",
        code: "backend_unreachable",
        request_id: null,
      },
      { status: 502 }
    );
  }
}
