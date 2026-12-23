Feature: Beta rehearsal of the insurance deployment

  Scenario: The template draws its own pictures
    Given a carousel of the insurance profile
    When the editor reads its workflow state
    Then the state says that no image will be generated

  Scenario: The slides take generated images
    Given a carousel of the personal profile
    When the editor reads its workflow state
    Then the state says that images are generated, as before
