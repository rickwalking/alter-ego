Feature: The page of a company's documents and their use in a new carousel

  Scenario: The page of a company
    Given a person of a company opens the knowledge base
    Then they see the company's documents, each with its kind, its pages and its state in words
    And the page says what the documents are for, that no other company sees them and how many fit

  Scenario: No documents yet
    Given the company has none
    Then the page says what to send first

  Scenario: A document is sent
    When they choose a file and send it
    Then the page says that it is being read, and the list then shows it as ready

  Scenario: A file that is refused
    When the server refuses a file
    Then the page says why in plain words, and the file can be changed

  Scenario: A file that cannot be sent
    When the file is of another kind or too large
    Then the page says so before it is sent

  Scenario: All the documents it may have
    Given the company has as many documents as fit
    Then the page says so, and no other can be sent until one is removed

  Scenario: A document is removed
    When they remove a document
    Then they are asked first, and read that carousels made before keep their texts

  Scenario: The documents in the create form
    Given the company has documents
    When a person creates a carousel
    Then the documents are used, and nothing is sent about it
    And it is sent when they turn them off

  Scenario: The create form without documents
    Given the company has none, or the list fails
    Then the form asks nothing about them, and nothing is sent

  Scenario: The personal page stays as it is
    When the owner opens the knowledge base
    Then the page and its requests are as before
