import { connection } from "next/server";
import { loadMissionsScreen } from "../../features/missions/load";
import { MissionsScreen } from "../../features/missions/MissionsScreen";

export default async function MissoesPage() {
  // The ranking is per calendar month: resolve "now" per request, not at build time.
  await connection();
  const data = await loadMissionsScreen();
  return <MissionsScreen data={data} />;
}
