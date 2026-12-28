Feature: The colours of a slide

  Scenario: The parts of a slide in a chosen colour
    Given a slide with colours for its texts, its icons and numbers, and its boxes
    When it is drawn
    Then those parts have the colours, and the other slides stay as they were
    And what is written on the colour of the icons can be read

  Scenario: A slide of a company
    Given a carousel drawn by the paper template
    When a person colours the ground, the texts and the labels of a slide
    Then the slide has them, and what is written on a label can be read
    And the files are made

  Scenario: Only a person may do that
    Given a page of the paper template
    When the template itself uses a colour outside the palette
    Then the files are still refused

  Scenario: A colour that hides a text
    Given a slide whose texts have nearly the colour of the ground
    When it is checked
    Then it is named as hard to read

  Scenario: No colour chosen
    Given a slide without chosen colours, or with all of them taken away
    When it is drawn
    Then the page is the one it always was

  Scenario: Colours to choose from
    Given a carousel in the editor
    When it is drawn there
    Then the colours of its template come along
