// The network's picture of the drawing, shown small in a corner of the board while step 5's network
// view isn't built: one canvas pixel per picture pixel, enlarged without smoothing, ink in the text
// colour on the page colour.

import { onThemeChange, token } from '@mark-bugden/demo-kit';
import { h } from './dom.js';
import { SIZE } from './guides.js';

/** Parses '#rrggbb' into [r, g, b]. */
const rgb = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));

export function createPreview() {
  const canvas = h('canvas', { class: 'tw-preview', width: SIZE, height: SIZE, role: 'img', 'aria-label': 'The network\'s picture' });
  const context = canvas.getContext('2d');
  const image = context.createImageData(SIZE, SIZE);
  let shown = new Float32Array(SIZE * SIZE);

  function draw() {
    const paper = rgb(token(canvas, '--color-bg'));
    const ink = rgb(token(canvas, '--color-text'));
    shown.forEach((value, i) => {
      for (let c = 0; c < 3; c++) image.data[4 * i + c] = Math.round(paper[c] + (ink[c] - paper[c]) * value);
      image.data[4 * i + 3] = 255;
    });
    context.putImageData(image, 0, 0);
  }

  const stopTheme = onThemeChange(draw);
  return {
    el: canvas,
    /** Shows a picture: SIZE × SIZE values, ink 1 and paper 0, row by row. */
    show(picture) {
      shown = picture;
      if (canvas.isConnected) draw();
    },
    destroy() {
      stopTheme();
      canvas.remove();
    },
  };
}
