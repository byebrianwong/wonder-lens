import type { Meta, StoryObj } from '@storybook/html-vite';
import { WORLDS } from '../worlds';
import { screen, VIEWPORTS } from '../stories/screen';
import { requests } from '../stories/bookFixtures';
import { loadingElement, menuElement, pauseElement, type LoadingState, type MenuState } from './Screens';

/** The home screen, the loading card and the pause menu. */
export default {
  title: 'UI/Screens',
  parameters: { chromatic: { modes: VIEWPORTS } },
} satisfies Meta;

type Story = StoryObj;
// by id, so adding a world to the list does not change which world each story shows
const world = (id: string) => WORLDS.find((w) => w.id === id)!;
const dream = world('dream'), anderson = world('anderson'), amelie = world('amelie');

const menu = (selected = dream, relax = false, books?: MenuState['books']): Story => ({
  render: () => {
    const s = screen();
    s.add(menuElement({ worlds: WORLDS, selected, relax, books })).classList.add('show');
    return s.box;
  },
});

export const Menu = menu();
export const MenuAndersonRelax = menu(anderson, true);
/** After a few rides: the photo book link counts what has been found. */
export const MenuAmelieWithBook = menu(amelie, false, {
  dream: { found: 23, total: 40, secretsFound: 2, secretsTotal: 5, stillsFound: 1, stillsTotal: 6 },
  anderson: null,
  amelie: { found: 7, total: 83, secretsFound: 1, secretsTotal: 3, stillsFound: 0, stillsTotal: 0 },
});

const loading = (state: LoadingState): Story => ({
  render: () => {
    const s = screen();
    s.add(loadingElement(state));
    return s.box;
  },
});

/** A first ride: the controls, and how to pause. */
export const LoadingDream = loading({ def: dream, relax: false });
export const LoadingAnderson = loading({ def: anderson, relax: false });
export const LoadingAmelieRelax = loading({ def: amelie, relax: true });
/** Later rides: Granny's three requests take the place of the controls. */
export const LoadingWithRequests = loading({ def: dream, relax: false, requests });
export const LoadingTouch = loading({ def: dream, relax: false, touch: true });

export const Pause: Story = {
  render: () => {
    const s = screen({ backdrop: true });
    s.add(pauseElement({ title: dream.title, hudHidden: false, mouseMode: 'lock', muted: false })).classList.add('show');
    return s.box;
  },
};

/** On a touch screen there are no keys to list and no mouse to lock. */
export const PauseTouch: Story = {
  render: () => {
    const s = screen({ backdrop: true });
    s.add(pauseElement({ title: dream.title, hudHidden: false, mouseMode: 'drag', muted: false, touch: true })).classList.add('show');
    return s.box;
  },
};
