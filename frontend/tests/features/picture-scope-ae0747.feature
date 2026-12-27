Feature: Pictures that are made again

  Scenario: A template that draws its own pictures offers none
    Given a company template that draws every picture itself
    When its slides are reviewed
    Then no other pictures are offered

  Scenario: The designer says which pictures changed
    Given pictures that were made again
    When the person reviews them
    Then the designer says what was done and names the slides
