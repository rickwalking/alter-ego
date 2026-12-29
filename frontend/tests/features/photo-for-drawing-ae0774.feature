Feature: Put a photo in the place of the drawing in the editor

  Scenario: A photo in the place of a drawing
    Given a company's slide with a drawing
    When a person opens "Visual" and chooses a photo
    Then only that slide shows it
    And zoom, position, light and filter can be changed

  Scenario: Back to the drawing
    Given a company's slide with a photo
    When a person presses "Voltar ao desenho"
    Then the slide has its drawing again

  Scenario: A slide without a drawing
    Given a company's list
    When a person opens "Visual"
    Then no photo is offered
