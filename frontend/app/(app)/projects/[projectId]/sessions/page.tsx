import { SessionsListClient } from "@/features/sessions/sessions-list-client";

export default async function SessionsPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = await params;
  return <SessionsListClient projectId={projectId} />;
}
