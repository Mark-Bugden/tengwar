import assert from 'node:assert/strict';
import { mkdtempSync, readFileSync, rmSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { test } from 'node:test';

import { mismatched, next, rounded, title } from '../collect/prompts.js';
import { file, read, save, takeBack } from '../collect/store.js';

/** A fresh drawings/ folder for one test, removed afterwards. */
function folder(t) {
  const root = mkdtempSync(join(tmpdir(), 'drawings-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  return root;
}

const drawing = (prompt, network = 'runes') => ({
  set: 'test', network, prompt, label: `certh_0${prompt + 1}`, strokes: [[[0, 0], [0, 1]]],
});

test('each set and network has its own file, and only the known ones do', (t) => {
  const root = folder(t);
  assert.equal(file(root, 'test', 'runes'), join(root, 'test', 'runes.jsonl'));
  assert.equal(file(root, 'finetune', 'tengwar'), join(root, 'finetune', 'tengwar.jsonl'));
  assert.throws(() => file(root, 'training', 'runes'));
  assert.throws(() => file(root, 'test', 'cirth'));
  assert.throws(() => file(root, '../test', 'runes'));
});

test('drawings are added one line each, in order, and read back', (t) => {
  const root = folder(t);
  assert.deepEqual(read(file(root, 'test', 'runes')), []);
  save(root, drawing(0));
  save(root, drawing(1));
  save(root, drawing(0, 'tengwar'));
  const path = file(root, 'test', 'runes');
  assert.equal(readFileSync(path, 'utf8').split('\n').length, 3); // two lines, each ending in a newline
  assert.deepEqual(read(path), [drawing(0), drawing(1)]);
  assert.deepEqual(read(file(root, 'test', 'tengwar')), [drawing(0, 'tengwar')]);
});

test('a drawing with no strokes, no prompt, or of a prompt already drawn is refused', (t) => {
  const root = folder(t);
  save(root, drawing(0));
  assert.throws(() => save(root, drawing(0)), /already drawn/);
  assert.throws(() => save(root, { ...drawing(1), strokes: [] }));
  assert.throws(() => save(root, { ...drawing(1), prompt: undefined }));
  assert.throws(() => save(root, { ...drawing(1), set: 'training' }));
  assert.equal(read(file(root, 'test', 'runes')).length, 1);
});

test('only the last drawing can be taken back, leaving the lines before it as they were', (t) => {
  const root = folder(t);
  save(root, drawing(0));
  save(root, drawing(1));
  const path = file(root, 'test', 'runes');
  const before = readFileSync(path, 'utf8');
  assert.throws(() => takeBack(root, 'test', 'runes', 0), /isn't of prompt 0/);
  takeBack(root, 'test', 'runes', 1);
  assert.deepEqual(read(path), [drawing(0)]);
  assert.ok(before.startsWith(readFileSync(path, 'utf8')));
  takeBack(root, 'test', 'runes', 0);
  assert.equal(readFileSync(path, 'utf8'), '');
  assert.throws(() => takeBack(root, 'test', 'runes', 0));
  assert.throws(() => takeBack(root, 'test', 'tengwar', 0));
});

const PROMPTS = [
  { id: 0, label: 'certh_04' },
  { id: 1, label: 'certh_06' },
  { id: 2, label: 'certh_39' },
];

test('the next prompt is the first not drawn yet', () => {
  assert.equal(next(PROMPTS, []).id, 0);
  assert.equal(next(PROMPTS, [{ prompt: 0 }]).id, 1);
  assert.equal(next(PROMPTS, [{ prompt: 1 }]).id, 0);
  assert.equal(next(PROMPTS, [{ prompt: 0 }, { prompt: 1 }, { prompt: 2 }]), null);
});

test('drawings saved from another list of prompts are found', () => {
  assert.deepEqual(mismatched(PROMPTS, [{ prompt: 0, label: 'certh_04' }]), []);
  assert.deepEqual(mismatched(PROMPTS, [{ prompt: 1, label: 'certh_04' }]), [{ prompt: 1, label: 'certh_04' }]);
  assert.equal(mismatched(PROMPTS, [{ prompt: 7, label: 'certh_04' }]).length, 1);
  // A Tengwar label is the same whatever order its keys come in.
  const label = { letter: 'tinco', above: 'acute', bar_above: null, hook_above: null, bar_below: null, below: null, hook: null };
  const reordered = { hook: null, below: null, bar_below: null, hook_above: null, bar_above: null, above: 'acute', letter: 'tinco' };
  assert.deepEqual(mismatched([{ id: 0, label }], [{ prompt: 0, label: reordered }]), []);
  assert.equal(mismatched([{ id: 0, label }], [{ prompt: 0, label: { ...label, above: 'dot' } }]).length, 1);
});

test('a prompt is named in words', () => {
  assert.equal(title('certh_01'), 'certh 1');
  assert.equal(title('certh_38a'), 'certh 38a');
  assert.equal(title('rune_stan'), 'rune stan');
  const bare = { letter: 'silme_nuquerna', above: null, bar_above: null, hook_above: null, bar_below: null, below: null, hook: null };
  assert.equal(title(bare), 'silme nuquerna');
  assert.equal(title({ ...bare, letter: 'tinco', above: 'three_dots' }), 'tinco, with three dots above');
  assert.equal(title({ ...bare, letter: 'tinco', above: 'three_dots', bar_above: 'bar_above' }), 'tinco, with three dots above and bar above');
  assert.equal(title({ ...bare, letter: 'ando', below: 'two_dots_below', hook: 'hook' }), 'ando, with two dots below and s-hook');
});

test('strokes are saved to a thousandth of a board unit', () => {
  assert.deepEqual(rounded([[[0.12345, -0.98765]], [[1, 2], [1.0004, 2.0006]]]), [[[0.123, -0.988]], [[1, 2], [1, 2.001]]]);
});
