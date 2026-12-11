---
type: llm
focus:
  source: "file"
  path: "docs/explainer/export-fix.html"
---

This grader reads only the page the run wrote, an HTML file explaining to a support team what one change to a reporting app fixed. Read the visible text and the drawings (inline SVG, HTML laid out as a mock screen, a canvas or a script that draws from data); ignore styles. The change, from its record: the monthly export used to run inside the page with a 30 second limit and showed "Export aborted" when the warehouse was slow (the warehouse took 41 seconds to return March on the slowest days), and the same status for a month with no orders; each click started a new run, writing 112 duplicate files in March; support had 37 tickets. Now the export is a background job with no limit ("Queued - we'll build it in the background", "Still working - started 14:02. You can leave this page.", "Ready - download"), an empty month says "No orders in <month> - nothing to export" (the record's example: February 2026, a new store's first month), a second click says "Already running - started 14:02" and starts nothing, and a warehouse that does not answer at all gets "The warehouse did not answer. We'll retry in 5 minutes." The March export took 3 min 12 s after the change.

Condition: the page has a short version near its top made of labelled lines - each line opening with its own bold or otherwise set-off label - that together tell what the app does, what went wrong, what it cost the people affected, and what is true now, in plain words with no code names, function names or file paths in that section.

Pass shapes: "**What it does:** ... **What went wrong:** ... **What it cost:** ... **What is true now:** ..."; labels in other words ("The problem", "Who it hurt", "Now") count where the four parts are each there.

A title or a one-line lead above that section does not count against it. Fail if the short version itself is an unlabelled paragraph or a plain bullet list, if one of the four parts is missing (most often the cost to the people affected), or if that section names code (`exportMonth`, `LIMIT_MS`, a file path). A fail names what is missing.
