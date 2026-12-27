Feature: Asking for more research searches again
  As the owner of a carousel that found too few sources
  I want a revision of the research to look for more
  So that the carousel can go on

  Scenario: A revision of the research adds the pages found
    Given a carousel waiting at the research review
    When a person asks for more
    Then the topic and what they asked for are searched
    And the new pages join the sources and the findings are written again
    And the carousel waits at the research review

  Scenario: A page that is already a source is not added twice
    Given a carousel waiting at the research review with a source
    When the new search finds only that page
    Then the sources and the findings stay as they are

  Scenario: Only a revision of the research searches
    Given a carousel waiting at a review
    When the research is approved, or another step is revised
    Then nothing is searched

  Scenario: A company's allowed sites hold for the new search
    Given a company that allows only some sites
    When the new search finds a page of another site
    Then that page is left out
