Feature: The team behind each step, on screen

  Scenario: The team is listed on the carousel page
    Given the page of a carousel
    When the team is read
    Then the six members are shown with their step, the autopilot by name only

  Scenario: The steps carry the names
    Given a studio whose writer is called Bia
    When the step list is shown
    Then the content step names Bia and the brief names nobody

  Scenario: Renaming a member
    Given the team list
    When someone changes a name and saves
    Then the new name is stored and shown, and an emptied name is the default one

  Scenario: Telling a member how to work
    Given the team list
    When someone opens a member, writes how to work and saves
    Then the text is stored with the name

  Scenario: A change that is not stored
    Given the API refuses the change
    When it is saved
    Then the screen says so and keeps what was typed

  Scenario: The team cannot be read
    Given the API does not answer
    When the carousel page opens
    Then the steps show without names and the list says it could not load
