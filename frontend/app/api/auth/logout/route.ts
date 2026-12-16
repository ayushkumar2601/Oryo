import { NextRequest, NextResponse } from "next/server";

import { buildSessionCookieOptions, isSecureRequest, verifyCsrfProtection } from "@/lib/auth/session";

export async function POST(request: NextRequest) {
  if (!verifyCsrfProtection(request)) {
    return NextResponse.json({ error: "CSRF validation failed.", code: "csrf_rejected" }, { status: 403 });
  }

  const response = NextResponse.json({ ok: true }, { status: 200 });
  response.cookies.set({
    ...buildSessionCookieOptions(0, isSecureRequest(request)),
    value: "",
  });
  return response;
}
