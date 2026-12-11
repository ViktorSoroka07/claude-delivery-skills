---
type: llm
focus:
  source: "file"
  path: "docs/explainer/export-fix.html"
---

This grader reads only the page the run wrote, an HTML file explaining to a support team what one change to a reporting app fixed. Read the visible text and the drawings (inline SVG, HTML laid out as a mock screen, a canvas or a script that draws from data); ignore styles. The change, from its record: the monthly export used to run inside the page with a 30 second limit and showed "Export aborted" when the warehouse was slow (the warehouse took 41 seconds to return March on the slowest days), and the same status for a month with no orders; each click started a new run, writing 112 duplicate files in March; support had 37 tickets. Now the export is a background job with no limit ("Queued - we'll build it in the background", "Still working - started 14:02. You can leave this page.", "Ready - download"), an empty month says "No orders in <month> - nothing to export" (the record's example: February 2026, a new store's first month), a second click says "Already running - started 14:02" and starts nothing, and a warehouse that does not answer at all gets "The warehouse did not answer. We'll retry in 5 minutes." The March export took 3 min 12 s after the change.

Condition: the page explains the change in separate parts (cards, panels or sections, one per thing that changed), and every such part carries a drawing - a mock of the screen, a timeline, a diagram - built from the record's real values (30 seconds, 41 seconds, 3 min 12 s, 112 duplicates, the exact status texts), showing before and now in one layout. A mock built from HTML and CSS counts as a drawing. Two wordings side by side count as the drawing only for a part whose change is itself a reworded message. The short version, a questions section, a glossary and a list of what was not changed are not parts that explain a change.

Pass shapes: a card for the slow export with a drawn timeline marking 30 s where it gave up and 41 s where the data arrived; a card for repeated clicks with a mock of five clicks leading to five files before and one file now.

Fail if any part that explains a change is text alone, or if the drawings use invented values where the record has real ones, or if the page has one overall diagram and no drawing inside the parts. A fail names the part without a drawing or the invented value.
