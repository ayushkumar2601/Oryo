"use client";

import * as React from "react";
import { useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { LockSimple } from "@phosphor-icons/react";

import { ErrorBanner } from "@/components/error-banner";
import { TableSkeleton } from "@/components/loading-skeleton";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import { authApi, projectsApi } from "@/lib/api/endpoints";
import { formatTimestamp } from "@/lib/utils";
import { useToast } from "@/providers/toast-provider";
import type { ProjectResponse } from "@/types/api";

function ProjectSettingsForm({
  project,
  isOwner,
}: {
  project: ProjectResponse;
  isOwner: boolean;
}) {
  const queryClient = useQueryClient();
  const { notify } = useToast();

  const [name, setName] = React.useState(project.name);
  const [description, setDescription] = React.useState(project.description);
  const [repositoryUrl, setRepositoryUrl] = React.useState(project.repository_url ?? "");
  const [defaultBranch, setDefaultBranch] = React.useState(project.default_branch);
  const [stack, setStack] = React.useState(project.stack);
  const [saving, setSaving] = React.useState(false);
  const [saveError, setSaveError] = React.useState<unknown>(null);

  async function handleUpdateProject(e: React.FormEvent) {
    e.preventDefault();
    setSaveError(null);
    setSaving(true);
    try {
      await projectsApi.update(project.id, {
        name: name.trim(),
        description: description.trim(),
        repository_url: repositoryUrl.trim() || null,
        default_branch: defaultBranch.trim() || "main",
        stack: stack.trim(),
      });
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["project", project.id] }),
        queryClient.invalidateQueries({ queryKey: ["projects"] }),
      ]);
      notify({ title: "Project settings updated", variant: "success" });
    } catch (err) {
      setSaveError(err);
    } finally {
      setSaving(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Project settings</CardTitle>
        <CardDescription>
          {isOwner
            ? "Owners may update repository metadata. The bound Geniffy space is immutable."
            : "Read-only view: only the project owner can edit project metadata."}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleUpdateProject} className="space-y-4">
          {saveError ? <ErrorBanner error={saveError} title="Update failed" /> : null}
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label htmlFor="settings-name">Project name</Label>
              <Input
                id="settings-name"
                disabled={!isOwner}
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="settings-space">Bound Geniffy space (immutable)</Label>
              <Input
                id="settings-space"
                disabled
                readOnly
                className="font-mono"
                value={project.geniffy_space_name}
              />
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label htmlFor="settings-branch">Default branch</Label>
              <Input
                id="settings-branch"
                disabled={!isOwner}
                className="font-mono"
                value={defaultBranch}
                onChange={(e) => setDefaultBranch(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="settings-stack">Stack</Label>
              <Input
                id="settings-stack"
                disabled={!isOwner}
                value={stack}
                onChange={(e) => setStack(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="settings-repo">Repository URL</Label>
              <Input
                id="settings-repo"
                disabled={!isOwner}
                value={repositoryUrl}
                onChange={(e) => setRepositoryUrl(e.target.value)}
              />
            </div>
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="settings-desc">Description</Label>
            <Textarea
              id="settings-desc"
              disabled={!isOwner}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>
          {isOwner ? (
            <Button type="submit" size="sm" disabled={saving}>
              {saving ? "Saving..." : "Save changes"}
            </Button>
          ) : null}
        </form>
      </CardContent>
    </Card>
  );
}

export function SettingsClient({ projectId }: { projectId: string }) {
  const router = useRouter();
  const queryClient = useQueryClient();

  const meQuery = useQuery({
    queryKey: ["auth", "me"],
    queryFn: ({ signal }) => authApi.me(signal),
  });
  const projectQuery = useQuery({
    queryKey: ["project", projectId],
    queryFn: ({ signal }) => projectsApi.get(projectId, signal),
  });

  const project = projectQuery.data;
  const user = meQuery.data;
  const isOwner = Boolean(user && project && user.id === project.owner_id);

  async function handleLogout() {
    await authApi.logout();
    queryClient.clear();
    router.replace("/login");
  }

  if (projectQuery.isLoading || meQuery.isLoading) {
    return <TableSkeleton rows={5} />;
  }

  return (
    <div className="space-y-6">
      <div className="border-b border-border pb-4">
        <h1 className="text-xl font-semibold tracking-tight">Settings</h1>
        <p className="mt-0.5 text-xs text-muted-foreground">
          Project configuration, user session details, and server-side security guarantees.
        </p>
      </div>

      {projectQuery.isError ? (
        <ErrorBanner error={projectQuery.error} title="Unable to load project settings" />
      ) : project ? (
        <ProjectSettingsForm
          key={`${project.id}-${project.updated_at}`}
          project={project}
          isOwner={isOwner}
        />
      ) : null}

      <div className="grid gap-5 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Account & appearance</CardTitle>
            <CardDescription>Authenticated Oryo user profile</CardDescription>
          </CardHeader>
          <CardContent className="space-y-3 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Display name</span>
              <span className="font-medium">{user?.display_name ?? "—"}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Email</span>
              <span className="font-mono">{user?.email ?? "—"}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-muted-foreground">Member since</span>
              <span className="font-mono">{formatTimestamp(user?.created_at)}</span>
            </div>
            <div className="flex items-center justify-between border-t border-border pt-3">
              <span className="text-muted-foreground">Theme</span>
              <ThemeToggle />
            </div>
            <div className="pt-2">
              <Button type="button" variant="outline" size="sm" onClick={handleLogout}>
                Sign out
              </Button>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <LockSimple className="h-4 w-4 text-primary" weight="duotone" />
              Security architecture
            </CardTitle>
            <CardDescription>Browser-enforced credential & isolation boundaries</CardDescription>
          </CardHeader>
          <CardContent className="space-y-2 text-xs text-muted-foreground">
            <p>
              • JWT tokens are held strictly in an <span className="font-mono text-foreground">HttpOnly; SameSite=Lax</span> cookie via Next.js server routes, never in <span className="font-mono text-foreground">localStorage</span>.
            </p>
            <p>
              • Geniffy API keys stay strictly on the Python FastAPI server (<span className="font-mono text-foreground">GENIFFY_API_KEY</span>) and cannot be entered or viewed in the browser.
            </p>
            <p>
              • Every memory endpoint resolves its Geniffy space exclusively from the PostgreSQL <span className="font-mono text-foreground">Project</span> record after RBAC verification.
            </p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
