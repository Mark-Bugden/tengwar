// The stub: the kit's frame around a still image, until the Glyph tab is built (step 5 of the plan).

import manifest from 'virtual:manifest';
import { mount } from '@mark-bugden/demo-kit';
import '@mark-bugden/demo-kit/tokens.scoped.css';
import '@mark-bugden/demo-kit/frame.css';
import './demo.css';

// static.webp sits beside demo.js in the bundle; `npm run dev` serves it from the page's folder.
const base = import.meta.env.DEV ? document.baseURI : import.meta.url;

const frame = mount({
  el: document.querySelector(`[data-demo="${manifest.slug}"]`),
  manifest,
  status: 'Coming soon: this demo is a stub.',
});

const still = document.createElement('img');
Object.assign(still, {
  src: new URL('static.webp', base).href,
  alt: 'Placeholder image: an Anglo-Saxon rune drawn on a dark board, and the same drawing as a 48 × 48 pixel grid.',
  width: 1200,
  height: 675,
});
frame.stage.append(still);
