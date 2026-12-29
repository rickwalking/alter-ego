# carousel_points prompts

`v1/request.yaml` is added after the news content prompt (`carousel/v7`) on the
slides that show a list (`news` and `verdict`). That prompt belongs to the
released `legacy` pack, which never changes, and its answer has no place for
points: the writer put them into `draft_text`, as paragraphs or "title | text"
lines, while the list was cut from the outline. The other modes ask for their
points in their own content prompt.

`v2/request.yaml` also gives the writer the persona's
style guide for the points. The voice judge reads the points together with the
main text, but only `draft_text` was rewritten in the persona's voice, so a slide
with a warm main text and neutral points scored 34 and 35 of 100.

`v3/request.yaml` is the version in use. A title promised five choices and the
slide had room for four. The writer now joins facts instead of leaving one out,
and the number in the title is settled by code when the points are there
(`promised_points.py`).
