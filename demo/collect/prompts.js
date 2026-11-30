// The collection page's bookkeeping, with no DOM access: which prompt comes next, whether the drawings saved
// still match the prompts, how a prompt is named, and a drawing's strokes as they are saved.

/** A Tengwar label's mark positions, in the order the network's heads have them. */
export const POSITIONS = ['above', 'bar_above', 'hook_above', 'bar_below', 'below', 'hook'];

/** The first prompt not yet drawn, in the order the page asks for them, or null once all are. */
export function next(prompts, saved) {
  const done = new Set(saved.map((drawing) => drawing.prompt));
  return prompts.find((prompt) => !done.has(prompt.id)) ?? null;
}

/** A label as text that is the same for the same label: a rune's class, or a Tengwar letter and its marks. */
function key(label) {
  return typeof label === 'string' ? label : JSON.stringify(['letter', ...POSITIONS].map((name) => label[name] ?? null));
}

/**
 * The saved drawings whose label isn't their prompt's: drawings saved from a different list of prompts, which
 * happens only if the prompts were made again after the code that makes them changed.
 */
export function mismatched(prompts, saved) {
  const labels = new Map(prompts.map((prompt) => [prompt.id, key(prompt.label)]));
  return saved.filter((drawing) => labels.get(drawing.prompt) !== key(drawing.label));
}

/** A class's name as words: certh_01 is "certh 1", and two_dots_below "two dots below". */
const named = (name) => name.replace(/_0*(\d)/, ' $1').replaceAll('_', ' ');

/** A mark's name, with where it goes: "three dots above", "bar below", "s-hook". */
function markName(position, mark) {
  if (mark === 'hook') return 's-hook';
  return position === 'above' ? `${named(mark)} above` : named(mark);
}

/** What a prompt asks for: "certh 1", or "tinco, with three dots above and bar above". */
export function title(label) {
  if (typeof label === 'string') return named(label);
  const marks = POSITIONS.filter((position) => label[position]).map((position) => markName(position, label[position]));
  if (!marks.length) return named(label.letter);
  return `${named(label.letter)}, with ${marks.length > 1 ? `${marks.slice(0, -1).join(', ')} and ${marks.at(-1)}` : marks[0]}`;
}

/** Strokes rounded to a thousandth of a board unit, as they are saved. */
export function rounded(strokes) {
  const round = (value) => Math.round(value * 1000) / 1000;
  return strokes.map((stroke) => stroke.map(([x, y]) => [round(x), round(y)]));
}
