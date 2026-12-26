Feature: Show the way to the files after the final approval

  Scenario: The final approval ends while the page is open
    Given a person approved the final review and the page shows it running
    When the run ends
    Then the page reads the carousel again and shows it as ready with a button to the files
    And nothing asks for a reload

  Scenario: The page missed the live event
    Given the page checks the carousel by itself after an approval
    When the answer says that the final review is approved
    Then the page stops waiting

  Scenario: An earlier step is approved
    Given a step before the final review
    When it is read as approved
    Then the page keeps waiting for the next step

  Scenario: A company finishes a carousel
    Given a company that does not publish from the studio
    When its carousel is ready
    Then the page speaks of files to download and not of publishing
