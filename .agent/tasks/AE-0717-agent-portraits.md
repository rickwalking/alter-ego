# AE-0717 — Show a portrait beside each agent's name

Status: In Development
Tier: T2
Priority: Medium
Type: Feature
Area: Frontend
Owner: Unassigned
Branch: feat/ae-0717-agent-portraits
Created: 2026-12-26
Updated: 2026-12-26

## Goal

The people who use the dashboard see who is working on their carousel, in every company and in the personal studio.

## Problem

Each member of the studio team is shown as a coloured circle with the first letter of the name.

## Scope

- `AgentFace` shows the portrait of the member's role instead of the letter: in "Your team" and in "Ask … to change it"
  in the slide editor, the two places that use it today.
- Six approved portraits, one per role: research (Zaya), story (Tomás), writing (Lia), design (Davi), review (Lauren),
  autopilot (Lohan). They are stored in the repository in a small web format, cropped to the face.

## Non-Goals

- Own portraits per company, or uploading one.
- Portraits on published carousels or on the public site.

## Decisions

- The portrait belongs to the role. A company that renames a member keeps the picture of the role.
- The picture is decoration: the name stands beside it, so screen readers skip it, as they skip the letter today.
- The colour of the role stays as the ring around the picture.

## Acceptance Criteria

- [x] WHEN the team is shown THE dashboard SHALL show the portrait of each role beside the name, for every company.
- [x] WHEN a member is renamed THE portrait SHALL stay and the new name SHALL be shown.
- [x] IF a picture cannot be loaded THEN the first letter of the name SHALL be shown in the colour of the role.
- [x] THE six pictures together SHALL weigh at most 120 KB, and none SHALL be loaded on the public pages.
- [x] THE face SHALL be recognisable at 48 px, on a normal and on a high-density screen.

## Gherkin Scenarios

`frontend/tests/features/agent-portraits-ae0717.feature`

## QA Checklist

- [ ] `gates.sh frontend` (mutation in CI)
- [x] Screens at 1440 and 390 wide, in a company and in the personal studio
- [ ] The owner sees the screens before the merge

## Progress Log

- 2026-12-26: the owner approved the six portraits and this ticket.
- 2026-12-26: built; screens checked at 1440 and 390 wide in a company and in the personal studio.
