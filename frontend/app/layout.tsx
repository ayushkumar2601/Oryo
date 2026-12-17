import type { Metadata } from "next";
import { Inter, Inter_Tight, JetBrains_Mono, Newsreader } from "next/font/google";

import "./globals.css";
import { QueryProvider } from "@/providers/query-provider";
import { ThemeProvider } from "@/providers/theme-provider";
import { ToastProvider } from "@/providers/toast-provider";

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
});

const jetbrainsMono = JetBrains_Mono({
  variable: "--font-jetbrains-mono",
  subsets: ["latin"],
  weight: ["400", "500"],
});

const interTight = Inter_Tight({
  variable: "--font-inter-tight",
  subsets: ["latin"],
  weight: ["400", "500", "600"],
});

const newsreader = Newsreader({
  variable: "--font-newsreader",
  subsets: ["latin"],
  axes: ["opsz"],
});

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://oryo.kumarayush.tech"),
  title: {
    default: "Oryo — Shared Memory Control Plane",
    template: "%s | Oryo",
  },
  description:
    "Oryo shared persistent project memory and handoff observability for AI coding agents.",
  icons: {
    icon: "/logo-oryo.png",
  },
  openGraph: {
    title: "Oryo — Shared Memory for Coding Agents",
    description:
      "Shared persistent project memory, attempt history, and DONE/NEXT/BROKEN handoffs across coding agents.",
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
      "Shared persistent project memory, attempt history, and DONE/NEXT/BROKEN handoffs across coding agents.",
    images: ["/og-landing.jpg"],
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${inter.variable} ${jetbrainsMono.variable} ${interTight.variable} ${newsreader.variable}`}
    >
      <body className="min-h-screen font-sans antialiased">
        <ThemeProvider>
          <QueryProvider>
            <ToastProvider>{children}</ToastProvider>
          </QueryProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
