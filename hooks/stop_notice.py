"""What a stop's `systemMessage` tells the person watching, which no model
reads. One definition, so the stopping hooks cannot drift apart."""

PLANNED = "This is a planned stop: nothing failed"
NOTHING_NEEDED = PLANNED + ", and nothing is needed from you."
MAY_BE_ASKED = PLANNED + ". Claude Code may ask you to allow the move."
