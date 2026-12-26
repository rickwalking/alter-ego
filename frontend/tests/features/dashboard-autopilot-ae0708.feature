Feature: The autopilot on screen

  Scenario: Turning the autopilot on for a carousel
    Given the page of a carousel whose autopilot is off
    When someone turns the switch on
    Then the choice is stored and the card says the team goes on by itself

  Scenario: Turning the autopilot off
    Given a carousel whose autopilot is on
    When someone turns the switch off
    Then the card says the team waits after every step

  Scenario: The autopilot stopped
    Given a carousel whose autopilot stopped at a check
    When the page is open
    Then the card says why in plain words, in Portuguese and in English

  Scenario: The autopilot has nothing to do here
    Given a finished carousel, or one that is run from Telegram
    When the page is open
    Then the card says so and there is no switch

  Scenario: The state follows the steps
    Given a carousel whose autopilot is on
    When the carousel moves to another step
    Then the state is read again without the card going blank

  Scenario: The page is behind the autopilot
    Given a page that missed an event and shows an earlier step
    When the state of the autopilot is read
    Then the page reads the workflow again

  Scenario: A choice that is not stored
    Given the API refuses the choice
    When someone turns the switch
    Then the switch stays as it was and the card says so

  Scenario: The choice for new carousels
    Given the create form of the personal studio or of a company
    When someone turns the default on
    Then it is stored for that studio only
    And the form names the studio's own autopilot
