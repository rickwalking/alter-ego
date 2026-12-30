# Found cover prompts

The autopilot finds a real photo for the cover of a news carousel (ADR-0043). Both prompts run on the
fast model of the settings and answer with one JSON object.

- `v1/keywords.yaml`: what to search for, when the topic brought no searches or they found nothing.
- `v1/judge.yaml`: what is on each found photo, and what links it to the news. The model only
  describes; the rules in `modules/autopilot/domain/found_cover.py` decide. One picture is a sign with a
  random number: without that number the answer is dropped, because the model did not see the pictures.
