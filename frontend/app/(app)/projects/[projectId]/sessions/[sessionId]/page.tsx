import { SessionDetailClient } from "@/features/sessions/session-detail-client";

export default async function SessionDetailPage({
  params,
}: {
  params: Promise<{ projectId: string; sessionId: string }>;
}) {
  const { projectId, sessionId } = await params;
  return <SessionDetailClient projectId={projectId} sessionId={sessionId} />;
}
