// The picture a network reads: a drawing redrawn as SIZE × SIZE greyscale pixels, ink 1 and paper 0,
// as the glyph generator draws its training pictures (src/tengwar/render.py). No DOM access.
//
// The picture shows the strip of the board between the frame's bottom and top, so a drawing's size and
// height come from the guide lines, and it is centred across on the drawing. A rune is first sized by its
// ink, as src/tengwar/preprocess.py explains: one at least `fit_from` of the rune's height is stretched or
// shrunk, keeping its shape, so that it reaches from the foot line to the top line. The pen is even, with
// round ends and joins. render.py draws at eight times the size and shrinks, so here each pixel's ink is
// the share of an 8 × 8 grid of fine points in it that the pen covers.
//
// It copies two habits of Pillow, which render.py draws with: each point is moved to a whole fine point,
// and the round spot drawn at each point is half a fine point wider, all round, than the line between
// points. The training pictures' strokes, like the board's, have a point every half pixel or less, so
// their lines are as wide as those spots: 2.6 pixels, not quite the 2.5 of the guide lines file. Drawn
// this way, such strokes give Python's picture to within 0.02 in every pixel.

import { FIT_FROM, PEN, SIZE, frame } from './guides.js';

const FINE = 8; // points across each pixel

/**
 * The strokes as the picture shows them: a rune at least FIT_FROM of the rune's height fitted between
 * the lines, and anything else as it was drawn.
 */
export function fitted(strokes, network) {
  if (network !== 'runes') return strokes;
  const ys = strokes.flatMap((stroke) => stroke.map(([, y]) => y));
  if (!ys.length) return strokes;
  const low = Math.min(...ys);
  const height = Math.max(...ys) - low;
  if (height < FIT_FROM) return strokes;
  const scale = 1 / height;
  return strokes.map((stroke) => stroke.map(([x, y]) => [x * scale, (y - low) * scale]));
}

/**
 * The network's picture of a drawing on the board: `strokes`, each a list of [x, y] points in board
 * units, on `network`'s lines. A Float32Array of SIZE × SIZE values, ink 1 and paper 0, row by row from
 * the top. An empty board is blank.
 */
export function picture(strokes, network) {
  return draw(fitted(strokes, network), network);
}

/** The strokes drawn as they are, as render.draw draws them. */
function draw(strokes, network) {
  const out = new Float32Array(SIZE * SIZE);
  let left = Infinity;
  let right = -Infinity;
  for (const stroke of strokes) {
    for (const [x] of stroke) {
      left = Math.min(left, x);
      right = Math.max(right, x);
    }
  }
  if (left > right) return out;

  const { bottom, top } = frame(network);
  const scale = (SIZE / (top - bottom)) * FINE; // fine points per board unit
  const shift = (SIZE / 2) * FINE - ((left + right) / 2) * scale;
  const line = (PEN * SIZE * FINE) / 2; // the line's half-width, in fine points
  const spot = line + 0.5; // the round spot's radius at each point
  const span = SIZE * FINE;
  const covered = new Uint8Array(span * span);

  // Marks the fine points within `radius` of the segment from (ax, ay) to (bx, by), in fine points. As
  // in Pillow, the point (i, j) is the middle of the fine pixel i, j.
  function capsule(ax, ay, bx, by, radius) {
    const dx = bx - ax;
    const dy = by - ay;
    const length2 = dx * dx + dy * dy;
    const i0 = Math.max(0, Math.ceil(Math.min(ax, bx) - radius));
    const i1 = Math.min(span - 1, Math.floor(Math.max(ax, bx) + radius));
    const j0 = Math.max(0, Math.ceil(Math.min(ay, by) - radius));
    const j1 = Math.min(span - 1, Math.floor(Math.max(ay, by) + radius));
    const r2 = radius * radius;
    for (let j = j0; j <= j1; j++) {
      for (let i = i0; i <= i1; i++) {
        let t = length2 ? ((i - ax) * dx + (j - ay) * dy) / length2 : 0;
        t = t < 0 ? 0 : t > 1 ? 1 : t;
        const ex = ax + t * dx - i;
        const ey = ay + t * dy - j;
        if (ex * ex + ey * ey <= r2) covered[j * span + i] = 1;
      }
    }
  }

  for (const stroke of strokes) {
    const points = stroke.map(([x, y]) => [Math.trunc(shift + x * scale), Math.trunc((top - y) * scale)]);
    for (const [x, y] of points) capsule(x, y, x, y, spot);
    for (let n = 1; n < points.length; n++) capsule(...points[n - 1], ...points[n], line);
  }

  for (let j = 0; j < span; j++) {
    const row = Math.floor(j / FINE) * SIZE;
    for (let i = 0; i < span; i++) if (covered[j * span + i]) out[row + Math.floor(i / FINE)] += 1;
  }
  for (let n = 0; n < out.length; n++) out[n] /= FINE * FINE;
  return out;
}
