"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CaretLeft,
  CaretRight,
  ChartBar,
  Cube,
  GitDiff,
  List,
  SignOut,
  SlidersHorizontal,
  SquaresFour,
  Stack,
  TerminalWindow,
  UsersThree,
  Waveform,
  X,
} from "@phosphor-icons/react";

import { Button } from "@/components/ui/button";
import { Select } from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import { ThemeToggle } from "@/components/theme-toggle";
import { OryoLogo } from "@/components/oryo-logo";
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
    { label: "Overview", href: "/dashboard", icon: SquaresFour },
    { label: "Projects", href: "/projects", icon: Cube },
    {
      label: "Memory",
      href: activeProjectId ? `/projects/${activeProjectId}/memory` : "/projects",
      icon: Stack,
      requiresProject: true,
    },
    {
      label: "Sessions",
      href: activeProjectId ? `/projects/${activeProjectId}/sessions` : "/projects",
      icon: Waveform,
      requiresProject: true,
    },
    {
      label: "Handoffs",
      href: activeProjectId ? `/projects/${activeProjectId}/handoffs` : "/projects",
      icon: GitDiff,
      requiresProject: true,
    },
    {
      label: "Agents",
      href: activeProjectId ? `/projects/${activeProjectId}/agents` : "/projects",
      icon: TerminalWindow,
      requiresProject: true,
    },
    {
      label: "Evaluations",
      href: activeProjectId ? `/projects/${activeProjectId}/evaluations` : "/projects",
      icon: ChartBar,
      requiresProject: true,
    },
    {
      label: "Team",
      href: activeProjectId ? `/projects/${activeProjectId}/team` : "/projects",
      icon: UsersThree,
      requiresProject: true,
    },
    {
      label: "Settings",
      href: activeProjectId ? `/projects/${activeProjectId}/settings` : "/projects",
      icon: SlidersHorizontal,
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
      <div className="flex h-14 items-center justify-between px-3.5">
        <Link href="/dashboard" className="flex items-center gap-2.5 font-medium tracking-tight">
          <OryoLogo size={28} className="border-border bg-card" />
          {!collapsed ? <span className="text-[15px] text-foreground">Oryo</span> : null}
        </Link>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="hidden h-7 w-7 lg:inline-flex"
          onClick={() => setCollapsed((c) => !c)}
        >
          {collapsed ? <CaretRight className="h-4 w-4" /> : <CaretLeft className="h-4 w-4" />}
        </Button>
        <Button
          type="button"
          variant="ghost"
          size="icon"
          aria-label="Close navigation menu"
          className="h-7 w-7 lg:hidden"
          onClick={() => setMobileOpen(false)}
        >
          <X className="h-4 w-4" />
        </Button>
      </div>

      {!collapsed ? (
        <div className="px-3 pb-3">
          <p className="mb-1.5 px-1 text-[11px] font-medium text-muted-foreground">
            Active project
          </p>
          {projects.length > 0 ? (
            <Select
              aria-label="Select project"
              value={activeProjectId ?? ""}
              onChange={(e) => switchProject(e.target.value)}
              className="h-8 bg-surface-2 text-xs"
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
              className="block rounded-lg border border-dashed border-border bg-card/40 px-2.5 py-2 text-xs text-muted-foreground transition-colors hover:border-border-strong hover:bg-surface-2 hover:text-foreground"
            >
              + Create your first project
            </Link>
          )}
        </div>
      ) : null}

      <nav aria-label="Primary navigation" className="flex-1 space-y-0.5 overflow-y-auto px-2.5 py-1">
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
                className="flex cursor-not-allowed items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-sm text-muted-foreground/35"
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
                "flex items-center gap-2.5 rounded-lg px-2.5 py-1.5 text-sm transition-colors",
                isActive
                  ? "bg-surface-3 font-medium text-foreground shadow-[inset_0_1px_0_rgba(255,255,255,0.04)]"
                  : "text-muted-foreground hover:bg-surface-2 hover:text-foreground"
              )}
            >
              <Icon
                className={cn(
                  "h-4 w-4 shrink-0",
                  isActive ? "text-primary" : "text-muted-foreground"
                )}
              />
              {!collapsed ? <span>{item.label}</span> : null}
            </Link>
          );
        })}
      </nav>

      <div className="border-t border-border/70 px-3.5 py-3 text-xs">
        {!collapsed ? (
          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-muted-foreground">
              <span className="flex items-center gap-1.5">
                <span
                  className={cn(
                    "h-1.5 w-1.5 rounded-full",
                    readiness?.database === "ok"
                      ? "bg-[#27a644]"
                      : readinessQuery.isError
                        ? "bg-destructive"
                        : "bg-muted-foreground"
                  )}
                />
                Backend
              </span>
              <span className="font-mono text-[11px] text-foreground/80">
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
              <span className="flex items-center gap-1.5">
                <span
                  className={cn(
                    "h-1.5 w-1.5 rounded-full",
                    readiness?.geniffy_configured ? "bg-[#27a644]" : "bg-muted-foreground"
                  )}
                />
                Geniffy
              </span>
              <span className="font-mono text-[11px] text-foreground/80">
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
          className="fixed inset-0 z-40 bg-black/70 backdrop-blur-[1px] lg:hidden"
          onClick={() => setMobileOpen(false)}
        />
      ) : null}

      <aside
        className={cn(
          "fixed inset-y-0 left-0 z-50 bg-background transition-all lg:static lg:block",
          collapsed ? "lg:w-16" : "lg:w-64",
          mobileOpen ? "block w-64 border-r border-border" : "hidden lg:block"
        )}
      >
        {sidebarContent}
      </aside>

      <div className="flex min-w-0 flex-1 flex-col lg:py-2 lg:pr-2">
        <div className="linear-panel flex min-h-full flex-1 flex-col overflow-hidden bg-card lg:rounded-xl lg:border lg:border-border">
          <header className="flex h-14 shrink-0 items-center justify-between border-b border-border px-4 sm:px-6">
            <div className="flex min-w-0 items-center gap-2">
              <Button
                type="button"
                variant="ghost"
                size="icon"
                aria-label="Open navigation menu"
                className="lg:hidden"
                onClick={() => setMobileOpen(true)}
              >
                <List className="h-4 w-4" />
              </Button>
              <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-2 text-xs">
                <Link href="/dashboard" className="text-muted-foreground hover:text-foreground">
                  Oryo
                </Link>
                {breadcrumbs.map((crumb) => (
                  <React.Fragment key={crumb.href}>
                    <span className="text-muted-foreground/50">/</span>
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

            <div className="flex items-center gap-2.5">
              <ThemeToggle />
              <Separator orientation="vertical" className="h-4" />
              {meQuery.data ? (
                <div className="flex items-center gap-2.5">
                  <div className="hidden text-right sm:block">
                    <p className="text-xs font-medium leading-none">{meQuery.data.display_name}</p>
                    <p className="mt-1 font-mono text-[11px] text-muted-foreground">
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
                    <SignOut className="h-3.5 w-3.5" />
                    <span className="hidden sm:inline">Sign out</span>
                  </Button>
                </div>
              ) : null}
            </div>
          </header>

          <main className="mx-auto w-full max-w-7xl flex-1 p-5 sm:p-8">{children}</main>
        </div>
      </div>
    </div>
  );
}
