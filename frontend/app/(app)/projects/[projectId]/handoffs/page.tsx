import { HandoffsClient } from "@/features/handoffs/handoffs-client";

export default async function HandoffsPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = await params;
  return <HandoffsClient projectId={projectId} />;
}
