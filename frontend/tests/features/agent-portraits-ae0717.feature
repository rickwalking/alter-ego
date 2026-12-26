Feature: Each member of the studio team has a portrait
  As a person who makes carousels
  I want to see who does each step
  So that the team is easy to tell apart

  Scenario: The team is shown with its portraits
    Given the team of a company
    When the carousel page shows it
    Then each member has the portrait of their role beside the name

  Scenario: A renamed member keeps the portrait
    Given a company that gave the writer another name
    When the team is shown
    Then the writer has the new name and the portrait of the role

  Scenario: A portrait that cannot be loaded
    Given a portrait that fails to load
    When the team is shown
    Then the first letter of that member's name stands in its place

  Scenario: A screen reader hears the name once
    Given the team of a company
    When it is read aloud
    Then the portraits are skipped, since the names stand beside them

  Scenario: Every role has a stored portrait
    Given the roles of the studio team
    Then each one has a picture in the site's files
    And the six together weigh at most 120 KB
