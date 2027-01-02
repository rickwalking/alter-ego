Feature: A company's carousel rests on official and neutral sources

  Scenario: The judge knows what the company does
    Given a company whose profile says what it sells
    When its research is judged
    Then the judge is told so and says who publishes each page
    And a studio that speaks as a person is judged as before

  Scenario: The pages of one search are weighed against each other
    Given a search whose first three pages are from other sellers
    And a public body and a newspaper further down
    When the sources of a company are chosen
    Then the public body and the newspaper come before the sellers
    And at most three pages are kept

  Scenario: Enough sound pages need no other search
    Given a first search with a public body and two newspapers
    When the sources of a company are chosen
    Then nothing else is searched or judged

  Scenario: The rule itself is missing
    Given three sound pages about a topic that a law decides, none of them the law
    When the sources of a company are chosen
    Then one more search looks for it

  Scenario: Too few sound pages
    Given a first search with other sellers only
    When the sources of a company are chosen
    Then the judge's own searches are made, and read once

  Scenario: The page of a public body is read
    Given a chosen page of whoever makes the rule
    When the carousel is written
    Then the writer gets the parts of the page about the topic, not only two lines
    And a page that does not open keeps its two lines

  Scenario: A law says it in other words than the topic
    Given pages that explain the law in its own words
    When the law is read
    Then the part of the law with those words is kept
    And nothing of a seller's page is given to the writer

  Scenario: Only another seller has the fact
    Given a slide that rests on the page of another seller
    When the slides are planned
    Then the slide says that the fact is from a company of the field
    And the writers never read the seller's name

  Scenario: A person asks for more sources
    When a person of a company asks for more research
    Then no seller is added beside a better source
    And the documents of the company stay

  Scenario: The sources cannot be judged
    When the judge does not answer
    Then the first three pages of the search are kept

  Scenario: The personal studio stays as it is
    When the sources of a personal or story carousel are looked for
    Then the searches, the judge's prompt and the pages are the ones of before

  Scenario: The page of an old site
    Given a page that does not say its charset and is not written in UTF-8
    When it is read
    Then its accents are right
