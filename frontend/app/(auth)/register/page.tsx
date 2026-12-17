import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { AuthForm } from "@/features/auth/auth-form";
import { AuthPageShell } from "@/features/auth/auth-page-shell";
import { getServerSessionToken } from "@/lib/auth/session";

export const metadata: Metadata = {
  title: "Create account",
};

export default async function RegisterPage() {
  const token = await getServerSessionToken();
  if (token) {
    redirect("/dashboard");
  }
  return (
    <AuthPageShell>
      <AuthForm mode="register" />
    </AuthPageShell>
  );
}
