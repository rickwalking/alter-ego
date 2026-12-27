Feature: A note says which slides it is about

  Scenario: Slides to leave alone are left alone
    Given a note that names slides to change and slides not to touch
    When it is read
    Then only the first ones are changed

  Scenario: A revision of the texts leaves alone what it is told to
    Given a written carousel
    When a person asks for changes on some slides and none on the others
    Then only the slides of the wish are written again
