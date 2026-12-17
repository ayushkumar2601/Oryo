import * as React from "react";

interface EmptyStateProps {
  icon: React.ComponentType<{ className?: string }>;
  title: string;
  description: string;
  action?: React.ReactNode;
}

export function EmptyState({ icon: Icon, title, description, action }: EmptyStateProps) {
  return (
    <div className="linear-panel flex flex-col items-center justify-center rounded-xl border border-dashed border-border-strong bg-surface-2/40 px-8 py-14 text-center">
      <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl border border-border bg-card text-primary">
        <Icon className="h-5 w-5" />
      </div>
      <p className="text-base font-medium tracking-tight text-foreground">{title}</p>
      <p className="mt-1.5 max-w-md text-sm text-muted-foreground">{description}</p>
      {action ? <div className="mt-5">{action}</div> : null}
    </div>
  );
}
