// A drawing as the board records it: a list of strokes, each a list of [x, y] points in board units
// (see guides.js), in the order they were drawn. No DOM access.

export function createDrawing() {
  const strokes = [];
  let current = null; // the stroke being drawn, until the pen lifts

  return {
    /** The strokes so far, including the one being drawn. */
    get strokes() {
      return strokes;
    },
    /** Whether a stroke is being drawn. */
    get drawing() {
      return current !== null;
    },
    /** Starts a stroke at `point`. A stroke the pen lifts from at once is a dot. */
    begin(point) {
      current = [point];
      strokes.push(current);
    },
    /** Adds `point` to the stroke, unless it is within `minimum` of the last one. Returns whether it did. */
    extend(point, minimum = 0) {
      if (!current) return false;
      const [x, y] = current.at(-1);
      if (Math.hypot(point[0] - x, point[1] - y) < minimum) return false;
      current.push(point);
      return true;
    },
    /** Ends the stroke: the pen has lifted. */
    end() {
      current = null;
    },
    /** Takes away the last stroke. */
    undo() {
      current = null;
      strokes.pop();
    },
    clear() {
      current = null;
      strokes.length = 0;
    },
  };
}
