"use client";

import { ErrorBanner } from "@/components/error-banner";
import { Button } from "@/components/ui/button";

export default function ProtectedRouteError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <div className="space-y-4">
      <ErrorBanner error={error} title="Dashboard view failed to render" />
      <Button type="button" variant="secondary" onClick={reset}>
        Reload view
      </Button>
    </div>
  );
}
