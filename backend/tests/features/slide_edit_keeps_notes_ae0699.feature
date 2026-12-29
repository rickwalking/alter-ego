Feature: Saving slide text changes only the text that was given
  As the owner editing or repairing a carousel
  I want everything I did not touch to stay as it was stored
  So that the longer notes and image prompts behind my slides are never lost

  # Coverage:
  #   tests/unit/application/test_slide_edit_keeps_notes_ae0699.py

  Scenario: An edited slide keeps its notes and image prompt
    Given a completed carousel whose slides store longer notes and an image prompt
    When the owner saves a new heading for one slide
    Then that slide has the new heading
    And its notes in both languages and its image prompt are unchanged

  Scenario: A slide without a changed text is not rewritten
    Given a completed carousel with two slides
    When the owner saves an edit that changes only the first slide
    Then only the first slide is reported as updated
    And the second slide is stored exactly as before

  Scenario: Saving the same text again rewrites no slide
    Given a completed carousel
    When the owner saves a slide with the text it already has
    Then no slide is reported as updated

  Scenario: A repair keeps the notes and image prompt
    Given a completed carousel with raw draft labels in one slide body
    When the carousel is repaired
    Then the slide body is clean
    And its notes and its image prompt are unchanged

  Scenario: Cards removed in an edit are removed
    Given a slide with cards in both languages
    When the owner saves the slide without the cards
    Then the cards are gone in both languages
    And the notes and the image prompt are unchanged

  Scenario: Cards removed in one language stay in the other
    Given a slide with cards in both languages
    When the owner saves the English side without the cards
    Then the Portuguese cards are unchanged
    And the carousel is reported as having different shapes in the two languages

  Scenario: An empty English body beside cards stays empty
    Given a slide with English cards and an empty English body
    When the owner saves a new heading for another slide
    Then the report names the missing English body and nothing else
    And the workflow state holds the empty English body
    And the English slide shows no Portuguese text

  Scenario: A missing English body without cards is still reported
    Given a slide without cards whose English body is empty
    When the owner saves a new Portuguese heading for it
    Then the report blocks the slide
    And the Portuguese body is not stored as the English body

  Scenario: Portuguese text in the English body is still reported
    Given a slide with English cards
    When the owner saves Portuguese text as its English body
    Then the report blocks the slide

  Scenario: A failed save leaves the slides as they were
    Given a completed carousel with two slides
    When the save fails after the slides were written
    Then no slide has the new text
    And the carousel is not marked for a new publish
