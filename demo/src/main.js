// The demo's entry point. Vite bundles it with the kit and the CSS into demo.js and demo.css.
//
// For now the stage is the drawing board alone, with the guide lines of the script chosen in the rail,
// and the network's picture of the drawing in its corner (step 4 of the plan). The Glyph tab is built
// around them in step 5.

import manifest from 'virtual:manifest';
import { mount, select } from '@mark-bugden/demo-kit';
import '@mark-bugden/demo-kit/tokens.scoped.css';
import '@mark-bugden/demo-kit/frame.css';
import './demo.css';
import { createBoard } from './board.js';
import { SCRIPTS } from './guides.js';
import { picture } from './picture.js';
import { createPreview } from './preview.js';

const script = select({
  label: 'Script',
  options: Object.entries(SCRIPTS).map(([value, { label }]) => ({ label, value })),
  value: 'tengwar',
});

let board = null;
let preview = null;
let frame = 0;

/** Redraws the network's picture at the next screen refresh, once however often it's asked. */
function update() {
  frame ||= requestAnimationFrame(() => {
    frame = 0;
    preview.show(picture(board.strokes, board.network));
  });
}

mount({
  el: document.querySelector(`[data-demo="${manifest.slug}"]`),
  manifest,
  controls: { script },
  status: 'Coming soon: this demo is a stub.',
  render({ stage, values }) {
    const { network } = SCRIPTS[values.script];
    if (!board) {
      board = createBoard({ network });
      preview = createPreview();
      stage.append(board.el, preview.el);
      board.onChange(update);
    }
    board.network = network;
    update();
  },
});
