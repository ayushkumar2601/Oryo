import { SettingsClient } from "@/features/settings/settings-client";

export default async function SettingsPage({
  params,
}: {
  params: Promise<{ projectId: string }>;
}) {
  const { projectId } = await params;
  return <SettingsClient projectId={projectId} />;
}
