Feature: A company chooses generated pictures for one carousel

  The slides of a company show the drawings of its design. For one carousel a person can
  ask for generated pictures instead, in one of the styles. The choice is kept with the
  carousel. Without it every carousel stays as it is.

  Scenario: A company asks for pictures in a style
    When a person of a company creates a carousel with generated pictures and a style
    Then the carousel keeps both
    And its colours for the pictures are those of the company

  Scenario: A company without a choice
    When a person of a company creates a carousel and says nothing about pictures
    Then what is stored about its company is what was stored before there was a choice
    And its page is the same, byte for byte

  Scenario: The drawings are chosen by name
    When a person of a company asks for the drawings of the design
    Then the carousel is stored as one without a choice

  Scenario: The personal studio has no such choice
    When somebody asks for the choice in the personal studio
    Then it is refused with a code and nothing is stored

  Scenario: A design that draws every slide itself
    When a person of a company asks for generated pictures on such a design
    Then it is refused with a code and nothing is stored
    But asking for its drawings is fine

  Scenario: A word nobody knows
    When a person asks for a kind of pictures that does not exist
    Then it is refused and nothing is stored

  Scenario: Only slides that can show a picture get one
    Given a company's carousel with generated pictures in the company's own design
    Then a picture is made for each slide that would draw an object
    And none for a list or for the last slide
    And the progress counts just those

  Scenario: The designs with a place for pictures
    Given a company's carousel with generated pictures and a design made for pictures
    Then every slide but the last one gets a picture
    And the page shows it

  Scenario: The picture takes the place of the drawing
    Given the picture of a slide was made
    When the company's own design draws the slide
    Then the picture is printed where the drawing was, without the drawing's labels
    And a filter a person sets changes the picture

  Scenario: A picture that is missing
    Given the picture of a slide was not made
    Then the slide shows its drawing and no empty print
    And the editor and the final review name the slide

  Scenario: A slide that could not show a picture
    Given a list and a last slide without a picture
    Then nothing is reported as missing
    And a picture asked for one of them in the editor is refused, and costs nothing

  Scenario: A picture chosen in the editor
    Given the picture of a slide was made
    When a person chooses another one for it
    Then the slide shows the chosen one

  Scenario: Back to the drawing
    Given the picture of a slide was made or is missing
    When a person prefers the drawing
    Then the slide shows the drawing and nothing is reported as missing

  Scenario: Another picture is asked for in the editor
    Given a finished carousel of a company with generated pictures
    When a person asks for another picture on a slide that shows one
    Then it is made, and counts as one picture of the company's day
    But a carousel without the choice still takes no such request

  Scenario: Colours for light and dark styles
    Given a company of any colours
    Then a style on a light ground gets a light ground of the company
    And a style on a dark ground gets a dark one
