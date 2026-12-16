"use client";

import * as React from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { zodResolver } from "@hookform/resolvers/zod";
import { useQueryClient } from "@tanstack/react-query";
import { useForm } from "react-hook-form";
import { z } from "zod";

import { ErrorBanner } from "@/components/error-banner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { projectsApi } from "@/lib/api/endpoints";
import { useToast } from "@/providers/toast-provider";

const createProjectSchema = z.object({
  name: z.string().trim().min(2, "Project name must be at least 2 characters.").max(120),
  slug: z
    .string()
    .trim()
    .optional()
    .refine((v) => !v || /^[a-z0-9][a-z0-9_-]{1,118}[a-z0-9]$/.test(v), {
      message: "Slug must be 3–120 lowercase letters, digits, '-' or '_'.",
    }),
  description: z.string().max(2000).optional(),
  repository_url: z.string().max(500).optional(),
  default_branch: z.string().trim().min(1).max(100),
  stack: z.string().max(200).optional(),
  geniffy_space_name: z
    .string()
    .trim()
    .optional()
    .refine((v) => !v || /^[A-Za-z0-9+][A-Za-z0-9._@+-]{0,127}$/.test(v), {
      message: "Space must be 1–128 ASCII chars starting with a letter, digit, or '+'.",
    }),
});

type CreateProjectValues = z.infer<typeof createProjectSchema>;

export function ProjectCreateClient() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { notify } = useToast();
  const [serverError, setServerError] = React.useState<unknown>(null);

  const form = useForm<CreateProjectValues>({
    resolver: zodResolver(createProjectSchema),
    defaultValues: {
      name: "",
      slug: "",
      description: "",
      repository_url: "",
      default_branch: "main",
      stack: "",
      geniffy_space_name: "",
    },
  });

  async function onSubmit(values: CreateProjectValues) {
    setServerError(null);
    try {
      const created = await projectsApi.create({
        name: values.name,
        slug: values.slug || undefined,
        description: values.description || "",
        repository_url: values.repository_url || null,
        default_branch: values.default_branch,
        stack: values.stack || "",
        geniffy_space_name: values.geniffy_space_name || undefined,
      });
      await queryClient.invalidateQueries({ queryKey: ["projects"] });
      notify({ title: "Project created", description: created.slug, variant: "success" });
      router.push(`/projects/${created.id}`);
    } catch (err) {
      setServerError(err);
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-5">
      <div className="flex items-center justify-between border-b border-border pb-4">
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Create project</h1>
          <p className="mt-0.5 text-xs text-muted-foreground">
            Bind a repository workspace to a dedicated Geniffy team space.
          </p>
        </div>
        <Button asChild variant="ghost" size="sm">
          <Link href="/projects">Cancel</Link>
        </Button>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Workspace metadata</CardTitle>
          <CardDescription>
            Leave slug or Geniffy space blank to derive defaults from the project name.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={form.handleSubmit(onSubmit)} className="space-y-4" noValidate>
            {serverError ? <ErrorBanner error={serverError} title="Project creation failed" /> : null}

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="name">Project name</Label>
                <Input id="name" placeholder="Memora Studio1" {...form.register("name")} />
                {form.formState.errors.name ? (
                  <p className="text-xs text-destructive">{form.formState.errors.name.message}</p>
                ) : null}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="slug">Slug (optional)</Label>
                <Input id="slug" placeholder="memora-studio1" className="font-mono" {...form.register("slug")} />
                {form.formState.errors.slug ? (
                  <p className="text-xs text-destructive">{form.formState.errors.slug.message}</p>
                ) : null}
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="geniffy_space_name">Geniffy space name (optional)</Label>
                <Input
                  id="geniffy_space_name"
                  placeholder="memora_studio1"
                  className="font-mono"
                  {...form.register("geniffy_space_name")}
                />
                {form.formState.errors.geniffy_space_name ? (
                  <p className="text-xs text-destructive">
                    {form.formState.errors.geniffy_space_name.message}
                  </p>
                ) : null}
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="default_branch">Default branch</Label>
                <Input id="default_branch" className="font-mono" {...form.register("default_branch")} />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="stack">Stack (optional)</Label>
                <Input id="stack" placeholder="Python / FastAPI / Next.js" {...form.register("stack")} />
              </div>

              <div className="space-y-1.5">
                <Label htmlFor="repository_url">Repository URL (optional)</Label>
                <Input
                  id="repository_url"
                  placeholder="https://github.com/org/repo"
                  {...form.register("repository_url")}
                />
              </div>
            </div>

            <div className="space-y-1.5">
              <Label htmlFor="description">Description</Label>
              <Textarea
                id="description"
                placeholder="Shared memory space for Codex and Claude Code sessions."
                {...form.register("description")}
              />
            </div>

            <div className="flex justify-end gap-2">
              <Button asChild type="button" variant="outline">
                <Link href="/projects">Back</Link>
              </Button>
              <Button type="submit" disabled={form.formState.isSubmitting}>
                {form.formState.isSubmitting ? "Creating..." : "Create project"}
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}
