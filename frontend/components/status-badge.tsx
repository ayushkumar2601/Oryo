import { Badge, type BadgeProps } from "@/components/ui/badge";

const STATUS_VARIANTS: Record<string, BadgeProps["variant"]> = {
  completed: "success",
  succeeded: "success",
  connected: "success",
  configured: "success",
  retrieved: "success",
  current: "success",
  on: "accent",
  active: "accent",
  registered: "accent",
  owner: "accent",
  pending: "warning",
  empty: "warning",
  inconclusive: "warning",
  disconnected: "muted",
  off: "muted",
  member: "default",
  abandoned: "muted",
  failed: "danger",
  error: "danger",
  revoked: "danger",
  outdated: "warning",
};

export function StatusBadge({ value }: { value: string }) {
  const normalized = value.toLowerCase();
  const variant = STATUS_VARIANTS[normalized] ?? "default";
  return (
    <Badge variant={variant}>
      <span
        className={
          variant === "success"
            ? "h-1.5 w-1.5 rounded-full bg-[#27a644]"
            : variant === "accent"
              ? "h-1.5 w-1.5 rounded-full bg-[#255d94] dark:bg-[#9cc2e5]"
              : variant === "danger"
                ? "h-1.5 w-1.5 rounded-full bg-rose-500"
                : variant === "warning"
                  ? "h-1.5 w-1.5 rounded-full bg-amber-500"
                  : "h-1.5 w-1.5 rounded-full bg-muted-foreground"
        }
      />
      {value}
    </Badge>
  );
}
