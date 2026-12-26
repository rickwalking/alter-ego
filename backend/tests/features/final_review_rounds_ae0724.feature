Feature: A company's final review comes to an end
  As the person who approves a company's carousels
  I want each review to go on from the last one
  So that correcting what it asked for is enough to finish the carousel

  Scenario: The reviewer goes on from its last review
    Given a company's carousel whose final review failed
    When a slide is corrected and the carousel is scored again
    Then the reviewer reads its earlier comments and which slides changed

  Scenario: A new point on a slide that did not change is left out
    Given a rule that passed in the last review
    When the next review fails it only for slides that did not change
    Then the rule keeps its last score

  Scenario: A new point on a slide that changed counts
    Given a rule that passed in the last review
    When the next review fails it for a slide that changed
    Then the approval waits for that slide

  Scenario: An earlier comment that still holds counts
    Given a rule that failed in the last review
    When the next review fails it for a slide it named before
    Then the approval still waits for that slide

  Scenario: Corrected comments are enough
    Given a rule that failed in the last review
    When the next review fails it only for other slides that did not change
    Then the rule reaches its minimum

  Scenario: A reason is refused before two rounds failed
    Given a company's carousel whose final review failed once
    When a person approves it with a written reason
    Then the approval is refused as below the minimum

  Scenario: After two failed rounds a person approves with a written reason
    Given a company's carousel whose final review failed twice in a row
    When a person approves it with a written reason
    Then it is approved without another scoring
    And the reason, the person, the time and the low scores are stored
    And the audit log has them too
    And the count of failed rounds starts again

  Scenario: After two failed rounds an approval without a reason still waits
    Given a company's carousel whose final review failed twice in a row
    When it is approved without a reason, or by a publish
    Then the approval is refused as below the minimum

  Scenario: The reason counts only for the text that was scored
    Given a company's carousel whose final review failed twice in a row
    When a person sends a reason together with a changed text
    Then the new text is scored and its scores decide

  Scenario: No reason gets past the legal rules
    Given a company's carousel whose final review failed twice in a row
    And a slide that breaks a claim rule
    When a person approves it with a written reason
    Then the approval is refused because of the claim rule

  Scenario: The autopilot cannot give a reason
    Given a company's carousel whose final review failed twice in a row
    When the autopilot sends a reason with its approval
    Then the reason is left out
