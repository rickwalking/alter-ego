Feature: The review page of a carousel without its files

  Scenario: The files were not made
    Given a carousel at the final review whose files could not be made
    When a person opens the review
    Then the page says that the files were not made
    And the approval stays closed
    When they make the files
    Then the approval opens without a reload

  Scenario: Making the files fails again
    Given a carousel at the final review whose files could not be made
    When making them fails
    Then the page says so and the approval stays closed

  Scenario: The files are being made
    Given a carousel that just reached the final review
    When its files become ready
    Then the approval opens by itself

  Scenario: An approved carousel without files
    Given an approved carousel whose files are missing
    Then no channel and no download is offered

  Scenario: Files from before the last change
    Given an approved carousel whose slides changed after its files were made
    Then the page says so and offers to make them again
    And the channels stay

  Scenario: The first step does not flash
    Given a carousel in review
    When its page is opened
    Then a loading sign shows until its step is known

  Scenario: Names and points in the language of the page
    Given the page is in Portuguese
    Then the layouts have Portuguese names without emoji
    And a point about the first person is in Portuguese

  Scenario: Three people behind one address open the review
    Given three people of one office who share an address
    When all of them open the review page
    Then every picture loads

  Scenario: The editor says what the files are at
    Given a finished carousel whose files are missing or from before a change
    When a person opens the editor
    Then it says which of both, and that saving makes them
    And it does not keep asking for files that nobody makes

  Scenario: A finished slide lost its picture
    Given a finished slide whose picture does not exist
    Then the editor asks to choose or ask for another one there
