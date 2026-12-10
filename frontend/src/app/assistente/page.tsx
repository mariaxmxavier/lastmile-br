import { AssistantChat } from "../../features/assistant/AssistantChat";
import { RouteAssistantChat } from "../../features/assistant/RouteAssistantChat";

export default async function AssistentePage({
  searchParams,
}: {
  searchParams: Promise<{ routeId?: string | string[] }>;
}) {
  const { routeId } = await searchParams;
  if (typeof routeId === "string" && routeId.length > 0) {
    return <RouteAssistantChat routeId={routeId} />;
  }
  return <AssistantChat />;
}
