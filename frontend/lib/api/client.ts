import type { ErrorResponse } from "@/types/api";

export class ApiError extends Error {
  status: number;
  code: string;
  requestId: string | null;

  constructor(message: string, status: number, code = "api_error", requestId: string | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

type UnauthorizedHandler = () => void;
let onUnauthorized: UnauthorizedHandler | null = null;

export function registerUnauthorizedHandler(handler: UnauthorizedHandler | null): void {
  onUnauthorized = handler;
}

function generateRequestId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `req-${Date.now()}-${Math.random().toString(16).slice(2, 8)}`;
}

async function parseErrorBody(response: Response): Promise<{
  message: string;
  code: string;
  requestId: string | null;
}> {
  const headerReqId = response.headers.get("x-request-id");
  let payload: unknown = null;
  try {
    payload = await response.json();
  } catch {
    return {
      message: response.statusText || `Request failed with status ${response.status}`,
      code: "http_error",
      requestId: headerReqId,
    };
  }

  if (payload && typeof payload === "object") {
    const obj = payload as Partial<ErrorResponse> & {
      detail?: string | Array<{ msg?: string; loc?: Array<string | number> }>;
    };
    if (typeof obj.error === "string") {
      return {
        message: obj.error,
        code: obj.code || "api_error",
        requestId: obj.request_id ?? headerReqId,
      };
    }
    if (typeof obj.detail === "string") {
      return {
        message: obj.detail,
        code: `http_${response.status}`,
        requestId: headerReqId,
      };
    }
    if (Array.isArray(obj.detail)) {
      const first = obj.detail[0];
      const loc = first?.loc?.filter((p) => p !== "body").join(".") || "input";
      const msg = first?.msg || "Validation error";
      return {
        message: `${loc}: ${msg}`,
        code: "validation_error",
        requestId: headerReqId,
      };
    }
  }

  return {
    message: `Request failed with status ${response.status}`,
    code: "http_error",
    requestId: headerReqId,
  };
}

export interface RequestOptions {
  method?: "GET" | "POST" | "PATCH" | "DELETE";
  body?: unknown;
  signal?: AbortSignal;
  suppressUnauthorizedRedirect?: boolean;
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const method = options.method ?? "GET";
  const requestId = generateRequestId();
  const headers: Record<string, string> = {
    Accept: "application/json",
    "X-Request-ID": requestId,
  };
  if (method !== "GET") {
    headers["Content-Type"] = "application/json";
    headers["X-Memora-CSRF"] = "1";
  }

  const response = await fetch(path, {
    method,
    headers,
    credentials: "same-origin",
    signal: options.signal,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
  });

  if (!response.ok) {
    const parsed = await parseErrorBody(response);
    if (response.status === 401 && !options.suppressUnauthorizedRedirect && onUnauthorized) {
      onUnauthorized();
    }
    throw new ApiError(parsed.message, response.status, parsed.code, parsed.requestId ?? requestId);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
