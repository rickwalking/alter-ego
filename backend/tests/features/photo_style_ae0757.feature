Feature: Realistic photographs as a picture style

  Scenario: The look of a photograph
    Given a carousel with the style "Fotografia editorial"
    When the prompt of a picture is made
    Then it asks for a realistic photograph without text, logos or real people
    And its ground and accent come from the palette, dark or light

  Scenario: Every slide shows something else
    Given slides nobody described a picture for
    When their pictures are photographs
    Then each asks for a moment of its title and for another kind of picture
    And no illustration is asked for

  Scenario: Two carousels do not look alike
    Given two carousels in this style
    When the picture of the same slide is made in each
    Then the kind of picture can differ from one carousel to the other
    And making one of them again asks for the same kind

  Scenario: A described picture stays as described
    Given a scene a person asked for
    When it is made as a photograph
    Then the scene is used word for word

  Scenario: The other styles do not change
    Given a slide nobody described a picture for
    When its picture is made in one of the six older styles
    Then its scene is the one it always was

  Scenario: The one who draws knows the styles
    Given a wish for a picture
    When it is read
    Then the reader is told the chosen style by the name on the page
