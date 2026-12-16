import { redirect } from "next/navigation";

import { AppShell } from "@/components/app-shell";
import { getServerSessionToken } from "@/lib/auth/session";

export default async function ProtectedLayout({ children }: { children: React.ReactNode }) {
  const token = await getServerSessionToken();
  if (!token) {
    redirect("/login");
  }
  return <AppShell>{children}</AppShell>;
}
