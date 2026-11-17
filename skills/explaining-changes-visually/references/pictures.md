# A picture inside a card

Read this before drawing a card's picture. Every card gets one; the kind follows from what the person met.

## Pick the kind by what the person met

- **Something they were told or shown** (a path, a message, a label, a value) → the value itself, once under Before and once under Now, each with a short label saying where it appeared, and the differing part marked.
- **A list or a count** (rows that show or do not, rows that count toward a total) → the rows, with the same rows in the same order on both sides, and the one that moved marked.
- **Something they typed or pressed** → three lines per case: where it was done, what ran, the result. Repeat the lines for each case the change tells apart.
- **A layout** (a control out of reach, a width that jumps, a header that scrolls away) → a small sketch of the screen from plain blocks, at the size or state where it went wrong, with the real measurement in the caption.
- **Cases that differ by degree** (one layer, two, three; a short input and a long one) → a small table, one row per case, with a Before and a Now column.
- **A structure with direction** (branches, a hand-off, what points at what) → a small drawing with one arrow per relation and a legend line for each arrow.

## How to build it

- **Draw what the person saw**, with the record's real values. Where a name or a path would expose someone, use a fixture name and say the names are examples.
- **The Before and Now pictures share one layout**, so the difference is the only thing that changes between them: the same rows in the same order, the same sketch with one part moved.
- **Mark the part that changed** with the warning colour in Before and the success colour in Now; leave the rest neutral. End each side with one short verdict chip in the person's words.
- **Build it from small HTML blocks** styled with the template's colour tokens, so it follows light and dark, or from a small inline SVG whose colours come from the same tokens. An image file is the wrong tool: it cannot follow the theme and cannot be read by a screen reader.
- **Keep labels clear of lines.** In a drawing, look at each label in the rendered page; one that sits on a line is moved before the page is handed over.

Check the picture's numbers against its card's sentences: they are two statements of one fact, and a reader trusts the picture.
