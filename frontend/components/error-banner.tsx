"use client";

import * as React from "react";
import { ArrowsClockwise, Warning } from "@phosphor-icons/react";

import { ApiError } from "@/lib/api/client";
import { Button } from "@/components/ui/button";

interface ErrorBannerProps {
  error: unknown;
  title?: string;
  onRetry?: () => void;
}

export function ErrorBanner({ error, title = "Request failed", onRetry }: ErrorBannerProps) {
  if (!error) return null;

  const message =
    error instanceof ApiError
      ? error.message
      : error instanceof Error
        ? error.message
        : "An unexpected error occurred.";
  const code = error instanceof ApiError ? error.code : null;
  const requestId = error instanceof ApiError ? error.requestId : null;

  return (
    <div
      role="alert"
      className="flex flex-col gap-2 rounded-md border border-destructive/40 bg-destructive/5 px-4 py-3 text-sm sm:flex-row sm:items-center sm:justify-between"
    >
      <div className="flex items-start gap-2.5">
        <Warning className="mt-0.5 h-4 w-4 shrink-0 text-destructive" weight="duotone" />
        <div>
          <p className="font-medium text-foreground">{title}</p>
          <p className="mt-0.5 text-xs text-muted-foreground">{message}</p>
          {code || requestId ? (
            <p className="mt-1 font-mono text-[11px] text-muted-foreground">
              {code ? `code=${code}` : ""}
              {code && requestId ? " · " : ""}
              {requestId ? `request_id=${requestId}` : ""}
            </p>
          ) : null}
        </div>
      </div>
      {onRetry ? (
        <Button type="button" variant="outline" size="sm" onClick={onRetry}>
          <ArrowsClockwise className="h-3.5 w-3.5" />
          Retry
        </Button>
      ) : null}
    </div>
  );
}
