Feature: The covers generated for earlier carousels, inside the editor
  A person finds the covers that were generated for them and puts one on any slide,
  without having a new one made.

  Scenario: A generated cover is put on a slide
    Given covers generated for earlier carousels
    When a person chooses one for slide 3
    Then the carousel keeps a copy and only slide 3 shows it
    And no new picture counts as generated

  Scenario: Many covers come a few at a time
    Given more covers than one answer holds
    When a person asks for more
    Then the next ones come, the newest first, and none comes twice

  Scenario: A cover a person hid
    Given a cover that was hidden from the saved ones
    Then it is not in the list and cannot be chosen

  Scenario: Covers of somebody else
    Given covers of another company and of another person
    Then neither is in the list nor can be chosen
