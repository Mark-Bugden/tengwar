# Demo

The interactive demo for this project. It is built with [demo-kit](https://github.com/Mark-Bugden/demo-kit), which is pinned in `package.json`.

## Run it locally

```sh
npm install
npm run dev
npm test       # the tests in test/, with Node's own test runner
```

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
| `src/demo.css` | The demo's styles. Every selector goes through `[data-demo]`. |
| `test/` | Tests of the code that doesn't need a browser. |
| `public/data/`, `public/model/` | Runtime files: the glyph outlines and the networks' weights, as JSON. |
| `public/static.webp`, `thumb.webp`, `og.jpg` | Images. For now, a placeholder drawn in code. |
