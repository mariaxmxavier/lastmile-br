import { api } from "../../api/client";
import { currentMonth } from "./format";
import type { Badge, Loaded, Mission, Ranking } from "./types";

export interface MissionsScreenData {
  missions: Loaded<Mission[]>;
  badges: Loaded<Badge[]>;
  ranking: Loaded<Ranking>;
}

type LoaderApi = Pick<typeof api, "getMe" | "listMissions" | "listBadges" | "getRanking">;

function settle<T, R>(result: PromiseSettledResult<T>, pick: (value: T) => R): Loaded<R> {
  return result.status === "fulfilled" ? { ok: true, data: pick(result.value) } : { ok: false };
}

/** Loads every section independently so one failing contract does not blank the screen. */
export async function loadMissionsScreen(client: LoaderApi = api, now: Date = new Date()): Promise<MissionsScreenData> {
  const rankingPromise = client
    .getMe()
    .then((me) => client.getRanking({ city: me.city, month: currentMonth(now) }));

  const [missions, badges, ranking] = await Promise.allSettled([
    client.listMissions(),
    client.listBadges(),
    rankingPromise,
  ]);

  return {
    missions: settle(missions, (v) => v.missions),
    badges: settle(badges, (v) => v.badges),
    ranking: settle(ranking, (v) => v),
  };
}
