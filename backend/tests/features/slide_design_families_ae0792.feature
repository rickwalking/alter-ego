Feature: Draw a carousel with a design family

  A design family has its own letters, colours and places for texts and pictures.
  The first one is "Cartaz de feira", the poster of a street market.

  Scenario: Nobody gets a family without asking
    When a carousel is created without naming a design
    Then it is drawn with the template of its studio, as before

  Scenario: A person picks a family for one carousel
    When a person of the personal studio creates a carousel with "Cartaz de feira"
    Then the carousel keeps that design and is drawn with it

  Scenario: A name nobody offers
    When a carousel is created with a design that does not exist
    Then it is refused and nothing is stored

  Scenario: A company keeps its own design
    When a carousel of a company names a family
    Then it is refused and nothing is stored

  Scenario: Every kind of slide has its composition
    Given a deck with a cover, lists, texts, numbers, a quote and a last slide
    Then every slide is one element of the size of the file
    And slides of the same kind that follow each other are not composed alike

  Scenario: The longest texts fit
    Given the longest texts allowed, in Portuguese and in English
    And lists of three and of four points, with and without pictures
    Then no text leaves the slide, meets another or is larger than its room
    And every text can be read over what lies behind it

  Scenario: A long text as the pipeline wrote it
    Given a list of four points under a text of more than five hundred letters
    Then the title and the picture give way, and every text stays on its own panel

  Scenario: No text is too small for a phone
    Given the longest texts
    Then no text to read is smaller than 34 pixels of the slide

  Scenario: A text that does not fit stops the files
    Given a text far longer than allowed
    Then the export refuses the slide and names it

  Scenario: A text the pipeline wrote too long is named when its slide is approved
    Given a slide nobody changed, with a text that does not fit
    When a person approves it
    Then the approval looks at its texts, which it does not for the studio design

  Scenario: Every slide of a real carousel is approved and its files are made
    Given a carousel of seven slides as the pipeline wrote it, in two languages
    And a number drawn so large that the box of its line is taller than the slide
    When a person approves each slide
    Then no text is said to be too large, and each language gets its seven files

  Scenario: A drawn number that is really cut is still refused
    Given a drawn number whose letters pass the edge of the slide
    Then its slide is named

  Scenario: The refusal says which text is too long
    Given a text three times as long as the slide can show
    When a person approves the slide
    Then the refusal names the slide, the language and the text

  Scenario: The source of a slide has a place
    Given a slide that names its source
    Then every composition shows it at the foot, over no other text
    And a slide without one keeps the place for its own texts

  Scenario: A figure is as large as its number
    Given the wall of numbers and three amounts in the same unit
    Then the greatest one is drawn largest and the others in proportion
    But numbers that do not compare are all drawn alike

  Scenario: A photo is seen through the chart
    Given the wall of numbers and a slide with a picture
    Then the picture is cut to the columns or to the area under the curve
    And without a picture the same shapes are drawn in the colours of the design

  Scenario: A subtitle can be read over any photo
    Given the film design and a photo that is all white
    Then every text stands on a ground of its own or on a photo made darker all over
    And no part of the photo fades into a colour

  Scenario: A photo is shown from more than one distance
    Given the film design and a slide with a list or with two frames
    Then each frame shows another piece of the same photo
    And the author of the photo is named once

  Scenario: The family's letters do not come
    When the letters cannot be loaded
    Then no files are made and the reason is said

  Scenario: The large files are the same drawing
    When the files are made at twice the size
    Then each picture is exactly twice as wide and as tall

  Scenario: Every text is edited on the slide
    When the deck is opened in the editor
    Then every text of every slide can be found by its place, in both languages
    And the colours to choose from are those of the family

  Scenario: What a person changed is drawn
    Given a slide with a background, a label, a moved text and a coloured item
    Then the family draws all of them

  Scenario: A text asked larger grows as far as it fits
    When a person asks for a larger title
    Then it is larger where there is room and never leaves it

  Scenario: The credit of a photo has a place
    Given a slide whose photo names its author
    Then the credit lies on the slide and over no text

  Scenario: The last slide is signed by who signs the carousel
    Given a carousel with a photo, a name, an account and a site
    Then the last slide shows them
    And one that is missing leaves no trace

  Scenario: The design cannot be rewritten by an instruction
    When a person asks for a change of the page's rules
    Then it is refused, as for every design with a fixed page
