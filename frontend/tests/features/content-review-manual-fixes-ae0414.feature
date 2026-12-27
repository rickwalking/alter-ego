Feature: Content review shows, edits and submits every slide honestly (AE-0414)
  As a carousel owner at the content gate
  I want every slide and every flagged field to be reviewable and editable
  So that I can fix the blockers by hand without losing or corrupting copy

  # QA report 2026-10-16: B10, B11, B04, B09, B02 (frontend part), B29, B24 (violation messages)
  # Tests:
  #   src/modules/editorial/workspace/lib/presentation-slide-resolution.test.ts
  #   src/modules/editorial/workspace/components/auto-repair-button.test.tsx
  #   src/modules/editorial/workspace/hooks/use-editorial-workflow.manual-fixes.test.ts

  # B10
  Scenario: Every slide renders even when some drafts lack presentations
    Given a deck of 7 slides in "localized_slides"
    And only slides 1, 2, 6 and 7 carry "presentation_pt" and "presentation_en" in their drafts
    When the owner opens the content review
    Then slides 1 to 7 are all rendered as cards

  Scenario: The validated localized copy wins over the draft copy of the same slide
    Given slide 2 has a draft presentation and a different localized copy
    When the owner opens the content review
    Then slide 2 shows the localized copy (the copy the violations point at)

  Scenario: A malformed localized slide falls back to its draft presentation
    Given slide 1's localized PT body is raw JSON and its draft has a structured presentation
    When the owner opens the content review
    Then slide 1 shows the draft presentation

  # B09
  Scenario: Auto-fix that cannot fix anything says so
    Given "POST /repair" returns status "noop" with remaining codes and 38 blocking violations
    When the owner clicks "Fix issues automatically"
    Then the UI says it could not fix 38 issues automatically
    And it does not claim that nothing was needed
    And it does not re-read the workflow state

  Scenario: Auto-fix with nothing left says there was nothing to fix
    Given "POST /repair" returns status "noop" with no violations
    When the owner clicks "Fix issues automatically"
    Then the UI says there was nothing to fix automatically

  # B02 (frontend part)
  Scenario: A rejected manual fix shows a translated message and no page error
    Given "POST /workflow/resume" answers 422 "edited_localized_slides_phase_not_allowed"
    When the owner submits manual fixes
    Then the workflow error shows the translated message, not the raw code
    And the submission resolves without an uncaught rejection
