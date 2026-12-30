Feature: Slides that hold the pictures
  The editor offered to make the pictures although it knew that this would be refused,
  and did not say which slide had to change.

  Scenario: What holds the pictures is named with the way to it
    Given a check holds a slide
    When the slides are open
    Then the page names the slide and says what is wrong
    And one click shows the slide with the text open
    And no button offers to make the pictures

  Scenario: The pictures can be made once the slides are corrected
    Given a check held a slide
    When its text is corrected
    Then the page offers to make the pictures

  Scenario: A low voice score needs a change first
    Given the voice score holds the pictures and nothing was changed
    When the slides are open
    Then no button offers to make the pictures
    And the slides with a low score can be opened from the message

  Scenario: Missing points can be added from the check
    Given the summary has too few points
    When a person adds a point from the check
    Then the new point is open to be written
    And the check asks for the text that is still empty next

  Scenario: A point that is half written leads to its empty text
    Given a point with a title and without a text, and a check that names that text
    When the slide is open
    Then the check has one link, to the empty text
    And no list with another name is ever added to the slide

  Scenario: A list with too few points is one finding
    Given a list has too few points in both languages
    When the slide is open
    Then the check names it once

  Scenario: The approval says what it waits for
    Given the pictures wait for the correction of another slide
    When a slide without its picture is open
    Then the page says beside the button which slide has to be corrected
