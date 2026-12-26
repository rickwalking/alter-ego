Feature: Finishing says what really happened
  As a person who edits a carousel
  I want no warning about lost changes when nothing is lost
  So that I can trust what the editor says

  Scenario: The slides changed after the page was opened
    Given an editor whose changes are all saved
    When finishing is refused because the slides changed meanwhile
    Then the slides are shown as they are now
    And nothing is said to be unsaved

  Scenario: The page is loaded again while the files are made
    Given a page loaded again during a finish
    When finishing is asked again
    Then the page says that the files are being made
    And it says that there is nothing to finish once they are ready

  Scenario: A carousel that does not exist
    Given an address of the studio with an unknown carousel
    When it is opened
    Then the studio says that the carousel was not found
    And offers the way back to the carousels
