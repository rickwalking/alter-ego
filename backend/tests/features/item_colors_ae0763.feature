Feature: A colour for one icon or one box

  Scenario: One item in its own colour
    Given a slide where one point has a colour for its icon and its box
    When it is drawn
    Then only that point has them, also where the whole slide has other colours

  Scenario: One label or tick box of a company
    Given a slide of the paper template with a list
    When a person colours one label or one box to tick
    Then only that one changes, what is written on it can be read, and the files are made

  Scenario: A box under an added text
    Given a text a person added to a slide
    When it gets a colour for a box
    Then it lies in a box of that colour, in letters that can be read

  Scenario: No item coloured
    Given a slide whose items have no colours of their own
    When it is drawn
    Then the page is the one it always was
