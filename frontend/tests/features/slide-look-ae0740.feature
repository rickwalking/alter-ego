Feature: Change how a slide looks in the editor
  The background, the filter, the shade, the label and the letters change on the slide
  while a person moves the controls.

  Scenario: A filter with one click
    Given a slide in the editor
    When a person chooses "Black and white"
    Then the look is saved with the slide
    And one undo takes it away

  Scenario: Moving a slider is one step
    Given a person who drags the zoom through many values
    When they undo once
    Then the zoom is where it began

  Scenario: The picture follows the slider at once
    Given a slide with a picture
    When its look changes
    Then the picture moves before the slide is drawn again

  Scenario: A background of colour
    Given a slide with a picture
    When a person chooses a colour as background
    Then the controls of the picture leave the page

  Scenario: A label above the title
    Given a slide in the editor
    When a person writes a label in Portuguese
    Then only the Portuguese label is written

  Scenario: Back to the original
    Given a slide with a look
    When a person goes back to the original
    Then the slide has no look of its own

  Scenario: The same look on every slide
    Given a carousel with an approved slide
    When a person uses the look of another slide on all
    Then the approved slide has the look and has to be approved again
    And each slide keeps the place of its own picture

  Scenario: The letters of a text
    Given a text open in the editor
    When a person chooses its weight, its slant, its side and its colour
    Then all of them are saved with the text

  Scenario: Only some words
    Given words selected in a text
    When a person makes them italic
    Then only those words change

  Scenario: The same words twice
    Given a text that says a word twice
    When a person colours the second one
    Then the first one stays

  Scenario: A text that hardly shows
    Given colours that hide a text
    When the saved slide is looked at
    Then the page says so and names what to change

  Scenario: An approved slide keeps its look
    Given an approved slide
    When a person opens its look
    Then nothing can be changed

  Scenario: A template that draws its own objects
    Given a studio whose template has no picture
    When a person opens a slide
    Then no background is offered

  Scenario: Typing before styled words
    Given a text that says a word twice, with a style on the second one
    When a person types the same word before both
    Then the style stays on the word it was given to

  Scenario: Styled words that are deleted
    Given words with a style of their own
    When a person deletes them or writes another text
    Then the style is gone and no other word has it

  Scenario: Typing inside styled words
    Given words with a style of their own
    When a person corrects a letter in them
    Then they keep their style

  Scenario: A label in one language
    Given a label written only in Portuguese
    When a person looks at its field
    Then the page says that the English slide has none
