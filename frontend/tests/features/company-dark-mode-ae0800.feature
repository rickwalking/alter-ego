Feature: A company studio has a dark look

  Scenario: A person chooses the dark look
    Given somebody in the studio of a company
    When they choose "Dark"
    Then the page changes at once, without loading again

  Scenario: The choice is remembered
    Given somebody who chose a look
    When they open another page or come back later
    Then the page has that look from the first moment

  Scenario: The studio follows the device
    Given somebody who chose "Automatic"
    When their device is in dark mode
    Then the studio has the same dark look

  Scenario: A studio looks as before until somebody chooses
    Given somebody who never chose a look
    When they open the studio of a company
    Then it is light

  Scenario: Everything stays readable in dark
    Given the dark look
    When texts, marks and buttons are shown
    Then their contrast is at least 4.5 to 1

  Scenario: The personal studio stays as it is
    Given the personal studio
    When it opens
    Then it has its own look and no switch
