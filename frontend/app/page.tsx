import type { Metadata } from "next";

import { SkyTearLanding } from "@/features/landing/sky-tear-landing";

export const metadata: Metadata = {
  title: "Oryo — Shared Memory for Coding Agents",
  description:
    "Oryo gives Kiro, Antigravity, Gemini CLI, and MCP agents one shared Geniffy project memory with structured DONE/NEXT/BROKEN handoffs.",
  openGraph: {
    title: "Oryo — Shared Memory for Coding Agents",
    description:
      "One shared project memory across Kiro, Antigravity, Gemini CLI, and MCP coding agents — backed by Geniffy.",
    url: "/",
    siteName: "Oryo",
    type: "website",
    images: [
      {
        url: "/og-landing.jpg",
        width: 1600,
        height: 874,
        alt: "Oryo — Shared Memory for Coding Agents",
      },
    ],
  },
  twitter: {
    card: "summary_large_image",
    title: "Oryo — Shared Memory for Coding Agents",
    description:
      "One shared project memory across Kiro, Antigravity, Gemini CLI, and MCP coding agents — backed by Geniffy.",
    images: ["/og-landing.jpg"],
  },
};

export default function HomePage() {
  return <SkyTearLanding />;
}
