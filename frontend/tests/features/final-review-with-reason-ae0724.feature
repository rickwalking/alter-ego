Feature: A person ends a review that failed twice
  As the person who approves a company's carousels
  I want to approve with a written reason when I disagree with the scores
  So that a finished carousel does not wait forever

  Scenario: The reason is offered after two failed reviews
    Given a company's carousel at the final review that failed twice in a row
    Then the page offers to approve with a reason
    And the button waits until a reason is written

  Scenario: The reason is not offered earlier
    Given a carousel whose review failed once, or that passed, or that is at another step
    Then the page does not offer to approve with a reason

  Scenario: The reason is sent with the approval
    When a person writes a reason and approves with it
    Then the approval carries the reason

  Scenario: The reason is shown with the scores
    Given a carousel approved with a reason
    Then its quality scores show the reason
