import { AgentsClient } from "@/features/agents/agents-client";

export default async function AgentsPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = await params;
  return <AgentsClient projectId={projectId} />;
}
