import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AssistantChat } from "./AssistantChat";
import type { SendMessage, SendMessageRequest, SendMessageResponse } from "./sendMessage";

afterEach(cleanup);

const firstReply: SendMessageResponse = {
  conversationId: "conv_7f3a9c21",
  reply: {
    id: "msg_0001",
    text: "Toque em Cheguei e aguarde 5 minutos antes de tentar contato de novo.",
    quickReplies: ["Já toquei em Cheguei", "Falar com suporte"],
  },
};

const secondReply: SendMessageResponse = {
  conversationId: "conv_7f3a9c21",
  reply: { id: "msg_0002", text: "Ótimo. Aguarde mais alguns minutos na porta.", quickReplies: ["Falar com suporte"] },
};

function typeAndSend(text: string) {
  fireEvent.change(screen.getByLabelText("Mensagem para o assistente"), { target: { value: text } });
  fireEvent.click(screen.getByRole("button", { name: "Enviar" }));
}

/** Lets pending promises (the send and the state updates after it) settle. */
async function flush() {
  await act(async () => {
    await Promise.resolve();
  });
}

describe("assistant chat", () => {
  it("shows the greeting with three starter quick replies", () => {
    render(<AssistantChat sendMessage={vi.fn()} />);
    const chips = screen.getByRole("list", { name: "Respostas rápidas" }).querySelectorAll("button");
    expect(chips).toHaveLength(3);
  });

  it("shows the message, a typing indicator, then the reply below it", async () => {
    let resolve!: (value: SendMessageResponse) => void;
    const send: SendMessage = vi.fn(() => new Promise<SendMessageResponse>((r) => (resolve = r)));
    render(<AssistantChat sendMessage={send} />);

    typeAndSend("Cliente não atende");
    expect(screen.getByText("Cliente não atende")).toBeTruthy();
    expect(screen.getByLabelText("Assistente está digitando")).toBeTruthy();

    await act(async () => resolve(firstReply));
    expect(screen.queryByLabelText("Assistente está digitando")).toBeNull();
    const items = screen.getByRole("log").querySelectorAll("li");
    expect(items[items.length - 2]?.textContent).toContain("Cliente não atende");
    expect(items[items.length - 1]?.textContent).toContain(firstReply.reply.text);
  });

  it("sends a quick reply's text as the next message", async () => {
    const send = vi.fn<SendMessage>().mockResolvedValueOnce(firstReply).mockResolvedValueOnce(secondReply);
    render(<AssistantChat sendMessage={send} />);

    typeAndSend("Cliente não atende");
    await flush();
    fireEvent.click(screen.getByRole("button", { name: "Já toquei em Cheguei" }));
    await flush();

    expect(send).toHaveBeenLastCalledWith({ conversationId: "conv_7f3a9c21", text: "Já toquei em Cheguei" });
    expect(screen.getByText(secondReply.reply.text)).toBeTruthy();
  });

  it("reuses the conversationId from the first reply on the second request", async () => {
    const requests: SendMessageRequest[] = [];
    const send: SendMessage = vi.fn(async (request) => {
      requests.push(request);
      return requests.length === 1 ? firstReply : secondReply;
    });
    render(<AssistantChat sendMessage={send} />);

    typeAndSend("Cliente não atende");
    await flush();
    typeAndSend("E se ele não aparecer?");
    await flush();

    expect(requests).toHaveLength(2);
    expect(requests[0]?.conversationId).toBeNull();
    expect(requests[1]?.conversationId).toBe(firstReply.conversationId);
  });

  it("marks a failed message unsent, keeps the text, and resends it on retry", async () => {
    const send = vi
      .fn<SendMessage>()
      .mockRejectedValueOnce(new Error("network down"))
      .mockResolvedValueOnce(firstReply);
    render(<AssistantChat sendMessage={send} />);

    typeAndSend("Cliente não atende");
    await flush();

    expect(screen.getByText("Não enviada")).toBeTruthy();
    expect(screen.getByText("Cliente não atende")).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Tentar de novo" }));
    await flush();

    expect(send).toHaveBeenCalledTimes(2);
    expect(send).toHaveBeenLastCalledWith({ conversationId: null, text: "Cliente não atende" });
    expect(screen.queryByText("Não enviada")).toBeNull();
    expect(screen.queryByRole("button", { name: "Tentar de novo" })).toBeNull();
    expect(screen.getAllByText("Cliente não atende")).toHaveLength(1);
    expect(screen.getByText(firstReply.reply.text)).toBeTruthy();
  });
});
