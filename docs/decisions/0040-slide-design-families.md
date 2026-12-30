---
status: proposed
date: 2026-12-29
decision-makers: Pedro Marins
consulted: Claude
informed: delivery team
---

# ADR-0040: Design families are chosen per carousel and draw behind one contract

## Context and Problem Statement

Every carousel of the personal studio has the same anatomy: picture on top, dark fade, bold title, dark cards. The template
belongs to the studio's profile, so one studio has one look. Several new looks are planned, built by several people at the
same time. Where does the choice live, and how does a look plug in without changing the finished ones?

## Decision Drivers

- Existing carousels, companies and the default of a new carousel keep their design exactly.
- A look is chosen on purpose, never by a silent default.
- A new look must work with the editor (texts, looks, moves, item colours) and with the export checks.
- People who build looks in parallel should touch as few shared lines as possible.

## Considered Options

1. One studio profile per look.
2. A theme: new colours and fonts for the existing template.
3. A nullable name on the carousel, and one folder per look behind a small contract.

## Decision Outcome

Chosen: **option 3**. A profile (option 1) also carries identity, voice and rules, so a look would copy all of them. A theme
(option 2) cannot change the composition, which is the problem.

- `carousel_projects.visual_template` is null for every carousel made without a choice; the profile's template then draws it,
  through the same code as before. A name draws it with that family.
- The API accepts only registered names, only at creation, for the personal studio and for every company.
- A family receives a `FamilySlide` (words, picture, signature, place in the deck) and returns the inside of the slide. The
  page, fonts, editor attributes and checks are shared.
- Text sizes are computed on the server from measured letter widths, so preview and file are the same page. The export still
  measures the real page and refuses a text that does not fit, cannot be read or is clipped.

- A slide whose text does not fit at the smallest size is marked by the family. The export refuses it and names it, and so does
  the approval of that slide in the editor, also when nobody changed the text.

### The source of a slide

The other templates get the source from `with_source_line` in `html_template.py`. A family is drawn before that call, so it
shows the source itself: `reading.py` takes the slide's `source_line`, and every composition has a place for it.
`nodes/design.py` leaves `source_line` empty only for the insurance template, not for a family. It is one of the marked texts
of `text_marks.py`, so it can be edited on the slide.

### Companies

A company picks a family like the personal studio does; its usual design stays the default. The composition is the family's,
everything that says who speaks is the company's. It is all read from the profile stored with the carousel, so no company is
named in the code and a company made in the studio needs no deploy.

- **Colours.** A profile with a palette recolours the family. `families/brand.py` picks a deep, a bright, a strong, a pale and
  a light colour by what they look like, and each family says in `tones` which of its CSS variables takes which. A colour that
  would hide a text moves towards black or white until it can be read. The personal profile has no palette and keeps the
  family's own colours.
- **Signature.** The logo of a company is drawn whole, on a dark ground, as its usual design does; only a person's photo is cut
  to a shape. The owner's photo is never used, not even in a mode that starts with one.
- **Notices.** What the usual design says at the foot of the last slide (`gates.footer_disclaimer`, or the source of that
  slide) stands in a strip there.
- **Pictures.** No pictures are generated for a company, as before. A person can put a photo on every slide but the last.
- **Not applied.** The check for generic visuals (`gates.slop`) knows the letters, margins and objects of the usual design
  only, so its part about the drawing does not run on a family. Its part about the words does.

### Consequences

- Good: a look is one folder, a name, a line in the registry and a line in the create form.
- Good: the tests run over the registry, so a new look is tested once it is registered.
- Bad: every font and weight needs a file of measured widths. A script writes it.
- Bad: the design of an existing carousel cannot be changed yet.
- The column is added to production by the existing one-time step of the deploy.

## More Information

- [Guide: slide design families](../guides/slide-design-families.md)
- [ADR-0036: Edit slides on a draft](0036-slide-editor-draft.md)
