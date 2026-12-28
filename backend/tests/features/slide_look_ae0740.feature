Feature: Each slide has a look of its own
  A person changes the background, the shade, the label and the letters of a slide, and
  the final files show the same.

  Scenario: A look is kept and drawn
    Given a carousel open in the editor
    When a person changes the filter, the shade and the label of a slide
    Then the drawing shows them
    And another person who opens the carousel sees them

  Scenario: A look that is not sent stays
    Given a slide with a look
    When a person changes only its title
    Then the look stays

  Scenario: A look is taken away
    Given a slide with a look
    When a person asks for the original look
    Then the slide is as the template makes it
    And the carousel is not told as changed

  Scenario: An earlier look is put back
    Given a slide whose look was changed
    When a person puts an earlier version back
    Then the look of that version is drawn

  Scenario: A look that cannot be drawn
    Given a colour or a strength that does not exist
    When it is sent
    Then it is refused

  Scenario: A slide nobody styled
    Given a carousel made before
    When its slides are drawn
    Then the page is the same as before

  Scenario: A background of colour
    Given a slide with a picture
    When a person puts one colour or two in its place
    Then the picture is hidden
    And the texts take a colour that can be read on it

  Scenario: Words with a style of their own
    Given a title with some words in bold
    When a person changes the colour of words that cross them
    Then the bold stays and the page is well formed

  Scenario: Styled words that are gone
    Given words with a colour of their own
    When the title no longer has them
    Then the title is drawn without it

  Scenario: A text too close to its background
    Given a slide with white letters over a white background
    When a person approves it
    Then the approval is refused and the slide is named

  Scenario: A look the texts can be read on
    Given a slide with white letters over a dark background
    When it is looked at
    Then nothing is wrong

  Scenario: The look reaches the final files
    Given a finished edit with a look
    When the slides are stored
    Then the stored slide has the look

  Scenario: A colour in the place of a picture that was not made
    Given a slide whose picture was not made
    When a person chooses a colour or two as its background
    Then the slide is not told as missing its picture
    And the carousel can be finished without it

  Scenario: A slide that does not exist
    Given a carousel open in the editor
    When the texts of a slide it does not have are asked about
    Then the answer is that there is none

  Scenario: Only the colour a person chose is judged
    Given a company's slide with small texts of the template
    When a person gives its title a colour that can be read
    Then nothing is held against it
    But a title in the colour of the ground is
