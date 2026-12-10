import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api } from "../../api/client";
import { EarningsScreen } from "./EarningsScreen";
import { filterEntries, forPeriod, groupByDate, periodRangeLabel, type EarningsResponse } from "./model";

const REWARD_SOURCES = ["LOYALTY", "MISSION", "RANKING"];

async function fixtureWeek(): Promise<EarningsResponse> {
  return api.getEarnings({ period: "WEEK" });
}

function listedEntries() {
  return screen.queryAllByTestId("earning-entry");
}

afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
});

describe("earnings model", () => {
  it("rewards filter keeps only LOYALTY, MISSION and RANKING from a fixture week", async () => {
    const week = await fixtureWeek();
    const rewards = filterEntries(week.entries, "REWARDS");
    expect(rewards.length).toBe(3);
    expect(rewards.map((e) => e.source).sort()).toEqual([...REWARD_SOURCES].sort());
  });

  it("delivery and promo filters map to one source each", async () => {
    const week = await fixtureWeek();
    expect(filterEntries(week.entries, "DELIVERY").every((e) => e.source === "DELIVERY")).toBe(true);
    expect(filterEntries(week.entries, "PROMO").map((e) => e.source)).toEqual(["PROMO"]);
    expect(filterEntries(week.entries, "ALL")).toHaveLength(week.entries.length);
  });

  it("groups entries by date, newest day first, with day totals", async () => {
    const groups = groupByDate((await fixtureWeek()).entries);
    expect(groups.map((g) => g.date)).toEqual(["2026-12-10", "2026-12-09", "2026-12-08", "2026-12-07"]);
    expect(groups[0].total).toBe(62.3);
  });

  it("narrows a week answer to the asked day when the source ignores the period", async () => {
    const day = forPeriod(await fixtureWeek(), "DAY");
    expect(day.period).toBe("DAY");
    expect(day.entries.map((e) => e.date)).toEqual(["2026-12-10", "2026-12-10"]);
    expect(day.total).toBe(62.3);
  });

  it("labels the week and month ranges in pt-BR", () => {
    expect(periodRangeLabel("WEEK", "2026-12-10")).toBe("7 a 13 de dezembro");
    expect(periodRangeLabel("MONTH", "2026-12-10")).toBe("Dezembro de 2026");
  });
});

describe("Ganhos screen", () => {
  it("Recompensas lists only reward entries, each labeled with its origin", async () => {
    render(<EarningsScreen />);
    await waitFor(() => expect(listedEntries().length).toBe(7));

    fireEvent.click(screen.getByLabelText("Recompensas"));

    const rows = listedEntries();
    expect(rows).toHaveLength(3);
    expect(rows.map((row) => row.dataset.source).sort()).toEqual([...REWARD_SOURCES].sort());
    const origins = rows.map((row) => within(row).getByText(/^(Fidelidade|Missão|Ranking)$/).textContent);
    expect(origins.sort()).toEqual(["Fidelidade", "Missão", "Ranking"]);
  });

  it("shows the week total in pt-BR money", async () => {
    render(<EarningsScreen />);
    await screen.findByText("R$ 110,80");
  });

  it("selecting Mês reloads the total and entries for the month", async () => {
    const spy = vi.spyOn(api, "getEarnings");
    render(<EarningsScreen />);
    await waitFor(() => expect(spy).toHaveBeenCalledWith({ period: "WEEK" }));

    await act(async () => {
      fireEvent.click(screen.getByLabelText("Mês"));
    });

    await waitFor(() => expect(spy).toHaveBeenLastCalledWith({ period: "MONTH" }));
    await screen.findByText("Total do mês");
    expect(screen.getByText(/Dezembro de 2026/)).toBeTruthy();
  });

  it("reads a ranking prize of 1000 as R$ 1.000,00", async () => {
    vi.spyOn(api, "getEarnings").mockResolvedValue({
      period: "WEEK",
      total: 1000,
      entries: [{ id: "earn-x", date: "2026-12-10", source: "RANKING", label: "Prêmio ranking São Paulo", amount: 1000 }],
    });
    render(<EarningsScreen />);
    const row = await screen.findByTestId("earning-entry");
    expect(within(row).getByText("R$ 1.000,00")).toBeTruthy();
  });

  it("offers a retry when earnings fail to load", async () => {
    const spy = vi.spyOn(api, "getEarnings").mockRejectedValueOnce(new Error("offline"));
    render(<EarningsScreen />);
    const retry = await screen.findByRole("button", { name: "Tentar de novo" });
    await act(async () => {
      fireEvent.click(retry);
    });
    await screen.findByText("R$ 110,80");
    expect(spy).toHaveBeenCalledTimes(2);
  });
});
