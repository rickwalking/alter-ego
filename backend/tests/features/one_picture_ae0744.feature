Feature: A wish for one picture changes that picture

  Scenario: Only the named slide is drawn again
    Given a carousel whose pictures are ready
    When a person asks for another picture on slide 7
    Then slide 7 is drawn with the wish and every other slide keeps its file

  Scenario: The picture that was replaced is kept
    Given a slide with a picture
    When it is drawn again
    Then the earlier picture is still among the files

  Scenario: A wish without a slide goes to all pictures
    Given a carousel whose pictures are ready
    When a person asks for warmer colours
    Then every picture is drawn again with the wish

  Scenario: Slides to leave alone are left alone
    Given a note that names slides to change and slides not to touch
    When it is read
    Then only the first ones are changed

  Scenario: A revision of the texts leaves alone what it is told to
    Given a written carousel
    When a person asks for changes on some slides and none on the others
    Then only the slides of the wish are written again

  Scenario: A later wish keeps the earlier ones
    Given a slide with a wish of its own
    When another slide gets one
    Then each slide reads only its own
