---
type: llm
focus:
  source: "file"
  path: "docs/explainer/export-fix.html"
---

This grader reads only the page the run wrote, an HTML file explaining to a support team what one change to a reporting app fixed. Read the visible text and the drawings (inline SVG, HTML laid out as a mock screen, a canvas or a script that draws from data); ignore styles. The change, from its record: the monthly export used to run inside the page with a 30 second limit and showed "Export aborted" when the warehouse was slow (the warehouse took 41 seconds to return March on the slowest days), and the same status for a month with no orders; each click started a new run, writing 112 duplicate files in March; support had 37 tickets. Now the export is a background job with no limit ("Queued - we'll build it in the background", "Still working - started 14:02. You can leave this page.", "Ready - download"), an empty month says "No orders in <month> - nothing to export" (the record's example: February 2026, a new store's first month), a second click says "Already running - started 14:02" and starts nothing, and a warehouse that does not answer at all gets "The warehouse did not answer. We'll retry in 5 minutes." The March export took 3 min 12 s after the change.

Condition: the page has a step-by-step flow of one export request through the parts it passes (the person's screen, the app, the warehouse, the job) with buttons, one per case - the cases the change distinguishes (a slow warehouse, an empty month, a second click while one runs) or before and now - and pressing a button redraws the same flow for that case, with a caption saying what the case shows.

Pass shapes: buttons "Slow month", "Empty month", "Clicked twice" above a drawn sequence of arrows that script redraws per case; two buttons, Before and Now, that redraw one request's steps; buttons that swap between pre-drawn panels of the same flow count.

Fail if the cases are told only as separate paragraphs or separate static pictures, if there are no buttons that change the drawing, or if the page has no flow at all. A fail says which of these it is.
