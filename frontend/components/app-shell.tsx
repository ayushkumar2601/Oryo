"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  Bot,
  Brain,
  ChevronLeft,
  ChevronRight,
  FolderGit2,
  GitCompareArrows,
  LayoutDashboard,
  LogOut,
  Menu,
  Scale,
  Settings,
  Users,
  X,
} from "lucide-react";

import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { ThemeToggle } from "@/components/theme-toggle";
import { useActiveProjectId, useProjectsList, useSwitchProject } from "@/hooks/use-active-project";
import { registerUnauthorizedHandler } from "@/lib/api/client";
import { authApi, systemApi } from "@/lib/api/endpoints";
import { cn } from "@/lib/utils";
import { useToast } from "@/providers/toast-provider";
import type { ProjectResponse } from "@/types/api";

interface NavItem {
  label: string;
  href: string;
  icon: React.ComponentType<{ className?: string }>;
  requiresProject?: boolean;
}

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const queryClient = useQueryClient();
  const { notify } = useToast();

  const [collapsed, setCollapsed] = React.useState(false);
  const [mobileOpen, setMobileOpen] = React.useState(false);

  React.useEffect(() => {
    registerUnauthorizedHandler(() => {
      queryClient.clear();
      router.replace("/login");
    });
    return () => registerUnauthorizedHandler(null);
  }, [queryClient, router]);

  const meQuery = useQuery({
    queryKey: ["auth", "me"],
    queryFn: ({ signal }) => authApi.me(signal),
    retry: false,
  });

  const projectsQuery = useProjectsList();
  const projects: ProjectResponse[] = projectsQuery.data?.items ?? [];
  const activeProjectId = useActiveProjectId(projects);
  const activeProject = projects.find((p) => p.id === activeProjectId) ?? null;
  const switchProject = useSwitchProject();

  const readinessQuery = useQuery({
    queryKey: ["system", "readiness"],
    queryFn: ({ signal }) => systemApi.readiness(signal),
    staleTime: 30_000,
    retry: false,
  });

  const navItems: NavItem[] = [
    { label: "Overview", href: "/dashboard", icon: LayoutDashboard },
    { label: "Projects", href: "/projects", icon: FolderGit2 },
    {
      label: "Memory",
      href: activeProjectId ? `/projects/${activeProjectId}/memory` : "/projects",
      icon: Brain,
      requiresProject: true,
    },
    {
      label: "Sessions",
      href: activeProjectId ? `/projects/${activeProjectId}/sessions` : "/projects",
      icon: Activity,
      requiresProject: true,
    },
    {
      label: "Handoffs",
      href: activeProjectId ? `/projects/${activeProjectId}/handoffs` : "/projects",
      icon: GitCompareArrows,
      requiresProject: true,
    },
    {
      label: "Agents",
      href: activeProjectId ? `/projects/${activeProjectId}/agents` : "/projects",
      icon: Bot,
      requiresProject: true,
    },
    {
      label: "Evaluations",
      href: activeProjectId ? `/projects/${activeProjectId}/evaluations` : "/projects",
      icon: Scale,
      requiresProject: true,
    },
    {
      label: "Team",
      href: activeProjectId ? `/projects/${activeProjectId}/team` : "/projects",
      icon: Users,
      requiresProject: true,
    },
    {
      label: "Settings",
      href: activeProjectId ? `/projects/${activeProjectId}/settings` : "/projects",
      icon: Settings,
      requiresProject: true,
    },
  ];

  async function handleLogout() {
    try {
      await authApi.logout();
    } finally {
      queryClient.clear();
      notify({ title: "Signed out", variant: "info" });
      router.replace("/login");
    }
  }

  const breadcrumbs = React.useMemo(() => {
    const parts = pathname.split("/").filter(Boolean);
    return parts.map((segment, index) => {
      const href = `/${parts.slice(0, index + 1).join("/")}`;
      const isProjectUuid = activeProject && segment === activeProject.id;
      return {
        href,
        label: isProjectUuid ? activeProject.name : segment.replace(/-/g, " "),
      };
    });
  }, [pathname, activeProject]);

  const readiness = readinessQuery.data;

  const sidebarContent = (
    <div className="flex h-full flex-col">
      <div className="flex h-14 items-center justify-between border-b border-border px-3">
        <Link href="/dashboard" className="flex items-center gap-2 font-semibold tracking-tight">
          <span className="flex h-6 w-6 items-center justify-center rounded border border-border bg-primary font-mono text-xs text-primary-foreground">
            M
          </span>
          {!collapsed ? <span className="text-sm">Memora</span> : null}
        </Link>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="hidden lg:inline-flex"
          onClick={() => setCollapsed((c) => !c)}
        >
          {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label="Close navigation menu"
          className="lg:hidden"
          onClick={() => setMobileOpen(false)}
        >
          <X className="h-4 w-4" />
        </Button>
      </div>

      {!collapsed ? (
        <div className="border-b border-border p-3">
          <p className="mb-1.5 text-xs font-medium text-muted-foreground">Active project</p>
          {projects.length > 0 ? (
            <Select
              aria-label="Select project"
              value={activeProjectId ?? ""}
              onChange={(e) => switchProject(e.target.value)}
            >
              {projects.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.name} ({project.geniffy_space_name})
                </option>
              ))}
            </Select>
          ) : (
            <Link
              href="/projects/new"
              className="block rounded-md border border-dashed border-border px-2.5 py-1.5 text-xs text-muted-foreground hover:bg-muted hover:text-foreground"
            >
              Create your first project
            </Link>
          )}
        </div>
      ) : null}

      <nav aria-label="Primary navigation" className="flex-1 space-y-1 overflow-y-auto p-2">
        {navItems.map((item) => {
          const disabled = Boolean(item.requiresProject && !activeProjectId);
          const isActive =
            item.href === "/dashboard"
              ? pathname === "/dashboard"
              : item.href === "/projects"
                ? pathname === "/projects" || pathname === "/projects/new"
                : pathname === item.href || pathname.startsWith(`${item.href}/`);
          const Icon = item.icon;

          if (disabled) {
            return (
              <span
                key={item.label}
                aria-disabled="true"
                className="flex cursor-not-allowed items-center gap-2.5 rounded-md px-2.5 py-2 text-sm text-muted-foreground/50"
              >
                <Icon className="h-4 w-4 shrink-0" />
                {!collapsed ? <span>{item.label}</span> : null}
              </span>
            );
          }

          return (
            <Link
              key={item.label}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={cn(
                "flex items-center gap-2.5 rounded-md px-2.5 py-2 text-sm transition-colors",
                isActive
                  ? "bg-muted font-medium text-foreground"
                  : "text-muted-foreground hover:bg-muted/60 hover:text-foreground"
              )}
            >
              <Icon className="h-4 w-4 shrink-0" />
              {!collapsed ? <span>{item.label}</span> : null}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-border p-3 text-xs">
        {!collapsed ? (
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-muted-foreground">
              <span>Backend</span>
              <span className="font-mono">
                {readinessQuery.isError
                  ? "unreachable"
                  : readiness
                    ? readiness.database === "ok"
                      ? "db:ok"
                      : "db:down"
                    : "checking"}
              </span>
            </div>
            <div className="flex items-center justify-between text-muted-foreground">
              <span>Geniffy server</span>
              <span className="font-mono">
                {readiness ? (readiness.geniffy_configured ? "configured" : "unset") : "—"}
              </span>
            </div>
          </div>
        ) : null}
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-background text-foreground">
      {mobileOpen ? (
        <div
          className="fixed inset-0 z-40 bg-black/40 lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      ) : null}

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 border-r border-border bg-card transition-all lg:static lg:block",
          collapsed ? "lg:w-16" : "lg:w-60",
          mobileOpen ? "block w-64" : "hidden lg:block"
        )}
      >
        {sidebarContent}
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-14 items-center justify-between border-b border-border bg-card px-4">
          <div className="flex min-w-0 items-center gap-2">
            <Button
              type="button"
              variant="ghost"
              size="icon"
              aria-label="Open navigation menu"
              className="lg:hidden"
              onClick={() => setMobileOpen(true)}
            >
              <Menu className="h-4 w-4" />
            </Button>
            <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-1.5 text-xs">
              <Link href="/dashboard" className="text-muted-foreground hover:text-foreground">
                Memora
              </Link>
              {breadcrumbs.map((crumb) => (
                <React.Fragment key={crumb.href}>
                  <span className="text-muted-foreground">/</span>
                  <Link
                    href={crumb.href}
                    className="truncate font-medium capitalize text-foreground hover:underline"
                  >
                    {crumb.label}
                  </Link>
                </React.Fragment>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-2">
            <ThemeToggle />
            <Separator orientation="vertical" className="h-5" />
            {meQuery.data ? (
              <div className="flex items-center gap-2">
                <div className="hidden text-right sm:block">
                  <p className="text-xs font-medium leading-none">{meQuery.data.display_name}</p>
                  <p className="mt-0.5 font-mono text-[11px] text-muted-foreground">
                    {meQuery.data.email}
                  </p>
                </div>
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  onClick={handleLogout}
                  aria-label="Sign out"
                >
                  <LogOut className="h-3.5 w-3.5" />
                  <span className="hidden sm:inline">Sign out</span>
                </Button>
              </div>
            ) : null}
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl flex-1 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
}
