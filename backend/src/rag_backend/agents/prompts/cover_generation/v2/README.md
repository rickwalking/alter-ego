# Cover generation prompts v2

Loaded through `agents.prompts.registry` (AE-0689).

- `edit.yaml` — an automatic slide-1 cover whose scene was written (`cover_prompt/v3`). Face, hair,
  skin tone and build come from the owner's library photos; clothes, pose, place and light come from
  the direction. It drops v1's fixed "natural light", since the direction names the light.

Covers the owner asks for by hand, and automatic covers without a written scene, stay on v1. The
text-only `generate.yaml` exists only in v1.
