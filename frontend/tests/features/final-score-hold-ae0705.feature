Feature: The final review says which scores hold the approval
  As the person who approves a company's carousels
  I want to read which score is too low and on which slides
  So that I know what to correct before approving

  Scenario: A low score is named with its slides
    Given a company's carousel at the final review with a score below its minimum
    Then the page names the score, its minimum and the slides that lower it

  Scenario: A carousel that could not be scored says so
    Given a company's carousel at the final review whose scoring failed
    Then the page says it could not be scored and that approving again repeats it

  Scenario: Nothing is said when nothing holds the approval
    Given a carousel whose scores reach their minimum, or that is already approved
    Then the page has no notice about scores

  Scenario: The personal studio has no hold
    Given a personal carousel at the final review with a score below its minimum
    Then the page has no notice about scores
