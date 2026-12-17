import type { Metadata } from "next";

import { SkyTearLanding } from "@/features/landing/sky-tear-landing";

export const metadata: Metadata = {
  title: "Oryo — Shared Memory for Coding Agents",
  description:
    "Oryo gives Kiro, Antigravity, Gemini CLI, and MCP agents one shared Geniffy project memory with structured DONE/NEXT/BROKEN handoffs.",
};

export default function HomePage() {
  return <SkyTearLanding />;
}
