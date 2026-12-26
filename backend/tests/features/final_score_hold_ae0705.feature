Feature: A company's carousel is approved only when it passes its own quality rules
  As the person who approves a company's carousels
  I want the final approval to wait while a score is below its minimum
  So that an approved carousel has passed the rules of its company

  Scenario: The final review shows the scores of the saved text
    Given a company's carousel whose texts a person changed after they were scored
    When its images are approved
    Then the saved text is scored before the final review opens
    And each score names the slides that lower it

  Scenario: A score below its minimum holds the final approval
    Given a company's carousel at the final review with a score below its minimum
    When a person approves it
    Then the approval is refused as below the minimum
    And the page names the score and the slides

  Scenario: A text changed at the final review is scored before the approval counts
    Given a company's carousel at the final review with a score below its minimum
    When a person approves it with a changed text
    Then the new text is scored
    And the carousel is approved when every score reaches its minimum
    And it stays at the final review with the new scores when one does not

  Scenario: Nothing is published on an approval the scores held
    Given a company's carousel at the final review whose saved text is not scored yet
    When a publish approves it and the text scores below its minimum
    Then the approval counts as held, not as given
    And the same publish is approved once the text reaches its minimum

  Scenario: The same text is not scored twice
    Given a company's carousel at the final review with every score at its minimum
    When a person approves it without a change
    Then it is approved with no new scoring

  Scenario: A carousel that could not be scored waits
    Given a company's carousel whose scoring failed
    When a person approves it
    Then the scoring is tried again
    And it stays at the final review, which says it could not be scored, while the scoring fails

  Scenario: A company's carousel without a rubric is approved as before
    Given a company's carousel with no rubric
    When a person approves it at the final review
    Then it is approved with no scoring

  Scenario: A personal carousel is approved as before
    Given a personal carousel at the final review with a score below its minimum
    When a person approves it
    Then it is approved with no new scoring
    And its page shows the scores without a hold

  Scenario: A company added later has the hold
    Given a carousel of a company made up for the test, with a score below its minimum
    When a person approves it at the final review
    Then the approval is refused as below the minimum
