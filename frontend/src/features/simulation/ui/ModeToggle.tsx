"use client";

import { useId, useState, type KeyboardEvent } from "react";
import type { ConsoleMode } from "../domain/types";
import styles from "./ModeToggle.module.css";

interface ModeFacts {
  label: string;
  complexity: "low" | "medium";
  summary: string;
  pros: readonly string[];
  cons: readonly string[];
}

export const MODE_FACTS: Record<ConsoleMode, ModeFacts> = {
  fixture: {
    label: "Fixture",
    complexity: "low",
    summary: "Named contract examples, no backend.",
    pros: ["Runs anywhere with no setup", "Same content on every run"],
    cons: ["Responses are contract examples, not real state", "No reset and no write recovery"],
  },
  live: {
    label: "Live",
    complexity: "medium",
    summary: "Real HTTP requests to the mock API.",
    pros: ["Exercises validation, state changes and X-Request-ID", "Shows what the API really returns"],
    cons: ["Needs the mock API running", "Data drifts unless it is reset"],
  },
};

interface ModeToggleProps {
  mode: ConsoleMode;
  /** Disabled while the demo data reseeds, so a switch cannot race the reset. */
  busy: boolean;
  notice?: string;
  onSelect: (mode: ConsoleMode) => void;
}

export function ModeToggle({ mode, busy, notice, onSelect }: ModeToggleProps) {
  const [open, setOpen] = useState(false);
  const explainerId = useId();

  function closeOnEscape(event: KeyboardEvent<HTMLDivElement>) {
    if (event.key === "Escape") setOpen(false);
  }

  return (
    <div className={styles.root} onKeyDown={closeOnEscape}>
      <div className={styles.row}>
        <div className={styles.toggle} role="group" aria-label="Data mode">
          {(["fixture", "live"] as const).map((option) => (
            <button
              key={option}
              type="button"
              className={styles.option}
              aria-pressed={mode === option}
              disabled={busy}
              onClick={() => onSelect(option)}
            >
              {MODE_FACTS[option].label}
            </button>
          ))}
        </div>
        <button
          type="button"
          className={styles.explainerToggle}
          aria-expanded={open}
          aria-controls={explainerId}
          onClick={() => setOpen((current) => !current)}
        >
          About the modes
        </button>
      </div>

      {notice ? (
        <p className={styles.notice} role="status">
          {notice}
        </p>
      ) : null}

      {open ? (
        <section id={explainerId} aria-label="About the modes" className={styles.explainer}>
          {(["fixture", "live"] as const).map((option) => {
            const facts = MODE_FACTS[option];
            return (
              <div key={option} className={styles.mode}>
                <p className={styles.modeName}>{facts.label}</p>
                <p className={styles.summary}>{facts.summary}</p>
                <p className={styles.complexity}>{`Complexity: ${facts.complexity}`}</p>
                <h3 className={styles.subhead}>Pros</h3>
                <ul className={styles.points}>
                  {facts.pros.map((pro) => (
                    <li key={pro}>{pro}</li>
                  ))}
                </ul>
                <h3 className={styles.subhead}>Cons</h3>
                <ul className={styles.points}>
                  {facts.cons.map((con) => (
                    <li key={con}>{con}</li>
                  ))}
                </ul>
              </div>
            );
          })}
          <p className={styles.why}>
            Why both: fixture shows each contract example renders with no backend; live shows the same flows work
            against the real API.
          </p>
        </section>
      ) : null}
    </div>
  );
}
