Feature: A colour for one icon or one box

  Scenario: Colour one point
    Given a slide whose points have an icon and a box
    When a person gives one point its own colours
    Then only that point shows them at once, and they are saved
    And taking the colours away leaves nothing

  Scenario: A coloured point that was moved
    Given a point of the paper template that was moved and has a colour
    When the slide is shown again before its new drawing is there
    Then the point stays where the person put it

  Scenario: The colours go along
    Given a point with its own colour
    When it is moved to another place in the list or deleted
    Then the colour moves or goes with it

  Scenario: Only what is drawn in a colour
    Given a point without an icon or a box on the slide
    When its tools are shown
    Then no colours are offered for it

  Scenario: Back to the template
    Given a point with its own colour
    When the person takes the look of the slide back to the original
    Then the colour of the point is gone too
