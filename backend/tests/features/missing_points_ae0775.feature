Feature: Points a summary or closing slide still needs
  A list with too few points held the whole carousel, and nothing wrote the points.

  Scenario: Missing summary points are written from what the carousel says
    Given a summary slide without points and an outline without key points
    When the texts are repaired
    Then the slide has three points in Portuguese and in English
    And nothing holds the slide

  Scenario: Only the points that are missing are asked for
    Given a closing slide with two complete steps
    When the texts are repaired
    Then only the title and the text of the third step are asked for
    And the two steps stay as they were

  Scenario: A point nobody wrote is taken out again
    Given a summary slide without points
    When the model does not answer
    Then the slide is as it was and is still held

  Scenario: A complete list gets no new points
    Given a summary slide with three points
    When the texts are repaired
    Then no new point is asked for

  Scenario: The points of a summary or closing slide are drawn beside its main text
    Given a carousel with a layout of heading and text
    When its closing slide has a main text and three steps
    Then the slide shows the steps, in Portuguese and in English

  Scenario: Numbers chosen for a summary slide stay
    Given a carousel with the layout of numbers
    When its summary slide has numbers and points
    Then the slide shows the numbers
