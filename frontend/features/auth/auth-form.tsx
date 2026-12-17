"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { ErrorBanner } from "@/components/error-banner";
import { OryoLogo } from "@/components/oryo-logo";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { authApi } from "@/lib/api/endpoints";
import { useToast } from "@/providers/toast-provider";

const authSchema = z.object({
  display_name: z.string().trim().max(120).optional(),
  email: z.string().trim().email("Enter a valid email address."),
  password: z.string().min(1, "Password is required.").max(128),
});

type AuthValues = z.infer<typeof authSchema>;

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const { notify } = useToast();
  const [serverError, setServerError] = React.useState<unknown>(null);

  const schema = React.useMemo(
    () =>
      authSchema.superRefine((val, ctx) => {
        if (mode === "register") {
          if (!val.display_name || val.display_name.trim().length < 2) {
            ctx.addIssue({
              code: z.ZodIssueCode.custom,
              path: ["display_name"],
              message: "Display name must be at least 2 characters.",
            });
          }
          if (val.password.length < 8) {
            ctx.addIssue({
              code: z.ZodIssueCode.custom,
              path: ["password"],
              message: "Password must be at least 8 characters.",
            });
          }
        }
      }),
    [mode]
  );

  const form = useForm<AuthValues>({
    resolver: zodResolver(schema),
    defaultValues: {
      display_name: "",
      email: "",
      password: "",
    },
  });

  async function onSubmit(values: AuthValues) {
    setServerError(null);
    try {
      if (mode === "register") {
        await authApi.register({
          email: values.email,
          display_name: (values.display_name ?? "").trim(),
          password: values.password,
        });
        notify({ title: "Account created", variant: "success" });
      } else {
        await authApi.login({
          email: values.email,
          password: values.password,
        });
        notify({ title: "Signed in", variant: "success" });
      }
      router.replace("/dashboard");
      router.refresh();
    } catch (err) {
      setServerError(err);
    }
  }

  return (
    <Card className="w-full max-w-lg border-border bg-card">
      <CardHeader className="space-y-2 pb-5">
        <div className="flex items-center gap-2.5">
          <OryoLogo size={32} />
          <span className="text-base font-medium tracking-tight">Oryo</span>
        </div>
        <CardTitle className="pt-1 text-xl font-semibold tracking-tight">
          {mode === "register" ? "Create Oryo account" : "Sign in to Oryo"}
        </CardTitle>
        <CardDescription className="text-sm text-muted-foreground">
          {mode === "register"
            ? "Sessions are stored in an HttpOnly cookie on the server."
            : "Access project memory briefings, sessions, and handoffs."}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
          {serverError ? (
            <ErrorBanner
              error={serverError}
              title={mode === "register" ? "Registration failed" : "Sign-in failed"}
            />
          ) : null}

          {mode === "register" ? (
            <div className="space-y-1.5">
              <Label htmlFor="display_name">Display name</Label>
              <Input
                id="display_name"
                type="text"
                autoComplete="name"
                placeholder="Ayush Kumar"
                {...form.register("display_name")}
              />
              {form.formState.errors.display_name ? (
                <p className="text-xs text-destructive">
                  {form.formState.errors.display_name.message}
                </p>
              ) : null}
            </div>
          ) : null}

          <div className="space-y-1.5">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              autoComplete="email"
              placeholder="developer@example.com"
              {...form.register("email")}
            />
            {form.formState.errors.email ? (
              <p className="text-xs text-destructive">{form.formState.errors.email.message}</p>
            ) : null}
          </div>

          <div className="space-y-1.5">
            <Label htmlFor="password">Password</Label>
            <Input
              id="password"
              type="password"
              autoComplete={mode === "register" ? "new-password" : "current-password"}
              placeholder={mode === "register" ? "Minimum 8 characters" : "Enter password"}
              {...form.register("password")}
            />
            {form.formState.errors.password ? (
              <p className="text-xs text-destructive">{form.formState.errors.password.message}</p>
            ) : null}
          </div>

          <Button type="submit" className="w-full" disabled={form.formState.isSubmitting}>
            {form.formState.isSubmitting
              ? mode === "register"
                ? "Creating account..."
                : "Signing in..."
              : mode === "register"
                ? "Create account"
                : "Sign in"}
          </Button>

          <p className="text-center text-xs text-muted-foreground">
            {mode === "register" ? (
              <>
                Already registered?{" "}
                <Link href="/login" className="font-medium text-foreground hover:underline">
                  Sign in
                </Link>
              </>
            ) : (
              <>
                Need an account?{" "}
                <Link href="/register" className="font-medium text-foreground hover:underline">
                  Register
                </Link>
              </>
            )}
          </p>
        </form>
      </CardContent>
    </Card>
  );
}
