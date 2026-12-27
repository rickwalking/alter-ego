Feature: The slide editor edits exactly the text each slide shows
  As the owner editing a carousel's slide text
  I want every structured item field I edit to be the one the slide displays
  So that my edits to a checklist slide appear on the slide

  Scenario: A start response or a live update keeps the checklist slides
    Given the editor holds the checklist slides of the workflow state
    When a workflow event that does not carry them arrives
    Then the checklist slides are kept
