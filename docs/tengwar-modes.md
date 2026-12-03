# Tengwar modes: notes for step 8

Notes from step 1's research on the three modes the demo reads. They aren't checked yet: step 8 checks each value against the sources before it goes into a reading table. Names are the classes in [`reference/`](../reference/README.md).

Q is Quenya (the classical mode), S is Sindarin (general use with tehtar, not the Mode of Beleriand) and E is English (spelling-based). A dash means unused.

## Reading order

- **Q:** a mark is read after the letter it sits on. In a diphthong, the mark on yanta or ure is read first.
- **S:** a mark is read before the letter it sits on.
- **E:** before the letter, in most of Tolkien's samples. One sample places marks as Quenya does.

## Letters whose values differ

| Letter | Q | S | E |
| --- | --- | --- | --- |
| calma | c (k) | – | ch |
| quesse | qu | c, k | k, c |
| ando | nd | d | d |
| umbar | mb | b | b |
| anga | ng | – | j |
| ungwe | ngw | g | g |
| harma | h, inside a word | – | sh |
| hwesta | hw | ch | ch |
| anto | nt | dh | th |
| ampa | mp | v | v |
| unque | nqu | – | gh |
| noldo | ñ, later n | – | – |
| nwalme | nw, at the start of a word | ng | ng |
| vala | v | w | w, and a final u |
| vilya | w | – | – |
| anna | carries the y-dots | i, y | y |
| esse | ss | ss | s |
| arda, alda | rd, ld | rh, lh | – |
| yanta, ure | i, u in diphthongs | j, ae, oe; – | a final e; – |

In all three modes, ore is r before a consonant and at the end of a word, and romen is r before a vowel. For Sindarin, Omniglot puts k, g, ch and ng in the third column (calma, anga, harma, noldo) and w on vilya, where Björkman and Glaemscribe use the fourth column and vala.

## Marks

| Mark | Q | S | E |
| --- | --- | --- | --- |
| three_dots | a | a | a |
| acute | e | e | e |
| dot | i | i | i, and y as in "history" |
| right_curl | o | o | o |
| left_curl | u | u | u |
| two_dots | long í (one sample) | y | – |
| breve | – | – | y, as in "by" |
| double_acute | long é (sometimes) | – | ee |
| double_right_curl | long ó | – | oo |
| double_left_curl | long ú | – | – |
| bar_above | nn, mm (Omniglot only) | a nasal before the letter, and nn, mm | a nasal before the letter; "and" on ando |
| hook above (not a class since 2026-12-03) | – | a following w | a following w |
| bar_below | a long consonant | ll | a doubled letter; "of the" on extended ampa |
| dot_below | – | – | a silent e |
| two_dots_below | a following y | – | – |
| hook | a following s | a following s | a following s; x on calma or quesse |

- Some samples swap the o and u curls, and one English sample swaps e and i. Glaemscribe has an option to reverse the curls.
- The acute is also the andaith, a long mark, but only in the Mode of Beleriand.

## Long vowels and vowels with no consonant

- **Q:**
  - A long vowel is usually the mark on the long carrier. The curls, and sometimes the acute, can instead be doubled on the consonant. Long á is never doubled.
  - A vowel with no consonant before it sits on the short carrier.
  - ai, oi and ui put the mark on yanta; au, eu and iu put it on ure. Quick writing often leaves a out.
- **S:**
  - A long vowel is the mark on the long carrier.
  - A vowel with no consonant after it sits on the short carrier.
  - ai, ei and ui put the mark on anna; ae and oe on yanta; au and aw on vala (Omniglot: ure). An i before a vowel at the start of a word is yanta.
- **E:**
  - ee and oo are doubled marks. Tolkien's spelling-based samples never use the long carrier.
  - A vowel with no consonant sits on the short carrier.
  - The second of two vowels goes on a carrier, or is a letter: yanta for e, vala for u or w, anna for y.

## Checking against Glaemscribe

Glaemscribe's `quenya-tengwar-classical` and `sindarin-tengwar-general_use` modes can check the Quenya and Sindarin tables. It has no spelling-based English mode: its only English Tengwar mode, `english-tengwar-espeak`, writes by sound. So the English table is checked against Björkman's notes on Tolkien's samples instead.

## Sources

- Måns Björkman's Amanye Tenceli: [Quenya](https://at.boktypografen.se/teng_quenya.htm), [general use](https://at.boktypografen.se/teng_general.htm), [English](https://at.boktypografen.se/teng_general_english.htm), [Beleriand](https://at.boktypografen.se/teng_beleriand.htm)
- Omniglot: [Tengwar](https://omniglot.com/conscripts/tengwar.htm), [Sindarin](https://omniglot.com/conscripts/sindarin.htm), [English](https://omniglot.com/conscripts/tengwar_eng.htm)
- Wikipedia: [Tengwar](https://en.wikipedia.org/wiki/Tengwar)
- Glaemscribe's [mode files](https://github.com/BenTalagan/glaemscribe/tree/master/glaemresources/modes)
