Feature: A slide text edit keeps the carousel's review gate open
  As the owner editing slide text on a carousel waiting at a review gate
  I want the carousel to keep waiting at that gate after my edit
  So that the publish page still offers "Publicar agora" and an approve still works

  # Coverage:
  #   tests/integration/test_slide_edit_keeps_review_gate.py

  Scenario: Editing slides at the final review keeps the final review waiting
    Given a carousel waiting for the owner at the final review
    When the owner saves an edit to a slide heading
    Then the workflow still reports final_review awaiting_human
    And the final review interrupt is still pending
    And the edited heading is stored on the workflow state

  Scenario: Approving the final review after a slide edit approves the edited carousel
    Given a carousel whose slides were edited while it waited at the final review
    When the owner approves the final review
    Then the carousel is approved for publish
    And the edited heading is kept

  Scenario: Editing slides on an approved carousel keeps it approved and held
    Given an approved carousel parked at the approved hold
    When the owner saves an edit to a slide heading
    Then the workflow still reports final_review approved
    And the approved hold interrupt is still pending

  Scenario: A finished thread is not patched
    Given a carousel whose workflow has no pending node
    When the owner saves an edit to a slide heading
    Then the checkpoint is not patched
