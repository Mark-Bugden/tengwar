# Reference tables

The hand-checked tables from step 1 of the plan: the shapes the two networks learn (their classes), and the reading tables that turn a shape into its English equivalent. Tengwar's reading tables, one per mode, come in step 8.

| File | One row per | Columns |
| --- | --- | --- |
| [`runes.csv`](runes.csv) | shape the rune network learns (68) | class, certh number, Cirth code point, the Unicode rune with the same shape, shape |
| [`hobbit.csv`](hobbit.csv) | rune The Hobbit uses (29) | class, rune, value, other letters it writes, note |
| [`erebor.csv`](erebor.csv) | certh with an Erebor value (62) | class, value, other letters it writes, note |
| [`tengwar_letters.csv`](tengwar_letters.csv) | letter the Tengwar network learns (45) | class, group, code point, shape |
| [`tengwar_marks.csv`](tengwar_marks.csv) | mark the Tengwar network learns (16) | class, position, code point(s), shape, note |

[`guide_lines.json`](guide_lines.json) holds the board's guide lines, from step 2 (see "Guide lines" below).

A class is one shape a network can answer with. Classes are named by shape, not by sound, because the sound depends on the script and mode.

## runes.csv

One rune network reads both rune systems, so a shape the two share is one class, and the selector decides how it reads (plan, "Networks").

- **Cirth** are named by their number in Appendix E's table: `certh_01` to `certh_60`. Six cirth have a second form, which takes the number and an `a`, as Wikipedia numbers them: `certh_38a`, `certh_45a`, `certh_51a`, `certh_52a`, `certh_55a` and `certh_56a`.
- **Runes with no certh of the same shape** are named after their Unicode character: `rune_k`, `rune_yr`, `rune_stan` and `rune_eoh`.
- **`cirth`** is the code point in the ConScript Unicode Registry's layout, which the free Cirth fonts (Constructium, Alco Sans, Fairfax HD) use. Each was checked by drawing the font's glyph beside Wikipedia's image of the certh with that number: all 66 agree. Constructium draws 55a and 56a as wavy lines, where Wikipedia and Alco Sans draw a short straight stroke.
- **`runic`** is the Unicode rune with the same shape, if any, checked by drawing the two side by side in Noto Sans Runic, BabelStone Runic, Constructium and Alco Sans. 27 cirth have one, and 25 of the 29 runes The Hobbit uses have the shape of a certh. For example ᚹ, w in The Hobbit, has the shape of certh 1, p in Erebor. Only certh 39 (ᛁ, i) reads the same in both.
- **`shape`** describes the shape in words, for checking drawings by eye.

The 68 classes are the 62 cirth in `erebor.csv`, two cirth shapes only The Hobbit uses (`certh_32` for n and `certh_51a` for e), and the four runes above.

## hobbit.csv

The Anglo-Saxon runes as Tolkien used them in The Hobbit: on Thror's Map, the title page and the dust jacket. Mostly one rune per English letter, with single runes for some pairs.

- **`value`** is the English letter or letters the rune stands for, and **`also`** the other letters it writes: ᛁ writes j as well as i (IOURNEY), and ᚢ writes v as well as u (FIUE).
- **Letters with no rune:** q is written cw, ᚳᚹ. Tolkien writes ck as two runes, ᚳᛱ.
- **a** is ᚫ, as in Everson and West's Unicode proposal, which gives the readings of the map and title page. Lindberg also writes the a of "last" with ᚪ, a near twin of ᚫ. It's left out, since both would read a.
- **x and z** appear in no Hobbit text, and the sources disagree. The table follows Wikipedia and Lindberg: ᛉ for x and ᛣ for z. Everson and West give ᛦ for z, and Lindberg says Tolkien's own rune chart uses different runes for both.
- **ᛇ (eo)** appears once, in "George" on the title page.
- **Left out:** ᛲ (sh) and ᛳ (oo). Unicode added them for Tolkien, but they come from a 1947 postcard, not The Hobbit, which writes sh as ᛋᚻ and oo as ᚩ. Their shapes are cirth 41 and 5, so the network learns them anyway.

## erebor.csv

The Cirth with the values the Dwarves of Erebor used for the languages of Men: the form Tolkien used to write English in Cirth, on the title page of The Lord of the Rings, on Balin's tomb and in the Book of Mazarbul. Mark chose on 2026-11-29 to include every certh with an Erebor value, and Erebor values only.

- **Values** are Wikipedia's "Mode of Erebor" table, which agrees with Omniglot and blackspeech.de, and with Tolkien Gateway except that its table gives 34 as h, which looks like an error. Two values are written differently: certh 17 is x, the letter that spells its sound (Wikipedia writes ks), and cirth 55 and 56, which Wikipedia gives only as sounds, take their phonetic symbols, ə and ʌ.
- **Four cirth come from the Book of Mazarbul**, which Wikipedia lists apart from the main table as English uses: 38 (ou, ow), 38a (eu, ew), 47 (ee) and 51 (oo).
- **Some values have two cirth:** g (19 and 29), gh (21 and 30), n (22 and 53) and s (34 and 35), and each second form (45a, 52a, 55a, 56a) reads like its first.
- **Left out:**
  - **32** has no Erebor value. It stays a class because it is The Hobbit's n.
  - **49** is long a in some sources and unused in Erebor in others.
  - **59**, "+h", is a half-height stem. Sized by its own ink, a drawing of it is the same image as 39, a full-height one. The guide lines planned for the board (step 4 of the plan) keep the two apart, so 59 can come back then.
  - **The other Book of Mazarbul signs**, for ll, "the", ai, au, ea and oa, aren't in Appendix E's table, and the sources give them no agreed code point.

## tengwar_letters.csv

The 24 primary letters, the 12 additional ones and the 2 carriers, plus two letters from Tolkien's English samples with a stem that runs both up and down: extended anto for "the" and extended ampa for "of". Mark chose on 2026-11-29 to add those two. "of the" and "and" need no letter of their own: "of the" is extended ampa with a bar below, and "and" is ando with a bar above, so the network reads them as a letter and a mark.

Mark added five more on 2026-11-30, before the Tengwar network was trained: the letters the Tecendil Tengwar Handbook (Arno Gourdol, [tecendil.com/tengwar-handbook](https://www.tecendil.com/tengwar-handbook/)) uses in English. They are osse, for "ea", and four extended letters: extended tinco for "th" sounded t ("Thomas"), extended parma for "ph", extended quesse for "ch" or "ck" sounded k ("echo"), and extended ungwe for a silent "gh" ("Hugh"). Tecendil is a widely used online transcriber, so visitors may draw them.

- **Names** are the usual Quenya names, without accents: `thule` is thúlë (or súlë), `harma` is also called aha. The four extended letters added on 2026-11-30 take the Tecendil Tengwar Handbook's names, after the letter with its stem down.
- **`ftf`** is the code point in the Free Tengwar Font Project's layout. Every free Tengwar font checked uses it: Alcarin Tengwar, Constructium, Tengwar Formal CSUR, Tengwar Telcontar and FreeMonoTengwar, whose glyph names confirm each letter. The 1998 ConScript chart puts the letters from U+E018 up elsewhere.
- **Left out:** halla, a bare tall stem written in Quenya before l and r, of which no samples are known, and which the Tecendil Tengwar Handbook isn't sure of in English; and extended calma and extended anga, to which the Tecendil Tengwar Handbook gives no value.

## tengwar_marks.csv

The marks written above or below a letter, or joined to it. Each **position** is one output of the network, which says which mark, if any, is there. A letter can carry one mark in each position at once, such as a vowel, a bar above and a hook.

| Position | Marks | What they write |
| --- | --- | --- |
| `above` | three dots, acute, dot, right curl, left curl, two dots, breve, and doubled acute and curls | vowels, and long vowels or ee and oo |
| `bar_above` | a bar | a nasal before the letter |
| `bar_below` | a bar | a doubled consonant |
| `below` | one dot or two | a silent e (English), or a following y (Quenya) |
| `hook` | a hook joined to the bow | a following s |

Their readings differ between the modes, and come with the mode tables in step 8. Mark chose 16 marks on 2026-11-29, and removed the hook above for a following w on 2026-12-03, since he has never seen it used, which leaves 15. Two rarer marks are left out too: three dots below (one sample, a variant of two dots below) and a short stroke below for a long vowel (modern use only).

The Free Tengwar Font Project treats the doubled marks as two single marks, and Tengwar Formal CSUR and Tengwar Telcontar have no glyphs for them, so step 2's generator should draw each as a pair.

## Guide lines

The board shows grey guide lines, like a school exercise book, and each drawing's size and height are taken from them (plan, "Decisions so far"). The glyph generator places its glyphs on the same lines, and the board in step 4 must draw them where this file says.

- **`lines`**: two for runes (the foot and the top of a rune) and four for Tengwar (the descender line, the baseline, the top of the letter body and the ascender line). Heights are in units of the rune's height or of the letter body's height, with y up from the baseline.
- **`frame`**: the strip of the board, bottom to top, that the network's picture shows. Across, the picture keeps the same scale, centred on the drawing.
- **`size`**: the picture's size in pixels, 48 by 48.
- **`pen`**: the width in pixels, of the 48, of the even line the picture is redrawn with.
- **`fit_from`**, for runes only: a rune drawn at least this tall, in rune heights, is stretched or shrunk, keeping its shape, to reach from one line to the other before the network sees it. A shorter drawing, such as certh 55a or 56a, keeps its size. Mark chose this on 2026-11-30, at 0.6, and lowered it to 0.45 on 2026-12-03, when 8 of his test runes drawn 0.54 to 0.59 tall were left unfitted (plan, step 4).

Mark chose the Tengwar lines' spacing on 2026-11-29: stems run 0.75 of the letter body's height above and below it. Each frame reaches 0.2 beyond the outer lines for Tengwar, and 0.15 for runes. He chose the pen's width, 2.5 pixels, the same day.

## Sources

Checked 2026-11-29. The tables take facts from these sources, not images or text from Tolkien's books.

- Michael Everson and Andrew West, [N4013R](https://www.unicode.org/wg2/docs/n4013.pdf) (2011), the proposal that added U+16F1–U+16F8 to Unicode, with the readings of the Hobbit texts
- Wikipedia: [Cirth](https://en.wikipedia.org/wiki/Cirth) (its Erebor table, and its images of each certh), [Modern runic writing](https://en.wikipedia.org/wiki/Modern_runic_writing#J._R._R._Tolkien) and [Tengwar](https://en.wikipedia.org/wiki/Tengwar)
- Per Lindberg, [Tolkien's English Runes](http://www.forodrim.org/daeron/runes-eng.pdf) (2016), read through the Wayback Machine
- [Tolkien Gateway](https://tolkiengateway.net/wiki/Cirth) on the Cirth and the Erebor mode, read through the Wayback Machine
- [Omniglot](https://www.omniglot.com/conscripts/cirth.htm) and [blackspeech.de](https://blackspeech.de/new/wiki/doku.php?id=cirth) on the Cirth
- Michael Everson's [ConScript Cirth chart](https://www.evertype.com/standards/csur/cirth.html) and [Tengwar chart](https://www.evertype.com/standards/csur/tengwar.html), and the [Free Tengwar Font Project's mapping](https://freetengwar.sourceforge.net/mapping.html)
- Måns Björkman's Amanye Tenceli, on [Quenya](https://at.boktypografen.se/teng_quenya.htm), [general use](https://at.boktypografen.se/teng_general.htm) and [English](https://at.boktypografen.se/teng_general_english.htm) Tengwar
- [Glaemscribe](https://github.com/BenTalagan/glaemscribe)'s mode files, `quenya-tengwar-classical` and `sindarin-tengwar-general_use`, for the marks
