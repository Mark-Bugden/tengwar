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
| Tengwar marks | All the marks the three modes use, not only the five vowel tehtar: also doubled vowel marks, a bar above for a nasal, and marks below. |
| When the guess updates | Live while the pen moves on the Glyph tab; when the pen lifts on the Word tab. |
| Language | The demo and write-up are in English only, as for every project on the site. |
| Visitor drawings | Not collected. The site's demos have no server, analytics or cookies. |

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
| Synthetic words | Lay out words with [Glaemscribe](https://github.com/BenTalagan/glaemscribe), an open-source transcriber that handles Tengwar, Cirth and runes | Testing segmentation and the reading tables on the Word tab |

**How the synthetic glyphs are made**, most important first. The aim is images that look like drawings on the demo's board, not like handwriting in general: every visitor draws with the same pen, and every drawing is cropped and centred the same way.

1. **Match the pen.** Font glyphs have thick and thin strokes, and the board draws an even line. Each font glyph is thinned to its centre line and redrawn with an even pen of varying width.
2. **Generate from strokes.** There are few Tengwar fonts and fewer Cirth fonts, so fonts alone give little variety. Each glyph is stored as a few pen strokes, traced from a font, and varied at random: lengths, angles, curves, overshoots, and joins that do not quite meet. This is the main source of variety. No ready-made handwriting generator for these scripts was found, so this one is built for the project.
3. **Warp the image.** Small random rotations, slants and stretches, and gentle elastic warps that wobble the lines like an unsteady hand.
4. **Place the marks in code.** Every letter-and-mark combination is generated, with varied positions and sizes, so the extra marks cost no hand drawing for training.
5. **Replay Mark's drawings.** The collection mode records each drawing as strokes, so each fine-tuning drawing can be replayed with small changes to make many more. Test drawings are never used this way.

**Hand-drawn glyphs.** Mark draws a small set himself.

- **Collection mode:** a local-only mode of the board, left out of the published bundle, that saves each drawing's strokes and label to a file. The public demo saves and sends nothing.
- **Two sets, kept apart:** a fine-tuning set, and a test set the networks never train on.
- **Test target:** about 5 drawings per class, which is about 650 drawings before shared rune shapes are merged, plus marks on a sample of Tengwar letters rather than on every letter. That measures overall accuracy to within about 2 to 3 percentage points either way. Accuracy per class, at 5 drawings each, is too rough to report.
- **Fine-tuning set:** sized once step 4 shows how wide the gap is.
- **What the score means:** accuracy on Mark's handwriting. The write-up and model card say so, since other people's drawings may be read worse.

**Classes by script**

| Script | Classes | Notes |
| --- | --- | --- |
| Tengwar | 38 letters, and marks in several positions | 24 primary letters, 12 additional letters and 2 carriers. Marks: the five vowel tehtar (three dots, acute, single dot, right curl and left curl), doubled vowel marks, a bar above for a nasal, and marks below such as a dot and a bar. The full list for the three modes is fixed in step 1 |
| Anglo-Saxon runes | About 31 | The futhorc Tolkien used has 31 distinct characters, some with variants ([UBC](https://faculty.arts.ubc.ca/sechard/492runes.htm)) |
| Cirth | Up to about 60 | The full table is in Appendix E; the exact list is an open question below |

Classes are named by shape, not sound, because the sound depends on the script and mode. A shape that appears in both rune systems is one class.

**Fonts:** the Anglo-Saxon runes are in Unicode, so ordinary fonts can render them. Tengwar and Cirth have no standard Unicode encoding, as far as checked so far, and need dedicated fonts. Fonts are used only to make the training data and the clean glyphs. The demo cannot ship font files, so the clean glyph beside the visitor's drawing is stored as an outline in a data file, taken from a font whose licence allows it.

## Networks

Two small CNNs serve both tabs: one for Tengwar and one for runes. They share every layer up to the outputs. The script selector chooses which runs.

Drawing → preprocessing → network for the selected script → reading table → English equivalent.

The Word tab adds a splitting step before the network. Everything after it is shared with the Glyph tab.

| Part | Choice |
| --- | --- |
| Input | 48×48 greyscale, redrawn from the strokes at a fixed line width, centred on the ink and scaled to a fixed box. Redrawing, rather than shrinking the board's image, keeps small marks visible |
| Convolutions | Two 3×3 layers with 8 then 16 filters, each followed by ReLU and 2×2 max pooling |
| Maps on screen | 8 maps of 46×46, then 16 maps of 21×21 |
| Dense layer | One hidden layer of 64 units, fed by the 1,600 pooled values. Its size is set by the weight budget (see "Speed and size") |
| Tengwar outputs | A letter head with 38 classes, and one head per mark position (such as above, bar above and below), each a softmax with a "none" class. A letter can carry several marks at once |
| Rune outputs | One head with a class per distinct shape across both rune systems |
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

**Testing:** each table is checked against words transcribed by Glaemscribe, which runs in the opposite direction.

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
- **Plan:** this file becomes `docs/plan.md`, the handover between sessions, with the build order below as checkbox milestones, as in Judging the Journey.
- **On the site:** an entry in `data/projects.yaml`, the write-up in `content/projects/<slug>.md`, and the Czech and German card files. A home page project also needs a dot picture in `assets/js/project-shapes.js`.

## Build order

The Hobbit's runes go first at every stage, because they have no diacritics and read straight into English. Each step produces something that can be checked before the next one starts.

0. **Repo setup.** Create the repo, copy in the demo-kit template, add the release workflow, and release a stub.
1. **Class lists and reading tables.** Fix the glyph list for each script and the full list of Tengwar marks, and write the Anglo-Saxon rune and Cirth tables.
2. **Glyph generator.** Stroke definitions traced from fonts in, labelled 48×48 images out, with pen matching, stroke variation, warps, and marks placed in code for Tengwar.
3. **Baseline networks.** Train the rune network, then the Tengwar network, in PyTorch on synthetic data, and check the exported weights fit the budget.
4. **Drawing board.** Add preprocessing and the collection mode, draw the hand-drawn set, and measure the gap between synthetic data and handwriting.
5. **Glyph tab.** Port the forward pass to JavaScript, test it against PyTorch, and show the predicted glyph, its English equivalent and the feature maps, updating live and opening on a sample drawing.
6. **Glyph tab interactions.** Choose the evidence method, and add the hover and evidence views.
7. **Word tab for runes.** Group strokes, box each glyph, and show the word in English letters, updating when the pen lifts.
8. **Word tab for Tengwar.** Add mark attachment, then the Quenya, Sindarin and English mode tables.
9. **Page.** Write the text and model card, make the stills and thumbnails, and publish.
10. **Czech and German cards.** A translated description, tagline and tags for each. The demo and write-up stay in English.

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
| English Tengwar mode has many special cases | That table takes longest | Publish with Quenya and Sindarin, and label English as partial |
| The weights outgrow the budget | The bundle nears 2 MB | Keep the hidden layer small; store 8-bit weights |

**Open questions**

- [ ] Is "Reading the Runes" right as a title, given that Tengwar are not runes?
- [ ] Are "Glyph" and "Word" the right tab names?
- [ ] Which cirth to include: all of Appendix E, or only those used for English?
- [ ] Erebor values only for Cirth, or the Daeron and Moria values as further selector options?
- [ ] Which fonts to render from, and do their licences allow it, including storing outlines of their glyphs in the demo?
- [ ] The full list of Tengwar marks in the three modes, including hooks for a following s (step 1).
- [ ] The slug: `tengwar` matches the folder, but the project covers runes too.
- [ ] Which method draws the evidence overlay (step 6).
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
