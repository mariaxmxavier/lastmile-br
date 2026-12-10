import { api, type Result } from "../../api/client";
import { operationFixtures } from "../../api/fixtures.generated";

export type SendMessageRequest = Parameters<typeof api.sendAssistantMessage>[0];
export type SendMessageResponse = Result<"sendAssistantMessage">;
export type SendMessage = (request: SendMessageRequest) => Promise<SendMessageResponse>;

/** Delay that lets the typing indicator read as a reply on its way in fixture mode. */
const FIXTURE_REPLY_DELAY_MS = 700;

function fixtureMode(): boolean {
  // Mirrors the client's own switch; the literal access must stay as written for Next.js inlining.
  return !process.env.NEXT_PUBLIC_API_BASE_URL?.trim();
}

function wait(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Sends one assistant message through the shared API client.
 *
 * Fixture mode (NEXT_PUBLIC_API_BASE_URL unset) has a single default example, so a continued
 * conversation answers with the contract's `followUp` example instead of repeating the
 * opening reply: the first message gets `clienteNaoAtende`, every later one `followUp`.
 */
export const sendMessage: SendMessage = async (request) => {
  const response = await api.sendAssistantMessage(request);
  if (!fixtureMode()) return response;

  await wait(FIXTURE_REPLY_DELAY_MS);
  if (request.conversationId === null) return response;
  const followUp = operationFixtures.sendAssistantMessage?.examples.followUp;
  if (!followUp) return response;
  return JSON.parse(JSON.stringify(followUp)) as SendMessageResponse;
};
