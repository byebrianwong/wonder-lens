import './style.css';
import { Renderer } from './engine/Renderer';
import { Input } from './engine/Input';
import { AudioEngine } from './engine/Audio';
import { Game } from './game/Game';
import { WORLDS } from './worlds';
import { loadingElement, menuElement, updateMenu } from './game/Screens';
import { bookProgress, clearBook, loadBook } from './game/PhotoBook';
import { currentRequests } from './game/Requests';
import { BookView } from './game/BookView';
import { openPanel } from './game/Board';
import type { WorldDef } from './game/types';

const canvas = document.getElementById('view') as HTMLCanvasElement;
const ui = document.getElementById('ui') as HTMLElement;
const renderer = new Renderer(canvas);
const input = new Input(canvas);
const audio = new AudioEngine();
audio.setMuted(startMuted());
const savedMouse = localStorage.getItem('ride.mouse');
if (savedMouse === 'drag' || savedMouse === 'lock') input.mode = savedMouse;
if (input.isTouch) input.mode = 'drag';

/**
 * Start muted when an agent is driving the page, so test runs stay quiet on the computer.
 * The Claude app's built-in browser has "Claude/<version>" in its user agent; other automated
 * browsers set navigator.webdriver. ?sound=1 turns sound on anyway, ?sound=0 forces it off.
 */
function startMuted(): boolean {
  const sound = new URLSearchParams(location.search).get('sound');
  if (sound === '1') return false;
  if (sound === '0') return true;
  return / Claude\//.test(navigator.userAgent) || navigator.webdriver === true;
}

let game: Game | null = null;
let selected: WorldDef = WORLDS[0];
let relax = false;

async function showMenu() {
  // each world's photo book, for the selected world's count
  const loadProgress = async () => {
    const books = await Promise.all(WORLDS.map((w) => loadBook(w.id)));
    return Object.fromEntries(books.map((b) => [b.world, b.catalog ? bookProgress(b) : null]));
  };
  let books = await loadProgress();
  const state = () => ({ worlds: WORLDS, selected, relax, books });
  ui.innerHTML = '';
  const menu = menuElement(state());
  ui.appendChild(menu);
  requestAnimationFrame(() => menu.classList.add('show'));
  const onClick = (q: string, fn: (b: HTMLElement) => void) => menu.querySelectorAll<HTMLElement>(q).forEach((b) => b.addEventListener('click', () => {
    audio.start(); audio.uiClick();
    fn(b);
  }));
  onClick('.world-pick', (b) => {
    selected = WORLDS.find((w) => w.id === b.dataset.id) ?? WORLDS[0];
    updateMenu(menu, state());
  });
  onClick('.mode', (b) => {
    relax = b.dataset.mode === 'relax';
    updateMenu(menu, state());
  });
  onClick('.book-open', async () => {
    const def = selected;
    const view: BookView = new BookView(ui, { worldTitle: def.title, accent: def.accent, book: await loadBook(def.id) }, {
      // read the books again, so the count follows a cleared book
      onClose: async () => { view.destroy(); books = await loadProgress(); updateMenu(menu, state()); },
      onClear: async () => { await clearBook(def.id); return loadBook(def.id); },
    });
  });
  onClick('.lb-open', () => openPanel(ui, WORLDS, selected));
  onClick('.start', () => startRide(selected));
}

async function startRide(def: WorldDef) {
  const requests = currentRequests(await loadBook(def.id));
  ui.innerHTML = '';
  const loading = loadingElement({ def, relax, touch: input.isTouch, requests });
  ui.appendChild(loading);
  requestAnimationFrame(() => requestAnimationFrame(async () => {
    const lowDetail = navigator.hardwareConcurrency ? navigator.hardwareConcurrency <= 4 : false;
    game = new Game({
      renderer, input, audio, def, relax, lowDetail, ui,
      onExit: () => { game = null; showMenu(); },
      onAgain: () => { game?.destroy(); game = null; startRide(def); },
    });
    await game.start();
    loading.classList.add('done');
    setTimeout(() => loading.remove(), 900);
  }));
}

showMenu();
// keyboard shortcut for muting anywhere
window.addEventListener('keydown', (e) => { if (e.code === 'KeyM') audio.setMuted(!audio.muted); });
