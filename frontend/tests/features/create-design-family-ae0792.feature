Feature: Choose the design of a carousel in the personal studio's create form
  The studio design stays the default. A design family is chosen on purpose,
  from a small picture of its slides.

  Scenario: The studio design is chosen until another one is
    Given the owner opens the personal create form
    Then the studio design is the chosen one
    And the create request names no design

  Scenario: Each design shows a picture of its slides
    Given the owner looks at the design section
    Then every design has a name, a short description and a picture

  Scenario: The chosen design goes with the carousel
    Given the owner chose the street-market poster design
    When the carousel is created
    Then the create request names that design

  Scenario: A design family asks for photographs
    Given the owner chose the street-market poster design
    Then the image preset is the photograph one
    And another preset can still be chosen afterwards

  Scenario: Going back to the studio design
    Given the owner chose the street-market poster design
    When the owner chooses the studio design again
    Then the create request names no design
    And the image preset is the usual one again
    But a preset the owner picked by hand stays

  Scenario: A design family says what it leaves aside
    Given the owner chose the street-market poster design
    Then the form says the theme colours do not change these slides
    And the Radar template section, which would change nothing, is hidden

  Scenario: The formats of a point of view stay
    Given a "Ponto de Vista" carousel with the street-market poster design
    Then the format section is still there

  Scenario: An unknown design is refused before it is sent
    Given a create request with a design the studio does not have
    Then the request schema refuses it

  Scenario: Changing the mode keeps the photographs of a design family
    Given the owner chose the street-market poster design
    When the owner changes the mode of the carousel
    Then the image preset is still the photograph one
