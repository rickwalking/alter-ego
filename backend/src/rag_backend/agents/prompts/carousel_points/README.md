# carousel_points prompts

`v1/request.yaml` is added after the news content prompt (`carousel/v7`) on the
slides that show a list (`news` and `verdict`). That prompt belongs to the
released `legacy` pack, which never changes, and its answer has no place for
points: the writer put them into `draft_text`, as paragraphs or "title | text"
lines, while the list was cut from the outline. The other modes ask for their
points in their own content prompt.
