Feature: Choose the pictures of a company's carousel
  The design's own drawings stay the first choice and the default. Generated pictures in
  one of the styles can take their place.

  Scenario: No pictures until they are chosen
    Given a person of a company opens the create form
    Then the slides without generated pictures are the first choice and are chosen
    And the create request says nothing about pictures

  Scenario: Every style a company can use
    Given a person of a company looks at the pictures
    Then each style has a name and a description in plain words
    But the style made for the owner's own photo is not there

  Scenario: The chosen style goes with the carousel
    Given the person chose a style
    When the carousel is created
    Then the create request asks for generated pictures in that style

  Scenario: A design that draws every slide itself
    Given the person chose a style
    When the person chooses a design that draws every slide itself
    Then the form says why there is nothing to choose
    And the create request says nothing about pictures
    And the style is still chosen when another design is picked again

  Scenario: The server refuses the choice
    Given the studio no longer offers the choice
    When the carousel is created
    Then the form says what to do in the person's language

  Scenario: A generated picture in the editor
    Given a slide of a company shows a generated picture
    When a person opens the look of the slide
    Then another picture can be chosen or asked for
    And the picture can be moved and filtered

  Scenario: Back to the drawing and to the picture again
    Given a slide of a company shows a generated picture
    When a person goes back to the drawing
    Then the slide is saved with its drawing
    And the picture can be taken back

  Scenario: The colours of one slide on all of them
    Given a person went back to the drawing on one slide
    When the colours and the filter of a slide are used on all slides
    Then each slide keeps its picture or its drawing
