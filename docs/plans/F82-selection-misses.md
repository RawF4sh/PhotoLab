# F82. Understand a missed selection

Status: built and checked locally on 2026-12-13. Size S.

## Job

A photograph can contain trees even when Trees produces no usable mask. Explain whether the
detector returned no candidate, missed a score or area limit, or returned a candidate that did
not survive into the visible selection. Preserve ignored masks and keep the reveal check separate.

## Directions considered

An automatic second search adds latency and can change edits. A separate troubleshooting sheet
hides the photo. Instead use a disclosure under Regions for each missed term, with a reason and
a route to the existing search field or oval. Reuse the current selection when the name already
has a mask. Display the measured score on a selected mask.

## Decisions taken without the owner

Show the score and coverage tests from the active concept metadata. Use explicit retries, never
choose an alternative term or change a cutoff on the photographer's behalf. For the demo finder,
which only recognizes a few terms, avoid presenting stub scores as detector evidence.

## Result

On the mountain copy the Trees search scored 0.422 with a minimum of 0.450. Conifers also
produced no usable mask. On the crew copy Subject returned no area and a deliberate People
search selected 15% of the frame. The finder still assigns part of the forest to Grass.
Known-name searches kept the existing preview and edit. No decisions or quality thresholds changed.
