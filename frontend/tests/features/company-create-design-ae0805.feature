Feature: Choose the design of a company's carousel
  The company's usual design stays the first choice and the default. A design family is
  drawn with the company's colours and logo.

  Scenario: The usual design is chosen until another one is
    Given a person of a company opens the create form
    Then the company's usual design is the first one and is chosen
    And the create request names no design

  Scenario: Each family shows a picture of its slides
    Given a person of a company looks at the designs
    Then every family has a name, a description and a picture
    And the form says that the slides get the company's colours and logo

  Scenario: The chosen family goes with the carousel
    Given the person chose the wall of numbers
    When the carousel is created
    Then the create request names that design

  Scenario: Going back to the usual design
    Given the person chose the wall of numbers
    When the person chooses the usual design again
    Then the create request names no design

  Scenario: The profile's look is said only where it is used
    Given the person chose the wall of numbers
    Then the form no longer says that the slides use the usual letters

  Scenario: A company's slide without a picture takes a photo
    Given a company's carousel with a family is open in the editor
    When a person opens the look of a slide
    Then a photo can be put there and taken back
    But no picture can be asked for, because the company's slides have none made
