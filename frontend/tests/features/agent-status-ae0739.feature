Feature: The person who works on a carousel says what they are doing
  As a person who waits for a carousel
  I want to see who has it now and what they are really doing
  So that the wait is not a blank "in progress"

  Scenario: The person of the work speaks
    Given a run that tells what it is doing
    When the carousel page shows it
    Then it shows the portrait and the name of who does that work
    And one line in their words, with only the facts the run told

  Scenario: Few sources are called few
    Given a search that kept two sources
    When the page shows it
    Then the line says that only two were worth keeping

  Scenario: The slides are named
    Given a run that rewrites slides 2 and 5
    When the page shows it
    Then the line names slides 2 and 5

  Scenario: The designer counts the pictures
    Given pictures of which some are ready and some are drawn now
    When the page shows it
    Then the line names the slides being drawn and the fact counts the ready ones

  Scenario: A picture that failed is told
    Given a picture that failed while others are drawn
    When the page shows it
    Then the line names its slide and says that the others go on

  Scenario: The box shows from the click on start
    Given a new carousel
    When the person starts it
    Then the researcher shows at once and says what they read
    And a start that fails takes the box away and offers to start again

  Scenario: Ready pictures are not drawn again
    Given pictures that were approved
    When the last step passes over them
    Then the reviewer stays and no picture is told as being drawn

  Scenario: Nothing was told yet
    Given a run that told nothing
    When the page knows which step it makes
    Then the person of that step says that they have it

  Scenario: Nobody knows who has the carousel
    Given a run that told nothing and whose step is not known
    When the page shows it
    Then the line says so and names no work

  Scenario: The step waits for its turn
    Given a step with one carousel ahead of it
    When the page shows it
    Then the person of the step says that they start after it
    And the portrait has no ring and no time is shown

  Scenario: A renamed person keeps the new name
    Given a company that gave the writer another name
    When the writer works
    Then the box shows the new name with the portrait of the role

  Scenario: A step that takes longer than it usually does
    Given a run past the usual time of its step
    When the page shows it
    Then it says that it is slow and offers to check
    And a long step is not called slow at the time of a short one

  Scenario: What was told ends with its step
    Given a page that shows what the writer is doing
    When the step ends or the run finishes
    Then the person stays until the state is read again
    And that line is not shown for the next step

  Scenario: The live box is not read aloud every minute
    Given a run whose clock moves
    When a screen reader is on the page
    Then only the name and the line are announced, not the time
