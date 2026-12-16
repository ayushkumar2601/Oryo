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
  return <Badge variant={variant}>{value}</Badge>;
}
