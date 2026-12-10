"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import styles from "./BottomNav.module.css";

export const NAV_ITEMS = [
  { href: "/", label: "Início" },
  { href: "/ganhos", label: "Ganhos" },
  { href: "/missoes", label: "Missões" },
  { href: "/assistente", label: "Assistente" },
  { href: "/perfil", label: "Perfil" },
] as const;

export function BottomNav() {
  const pathname = usePathname();
  return (
    <nav className={styles.nav} aria-label="Principal">
      <ul className={styles.list}>
        {NAV_ITEMS.map((item) => {
          const active = pathname === item.href;
          return (
            <li key={item.href} className={styles.item}>
              <Link
                href={item.href}
                className={styles.link}
                aria-current={active ? "page" : undefined}
                data-active={active}
              >
                {item.label}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
