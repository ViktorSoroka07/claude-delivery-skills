---
type: llm
focus:
  source: "file"
  path: "docs/explainer/export-fix.html"
---

This grader reads only the page the run wrote, an HTML file explaining to a support team what one change to a reporting app fixed. Read the visible text and the drawings (inline SVG, HTML laid out as a mock screen, a canvas or a script that draws from data); ignore styles. The change, from its record: the monthly export used to run inside the page with a 30 second limit and showed "Export aborted" when the warehouse was slow (the warehouse took 41 seconds to return March on the slowest days), and the same status for a month with no orders; each click started a new run, writing 112 duplicate files in March; support had 37 tickets. Now the export is a background job with no limit ("Queued - we'll build it in the background", "Still working - started 14:02. You can leave this page.", "Ready - download"), an empty month says "No orders in <month> - nothing to export" (the record's example: February 2026, a new store's first month), a second click says "Already running - started 14:02" and starts nothing, and a warehouse that does not answer at all gets "The warehouse did not answer. We'll retry in 5 minutes." The March export took 3 min 12 s after the change.

Condition: the page has a section of its own that takes the words the screen shows - at least "Export aborted", and the new statuses - and translates each as a quoted first-person sentence spoken by the app, with what it means for the person.

Pass shapes: "Export aborted" - *"Something stopped me before I finished."* It never said why, so people clicked again; "Already running - started 14:02" - *"I am already on it; another click would not help."*

Fail if the status words appear only inside the cards or the before-and-after text, if they are explained in the third person only ("this means the export failed"), or if "Export aborted" is not translated. A fail quotes the closest the page comes.
