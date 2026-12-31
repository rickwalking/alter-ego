Feature: Change the colours of a slide in the editor

  Scenario: A colour for the parts of a slide
    Given a slide in the editor
    When a person chooses a colour for its texts and one for its icons
    Then the slide shows them at once, and they are saved
    And each can go back to the template's

  Scenario: The colours of a company's slide
    Given a carousel of a template without pictures
    When a person opens "Visual"
    Then the ground, texts, icons and boxes can be coloured
    And no picture, shade or label is offered

  Scenario: No colour chosen
    Given a part of a slide with the template's colour
    When a person opens "Visual"
    Then its swatch is empty, until a colour is chosen

  Scenario: The same colours on every slide
    Given a slide with chosen colours
    When a person uses its look on all slides
    Then every slide has them, and one undo takes them back

  Scenario: Colours to choose from
    Given a template with its colours and a text with a chosen one
    When a colour picker is opened
    Then it offers all of them, each once

  Scenario: A font without waiting
    Given a text in the editor
    When a person chooses a font and a colour
    Then the text has them before the slide is saved

  Scenario: The slide in the editor has the colours of the files
    Given a carousel of any design, in the personal studio or in an invited company
    When its slides are opened in the editor
    Then every text on the large slide has the colour it has in the files
    And choosing a colour and taking it back leaves the design's own colours
