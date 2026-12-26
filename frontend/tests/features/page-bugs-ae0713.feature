Feature: The studio's pages answer to what a person does
  As someone who edits and approves carousels
  I want no change, key press or click to be lost without a word
  So that I can trust what the page shows

  Scenario: Approving while changes wait in the slide editor
    Given a step that waits, and changes in the slide editor that are not applied
    Then the page says so beside the approval, with a way to finish them
    And it says nothing when there is no such change, or it cannot be applied yet

  Scenario: Changes wait at the final review
    Given a score that holds the final approval, and its correction not finished in the slide editor
    Then the page says beside the approval that the correction waits

  Scenario: The connection returns
    Given a change that could not be saved because the connection was lost
    When the connection returns
    Then the change is saved without another key press

  Scenario: Enter while typing on a slide
    Given a text that is being typed on the slide
    When Enter is pressed
    Then the caret stays in the text, so what is typed next is kept

  Scenario: The autopilot is turned on in another tab
    Given a page that shows the autopilot as off
    When it is turned on somewhere else
    Then the page shows it after a while, or when it is looked at again

  Scenario: The closed menu on a phone
    Given a narrow screen with the menu closed
    Then Tab skips the menu
    And an open menu can be used as before

  Scenario: Two versions of the same minute
    Given two kept versions of the slides
    Then their buttons have different names

  Scenario: Every text on a slide can be clicked
    Given a slide whose points lie over its title
    When any of its texts is clicked
    Then that text is chosen
