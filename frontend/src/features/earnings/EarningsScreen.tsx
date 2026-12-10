"use client";

import { useId, useState } from "react";
import { Button } from "../../ui/Button";
import { Card } from "../../ui/Card";
import { SimulatedLabel } from "../../ui/SimulatedLabel";
import { formatBRL } from "../../ui/formatMoney";
import styles from "./EarningsScreen.module.css";
import {
  FILTERS,
  PERIODS,
  PERIOD_TOTAL_LABEL,
  SOURCE_LABEL,
  dayLabel,
  filterEntries,
  groupByDate,
  periodRangeLabel,
  referenceDay,
  sumAmounts,
  totalsByGroup,
  type EarningEntry,
  type FilterId,
  type GroupId,
  type Period,
} from "./model";
import { useEarnings } from "./useEarnings";

const SPLIT: ReadonlyArray<{ id: GroupId; label: string }> = [
  { id: "DELIVERY", label: "Entregas" },
  { id: "PROMO", label: "Promoções" },
  { id: "REWARDS", label: "Recompensas" },
];

const EMPTY_COPY: Record<FilterId, string> = {
  ALL: "Nenhum ganho neste período ainda. Bora pro corre!",
  DELIVERY: "Nenhuma entrega paga neste período.",
  PROMO: "Nenhuma promoção paga neste período.",
  REWARDS: "Nenhuma recompensa neste período. Fidelidade, missões e ranking aparecem aqui.",
};

export function EarningsScreen() {
  const [period, setPeriod] = useState<Period>("WEEK");
  const [filter, setFilter] = useState<FilterId>("ALL");
  const { data, loading, failed, retry } = useEarnings(period);
  const name = useId();

  const entries = data?.entries ?? [];
  const reference = referenceDay(entries);
  const split = totalsByGroup(entries);
  const visible = filterEntries(entries, filter);
  const groups = groupByDate(visible);

  return (
    <div className={styles.root}>
      <h1>Ganhos</h1>

      <fieldset className={styles.segmented}>
        <legend className={styles.srOnly}>Período</legend>
        {PERIODS.map((option) => (
          <label key={option.id} className={styles.segment}>
            <input
              type="radio"
              name={`${name}-period`}
              value={option.id}
              checked={period === option.id}
              onChange={() => setPeriod(option.id)}
            />
            <span>{option.label}</span>
          </label>
        ))}
      </fieldset>

      {failed ? (
        <Card className={styles.problem}>
          <p className={styles.problemTitle}>Não deu pra carregar seus ganhos.</p>
          <p className={styles.problemText}>Confira sua conexão e tente de novo.</p>
          <Button variant="outline" onClick={retry}>
            Tentar de novo
          </Button>
        </Card>
      ) : (
        <Card className={styles.summary}>
          <div aria-busy={loading} aria-live="polite">
            <div className={styles.captionRow}>
              <p className={styles.caption}>
                <span className={styles.captionStrong}>{PERIOD_TOTAL_LABEL[period]}</span>
                {data ? <span className={styles.range}>{periodRangeLabel(period, reference)}</span> : null}
              </p>
              <SimulatedLabel />
            </div>
            <p className={styles.total} data-loading={loading && !data}>
              {data ? (
                <span className={styles.money} data-tone="money">
                  {formatBRL(data.total)}
                </span>
              ) : (
                <span className={styles.placeholder}>R$ --,--</span>
              )}
            </p>
          </div>
          {data && data.total > 0 ? <SplitBar split={split} total={sumAmounts(entries)} /> : null}
          <dl className={styles.split}>
            {SPLIT.map((group) => (
              <div key={group.id} className={styles.splitItem}>
                <dt>
                  <span className={styles.splitDot} data-group={group.id} aria-hidden="true" />
                  {group.label}
                </dt>
                <dd>{data ? <span className={styles.money}>{formatBRL(split[group.id])}</span> : "--"}</dd>
              </div>
            ))}
          </dl>
        </Card>
      )}

      <fieldset className={styles.chips}>
        <legend className={styles.srOnly}>Filtrar por origem</legend>
        {FILTERS.map((option) => (
          <label key={option.id} className={styles.chip}>
            <input
              type="radio"
              name={`${name}-filter`}
              value={option.id}
              checked={filter === option.id}
              onChange={() => setFilter(option.id)}
            />
            <span>{option.label}</span>
          </label>
        ))}
      </fieldset>

      <section className={styles.ledger} aria-label="Lançamentos" data-loading={loading}>
        {data && groups.length === 0 ? <p className={styles.empty}>{EMPTY_COPY[filter]}</p> : null}
        {groups.map((group) => (
          <Card key={group.date} className={styles.day}>
            <div className={styles.dayHead}>
              <h2 className={styles.dayTitle}>{dayLabel(group.date)}</h2>
              <span className={styles.dayTotal}>{formatBRL(group.total)}</span>
            </div>
            <ul className={styles.rows}>
              {group.entries.map((entry) => (
                <EntryRow key={entry.id} entry={entry} />
              ))}
            </ul>
          </Card>
        ))}
      </section>
    </div>
  );
}

function EntryRow({ entry }: { entry: EarningEntry }) {
  return (
    <li className={styles.row} data-testid="earning-entry" data-source={entry.source}>
      <div className={styles.rowMain}>
        <p className={styles.rowLabel}>{entry.label}</p>
        <span className={styles.tag} data-source={entry.source}>
          <span className={styles.tagDot} aria-hidden="true" />
          {SOURCE_LABEL[entry.source]}
        </span>
      </div>
      <span className={styles.money} data-tone="money" data-size="row">
        {formatBRL(entry.amount)}
      </span>
    </li>
  );
}

function SplitBar({ split, total }: { split: Record<GroupId, number>; total: number }) {
  const parts = SPLIT.filter((group) => split[group.id] > 0);
  const description = parts
    .map((group) => `${group.label} ${Math.round((split[group.id] / total) * 100)}%`)
    .join(", ");
  return (
    <div className={styles.bar} role="img" aria-label={`Divisão do total: ${description}`}>
      {parts.map((group) => (
        <span
          key={group.id}
          className={styles.barPart}
          data-group={group.id}
          style={{ flexGrow: split[group.id] }}
        />
      ))}
    </div>
  );
}
