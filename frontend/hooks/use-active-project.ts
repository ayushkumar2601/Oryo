"use client";

import { useParams, usePathname, useRouter } from "next/navigation";
import { useQuery } from "@tanstack/react-query";

import { projectsApi } from "@/lib/api/endpoints";
import type { ProjectResponse } from "@/types/api";

export function useProjectsList() {
  return useQuery({
    queryKey: ["projects"],
    queryFn: ({ signal }) => projectsApi.list({ limit: 100, offset: 0 }, signal),
  });
}

export function useActiveProjectId(projects?: ProjectResponse[]): string | null {
  const params = useParams<{ projectId?: string }>();
  if (typeof params?.projectId === "string" && params.projectId.length > 0) {
    return params.projectId;
  }
  if (projects && projects.length > 0) {
    return projects[0]?.id ?? null;
  }
  return null;
}

export function useSwitchProject() {
  const router = useRouter();
  const pathname = usePathname();

  return (nextProjectId: string) => {
    const projectMatch = pathname.match(/^\/projects\/[^/]+(\/.*)?$/);
    if (projectMatch) {
      const subPath = projectMatch[1] ?? "";
      router.push(`/projects/${nextProjectId}${subPath}`);
      return;
    }
    router.push(`/projects/${nextProjectId}`);
  };
}
