Feature: What an agent did with my feedback is said on the page
  As a person reviewing a carousel
  I want to read what changed and what did not
  So that I do not have to compare two versions myself

  Scenario: The agent of the step says what changed
    Given a person asked for a change of slide 2
    When the plan is back for review
    Then the agent of the step says what they did
    And the changed slides are named

  Scenario: Without words of their own a plain line is shown
    Given an answer without the agent's own words
    When the step is reviewed
    Then a plain line tells what came of it

  Scenario: No feedback, no answer
    Given a step nobody gave feedback on
    When it is reviewed
    Then no agent speaks above it

  Scenario: An answer that was taken back is not shown again
    Given an answer from an earlier round
    When the new state of the carousel has none
    Then the old one is gone

  Scenario: A source is taken out on the page
    Given a research review with two sources
    When a person takes out the second one
    Then only its place is sent, without any feedback

  Scenario: The studio's own source has no button
    Given a source the studio brings itself
    When the research is reviewed
    Then it cannot be taken out

  Scenario: Nothing can be taken out while a run is going
    Given a run that is going
    When the research is shown
    Then no source has a button
