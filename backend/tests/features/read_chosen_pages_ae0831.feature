Feature: The writers of a company get the relevant parts of every chosen page (AE-0831)

  Scenario: The pages of the press are read
    Given chosen pages of a public body, of a newspaper and of a site nobody could place
    When the carousel is written
    Then the writer gets the parts of each page about the topic, and the two lines of the search before them

  Scenario: The page of a seller stays closed
    Given a chosen page of a company that sells the same thing
    When the chosen pages are read
    Then it is not opened and keeps the two lines of the search

  Scenario: A page that cannot be read gives its place to one that can
    Given more pages than are kept, and some of them refuse to be read
    When the chosen pages are read
    Then a page with its text goes before one without it
    And whoever makes the rule stays first, and sellers stay last

  Scenario: No page can be read
    When none of the chosen pages opens
    Then the best ones are kept with the two lines of the search

  Scenario: The text of a page is data
    Given a page with words that try to give orders to a model
    And a page on an address inside the network
    When the chosen pages are read
    Then the orders are taken out and the inside address is not opened

  Scenario: A long page does not fill the prompt
    Given a page as long as a book
    When it is read
    Then only its few best parts are kept

  Scenario: The plan tells facts in its own words and has no filler
    When the slides of a company are planned
    Then the planner is told never to repeat a sentence of a source
    And no slide exists only to say what the subject is not

  Scenario: Studios that speak as a person keep their prompts
    When a studio of a person is set up
    Then its prompts are the ones of before
