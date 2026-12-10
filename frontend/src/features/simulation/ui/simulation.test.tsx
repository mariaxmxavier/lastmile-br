import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import * as client from "../../../api/client";
import { emit, type RequestEvent } from "../../../api/requestEvents";
import { ConsoleShell } from "./ConsoleShell";

const shared = vi.hoisted(() => {
  const state = { mode: "fixture" as "fixture" | "live" };
  const api = {
    getMe: vi.fn(async () => ({})),
    setAvailability: vi.fn(async () => undefined),
    listAvailableRoutes: vi.fn(async () => ({})),
    acceptRoute: vi.fn(async () => ({})),
    getCurrentRoute: vi.fn(async () => ({})),
    updateCurrentRouteStatus: vi.fn(async () => ({})),
    getEarnings: vi.fn(async () => ({})),
    startRouteAssistantBriefing: vi.fn(async () => ({ conversationId: "conv_1" })),
    askRouteAssistantQuestion: vi.fn(async () => ({})),
    sendAssistantMessage: vi.fn(async () => ({})),
    listMissions: vi.fn(async () => ({})),
    claimMission: vi.fn(async () => ({})),
  };
  const router = { push: vi.fn() };
  return { state, api, router };
});

vi.mock("next/navigation", () => ({
  useRouter: () => shared.router,
  usePathname: () => "/",
}));

vi.mock("../../../api/client", () => ({
  DEFAULT_LIVE_BASE_URL: "http://127.0.0.1:8000",
  api: shared.api,
  setClientMode: vi.fn((mode: "fixture" | "live") => {
    shared.state.mode = mode;
  }),
  getClientMode: vi.fn(() => shared.state.mode),
  clearClientMode: vi.fn(),
  setExampleOverrides: vi.fn(),
  clearExampleOverrides: vi.fn(),
}));

const fetchMock = vi.fn<(url: string, init?: RequestInit) => Promise<Response>>();

function json(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });
}

function healthy(url: string, init?: RequestInit): Promise<Response> {
  if (url.endsWith("/health")) return Promise.resolve(json(200, { status: "ok", capabilities: ["reset"] }));
  if (url.endsWith("/demo/v1.0/reset") && init?.method === "POST") {
    return Promise.resolve(new Response(null, { status: 204 }));
  }
  return Promise.reject(new Error(`unexpected request ${url}`));
}

function resetCalls(): number {
  return fetchMock.mock.calls.filter(([url]) => url.endsWith("/demo/v1.0/reset")).length;
}

function requestEvent(partial: Partial<RequestEvent>): RequestEvent {
  return {
    id: "req-1",
    phase: "started",
    operationId: "acceptRoute",
    service: "delivery",
    method: "POST",
    path: "/delivery/v1.0/routes/rt-2026-1210-0042/accept",
    mode: "live",
    source: "step",
    startedAt: "2026-12-10T12:00:00.000Z",
    requestHeaders: { Accept: "application/json", Authorization: "Bearer [redacted]" },
    ...partial,
  };
}

const conflictFinished = requestEvent({
  phase: "finished",
  status: 409,
  outcome: "client_error",
  endedAt: "2026-12-10T12:00:00.120Z",
  responseBody: { code: "routeTaken", message: "Route already taken" },
  requestId: "req-abc123",
});

function requestsList(): HTMLElement {
  return screen.getByRole("list", { name: "Requests" });
}

beforeEach(() => {
  shared.state.mode = "fixture";
  vi.clearAllMocks();
  fetchMock.mockReset();
  fetchMock.mockImplementation(healthy);
  vi.stubGlobal("fetch", fetchMock);
});

afterEach(() => {
  cleanup();
  vi.unstubAllGlobals();
});

it("lists all nine scenarios and disables write recovery in fixture mode with its reason", () => {
  render(<ConsoleShell><div>phone</div></ConsoleShell>);

  const list = screen.getByRole("list", { name: "Scenarios" });
  const items = within(list).getAllByRole("listitem");
  expect(items).toHaveLength(9);

  const recovery = within(list).getByRole("button", { name: /Write recovery/ });
  expect((recovery as HTMLButtonElement).disabled).toBe(true);
  expect(recovery.textContent).toContain("live only");
});

it("moves one request entry from pending to an amber label with the error code", () => {
  render(<ConsoleShell><div>phone</div></ConsoleShell>);

  act(() => emit(requestEvent({})));
  expect(within(requestsList()).getAllByRole("listitem")).toHaveLength(1);
  expect(screen.getByText("Pending")).toBeTruthy();

  act(() => emit(conflictFinished));
  const entries = within(requestsList()).getAllByRole("listitem");
  expect(entries).toHaveLength(1);
  const label = within(entries[0]).getByText(/Client error/);
  expect(label.textContent).toContain("routeTaken");
  expect(label.getAttribute("data-outcome")).toBe("client_error");
  expect(screen.getByText("UI --> Delivery")).toBeTruthy();
});

it("expands an entry to show redacted headers, formatted JSON and the request ID", () => {
  render(<ConsoleShell><div>phone</div></ConsoleShell>);

  act(() =>
    emit(
      requestEvent({
        phase: "finished",
        status: 201,
        outcome: "success",
        endedAt: "2026-12-10T12:00:00.050Z",
        requestBody: { available: true },
        responseBody: { id: "rt-2026-1210-0042" },
        requestId: "req-abc123",
      }),
    ),
  );

  fireEvent.click(within(requestsList()).getByRole("button", { name: /POST/ }));

  expect(screen.getByText(/Bearer \[redacted\]/)).toBeTruthy();
  expect(screen.queryByText(/Bearer demo/)).toBeNull();
  const bodies = Array.from(requestsList().querySelectorAll("pre")).map((node) => node.textContent ?? "");
  expect(bodies.some((text) => text.includes('"available": true'))).toBe(true);
  expect(screen.getByText("req-abc123")).toBeTruthy();
});

it("resets once on mount in live mode, not on scenario select, and once on Reset, clearing the panel", async () => {
  shared.state.mode = "live";
  render(<ConsoleShell><div>phone</div></ConsoleShell>);

  await screen.findByText("phone");
  expect(resetCalls()).toBe(1);
  const resetUrl = fetchMock.mock.calls.find(([url]) => url.endsWith("/reset"))?.[0];
  expect(resetUrl).toBe("http://127.0.0.1:8000/demo/v1.0/reset");

  fireEvent.click(screen.getByRole("button", { name: /Happy delivery/ }));
  await waitFor(() => expect(screen.getByText(/Go online to receive routes/)).toBeTruthy());
  expect(resetCalls()).toBe(1);

  act(() => emit(requestEvent({})));
  expect(within(requestsList()).getAllByRole("listitem")).toHaveLength(1);

  fireEvent.click(screen.getByRole("button", { name: "Reset" }));
  await waitFor(() => expect(resetCalls()).toBe(2));
  await waitFor(() => expect(within(requestsList()).queryAllByRole("listitem")).toHaveLength(0));
});

it("keeps the phone closed and shows an error when the reset fails, then recovers on retry", async () => {
  shared.state.mode = "live";
  let failNext = true;
  fetchMock.mockImplementation(async (url, init) => {
    if (url.endsWith("/reset") && failNext) {
      failNext = false;
      return json(500, { code: "INTERNAL", message: "boom" });
    }
    return healthy(url, init);
  });

  render(<ConsoleShell><div>phone</div></ConsoleShell>);

  expect(await screen.findByText(/Reset failed/)).toBeTruthy();
  expect(screen.queryByText("phone")).toBeNull();

  fireEvent.click(screen.getByRole("button", { name: "Reset" }));
  await screen.findByText("phone");
  expect(resetCalls()).toBe(2);
});

it("keeps fixture mode and shows an unreachable message when the health check fails on switch to live", async () => {
  fetchMock.mockImplementation(async (url, init) => {
    if (url.endsWith("/health")) throw new TypeError("Failed to fetch");
    return healthy(url, init);
  });
  render(<ConsoleShell><div>phone</div></ConsoleShell>);

  fireEvent.click(screen.getByRole("button", { name: "Live" }));

  expect(await screen.findByText(/API unreachable/)).toBeTruthy();
  expect(screen.getByRole("button", { name: "Fixture" }).getAttribute("aria-pressed")).toBe("true");
  expect(vi.mocked(client.setClientMode)).not.toHaveBeenCalledWith("live");
});

it("explains complexity, pros, cons and the reason for both modes", () => {
  render(<ConsoleShell><div>phone</div></ConsoleShell>);

  fireEvent.click(screen.getByRole("button", { name: /About the modes/ }));

  const explainer = screen.getByRole("region", { name: /About the modes/ });
  expect(within(explainer).getByText("Complexity: low")).toBeTruthy();
  expect(within(explainer).getByText("Complexity: medium")).toBeTruthy();
  expect(within(explainer).getAllByText("Pros").length).toBe(2);
  expect(within(explainer).getAllByText("Cons").length).toBe(2);
  expect(within(explainer).getByText(/Why both/)).toBeTruthy();
});

it("runs the next guided step, calls the API port and shows the following caption", async () => {
  render(<ConsoleShell><div>phone</div></ConsoleShell>);

  fireEvent.click(screen.getByRole("button", { name: /Happy delivery/ }));
  expect(await screen.findByText(/Go online to receive routes/)).toBeTruthy();

  fireEvent.click(screen.getByRole("button", { name: "Next" }));
  await waitFor(() => expect(screen.getByText(/List the available routes/)).toBeTruthy());
  expect(shared.api.setAvailability).toHaveBeenCalledWith({ available: true }, { source: "step" });
});

it("keeps all three columns rendered and visible at 900px", () => {
  Object.defineProperty(window, "innerWidth", { configurable: true, value: 900 });
  render(<ConsoleShell><div>phone</div></ConsoleShell>);

  const scenarios = screen.getByRole("region", { name: "Scenarios" });
  const requests = screen.getByRole("region", { name: "Requests" });
  const phone = screen.getByText("phone");
  for (const node of [scenarios, phone, requests]) {
    expect(node.closest("[hidden]")).toBeNull();
  }
});
