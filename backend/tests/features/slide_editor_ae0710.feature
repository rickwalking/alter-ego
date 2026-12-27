Feature: Edit the slides as they look
  The slides are edited on the drawing the final files are made from. The work is a
  draft: the carousel's own slides and files change only when it is finished.

  Background:
    Given a carousel whose slides are written

  Scenario: Typing changes the slide
    Given a slide open in the editor
    When its title is typed over
    Then the drawing shows the new title and it is saved

  Scenario: Undo and redo
    Given two changes
    When undo is used twice and redo once
    Then only the first change is there

  Scenario: Someone else saved first
    Given two people with the same slide open
    When the second one saves an older version
    Then the save is refused and nothing is lost

  Scenario: The carousel's own slides changed
    Given a draft of slides that were rewritten since
    When the draft is saved
    Then the save is refused and its earlier text stays in the versions

  Scenario: An approved slide is locked
    Given an approved slide
    When a change is sent
    Then it is refused until the slide is reopened

  Scenario: Text that does not fit
    Given a text above the length of its place
    When the slide is approved
    Then the approval is refused and the text is pointed out

  Scenario: A resized text that does not fit
    Given a text made larger than its place
    When the slide is approved
    Then the approval is refused with the check of the final files

  Scenario: The size of a text
    Given a slide of any template
    When a text is made larger
    Then the drawing and the final files show it at the same larger size

  Scenario: A carousel nobody edited
    Given a carousel opened in the editor and left alone
    When its files are made
    Then they are the same as before the editor existed

  Scenario: A finished carousel is reopened
    Given a finished carousel
    When a slide is changed
    Then the earlier files stay until it is finished again

  Scenario: The new files cannot be made
    Given a finished carousel with changed slides
    When finishing fails
    Then the earlier files stay and it can be finished again

  Scenario: Finishing before the final approval
    Given a carousel waiting for the review of its pictures
    When every slide is approved and it is finished
    Then the review goes on with the edited slides

  Scenario: Finishing with a slide still open
    Given a draft with a slide that is not approved
    When it is finished
    Then it is refused

  Scenario: The texts are being written
    Given a run that may write the slides again
    When a change is sent
    Then it is refused and nothing changes

  Scenario: An earlier version is put back
    Given a draft with earlier versions
    When one is opened
    Then its slides can be seen and saved again

  Scenario: Only so many versions are kept
    Given a draft with the most versions kept
    When it is saved again
    Then the oldest version is gone

  Scenario: A company sees only its own slides
    Given a carousel of another company
    When its slides are opened, saved, drawn or finished
    Then each request is answered as if the carousel did not exist

  Scenario: A company added later edits its slides
    Given a new company with no settings of its own
    When one of its users edits, approves and finishes a carousel
    Then it works as for any other studio

  Scenario: A text that has no place on the slide
    Given a slide
    When a text is sent for a place the slide does not have
    Then it is refused

  Scenario: The carousel changes while a save is checked
    Given a save whose checks are running
    When a run starts that writes the slides, or they are changed meanwhile
    Then the save is refused and the person keeps the text on screen
