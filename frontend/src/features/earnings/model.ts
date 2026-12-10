// View model for Ganhos. Pure functions only: no React, no fetch.
import type { components } from "../../api/generated/delivery";

export type EarningsResponse = components["schemas"]["EarningsResponse"];
export type EarningEntry = components["schemas"]["EarningEntry"];
export type EarningSource = components["schemas"]["EarningSource"];
export type Period = EarningsResponse["period"];

export type FilterId = "ALL" | "DELIVERY" | "PROMO" | "REWARDS";
export type GroupId = Exclude<FilterId, "ALL">;

export const PERIODS: ReadonlyArray<{ id: Period; label: string }> = [
  { id: "DAY", label: "Dia" },
  { id: "WEEK", label: "Semana" },
  { id: "MONTH", label: "Mês" },
];

export const FILTERS: ReadonlyArray<{ id: FilterId; label: string }> = [
  { id: "ALL", label: "Todos" },
  { id: "DELIVERY", label: "Entregas" },
  { id: "PROMO", label: "Promoções" },
  { id: "REWARDS", label: "Recompensas" },
];

const FILTER_SOURCES: Record<GroupId, ReadonlyArray<EarningSource>> = {
  DELIVERY: ["DELIVERY"],
  PROMO: ["PROMO"],
  REWARDS: ["LOYALTY", "MISSION", "RANKING"],
};

export const SOURCE_LABEL: Record<EarningSource, string> = {
  DELIVERY: "Entrega",
  PROMO: "Promoção",
  LOYALTY: "Fidelidade",
  MISSION: "Missão",
  RANKING: "Ranking",
};

export function groupOf(source: EarningSource): GroupId {
  if (source === "DELIVERY") return "DELIVERY";
  if (source === "PROMO") return "PROMO";
  return "REWARDS";
}

export function filterEntries(entries: ReadonlyArray<EarningEntry>, filter: FilterId): EarningEntry[] {
  if (filter === "ALL") return [...entries];
  const allowed = FILTER_SOURCES[filter];
  return entries.filter((entry) => allowed.includes(entry.source));
}

/** Sums money values in cents so 0.1 + 0.2 stays 0.30. */
export function sumAmounts(entries: ReadonlyArray<EarningEntry>): number {
  return entries.reduce((cents, entry) => cents + Math.round(entry.amount * 100), 0) / 100;
}

export function totalsByGroup(entries: ReadonlyArray<EarningEntry>): Record<GroupId, number> {
  return {
    DELIVERY: sumAmounts(entries.filter((e) => groupOf(e.source) === "DELIVERY")),
    PROMO: sumAmounts(entries.filter((e) => groupOf(e.source) === "PROMO")),
    REWARDS: sumAmounts(entries.filter((e) => groupOf(e.source) === "REWARDS")),
  };
}

export interface DateGroup {
  date: string;
  entries: EarningEntry[];
  total: number;
}

/** Groups entries by ISO date, newest day first, keeping contract order inside a day. */
export function groupByDate(entries: ReadonlyArray<EarningEntry>): DateGroup[] {
  const byDate = new Map<string, EarningEntry[]>();
  for (const entry of entries) {
    const list = byDate.get(entry.date) ?? [];
    list.push(entry);
    byDate.set(entry.date, list);
  }
  return [...byDate.entries()]
    .sort(([a], [b]) => (a < b ? 1 : a > b ? -1 : 0))
    .map(([date, list]) => ({ date, entries: list, total: sumAmounts(list) }));
}

// ---- Dates. Contract dates are plain ISO days; treat them as UTC days so no timezone shifts them.

function parseDay(iso: string): Date {
  return new Date(`${iso}T00:00:00Z`);
}

function toDay(date: Date): string {
  return date.toISOString().slice(0, 10);
}

function addDays(iso: string, days: number): string {
  const date = parseDay(iso);
  date.setUTCDate(date.getUTCDate() + days);
  return toDay(date);
}

/** Monday of the week that holds `iso`. */
function weekStart(iso: string): string {
  const weekday = (parseDay(iso).getUTCDay() + 6) % 7; // Monday = 0
  return addDays(iso, -weekday);
}

export function todayIso(now: Date = new Date()): string {
  const local = new Date(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()));
  return toDay(local);
}

/** The day a period is measured from: the newest entry, or today when there are none. */
export function referenceDay(entries: ReadonlyArray<EarningEntry>, today: string = todayIso()): string {
  return entries.reduce((latest, entry) => (entry.date > latest ? entry.date : latest), entries[0]?.date ?? today);
}

export function isInPeriod(date: string, period: Period, reference: string): boolean {
  if (period === "DAY") return date === reference;
  if (period === "MONTH") return date.slice(0, 7) === reference.slice(0, 7);
  const start = weekStart(reference);
  return date >= start && date <= addDays(start, 6);
}

/**
 * Fixture mode answers every period with the contract's week example. When the response
 * period differs from the one asked for, keep only the entries inside the asked period so
 * the switch stays honest; a real backend answers the asked period and passes through.
 */
export function forPeriod(response: EarningsResponse, period: Period): EarningsResponse {
  if (response.period === period) return response;
  const reference = referenceDay(response.entries);
  const entries = response.entries.filter((entry) => isInPeriod(entry.date, period, reference));
  return { period, total: sumAmounts(entries), entries };
}

const dayMonth = new Intl.DateTimeFormat("pt-BR", { day: "numeric", month: "long", timeZone: "UTC" });
const dayOnly = new Intl.DateTimeFormat("pt-BR", { day: "numeric", timeZone: "UTC" });
const monthYear = new Intl.DateTimeFormat("pt-BR", { month: "long", year: "numeric", timeZone: "UTC" });
const weekdayLong = new Intl.DateTimeFormat("pt-BR", { weekday: "long", timeZone: "UTC" });

function capitalize(text: string): string {
  return text.charAt(0).toLocaleUpperCase("pt-BR") + text.slice(1);
}

/** "7 a 13 de dezembro", "Quinta-feira, 10 de dezembro", "Dezembro de 2026". */
export function periodRangeLabel(period: Period, reference: string): string {
  if (period === "DAY") return dayLabel(reference, "");
  if (period === "MONTH") return capitalize(monthYear.format(parseDay(reference)));
  const start = weekStart(reference);
  const end = addDays(start, 6);
  if (start.slice(0, 7) === end.slice(0, 7)) {
    return `${dayOnly.format(parseDay(start))} a ${dayMonth.format(parseDay(end))}`;
  }
  return `${dayMonth.format(parseDay(start))} a ${dayMonth.format(parseDay(end))}`;
}

export const PERIOD_TOTAL_LABEL: Record<Period, string> = {
  DAY: "Total do dia",
  WEEK: "Total da semana",
  MONTH: "Total do mês",
};

/** "Hoje", "Ontem", or "Segunda-feira, 7 de dezembro". */
export function dayLabel(iso: string, today: string = todayIso()): string {
  if (iso === today) return "Hoje";
  if (iso === addDays(today, -1)) return "Ontem";
  const date = parseDay(iso);
  return `${capitalize(weekdayLong.format(date))}, ${dayMonth.format(date)}`;
}
