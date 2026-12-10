// The nine demo scenarios as plain data. Fixture overrides name examples from
// api/fixtures.generated.ts (examples and errorExamples). Live steps call the real operations.
import type { ApiPort, CallOptions, RouteStatusValue, RunContext, Scenario } from "./types";

const STEP: CallOptions = { source: "step" };
const GUARDRAIL_STEP: CallOptions = { source: "step", withoutAuth: true };

/** The seeded in-progress route. The live seed starts it in PICKED_UP. */
const ROUTE_ID = "rt-2026-1210-0042";
/** A route that is available in the seed. Accepting it while ROUTE_ID is in progress returns 409. */
const OTHER_ROUTE_ID = "rt-2026-1210-0043";
/** Route statuses in the order a delivery moves through them. */
const ROUTE_ORDER: readonly string[] = ["ACCEPTED", "ARRIVED_STORE", "PICKED_UP", "DELIVERED"];
/** Mission in the COMPLETED state in the seed data, so a claim succeeds once. */
const COMPLETED_MISSION_ID = "mis_2b8d4e77";
/** Conversation id from the contract examples, used when the briefing returns none (fixture mode). */
const FIXTURE_CONVERSATION_ID = "conv_7f3a9c21";

function statusOf(error: unknown): number | undefined {
  if (typeof error === "object" && error !== null && "status" in error) {
    const status = (error as { status: unknown }).status;
    return typeof status === "number" ? status : undefined;
  }
  return undefined;
}

/** Step helper: the call must fail with `status`. Success or another failure fails the step. */
async function expectStatus(status: number, call: () => Promise<unknown>): Promise<void> {
  try {
    await call();
  } catch (error) {
    if (statusOf(error) === status) return;
    throw error;
  }
  throw new Error(`Expected HTTP ${status}, but the request succeeded`);
}

/**
 * Moves the courier's route to `target`, unless the API already reports it there or past it.
 * In live mode the seed starts the route in PICKED_UP, so the earlier transitions are skipped.
 * Fixture mode never reports a status past the one the scenario has set, so it runs them all.
 */
async function advanceRoute(api: ApiPort, context: RunContext, target: RouteStatusValue): Promise<void> {
  const current = context.routeStatus;
  if (current !== undefined && ROUTE_ORDER.indexOf(current) >= ROUTE_ORDER.indexOf(target)) return;
  await api.updateCurrentRouteStatus({ status: target }, STEP);
  context.routeStatus = target;
}

function statusOfRoute(route: unknown): string | undefined {
  if (typeof route !== "object" || route === null || !("status" in route)) return undefined;
  const status = (route as { status: unknown }).status;
  return typeof status === "string" ? status : undefined;
}

/** Preset helper: a 409 means the state is already in place, which is fine for setup. */
async function tolerateConflict(call: () => Promise<unknown>): Promise<void> {
  try {
    await call();
  } catch (error) {
    if (statusOf(error) === 409) return;
    throw error;
  }
}

function conversationOf(context: RunContext): string {
  return context.routeConversationId ?? FIXTURE_CONVERSATION_ID;
}

export const SCENARIOS: readonly Scenario[] = [
  {
    id: "happy-delivery",
    title: "Happy delivery",
    description: "Go online, accept a route, pick it up, deliver it, and check earnings.",
    modes: ["fixture", "live"],
    preset: {},
    steps: [
      {
        screen: "/",
        caption: "Go online to receive routes",
        overrides: { setAvailability: "online" },
        run: async (api: ApiPort) => {
          await api.setAvailability({ available: true }, STEP);
        },
      },
      {
        screen: "/rotas",
        caption: "List the available routes",
        run: async (api: ApiPort) => {
          await api.listAvailableRoutes(STEP);
        },
      },
      {
        screen: "/rotas",
        caption: "Accept the route",
        overrides: { acceptRoute: "accepted" },
        run: async (api: ApiPort, context: RunContext) => {
          const route = await api.acceptRoute(ROUTE_ID, STEP);
          context.routeStatus = statusOfRoute(route);
        },
      },
      {
        screen: "/rota",
        caption: "Arrive at the store (ACCEPTED to ARRIVED_STORE)",
        run: async (api: ApiPort, context: RunContext) => {
          await advanceRoute(api, context, "ARRIVED_STORE");
        },
      },
      {
        screen: "/rota",
        caption: "Pick up the order",
        overrides: { updateCurrentRouteStatus: "pickedUp" },
        run: async (api: ApiPort, context: RunContext) => {
          await advanceRoute(api, context, "PICKED_UP");
        },
      },
      {
        screen: "/rota",
        caption: "Deliver to the customer",
        overrides: { updateCurrentRouteStatus: "delivered" },
        run: async (api: ApiPort, context: RunContext) => {
          await advanceRoute(api, context, "DELIVERED");
        },
      },
      {
        screen: "/ganhos",
        caption: "Earnings for the week, including this delivery",
        run: async (api: ApiPort) => {
          await api.getEarnings({ period: "WEEK" }, STEP);
        },
      },
    ],
  },
  {
    id: "assistant-delivery",
    title: "Delivery with AI assistant",
    description: "Accept a route, ask the route assistant about a customer who does not answer, then follow up.",
    modes: ["fixture", "live"],
    preset: {},
    steps: [
      {
        screen: "/rotas",
        caption: "Accept the route that gets assistant help",
        run: async (api: ApiPort) => {
          await api.acceptRoute(ROUTE_ID, STEP);
        },
      },
      {
        screen: "/rota",
        caption: "Start the route briefing",
        run: async (api: ApiPort, context: RunContext) => {
          const briefing = await api.startRouteAssistantBriefing(ROUTE_ID, STEP);
          context.routeConversationId = briefing?.conversationId ?? FIXTURE_CONVERSATION_ID;
        },
      },
      {
        screen: "/rota",
        caption: 'Ask: "Cliente não atende"',
        overrides: { askRouteAssistantQuestion: "clienteNaoAtende" },
        run: async (api: ApiPort, context: RunContext) => {
          await api.askRouteAssistantQuestion(
            ROUTE_ID,
            { conversationId: conversationOf(context), question: "Cliente não atende" },
            STEP,
          );
        },
      },
      {
        screen: "/rota",
        caption: "Follow up after waiting five minutes",
        overrides: { askRouteAssistantQuestion: "followUp" },
        run: async (api: ApiPort, context: RunContext) => {
          await api.askRouteAssistantQuestion(
            ROUTE_ID,
            {
              conversationId: conversationOf(context),
              question: "Já esperei 5 minutos e o cliente continua sem atender",
            },
            STEP,
          );
        },
      },
    ],
  },
  {
    id: "route-conflict",
    title: "Route conflict",
    description: "Try to accept a second route while one is in progress, and get the 409 error state.",
    modes: ["fixture", "live"],
    preset: {
      overrides: { acceptRoute: "routeInProgress" },
      live: async (api: ApiPort) => {
        await api.setAvailability({ available: true }, STEP);
        await tolerateConflict(() => api.acceptRoute(ROUTE_ID, STEP));
      },
    },
    steps: [
      {
        screen: "/rotas",
        caption: "The route list shows route 0042",
        run: async (api: ApiPort) => {
          await api.listAvailableRoutes(STEP);
        },
      },
      {
        screen: "/rotas",
        caption: "Accept route 0043 while 0042 is in progress: 409",
        overrides: { acceptRoute: "routeInProgress" },
        run: async (api: ApiPort) => {
          await expectStatus(409, () => api.acceptRoute(OTHER_ROUTE_ID, STEP));
        },
      },
    ],
  },
  {
    id: "new-courier",
    title: "New courier",
    description: "Profile of a courier with no rating yet, and the starter missions.",
    modes: ["fixture", "live"],
    preset: { overrides: { getMe: "newCourier" } },
    steps: [
      {
        screen: "/perfil",
        caption: "Profile with no score yet (live shows the seeded profile)",
        overrides: { getMe: "newCourier" },
        run: async (api: ApiPort) => {
          await api.getMe(STEP);
        },
      },
      {
        screen: "/missoes",
        caption: "Starter missions",
        overrides: { listMissions: "threeMissions" },
        run: async (api: ApiPort) => {
          await api.listMissions(STEP);
        },
      },
    ],
  },
  {
    id: "mission-reward",
    title: "Mission claim and reward",
    description: "Claim a completed mission, then claim it again and get NOT_CLAIMABLE.",
    modes: ["fixture", "live"],
    preset: {},
    steps: [
      {
        screen: "/missoes",
        caption: "Missions list",
        overrides: { listMissions: "threeMissions" },
        run: async (api: ApiPort) => {
          await api.listMissions(STEP);
        },
      },
      {
        screen: "/missoes",
        caption: "Claim the completed mission reward",
        overrides: { claimMission: "claimedDailyMission" },
        run: async (api: ApiPort) => {
          await api.claimMission(COMPLETED_MISSION_ID, STEP);
        },
      },
      {
        screen: "/missoes",
        caption: "Claim again: 409 NOT_CLAIMABLE",
        overrides: { claimMission: "notClaimable" },
        run: async (api: ApiPort) => {
          await expectStatus(409, () => api.claimMission(COMPLETED_MISSION_ID, STEP));
        },
      },
    ],
  },
  {
    id: "assistant-guardrails",
    title: "Assistant guardrails",
    description: "An invalid message gets 422, and a request without a token gets 401.",
    modes: ["fixture", "live"],
    preset: { overrides: { sendAssistantMessage: "invalidMessage" } },
    steps: [
      {
        screen: "/assistente",
        caption: "Empty message: 422 invalidMessage",
        overrides: { sendAssistantMessage: "invalidMessage" },
        run: async (api: ApiPort) => {
          await expectStatus(422, () =>
            api.sendAssistantMessage({ conversationId: null, text: "" }, STEP),
          );
        },
      },
      {
        screen: "/assistente",
        caption: "Request without a token: 401 missingToken",
        overrides: { sendAssistantMessage: "missingToken" },
        run: async (api: ApiPort) => {
          await expectStatus(401, () =>
            api.sendAssistantMessage({ conversationId: null, text: "Cliente não atende" }, GUARDRAIL_STEP),
          );
        },
      },
    ],
  },
  {
    id: "earnings-error",
    title: "Earnings error",
    description: "Ask for an unknown earnings period and get the 400 invalidPeriod error.",
    modes: ["fixture", "live"],
    preset: {},
    steps: [
      {
        screen: "/ganhos",
        caption: "Unknown period YEAR: 400 invalidPeriod",
        overrides: { getEarnings: "invalidPeriod" },
        run: async (api: ApiPort) => {
          await expectStatus(400, () => api.getEarnings({ period: "YEAR" }, STEP));
        },
      },
    ],
  },
  {
    id: "offline-courier",
    title: "Offline courier",
    description: "Go offline, then open the routes list.",
    modes: ["fixture", "live"],
    preset: { overrides: { setAvailability: "offline" } },
    steps: [
      {
        screen: "/",
        caption: "Go offline",
        overrides: { setAvailability: "offline" },
        run: async (api: ApiPort) => {
          await api.setAvailability({ available: false }, STEP);
        },
      },
      {
        screen: "/rotas",
        caption: "Open the routes list while offline",
        run: async (api: ApiPort) => {
          await api.listAvailableRoutes(STEP);
        },
      },
    ],
  },
  {
    id: "write-recovery",
    title: "Write recovery",
    description: "Write a delivery whose first attempt hits an injected storage failure, then confirm the replay.",
    modes: ["live"],
    requires: "faultInjection",
    preset: {
      live: async (api: ApiPort) => {
        await api.setAvailability({ available: true }, STEP);
        await tolerateConflict(() => api.acceptRoute(ROUTE_ID, STEP));
        await tolerateConflict(() => api.updateCurrentRouteStatus({ status: "ARRIVED_STORE" }, STEP));
        await tolerateConflict(() => api.updateCurrentRouteStatus({ status: "PICKED_UP" }, STEP));
      },
    },
    steps: [
      {
        screen: "/rota",
        caption: "Mark delivered; an injected storage failure may fail this write",
        run: async (api: ApiPort) => {
          await api.updateCurrentRouteStatus({ status: "DELIVERED" }, STEP);
        },
      },
      {
        screen: "/rota",
        caption: "Read the route after the outbox replay",
        run: async (api: ApiPort) => {
          await api.getCurrentRoute(STEP);
        },
      },
    ],
  },
];

export function findScenario(id: string): Scenario | undefined {
  return SCENARIOS.find((scenario) => scenario.id === id);
}
