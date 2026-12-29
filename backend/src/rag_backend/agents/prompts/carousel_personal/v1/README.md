# carousel_personal/v1

Prompts of the modes the personal studio gained after its first pack: `educational`, `story` and `curiosities`. Used by
the `personal/v1` pack, which `PromptScope.mode_pack` picks for those modes.

- They name no sector and no author. The voice comes from the persona chosen for the carousel.
- `outline`, `content` and `caption` serve the three modes; the roles of the contract pick the instructions. Each mode has
  its own `hook`.
- A story only tells what the topic, the brief or the sources say. Educational and curiosities slides name their source.
- `persona_enforce` and `persona_evaluate` keep the persona to its way of speaking: the mode decides the structure, so a
  persona that likes pairs of myth and fact does not bring them into a story.
- `content` gets that guide too, so the points are written in the persona's voice and not only the body.
- `voice_rewrite` is up to three more tries, before a person reads the slides, for a slide under the voice limit. `slide_fix` is
  the button of the review. Both get the plan of the slide and may not change who did what.
- The corrections of the research come at the start of the brief. The outline and the opening lines put them above the
  sources.
- The outline sees where each source comes from, so it can tell a museum from a blog when two of them disagree.
- Text from outside always goes through the `data` filter; startup refuses a template that prints it bare.
