// The collection page's handler in Vite's dev server (vite.collect.js): it sends the page its prompts and the
// drawings already saved, and saves each new drawing into the repo (store.js). It runs only under
// `npm run collect`, which serves on this machine alone.
//
//   GET  /collect/api/prompts?set=test    the prompts, from data/collect/<set>.json (python -m tengwar.collect)
//   GET  /collect/api/saved?set=test      { runes, tengwar }: each drawing saved, as { prompt, label }
//   POST /collect/api/save                a drawing, saved at the end of its file if its label is its prompt's
//   POST /collect/api/take-back           { set, network, prompt }: takes the last drawing back out

import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { mismatched } from './prompts.js';
import { NETWORKS, SETS, file, read, save, takeBack } from './store.js';

const REPO = fileURLToPath(new URL('../../', import.meta.url));
const DRAWINGS = join(REPO, 'drawings');
const PROMPTS = join(REPO, 'data', 'collect');

function send(response, status, body) {
  response.statusCode = status;
  response.setHeader('Content-Type', 'application/json');
  response.end(JSON.stringify(body));
}

async function body(request) {
  let text = '';
  for await (const chunk of request) text += chunk;
  return JSON.parse(text);
}

function prompts(set) {
  if (!SETS.includes(set)) throw new Error(`There is no set called "${set}".`);
  const path = join(PROMPTS, `${set}.json`);
  if (!existsSync(path)) {
    throw new Error(`There are no prompts for the ${set} set: run "uv run python -m tengwar.collect ${set}" in the repo.`);
  }
  return JSON.parse(readFileSync(path, 'utf8'));
}

function saved(set) {
  return Object.fromEntries(NETWORKS.map((network) => [
    network,
    read(file(DRAWINGS, set, network)).map(({ prompt, label }) => ({ prompt, label })),
  ]));
}

export function collector() {
  return {
    name: 'collect',
    apply: 'serve',
    configureServer(server) {
      server.middlewares.use('/collect/api', async (request, response) => {
        const url = new URL(request.url, 'http://localhost');
        const set = url.searchParams.get('set');
        try {
          if (request.method === 'GET' && url.pathname === '/prompts') return send(response, 200, prompts(set));
          if (request.method === 'GET' && url.pathname === '/saved') return send(response, 200, saved(set));
          if (request.method === 'POST' && url.pathname === '/save') {
            const drawing = await body(request);
            // A page opened before the prompts were made again would save under the old list's labels.
            if (mismatched(prompts(drawing.set)[drawing.network] ?? [], [drawing]).length) {
              throw new Error('This drawing\'s label isn\'t its prompt\'s: the prompts have changed. Reload the page.');
            }
            save(DRAWINGS, drawing);
            return send(response, 200, {});
          }
          if (request.method === 'POST' && url.pathname === '/take-back') {
            const { set: from, network, prompt } = await body(request);
            takeBack(DRAWINGS, from, network, prompt);
            return send(response, 200, {});
          }
          return send(response, 404, { error: `Nothing at ${request.method} ${url.pathname}.` });
        } catch (error) {
          return send(response, 400, { error: error.message });
        }
      });
    },
  };
}
