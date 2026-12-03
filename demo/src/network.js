// The networks' forward pass, ported from src/tengwar/forward.py, which follows the PyTorch network in
// src/tengwar/network.py step by step. No DOM access.
//
// 1. The 48×48 picture, ink 1 and paper 0 (picture.js).
// 2. 8 filters of 3×3, then ReLU: 8 maps of 46×46, max-pooled 2×2 to 23×23.
// 3. 16 filters of 3×3, each reading all 8 pooled maps, then ReLU: 16 maps of 21×21, max-pooled to
//    10×10, dropping the odd last row and column, which is 1,600 numbers in the order (map, row, column).
// 4. A layer of 64, with ReLU.
// 5. One output layer per head, each a softmax over its classes. The rune network has one head, the 68
//    shapes; the Tengwar network has the letter and one head for each mark position, "none" first.
//
// The exported files (demo/public/model/) store each weight matrix and bias as 16-bit integers, little-
// endian, in base64, with one scale: a weight is its integer × the scale (src/tengwar/export.py).

/** A layer the export stored, as { shape, values: Float32Array }. */
export function decode({ shape, scale, values }) {
  const bytes = Uint8Array.from(atob(values), (c) => c.charCodeAt(0));
  const view = new DataView(bytes.buffer);
  const out = new Float32Array(bytes.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = view.getInt16(2 * i, true) * scale;
  return { shape, values: out };
}

/** An exported network ({ script, heads, layers }), ready for `run`. */
export function network(exported) {
  const layers = Object.fromEntries(Object.entries(exported.layers).map(([name, layer]) => [name, decode(layer)]));
  return { script: exported.script, heads: exported.heads, layers };
}

/**
 * The network on one picture: SIZE × SIZE values, ink 1 and paper 0, row by row.
 *
 * Returns the two layers' feature maps after ReLU and before pooling, as the demo shows them, each
 * { count, size, values } with the maps one after another, row by row; and each head's logits, by head.
 */
export function run(net, picture) {
  const { layers } = net;
  const side = Math.round(Math.sqrt(picture.length));
  const first = relu(convolve({ count: 1, size: side, values: picture }, layers['conv1.weight'], layers['conv1.bias']));
  const second = relu(convolve(pool(first), layers['conv2.weight'], layers['conv2.bias']));
  const hidden = relu1(affine(layers['hidden.weight'], pool(second).values, layers['hidden.bias']));
  const logits = {};
  for (const head of Object.keys(net.heads)) {
    logits[head] = affine(layers[`heads.${head}.weight`], hidden, layers[`heads.${head}.bias`]);
  }
  return { maps: [first, second], hidden, logits };
}

/**
 * The softmax of one head's logits, as a Float64Array. With `allowed`, a list of class indices, the other
 * classes are left out before the softmax and get 0, as the rune network leaves out the shapes of the
 * rune system not chosen.
 */
export function softmax(logits, allowed = null) {
  const keep = allowed ?? [...logits.keys()];
  const out = new Float64Array(logits.length);
  let top = -Infinity;
  for (const i of keep) top = Math.max(top, logits[i]);
  let sum = 0;
  for (const i of keep) {
    out[i] = Math.exp(logits[i] - top);
    sum += out[i];
  }
  for (let i = 0; i < out.length; i++) out[i] /= sum;
  return out;
}

/** The index of the largest value, of those in `allowed` if given. */
export function best(values, allowed = null) {
  let found = -1;
  for (const i of allowed ?? values.keys()) if (found < 0 || values[i] > values[found]) found = i;
  return found;
}

// Valid 3×3 convolution of `input`'s maps through filters of shape [filters, channels, 3, 3].
function convolve(input, { shape: [filters, channels], values: weight }, { values: bias }) {
  const n = input.size;
  const size = n - 2;
  const area = size * size;
  const out = new Float32Array(filters * area);
  for (let f = 0; f < filters; f++) {
    const map = out.subarray(f * area, (f + 1) * area);
    map.fill(bias[f]);
    for (let c = 0; c < channels; c++) {
      const source = input.values.subarray(c * n * n, (c + 1) * n * n);
      for (let dy = 0; dy < 3; dy++) {
        for (let dx = 0; dx < 3; dx++) {
          const w = weight[((f * channels + c) * 3 + dy) * 3 + dx];
          if (w === 0) continue;
          for (let y = 0; y < size; y++) {
            const from = (y + dy) * n + dx;
            const to = y * size;
            for (let x = 0; x < size; x++) map[to + x] += w * source[from + x];
          }
        }
      }
    }
  }
  return { count: filters, size, values: out };
}

// 2×2 max pooling, dropping an odd last row and column.
function pool({ count, size, values }) {
  const half = Math.floor(size / 2);
  const out = new Float32Array(count * half * half);
  for (let m = 0; m < count; m++) {
    const source = m * size * size;
    for (let y = 0; y < half; y++) {
      for (let x = 0; x < half; x++) {
        const i = source + 2 * y * size + 2 * x;
        out[(m * half + y) * half + x] = Math.max(values[i], values[i + 1], values[i + size], values[i + size + 1]);
      }
    }
  }
  return { count, size: half, values: out };
}

// out = W x + b, for W of shape [rows, columns], stored row by row.
function affine({ shape: [rows, columns], values: w }, x, { values: bias }) {
  const out = new Float64Array(rows);
  for (let i = 0; i < rows; i++) {
    let sum = bias[i];
    const row = i * columns;
    for (let j = 0; j < columns; j++) sum += w[row + j] * x[j];
    out[i] = sum;
  }
  return out;
}

function relu(maps) {
  relu1(maps.values);
  return maps;
}

function relu1(values) {
  for (let i = 0; i < values.length; i++) if (values[i] < 0) values[i] = 0;
  return values;
}
