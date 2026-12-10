// The only HTTP adapter in the app. Screens call `api.<operation>()`.
//
// Mode switch, read on every call:
//   NEXT_PUBLIC_API_BASE_URL unset -> return the contract's default example (no network).
//   NEXT_PUBLIC_API_BASE_URL set   -> fetch `${base}${path}` with `Authorization: Bearer demo`.
import type { operations as AssistantOps } from "./generated/assistant";
import type { operations as DeliveryOps } from "./generated/delivery";
import type { operations as GamificationOps } from "./generated/gamification";
import type { operations as UsersOps } from "./generated/users";
import { operationFixtures } from "./fixtures.generated";

type AllOps = UsersOps & DeliveryOps & AssistantOps & GamificationOps;
export type OperationId = keyof AllOps & keyof typeof operationFixtures;

type JsonBody<Op> = Op extends { responses: { 200: { content: { "application/json": infer B } } } }
  ? B
  : Op extends { responses: { 201: { content: { "application/json": infer B } } } }
    ? B
    : never;

type RequestBody<Op> = Op extends { requestBody: { content: { "application/json": infer B } } } ? B : never;

type QueryParams<Op> = Op extends { parameters: { query?: infer Q } } ? NonNullable<Q> : never;

/** Resolved return type; operations without a body (204) resolve to void. */
export type Result<K extends OperationId> = [JsonBody<AllOps[K]>] extends [never]
  ? void
  : JsonBody<AllOps[K]>;

export const DEMO_TOKEN = "demo";
export const API_BASE_URL_ENV = "NEXT_PUBLIC_API_BASE_URL";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;

  constructor(status: number, code: string, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
  }
}

interface CallInput {
  path?: Record<string, string>;
  query?: Record<string, string | number | undefined | null>;
  body?: unknown;
}

function configuredBaseUrl(): string | undefined {
  // Next.js inlines NEXT_PUBLIC_* at build time; the literal access must stay as written.
  const raw = process.env.NEXT_PUBLIC_API_BASE_URL;
  const trimmed = raw?.trim();
  return trimmed ? trimmed.replace(/\/+$/, "") : undefined;
}

function fillPath(template: string, params: Record<string, string> = {}): string {
  return template.replace(/\{([^}]+)\}/g, (_, name: string) => {
    const value = params[name];
    if (value === undefined) throw new Error(`Missing path parameter: ${name}`);
    return encodeURIComponent(value);
  });
}

function queryString(query: CallInput["query"]): string {
  const search = new URLSearchParams();
  for (const [key, value] of Object.entries(query ?? {})) {
    if (value === undefined || value === null || value === "") continue;
    search.set(key, String(value));
  }
  const text = search.toString();
  return text ? `?${text}` : "";
}

async function toApiError(response: Response): Promise<ApiError> {
  try {
    const body = (await response.json()) as { code?: unknown; message?: unknown };
    const code = typeof body.code === "string" ? body.code : `HTTP_${response.status}`;
    const message = typeof body.message === "string" ? body.message : response.statusText;
    return new ApiError(response.status, code, message);
  } catch {
    return new ApiError(response.status, `HTTP_${response.status}`, response.statusText);
  }
}

async function call<K extends OperationId>(operationId: K, input: CallInput = {}): Promise<Result<K>> {
  const operation = operationFixtures[operationId];
  if (!operation) throw new Error(`Unknown operation: ${operationId}`);

  const base = configuredBaseUrl();
  if (!base) {
    if (operation.defaultExample === null) return undefined as Result<K>;
    const example = operation.examples[operation.defaultExample];
    return JSON.parse(JSON.stringify(example)) as Result<K>;
  }

  const url = `${base}${fillPath(operation.path, input.path)}${queryString(input.query)}`;
  const headers: Record<string, string> = {
    Accept: "application/json",
    Authorization: `Bearer ${DEMO_TOKEN}`,
  };
  const hasBody = input.body !== undefined;
  if (hasBody) headers["Content-Type"] = "application/json";

  const response = await fetch(url, {
    method: operation.method,
    headers,
    body: hasBody ? JSON.stringify(input.body) : undefined,
  });
  if (!response.ok) throw await toApiError(response);
  if (response.status === 204) return undefined as Result<K>;
  return (await response.json()) as Result<K>;
}

export const api = {
  getMe: () => call("getMe"),
  setAvailability: (body: RequestBody<AllOps["setAvailability"]>) => call("setAvailability", { body }),
  listAvailableRoutes: () => call("listAvailableRoutes"),
  acceptRoute: (routeId: string) => call("acceptRoute", { path: { routeId } }),
  getCurrentRoute: () => call("getCurrentRoute"),
  updateCurrentRouteStatus: (body: RequestBody<AllOps["updateCurrentRouteStatus"]>) =>
    call("updateCurrentRouteStatus", { body }),
  getEarnings: (query?: QueryParams<AllOps["getEarnings"]>) => call("getEarnings", { query }),
  listPromotions: () => call("listPromotions"),
  sendAssistantMessage: (body: RequestBody<AllOps["sendAssistantMessage"]>) =>
    call("sendAssistantMessage", { body }),
  listMissions: () => call("listMissions"),
  claimMission: (missionId: string) => call("claimMission", { path: { missionId } }),
  listBadges: () => call("listBadges"),
  getLoyalty: () => call("getLoyalty"),
  getRanking: (query: QueryParams<AllOps["getRanking"]>) => call("getRanking", { query }),
};

export type Api = typeof api;
