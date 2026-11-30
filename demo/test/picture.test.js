import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

import { SIZE } from '../src/guides.js';
import { fitted, picture } from '../src/picture.js';

// Python's pictures of a few drawings: tests/test_pictures.py writes the fixture.
const fixture = JSON.parse(readFileSync(new URL('../../tests/fixtures/pictures.json', import.meta.url), 'utf8'));

test('the pictures are Python\'s', () => {
  assert.equal(fixture.drawings.length, 17);
  for (const { what, network, strokes, picture: encoded } of fixture.drawings) {
    const expected = [...Buffer.from(encoded, 'base64')].map((value) => value / 255);
    const got = picture(strokes, network);
    assert.equal(got.length, SIZE * SIZE);
    let worst = 0;
    let total = 0;
    got.forEach((value, i) => {
      const gap = Math.abs(value - expected[i]);
      worst = Math.max(worst, gap);
      total += gap;
    });
    // Strokes with a point every pixel or so, as the board and the training pictures have, match to a
    // few hundredths. Pillow draws a long straight line between two points a little narrower.
    const dense = strokes.every((stroke) => stroke.length === 1 || stroke.length > 20);
    assert.ok(worst <= (dense ? 0.03 : 0.15), `${what}: a pixel is ${worst.toFixed(3)} out`);
    assert.ok(total / got.length <= 0.003, `${what}: pixels are ${(total / got.length).toFixed(4)} out on average`);
  }
});

test('an empty board is a blank picture', () => {
  assert.ok(picture([], 'runes').every((value) => value === 0));
});

test('the picture is centred across on the drawing, whatever its place on the board', () => {
  const stem = (x) => [[[x, 0], [x, 1]]];
  assert.deepEqual(picture(stem(0.2), 'runes'), picture(stem(3.7), 'runes'));
});

const close = (a, b) => a.length === b.length && a.every((value, i) => Math.abs(value - b[i]) < 1e-9);

test('a rune at least six tenths of its height is fitted between the lines', () => {
  const fit = fitted([[[0.2, 0.1], [0.2, 0.8]], [[0.2, 0.8], [0.5, 0.6]]], 'runes');
  assert.ok(close(fit.flat(2), [0.2 / 0.7, 0, 0.2 / 0.7, 1, 0.2 / 0.7, 1, 0.5 / 0.7, 0.5 / 0.7]));
  assert.ok(close(fitted([[[0, -0.1], [0, 1.1]]], 'runes').flat(2), [0, 0, 0, 1]));
});

test('a shorter rune and a Tengwar letter stay where they were drawn', () => {
  const stroke = [[[0.3, 0.2], [0.5, 0.75]]]; // 0.55 of the rune's height, just under six tenths
  assert.deepEqual(fitted(stroke, 'runes'), stroke);
  const letter = [[[0, 0.1], [0, 0.8]]];
  assert.deepEqual(fitted(letter, 'tengwar'), letter);
});

test('a drawing too short to be fitted keeps its height on the lines', () => {
  // A rune's stem from the foot line to the top line, and a stroke half as tall, sit in different
  // rows: the picture doesn't stretch a stroke that short to fill it.
  const rows = (strokes) => {
    const image = picture(strokes, 'runes');
    const inked = [];
    for (let row = 0; row < SIZE; row++) if (image.slice(row * SIZE, (row + 1) * SIZE).some((v) => v > 0.5)) inked.push(row);
    return [inked[0], inked.at(-1)];
  };
  const [top, bottom] = rows([[[0, 0], [0, 1]]]);
  const [halfTop, halfBottom] = rows([[[0, 0], [0, 0.5]]]);
  assert.equal(halfBottom, bottom);
  assert.ok(halfTop - top > 15, `${top} and ${halfTop}`);
  // The top line is 0.15 of the rune's height below the picture's top: 48 × 0.15 / 1.3, about 5.5 rows.
  assert.ok(Math.abs(top - 5.5) <= 1.5, `${top}`);
});
