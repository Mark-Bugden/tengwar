// The drawing board: a canvas showing the guide lines of the selected script's network, on which the
// visitor draws with a mouse, a finger or a pen. It records each stroke in board units (guides.js), so
// the strokes can be redrawn as the network's picture. The ink has the network's pen, scaled to the
// board, so a mark that touches its letter on the board touches it in the picture too. Drawing on it
// doesn't scroll the page. Undo takes away the last stroke, and Clear all of them.

import { onThemeChange, token } from '@mark-bugden/demo-kit';
import { h } from './dom.js';
import { createDrawing } from './drawing.js';
import { layout, lines } from './guides.js';

// Points closer than this to the last one, in CSS pixels, are left out.
const STEP = 1;
// The lines' widths, and the dashes of those that mark how far Tengwar's stems reach, in CSS pixels.
const LINE = { main: 1.5, stem: 1 };
const DASH = [6, 6];

// The buttons' icons, on a 24 × 24 grid: an arrow turning back, and a cross.
const ICONS = {
  undo: '<path d="M9 14L4 9l5-5" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>'
    + '<path d="M4 9h10a6 6 0 0 1 0 12h-3" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
  clear: '<path d="M7 7l10 10M17 7L7 17" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>',
};

/** A round button showing only an icon, with its label for screen readers and as a tooltip. */
function iconButton(label, markup) {
  const button = h('button', { type: 'button', class: 'dk-button tw-icon-button', 'aria-label': label, title: label });
  button.innerHTML = `<svg viewBox="0 0 24 24" width="20" height="20" focusable="false" aria-hidden="true">${markup}</svg>`;
  return button;
}

/**
 * Creates a board for `network`'s guide lines ('runes' or 'tengwar'). Returns { el, network, strokes,
 * onChange(listener), clear(), destroy() }. Setting `network` to the other network clears the board,
 * since a drawing on one script's lines means nothing on the other's. Listeners get { strokes, drawing }
 * whenever the strokes change, with `drawing` true while the pen is down.
 */
export function createBoard({ network }) {
  const canvas = h('canvas', { class: 'tw-board-canvas', role: 'img', 'aria-label': 'Drawing board' });
  const undo = iconButton('Undo', ICONS.undo);
  const clear = iconButton('Clear', ICONS.clear);
  const el = h('div', { class: 'tw-board' }, canvas, h('div', { class: 'tw-board-tools' }, undo, clear));
  const context = canvas.getContext('2d');
  const drawing = createDrawing();
  const listeners = new Set();
  let size = { width: 0, height: 0, ratio: 1 };
  let colors = null;
  let pointer = null; // the pointer drawing, and the canvas's place when it went down: { id, rect }
  let frame = 0;

  function readColors() {
    colors = { line: token(el, '--color-curve'), ink: token(el, '--color-text') };
  }

  function draw() {
    frame = 0;
    const { width, height, ratio } = size;
    if (!width || !height) return;
    const { pen, toPixel } = layout(network, height);

    // The lines, in the screen's own pixels, so that they stay sharp: a whole number of them wide, and
    // centred on a pixel's middle when that number is odd.
    context.setTransform(1, 0, 0, 1, 0, 0);
    context.clearRect(0, 0, canvas.width, canvas.height);
    context.strokeStyle = colors.line;
    for (const line of lines(network)) {
      const thickness = Math.max(1, Math.round((line.main ? LINE.main : LINE.stem) * ratio));
      const y = Math.round(toPixel(0, line.y)[1] * ratio) + (thickness % 2) / 2;
      context.lineWidth = thickness;
      context.setLineDash(line.main ? [] : DASH.map((length) => length * ratio));
      context.beginPath();
      context.moveTo(0, y);
      context.lineTo(canvas.width, y);
      context.stroke();
    }
    context.setLineDash([]);

    // The ink, in CSS pixels: each stroke with round ends and joins, and a dot where the pen lifted at once.
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    context.strokeStyle = colors.ink;
    context.fillStyle = colors.ink;
    context.lineWidth = pen;
    context.lineCap = 'round';
    context.lineJoin = 'round';
    for (const stroke of drawing.strokes) {
      const points = stroke.map(([x, y]) => toPixel(x, y));
      context.beginPath();
      if (points.length === 1) {
        context.arc(points[0][0], points[0][1], pen / 2, 0, 2 * Math.PI);
        context.fill();
        continue;
      }
      context.moveTo(...points[0]);
      for (const point of points.slice(1)) context.lineTo(...point);
      context.stroke();
    }
  }

  /** Draws at the next screen refresh, once however often it's asked. */
  function schedule() {
    frame ||= requestAnimationFrame(draw);
  }

  function changed() {
    undo.disabled = clear.disabled = drawing.strokes.length === 0;
    schedule();
    for (const listener of listeners) listener({ strokes: drawing.strokes, drawing: drawing.drawing });
  }

  /** The board units of a pointer event. */
  function point(event) {
    const { rect } = pointer;
    return layout(network, size.height).toBoard(event.clientX - rect.left, event.clientY - rect.top);
  }

  canvas.addEventListener('pointerdown', (event) => {
    if (pointer || (event.pointerType === 'mouse' && event.button !== 0)) return;
    event.preventDefault();
    canvas.setPointerCapture(event.pointerId);
    pointer = { id: event.pointerId, rect: canvas.getBoundingClientRect() };
    drawing.begin(point(event));
    changed();
  });
  canvas.addEventListener('pointermove', (event) => {
    if (event.pointerId !== pointer?.id) return;
    // Fast pens report several points between screen refreshes.
    const events = event.getCoalescedEvents?.();
    const minimum = STEP / layout(network, size.height).scale;
    let added = false;
    for (const each of events?.length ? events : [event]) added = drawing.extend(point(each), minimum) || added;
    if (added) changed();
  });
  const lift = (event) => {
    if (event.pointerId !== pointer?.id) return;
    pointer = null;
    drawing.end();
    changed();
  };
  canvas.addEventListener('pointerup', lift);
  canvas.addEventListener('pointercancel', lift);
  canvas.addEventListener('lostpointercapture', lift);

  undo.addEventListener('click', () => {
    drawing.undo();
    changed();
  });
  clear.addEventListener('click', () => {
    drawing.clear();
    changed();
  });

  // The canvas fills the board, and its backing store matches the screen's pixels.
  const resizer = new ResizeObserver(() => {
    const ratio = window.devicePixelRatio || 1;
    const { width, height } = canvas.getBoundingClientRect();
    size = { width, height, ratio };
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    if (!colors) readColors();
    draw();
  });
  resizer.observe(canvas);
  const stopTheme = onThemeChange(() => {
    readColors();
    draw();
  });
  undo.disabled = clear.disabled = true;

  return {
    el,
    get network() {
      return network;
    },
    set network(next) {
      if (next === network) return;
      network = next;
      pointer = null;
      drawing.clear();
      changed();
    },
    get strokes() {
      return drawing.strokes;
    },
    onChange(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    clear() {
      drawing.clear();
      changed();
    },
    destroy() {
      resizer.disconnect();
      stopTheme();
      cancelAnimationFrame(frame);
      el.remove();
    },
  };
}
