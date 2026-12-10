import { SimulatedLabel } from "../../ui/SimulatedLabel";
import { formatMonth, formatPoints, nextTierText, prizeLabel } from "./format";
import { PrizeIcon } from "./icons";
import styles from "./missions.module.css";
import type { Ranking, RankingPrize } from "./types";

const LEGEND: { prize: RankingPrize; range: string }[] = [
  { prize: "MOTORCYCLE", range: "1º e 2º" },
  { prize: "CASH_1000", range: "3º ao 10º" },
  { prize: "CASH_100", range: "11º ao 50º" },
];

export function RankingSection({ ranking }: { ranking: Ranking }) {
  const { me } = ranking;

  return (
    <>
      <p className={styles.sectionLead}>
        {ranking.city}, {formatMonth(ranking.month)}. Zera no dia 1º. <SimulatedLabel />
      </p>

      <div className={styles.standing}>
        <div className={styles.standingTop}>
          <p className={styles.position}>
            <span className={styles.visuallyHidden}>Sua posição: </span>#{me.position}
          </p>
          <dl className={styles.standingFacts}>
            <div>
              <dt>Pontos</dt>
              <dd className={styles.tabular}>{formatPoints(me.points)}</dd>
            </div>
            <div>
              <dt>Prêmio atual</dt>
              <dd className={styles.prizeValue} data-prize={me.prize}>
                <PrizeIcon prize={me.prize} size={20} />
                {prizeLabel(me.prize)}
              </dd>
            </div>
          </dl>
        </div>
        <p className={styles.nextTier}>{nextTierText(ranking)}</p>
      </div>

      <h3 className={styles.subhead}>Top 10</h3>
      <ol className={styles.topList}>
        {ranking.top.map((entry) => {
          const isMe = entry.position === me.position;
          return (
            <li key={entry.position} className={styles.topRow} data-me={isMe} data-prize={entry.prize}>
              <span className={styles.topPos}>{entry.position}</span>
              <span className={styles.topName}>
                {entry.name}
                {isMe && <span className={styles.visuallyHidden}> (você)</span>}
              </span>
              <span className={styles.topPoints}>{formatPoints(entry.points)} pts</span>
              <span className={styles.topPrize} title={prizeLabel(entry.prize)}>
                <PrizeIcon prize={entry.prize} size={20} />
                <span className={styles.visuallyHidden}>{prizeLabel(entry.prize)}</span>
              </span>
            </li>
          );
        })}
      </ol>

      <h3 className={styles.subhead}>Prêmios do mês</h3>
      <ul className={styles.legend}>
        {LEGEND.map((item) => (
          <li key={item.prize} className={styles.legendRow} data-prize={item.prize}>
            <span className={styles.legendIcon}>
              <PrizeIcon prize={item.prize} size={22} />
            </span>
            <span className={styles.legendRange}>{item.range}</span>
            <span className={styles.legendPrize}>{prizeLabel(item.prize)}</span>
          </li>
        ))}
      </ul>
      <p className={styles.footnote}>
        Pontos = entregas do mês × multiplicador do Score (1,0 · 1,2 · 1,5). Prêmios em dinheiro entram em Ganhos.
      </p>
    </>
  );
}
