// The collection page (plan, step 4, box 3), on which Mark draws the hand-drawn set. It shows which glyph to
// draw next, with a model of it in the rail, beside the board visitors draw on, with the same guide lines and
// pen. Each drawing is saved into the repo's drawings/ folder through the dev server (server.js), which runs
// only under `npm run collect`. `npm run build` builds index.html alone, so none of this reaches the bundle.
//
// The model is beside the board, not under it, so that drawings aren't traced. And the page never shows what
// the networks read a drawing as: a test drawing redrawn until it is read right would make the score too high.

import manifest from 'virtual:manifest';
import { mount, select, token } from '@mark-bugden/demo-kit';
import '@mark-bugden/demo-kit/tokens.scoped.css';
import '@mark-bugden/demo-kit/frame.css';
import '../src/demo.css';
import './collect.css';
import { createBoard } from '../src/board.js';
import { h } from '../src/dom.js';
import { layout, lines } from '../src/guides.js';
import { picture } from '../src/picture.js';
import { createPreview } from '../src/preview.js';
import { mismatched, next, rounded, title } from './prompts.js';

// The set being drawn: the test set, until the fine-tuning set's prompts are made after step 4's box 5.
const SET = new URLSearchParams(location.search).get('set') ?? 'test';
const NETWORKS = { runes: 'Runes', tengwar: 'Tengwar' };
const DASH = [4, 4];

/** An item in the rail that isn't a control: mount() places its element, and it has no value. */
const panel = (el) => ({ el, value: null, onChange: () => () => {} });

const glyphs = select({
  label: 'Glyphs',
  options: Object.entries(NETWORKS).map(([value, label]) => ({ label, value })),
  value: 'runes',
});
const heading = h('p', { class: 'tw-prompt-title' });
const model = h('canvas', { class: 'tw-model', role: 'img', 'aria-label': 'The model to draw' });
const note = h('p', { class: 'tw-prompt-note' });
const saveButton = h('button', { type: 'button', class: 'dk-button dk-button-primary' }, 'Save and next');
const takeBackButton = h('button', { type: 'button', class: 'dk-button' }, 'Take back the last');

let prompts = null; // { runes, tengwar }: each network's prompts, from data/collect/<set>.json
const saved = { runes: [], tengwar: [] }; // the drawings already saved, as { prompt, label }
let current = null; // the prompt being drawn
let busy = false; // while a drawing is being saved or taken back
let stopped = false; // when the drawings saved don't match the prompts
const pointers = new Set(); // what the drawing is drawn with: 'mouse', 'pen' or 'touch'
let board = null;
let preview = null;
let refresh = 0;

/** Asks the dev server: a GET, or a POST of `body`. */
async function api(path, body) {
  const options = body === undefined ? {} : {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  };
  const response = await fetch(`/collect/api/${path}`, options);
  const result = await response.json();
  if (!response.ok) throw new Error(result.error);
  return result;
}

/** Draws the model: the guide lines, and the prompt's strokes, centred across, with the board's pen. */
function drawModel() {
  const { width, height } = model.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  model.width = Math.round(width * ratio);
  model.height = Math.round(height * ratio);
  if (!width || !height || !board) return;
  const context = model.getContext('2d');
  const { pen, toPixel } = layout(board.network, height);
  const at = (x, y) => [toPixel(x, y)[0] + width / 2, toPixel(x, y)[1]];
  context.setTransform(ratio, 0, 0, ratio, 0, 0);
  context.strokeStyle = token(model, '--color-curve');
  context.lineWidth = 1;
  for (const line of lines(board.network)) {
    const y = at(0, line.y)[1];
    context.setLineDash(line.main ? [] : DASH);
    context.beginPath();
    context.moveTo(0, y);
    context.lineTo(width, y);
    context.stroke();
  }
  context.setLineDash([]);
  if (!current) return;
  context.strokeStyle = context.fillStyle = token(model, '--color-text');
  context.lineWidth = pen;
  context.lineCap = 'round';
  context.lineJoin = 'round';
  for (const stroke of current.strokes) {
    const points = stroke.map(([x, y]) => at(x, y));
    context.beginPath();
    if (points.length === 1) {
      context.arc(...points[0], pen / 2, 0, 2 * Math.PI);
      context.fill();
      continue;
    }
    context.moveTo(...points[0]);
    for (const point of points.slice(1)) context.lineTo(...point);
    context.stroke();
  }
}

function updateButtons() {
  saveButton.disabled = busy || !current || !board.strokes.length;
  takeBackButton.disabled = busy || stopped || !saved[board.network].length;
}

/** Shows the next prompt for the network chosen, with its model and how many are drawn. */
function show() {
  const network = board.network;
  const list = prompts?.[network] ?? [];
  current = prompts && !stopped ? next(list, saved[network]) : null;
  heading.textContent = current ? title(current.label) : prompts && !stopped ? 'All drawn.' : '';
  const source = current && (typeof current.model === 'string' ? current.model : current.model.letter);
  note.textContent = prompts ? `${saved[network].length} of ${list.length} drawn${source ? `. Model: ${source}` : ''}` : '';
  updateButtons();
  drawModel();
}

async function saveDrawing() {
  if (saveButton.disabled) return;
  const network = board.network;
  const { width, height } = board.el.querySelector('canvas').getBoundingClientRect();
  const drawing = {
    set: SET,
    network,
    prompt: current.id,
    label: current.label,
    model: current.model,
    strokes: rounded(board.strokes),
    pointer: [...pointers],
    board: [Math.round(width), Math.round(height)],
    drawn: new Date().toISOString(),
  };
  busy = true;
  updateButtons();
  try {
    await api('save', drawing);
    saved[network].push({ prompt: drawing.prompt, label: drawing.label });
    board.clear();
    frame.status(`Saved ${title(drawing.label)}.`);
  } catch (error) {
    frame.status(`Not saved: ${error.message}`);
  } finally {
    busy = false;
    show();
  }
}

async function takeBackDrawing() {
  const network = board.network;
  const last = saved[network].at(-1);
  if (!last || !window.confirm(`Take back the last ${NETWORKS[network]} drawing, ${title(last.label)}?`)) return;
  busy = true;
  updateButtons();
  try {
    await api('take-back', { set: SET, network, prompt: last.prompt });
    saved[network].pop();
    board.clear();
    frame.status(`Took back ${title(last.label)}. Draw it again.`);
  } catch (error) {
    frame.status(`Not taken back: ${error.message}`);
  } finally {
    busy = false;
    show();
  }
}

async function load() {
  try {
    const [made, done] = await Promise.all([api(`prompts?set=${SET}`), api(`saved?set=${SET}`)]);
    Object.assign(saved, done);
    const wrong = Object.keys(NETWORKS).flatMap((network) => mismatched(made[network], done[network]));
    stopped = wrong.length > 0;
    prompts = made;
    frame.status(stopped
      ? `Saving is off: ${wrong.length} drawings saved don't match these prompts, which have changed since.`
      : `Drawing the ${SET} set. Enter saves.`);
  } catch (error) {
    frame.status(error.message);
  }
  show();
}

/** Redraws the network's picture at the next screen refresh, as the demo does. */
function update() {
  refresh ||= requestAnimationFrame(() => {
    refresh = 0;
    preview.show(picture(board.strokes, board.network));
  });
}

saveButton.addEventListener('click', saveDrawing);
takeBackButton.addEventListener('click', takeBackDrawing);
document.addEventListener('keydown', (event) => {
  if (event.key !== 'Enter' || event.target.closest?.('button, select, input, a')) return;
  event.preventDefault();
  saveDrawing();
});

const frame = mount({
  el: document.querySelector(`[data-demo="${manifest.slug}"]`),
  manifest,
  title: 'Collection mode',
  tagline: `The ${SET} set`,
  links: {},
  controls: {
    glyphs,
    prompt: panel(h('div', { class: 'dk-control tw-prompt' },
      h('span', { class: 'dk-control-label' }, 'Draw'), heading, model, note)),
    actions: panel(h('div', { class: 'dk-control tw-actions' }, saveButton, takeBackButton)),
  },
  status: 'Loading the prompts…',
  render({ stage }) {
    if (!board) {
      board = createBoard({ network: glyphs.value });
      preview = createPreview();
      stage.append(board.el, preview.el);
      board.onChange(({ strokes }) => {
        if (!strokes.length) pointers.clear();
        updateButtons();
        update();
      });
      board.el.querySelector('canvas').addEventListener('pointerdown', (event) => {
        if (event.pointerType !== 'mouse' || event.button === 0) pointers.add(event.pointerType);
      });
      load();
    }
    board.network = glyphs.value;
    show();
    update();
  },
});
