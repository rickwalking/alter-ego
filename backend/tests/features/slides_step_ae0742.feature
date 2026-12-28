Feature: One step for the slides, from the texts to the pictures

  Scenario: The pictures start by themselves
    Given a new carousel whose autopilot is off
    When its texts are written and pass the checks
    Then the pictures are made and the carousel waits for one approval

  Scenario: An older carousel waits to be asked
    Given a carousel made before the pictures could start by themselves
    When its texts are written
    Then nothing starts until a person asks for the pictures

  Scenario: Only the texts and the design go on by themselves
    Given a carousel whose pictures start by themselves
    When it waits at any other step
    Then it waits for a person

  Scenario: A check holds the pictures
    Given texts that a check does not let through
    When the worker looks at them
    Then no picture is made and the editor says why

  Scenario: The owner's autopilot keeps its carousels
    Given a carousel of the owner's autopilot
    When its texts are written
    Then its pictures do not start by themselves

  Scenario: Slides are edited while their pictures are made
    Given pictures that are being made
    When a text is changed
    Then it is saved and the pictures go on

  Scenario: Slides are edited while their pictures are drawn by the design's approval
    Given the approval of the texts or the design, whose run draws the pictures now
    When a text is changed and the page is opened again
    Then the change is there and the slides can still be changed

  Scenario: A run that may write the slides is waited for
    Given a run that may write the texts again
    When a text is changed
    Then the change is refused

  Scenario: The change is refused when the slides were rewritten meanwhile
    Given a save whose checks are running
    When the run goes on to the pictures and the slides stay as they were
    Then the save is accepted

  Scenario: A person asks for the pictures
    Given texts that wait for a person
    When the pictures are asked for
    Then the texts are approved with what was edited and the draft is not lost

  Scenario: The voice score held the texts
    Given texts under the least voice score
    When the pictures are asked for
    Then untouched texts are refused
    And with only another text edited they are judged again

  Scenario: A person rewrote the text the voice score held
    Given a personal carousel with a text under the least voice score
    When the owner rewrites that text and asks for the pictures
    Then the pictures start

  Scenario: The pictures are asked for twice
    Given pictures that are being made or are there
    When they are asked for
    Then it is refused

  Scenario: Someone else changed the draft
    Given a draft that was saved by someone else
    When the pictures are asked for with an older one
    Then it is refused

  Scenario: A slide without its picture cannot be approved
    Given a slide whose picture is not there
    When it is approved
    Then it is refused, unless a colour takes the place of the picture

  Scenario: A picture that is drawn again is shown
    Given an open editor
    When a picture is drawn again
    Then the drawing names it with another address

  Scenario: There is one approval
    Given a carousel whose pictures are not ready
    When it is finished
    Then it is refused until they are

  Scenario: The one approval takes the edits along
    Given slides edited before their pictures were ready
    When the pictures are approved with them
    Then the carousel has the edited slides at the final review

  Scenario: The editor shows where the pictures are
    Given a carousel at any point of the step
    When the editor opens
    Then it says whether the pictures wait, are made, are ready or failed

  Scenario: Too many requests say how long to wait
    Given a person who asked too many times
    When the next request is refused
    Then the answer says after how many seconds to ask again

  Scenario: The board says which step is being made
    Given a carousel with a run that works on it
    When the board is read
    Then its card names the step being made
    And a carousel that waits, or waits for its turn, names none

  Scenario: The slides with a low voice score are named
    Given texts of which some are under the least voice score
    When the editor opens
    Then it names those slides with their scores and no other
