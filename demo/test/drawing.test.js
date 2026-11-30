import assert from 'node:assert/strict';
import { test } from 'node:test';

import { createDrawing } from '../src/drawing.js';

test('a stroke runs from where the pen goes down to where it lifts', () => {
  const drawing = createDrawing();
  drawing.begin([0, 0]);
  assert.ok(drawing.drawing);
  assert.ok(drawing.extend([0, 0.5]));
  assert.ok(drawing.extend([0, 1]));
  drawing.end();
  assert.ok(!drawing.drawing);
  assert.deepEqual(drawing.strokes, [[[0, 0], [0, 0.5], [0, 1]]]);
  // Moving with the pen up draws nothing.
  assert.ok(!drawing.extend([1, 1]));
  assert.equal(drawing.strokes.length, 1);
});

test('a tap is a dot', () => {
  const drawing = createDrawing();
  drawing.begin([0.4, 1.3]);
  drawing.end();
  assert.deepEqual(drawing.strokes, [[[0.4, 1.3]]]);
});

test('points too close to the last are left out', () => {
  const drawing = createDrawing();
  drawing.begin([0, 0]);
  assert.ok(!drawing.extend([0.003, 0.004], 0.01));
  assert.ok(drawing.extend([0.006, 0.008], 0.01));
  assert.deepEqual(drawing.strokes[0], [[0, 0], [0.006, 0.008]]);
});

test('undo takes away the last stroke, and clear all of them', () => {
  const drawing = createDrawing();
  for (const x of [0, 1, 2]) {
    drawing.begin([x, 0]);
    drawing.extend([x, 1]);
    drawing.end();
  }
  drawing.undo();
  assert.deepEqual(drawing.strokes.map((stroke) => stroke[0][0]), [0, 1]);
  // Undo while drawing takes away the stroke being drawn, and the pen draws no more of it.
  drawing.begin([5, 0]);
  drawing.undo();
  assert.ok(!drawing.extend([5, 1]));
  assert.deepEqual(drawing.strokes.map((stroke) => stroke[0][0]), [0, 1]);
  drawing.clear();
  assert.deepEqual(drawing.strokes, []);
  drawing.undo();
  assert.deepEqual(drawing.strokes, []);
});
