import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { test } from 'node:test';

import { best, decode, network, run, softmax } from '../src/network.js';
import { picture } from '../src/picture.js';

const read = (path) => JSON.parse(readFileSync(new URL(path, import.meta.url), 'utf8'));
// Python's pictures of a few drawings, and what PyTorch makes of them with the demo's networks:
// tests/test_pictures.py and tests/test_forward.py write the fixtures.
const pictures = read('../../tests/fixtures/pictures.json').drawings;
const expected = read('../../tests/fixtures/forward.json');
const nets = { runes: network(read('../public/model/runes.json')), tengwar: network(read('../public/model/tengwar.json')) };

const pictureOf = (what) => {
  const { picture } = pictures.find((row) => row.what === what);
  return Float32Array.from(Buffer.from(picture, 'base64'), (value) => value / 255);
};
const floats = (text) => {
  const bytes = Buffer.from(text, 'base64');
  return new Float32Array(bytes.buffer, bytes.byteOffset, bytes.length / 4);
};
const largestGap = (got, want) => Math.max(...Array.from(want, (value, i) => Math.abs(got[i] - value)));

test('the forward pass gives PyTorch\'s logits', () => {
  assert.equal(expected.pictures.length, 17);
  for (const { what, network: script, logits } of expected.pictures) {
    const got = run(nets[script], pictureOf(what)).logits;
    assert.deepEqual(Object.keys(got), Object.keys(logits), what);
    for (const [head, values] of Object.entries(logits)) {
      assert.equal(got[head].length, values.length);
      // PyTorch works in 32-bit floats: the gaps are a few millionths.
      const gap = largestGap(got[head], values);
      assert.ok(gap < 1e-4, `${what}, ${head}: largest gap ${gap}`);
    }
  }
});

test('the feature maps are PyTorch\'s', () => {
  for (const [script, { what, first, second }] of Object.entries(expected.maps)) {
    const { maps } = run(nets[script], pictureOf(what));
    assert.deepEqual(maps.map(({ count, size }) => [count, size]), [[8, 46], [16, 21]]);
    assert.ok(largestGap(maps[0].values, floats(first)) < 1e-4, `${script}: first layer`);
    assert.ok(largestGap(maps[1].values, floats(second)) < 1e-4, `${script}: second layer`);
  }
});

test('from its own pictures of Mark\'s test drawings, the demo reads them as PyTorch does', () => {
  for (const [script, answers] of Object.entries(expected.drawings)) {
    const rows = readFileSync(new URL(`../../drawings/test/${script}.jsonl`, import.meta.url), 'utf8')
      .split('\n').filter(Boolean).map((line) => JSON.parse(line));
    const differ = Object.fromEntries(Object.keys(answers).map((head) => [head, 0]));
    rows.forEach(({ strokes }, i) => {
      const { logits } = run(nets[script], picture(strokes, script));
      for (const head of Object.keys(answers)) if (best(logits[head]) !== answers[head][i]) differ[head]++;
    });
    for (const [head, count] of Object.entries(differ)) {
      assert.equal(answers[head].length, rows.length);
      // The demo's pictures are Python's to within 0.02 a pixel, which could tip a near tie, though none
      // does now.
      assert.ok(count <= rows.length / 100, `${script}, ${head}: ${count} of ${rows.length} read differently`);
    }
  }
});

test('the networks have the heads the class lists give, and read their glyphs', () => {
  assert.deepEqual(Object.keys(nets.runes.heads), ['shape']);
  assert.equal(nets.runes.heads.shape.length, 68);
  assert.deepEqual(Object.keys(nets.tengwar.heads), ['letter', 'above', 'bar_above', 'bar_below', 'below', 'hook']);
  const read = (script, what, head) => nets[script].heads[head][best(run(nets[script], pictureOf(what)).logits[head])];
  assert.equal(read('runes', 'certh 1, varied', 'shape'), 'certh_01');
  assert.equal(read('runes', 'rune k, varied', 'shape'), 'rune_k');
  assert.equal(read('tengwar', 'tinco with three dots above', 'letter'), 'tinco');
  assert.equal(read('tengwar', 'tinco with three dots above', 'above'), 'three_dots');
  assert.equal(read('tengwar', 'tinco with three dots above', 'bar_below'), 'none');
});

test('the weights decode from 16-bit integers, little-endian, times the scale', () => {
  const values = Buffer.from(Int16Array.of(1, -2, 32767, -32767).buffer).toString('base64');
  const decoded = decode({ shape: [2, 2], scale: 0.5, values });
  assert.deepEqual(decoded.shape, [2, 2]);
  assert.deepEqual([...decoded.values], [0.5, -1, 16383.5, -16383.5]);
});

test('the softmax adds up to 1, and gives the classes left out nothing', () => {
  const logits = Float64Array.of(2, 0, 5, -1);
  const all = softmax(logits);
  assert.ok(Math.abs(all.reduce((a, b) => a + b) - 1) < 1e-12);
  assert.equal(best(all), 2);
  const some = softmax(logits, [0, 1, 3]);
  assert.equal(some[2], 0);
  assert.ok(Math.abs(some.reduce((a, b) => a + b) - 1) < 1e-12);
  assert.ok(Math.abs(some[0] / some[1] - Math.exp(2)) < 1e-9);
  assert.equal(best(logits, [0, 1, 3]), 0);
  // Large logits don't overflow.
  assert.deepEqual([...softmax(Float64Array.of(1000, 1000))], [0.5, 0.5]);
});

test('a guess takes a few milliseconds', () => {
  const picture = pictureOf('tinco with three dots above');
  run(nets.tengwar, picture);
  const count = 50;
  const start = performance.now();
  for (let i = 0; i < count; i++) run(nets.tengwar, picture);
  const each = (performance.now() - start) / count;
  // Far within the 17 ms between screen refreshes, even on a slow machine running the tests.
  assert.ok(each < 15, `${each.toFixed(1)} ms a guess`);
});
