"use client";

import type { ReactNode } from "react";
import { useSimulation } from "../useSimulation";
import { DataflowPanel } from "./DataflowPanel";
import { ModeToggle } from "./ModeToggle";
import { ScenarioPanel } from "./ScenarioPanel";
import styles from "./ConsoleShell.module.css";

/**
 * Three columns side by side: scenario controls, the phone frame (children), and the request
 * dataflow panel. The phone mounts only when the ready gate is open, so no screen request
 * can run before the live demo data is reseeded.
 */
export function ConsoleShell({ children }: { children: ReactNode }) {
  const sim = useSimulation();
  const resetting = sim.gate === "resetting";

  return (
    <div className={styles.shell}>
      <div className={styles.side}>
        <ModeToggle mode={sim.mode} busy={resetting} notice={sim.notice} onSelect={(mode) => void sim.selectMode(mode)} />
        <ScenarioPanel
          scenarios={sim.scenarios}
          runner={sim.runner}
          gate={sim.gate}
          onSelect={(id) => void sim.selectScenario(id)}
          onNext={() => void sim.next()}
          onClear={sim.clearScenario}
          onReset={() => void sim.reset()}
        />
      </div>

      <div className={styles.stage}>
        {sim.gate === "ready" ? (
          children
        ) : sim.gate === "failed" ? (
          <p className={styles.gate} role="alert">
            {sim.gateError}
          </p>
        ) : (
          <p className={styles.gate} role="status">
            Resetting demo data
          </p>
        )}
      </div>

      <div className={styles.side}>
        <DataflowPanel entries={sim.entries} />
      </div>
    </div>
  );
}
