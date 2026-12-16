import { MemoryExplorerClient } from "@/features/memory/memory-explorer-client";

export default async function MemoryPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = await params;
  return <MemoryExplorerClient projectId={projectId} />;
}
