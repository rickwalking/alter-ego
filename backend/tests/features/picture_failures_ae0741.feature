Feature: Pictures that fail or belong to another carousel
  A step that broke says so, and a carousel only shows its own pictures.

  Scenario: A picture step that broke is told as failed
    Given a carousel whose design was approved
    And one of its pictures could not be made
    When a person opens the carousel
    Then the step is told as failed, not as approved

  Scenario: A review stays open after a failure
    Given a carousel that waits for a person
    And its last run broke
    When the person opens it
    Then the review is still open

  Scenario: The picture of another carousel is not used
    Given two carousels that ask for the same picture
    And the first one has it already
    When the pictures of the second one are made
    Then the second one gets a picture in its own folder

  Scenario: A slide that points to the picture of another carousel gets its own
    Given a slide whose picture is in the folder of another carousel
    When the pictures are made again
    Then the slide gets a picture in its own folder

  Scenario: A new try keeps the pictures of the carousel
    Given a carousel with one picture made and one that failed
    When its pictures are made again
    Then only the picture that failed is asked for
