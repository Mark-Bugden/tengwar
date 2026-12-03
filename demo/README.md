# Demo

The interactive demo for this project. It is built with [demo-kit](https://github.com/Mark-Bugden/demo-kit), which is pinned in `package.json`.

## Run it locally

```sh
npm install
npm run dev       # the demo
npm run collect   # the collection page for Mark's drawings (see below)
npm test          # the tests in test/, with Node's own test runner
```

## The collection page

`npm run collect` serves `collect/` on this machine alone, for drawing the hand-drawn set. The repo's README says how to make its prompts first. It reads `vite.config.js`, which stays as the kit's template has it, through `vite.collect.js`, which adds the handler that saves each drawing. `npm run build` builds `index.html` alone, so the collection page never reaches the bundle. Changing it still counts as a change to the demo, so its PR bumps `version`.

## Build and check the bundle

```sh
npm run build
npx demo-kit validate dist/
npx vite preview            # serves dist/ at http://localhost:4173
```

To release a change, bump `version` in `package.json` in its PR (CI fails if the demo changed and that version is already released). When the PR merges, the Demo workflow builds the bundle, sets the manifest's `built` to that day, releases it as `v<version>` with `dist/` zipped as `demo-<slug>.zip`, and starts the site's build, which puts it live. For the bundle contract and the kit's API, see the [demo-kit README](https://github.com/Mark-Bugden/demo-kit#readme).

The files to edit:

| File | What to change |
| --- | --- |
| `public/manifest.json` | The demo's metadata. |
| `src/main.js` | Controls and the `mount()` call. For now the stage is the drawing board, with the script chosen in the rail. |
| `src/board.js` | The drawing board: the guide lines, and the visitor's strokes, drawn with the network's pen. |
| `src/guides.js`, `src/guide_lines.json` | Where the guide lines fall on the board. The JSON is a copy of `reference/guide_lines.json`, which a Python test keeps the same. |
| `src/drawing.js` | The strokes, as the board records them, in the guide lines' units. |
| `src/picture.js` | The network's picture of a drawing, as `src/tengwar/preprocess.py` makes it. |
| `src/network.js` | The networks' forward pass, ported from `src/tengwar/forward.py`: the feature maps and each head's outputs. |
| `src/demo.css` | The demo's styles. Every selector goes through `[data-demo]`. |
| `test/` | Tests of the code that doesn't need a browser. |
| `collect/`, `vite.collect.js` | The collection page, which saves Mark's drawings into the repo's `drawings/` folder: the page (`page.js`), the dev server's handler that saves them (`server.js`, `store.js`), and Vite's setup for it, which adds the handler to `vite.config.js`'s. |
| `public/data/`, `public/model/` | Runtime files: the glyph outlines and the networks' weights, as JSON. `uv run python -m tengwar.export` copies the networks into `public/model/` from the repo's `data/model/`, where training writes them; then write the forward-pass fixture again with `uv run python tests/test_forward.py`. |
| `public/static.webp`, `thumb.webp`, `og.jpg` | Images. For now, a placeholder drawn in code. |
