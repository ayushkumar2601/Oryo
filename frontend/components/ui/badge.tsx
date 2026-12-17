import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";

import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium",
  {
    variants: {
      variant: {
        default: "border-border bg-surface-2 text-foreground/90",
        accent: "border-[#9cc2e5]/60 bg-[#9cc2e5]/20 text-[#1d4f80] dark:border-[#9cc2e5]/40 dark:bg-[#9cc2e5]/15 dark:text-[#9cc2e5]",
        success: "border-[#27a644]/35 bg-[#27a644]/15 text-[#27a644] dark:text-[#4ade80]",
        warning: "border-amber-500/35 bg-amber-500/12 text-amber-700 dark:text-amber-300",
        danger: "border-rose-500/35 bg-rose-500/12 text-rose-700 dark:text-rose-300",
        muted: "border-border bg-transparent text-muted-foreground",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

export { Badge, badgeVariants };
