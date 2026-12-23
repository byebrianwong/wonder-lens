import type { Requester, WorldDef } from '../game/types';
import { AndersonWorld } from './anderson/AndersonWorld';
import { AmelieWorld } from './amelie/AmelieWorld';
import { DreamWorld } from './dream/DreamWorld';
import amelieCover from './covers/amelie.webp';
import andersonCover from './covers/anderson.webp';
import dreamCover from './covers/dream.webp';

/**
 * Who asks for photos before each ride (WorldDef.requester). They live here, not in each world's file,
 * so the worlds can be rebuilt without touching them.
 */
const REQUESTERS: Record<string, Requester> = {
  // Granny, the Kusakabes' neighbour in My Neighbor Totoro
  dream: { name: 'Granny', greeting: "Off on the Catbus tonight? Bring me back a few pictures, dear. I'll pin them up by the stove." },
  // M. Gustave H., concierge of the Grand Budapest
  anderson: { name: 'M. Gustave', greeting: 'A camera! How marvellous. Kindly obtain the following, and do keep the lens spotless.' },
  // Raymond Dufayel, the glass man, who repaints the same Renoir every year
  amelie: { name: 'Raymond Dufayel', greeting: "Twenty years I've painted the same picture. Bring me something new to look at." },
};

/**
 * The still of each world on the home screen (WorldDef.cover): frames of the game itself, taken with
 * scripts/shoot.mjs at W=1920&H=1080 and saved as WebP at quality 80. To take them again:
 *   dream     w=dream&focus=0&u=0.0225&cam=-7,1.6,-14&look=8,4.4,-1
 *   anderson  w=anderson&z=-66&cam=0,44,-40&look=-32,54,-150
 *   amelie    w=amelie&beat=5&after=0.09&yaw=-6
 * Keep the subject right of the middle: the title and the Play button sit on the left.
 */
const COVERS: Record<string, NonNullable<WorldDef['cover']>> = {
  dream: { src: dreamCover, focus: '72%' },
  anderson: { src: andersonCover, focus: '68%' },
  amelie: { src: amelieCover, focus: '93%' },
};

export const WORLDS: WorldDef[] = [DreamWorld, AndersonWorld, AmelieWorld].map((w) => ({ requester: REQUESTERS[w.id], cover: COVERS[w.id], ...w }));
