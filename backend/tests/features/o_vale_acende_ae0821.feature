Feature: The valley that lights up, a design family (AE-0821)
  One valley goes through all slides, from dusk to dawn. More windows are lit on
  every slide. What stands in the valley comes from a closed set of drawings and is
  chosen by the words of the carousel, without asking a model.

  Scenario: One valley goes through all slides
    Given carousels of five, seven and ten slides
    Then the hills end on each slide where the next one begins them
    And the first and the last slide are light and those between them are dark

  Scenario: More windows are lit on every slide
    Given a carousel of any length
    Then no window is lit on the first slide and all are lit on the last one

  Scenario: The company's own colours light the valley
    Given a company with a dark and a loud colour that can be read on each other
    Then both are in the drawing exactly as the company gave them

  Scenario: The accent that was chosen is the one that is drawn
    Given a company set up through an invitation, with a mango, a light teal or a yellow accent
    When its valley, its street or its echo is drawn
    Then the loud colour is exactly the chosen one, not the darker shade its profile also holds
    And walls and doors of a soft colour do not look like it

  Scenario: A loud colour that hides the houses gives way
    Given a company whose accent is almost the colour of its walls
    Then the drawing takes a colour on which walls and roofs can be seen

  Scenario: The words choose the drawing
    Given carousels about bread, health, law, school and software
    Then each shows buildings of its subject
    And the same words always show the same drawing

  Scenario: A subject without a place shows homes
    Given a carousel whose words name no place the set knows
    Then homes are drawn and the sky is clear

  Scenario: It rains only when the text is about weather
    Given a carousel that speaks of rain, lightning and a flooded street
    Then those slides show rain, a flash and water
    And a way of speaking such as "chuva de ideias" shows none of them
    And the last slide is clear

  Scenario: Both languages show the same drawing
    Given a carousel in Portuguese and its English version
    Then every slide has the same buildings, things and weather in both

  Scenario: Every drawing of the set can be drawn
    Given every building, street thing, window thing and far house of the set
    Then each has its own file, drawn in the five colours and nothing else
    And no file of the set is without a name

  Scenario: Every point has its own window
    Given a list of three or four points
    Then each point stands beside a window with another thing in it

  Scenario: No picture is generated for a family that draws every slide
    Given a carousel with this design and pictures for every slide
    Then no slide asks for a generated picture
    And a photo that a person chose is shown in the valley

  Scenario: Long texts leave the drawing instead of covering it
    Given slides with texts far longer than usual
    Then the house gives way to a plain wall and the text stays whole

  Scenario: The fonts are asked for as they are offered
    Given a font with letters for several type sizes and one with two weights
    Then the address asks for those sizes and only for those two weights

  Scenario: Every slide says whose it is
    Given a carousel with an account
    Then every slide names the account, smaller where it is long
