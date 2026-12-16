import { redirect } from "next/navigation";

import { getServerSessionToken } from "@/lib/auth/session";

export default async function HomePage() {
  const token = await getServerSessionToken();
  if (token) {
    redirect("/dashboard");
  }
  redirect("/login");
}
