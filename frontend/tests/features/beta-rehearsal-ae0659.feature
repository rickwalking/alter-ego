Feature: Beta rehearsal in the studio

  Scenario: The pictures are drawn by the template
    Given a company's carousel whose template draws its own pictures
    When the images step is ready for review
    Then the presenter can approve it at once, with no image to wait for

  Scenario: The pictures are generated
    Given a carousel whose slides take generated images
    When the images step has no image yet
    Then the approval waits for the first image, as before
