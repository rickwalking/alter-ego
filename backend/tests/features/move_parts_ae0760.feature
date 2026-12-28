Feature: Move the parts of a slide by hand

  Scenario: A moved text in the files
    Given a text, a point or the label that a person moved
    When the slide is drawn
    Then the part is that far from its place, in every language, and nothing cuts it off

  Scenario: The company template
    Given a carousel drawn by the paper template
    When a person moves a point or the drawing
    Then the label or the box of the point goes along
    And the files are made

  Scenario: Nothing moved
    Given a slide where nobody moved anything
    When it is drawn
    Then the page is the one it always was

  Scenario: The template is judged without the moves
    Given a text moved out of the area the template keeps for it
    When the files are made
    Then the rules of the template do not stop them

  Scenario: A part in the way
    Given a text moved off the slide or onto another text
    When the slide is checked
    Then it is named, and it cannot be approved

  Scenario: Close is not in the way
    Given a title moved up to just under the number of its slide
    When the slide is checked
    Then nothing is named until the letters meet

  Scenario: Only what was moved is read
    Given a slide with a moved text and no other colours
    When it is checked whether its texts can be read
    Then only the moved text is looked at
