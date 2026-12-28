Feature: Choose the font of a text

  Scenario: A chosen font is drawn and kept
    Given a slide in the editor
    When a person chooses a font for its title and saves
    Then the drawing and the final page ask for that font alone
    And the title is set in it

  Scenario: Only what a family has
    Given a family without italic and with few weights
    When a text asks for a weight it does not have
    Then the nearest one it has is drawn
    And nothing is imitated

  Scenario: Nobody chose a font
    Given a carousel without a chosen font
    Then its page is as before and asks for no other font

  Scenario: The company template makes room
    Given a company's slide, whose template measures its text
    When a wider family is chosen for the title
    Then the title is set smaller, so that it still fits

  Scenario: The font does not come
    Given a slide with a chosen font
    When the font or its stylesheet cannot be loaded
    Then no files are made and the person is told why

  Scenario: A person sees which fonts there are
    When a person opens the editor of any studio
    Then every family is offered with its weights, its italic and its address

  Scenario: What a person chose is not refused
    Given a company's slide with a chosen font, letter color or text size
    When its files are made
    Then the check for generic design accepts it
    But the same change by the template stops the files
