import type { Requester, WorldDef } from './types';
import type { BookProgress } from './PhotoBook';
import type { PhotoRequest } from './Requests';

/*
 * Markup for the full-screen menus. Each function takes plain data and returns an element.
 * The caller attaches it and wires up the buttons, so Storybook can draw these screens without a game running.
 */

export interface MenuState {
  worlds: WorldDef[];
  selected: WorldDef;
  relax: boolean;
  /** how full each world's photo book is, by world id; null when the world has never been built here */
  books?: Record<string, BookProgress | null>;
}

/** A request with whether it has been done this ride. */
export type RequestStatus = PhotoRequest & { done?: boolean };

/**
 * A world character's three photo requests: who asks, their greeting and the list, ticked when done.
 * Used on the loading card and in the album.
 */
export function requestsHtml(requester: Requester | undefined, items: RequestStatus[]): string {
  return `<section class="requests">
      <div class="requests-who"><span class="requests-kicker">Photo requests from</span><span class="requests-name">${requester?.name ?? 'the guide'}</span></div>
      ${requester ? `<p class="requests-greeting">“${requester.greeting}”</p>` : ''}
      <ol class="request-list">${items.map((r) => `<li class="request ${r.done ? 'done' : ''}" data-kind="${r.kind}"><span class="tick"></span><span class="request-text"><b>${r.title}</b> <span>${r.detail}</span></span></li>`).join('')}</ol>
    </section>`;
}

const bookLabel = (p: BookProgress | null | undefined) => {
  if (!p) return 'Photo book';
  const secrets = p.secretsFound ? ` +${p.secretsFound}` : '';
  return `Photo book <i>${p.found}/${p.total}${secrets}</i>`;
};

const MODE_NOTES = {
  snap: '24 shots, scored at the end.',
  relax: 'Unlimited film, no score, a clear view.',
};

/**
 * The home screen: the selected world fills the window, with its title and the Play button over it and the
 * other worlds in a row below. It is laid out to fit one window, so Play is always on screen.
 * Call updateMenu to show another world, ride mode or photo book count.
 */
export function menuElement(state: MenuState): HTMLElement {
  const { worlds } = state;
  const menu = document.createElement('div');
  menu.className = 'menu';
  menu.innerHTML = `
    <div class="menu-bg">${worlds.map((w) => (w.cover ? `<img data-id="${w.id}" src="${w.cover.src}" style="object-position:${w.cover.focus} 50%" alt="">` : '')).join('')}</div>
    <div class="menu-inner">
      <header class="menu-head">
        <div>
          <h1>Wonder <em>Lens</em></h1>
          <p>A photo ride through worlds worth watching</p>
        </div>
        <nav class="menu-links">
          <button class="menu-link book-open"></button>
          <button class="menu-link lb-open">Leaderboards</button>
        </nav>
      </header>
      <section class="menu-world" aria-live="polite">
        <div class="menu-from"></div>
        <h2 class="menu-title"></h2>
        <p class="menu-blurb"></p>
      </section>
      <div class="menu-play">
        <button class="btn start">Play</button>
        <div class="modes" role="group" aria-label="Ride mode">
          <button class="mode" data-mode="snap">Snap ride</button>
          <button class="mode" data-mode="relax">Relax ride</button>
        </div>
        <p class="mode-note"></p>
      </div>
      <div class="worlds" role="group" aria-label="Choose a world">
        ${worlds.map((w) => `
          <button class="world-pick" data-id="${w.id}" style="--accent:${w.accent};--accent2:${w.accent2}">
            ${w.cover ? `<img src="${w.cover.src}" style="object-position:${w.cover.focus} 50%" alt="">` : ''}
            <span>${w.title}</span>
          </button>`).join('')}
      </div>
      <p class="fine">A fan-made tribute, not affiliated with any studio.</p>
    </div>`;
  updateMenu(menu, state);
  return menu;
}

/** Show the selected world, the ride mode and the photo book counts on a menu made by menuElement. */
export function updateMenu(menu: HTMLElement, { selected, relax, books }: MenuState) {
  const $ = (q: string) => menu.querySelector<HTMLElement>(q)!;
  menu.style.setProperty('--accent', selected.accent);
  menu.querySelectorAll<HTMLElement>('.menu-bg img').forEach((i) => i.classList.toggle('on', i.dataset.id === selected.id));
  menu.querySelectorAll<HTMLElement>('.world-pick').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.id === selected.id)));
  $('.book-open').innerHTML = bookLabel(books?.[selected.id]);
  const mode = relax ? 'relax' : 'snap';
  menu.querySelectorAll<HTMLElement>('.mode').forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.mode === mode)));
  $('.mode-note').textContent = MODE_NOTES[mode];
  $('.start').setAttribute('aria-label', `Play ${selected.title}`);
  if ($('.menu-title').textContent === selected.title) return;
  $('.menu-from').textContent = selected.subtitle;
  $('.menu-title').textContent = selected.title;
  $('.menu-blurb').textContent = selected.blurb;
  // restart the fade, so the eye goes to the new title and the Play button under it
  const text = $('.menu-world');
  text.classList.remove('swap');
  void text.offsetWidth;
  text.classList.add('swap');
}

/** The controls a rider needs first. Pausing has its own line (pauseHint). */
const controlsHtml = (def: WorldDef, touch: boolean) => (touch
  ? '<span>Drag to look</span><span>Tap the shutter for a photo</span><span>Pinch to zoom</span>'
  : `<span><kbd>Mouse</kbd> look</span><span><kbd>Click</kbd> photo</span><span><kbd>Wheel</kbd> zoom</span><span><kbd>E</kbd> throw ${def.itemName}</span><span><kbd>Q</kbd> call with ${def.callName}</span>`);

const pauseHint = (touch: boolean) => (touch
  ? 'Tap <span class="pause-icon" role="img" aria-label="Pause"></span> in the corner to pause.'
  : 'Press <kbd>Esc</kbd> at any time to pause.');

export interface LoadingState {
  def: WorldDef;
  relax: boolean;
  touch?: boolean;
  /** the photo requests for this ride; empty on a first ride, which shows the controls instead */
  requests?: PhotoRequest[];
}

/** The card shown while a world is being built: what to photograph or how to play, and how to pause. */
export function loadingElement({ def, relax, touch = false, requests = [] }: LoadingState): HTMLElement {
  const loading = document.createElement('div');
  loading.className = 'loading';
  loading.style.setProperty('--accent', def.accent);
  const brief = !relax && requests.length
    ? requestsHtml(def.requester, requests)
    : `<div class="loading-controls">${controlsHtml(def, touch)}${relax && !touch ? '<span><kbd>H</kbd> show the camera</span>' : ''}</div>`;
  loading.innerHTML = `<div class="loading-box"><div class="loading-sub">${def.subtitle}</div><div class="loading-title">${def.title}</div><div class="loading-bar"><i></i></div>${brief}<div class="loading-hint">${pauseHint(touch)}</div></div>`;
  return loading;
}

export interface PauseState {
  title: string;
  hudHidden: boolean;
  mouseMode: 'lock' | 'drag';
  muted: boolean;
  /** a touch screen: no keys to list, and no mouse to lock */
  touch?: boolean;
}

/** The pause menu shown over the ride. */
export function pauseElement({ title, hudHidden, mouseMode, muted, touch = false }: PauseState): HTMLElement {
  const p = document.createElement('div');
  p.className = 'pause';
  p.innerHTML = `
      <div class="pause-box">
        <h2>Paused</h2>
        <p class="pause-sub">${title}</p>
        <button class="btn primary" data-act="resume">Resume ride${touch ? '' : ' <kbd>Esc</kbd>'}</button>
        <button class="btn" data-act="relax">${hudHidden ? 'Show camera HUD' : 'Relax: hide HUD'}</button>
        ${touch ? '' : `<button class="btn" data-act="mouse">Mouse: ${mouseMode === 'lock' ? 'locked (click to look)' : 'drag to look'}</button>`}
        <button class="btn" data-act="mute">${muted ? 'Unmute' : 'Mute'} sound</button>
        <button class="btn" data-act="finish">Finish ride now</button>
        <button class="btn ghost" data-act="exit">Back to worlds</button>
        ${touch ? '' : `<div class="pause-help">
          <span><kbd>Click</kbd>/<kbd>Space</kbd> photo</span><span><kbd>E</kbd> throw</span><span><kbd>Q</kbd> call</span>
          <span><kbd>Wheel</kbd>/<kbd>Z</kbd> zoom</span><span><kbd>Shift</kbd> fast</span><span><kbd>Ctrl</kbd> slow</span><span><kbd>H</kbd> HUD</span>
        </div>`}
      </div>`;
  return p;
}
