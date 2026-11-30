// Vite's setup for the collection page, collect/ (plan, step 4, box 3): `npm run collect`. It is the demo's
// own setup, vite.config.js, which stays as the kit's template has it, with the handler that saves Mark's
// drawings into the repo (collect/server.js) added to the dev server, which serves on this machine alone.
// `npm run build` reads vite.config.js and builds index.html alone, so nothing here reaches the bundle.

import { mergeConfig } from 'vite';
import { collector } from './collect/server.js';
import demo from './vite.config.js';

export default mergeConfig(demo, {
  plugins: [collector()],
  server: { open: '/collect/' },
});
