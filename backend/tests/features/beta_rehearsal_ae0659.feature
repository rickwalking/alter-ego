Feature: Beta rehearsal of the insurance deployment

  Scenario: The template draws its own pictures
    Given a carousel of the insurance profile
    When the editor reads its workflow state
    Then the state says that no image will be generated

  Scenario: The slides take generated images
    Given a carousel of the personal profile
    When the editor reads its workflow state
    Then the state says that images are generated, as before

  Scenario: A number keeps its hyphenated word
    Given an English slide title with "30-day" near the end of a line
    When the slide is drawn
    Then "30-day" is never split between two lines
