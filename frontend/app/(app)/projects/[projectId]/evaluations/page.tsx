import { EvaluationsClient } from "@/features/evaluations/evaluations-client";

export default async function EvaluationsPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = await params;
  return <EvaluationsClient projectId={projectId} />;
}
