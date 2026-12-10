import styles from "./missions.module.css";

const JUMPS = [
  { href: "#missoes", label: "Missões" },
  { href: "#badges", label: "Badges" },
  { href: "#ranking", label: "Ranking" },
];

export function CampaignHeader() {
  return (
    <header className={styles.hero}>
      <div className={styles.heroRow}>
        <h1 className={styles.heroTitle}>
          <span className={styles.thin}>Missões</span>
          <span className={styles.heavy}>da semana</span>
        </h1>
        {/* Decorative placeholder illustration; see public/illustrations. */}
        <img
          className={styles.heroArt}
          src="/illustrations/courier-flag.svg"
          alt=""
          width={168}
          height={152}
        />
      </div>
      <nav aria-label="Seções de Missões">
        <ul className={styles.jumps}>
          {JUMPS.map((jump) => (
            <li key={jump.href}>
              <a className={styles.jump} href={jump.href}>
                {jump.label}
              </a>
            </li>
          ))}
        </ul>
      </nav>
    </header>
  );
}
