# Tengwar Reader: project plan

Nov 29, 2026 · @Mark

## Summary

One browser demo that recognises hand-drawn Tengwar and both kinds of Tolkien's runes, and shows each predicted glyph with its English equivalent. It has two tabs, like [Judging the Journey](https://mark-bugden.com/projects/soudai/), and follows the format of the existing projects on [mark-bugden.com](https://mark-bugden.com/).

**Working title:** Reading the Runes.

|  | Glyph tab | Word tab |
| --- | --- | --- |
| Visitor draws | One glyph | A whole word |
| Output | The predicted glyph and its English equivalent | The same under each glyph, then the whole word in English letters |
| Also shows | The network's feature maps for the drawing | A box round each glyph it found |

Both tabs share the script selector, the drawing board, the networks and the reading tables.

| Script | Appears in | Selector options |
| --- | --- | --- |
| Tengwar | The Lord of the Rings | Quenya, Sindarin or English mode |
| Cirth | The Lord of the Rings | Erebor values |
| Anglo-Saxon runes | The Hobbit | None needed |

## Decisions so far

Settled with Mark on 29 November 2026, after checking this plan against the site, demo-kit and Judging the Journey.

| Decision | Detail |
| --- | --- |
| Training data | Synthetic, generated from fonts and stroke definitions with augmentation. Mark draws a small hand-drawn set for fine-tuning and testing. |
| Tengwar marks | All the marks the three modes use, not only the five vowel tehtar: also doubled vowel marks, a bar above for a nasal, and marks below. Step 1 fixed them at 16 marks in 6 positions, leaving out two rare marks (see below). Mark removed the hook above on 2026-12-03, leaving 15 marks in 5 positions (step 4). |
| Tengwar letters | 45: the 24 primary letters, 12 additional ones and 2 carriers, and the two letters Tolkien's English samples use for "the" and "of" (anto and ampa with a stem that runs both up and down). "of the" and "and" are read as a letter and a mark (step 1). Mark added five more letters that the Tecendil Tengwar Handbook uses in English: osse, and extended tinco, parma, quesse and ungwe. Halla stays out (2026-11-30, step 3). |
| Cirth | Every certh with an Erebor value, 62 in all, read with Erebor values only. Daeron or Moria values can be added later as tables, with no change to the network (step 1). |
| Guide lines | The drawing board shows grey guide lines, like a school exercise book: four for Tengwar (the baseline, the top of the letter body, and lines for stems above and below), and two for runes. Each drawing's size and height are taken from the lines, not from its own ink, so a short stroke and a long one stay different (2026-11-29). Tengwar stems run three quarters of the letter body's height above and below it, the medium of three spacings, as the largest letter body that still fits every font's glyphs in the 48×48 picture (2026-11-29, step 2). The lines are in `reference/guide_lines.json`. |
| Stroke definitions | Traced from Constructium, which has every certh, Tengwar letter and mark in fairly even lines, with cirth 55a and 56a from Alco Sans and the four runes with no certh twin from Noto Sans Runic. The calligraphic fonts reach the training pictures through pen matching (2026-11-29, step 2). |
| Fonts | Downloaded, not committed: `uv run python -m tengwar.fonts` fetches each from a fixed address and checks its SHA-256 hash. The traced strokes are committed (2026-11-29, step 2). |
| Pen | Every picture, in training and in the demo, is redrawn with one even pen 2.5 pixels wide, of the picture's 48, rather than a pen of varying width, since the demo always redraws a drawing at one width (2026-11-29, step 2). It's in `reference/guide_lines.json`. |
| Stroke variation | Each training picture's strokes are varied at random: lengths, angles, curves, and gaps and overshoots wherever two lines meet, keeping every glyph on the guide lines and never mirroring one. The curls vary in how far they curl and which way they lean. Mark chose the medium amount (2026-11-29, step 2), then the high amount, with straight lines that may bend into gentle curves (2026-12-03, step 4). Above medium, only the shapes vary more: gaps and overshoots, and how far a glyph misses its lines, stay at their medium size. |
| Tengwar marks in training | Placed on their letters in code, where Constructium, Alco Sans and Alcarin Tengwar place them, and where the Tecendil Tengwar Handbook's examples place them on upright silme and esse and inside lambe. The s-hook goes only on the 26 letters with a bow and on the short carrier (Mark, 2026-11-29, step 2). |
| Licence of the traced strokes | Treated as made from the fonts: `strokes/` keeps the fonts' copyright lines and the SIL Open Font License, not the MIT License, as step 1 decided for glyph outlines (2026-11-29, step 2). |
| When the guess updates | Live while the pen moves on the Glyph tab; when the pen lifts on the Word tab. |
| Language | The demo and write-up are in English only, as for every project on the site. |
| Sizing runes | A rune at least 0.45 of the rune's height is fitted between the lines by its ink, keeping its shape, before the network sees it. A shorter drawing, such as certh 55a or 56a, stays as drawn (Mark, 2026-11-30, step 4). The threshold was 0.6 until Mark lowered it on 2026-12-03, when 8 of his test runes drawn just short of it were left unfitted (step 4, box 5). It is `fit_from` in `reference/guide_lines.json`. |
| Tengwar off the lines | Tengwar keep their place on the lines. The Tengwar network trains on letters made up to 15% taller or shorter and raised or lowered by up to 0.15 of the letter body's height, so it reads letters drawn a little off the lines (Mark, 2026-11-30, step 4). |
| Hand-drawn test set | 5 drawings of each rune shape and of each Tengwar letter, 565 in all, and 556 since the 9 with the hook above were taken out (2026-12-03). Of each letter's five, one is bare and four carry marks: each of the 16 marks on 10 to 12 different letters, and only 12 drawings with two marks, since two marks on a letter are rare in writing. Hyarmen and upright silme and esse carry no mark above, since writers turn silme and esse upside down to take one, and hyarmen seldom takes one. The test set is drawn first, and the fine-tuning set gets its own prompts after step 4 measures the gap (Mark, 2026-11-30, step 4). |
| The collection page's model | Shown beside the board, never under it: one of the class's sources, its stroke definition or one font's glyph, drawn with the pen, a different one for each of a class's drawings where it has them (Mark, 2026-11-30, step 4). |
| Saving the drawings | The collection page runs under Vite's dev server on Mark's machine, which saves each drawing as one line of JSON in `drawings/<set>/<network>.jsonl` as soon as it's done (Mark, 2026-11-30, step 4). |
| The hook above | Removed, from the class list, the Tengwar network and the test set: Mark has never seen it used (flagged 2026-12-01, removed 2026-12-03, step 4). The 9 test drawings that carried it left the test set. |
| Closing the gap | More varied training pictures: the high variation amount, and straight strokes that may bend a little, as Mark draws rune branches. Both networks are trained again and scored on the test set again. Mark chose this alone, rather than a fine-tuning set or both in turn, and chose the high amount over 1.25 (2026-12-03, step 4). Then he chose not to train again for now: the demo is built with these networks, and the model is improved later (2026-12-03). Only one or two changes are judged by the test set, so that its score stays a fair measure. |
| Visitor drawings | Not collected. The site's demos have no server, analytics or cookies. |

## Working on this plan

This plan is also the handover between sessions. Any agent should be able to read it, find the first unchecked box under "Build order", and carry on from there.

`CLAUDE.md` holds the standing rules for agents in this repo, and they win if they ever disagree with this section. The site's requirements are in `site-contract-tengwar.md`, which lives outside this repo (in Mark's `personal_website` folder), and in the [demo-kit README](https://github.com/Mark-Bugden/demo-kit#readme). This plan covers what is built on top of them.

1. **Read this plan to the end**, then check the state of the repo and of other sessions: `git status`, `git log --oneline -10`, `gh pr list`, and the site's `scripts/status.sh` (in the site clone, `Mark-Bugden.github.io`), which lists this repo once the site's `data/projects.yaml` does. Other sessions work in this repo, the site, demo-kit and the other project repos at the same time. An open PR, or a branch with commits that aren't in main, usually means someone is working there.
2. **Find where things stand.** The first step under "Build order" with an unchecked box is the current one. The notes under each checked box say what was done and found.
3. **Record as you go.** When you finish something, tick its box and add sub-bullets with the result: counts, sizes, accuracies, decisions, surprises. Put decisions made with Mark under "Decisions so far", with their date. Settle or add items under "Open questions". Do this in the same PR as the work.
4. **One PR per change, and merging it puts it live.** Never push to `main` and never create tags. A PR that changes anything in `demo/` (other than tests and Markdown) bumps `version` in `demo/package.json`, or CI fails. Before opening a PR, run CI's checks locally, because every failed run emails Mark. `CLAUDE.md` lists them.
5. **Training and data.** Training runs on Mark's machine, which has an RTX 3060 (12 GB) if the CPU is too slow. Checkpoints and generated images stay out of git, and the demo ships only the weights. Mark's hand-drawn glyphs are his own and can be committed. The test set stays apart: the networks never train on it, and it is never replayed.
6. **Copy.** Mark writes the English copy himself: the manifest's text, the write-up and the model card. Use his wording as given, and don't write new prose about him or his work. The demo has no "How this works" (`about`). Everything in the model card must be true: don't invent metrics, data sources, dates or results, and say that the accuracy is measured on Mark's drawings.
7. **Licences.** Record the licence of every font and tool used to make data in the README. Commit a font only if its licence allows redistribution, and otherwise record where to get it. Ask Mark before using anything whose licence is unclear. Nothing comes from Tolkien's books or the films.
8. **Other repos.** Read the sibling repos and the site freely, but don't change them. Tell Mark what the site needs (see "Repo and site setup").

## Why these scripts

The reference project, [Neural Canvas](https://github.com/MuhammadEssa2002/neural_canvas), already covers MNIST digits and Quick, Draw! sketches with live CNN feature maps. Tolkien's three scripts give this demo its own subject and a harder recognition problem.

- **Tengwar carry diacritics.** The network has to name the letter and every mark on it, so one drawing has several answers.
- **The Hobbit and The Lord of the Rings use different runes.** The Hobbit uses Old English runes on Thror's Map, read as English words. The Lord of the Rings uses the Cirth, a system Tolkien invented ([Tolkien Gateway](https://tolkiengateway.net/wiki/Runes)).
- **The two rune systems share shapes but not values.** Many cirth look like historical runes, yet their sounds match in only a few vowels ([Wikipedia](https://en.wikipedia.org/wiki/Cirth)).
- **The reading depends on the selector.** The same drawing has a different English equivalent under each rune system, and under each Tengwar mode.

Neural Canvas, as of its 28 November 2026 commit, does not preprocess the drawing and its feature maps cannot be hovered or traced. This plan covers both.

## Glyph tab

The visitor picks a script, draws one glyph, and the prediction updates live as they draw, not only when the pen lifts.

**Opening state:** the board opens with a sample drawing from the hand-drawn set, so the network is already at work before the visitor draws. The site shows this state as a still while the demo loads, and visitors without a mouse or pen still see the demo do something.

**Output panel**

1. The predicted glyph, drawn cleanly beside the visitor's drawing.
2. Its English equivalent under the selected script or mode.
3. The network's confidence in that prediction.

For Tengwar the panel shows the letter and each mark separately, then their combined reading.

**Network view**

1. The centred and scaled 48×48 image the network receives.
2. The first-layer feature maps, then the second-layer maps.
3. The output bars for every class in the selected script.

| Action | Result |
| --- | --- |
| Hover a feature map | Shows the filter that produced it: one 3×3 grid for a first-layer map, and eight for a second-layer map, one for each first-layer map it reads |
| Hover a pixel in a map | Highlights the patch of the drawing it was computed from |
| Click an output bar | Overlays the regions of the drawing that supported that answer |
| Change the script or mode | The English equivalent changes; for runes the candidate shapes change too |

**On a phone:** the network view moves below the board, and drawing on the board does not scroll the page.

**First version:** the board, the output panel, the preprocessing view and the feature maps.

**Added after:** the hover interactions and the evidence overlay.

## Word tab

The visitor writes a word, and the page splits it into glyphs, recognises each one with the Glyph tab's network, and shows the word in English letters.

**Steps**

1. Record each stroke as the visitor draws.
2. Group strokes into glyphs by horizontal overlap.
3. For Tengwar only, attach each mark to the letter it sits over or under.
4. Run the network for the selected script on each glyph.
5. Look up each glyph in the reading table for the selected script or mode.

**When it updates:** the page reads the word again each time the pen lifts, not during a stroke, so the boxes do not jump about while the visitor writes.

**Output:** a box round each glyph, with the predicted glyph and its English equivalent beneath it, then the whole word in English letters. A low-confidence glyph is flagged, not hidden.

Errors add up over a word. If each glyph is right 90% of the time, a six-glyph word is wholly right only about half the time (0.9⁶ ≈ 0.53), which is why a doubtful glyph is flagged.

**Runes first.** Runes have no marks, so step 3 is skipped and the tab can be built and tested on runes before Tengwar.

**Out of scope:** joined-up handwriting, photos of text, punctuation and numerals.

This tab needs almost no new machine learning. An end-to-end sequence model was considered and set aside, because it would be a second project of at least the same size.

## Data

No ready-made dataset exists for any of the three scripts, so the data is built for this project. The only public Tengwar set found was a [782-image object-detection project on Roboflow](https://universe.roboflow.com/project-lnr1p/tengwar), which is too small and the wrong format.

| Source | How it is made | Used for |
| --- | --- | --- |
| Synthetic glyphs | Generated in code from fonts and stroke definitions, with tehtar and the other marks placed in code for Tengwar (see below) | All the training data except fine-tuning |
| Hand-drawn glyphs | Drawn by Mark in the board's local collection mode | A small set: fine-tuning to close the gap between synthetic data and handwriting, and the test set, kept apart |
| Synthetic words | Lay out words with [Glaemscribe](https://github.com/BenTalagan/glaemscribe), an open-source transcriber, for Quenya and Sindarin. It has no mode for The Hobbit's runes, the Erebor Cirth or spelling-based English, so those words are laid out from this repo's reading tables | Testing segmentation and the reading tables on the Word tab |

**How the synthetic glyphs are made**, most important first. The aim is images that look like drawings on the demo's board, not like handwriting in general: every visitor draws with the same pen, and every drawing is cropped and centred the same way.

1. **Match the pen.** Font glyphs have thick and thin strokes, and the board draws an even line. Each font glyph is thinned to its centre line and redrawn with the same even pen the demo uses (see "Decisions so far").
2. **Generate from strokes.** There are few Tengwar fonts and fewer Cirth fonts, so fonts alone give little variety. Each glyph is stored as a few pen strokes, traced from a font, and varied at random: lengths, angles, curves, overshoots, and joins that do not quite meet. This is the main source of variety. No ready-made handwriting generator for these scripts was found, so this one is built for the project.
3. **Warp the image.** Small random rotations, slants and stretches, and gentle elastic warps that wobble the lines like an unsteady hand.
4. **Place the marks in code.** Every letter-and-mark combination is generated, with varied positions and sizes, so the extra marks cost no hand drawing for training.
5. **Replay Mark's drawings.** The collection mode records each drawing as strokes, so each fine-tuning drawing can be replayed with small changes to make many more. Test drawings are never used this way.

**Hand-drawn glyphs.** Mark draws a small set himself.

- **Collection mode:** a local-only mode of the board, left out of the published bundle, that saves each drawing's strokes and label to a file. The public demo saves and sends nothing.
- **Two sets, kept apart:** a fine-tuning set, and a test set the networks never train on.
- **Test target:** about 5 drawings per class, which is about 565 drawings for the 68 rune shapes and 45 Tengwar letters. Four of each letter's five carry marks, so each mark is tested on a sample of letters rather than on every letter (step 4). That measures overall accuracy to within about 2 to 3 percentage points either way. Accuracy per class, at 5 drawings each, is too rough to report.
- **Fine-tuning set:** sized once step 4 shows how wide the gap is. After step 4, Mark chose more varied training pictures instead, for now (2026-12-03).
- **What the score means:** accuracy on Mark's handwriting. The write-up and model card say so, since other people's drawings may be read worse.

**Classes by script**

| Script | Classes | Notes |
| --- | --- | --- |
| Tengwar | 45 letters, and 15 marks in 5 positions | 24 primary letters, 13 additional letters (with osse), 2 carriers, and 6 extended letters: the English shorthands for "the" and "of", and four more for English spellings. Marks: ten above for vowels (the five vowel tehtar, two dots, a breve, and the doubled acute and curls), a bar above for a nasal, a bar below, one or two dots below, and a hook for a following s |
| Anglo-Saxon runes | 29 | The runes The Hobbit uses, including single runes for th, ng, ee, ea, st and eo |
| Cirth | 62 | Every certh in Appendix E with an Erebor value |

Classes are named by shape, not sound, because the sound depends on the script and mode. A shape that appears in both rune systems is one class. 25 of the 29 Hobbit runes have the shape of a certh, so the rune network has 68 classes. The lists, and why each choice was made, are in [`reference/`](../reference/README.md).

**Fonts:** the Anglo-Saxon runes are in Unicode, so ordinary fonts can render them. Tengwar and Cirth have no standard Unicode encoding and need dedicated fonts. The free ones put them in Unicode's private use area: Tengwar in the Free Tengwar Font Project's layout, and Cirth in the ConScript Unicode Registry's. Fonts are used only to make the training data and the clean glyphs. The demo cannot ship font files, so the clean glyph beside the visitor's drawing is stored as an outline in a data file, taken from a font whose licence allows it.

## Networks

Two small CNNs serve both tabs: one for Tengwar and one for runes. They share every layer up to the outputs. The script selector chooses which runs.

Drawing → preprocessing → network for the selected script → reading table → English equivalent.

The Word tab adds a splitting step before the network. Everything after it is shared with the Glyph tab.

| Part | Choice |
| --- | --- |
| Input | 48×48 greyscale, redrawn from the strokes at a fixed line width. The drawing's size and height come from the board's guide lines, so a short stroke and a long one stay different. The input shows a fixed strip of the board, reaching 0.2 of the letter body's height beyond the outer lines for Tengwar and 0.15 of the rune's height for runes, centred across on the drawing. A rune is first fitted between the lines by its ink (step 4). Redrawing, rather than shrinking the board's image, keeps small marks visible and leaves the lines out |
| Convolutions | Two 3×3 layers with 8 then 16 filters, each followed by ReLU and 2×2 max pooling |
| Maps on screen | 8 maps of 46×46, then 16 maps of 21×21 |
| Dense layer | One hidden layer of 64 units, fed by the 1,600 pooled values. Its size is set by the weight budget (see "Speed and size") |
| Tengwar outputs | A letter head with 45 classes, and one head for each of the 5 mark positions (above, bar above, bar below, below and hook), each a softmax with a "none" class. A letter can carry several marks at once |
| Rune outputs | One head with a class per distinct shape across both rune systems: 68 |
| Rune masking | Shapes outside the selected system are removed before the softmax |
| Training | PyTorch, as in Judging the Journey |
| Browser | Weights stored as 16-bit integers with one scale per matrix, in a JSON file, as in Judging the Journey. The forward pass is in JavaScript, with tests that it matches PyTorch |

One rune network covers both systems because they share many shapes. The selector, not the network, decides which system a drawing belongs to.

The networks are small on purpose. Every feature map has to fit on screen, and the forward pass has to run many times a second while the visitor draws.

## Speed and size

Everything runs in the visitor's browser. There is no server, so once the page has loaded, nothing waits on the internet.

| Part | Cost |
| --- | --- |
| One guess | About 0.8 million multiply-adds: a few milliseconds, even on a phone, against 17 ms between screen refreshes. Judging the Journey's five networks forecast in 0.2 ms |
| Feature maps | About 24,000 pixels redrawn per update |
| Word tab | One guess per glyph, so a long word still takes only hundredths of a second |
| First load | Mostly the weights file; see the budget below |
| Evidence overlay | The heaviest feature. Occlusion, hiding each part of the drawing in turn, takes hundreds of guesses, still under a second; a gradient method is instant but needs a backward pass in JavaScript. Chosen in step 6 |

**When the guess updates:** on the Glyph tab, live while the pen moves, at most once per screen refresh; on the Word tab, when the pen lifts.

**Size.** The whole bundle must stay under 2 MB. Written out as decimal numbers, the weights would take about 3 MB, so they are stored as 16-bit integers.

| Input | Weights per network | Both networks, 16-bit, in base64 |
| --- | --- | --- |
| 48×48 | About 107,000 | About 580 KB |
| 64×64, the fallback for small marks | About 206,000 | About 1.1 MB |

**Budget:** the weights file at most 600 KB, which leaves room for the glyph outlines, the images and the code. If the networks need 64×64 input, store 8-bit weights instead (about 550 KB), after checking how often that changes the top answer on the test set.

## Scripts, modes and English equivalents

The networks output shapes, and a reading table turns each shape into its English equivalent. Each script or mode is one data file, so adding one adds a table and no new logic.

| Script | Selector | English equivalent comes from |
| --- | --- | --- |
| Anglo-Saxon runes | None | Tolkien's use in The Hobbit: mostly one rune per English letter, with single runes for some pairs such as th |
| Cirth | Erebor values | The Appendix E table; the Dwarves used the Erebor form for the languages of Men ([Wikipedia](https://en.wikipedia.org/wiki/Cirth)) |
| Tengwar | Quenya, Sindarin or English mode | A table per mode, plus a vowel order |

For Quenya and Sindarin modes the "English equivalent" is the Latin-letter transliteration.

**Tengwar modes**

|  | Quenya | Sindarin | English |
| --- | --- | --- | --- |
| A tehta is read | After its letter | Before its letter | Before its letter |
| Ando reads as | nd | d | d |
| Style used | Classical mode | General use with tehtar, not the Mode of Beleriand | Spelling-based, not sound-based |

**Each table holds:** the value of every glyph, and for Tengwar the value of every mark, the vowel order and the special cases such as carriers and long vowels.

**Unused glyphs:** a glyph with no value under the current selection shows a visible "not used here" state.

**Testing:** the Quenya and Sindarin tables are checked against words transcribed by Glaemscribe, which runs in the opposite direction. Glaemscribe has no mode for The Hobbit's runes, the Erebor Cirth or spelling-based English, so those tables are checked against the sources listed in `reference/README.md`.

**Build order for tables:** Anglo-Saxon runes, Cirth, Quenya, Sindarin, then English mode, from most to least regular.

## Look and stack: matching the existing projects

The closest model is [Judging the Journey](https://mark-bugden.com/projects/soudai/), the other machine learning project, with page conventions shared by [Quantifying the Quarantine](https://mark-bugden.com/projects/zombie-outbreak/) and [Tracing the Trajectories](https://mark-bugden.com/projects/photon-orbits-5d/).

| Element | Existing projects | This project |
| --- | --- | --- |
| Title | Alliterative "-ing the" phrase | Reading the Runes |
| Lede | One sentence under the title | "Recognising hand-drawn Elvish letters and Dwarvish runes." |
| Tabs | Judging the Journey has three: Process map, Forecast and Performance, switched by buttons at the top of the controls rail | Two: Glyph and Word, switched the same way |
| Shared input | The court selection is shared by the tabs | The script selector applies to both tabs |
| Opening state | Each demo opens with something on screen; the site shows it as a still while the demo loads | A sample drawing on the board |
| Page top | Links to Demo, More info and Model card | Same; the site builds the Model card tab from the manifest |
| "How this works" panel | None, in any demo; the write-up is under More info | None |
| Text | Questions as section headings, first person, plain | Same; headings listed below |
| Training | Python pipeline with PyTorch, managed with uv and tested with pytest | Same |
| Browser | Networks run in JavaScript from 16-bit weights, with tests that they match PyTorch | Same |
| Drawing | Plain canvas, and charts hand-drawn in SVG | Canvas for the board and feature maps, SVG for the output bars |
| Fonts | The bundle holds no font files; the site supplies its own | Glyph outlines stored as data |
| Size | The whole bundle under 2 MB | See "Speed and size" |
| Phones | The demo fits the window and works on a phone | The network view moves below the board; drawing does not scroll the page |
| Code | On GitHub under the MIT License | Same |
| Languages | The site is in English, Czech and German. Demos and write-ups are in English only; the Czech and German project pages translate only the card's description, tagline and tags | Same: the demo and write-up in English |
| Project card | Thumbnail (dark, plus an optional light one), title, tagline and tags; selected projects also get a number and a dot picture on the home page | Tags: machine learning, neural networks, handwriting recognition |

**Section headings**

- What does the demo show?
- What are the three scripts?
- Where does the data come from?
- How does the recognition work?
- How well does it do?
- What are the limits?
- How was this demo made?

The model card is not a section of the write-up. The site builds it as its own tab from the manifest's `modelCard`, and one card describes both networks.

The page describes what the demo does and how well. It is not written as a lesson on neural networks.

## Repo and site setup

Like the other projects, the repo publishes its demo as a bundle, which the site downloads from the repo's latest GitHub release. The rules are in the [demo-kit README](https://github.com/Mark-Bugden/demo-kit#readme) and in a site contract file for the project, as for the others.

- **Slug:** the project's short name in its URLs and file names, the same everywhere. `tengwar` matches this folder; see the open questions.
- **Demo:** `demo/`, copied from the demo-kit template at its latest release (v0.5.0 on 29 November 2026), with the kit pinned to that tag.
- **Release workflow:** `.github/workflows/demo.yml`, copied unchanged from zombie-outbreak.
- **First release:** a stub, so the site can include the project before the demo works.
- **Plan:** this file, `docs/plan.md`, is the handover between sessions, with the build order below as checkbox milestones, as in Judging the Journey (see "Working on this plan").
- **On the site:** an entry in `data/projects.yaml`, the write-up in `content/projects/<slug>.md`, and the Czech and German card files. A home page project also needs a dot picture in `assets/js/project-shapes.js`.

## Build order

The Hobbit's runes go first at every stage, because they have no diacritics and read straight into English. Each step produces something that can be checked before the next one starts.

Each step is a milestone. Tick its boxes as they are done, and record what was done and found under them (see "Working on this plan").

### 0. Repo setup (PR, 2026-11-29)

- [x] Create the repo.
  - Mark created `Mark-Bugden/tengwar` (public, empty) on 2026-11-29. Its first commit, pushed straight to `main` as the site contract allows, is this plan exactly as Mark left it, as `docs/Tengwar Reader project plan.md`. Everything since goes through pull requests.
- [x] Move this plan to `docs/plan.md`, turn the build order into checkbox milestones, and add "Working on this plan".
- [x] Add `CLAUDE.md`, `README.md`, the MIT `LICENSE` and `.gitignore`.
  - The README has a "Fonts and tools" section for their licences, empty until steps 1 and 2 choose them.
  - `.gitignore` has no data rules yet. The steps that make generated images and checkpoints add them, anchored so that `demo/public/data/` and `demo/public/model/` stay tracked, which `tests/test_repo.py` checks.
- [x] Create the uv project, with pytest, and `tests.yml` to run it.
  - Python 3.12 or later, package `src/tengwar`, built with `uv_build`. No runtime dependencies yet. The lock resolved pytest 9.2.0 and ruff 0.17.6.
  - Ruff is configured as in soudai (line length 110, rules E, F, W, I, B, UP) but isn't in CI: run `uv run ruff check` and `uv run ruff format --check` before a PR.
  - pytest fails a run that collects no tests, so `tests/test_repo.py` has the first 11. They check that the slug agrees in the manifest, `index.html` and `demo/package.json`, as the contract's "Naming" requires, since the kit's validator sees only `dist/`. They also check that the kit is pinned to the tag `kitVersion` names, and that git ignores `.env` and build output but keeps the lockfiles and the demo's runtime files.
  - `tests.yml` runs pytest only. node:test joins it when the demo has tests, as in soudai.
- [x] Copy in the demo-kit template, as a stub.
  - `demo/` is the kit's `template/` at v0.5.0 (commit `4e3908b`), pinned to that tag, and filled in from the site contract's appendix: the kit's frame around `static.webp`, the status "Coming soon: this demo is a stub." and no controls. The manifest has Mark's title, tagline, summary and tags from this plan, status `stub`, a stage height of 560 px as in most of the other demos, and no `about` or model card. The demo's version is 0.1.0.
  - The images are a placeholder drawn in code, with no fonts: an Anglo-Saxon rune on a board, and the same drawing as a 48×48 grid. The script that drew it isn't kept, since step 9 renders the real stills from the demo.
  - The bundle is 80.8 KB and passes `npx demo-kit validate dist/` with the tag check. It mounts with no console errors under `vite preview`, on a phone-sized window too, and embedded as the site embeds it, under `/demos/tengwar/` with `data-embedded`, in both themes.
- [x] Add the release workflow.
  - `.github/workflows/demo.yml`, copied unchanged from zombie-outbreak's `main`. It is the same as soudai's.
- [x] Release a stub.
  - Merging the step 0 PR (#1) released `v0.1.0` with `demo-tengwar.zip` on 2026-11-29, and the Demo and Tests runs on `main` passed.
  - Mark added the project to the site the same day (site PR #65), as `tengwar` in `data/projects.yaml`. Its status is `stub`, so its page stays hidden.

### 1. Class lists and reading tables (PR, 2026-11-29)

The tables are in [`reference/`](../reference/README.md), whose README gives each choice and its sources, and `tests/test_reference.py` checks that they agree with each other. The facts come from secondary sources (Wikipedia, Everson and West's Unicode proposal, Lindberg, Björkman, Tolkien Gateway, Omniglot), not from Tolkien's books.

- [x] Fix the glyph list for each script.
  - **Runes: 68 shapes.** 25 of the 29 Hobbit runes have the shape of a certh. That was checked by drawing each rune beside its certh in four fonts. Only certh 39 (ᛁ, i) reads the same in both systems. Cirth are named by their Appendix E number (`certh_01`), with an `a` for the six second forms. The four runes with no certh twin are named after their Unicode characters (`rune_k`, `rune_yr`, `rune_stan`, `rune_eoh`).
  - **Tengwar: 40 letters.** Mark chose on 2026-11-29 to add the letters for "the" and "of". Halla and osse are left out: no samples of halla are known, and osse appears once. Step 3 added osse and four more extended letters, making 45.
  - **Code points.** Every free Tengwar font checked uses the Free Tengwar Font Project's layout, not the 1998 ConScript chart, which differs from U+E018 up. The Cirth fonts use the ConScript layout. All 66 cirth were checked against Wikipedia's image of each one.
- [x] Fix the full list of Tengwar marks.
  - 16 marks in 6 positions (Mark, 2026-11-29). Each position is one output head of the network. Left out: three dots below (one sample) and a short stroke below for a long vowel (modern use only).
  - "of the" is extended ampa with a bar below, and "and" is ando with a bar above, so neither needs a class of its own.
- [x] Write the Anglo-Saxon rune table.
  - `reference/hobbit.csv`: 29 runes.
    - q is written cw, and j and v share runes with i and u.
    - x and z appear in no Hobbit text. The table follows Wikipedia and Lindberg: ᛉ and ᛣ.
    - a is ᚫ. ᚪ, a near twin that one reading uses for the a of "last", is left out.
    - ᛲ (sh) and ᛳ (oo), which Unicode added for Tolkien, come from a 1947 postcard, not The Hobbit.
  - Glaemscribe has no mode for these runes. Its only futhorc mode is for Old English, and it reads several letters differently.
- [x] Write the Cirth table.
  - `reference/erebor.csv`: 62 cirth. Mark chose on 2026-11-29: every certh with an Erebor value, and Erebor values only. The values are Wikipedia's Mode of Erebor table, plus four cirth Wikipedia lists from the Book of Mazarbul (ou, eu, ee and oo).
  - Left out:
    - 32, which has no Erebor value.
    - 49, on which the sources disagree.
    - 59, a half-height stem, which looks the same as 39, a full-height one, when a drawing is sized by its own ink. It can come back once the board has guide lines (step 4).
    - The Book of Mazarbul's other signs (ll, "the", ai, au, ea and oa), which aren't in Appendix E and have no agreed code point.
  - Glaemscribe has no Erebor mode. Its English Cirth mode is based on the Daeron values and writes by sound.

**Found in step 1, for step 2:**

- **Fonts.** The free fonts and their licences are in the README's "Fonts and tools". The SIL Open Font License allows rendering training images and storing glyph outlines as data, if the outlines ship with the font's copyright line and licence. Tengwar Telcontar and FreeMonoTengwar (GPL with a font exception) are for training images only. Constructium, Alco Sans and Fairfax HD are the only clearly free Cirth fonts. Shapes the cirth share with runes can also be rendered from the rune fonts, for more variety.
- **Font quirks.**
  - Constructium draws cirth 55a and 56a as wavy lines, where Wikipedia and Alco Sans draw a short straight stroke.
  - Alcarin puts 12 extra glyphs at code points in the Cirth range, so never render Cirth with it.
  - Alcarin and Telcontar need a shaping engine to place marks, and Tengwar Formal CSUR and Telcontar have no doubled marks. Placing marks in code, as planned, avoids both: draw each doubled mark as a pair.
- **Tengwar modes.** What the sources say about the three modes' values, for step 8, is in [`docs/tengwar-modes.md`](tengwar-modes.md).
- **Guide lines.** The board will have guide lines (see "Decisions so far"), so each synthetic glyph keeps its place relative to the font's baseline and heights, rather than being centred on its ink. Fonts already place every glyph that way.

### 2. Glyph generator

`uv run python -m tengwar.sheets` draws the sheets for checking the pictures by eye into `data/samples/`, which git ignores. It needs the fonts: `uv run python -m tengwar.fonts` downloads them.

- [x] Stroke definitions traced from fonts in, labelled 48×48 images out.
  - **Fonts** are downloaded, not committed, by `python -m tengwar.fonts`, from pinned addresses, and each is checked against its SHA-256 hash. The README lists each font's version, licence and use.
  - **Stroke definitions** are in [`strokes/`](../strokes/README.md): 68 rune shapes in 137 strokes, and 56 Tengwar classes in 141, counting both variants of the s-hook, yanta and hyarmen. They are traced from Constructium (62 cirth, every letter and every single mark), Alco Sans (cirth 55a and 56a, which Constructium draws wavy) and Noto Sans Runic (the four runes with no certh twin).
  - **The tracer** (`src/tengwar/trace.py`) thins each glyph to a one-pixel skeleton and splits it at its ends and junctions. Paths that run straight on through a junction join into one stroke. It then mends the skeleton's faults: it cuts the spurs that grow into corners and square ends, runs each branch on to the stroke it meets, runs free ends out to the end of the ink, and puts back sharp corners. Rune strokes are also straightened, run to the ends of their stems, and joined at one point where they meet a stroke together.
  - **By hand:** Noto Sans Runic's ᛱ, ᚣ and ᛇ, whose hooks are hardly longer than its bold strokes are wide, are traced by hand from the outlines. Yanta and hyarmen have two variants, without and with the serif at the foot of Constructium's right leg, since writers draw both (Mark, 2026-11-29). Each doubled mark is two copies of its single mark, centred on the halves of Constructium's doubled glyph, whose halves are shaped a little differently from the single marks.
  - **Mark checked the tracing sheets** (2026-11-29). He found four faults, now fixed in the tracer: certh 38's corners stopped short of its stems' ends, certh 51a's left arm met its stem below the top, ᛥ's halves met each stem apart, and alda's top bar was cut short. Checking those turned up a cut-off corner on certh 44's diamond, also fixed. How a glyph is split into strokes doesn't matter (see "Stroke variation").
  - **Licence:** the strokes are treated as made from the fonts, so `strokes/` keeps their copyright lines and the SIL Open Font License, not the MIT License (Mark, 2026-11-29).
  - **Guide lines** are in `reference/guide_lines.json`, for the generator and the board in step 4. Each font's own lines are measured from its glyphs: for Tengwar, the median baseline and body top of the short-stemmed letters, the median top of those with a stem up and the median foot of those with a stem down; for runes, certh 39 or ᛁ. A font is mapped onto the board's lines zone by zone, so its stems reach the lines. Tengwar marks keep the letter body's scale instead, since code places them in box 5.
  - **Fonts' stems differ a lot.** Above the letter body, Tengwar stems run from 0.39 body heights (FreeMonoTengwar) to 0.92 (Tengwar Telcontar). Constructium's are 0.6 up and 0.45 down. Constructium's esse dips below its own descender line, to −0.90 on the board's lines, against the frame's −0.95.
- [x] Pen matching.
  - Every font's glyph for a class is traced by the same tracer when the pictures are made, and redrawn with the board's even pen. These traces are never committed, so the GPL fonts give training pictures only.
  - **A fit check** drops a trace that covers less than 97% of the glyph's own skeleton, within a stroke width, or lies less than 97% on its ink, within 2 pixels at 300 to the rune or letter body. Every traced stroke definition passes, Constructium's with at least 98.6%. Of about 590 pen-matched traces, it drops 39, listed under each class on the samples sheets. Most are bold runes in Alco Sans, Noto Sans Runic and BabelStone Runic. The tracer's rules for runes measure their reach in stroke widths, and these fonts' strokes are up to twice Constructium's, so a branch can be pulled to a stem's far end. The rest are calligraphic Tengwar in Telcontar and Alcarin, where the trace cuts across a loop or misses a bow's thick end. Mark found the first of these, Telcontar's arda, on the samples sheet (2026-11-29).
  - **Left out by hand:** Constructium's cirth 55a and 56a, Tengwar Telcontar's marks, which it draws on a dotted circle, and FreeMonoTengwar's arda, whose trace misses the top of its loop (Mark, 2026-11-29), which the fit check can't see.
  - **Sources per class:** 12 classes have only their stroke definition, and 28 rune shapes have only two sources. Most cirth are in only Constructium and Alco Sans, and the fit check drops many of Alco Sans's. Most Tengwar classes have five or six. Stroke variation (box 3) has to give the rest of the variety.
  - **Fonts draw some marks differently.** Tengwar Formal CSUR's breve is nearly flat, so it's left out: a breve should be clearly curved to be read as one. FreeMonoTengwar's hook above is an upright tick, and stays (Mark, 2026-11-29).
  - **Mark checked the samples sheets** (2026-11-29). Telcontar's and FreeMonoTengwar's arda were wrong, which led to the stricter fit check above.
  - **Mark checked the look-alikes sheet** (2026-11-29) and found nothing wrong. Tengwar Formal CSUR's hyarmen is only a little taller than its yanta, but it stays: Mark sees no way around the likeness.
- [x] Stroke variation.
  - **Curls:** writers draw the right and left curls, single and doubled, anywhere from very curly to hardly curled, and some lean forwards where Constructium's lean back. So vary how far they curl and which way they lean (Mark, 2026-11-29).
  - **Joins:** gaps and overshoots go at every place two lines meet, whether or not the traced strokes lift the pen there. So how the tracer splits a glyph into strokes doesn't matter, and nor does the order a visitor draws in (Mark, 2026-11-29, on certh 2).
  - **Guide lines:** the lines fix each drawing's size and height, so variation keeps every glyph on them, and never lets the height pairs drift into each other: the short and long carriers, yanta and hyarmen, ore and thule, vala and formen (Mark, 2026-11-29).
  - **Mirrors:** never mirror a glyph. Many cirth are mirror images of each other, and are different classes (Mark, 2026-11-29).
  - **What it does** (`src/tengwar/vary.py`): each picture is one of the class's sources, chosen at random, with its strokes varied, then drawn with the pen. A smooth random displacement moves every point a little, so lengths and angles change and lines that meet still meet. Near a guide line it doesn't move points up or down, and each line is missed by a little: typically 0.03 of the rune or letter body's height, never more than twice that. Each curved piece bows out more or less, on the lines in width only. Strokes are cut at their corners (a turn over 55° between lines at least 3 pixels long); a gentler turn is a bend in one line, such as a curve the tracer has straightened, which a writer draws without a break. Then each line end that meets another line, or itself in a closed shape, gets a gap (1 to 4.5 pixels short of the other line's centre) or an overshoot (0.5 to 3 pixels past it), 30% of the time each. An overshoot goes no more than 0.06 past a guide line it crosses. The curls are redrawn turning through 40° to 300°, the right curl clockwise and the left anticlockwise, with the stem leaning from 15° back to 50° forwards.
  - **Amounts:** one number scales all of it. The sheets show low (0.5), medium (1) and high (1.5) side by side in `amounts.png`, the same drawings at each. The random draws don't depend on the amount.
  - **Sheets:** each samples row is now the clean font glyph and eight random samples, the same each run (seeded by `generate.SEED` and the class's name).
  - **Found:** Constructium's curls are bold wedges, and their traces wobble, turning one way and then back. A curl turns one way only, so the variation straightens out any turn back before adding its own. FreeMonoTengwar's traces of romen and hyarmen had a stroke of two points in the same place, hidden in the ink until a gap uncovered it; pen matching now drops such strokes.
  - **Mark checked the rune samples sheet** (2026-11-29) and found four sources to leave out, now in `generate.SKIP`: Alco Sans's certh 2, whose triangle doesn't close on the stem, as the font draws it; Noto Sans Runic's certh 6, whose trace joins its two triangles away from the stem, where the bold ink is thick; and BabelStone Runic's and Noto Sans Runic's certh 19, whose curved branches, straightened, are bent and could be read as certh 24's. A writer draws those branches as straight lines, so a bend there isn't a mistake a pen makes. For a while bends of 40° to 55° counted as corners, which put gaps at those bends; they no longer do. Seven more pictures have a triangle not joined to the stem, as the fonts draw them: certh 2 in Noto Sans Runic, BabelStone Runic and FreeMonoTengwar, certh 4 and 7 in Alco Sans, and certh 6 in Alco Sans and FreeMonoTengwar. Mark kept them.
  - **Mark checked the Tengwar samples sheet** (2026-11-29) and found nothing wrong. He didn't check the look-alikes sheet again, having checked it in box 2: the tests check the mirror pairs and the height pairs.
  - **How varied:** medium (Mark, 2026-11-29). It is the lowest amount at which a gap shows as white at 48×48, since a gap must be wider than the pen, and at which the curls cover the whole range he described. If step 4 finds the networks read his drawings badly, raising the amount is the first thing to try. It is `generate.AMOUNT`.
  - **Tests** (`tests/test_vary.py`): the same seed gives the same drawing; with no variation a drawing is its source; drawings stay in the frame and fit across the picture; no glyph rises or sinks more than 0.25 past its source, even at the high amount; the height pairs stay at least 0.4 apart; joins are found at T-joins, corners and closed loops, but not where lines cross; a join gets gaps, overshoots and clean meetings; a right curl always turns clockwise and a left curl anticlockwise; and each certh stays nearer its own class than its mirror image.
- [x] Warps.
  - **Made to the strokes, not the image.** Stretching a finished picture would stretch the pen's lines too, and the pen is one fixed width (see "Decisions so far"): the demo always redraws a drawing with it. So the warps move the strokes before they are drawn, which gives the same shapes with the pen unchanged.
  - **What they do** (`src/tengwar/warp.py`), after stroke variation, at the same amount (medium): the drawing slants from 10° back to 20° forwards, keeping every point's height; it is made up to 15% wider or narrower; and it is turned by up to 2° either way. A Tengwar mark, which keeps no guide lines, is also made up to 15% taller or shorter, and turned by up to 8°. Then every line wobbles: it is cut into pieces half a pixel long, and each point moves by a fine random displacement, typically 0.4 pixels, changing over about 3 pixels. Nothing is mirrored.
  - **Heights:** at the medium amount, no glyph rises or sinks more than 0.22 past its source, and the height pairs stay at least 0.49 apart, from 0.75. At the high amount they reach 0.29 and 0.37. Most of that comes from stroke variation, not the warps: a line can miss its guide line by up to 0.06 and an overshoot can run up to 0.06 past it, so nwalme's top bar, which sits a little below the line, can reach 1.12 at medium. The height tests now check the amount the training pictures use (`generate.AMOUNT`), not the high amount.
  - **Tests:** `tests/test_warp.py` checks that no warp mirrors a drawing, even at the high amount's furthest settings; that the slant and width keep every height; that the same seed gives the same warp; that the wobble moves lines by a fraction of a pixel; that cutting a line into pieces keeps its corners; and that a warped line keeps the pen's width. The curl and mirror tests in `tests/test_vary.py` now check the stroke variation alone, since the wobble's small zigzags swamp the measure of a curl's turn, and a slanted drawing can't fairly be compared with upright ones.
  - **Speed:** about 6 milliseconds a picture on one core, with the sources already traced.
  - **Mark checked the samples sheets** (2026-11-29) and found nothing wrong.
- [x] Marks placed in code for Tengwar.
  - **Where marks go comes from the fonts** (`src/tengwar/marks.py`). Constructium, Alco Sans and Alcarin Tengwar record, in their OpenType tables, a point on every letter where marks above attach and one where marks below attach; Alcarin also records one for the s-hook. Tengwar Formal CSUR and Tengwar Telcontar place marks with Graphite instead, and FreeMonoTengwar doesn't place them. Each font's place is kept relative to the letter's ink across, and as a height on the guide lines, so it fits the same letter drawn from any font. The places are read from the fonts when the pictures are made, like pen matching's traces, and never committed.
  - **Placing:** the letter and each mark are drawn from their own sources and varied, then placed, then warped together as one drawing. A picture uses one font's place, chosen at random, moved typically 0.06 across and 0.04 up, and each mark is made up to 15% bigger or smaller. Two marks above are stacked 0.04 to 0.12 apart (between the edges of their ink since step 3, box 2), the bar or the hook above next to the letter and the vowel mark above it, as Tecendil writes "ant": the three dots over the bar over tinco (Mark, 2026-11-29). The bar and the hook above change the consonant, so they stay with it; the example shows only the bar, so the hook above follows by analogy. Marks below are stacked in a random order, since no source here says which comes first, and the fonts let any mark sit on any other. A mark always clears the letter's ink beneath it by at least 0.1, the gap the fonts leave: a place taken from one font's letter can meet a taller part of the same letter from another. The fonts measure a place from the edge of a mark's ink, so the mark's middle line is set half the pen's width further out.
  - **The s-hook** hangs from the letter: its upper end is moved onto the point of the letter's ink nearest Constructium's place, which is where the letter's width ends, at its outer bow. Alcarin's place fits only its own letters' shapes, and falls in the middle of ando. Alco Sans draws its s-hook as a long bar along the baseline, made to join the next letter, so it is left out (`generate.SKIP`). Letters whose bow faces left take the hook's second form, U+E059.
  - **From the Tecendil Tengwar Handbook** (see below): a mark on upright silme or esse may sit in the notch, above the bowl and left of the stroke that rises and curls over it, at about 1.2 (its "this" and "is"); turning them upside down is optional. So the generator adds that place, and a mark goes into a gap between parts of a letter when it fits there, else beyond all of the letter's ink. A doubled l is a bar inside lambe ("mallen"), not below it, and Alcarin's place for marks below lambe is inside it too: so lambe's bar below goes inside, at Alcarin's height, halfway or three quarters across, and may cross the letter's sides. Marks below a letter with a stem down sit under the bow beside the stem, as the fonts place them.
  - **No room:** above a tall letter or below a long one, a mark may not fit inside the picture, which runs from −0.95 to 1.95. Then the picture is drawn again from fresh sources, up to 8 times, and if there is still no room, that mark is left out of the picture and of its label. Out of 30 pictures with one mark, the mark was left out above silme 3 times, above esse 7 and below the long carrier 27; it was never left out on any other letter. Tolkien often turns silme and esse upside down (nuquerna) to make room for a mark above them. How the board frames such drawings is for step 4 (see "Open questions").
  - **Which letters carry the s-hook:** the 26 with a bow, the primary and extended letters, and the short carrier: 27 (Mark, 2026-11-29), rather than every letter as this plan first said. The sources describe the hook hanging from a letter's bow (Björkman: "attaching a downward hook to the bow of the tengwa", and "commonly attached to its rightmost bow"). Mark first chose the 26 letters with a bow, then added the short carrier when the Tecendil Tengwar Handbook showed Tolkien writing a final s as the short carrier with the hook (sa-rince). The hook's curl tells it from the long carrier, which is straight.
  - **Random marks,** for the sheets: each position carries a mark by chance (above 0.5, bar above 0.15, hook above 0.1, bar below 0.1, below 0.15, s-hook 0.2). Step 3 sets the mix for training. At most two marks go above, so a stack fits: the bar above and the hook above aren't drawn together. The s-hook isn't drawn with a mark below, since it hangs where they go.
  - **The sheet** `marks.png` shows every letter with eight sets of random marks, named under each picture.
  - **Mark checked the marks sheet** (2026-11-29). He asked how two marks stack, and pointed to Tecendil, whose "ant" puts the three dots over the bar over tinco; the generator had stacked them in a random order, and now follows Tecendil. He then asked for the Tecendil Tengwar Handbook to be read (below). After those changes he found nothing wrong.
  - **Tests** (`tests/test_marks.py`): a mark above or below clears the letter even where the given place is too close; a mark goes into a notch that has room, and above the letter if not; a bar inside a letter goes between its top and bottom and may cross its sides; stacked marks don't overlap, and the bar or hook above goes next to the letter with the vowel mark above it; a mark with no room is left out; the s-hook hangs from the letter's ink; the 26 letters with a bow and the short carrier carry the hook; letters whose bow faces left take its second form; random marks keep the rules above, and every mark turns up; and, where the fonts are downloaded, the fonts place marks above and below every letter, and inside lambe.
  - **The Tecendil Tengwar Handbook** (Arno Gourdol, [tecendil.com/tengwar-handbook](https://www.tecendil.com/tengwar-handbook/), last changed July 2026) was read for this box, as Mark asked. It is a free web page with no licence statement, and it reproduces pages from Tolkien's books, so it is cited for facts only and nothing is copied from it. Its PDF is offered only for a donation. Its examples are drawn by Tecendil in Tengwar Telcontar OTL 0.09, which places marks with OpenType tables; that build's licence says only "GNU General Public License", without the font exception, so it isn't used without asking Mark. What it adds for later steps:
    - **Letters left out in step 1** that it uses: osse, for ea in English; halla, for a silent h in English and for h before l or r in Quenya; and four more letters with a stem up and down, for th sounded t, ph, ch or ck sounded k, and a silent gh. The class list has to be final before training (step 3), so Mark decides these then. He added all but halla (step 3, box 2).
    - **Readings** that differ from `docs/tengwar-modes.md`, for step 8: esse is z in English; x is quesse or ungwe with the s-hook, not calma; Sindarin writes a doubled l as a bar inside lambe and a doubled r as a bar below romen; final r in Sindarin is ore; its Sindarin table puts w on vilya, though its examples use vala. Christopher Tolkien wrote ea with three dots below a carrier, and "to" with a right curl below tinco, marks this demo leaves out.
    - **Doubled stems:** a first letter is sometimes highlighted by doubling its stem, which visitors may draw.

### 3. Baseline networks

`uv sync --group model`, then `uv run python -m tengwar.train runes` or `tengwar`, makes the pictures, trains the network, scores it and exports its weights, into `data/`, which git ignores. The weights aren't committed until the demo uses them (step 5).

- [x] Train the rune network in PyTorch on synthetic data.
  - **Pictures** (`src/tengwar/dataset.py`): 2,000 of each of the 68 shapes for training, 136,000 in all, and 200 of each for checking, 13,600, which the network never trains on. Each is one of the generator's pictures at the medium amount, from a font's version of the shape chosen at random. The checking pictures have their own random seeds, so they are new drawings, but from the same fonts and stroke definitions. They are kept in `data/pictures/` (42 MB, compressed) and made again whenever the code, the strokes or the reference tables change. With 10 processes they took 2 minutes.
  - **The network** (`src/tengwar/network.py`) is the one planned: 8 then 16 filters of 3×3, a layer of 64 and 68 outputs, 108,132 weights. PyTorch 2.15, CPU-only, from PyTorch's own index, is in an optional `model` group, as in soudai. CI doesn't install it, and the tests that need it skip.
  - **Training:** Adam at a rate of 0.001, halved whenever the checking loss hasn't improved for 2 passes, in batches of 256, stopping when it hasn't improved for 5 passes and keeping the best pass. It took 28 passes of about 23 seconds on 8 of the CPU's 12 threads, 10.7 minutes in all, and kept pass 23. The CPU is fast enough, so the GPU isn't needed.
  - **Scores on the checking pictures:** 99.75% across the 68 shapes. With only one system's shapes allowed, as the demo will mask them, 99.91% of the Hobbit's runes (29 shapes) and 99.77% of the cirth (62). Pictures from each font are read 99.3% (FreeMonoTengwar) to 99.9% (Constructium) right. The worst shapes are certh 48 (Π) at 96.5%, mostly read as certh 50 (Λ), since a slanted Π leans towards a Λ; certh 17 at 98%, read as certh 52; ᚣ at 98.5%, read as certh 52a; and certh 1 at 99%, read as certh 57, whose triangle is at the middle of the stem rather than the top. These scores are on the generator's own pictures, so they say little about handwriting, which step 4 measures.
  - **A font it has never seen** (a side experiment, whose code isn't kept): trained again without Alco Sans's pictures, the network read Alco Sans's pictures of 43 shapes 76.0% right. Alco Sans draws 45, but cirth 55a and 56a are traced from it alone, so without it they had no pictures left, and they don't count. The 16 Hobbit runes among the 43, which two to four other fonts also draw (most of them four), were read 99.8% right. Most of the mistakes are on the 25 cirth that, apart from Alco Sans, only Constructium draws: the network learned each from one font's strokes, varied, and read the other font's version about 70% right. For example, it read certh 45 as certh 42, certh 10 as the bare stem of certh 39, and certh 26 as certh 3. Some of that may be Alco Sans drawing a certh differently from Constructium, as a writer might too. So stroke variation doesn't make up for having only one font's version of a shape, and handwritten cirth may be read worse than the scores above suggest. Step 4 measures that. The remedies already planned are to raise the variation amount and to fine-tune on Mark's drawings.
  - **Export** (`src/tengwar/export.py`): the weights as 16-bit integers with one scale per matrix, as in Judging the Journey, in `data/model/runes.json`: 290 KB. Read back by the NumPy forward pass (`src/tengwar/forward.py`), which is the reference for the JavaScript in step 5, they change no answer on the checking pictures, and no probability by more than 0.0008. The Tengwar network will be about the same size, so the two should come to about 580 KB, just inside the 600 KB budget (box 3).
  - **Tests** (`tests/test_network.py`): the pictures are labelled in order and come out the same each time, and the checking pictures are new drawings; making more pictures keeps the first ones; kept pictures are made again when their settings change; 16-bit weights are within half a step; the NumPy convolution and pooling are the textbook ones; masking allows only the selected system's shapes; and the scores count mistakes and score each rune system. With PyTorch: the network has the planned maps and size, the NumPy forward pass matches PyTorch's, from the 16-bit weights too, and the network learns three made-up shapes.
- [x] Train the Tengwar network in PyTorch on synthetic data.
  - **Letters:** before training, Mark added five letters that the Tecendil Tengwar Handbook uses in English, making 45 (2026-11-30): osse, for "ea", and extended tinco, parma, quesse and ungwe, for th sounded t, ph, ch or ck sounded k, and a silent gh. He left out halla: no samples of it by Tolkien are known, and the handbook's note on it in English is unfinished. All six Tengwar fonts draw the five, and the three that place marks place them on these letters too. Their strokes are traced from Constructium, and the four extended letters, having a bow, carry the s-hook. The guide lines are measured from fixed lists of letters, so they don't change.
  - **Mark checked the new letters** on `check.png` (2026-11-30): their tracing, their samples, with ure beside osse, and the letters carrying marks. He found nothing wrong. `uv run python -m tengwar.sheets NAME ...` draws that sheet for any classes.
  - **The network** has the planned heads: the letter (45 classes), and one for each mark position with "none" first: above (11), bar above (2), hook above (2), bar below (2), below (3) and the s-hook (2). It has 108,067 weights.
  - **Pictures:** 3,000 of each letter for training, 135,000 in all, as many as the rune network has, since a Tengwar picture also teaches the six mark heads; and 300 of each for checking, 13,500. Each is a letter carrying random marks (`generate.sample_marked`), labelled with the letter and the mark in each position, or "none". A mark left out for lack of room is "none" too. With 6 processes they took about 5 minutes, about 6 milliseconds a picture on one core once the fonts are traced.
  - **The mix of marks** (`dataset.MARK_MIX`): a mark above in half the pictures, the bar above, the hook above and the bar below in 15% each, a mark below in 20%, and the s-hook in 20% of the pictures of letters that carry it, with step 2's rules. Above, the commonest position, carries a mark half the time, so "none" isn't a safe guess there, and each of its ten marks is on 5% of the pictures. The other positions carry one less often so that about one picture in five is a bare letter, as visitors will often draw on the Glyph tab: 23.5% of the checking pictures, counting those whose marks had no room.
  - **First run:** 40 passes of about 24 seconds on 6 of the 12 threads, 16 minutes, stopped by the limit of 40 passes while it was still slowly improving. The letter was read 99.4% right, but the marks above only 93.1%, and the whole glyph, the letter and every mark, 85.4%.
  - **A fault from step 2, found from the first run's mistakes:** two stacked marks were spaced 0.04 to 0.12 apart between the middles of their lines, not the edges of their ink, so the pen's width, 0.15, closed the gap. In 97% of stacks measured, the two marks overlapped: a dot over a bar became a bump on the bar. The gap is now between the edges of the ink, and a test checks it. A stack is now a little taller, so 16% of stacks of two marks no longer fit the picture and are left out, up from 6.5%, which is 3.6% of all pictures, up from 2.1%. Mark checked the stacks before and after the fix side by side (`stacked-marks.png`) and found nothing wrong (2026-11-30).
  - **Training** is as for the rune network, minimising the cross-entropy summed over the seven heads. The limit is now 60 passes. The second run, on the fixed pictures, took 55 passes of about 26 seconds, 24 minutes, and kept pass 50.
  - **Scores on the checking pictures,** second run (first run in brackets): the letter 99.38% (99.44%), 99.81% on bare letters and 99.24% on marked ones; marks above 94.43% (93.13%); the bar above 96.11% (95.78%); the hook above 96.81% (95.82%); the bar below 99.61% (99.54%); the marks below 98.72% (97.70%); the s-hook 99.87% (99.84%); the whole glyph 88.03% (85.35%). At pass 40 the second run was already ahead on every mark, so most of the gain is the fix. Each font's pictures are read 99.0% (Constructium) to 99.7% (FreeMonoTengwar) right for the letter.
  - **The remaining mistakes are mostly the marks' size.** A mark is from 2.5 pixels of the 48 (a dot) to about 7, and the gap between a mark and the letter or another mark 1 or 2. The curls are read 83% to 89% right, mostly mistaken for each other, since which way a curl turns is a pixel or two, and Mark's range runs to hardly curled. The breve, a shallow cup a few pixels wide, is read 85% right, often as nothing, or as a bar or hook above. The hook above, a bar whose end turns down a pixel or two, is read 84% right, often as the bar. Marks above are read worse on tall letters, such as hyarmen, thule and silme, and when a bar or hook above is also there (9% wrong, against 4% without). The worst letters are extended parma at 97%, read as extended tinco, and vala and tinco at 98%. This is the risk the plan names for marks at 48×48. Step 4 measures it on Mark's drawings, and the fallback is the 64×64 input.
  - **Export:** `data/model/tengwar.json`, 291 KB. The 16-bit weights change the top answer on 0.007% of the checking pictures, on one head, and no probability by more than 0.0022.
  - **A font it has never seen,** as box 1 found for runes: trained again without Alcarin Tengwar's pictures (`--hold-out "Alcarin Tengwar"`, 47 passes, 16 minutes), the network read that font's letters 94.4% right, against 99.2% when it trained on them. Its marks were read as well as the other fonts', though it still trained on Alcarin's marks, placed on other fonts' letters. Alcarin draws 44 letters (the fit check drops its esse), and 39 of them were read at least 95% right; without three letters, 98.2%. In those three, Alcarin draws a form that few of the other fonts share. Arda was read 40% right, mostly as ando: Alcarin draws it open, like a y, which among the rest only Tengwar Formal CSUR does, since Constructium and Alco Sans close it in a loop and Tengwar Telcontar's and FreeMonoTengwar's are left out. Esse nuquerna was read 45% right, as silme nuquerna: Alcarin draws it like a 3, which among the rest only Tengwar Formal CSUR and FreeMonoTengwar do. Harma was read 68% right, as hwesta sindarinwa: Alcarin curls the foot of its stem forwards, much as it does hwesta sindarinwa's. So with five or six fonts, a style the network hasn't seen is read nearly as well as one it has, unlike the cirth that only two fonts draw. The risk stays for a letter whose form varies between writers, when few fonts draw each form. Step 4 measures that on Mark's drawings, and fine-tuning on them is the remedy.
  - **Tests** (`tests/test_network.py`): the Tengwar network has a letter head and one head for each mark position, each with "none" first; its pictures are labelled with their letter and marks, every mark turns up, step 2's rules hold, and the same pictures come out each time; a mark left out for lack of room is labelled "none"; about one picture in five is a bare letter; the scores count whole glyphs, and bare and marked letters; holding out a font leaves its pictures out of training and scores them, except classes it alone draws; and, with PyTorch, the Tengwar network has 108,067 weights. `tests/test_vary.py` checks that each extended letter's stem reaches further than the letters with a stem only up or only down, and `tests/test_marks.py` that stacked marks' ink doesn't touch.
- [x] Check the exported weights fit the budget.
  - The rune network's file is 289,767 bytes and the Tengwar network's 290,591: 580,358 bytes together, inside the 600 KB budget. The two networks' layers are the same up to their outputs, so retraining them keeps these sizes.

### 4. Drawing board

- [x] Add the guide lines to the board. They come before the collection mode, because Mark's drawings must be made on the same lines as visitors'.
  - **The board** (`demo/src/board.js`) is a canvas that fills the stage for now; step 5 builds the Glyph tab around it. The visitor draws with a mouse, a finger or a pen. Each stroke is recorded as points in the guide lines' units, as the generator's strokes are (`demo/src/drawing.js`), so box 2 can redraw it as the network's picture. A tap is a dot. Undo takes away the last stroke, and Clear takes away all of them. Drawing on the board doesn't scroll the page.
  - **The lines** are drawn where `reference/guide_lines.json` puts them. The demo can't import files from outside `demo/`, so it keeps a copy, `demo/src/guide_lines.json`, and a Python test checks that the two are the same. Tengwar has four lines: the baseline and the top of the letter body are solid, and the lines for stems above and below are dashed. Runes have two solid lines. They use the kit's colour for reference lines.
  - **The board's height is the picture's strip:** from −0.95 to 1.95 for Tengwar and from −0.15 to 1.15 for runes. So nothing can be drawn above or below what the network sees. Across, the board is as wide as the stage.
  - **The ink is as wide as the network's pen**, 2.5 of the picture's 48 pixels, scaled to the board: 25 pixels on a board 480 pixels tall. So a mark that touches its letter on the board also touches it in the picture, and the person drawing can see that.
  - **The script selector** in the rail offers Tengwar, Cirth and Anglo-Saxon runes, the names this plan uses. Switching between Tengwar and either rune system clears the board. Switching between the two rune systems keeps the drawing, since they share the lines. The Tengwar modes come with the readings. The rail's and buttons' labels ("Script", "Undo", "Clear") are placeholders until Mark gives his own.
  - **The stage** shrinks to fit the window, as Judging the Journey's does. On phones it is square rather than the kit's 16:9, so there's room to draw.
  - **Checked in Edge** with Playwright: drawing with the mouse, both themes, a phone with touch, and the demo embedded as the site embeds it, with no console errors. On the phone, a finger dragging up the board draws a stroke and doesn't scroll the page, though the same drag on the title does.
  - **Tests** (`demo/test/`, with Node's test runner, now a job in the Tests workflow, as in Judging the Journey): Tengwar has four lines and runes two, all inside the picture's strip; the board shows that strip from top to bottom, and points convert to board units and back; the ink is as wide as the pen; a tap is a dot, points too close together are left out, and Undo and Clear take away strokes. `tests/test_repo.py` checks the demo's copy of the guide lines.
  - The bundle is 86.8 KB. The demo's version is 0.2.0.
  - **Mark tried the board** (2026-11-30): Tengwar letters with marks, and runes. He found nothing wrong.
- [x] Add preprocessing, taking each drawing's size and height from the lines. If a drawing strays far outside them, size it by its ink instead.
  - **The picture** (`demo/src/picture.js`) is the demo's copy of the generator's drawing code (`render.draw`). It shows the strip of the board between the frame's bottom and top, centred across on the drawing, drawn with the even pen at eight times the size and shrunk. `src/tengwar/preprocess.py` does the same in Python, to score Mark's drawings in box 5. An empty board gives a blank picture.
  - **Matched to Python:** `tests/fixtures/pictures.json` holds 17 drawings and Python's picture of each. `tests/test_pictures.py` writes it, and the demo's tests check the demo's pictures against it. Two habits of Pillow, which the generator draws with, had to be copied. It moves each point to a whole pixel of the large drawing, and it draws the round spot at each point half a pixel wider all round than the line between points. The generator's strokes have a point every half pixel, so the training pictures' lines are as wide as those spots: 2.6 pixels of the 48, not quite the 2.5 that the guide lines file gives. Strokes like the board's, with a point every pixel or so, then match Python's pictures to within 0.02 in every pixel. A stroke of a few long straight lines differs by up to 0.14, since Pillow draws a long line a little narrower than its ends, but only the stroke definitions themselves are like that.
  - **The networks of step 3 were strict about the lines.** I drew 20 pictures of each class the way the training pictures are drawn, without marks, then moved them off the lines. A rune drawn 15% shorter than the lines, standing on the foot line, was read right 80% of the time; 30% shorter, 21%; raised by a tenth of its height, 84%. A Tengwar letter 15% shorter was read right 98% of the time; 30% shorter, 45%; 15% taller, 87%; raised or lowered by 0.2 of the letter body, 51% to 66%. The convolutions find a stroke wherever it is, but the dense layer gives each place in the maps its own weights, and every training picture sat on the lines to within about 3% of the glyph's height. A CNN tolerates shifts mostly because it is trained on shifted pictures, as MNIST classifiers are, which also centre and scale each digit by its ink.
  - **Runes are fitted between the lines by their ink** (Mark, 2026-11-30). A rune at least 0.6 of the rune's height is stretched or shrunk, keeping its shape, so that it reaches from the foot line to the top line. A shorter drawing stays as drawn, so that cirth 55a and 56a, short strokes about a third of the rune's height, stay short. Fitted, the same runes are read right 99.3% to 99.7% of the time, whether drawn 15% or 30% short, 15% tall or a tenth high. Fitting every rune, however short, gave 99.2%, but read certh 55a right only 65% of the time, stretched to full height. A rune drawn half as tall as the lines or less is still misread. The threshold is `fit_from` in `reference/guide_lines.json`, and the demo keeps its copy of that file. Box 5 lowered it to 0.45.
  - **Tengwar keep the lines, and the network learned letters drawn off them** (Mark, 2026-11-30). A letter's ink doesn't show which lines it was meant to reach, since it may reach two, three or four of them, and its highest point may be a mark. So instead each Tengwar training picture is now made up to 15% taller or shorter, standing on the baseline, and raised or lowered by up to 0.15 of the letter body, evenly across both ranges (`warp.off_lines`). A drawing moved out of the frame is moved again, since a visitor can't draw beyond the board's edges. The rune network didn't need it, since fitting undoes any slip.
  - **The new Tengwar network** trained in 27.4 minutes on 6 threads, after 4.5 minutes making the pictures on 6 processes. It ran 54 passes and kept pass 49. On its own checking pictures, which are now moved off the lines too, it reads the letter 98.42% right (99.41% bare, 98.11% with marks), marks above 93.75%, the bar above 95.03%, the hook above 94.42%, the bar below 99.20%, marks below 98.30%, the s-hook 99.72%, and the whole glyph 83.84%. Its export is 290,593 bytes. The step 3 network is kept as `data/model/tengwar-on-lines.*`, for comparison.
  - **Compared on the same drawings.** On 1,800 letters with random marks, drawn on the lines, the new network reads the letter 99.11% right, against 99.78% for the step 3 network; marks above 95.17% (94.28%); the hook above 96.11% (97.39%); marks below 98.44% (99.06%); and the whole glyph 88.39% (89.17%). The other heads scored the same. On bare letters moved off the lines:

    | How a bare letter is drawn | Step 3 network | Trained off the lines |
    | --- | --- | --- |
    | On the lines | 100% | 99.8% |
    | 15% shorter | 97.6% | 99.7% |
    | 20% shorter | 85.9% | 99.4% |
    | 30% shorter | 45.2% | 83.8% |
    | 15% taller | 86.8% | 99.1% |
    | Raised by 0.1, 0.15, 0.2 | 95.9%, 79.7%, 51.0% | 99.7%, 99.0%, 95.9% |
    | Lowered by 0.1, 0.15, 0.2 | 98.2%, 89.9%, 65.8% | 99.7%, 99.1%, 97.8% |

    The pairs that differ mainly in height (the short and long carriers, yanta and hyarmen, ore and thule, vala and formen) stay apart: of their 160 pictures, neither network reads any as the other on the lines, and the new one reads at most 2 that way in each row of the table except 30% shorter, where it reads 12, against the old network's 10.
  - **The board shows the network's picture** in its bottom right corner, updating as the visitor draws, until step 5's network view replaces it.
  - **The training pictures will be made again** the next time either network trains, since `reference/guide_lines.json` gained `fit_from`. The rune pictures come out the same.
  - **Tests:** `tests/test_pictures.py` checks that the fixture holds Python's pictures; that a dot is a round spot as wide as the pen, ink beyond the frame is cut off, and a drawing wider than the picture falls outside it; that a short or raised rune gets the picture of one on the lines, and a raised Tengwar letter doesn't; and the fitting's rules. `tests/test_warp.py` checks that moving a drawing off the lines keeps its shape, stays within its ranges, spreads evenly across them and never leaves the frame. `tests/test_network.py` checks that the Tengwar pictures are moved off the lines and the rune pictures aren't. `demo/test/picture.test.js` checks the demo's pictures against the fixture, and the same rules.
  - The bundle is 88.8 KB. The demo's version is 0.3.0.
- [x] Add the collection mode.
  - **The page** is `demo/collect/`, and runs only on Mark's machine. `npm run collect` in `demo/` starts Vite's dev server with `vite.collect.js`, which is the demo's own `vite.config.js`, unchanged as the site contract requires, plus a handler that saves each drawing into `drawings/` (`collect/server.js` and `store.js`). The dev server serves this machine alone. `npm run build` builds `index.html` alone, so the bundle came out byte for byte the same as before, and passes `npx demo-kit validate dist/`. The README says how to run it.
  - **What it shows** (Mark, 2026-11-30): the glyph to draw, by name, and a model of it in the rail, on its own guide lines, beside the board and never under it, so that drawings aren't traced. The board is the visitors': the same lines, pen and size, with the network's picture in its corner. Each prompt's model is one of the class's sources, its stroke definition or one font's glyph traced to its centre lines, drawn with the pen, and a class's five prompts take its sources in a random order. So the drawings follow several fonts' styles, as visitors' will. Mark chose this over Constructium's version every time, or every font's side by side. 55 rune shapes have fewer than five sources, so their models repeat. A Tengwar model's marks come from the letter's font where it has them, else from their stroke definitions, placed as the generator places them, unvaried. The page never shows what the networks read a drawing as: a test drawing redrawn until it's read right would make the score too high.
  - **The test set's prompts** (Mark, 2026-11-30): 5 of each rune shape, 340, and 5 of each Tengwar letter, 225. Of each letter's five, one is bare and four carry marks, rather than all bare plus about 100 drawings with marks, which would have tested each mark only about 6 times. Each of the 16 marks is on 12 marked drawings, each on a different letter, and 12 of the 180 carry two marks, among them 2 vowel marks over the bar above and 2 over the hook above, which step 3 found harder to read. At first 60 carried two marks, a third of the marked drawings, and each mark was on 15. Mark drew the runes and 10 Tengwar letters from that list, and found it had far too many marks: in writing, a letter usually carries no mark or one, and two are rare (2026-11-30). So the Tengwar list was made again, and his 10 Tengwar drawings were set aside, to be drawn again from the new list. The rune list didn't change, so his 340 rune drawings still match it. The list is now committed, as `drawings/test/prompts.json`, one prompt to a line, so that it stays the same while he draws it: leaving out Alcarin's hook above (below) changed which marks had room on which letters, and so the whole list, though he had drawn 20 Tengwar letters from it. `python -m tengwar.collect` reads the list and adds the models; it makes a new list only for a set that has none. Then Mark pointed out that hyarmen is seldom written with a mark above, and chose to treat upright silme and esse the same way, since writers turn them upside down to take one (2026-11-30). Their 11 drawings dealt a mark above, none yet drawn, are now bare (`collect.NO_MARK_ABOVE`). Then Mark found that prompt 119, osse with the hook above and a right curl above it, made no sense: no one would write a w-sign on osse (2026-12-01). Its hook above is taken off. So 56 Tengwar drawings are bare, 158 carry one mark and 11 two, and each mark is on 9 to 12 letters, the hook above on 9. The marks keep the generator's rules, and only combinations that fit on the board, on some font's letter, are asked for. 8 single pairs don't fit: any mark below the long carrier, the acute and doubled acute above esse, the doubled acute above silme, and the doubled curls above hyarmen. `uv run python -m tengwar.collect` makes the prompts in about 22 seconds, the same each time, into `data/collect/test.json` (203 KB), which git ignores, since the models are traced from the fonts. Each network's prompts come in a random order, and the page shows one network's at a time.
  - **A faulty trace left out:** Alcarin Tengwar's hook above is a bar whose left end curls up and right end turns down, in thin, tapering strokes. Its trace lost both ends and was a flat bar, the bar above's shape. Mark found it as a model on the collection page (2026-11-30), and it is now in `generate.SKIP`. Every other font's version of every mark matches its glyph. It was also one of the hook above's four sources in the training pictures, so it taught the Tengwar network that a flat bar can be a hook above, which may be part of why step 3 found the hook above often read as the bar. The training pictures change the next time the network trains.
  - **Tidier models:** Constructium's hook above is a small wave whose wiggles are thinner than the pen, so drawn with the pen it is a lumpy, wavering bar. Mark found it wonky on hyarmen (2026-11-30). The models show another font's hook above instead (`collect.NOT_MODELS`). Those are about four times as tall as Constructium's, and with a curl above them they run off the board even on osse, so a model's marks are drawn smaller, down to 0.55 of their size, where they need to be to fit (`collect.MODEL_SIZES`). Mark found the lumpy hook again on osse, prompt 119, before this. The traces of Constructium's bold curls wobble, so a model's curls are smoothed as the training pictures' are. Neither changes the training pictures. Constructium's hook above is still one of the hook above's three sources there (see "Open questions").
  - **The sets** (Mark, 2026-11-30): the page draws one set, the test set for now (`collect/?set=test`). The fine-tuning set gets its own prompts after box 5 shows how many it needs. Each drawing records its set, and the two sets are saved in separate folders.
  - **Saving** (Mark, 2026-11-30): each drawing is added as one line of JSON to `drawings/<set>/<network>.jsonl` as soon as it's saved, with its label, its strokes as the board records them to a thousandth of a unit, the model's source, what it was drawn with, the board's size on screen and the time. [`drawings/README.md`](../drawings/README.md) gives the format. Nothing saved is rewritten: "Take back the last" removes only the last drawing, by cutting the file short. The page carries on from the first prompt not drawn. If the prompts have been made again differently since drawings were saved, it stops saving rather than mislabel them, and the dev server refuses any drawing whose label isn't its prompt's in the current list, which a page left open from before would send.
  - **Checked in Edge** with Playwright: a rune and a Tengwar letter drawn with the mouse and saved, one taken back, and the page reloaded, carrying on where it left off; a phone-sized window; the light theme; no console errors. The two drawings were then deleted.
  - **Tests:** `tests/test_collect.py` checks that each letter is drawn bare once and with marks four times, each mark on 12 different letters, 12 drawings with two marks, every combination by the generator's rules and with room on the board, the same each time. Where the fonts are downloaded, it checks that the prompts are numbered in order, each rune shape's models take its sources in turn, and every Tengwar model carries all its marks inside the board. It also checks every drawing saved in `drawings/`, and those checks on made-up drawings. `demo/test/collect.test.js` checks that each set and network has its own file, drawings are added in order, a drawing with no strokes or of a prompt already drawn is refused, only the last can be taken back and the lines before it stay as they were, and the page's bookkeeping. `tests/test_repo.py` checks that git ignores the prompts and keeps the drawings.
  - The demo's version is 0.3.1, since `demo/` changed, though the bundle didn't.
- [x] Draw the hand-drawn set.
  - **The test set is drawn** (Mark, 2026-11-30): all 565 prompts, once each, every label matching `drawings/test/prompts.json`. The 340 runes took 19 minutes, 21:49 to 22:08 UTC, and the 225 Tengwar letters 22:20 to 23:33 UTC, with breaks while the prompts were fixed (box 3). All were drawn with the mouse, on a board 854 by 558 pixels. They are `drawings/test/runes.jsonl` (2.0 MB) and `tengwar.jsonl` (2.2 MB).
  - **What Mark found while drawing,** all fixed in box 3: too many drawings with two marks; Alcarin Tengwar's hook above, traced as a flat bar; Constructium's lumpy hook above as a model; marks above hyarmen and upright silme and esse; and a w-sign on osse. He also flagged the hook above for removal (see "Decisions so far").
  - **A first look,** before box 5: no drawing looks saved by accident. The shortest runes are cirth 55a and 56a, 0.17 to 0.36 of the rune's height, as they should be, and the shortest Tengwar are letters with only a body. Mark's runes reach a median of 0.85 of the rune's height. 8 runes besides 55a and 56a are 0.54 to 0.59 tall, just under `fit_from` (0.6), so preprocessing won't fit them to the lines. The tallest 55a or 56a is 0.36, so a lower `fit_from`, such as 0.45, would fit those 8 and still keep 55a and 56a short. Box 5 measures whether it matters.
  - The fine-tuning set waits for box 5.
- [x] Measure the gap between synthetic data and handwriting.
  - **How** (`src/tengwar/measure.py`, `uv run python -m tengwar.measure`): each test drawing becomes the network's picture as the demo makes it (`preprocess.py`), and the exported networks read it with the NumPy forward pass the demo's JavaScript will copy. The scores are those of the validation pictures, with 95% intervals (Wilson's), and for each mark position, the score on the drawings carrying a mark there. It writes the scores, and a sheet of the drawings read wrong, into `data/`. Scoring takes seconds, and nothing trains on the test set.
  - **Runes: 88.8%** of 340 (85.0% to 91.7%), against 99.75% of the validation pictures. Within each system, as the demo will mask them, The Hobbit's runes 92.4% of 145 (86.9% to 95.7%), against 99.91%, and the Cirth 88.7% of 310 (84.7% to 91.8%), against 99.77%. So the gap is about 11 points. Most mistakes are between cirth that differ by one branch, or by its side: 14 and 16, with two parallel branches, read as 17, with branches down both sides (5 times); 58 as 56 (3); 19 as 18, 22 or 24 (4); 21 as 26 (2); 52 as 17 (2). Mark draws branches curving, where the fonts draw them straight.
  - **Fitting runes from 0.45** rather than 0.6 (`--fit-from 0.45`) reads 7 of the 8 runes drawn just short of 0.6 right: runes 90.9% (87.3% to 93.5%), The Hobbit's 95.2%, the Cirth 91.0%, with 31 drawings wrong rather than 38. Mark chose 0.45 (2026-12-03): `fit_from` is now 0.45 in `reference/guide_lines.json` and the demo's copy, so 90.9% is the rune network's score on his drawings. None of the fixture's drawings changes its picture, and the rune network needs no training again, since it learns from runes on the lines. The demo's version is 0.3.2.
  - **Tengwar, the network trained off the lines,** which the demo will use: **the letter 92.0%** of 225 (87.7% to 94.9%), against 98.42%; bare letters 96.4% of 56, and letters with marks 90.5% of 169. **The whole glyph 77.8%** (71.9% to 82.7%), against 83.84%, and 79.1% leaving out the hook above. The marks, on the drawings carrying them: three dots, acute, dot, right curl, two dots and doubled left curl all right; left curl, bar above, bar below and dot below 11 of 12; breve 9 of 10; two dots below 9 of 12, the rest read as one dot; s-hook 9 of 12, the rest missed; doubled right curl 7 of 10; doubled acute 5 of 11, mostly read as the left curl; hook above 3 of 9, the rest missed. A mark was read where there is none 15 times. The letters read wrong, 18, include ando as umbar and arda as romen, twice each.
  - **The step 3 network,** trained on the lines, reads Mark's letters 88.9% right and whole glyphs 66.7%, and his marks above 76.6%, against 90.1% for the network trained off them. So training off the lines (box 2) helps on his drawings too.
  - The drawings read wrong are on `data/samples/runes-drawings-wrong.png` and `tengwar-drawings-wrong.png`.
  - **Would finding a Tengwar letter's body and stems help?** Mark asked (2026-12-03), since runes are fitted to the lines and Tengwar aren't. The best such a method could do was tried: each Tengwar drawing moved and scaled so its top and bottom match the model Mark copied. The letter is still read 92.0% right, and the whole glyph 78.7%, against 77.8%. Mark's letters are drawn at a median 0.99 of the model's height, half of them within 0.92 to 1.04, with their middles a median 0.05 of a letter body higher. So his Tengwar mistakes come from shapes and small marks, not from where the letters sit, and Tengwar stay as they are.
- [x] Close the gap with more varied training pictures (Mark, 2026-12-03).
  - **What:** raise the variation amount from medium (`generate.AMOUNT`), and let straight strokes bend a little, as Mark draws rune branches (`vary.py`). Then train both networks again and score them with `uv run python -m tengwar.measure`.
  - **Where it starts:** on Mark's test set, runes 90.9%, the Tengwar letter 92.0% and the whole glyph 77.8% (box 5, with runes fitted from 0.45). On the validation pictures, runes 99.75%, the Tengwar letter 98.42% and the whole glyph 83.84%.
  - **Watch for:** glyphs that differ by one stroke, which more variation can blur: the mirror pairs, the height pairs, and the cirth Mark's drawings already confuse (14, 16 and 17; 19, 18 and 22). Mark checks the sample sheets before training, as in step 2.
  - **Only one or two changes** are judged by the test set, so that its score stays a fair measure of the networks.
  - **The hook above went first** (Mark, 2026-12-03), so that the Tengwar network trains once. It is out of `reference/tengwar_marks.csv` and `strokes/`, which leaves 15 marks in 5 positions; the network has no output for it, which leaves 107,937 weights; and the generator's rule that the bar and the hook above aren't drawn together is gone, as is Alcarin's hook above in `generate.SKIP`. The training pictures keep every other mark's chance, so about one in four is a bare letter (24.8% of random marks, before any lack of room), rather than one in five. The 9 test drawings that carried it, prompts 30, 49, 62, 73, 114, 123, 139, 141 and 212, are deleted from `drawings/test/tengwar.jsonl` and `prompts.json`, and the `hook_above` key from every label, so the Tengwar test set is 216 drawings, and its prompt numbers have those 9 gaps. Three of them also carried another mark, so two dots below is now tested 10 times and the doubled right curl 9. `collect.DOUBLES` is now counted from the marks, none with 15, and `collect.NOT_MODELS`, which held only Constructium's hook above, is gone; neither changes the committed prompts. The collection page's list of positions changed too, so the demo's version is 0.3.3, though the bundle didn't change. `measure.py` scores the whole glyph on the class list's positions, so a network trained before keeps its hook-above output, which is shown but left out of the whole.
  - **Where it starts, without those 9 drawings:** the Tengwar network trained in box 2, kept as `data/model/tengwar-medium.*`, reads the letter on 92.6% of the 216 (88.3% to 95.4%), and the whole glyph on 81.9% (76.3% to 86.5%). The rune network, kept as `runes-medium.*`, still reads 90.9%. Their validation pictures are kept as `data/pictures/<script>-validation-medium.npz`.
  - **Bends** (`vary.bent`): each straight piece of a glyph on the lines, one that bows out less than 0.08 of its length, may bend into a gentle curve either way, keeping its ends. Its middle moves sideways by a random amount, typically 0.05 of its length at the medium amount (`vary.BEND`), and never more than 2.5 times that. A piece another line ends on, such as a stem with branches, stays straight, so they still meet. So does a piece shorter than 3 pixels, and a Tengwar mark, since a bent bar would look like a breve. Near a guide line the bend doesn't move points up or down, so a bar along a line stays on it.
  - **The amount: high** (Mark, 2026-12-03). He chose it over 1.25 from `data/samples/amounts-bends.png`, which shows the same drawings as before (medium, no bends), at 1.25 and at high, made by a one-off script. I recommended high because the test set measures accuracy only to within about 3 points either way, so a small step might not show. Above medium, only the shapes vary more (`vary.STEADY`): a join's chance of a gap or overshoot and their sizes, and how far a glyph misses its guide lines, stay at their medium size, since a gap wider than the pen can open a closed shape and the lines fix each drawing's height. Everything else grows by half: the smooth displacement, the bulges and bends, the curls, the marks' places and sizes, the slant (now 15° back to 30° forwards), the width (±22.5%), the turn (±3°, a mark's ±12°) and the wobble.
  - **Checks at high:** no glyph rises or sinks more than 0.248 past its source, just within the tests' 0.25 (0.19 at medium). The furthest is malta's foot, moved just below the baseline and then run further down by an overshoot, which is capped only where it crosses a line. The height pairs stay at least 0.49 apart (0.53 at medium). A mark has no room in the picture slightly more often: 3.3% of marks, against 2.9%.
  - **The mirror test now compares shapes.** At high, certh 55a and 56a, single short strokes, were sometimes nearer their mirror image by the old measure, which compares pictures where they stand: 24 of 200 with bends, 12 without. Every one still slanted its own way, but had moved. The test now moves both sources onto the drawing's middle before comparing. Measured so, none of 3,400 drawings of the 17 mirror pairs is nearer its mirror image, at medium or high, with or without bends, and the test checks that a drawing really mirrored is still caught.
  - **The sheets:** Mark left their review to me (2026-12-03). At high, most pictures still look like their glyphs, and the bent branches look like his. A few don't: certh 14's branches sometimes tangle with the stem, an Alco Sans Λ (certh 50) with both legs bowed out looks like a rounded Π (certh 48), a Π leaning 30° looks like a Λ, and certh 37's two Xs jumble. The Tengwar pictures carrying marks are rougher, but every letter and mark is still readable. The sheets from before are kept in `data/samples/before-2026-12-03/`.
  - **The rune network:** its pictures took 5.7 minutes on 6 processes, and training 13.8 minutes on 6 threads, 30 passes, keeping pass 25. It reads 97.04% of the new validation pictures (the Hobbit's runes 97.69%), and 99.49% of the old ones, against 99.75% for the old network. Its worst classes on the new pictures are certh 48 (80%, mostly read as certh 50), 52a (84%, as ᛦ or certh 52), 17 and 52 (90%, as each other) and 1 (91%, as certh 57).
  - **On Mark's runes: 94.1%** of 340 (91.1% to 96.2%), against 90.9%. The Hobbit's runes 98.6% of 145, against 95.2%, and the Cirth 94.5% of 310, against 91.0%. Drawing by drawing, the new network reads 20 right that the old read wrong, and 9 wrong that it read right; 11 both read wrong. An exact paired test (McNemar's) gives p = 0.06, so the gain is likely but not certain on this many drawings. The old confusions are nearly gone: of 14 and 16 read as 17, 19 as 18, 22 or 24, 21 as 26, 52 as 17 and 58 as 56, only one 16 as 17 is left. The new mistakes: certh 29 (K-like) read as certh 2 (R-like) 3 times, since Mark curves the K's upper arm and an R's bowl, bent and opened by a gap, now looks like one; 31 as 56 twice; and 48 as 50, 52a as 52, 7 as 4, ᛦ as 9 and 16 as 17 once each.
  - **The mirror pairs** (`uv run python -m tengwar.lookalikes`) haven't got worse: on the new validation pictures, the new network mixes up 3 of the 6,800 pictures of the 17 mirror pairs, against 31 for the old network; on the old pictures, none, against 1.
  - **The Tengwar network:** its pictures took 5.4 minutes on 6 processes, and training 27.6 minutes on 6 threads. It ran the full 60 passes and kept the last, so it was still improving slowly. On the new validation pictures it reads the letter 96.84% right (bare 98.43%, with marks 96.25%), marks above 88.47%, the bar above 97.30%, the bar below 98.36%, marks below 96.77%, the s-hook 99.19%, and the whole glyph 80.25%. On the old validation pictures it reads the letter 98.79% right, against 98.42% for the old network. Its worst letters are hwesta sindarinwa (read as harma), extended tinco, osse, formen, esse nuquerna, silme and hyarmen, at 92% to 94%. Its export is 290,036 bytes, and with the rune network's 289,770, 579,806 together, inside the 600 KB budget.
  - **On Mark's Tengwar, mixed.** The letter 94.0% of 216 (90.0% to 96.4%), against 92.6%: 8 drawings gained and 5 lost, which chance explains (p = 0.58). Bare letters 94.6% of 56 (96.4%), letters with marks 93.8% of 160 (91.2%). **The whole glyph 81.9%** (76.3% to 86.5%), the same as before. The marks below and the s-hook got better: one or two dots below 19 of 22 (18), the s-hook 12 of 12 (9), the bar below 12 of 12 (11). The marks above got worse: 80.0% of 110 (71.6% to 86.4%), against 90.0%, with 15 drawings newly read wrong and 4 newly right (p = 0.02). Of the 22 read wrong, 7 are doubled acutes (6 before) and 4 acutes (none before), mostly read as curls, and 3 right curls, read as doubled. The bar above 10 of 12 (11). Letters newly read wrong include harma as hwesta, extended ungwe as unque, and thule as formen.
  - **Why the marks above got worse** isn't known. It isn't the curls' range: at high, a right curl turns less than 40° no more often than at medium (1.3% against 1.7%), though it turns further at the tight end (to 335° at the 95th percentile, against 275°). More likely, the marks are just distorted more: the smooth displacement, the wobble and the turns are as large on a mark as on a letter several times its size, and the validation pictures' marks above fell from 93.75% to 88.47%. That is untested.
  - **The height pairs** haven't got worse: on the new validation pictures, the new network reads 25 of the 2,400 pictures of the short and long carriers, yanta and hyarmen, ore and thule, and vala and formen as the other letter of their pair, against 32 for the old; on the old pictures, 15 against 20. Most are yanta and hyarmen, both ways.
  - **Found, for the next change:** Mark often draws a mark touching its letter, or nearly so, as in prompts 8, 75, 128 and 177, which are read wrong. In every training picture a mark clears the letter by at least 0.1 of the letter body (`marks.CLEAR`), so the network has never seen one touch. That may be why his doubled acutes are read as curls, before this change and after.
  - **What the demo will use:** the exported networks in `data/model/runes.json` and `tengwar.json` are now these, and the ones from before are kept as `runes-medium.*` and `tengwar-medium.*`. Mark chose to build the demo with them, and to come back to the model later, rather than train the Tengwar network again now (2026-12-03): the candidates for a second change are under "Open questions".

### 5. Glyph tab

- [x] Port the forward pass to JavaScript, and test it against PyTorch.
  - **The networks in the demo:** `uv run python -m tengwar.export` copies `data/model/runes.json` and `tengwar.json`, the networks trained on the more varied pictures (step 4, last box), into `demo/public/model/`, where the site contract puts them, and refuses if together they're over the 600 KB budget. They are 289,770 and 290,036 bytes, and the bundle is now 669 KB of its 2 MB. They're committed, so CI can test them, and the demo doesn't use them yet.
  - **The forward pass** (`demo/src/network.js`) follows `forward.py` step by step: it decodes the 16-bit weights, and for one picture returns both layers' feature maps, after ReLU and before pooling, as the network view will show them, and each head's logits. A softmax can leave out classes, for the rune system not chosen. A guess takes about 1.6 milliseconds in Node on this machine, and making the picture from a drawing about 2.5, for Mark's drawings, which have about 680 points each.
  - **Checked against PyTorch** (`tests/test_forward.py`, which writes `tests/fixtures/forward.json`): with the demo's networks loaded into PyTorch, the fixture holds the logits of every head for the 17 pictures in `tests/fixtures/pictures.json`, and both layers' feature maps for one picture of each network. The JavaScript gives the logits to within 0.000012 and the maps to within 0.000002. The fixture also holds PyTorch's answer on every head for each of Mark's 556 test drawings, from Python's pictures of them. From its own pictures of the same strokes, the demo gives the same answer on every head for every drawing, so it reads his drawings as `measure.py` scored them: runes 94.1%, the Tengwar letter 94.0% and the whole glyph 81.9%. The tests allow 1% of answers to differ, since the demo's pictures are Python's only to within 0.02 a pixel, which could tip a near tie.
  - **When the networks change,** copy them in again and write the fixture again (`uv sync --group model`, then `uv run python tests/test_forward.py`). The fixture records each network file's SHA-256, and a test fails until it's written again.
  - **Tests:** `demo/test/network.test.js` checks the logits, the maps and the answers on Mark's drawings against the fixture, that the heads are the class lists', that a few fixture drawings are read as their glyphs, the decoding of 16-bit integers, the softmax with classes left out, and that a guess takes under 15 ms. `tests/test_forward.py` checks that the fixture is of the demo's networks, that the NumPy forward pass gives its answers too, and, with PyTorch, that it's what PyTorch gives; and that the demo's networks have the class lists' heads and fit the budget.
  - The demo's version is 0.4.0.
- [ ] Show the predicted glyph, its English equivalent and the feature maps.
- [ ] Update live, and open on a sample drawing.

### 6. Glyph tab interactions

- [ ] Choose the evidence method.
- [ ] Add the hover views.
- [ ] Add the evidence view.

### 7. Word tab for runes

- [ ] Group strokes.
- [ ] Box each glyph.
- [ ] Show the word in English letters, updating when the pen lifts.

### 8. Word tab for Tengwar

- [ ] Add mark attachment.
- [ ] Add the Quenya mode table.
- [ ] Add the Sindarin mode table.
- [ ] Add the English mode table.

### 9. Page

- [ ] Write the text and model card.
- [ ] Make the stills and thumbnails.
- [ ] Publish.

### 10. Czech and German cards

The demo and write-up stay in English.

- [ ] A translated description, tagline and tags for the Czech card.
- [ ] A translated description, tagline and tags for the German card.

Step 4 is the first real test of the idea. If networks trained on synthetic data read handwriting badly, fix that before building either tab.

## Risks and open questions

The largest risk is the gap between synthetic training data and real handwriting, which step 4 of the build order measures early.

| Risk | Effect | Fallback |
| --- | --- | --- |
| Synthetic glyphs are neater than handwriting | The networks misread drawn glyphs | Vary the strokes and distort the synthetic data harder, and draw more fine-tuning samples |
| Many cirth differ by a single stroke | The rune network confuses near-identical shapes | Start with the cirth needed for English and add the rest later |
| The test set is one person's handwriting | Visitors' drawings may be read worse than the reported score | Say so in the write-up and model card; visitors can try it for themselves |
| The test set is small | Accuracy per class is too rough to report | Report overall accuracy only, with its margin |
| Marks are small; a dot below may be a pixel or two | They vanish at 48×48 | Redraw the input from strokes at a fixed line width; failing that, raise the input to 64×64 and store 8-bit weights |
| Marks multiply the combinations | Hundreds of letter-and-mark pairs to cover | Generate every pair in code for training; test on a sample of pairs |
| Marks overhang neighbouring letters; a bar above can span two | A mark is attached to the wrong letter on the Word tab | Attach by nearest centre and let the visitor tap to reassign |
| Sizing each drawing by its own ink loses its size | A short stem and a long stem become the same image: Tengwar's short and long carriers if drawn as plain strokes, and cirth 39 and 59 | Grey guide lines on the board give every drawing a fixed scale (Mark, 2026-11-29). A rune at least 0.45 of the rune's height is fitted between the lines by its ink, and a shorter one keeps its size; Tengwar keep the lines, and the network learns letters drawn a little off them (step 4) |
| Framing the input by the guide lines leaves small letters few pixels | A short letter fills only part of the 48×48 input, so its marks may vanish | Keep the close-up of the ink and give the network the drawing's position relative to the lines instead; failing that, raise the input to 64×64 (step 4) |
| English Tengwar mode has many special cases | That table takes longest | Publish with Quenya and Sindarin, and label English as partial |
| The weights outgrow the budget | The bundle nears 2 MB | Keep the hidden layer small; store 8-bit weights |

**Open questions**

- [ ] Is "Reading the Runes" right as a title, given that Tengwar are not runes?
- [ ] Are "Glyph" and "Word" the right tab names?
- [x] Which cirth to include: all of Appendix E, or only those used for English? Every certh with an Erebor value, 62 in all (Mark, 2026-11-29).
- [x] Erebor values only for Cirth, or the Daeron and Moria values as further selector options? Erebor only (Mark, 2026-11-29). The other two can be added later as tables.
- [x] Which fonts to render from, and do their licences allow it, including storing outlines of their glyphs in the demo? Fonts under the SIL Open Font License allow both, if the outlines ship with the font's copyright line and licence. There are free ones for all three scripts, listed in the README with their licences, and step 2 chooses among them (step 1).
- [x] The full list of Tengwar marks in the three modes, including hooks for a following s (step 1). 16 marks in 6 positions, including the s-hook (Mark, 2026-11-29).
- [ ] The slug: `tengwar` matches the folder, but the project covers runes too.
- [ ] Which method draws the evidence overlay (step 6).
- [ ] How to frame a drawing whose marks go beyond the guide lines (step 4). The picture runs 0.2 beyond the outer lines, so a mark below a letter that reaches the bottom line, such as the long carrier, or above a tall silme or esse, may not fit. Step 2's generator leaves such marks out (see box 5). So do 16% of the stacks of two marks in the Tengwar network's pictures, since step 3 put a gap between stacked marks (step 3, box 2). The board ends where the picture does (step 4, box 1), so such a mark can't be drawn beyond the picture, only made smaller or closer to fit on the board. The collection page asks only for marks that fit (step 4, box 3).
- [x] Should Constructium's hook above stay in the training pictures? Drawn with the pen, its wave is a lumpy bar, which may teach the network that a bar can be a hook above (step 4, box 3). Decide before the networks next train. Moot: the hook above was removed (2026-12-03).
- [x] Remove the hook above, as Mark decided (2026-12-01). It is one of the 16 marks in `reference/tengwar_marks.csv`, it has its own output in the Tengwar network, and it is in the training pictures, so removing it means training the network again. 9 test drawings carried it, prompts 30, 49, 62, 73, 114, 123, 139, 141 and 212. Removed with them on 2026-12-03 (step 4, last box).
- [ ] Should the test set keep two marks stacked above a letter? Mark has not seen two marks stacked above (2026-12-01). Still to be drawn: a vowel mark over the bar above on noldo and ampa (prompts 200 and 218).
- [x] Lower `fit_from` from 0.6 to 0.45? Yes (Mark, 2026-12-03). On his runes it lifts the score from 88.8% to 90.9%, and cirth 55a and 56a, at most 0.36 tall, stay short (step 4, box 5).
- [x] How to close the gap: raise the variation amount, the first remedy step 2 named, and how many drawings the fine-tuning set needs (step 4, box 5). More varied training pictures, without a fine-tuning set for now (Mark, 2026-12-03): see "Decisions so far" and step 4's last box.
- [x] What should the second and last change judged by the test set be, if any? The high amount lifted Mark's runes from 90.9% to 94.1%, but his Tengwar marks above fell from 90.0% to 80.0%, with the letter (94.0%, from 92.6%) and the whole glyph (81.9%) no better (step 4, last box). Candidates: vary the Tengwar marks only as much as at medium; let marks touch their letters, as Mark draws them; or a fine-tuning set. Each means training the Tengwar network again, about 30 minutes. None for now (Mark, 2026-12-03): build a working demo with these networks first, and improve the model later.
- [ ] Under what licence are Mark's drawings in `drawings/` published? The repo's MIT License covers them unless the README says otherwise (step 4, box 3).
- [x] Should visitors be able to contribute drawings, and where would those be stored? No (Mark, 2026-11-29): the site's demos have no server, analytics or cookies, so drawings come only from the local collection mode.

## Sources

- [mark-bugden.com projects](https://mark-bugden.com/projects/), with the [Judging the Journey](https://mark-bugden.com/projects/soudai/), [zombie outbreak](https://mark-bugden.com/projects/zombie-outbreak/) and [photon orbits](https://mark-bugden.com/projects/photon-orbits-5d/) pages
- [demo-kit README](https://github.com/Mark-Bugden/demo-kit#readme), for the bundle contract
- Judging the Journey's plan, `docs/plan.md` in [Mark-Bugden/soudai](https://github.com/Mark-Bugden/soudai), for the network export and 16-bit weights
- [Neural Canvas repository](https://github.com/MuhammadEssa2002/neural_canvas), README at the 28 November 2026 commit
- [Glaemscribe repository](https://github.com/BenTalagan/glaemscribe) and its [about page](https://glaemscrafu.jrrvf.com/english/about-glaemscribe.html)
- [Roboflow tengwar dataset](https://universe.roboflow.com/project-lnr1p/tengwar)
- [Tolkien Gateway: Runes](https://tolkiengateway.net/wiki/Runes)
- [Wikipedia: Cirth](https://en.wikipedia.org/wiki/Cirth)
- [UBC: Tolkien and Runes](https://faculty.arts.ubc.ca/sechard/492runes.htm)
- The sources of the class lists and reading tables, in [`reference/README.md`](../reference/README.md#sources)
- [Tecendil](https://www.tecendil.com/), an online Tengwar transcriber, for the order of the nasal bar and a vowel mark on one letter (step 2)
