Feature: The topic search asks only engines that answer the question
  As the owner of an automatic carousel
  I want the web search to return pages about my topic
  So that a run does not stop for a lack of sources that exist

  Scenario: The engine that answers with unrelated pages is not asked
    Given a topic to research
    When the web is searched
    Then Yahoo is not among the engines asked
    And the pages found are returned with their address, title and text

  Scenario: Every engine named is one the search library knows
    Given the engines to ask
    When the search library picks them
    Then it uses exactly those and not its own pick
