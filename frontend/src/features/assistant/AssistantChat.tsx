"use client";

import { useEffect, useRef, useState, type FormEvent } from "react";
import styles from "./AssistantChat.module.css";
import { sendMessage as defaultSendMessage, type SendMessage } from "./sendMessage";
import { useAssistantChat, type ChatMessage } from "./useAssistantChat";

const MAX_LENGTH = 1000;

function SendIcon() {
  return (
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
  );
}

function AlertIcon() {
  return (
    <svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false">
      <circle cx="8" cy="8" r="7" fill="currentColor" />
      <path d="M8 4.5v4.25" stroke="#fff" strokeWidth="1.75" strokeLinecap="round" />
      <circle cx="8" cy="11.25" r="1" fill="#fff" />
    </svg>
  );
}

function RetryIcon() {
  return (
    <svg viewBox="0 0 20 20" width="20" height="20" aria-hidden="true" focusable="false">
      <path
        d="M15.5 10a5.5 5.5 0 1 1-1.6-3.9M14.5 3v3.4h-3.4"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.75"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function Bubble({ message, onRetry }: { message: ChatMessage; onRetry: (key: string) => void }) {
  if (message.author === "assistant") {
    return (
      <li className={styles.row} data-author="assistant">
        <p className={styles.bubble} data-author="assistant">
          <span className={styles.srOnly}>Assistente: </span>
          <span>{message.text}</span>
        </p>
      </li>
    );
  }

  const failed = message.status === "failed";
  return (
    <li className={styles.row} data-author="courier">
      <p className={styles.bubble} data-author="courier" data-status={message.status}>
        <span className={styles.srOnly}>Você: </span>
        <span>{message.text}</span>
      </p>
      {failed && (
        <div className={styles.unsent} role="alert">
          <span className={styles.unsentLabel}>
            <AlertIcon />
            Não enviada
          </span>
          <button type="button" className={styles.retry} onClick={() => onRetry(message.key)}>
            <RetryIcon />
            Tentar de novo
          </button>
        </div>
      )}
    </li>
  );
}

export function AssistantChat({ sendMessage = defaultSendMessage }: { sendMessage?: SendMessage }) {
  const { messages, pending, send, retry } = useAssistantChat(sendMessage);
  const [draft, setDraft] = useState("");
  const endRef = useRef<HTMLDivElement>(null);

  const last = messages[messages.length - 1];
  const quickReplies = !pending && last?.author === "assistant" ? last.quickReplies : [];
  const canSend = draft.trim().length > 0 && !pending;

  useEffect(() => {
    // Skip the first render so the greeting does not scroll the page on arrival.
    if (messages.length > 1 || pending) endRef.current?.scrollIntoView?.({ block: "end", behavior: "smooth" });
  }, [messages, pending]);

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSend) return;
    send(draft);
    setDraft("");
  }

  return (
    <div className={styles.chat}>
      <header className={styles.header}>
        <h1 className={styles.title}>Assistente</h1>
        <p className={styles.subtitle}>
          Tire dúvidas da sua entrega · <span className={styles.simulated}>respostas simuladas</span>
        </p>
      </header>

      <div className={styles.thread}>
        <ol className={styles.log} role="log" aria-live="polite" aria-label="Conversa com o assistente">
          {messages.map((message) => (
            <Bubble key={message.key} message={message} onRetry={retry} />
          ))}
          {pending && (
            <li className={styles.row} data-author="assistant">
              <p className={styles.typing} aria-label="Assistente está digitando">
                <span className={styles.dot} />
                <span className={styles.dot} />
                <span className={styles.dot} />
              </p>
            </li>
          )}
        </ol>

        {quickReplies.length > 0 && (
          <ul className={styles.chips} aria-label="Respostas rápidas">
            {quickReplies.map((reply) => (
              <li key={reply}>
                <button type="button" className={styles.chip} onClick={() => send(reply)}>
                  {reply}
                </button>
              </li>
            ))}
          </ul>
        )}
        <div ref={endRef} />
      </div>

      <form className={styles.composer} onSubmit={onSubmit}>
        <label htmlFor="assistant-draft" className={styles.srOnly}>
          Mensagem para o assistente
        </label>
        <input
          id="assistant-draft"
          className={styles.input}
          type="text"
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
          placeholder="Escreva sua dúvida"
          maxLength={MAX_LENGTH}
          autoComplete="off"
          enterKeyHint="send"
        />
        <button type="submit" className={styles.send} disabled={!canSend} aria-label="Enviar">
          <SendIcon />
        </button>
      </form>
    </div>
  );
}
