Feature: Saved covers, follow-ups (AE-0702)
  The publish step says what happens with the saved covers, and the keyboard
  reaches every cover and never loses its place.

  Scenario: The saved covers are loading on the publish step
    Given a finished carousel that may use saved covers
    When the saved covers have not arrived yet
    Then the publish step says that they are loading

  Scenario: The saved covers do not load on the publish step
    Given a finished carousel that may use saved covers
    When the saved covers cannot be loaded
    Then the publish step says so

  Scenario: No empty block on someone else's carousel
    Given an administrator on the publish step of another person's carousel
    When none of its saved covers is in the administrator's library
    Then no "Saved covers" heading is shown

  Scenario: The last cover can be taken back
    Given one saved cover on the publish step
    When the owner hides it
    Then "Undo" stays on the page and brings it back

  Scenario: The keyboard keeps its place after "Hide"
    Given a list of saved covers
    When the owner hides one
    Then the focus is on "Undo"
    And after "Undo" the focus is on the cover that came back

  Scenario: The keyboard keeps its place when "Hide" fails
    Given a list of saved covers
    When a cover cannot be hidden
    Then the focus is back on its "Hide" button

  Scenario: The focus is not taken from another field
    Given a cover that is being hidden
    When the owner has moved to another field
    Then the focus stays there

  Scenario: The arrow keys move between the covers
    Given a list of saved covers
    When the owner presses an arrow key on a cover
    Then the next or previous cover has the focus and nothing is chosen
    And only one cover is a stop of the Tab key
