"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError } from "../../api/client";
import styles from "./AssistantChat.module.css";
import { askRouteQuestion, startRouteBriefing, type RouteAnswer, type RouteBriefing } from "./routeAssistant";

const MAX_LENGTH = 2000;

type BriefingState =
  | { kind: "loading" }
  | { kind: "unavailable" }
  | { kind: "error" }
  | { kind: "ready"; briefing: RouteBriefing };
type QuestionTurn = {
  key: string;
  text: string;
  status: "sending" | "sent" | "failed";
  answer?: RouteAnswer;
};

export function RouteAssistantChat({ routeId }: { routeId: string }) {
  const [briefingState, setBriefingState] = useState<BriefingState>({ kind: "loading" });
  const [turns, setTurns] = useState<QuestionTurn[]>([]);
  const [draft, setDraft] = useState("");
  const [pending, setPending] = useState(false);
  const [retryingBriefing, setRetryingBriefing] = useState(false);
  const nextKey = useRef(0);
  const briefingGeneration = useRef(0);

  const loadBriefing = useCallback(async () => {
    const generation = ++briefingGeneration.current;
    setBriefingState({ kind: "loading" });
    setPending(false);
    try {
      const briefing = await startRouteBriefing(routeId);
      if (generation !== briefingGeneration.current) return;
      setBriefingState({ kind: "ready", briefing });
      setTurns([]);
    } catch (error) {
      if (generation !== briefingGeneration.current) return;
      setBriefingState({
        kind: error instanceof ApiError && error.code === "ROUTE_NOT_AVAILABLE"
          ? "unavailable"
          : "error",
      });
    }
  }, [routeId]);

  useEffect(() => {
    void loadBriefing();
    return () => {
      briefingGeneration.current += 1;
    };
  }, [loadBriefing]);

  async function deliver(key: string, text: string) {
    if (briefingState.kind !== "ready" || pending) return;
    const generation = briefingGeneration.current;
    const send = (conversationId: string) => askRouteQuestion(routeId, {
      conversationId,
      question: text,
    });
    setPending(true);
    setTurns((current) => {
      const exists = current.some((turn) => turn.key === key);
      return exists
        ? current.map((turn) => (turn.key === key ? { ...turn, status: "sending", answer: undefined } : turn))
        : [...current, { key, text, status: "sending" }];
    });
    try {
      let answer: RouteAnswer;
      try {
        answer = await send(briefingState.briefing.conversationId);
      } catch (error) {
        if (!(error instanceof ApiError) || error.code !== "BRIEFING_REQUIRED") throw error;
        if (generation !== briefingGeneration.current) return;
        const briefing = await startRouteBriefing(routeId);
        if (generation !== briefingGeneration.current) return;
        setBriefingState({ kind: "ready", briefing });
        answer = await send(briefing.conversationId);
      }
      if (generation !== briefingGeneration.current) return;
      setTurns((current) => current.map((turn) => (turn.key === key ? { ...turn, status: "sent", answer } : turn)));
    } catch (error) {
      if (generation !== briefingGeneration.current) return;
      if (error instanceof ApiError && error.code === "ROUTE_NOT_AVAILABLE") {
        setBriefingState({ kind: "unavailable" });
      }
      setTurns((current) => current.map((turn) => (turn.key === key ? { ...turn, status: "failed" } : turn)));
    } finally {
      if (generation === briefingGeneration.current) setPending(false);
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const text = draft.trim();
    if (!text || pending || briefingState.kind !== "ready") return;
    setDraft("");
    void deliver(`question-${nextKey.current++}`, text);
  }

  function retry(key: string) {
    const turn = turns.find((item) => item.key === key);
    if (turn?.status === "failed") void deliver(key, turn.text);
  }

  const canSend = draft.trim().length > 0 && !pending && briefingState.kind === "ready";

  return (
    <div className={styles.chat}>
      <header className={styles.header}>
        <h1 className={styles.title}>Orientação da rota</h1>
        <p className={styles.subtitle}>Orientações sobre os detalhes confirmados desta rota simulada</p>
      </header>

      <div className={styles.thread}>
        <ol className={styles.log} role="log" aria-live="polite" aria-label="Conversa sobre a rota">
          {briefingState.kind === "loading" ? (
            <li className={styles.row} data-author="assistant">
              <p className={styles.typing} aria-label="Carregando orientação"><span className={styles.dot} /><span className={styles.dot} /><span className={styles.dot} /></p>
            </li>
          ) : null}
          {briefingState.kind === "unavailable" ? (
            <li className={styles.row} data-author="assistant">
              <p className={styles.bubble} data-author="assistant" role="alert">
                A orientação está disponível durante a rota. Volte à rota em andamento para abrir a conversa.
              </p>
            </li>
          ) : null}
          {briefingState.kind === "error" ? (
            <li className={styles.row} data-author="assistant">
              <p className={styles.bubble} data-author="assistant" role="alert">Não deu para carregar a orientação da rota.</p>
              <button
                type="button"
                className={styles.retry}
                disabled={retryingBriefing}
                onClick={() => {
                  setRetryingBriefing(true);
                  void loadBriefing().finally(() => setRetryingBriefing(false));
                }}
              >
                Tentar de novo
              </button>
            </li>
          ) : null}
          {briefingState.kind === "ready" ? (
            <li className={styles.row} data-author="assistant">
              <p className={styles.bubble} data-author="assistant">{briefingState.briefing.message}</p>
            </li>
          ) : null}
          {turns.map((turn) => (
            <li key={turn.key} className={styles.row} data-author="courier">
              <p className={styles.bubble} data-author="courier" data-status={turn.status}>{turn.text}</p>
              {turn.status === "failed" ? (
                <div className={styles.unsent} role="alert">
                  <span className={styles.unsentLabel}>Não enviada</span>
                  <button type="button" className={styles.retry} disabled={pending || briefingState.kind !== "ready"} onClick={() => retry(turn.key)}>
                    Tentar de novo
                  </button>
                </div>
              ) : null}
              {turn.answer ? (
                <p className={styles.bubble} data-author="assistant">{turn.answer.message}</p>
              ) : null}
            </li>
          ))}
        </ol>
      </div>

      <form className={styles.composer} onSubmit={onSubmit}>
        <label htmlFor="route-assistant-question" className={styles.srOnly}>Pergunta sobre a rota</label>
        <input
          id="route-assistant-question"
          className={styles.input}
          type="text"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Pergunte sobre esta rota"
          maxLength={MAX_LENGTH}
          autoComplete="off"
          enterKeyHint="send"
        />
        <button type="submit" className={styles.send} disabled={!canSend} aria-label="Enviar pergunta">
          <svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true" focusable="false">
            <path
              d="M5 12h13M12.5 6l6 6-6 6"
              fill="none"
              stroke="currentColor"
              strokeWidth="2.25"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
          </svg>
        </button>
      </form>
    </div>
  );
}
