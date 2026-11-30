// The board's guide lines, and where the board's units fall on the screen. No DOM access.
//
// guide_lines.json is a copy of the repo's reference/guide_lines.json, which the glyph generator places
// its glyphs on; a test keeps the two the same. Heights are in units of the letter body's height
// (Tengwar) or the rune's height (runes), with y up from the baseline. The board shows the strip of
// the board the network's picture shows, the frame, from top to bottom, so nothing can be drawn
// above or below what the network sees.

import GUIDES from './guide_lines.json' with { type: 'json' };

/** The scripts the selector offers, and the network, and so the guide lines, each uses. */
export const SCRIPTS = {
  tengwar: { label: 'Tengwar', network: 'tengwar' },
  cirth: { label: 'Cirth', network: 'runes' },
  hobbit: { label: 'Anglo-Saxon runes', network: 'runes' },
};

/** The network's picture is SIZE × SIZE pixels. */
export const SIZE = GUIDES.size;

/** The least height, in rune heights, of a rune the network's picture fits between the lines. */
export const FIT_FROM = GUIDES.runes.fit_from;

/** The pen's width, as a share of the picture's height. */
export const PEN = GUIDES.pen / GUIDES.size;

/**
 * A network's guide lines, bottom to top: { name, y, main }. The main lines are the foot and top of a
 * rune, or the baseline and the top of the letter body; Tengwar's other two mark how far stems reach.
 */
export function lines(network) {
  return Object.entries(GUIDES[network].lines)
    .map(([name, y]) => ({ name, y, main: y >= 0 && y <= 1 }))
    .sort((a, b) => a.y - b.y);
}

/** The strip of the board the network's picture shows, as { bottom, top }: all of the board's height. */
export function frame(network) {
  return GUIDES[network].frame;
}

/**
 * Where the board's units fall on a board `height` pixels tall: `scale`, the pixels in one unit;
 * `pen`, the pen's width in pixels; and `toBoard(px, py)` and `toPixel(x, y)`, which convert a point
 * between pixels, from the board's top left, and board units, x from its left edge.
 */
export function layout(network, height) {
  const { bottom, top } = frame(network);
  const scale = height / (top - bottom);
  return {
    scale,
    pen: PEN * height,
    toBoard: (px, py) => [px / scale, top - py / scale],
    toPixel: (x, y) => [x * scale, (top - y) * scale],
  };
}
