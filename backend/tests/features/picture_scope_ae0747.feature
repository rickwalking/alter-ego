Feature: Only the pictures a person asked for are drawn again

  Scenario: Only the named slides are drawn again
    Given a carousel whose pictures are ready
    When a person asks for a padlock on slide 3 and coins on slide 5
    Then these two are drawn, each with its own wish, and every other file stays

  Scenario: The picture that was replaced is kept
    Given a slide with a picture
    When it is drawn again
    Then the earlier picture is still among the files

  Scenario: The ticked slides decide
    Given a person who ticked slide 4
    When their text could be about other slides too
    Then slide 4 is drawn and no other

  Scenario: The ticks and the words name different slides
    Given a person who ticked slide 3
    When their text asks for a change on slide 5
    Then no picture is drawn and the person is asked which one is right

  Scenario: Every picture changes only when all are meant
    Given a wish about the look of the whole carousel
    When it is read
    Then every slide gets it, except those that should stay

  Scenario: A wish nobody can place draws nothing
    Given a wish that names no slide
    When the designer cannot tell which one is meant
    Then no picture is drawn and the person is asked for the numbers

  Scenario: The designer does not answer
    Given a wish that gives slide numbers
    When the model that reads wishes fails
    Then the slides with these numbers are drawn, and none when there is no number

  Scenario: An old wish goes to its slide
    Given a carousel whose general direction holds a wish for one slide
    When a person asks for another picture
    Then that sentence stands at its slide and no other picture is drawn for it

  Scenario: A slide is drawn once in a round
    Given a round of drawing that broke halfway
    When it is tried again, or the pictures are approved
    Then the pictures that were drawn stay

  Scenario: An earlier wording draws again
    Given a slide that went from one wish to another
    When a person asks for the first one again
    Then the slide is drawn again

  Scenario: Pictures can only be picked while they are reviewed
    Given a carousel at another review
    When a request picks pictures to draw
    Then it is refused
