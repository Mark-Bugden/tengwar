// The demo's entry point. Vite bundles it with the kit and the CSS into demo.js and demo.css.
//
// For now the stage is the drawing board alone, with the guide lines of the script chosen in the rail
// (step 4 of the plan). The Glyph tab is built around it in step 5.

import manifest from 'virtual:manifest';
import { mount, select } from '@mark-bugden/demo-kit';
import '@mark-bugden/demo-kit/tokens.scoped.css';
import '@mark-bugden/demo-kit/frame.css';
import './demo.css';
import { createBoard } from './board.js';
import { SCRIPTS } from './guides.js';

const script = select({
  label: 'Script',
  options: Object.entries(SCRIPTS).map(([value, { label }]) => ({ label, value })),
  value: 'tengwar',
});

let board = null;

mount({
  el: document.querySelector(`[data-demo="${manifest.slug}"]`),
  manifest,
  controls: { script },
  status: 'Coming soon: this demo is a stub.',
  render({ stage, values }) {
    const { network } = SCRIPTS[values.script];
    if (!board) {
      board = createBoard({ network });
      stage.append(board.el);
    }
    board.network = network;
  },
});
