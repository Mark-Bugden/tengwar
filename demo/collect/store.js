// Saving the collection page's drawings into the repo's drawings/ folder (plan, step 4, box 3): one file for
// each set and network, drawings/<set>/<network>.jsonl, with one drawing per line in JSON, in the order they
// were drawn. A drawing is only ever added at the end, and only the last can be taken back, so the lines
// before it are never rewritten. Node only: the collection page's dev server (server.js) uses it, and the demo
// never does.

import { appendFileSync, existsSync, mkdirSync, readFileSync, truncateSync } from 'node:fs';
import { dirname, join } from 'node:path';

/** The sets, kept apart: the test set, which is never trained on, and the fine-tuning set. */
export const SETS = ['test', 'finetune'];
export const NETWORKS = ['runes', 'tengwar'];

/** The file holding one set's drawings for one network, under `root`, the drawings/ folder. */
export function file(root, set, network) {
  if (!SETS.includes(set)) throw new Error(`There is no set called "${set}".`);
  if (!NETWORKS.includes(network)) throw new Error(`There is no network called "${network}".`);
  return join(root, set, `${network}.jsonl`);
}

/** The drawings in one file, in the order they were saved: none if it doesn't exist yet. */
export function read(path) {
  if (!existsSync(path)) return [];
  return readFileSync(path, 'utf8').split('\n').filter((line) => line.trim()).map((line) => JSON.parse(line));
}

/** Adds a drawing to the end of its file. Refuses one with no strokes, or of a prompt already drawn. */
export function save(root, drawing) {
  const path = file(root, drawing.set, drawing.network);
  if (!Number.isInteger(drawing.prompt)) throw new Error('A drawing needs the number of its prompt.');
  if (!Array.isArray(drawing.strokes) || !drawing.strokes.length) throw new Error('A drawing needs strokes.');
  if (read(path).some((saved) => saved.prompt === drawing.prompt)) {
    throw new Error(`Prompt ${drawing.prompt} is already drawn.`);
  }
  mkdirSync(dirname(path), { recursive: true });
  appendFileSync(path, `${JSON.stringify(drawing)}\n`);
}

/** Takes the last drawing out of its file, if it is of `prompt`, by cutting the file short before it. */
export function takeBack(root, set, network, prompt) {
  const path = file(root, set, network);
  const text = existsSync(path) ? readFileSync(path, 'utf8') : '';
  const end = text.trimEnd().length;
  const start = text.lastIndexOf('\n', end - 1) + 1;
  const last = text.slice(start, end);
  if (!last || JSON.parse(last).prompt !== prompt) {
    throw new Error(`The last drawing saved isn't of prompt ${prompt}.`);
  }
  truncateSync(path, Buffer.byteLength(text.slice(0, start)));
}
