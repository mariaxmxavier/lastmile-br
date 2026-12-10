"use client";

import { useEffect, useId, useRef, useState } from "react";
import type { RequestEvent, RequestOutcome } from "../../../api/requestEvents";
import styles from "./DataflowPanel.module.css";

type Tone = RequestOutcome | "pending";

interface Outcome {
  tone: Tone;
  label: string;
}

function outcomeOf(event: RequestEvent): Outcome {
  if (event.phase === "started") return { tone: "pending", label: "Pending" };
  switch (event.outcome) {
    case "success":
      return { tone: "success", label: "Success" };
    case "client_error": {
      const code = codeOf(event.responseBody);
      return { tone: "client_error", label: code ? `Client error · ${code}` : "Client error" };
    }
    case "server_error":
      return { tone: "server_error", label: "Server error" };
    case "network_error":
      return { tone: "network_error", label: "Network error" };
    default:
      return { tone: "pending", label: "Pending" };
  }
}

function codeOf(body: unknown): string | undefined {
  if (typeof body !== "object" || body === null) return undefined;
  const code = (body as { code?: unknown }).code;
  return typeof code === "string" ? code : undefined;
}

function serviceLabel(service: string): string {
  return service.charAt(0).toUpperCase() + service.slice(1);
}

function pad(value: number, width = 2): string {
  return String(value).padStart(width, "0");
}

function clockOf(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "--:--:--.---";
  return `${pad(date.getHours())}:${pad(date.getMinutes())}:${pad(date.getSeconds())}.${pad(date.getMilliseconds(), 3)}`;
}

function durationOf(event: RequestEvent): string {
  if (event.phase === "started" || !event.endedAt) return "";
  const ms = Date.parse(event.endedAt) - Date.parse(event.startedAt);
  return Number.isNaN(ms) ? "" : `${Math.max(0, ms)} ms`;
}

function jsonOf(value: unknown): string {
  return JSON.stringify(value, null, 2) ?? "undefined";
}

function EntryDetails({ event }: { event: RequestEvent }) {
  const headers = Object.entries(event.requestHeaders).map(([name, value]) => `${name}: ${value}`).join("\n");
  return (
    <div className={styles.details}>
      <dl className={styles.facts}>
        <dt>Mode</dt>
        <dd>{event.mode}</dd>
        <dt>Source</dt>
        <dd>{event.source === "step" ? "Guided step" : "Screen"}</dd>
        {event.requestId ? (
          <>
            <dt>X-Request-ID</dt>
            <dd className={styles.mono}>{event.requestId}</dd>
          </>
        ) : null}
      </dl>

      <h4 className={styles.subhead}>Request headers</h4>
      <pre className={styles.code}>{headers}</pre>

      <h4 className={styles.subhead}>Request body</h4>
      {event.requestBody === undefined ? (
        <p className={styles.none}>No body</p>
      ) : (
        <pre className={styles.code}>{jsonOf(event.requestBody)}</pre>
      )}

      <h4 className={styles.subhead}>Response body</h4>
      {event.phase === "started" ? (
        <p className={styles.none}>Waiting for the response</p>
      ) : event.responseBody === undefined ? (
        <p className={styles.none}>No body</p>
      ) : (
        <pre className={styles.code}>{jsonOf(event.responseBody)}</pre>
      )}
    </div>
  );
}

function EntryRow({ event }: { event: RequestEvent }) {
  const [open, setOpen] = useState(false);
  const outcome = outcomeOf(event);
  const pending = event.phase === "started";
  return (
    <li className={styles.entry}>
      <button
        type="button"
        className={styles.summary}
        aria-expanded={open}
        onClick={() => setOpen((current) => !current)}
      >
        <span className={styles.line}>
          <span className={styles.time}>{clockOf(event.startedAt)}</span>
          <span className={styles.flow}>{`UI --> ${serviceLabel(event.service)}`}</span>
          <span className={styles.source}>{event.source === "step" ? "step" : "screen"}</span>
        </span>
        <span className={styles.line}>
          <span className={styles.method}>{event.method}</span>
          <span className={styles.path}>{event.path}</span>
        </span>
        <span className={styles.line}>
          <span className={styles.status}>{pending ? "…" : (event.status ?? "—")}</span>
          <span className={styles.duration}>{durationOf(event)}</span>
          <span className={styles.pill} data-outcome={outcome.tone}>
            {outcome.label}
          </span>
        </span>
      </button>
      {open ? <EntryDetails event={event} /> : null}
    </li>
  );
}

export function DataflowPanel({ entries }: { entries: readonly RequestEvent[] }) {
  const headingId = useId();
  const listRef = useRef<HTMLOListElement>(null);

  // New entries land at the bottom, like a log. The side column is the scroll container, so the
  // newest entry is scrolled into view rather than the list's own scrollTop.
  useEffect(() => {
    const last = listRef.current?.lastElementChild as HTMLElement | null | undefined;
    last?.scrollIntoView?.({ block: "nearest" });
  }, [entries.length]);

  return (
    <section aria-labelledby={headingId} className={styles.panel}>
      <h2 id={headingId} className={styles.heading}>
        Requests
      </h2>
      <p className={styles.count}>
        {entries.length === 0
          ? "No requests yet."
          : `${entries.length} ${entries.length === 1 ? "request" : "requests"}, in the order they started.`}
      </p>
      {entries.length === 0 ? (
        <p className={styles.empty}>Pick a scenario and press Next, or open a screen, to see its API calls here.</p>
      ) : null}
      <ol aria-label="Requests" className={styles.list} ref={listRef}>
        {entries.map((event) => (
          <EntryRow key={event.id} event={event} />
        ))}
      </ol>
    </section>
  );
}
