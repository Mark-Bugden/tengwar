import assert from 'node:assert/strict';
import { test } from 'node:test';

import { PEN, SCRIPTS, frame, layout, lines } from '../src/guides.js';

const close = (actual, expected, message) => assert.ok(Math.abs(actual - expected) < 1e-9, `${message}: ${actual} is not ${expected}`);

test('Tengwar has four lines and the rune systems share two', () => {
  assert.deepEqual(lines('tengwar').map((line) => [line.name, line.y, line.main]), [
    ['descender', -0.75, false],
    ['base', 0, true],
    ['body', 1, true],
    ['ascender', 1.75, false],
  ]);
  assert.deepEqual(lines('runes').map((line) => [line.name, line.y, line.main]), [['base', 0, true], ['top', 1, true]]);
  assert.equal(SCRIPTS.tengwar.network, 'tengwar');
  assert.equal(SCRIPTS.cirth.network, 'runes');
  assert.equal(SCRIPTS.hobbit.network, 'runes');
});

test('every line is on the board, inside the frame', () => {
  for (const network of ['runes', 'tengwar']) {
    const { bottom, top } = frame(network);
    for (const line of lines(network)) assert.ok(line.y > bottom && line.y < top, `${network} ${line.name}`);
  }
});

test('the board shows the frame from top to bottom', () => {
  for (const network of ['runes', 'tengwar']) {
    const { bottom, top } = frame(network);
    const { toPixel, toBoard, scale } = layout(network, 400);
    close(toPixel(0, top)[1], 0, `${network} top`);
    close(toPixel(0, bottom)[1], 400, `${network} bottom`);
    close(scale, 400 / (top - bottom), `${network} scale`);
    const [x, y] = toBoard(...toPixel(0.37, 0.61));
    close(x, 0.37, 'x round trip');
    close(y, 0.61, 'y round trip');
  }
  // The baseline of a Tengwar board 290 pixels tall is 195 pixels down, and the body's top 100 above it.
  const { toPixel } = layout('tengwar', 290);
  close(toPixel(0, 0)[1], 195, 'baseline');
  close(toPixel(0, 1)[1], 95, 'body');
});

test('the ink is as wide on the board as the pen is in the picture', () => {
  close(PEN, 2.5 / 48, 'pen');
  close(layout('tengwar', 480).pen, 25, 'Tengwar');
  close(layout('runes', 480).pen, 25, 'runes');
});
