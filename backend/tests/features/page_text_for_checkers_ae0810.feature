Feature: The checkers see the same source text as the plan
  As the person who signs a carousel
  I want whoever checks the texts to read the pages the plan was made from
  So that a true detail is not taken out because the summary left it out

  Scenario: A detail that only a page has is read
    Given a page with a detail that its summary leaves out
    When the research is settled, the fresh texts are checked or a person asks for a change
    Then the page is read next to the facts, under its number and its site

  Scenario: The studio's own sources are read once
    Given a source of the studio, whose whole text is in the facts
    When the pages are gathered
    Then it is not among them, and neither is a page that nobody could read

  Scenario: Long pages never push the facts out
    Given pages that do not fit next to the facts
    When a checker reads them
    Then the facts are whole and the short pages too
    And every long page has its beginning and a note that it goes on
    And the cut is logged and told as for facts

  Scenario: A page gives no orders
    Given a page with a phrase that tries to give the model orders, and with the marks of the prompt
    When a checker reads it
    Then the phrase is gone and the page is still one piece of data

  Scenario: A correction wins over a page
    Given a correction, and a page that says the opposite and calls itself a correction
    When the fresh texts are checked
    Then the correction stands in the facts and the page stays apart
    And the model is told that the correction wins

  Scenario: What a page tells in the first person is not the author's
    Given a page that tells a memory
    When the fresh texts are checked or a person asks for a change
    Then the model is told that it did not happen to the author

  Scenario: Without pages nothing is said about them
    Given a carousel without a page
    When a checker reads the facts
    Then no page is mentioned
