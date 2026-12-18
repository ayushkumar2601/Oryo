import type { Metadata } from "next";

import { DocsShell } from "@/features/docs/docs-shell";

export const metadata: Metadata = {
  title: "Documentation",
  description:
    "Official Oryo documentation: CLI setup, Geniffy credentials, SKILL.md protocol, and MCP tool reference for AI coding agents.",
};

export default function DocsPage() {
  return <DocsShell />;
}
