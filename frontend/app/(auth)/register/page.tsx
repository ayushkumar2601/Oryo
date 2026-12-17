import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { AuthForm } from "@/features/auth/auth-form";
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
    <main className="flex min-h-screen items-center justify-center bg-background p-4">
      <AuthForm mode="register" />
    </main>
  );
}
