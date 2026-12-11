import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "../../api/client";
import { RouteAssistantChat } from "./RouteAssistantChat";
import { askRouteQuestion, startRouteBriefing } from "./routeAssistant";

const ROUTE_ID = "rt-2026-1210-0042";
const briefing = {
  conversationId: "routeconv_1",
  status: "answered" as const,
  message: "A entrada fica pelo portão azul, ao lado da guarita.",
  replayed: false,
};
const answer = {
  conversationId: "routeconv_1",
  status: "answered" as const,
  message: "O portão é azul.",
};

beforeEach(() => {
  delete process.env.NEXT_PUBLIC_API_BASE_URL;
});

afterEach(() => {
  cleanup();
  delete process.env.NEXT_PUBLIC_API_BASE_URL;
  vi.restoreAllMocks();
});

describe("route assistant fixture mode", () => {
  it("provides a briefing and a grounded gate answer without calling the API", async () => {
    const start = vi.spyOn(api, "startRouteAssistantBriefing");
    const ask = vi.spyOn(api, "askRouteAssistantQuestion");

    const first = await startRouteBriefing(ROUTE_ID);
    const replay = await startRouteBriefing(ROUTE_ID);
    const reply = await askRouteQuestion(ROUTE_ID, {
      conversationId: first.conversationId,
      question: "Qual a cor do portão?",
    });
    const locationReply = await askRouteQuestion(ROUTE_ID, {
      conversationId: first.conversationId,
      question: "Onde fica a entrada?",
    });

    expect(first.message).toBe(replay.message);
    expect(replay.replayed).toBe(true);
    expect(reply.message).toMatch(/azul/i);
    expect(locationReply.status).toBe("unknown");
    expect(locationReply.message).not.toMatch(/azul/i);
    expect(start).not.toHaveBeenCalled();
    expect(ask).not.toHaveBeenCalled();
  });
});

describe("route assistant chat", () => {
  beforeEach(() => {
    process.env.NEXT_PUBLIC_API_BASE_URL = "http://api.test";
  });

  it("shows one briefing, sends a question in that conversation, and shows the grounded answer", async () => {
    const start = vi.spyOn(api, "startRouteAssistantBriefing").mockResolvedValue(briefing);
    const ask = vi.spyOn(api, "askRouteAssistantQuestion").mockResolvedValue(answer);
    render(<RouteAssistantChat routeId={ROUTE_ID} />);

    expect(await screen.findByText(briefing.message)).toBeTruthy();
    expect(screen.getAllByText(briefing.message)).toHaveLength(1);
    fireEvent.change(screen.getByLabelText("Pergunta sobre a rota"), { target: { value: "Qual a cor do portão?" } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar pergunta" }));

    expect(await screen.findByText(answer.message)).toBeTruthy();
    expect(start).toHaveBeenCalledTimes(1);
    expect(ask).toHaveBeenCalledWith(ROUTE_ID, {
      conversationId: briefing.conversationId,
      question: "Qual a cor do portão?",
    });
  });

  it("ignores an older route briefing that resolves after the route changes", async () => {
    let resolveFirst!: (value: typeof briefing) => void;
    let resolveSecond!: (value: typeof briefing) => void;
    const start = vi.spyOn(api, "startRouteAssistantBriefing");
    start
      .mockImplementationOnce(() => new Promise((resolve) => (resolveFirst = resolve)))
      .mockImplementationOnce(() => new Promise((resolve) => (resolveSecond = resolve)));
    const ask = vi.spyOn(api, "askRouteAssistantQuestion").mockResolvedValue(answer);
    const { rerender } = render(<RouteAssistantChat routeId={ROUTE_ID} />);
    await vi.waitFor(() => expect(start).toHaveBeenCalledTimes(1));

    const nextRouteId = "rt-2026-1210-0043";
    rerender(<RouteAssistantChat routeId={nextRouteId} />);
    await vi.waitFor(() => expect(start).toHaveBeenCalledTimes(2));

    await act(async () => {
      resolveSecond({ ...briefing, conversationId: "routeconv_2", message: "Orientação da segunda rota." });
    });
    await act(async () => {
      resolveFirst({ ...briefing, conversationId: "routeconv_1", message: "Orientação da primeira rota." });
    });

    expect(screen.getByText("Orientação da segunda rota.")).toBeTruthy();
    expect(screen.queryByText("Orientação da primeira rota.")).toBeNull();
    fireEvent.change(screen.getByLabelText("Pergunta sobre a rota"), { target: { value: "Qual a cor do portão?" } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar pergunta" }));
    await screen.findByText(answer.message);
    expect(ask).toHaveBeenCalledWith(nextRouteId, {
      conversationId: "routeconv_2",
      question: "Qual a cor do portão?",
    });
  });

  it("surfaces a failed briefing and lets the courier retry", async () => {
    const start = vi
      .spyOn(api, "startRouteAssistantBriefing")
      .mockRejectedValueOnce(new ApiError(503, "SERVICE_UNAVAILABLE", "offline"))
      .mockResolvedValueOnce(briefing);
    render(<RouteAssistantChat routeId={ROUTE_ID} />);

    expect(await screen.findByRole("alert")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Tentar de novo" }));
    expect(await screen.findByText(briefing.message)).toBeTruthy();
    expect(start).toHaveBeenCalledTimes(2);
  });

  it("opens a fresh briefing and resends once if the server lost the conversation", async () => {
    const nextBriefing = { ...briefing, conversationId: "routeconv_reopened" };
    const start = vi.spyOn(api, "startRouteAssistantBriefing")
      .mockResolvedValueOnce(briefing)
      .mockResolvedValueOnce(nextBriefing);
    const ask = vi.spyOn(api, "askRouteAssistantQuestion")
      .mockRejectedValueOnce(new ApiError(409, "BRIEFING_REQUIRED", "Inicie a assistência."))
      .mockResolvedValueOnce(answer);
    render(<RouteAssistantChat routeId={ROUTE_ID} />);
    await screen.findByText(briefing.message);

    const question = "Qual a cor do portão?";
    fireEvent.change(screen.getByLabelText("Pergunta sobre a rota"), { target: { value: question } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar pergunta" }));

    await screen.findByText(answer.message);
    expect(start).toHaveBeenCalledTimes(2);
    expect(ask).toHaveBeenCalledTimes(2);
    expect(ask).toHaveBeenLastCalledWith(ROUTE_ID, {
      conversationId: nextBriefing.conversationId,
      question,
    });
  });

  it("keeps a rejected question visible and retries it with the briefing conversation", async () => {
    vi.spyOn(api, "startRouteAssistantBriefing").mockResolvedValue(briefing);
    const ask = vi
      .spyOn(api, "askRouteAssistantQuestion")
      .mockRejectedValueOnce(new ApiError(503, "SERVICE_UNAVAILABLE", "offline"))
      .mockResolvedValueOnce(answer);
    render(<RouteAssistantChat routeId={ROUTE_ID} />);
    await screen.findByText(briefing.message);

    fireEvent.change(screen.getByLabelText("Pergunta sobre a rota"), { target: { value: "Qual a cor do portão?" } });
    fireEvent.click(screen.getByRole("button", { name: "Enviar pergunta" }));
    expect(await screen.findByText("Não enviada")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Tentar de novo" }));
    expect(await screen.findByText(answer.message)).toBeTruthy();
    expect(ask).toHaveBeenLastCalledWith(ROUTE_ID, {
      conversationId: briefing.conversationId,
      question: "Qual a cor do portão?",
    });
  });
});
