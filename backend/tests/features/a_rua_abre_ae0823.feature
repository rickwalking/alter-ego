Feature: The street that opens, a design family (AE-0823)
  Every slide is a shop front of one street. The heading is the sign and the text is in
  the window, on the shutter or on the doors. The street begins with a closed shop and
  ends open, at the shop of who signs.

  Scenario: One street goes through all slides
    Given carousels of five, seven and ten slides
    Then the wire, the walls and the pavement go on over every edge

  Scenario: A long notice does not break the street
    Given a company with a notice of several lines
    Then the pavement of the last slide is as high as on the slide before it

  Scenario: The street starts closed and ends open
    Given a carousel in Portuguese or in English
    Then the first slide says that the shop is closed and the last one that it is open
    And the last slide shows the shop of the first one again
    And the street says nothing else that is not in the texts

  Scenario: The company's own colours paint the street
    Given a company with a dark and a loud colour that can be read on each other
    Then both are in the drawing exactly as the company gave them
    And every text can be read on the colour it lies on

  Scenario: The words choose the shops
    Given carousels about health, law, software and bread
    Then each opens with a shop of its subject
    And the same words always give the same street

  Scenario: A slide that names nothing shows what the carousel is about
    Given a carousel about insurance with a slide that names no thing
    Then that slide shows a thing of an office

  Scenario: A subject without a shop gets quiet things
    Given a carousel whose words name no trade
    Then chairs, lamps, plants and papers are drawn, each of them once

  Scenario: Food and drink need a word for them
    Given a carousel that names nothing to eat or to drink
    Then no pot, bread, coffee or cup is drawn

  Scenario: Both languages show the same street
    Given a carousel in Portuguese and its English version
    Then every slide has the same shop in both

  Scenario: Every thing of the shops can be drawn
    Given every thing that can stand in a window
    Then each has its own file without a word or a colour of its own

  Scenario: Nothing in a window looks like an amount
    Given texts that speak of money
    Then no pile of coins stands on a shelf

  Scenario: Long texts take the place of the things
    Given slides with texts far longer than usual
    Then the text fills the window and stays whole

  Scenario: A photo a person chose is in the window
    Given a carousel with this design and a chosen photo on every slide
    Then every slide but the last shows it, and no picture is generated

  Scenario: The last shop is there without a name and without a logo
    Given nobody who signs
    Then the last slide has a door and no empty sign
