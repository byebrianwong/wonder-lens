/*
 * What a fair run can score in each world, so the server can turn away impossible scores.
 * `subjects` is the number of subjects in the world's field guide, and `secrets` how many more it hides.
 * `maxScore` is about twice the highest album score the scoring code allows (every subject at its best pose,
 * filling the frame, centred and facing the camera, plus every film still and every chain reaction at its
 * longest), so small tuning changes don't lock players out.
 *
 * Update both when a world's subjects change. To measure them, start a ride in the dev server and
 * run this in the console, then double the result:
 *   __dbg.game.world.subjects.reduce((t, s) => t + s.base * 1.1375 * 1.2 *
 *     Math.max(1, ...Object.values(s.poses).map((p) => p.mult)), 0)
 * then add the `bonus` of each of the world's filmStills and chainBonus() of each chain's length (Chains.ts).
 * Measured 2026-10-12: anderson 83 subjects / 161,241; amelie 32 / 54,088. Measured 2026-12-23: dream 42
 * subjects and 4 secrets / 103,429 + 7,300 for film stills + 11,700 for chains = 122,429.
 */
export const WORLD_LIMITS: Record<string, { subjects: number; secrets?: number; maxScore: number }> = {
  dream: { subjects: 42, secrets: 4, maxScore: 245_000 },
  anderson: { subjects: 83, maxScore: 325_000 },
  amelie: { subjects: 32, maxScore: 110_000 },
};
