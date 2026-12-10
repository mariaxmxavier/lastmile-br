import { api, type Result } from "../../api/client";

export type RouteBriefing = Result<"startRouteAssistantBriefing">;
export type RouteQuestionRequest = Parameters<typeof api.askRouteAssistantQuestion>[1];
export type RouteAnswer = Result<"askRouteAssistantQuestion">;

const SUPPORTED_ROUTE_ID = "rt-2026-1210-0042";
const FIXTURE_CONVERSATION_ID = "routeconv_fixture_0042";
const FIXTURE_BRIEFING = "A entrada fica pelo portão azul, ao lado da guarita. Avise o porteiro que está com o pedido.";
let fixtureBriefingStarted = false;

function fixtureMode(): boolean {
  return !process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
}

/** Starts or reopens the route briefing through HTTP, with an explicit fixture fallback. */
export async function startRouteBriefing(routeId: string): Promise<RouteBriefing> {
  if (!fixtureMode()) return api.startRouteAssistantBriefing(routeId);

  const supported = routeId === SUPPORTED_ROUTE_ID;
  const replayed = supported && fixtureBriefingStarted;
  if (supported) fixtureBriefingStarted = true;
  return {
    conversationId: supported ? FIXTURE_CONVERSATION_ID : `routeconv_${routeId}`,
    status: supported ? "answered" : "unknown",
    message: supported ? FIXTURE_BRIEFING : "Ainda não tenho orientação confirmada para esta rota.",
    replayed,
  };
}

/** Sends one route question through HTTP, or answers only fixture-backed facts. */
export async function askRouteQuestion(routeId: string, request: RouteQuestionRequest): Promise<RouteAnswer> {
  if (!fixtureMode()) return api.askRouteAssistantQuestion(routeId, request);

  const asksGateColor = /\b(cor|color|colour)\b.*\b(port[aã]o|entrada|gate)\b|\b(port[aã]o|entrada|gate)\b.*\b(cor|color|colour)\b/i.test(
    request.question,
  );
  return {
    conversationId: request.conversationId,
    status: routeId === SUPPORTED_ROUTE_ID && asksGateColor ? "answered" : "unknown",
    message:
      routeId === SUPPORTED_ROUTE_ID && asksGateColor
        ? "O portão de entrada é azul."
        : "Não tenho esse detalhe confirmado na orientação da rota.",
  };
}
