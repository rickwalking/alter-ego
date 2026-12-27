Feature: A failed picture is told as a failure
  The page names the slides and offers a new try, not an approval.

  Scenario: The stream does not turn a failure into an approval
    Given a carousel whose picture step failed
    When the stream says that the same step is approved
    Then the page reads the state again before it changes anything

  Scenario: The notice offers a new try first
    Given a failed step that can be tried again
    When a person opens the carousel
    Then the new try is inside the notice, before starting over

  Scenario: A failure with named slides does not ask to start over
    Given a picture that was not made
    When a person opens the carousel
    Then the notice names the slide
    And it does not say to try from the beginning

  Scenario: Starting over waits until the page knows of another way
    Given a step that broke while the page was open
    When the page does not know yet what can be done
    Then it says that it is looking
    And it does not offer to start over

  Scenario: The new try shows soon after the failure
    Given a step that broke while the page was open
    When the queue ends the run a moment later
    Then the page asks again every two seconds until it knows

  Scenario: Only a new try that broke is told as one
    Given a step that broke for the first time
    When a person opens the carousel
    Then nothing says that a new try failed
    And no internal code is shown
