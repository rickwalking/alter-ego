Feature: Choose the font of a text in the editor

  Scenario: A font for one text
    Given a text of a slide in the editor
    When a person chooses a font
    Then it is saved for that text, and one undo takes it away
    And only that font is loaded into the slide

  Scenario: Only what a family has is offered
    Given a text with a light, slanted font
    When a person chooses a family with one weight and no italic
    Then the text goes back to the template's weight and slant
    And neither another weight nor italic is offered

  Scenario: One font for the whole carousel
    Given a text with a chosen font
    When a person uses it in the whole carousel
    Then every text of every slide has it, in both languages

  Scenario: The font does not come
    Given slides with a chosen font
    When it cannot be loaded while the files are made
    Then the person reads why, and can finish again

  Scenario: The font does not come while the slides are saved
    Given a changed slide with a chosen font
    When it is saved and the font cannot be loaded
    Then the person reads that the font is the reason and that nothing is lost
    And saving again keeps the changes

  Scenario: The pages may load the fonts and nothing more
    Then a page may load stylesheets and fonts of Google Fonts
    And no script or request may go there
